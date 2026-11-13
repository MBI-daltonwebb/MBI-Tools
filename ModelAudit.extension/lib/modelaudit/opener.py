# -*- coding: utf-8 -*-
"""Open models for a read-only audit, and find models to audit in an open model.

Workshared models (local or cloud) open DETACHED: the central model is never
touched, nothing is synced, and every model is closed without saving.
A model that's already open in Revit is audited as it is and left open.
"""
import os

from Autodesk.Revit.DB import (BasicFileInfo, DetachFromCentralOption, FilteredElementCollector,
                               ModelPathUtils, OpenOptions, RevitLinkType, WorksetConfiguration,
                               WorksetConfigurationOption)

from . import config, shared, sources  # noqa: F401
from .csvio import to_text
from formadeploy import config as fd_config
from formadeploy import relink, revit_utils


def _worksets():
    option = (WorksetConfigurationOption.CloseAllWorksets if config.CLOSE_WORKSETS
              else WorksetConfigurationOption.OpenAllWorksets)
    return WorksetConfiguration(option)


def _options(detach):
    opts = OpenOptions()
    opts.Audit = False
    if detach:
        opts.DetachFromCentralOption = DetachFromCentralOption.DetachAndPreserveWorksets
        opts.SetOpenWorksetsConfiguration(_worksets())
    return opts


def _already_open(app, target):
    for d in app.Documents:
        try:
            if d.IsLinked:
                continue
            if target["kind"] == "cloud":
                if d.IsModelInCloud and str(d.GetCloudModelPath().GetModelGUID()).lower() == \
                        target["cloud"]["model_guid"].lower():
                    return d
            elif d.PathName and revit_utils.norm(d.PathName) == revit_utils.norm(target["path"]):
                return d
        except Exception:
            pass
    return None


def _local_is_workshared(path):
    try:
        return BasicFileInfo.Extract(path).IsWorkshared
    except Exception:
        return False


def open_for_audit(app, target):
    """(doc, opened_here). Close the doc afterwards only if opened_here."""
    doc = _already_open(app, target)
    if doc is not None:
        return doc, False
    if target["kind"] == "cloud":
        c = target["cloud"]
        path = revit_utils.cloud_path(c.get("region") or fd_config.REGION,
                                      c["project_guid"], c["model_guid"])
        try:
            return app.OpenDocumentFile(path, _options(detach=True)), True
        except Exception:
            # Single-user (non-workshared) cloud models can't be detached.
            return app.OpenDocumentFile(path, _options(detach=False)), True
    path = target["path"]
    workshared = path.lower().endswith(".rvt") and _local_is_workshared(path)
    mp = ModelPathUtils.ConvertUserVisiblePathToModelPath(path)
    return app.OpenDocumentFile(mp, _options(detach=workshared)), True


def source_label(doc, target):
    """What goes in the SourceFile column: the local path, or the cloud path
    as Revit shows it (e.g. Autodesk Docs://Project/Model.rvt)."""
    if target["kind"] == "local":
        return target["path"]
    try:
        return to_text(ModelPathUtils.ConvertModelPathToUserVisiblePath(doc.GetCloudModelPath()))
    except Exception:
        return u"Cloud://{0}".format(target["label"])


def cloud_ids(doc):
    """(project_guid, model_guid) of a cloud model, else ("", "")."""
    try:
        if doc.IsModelInCloud:
            cp = doc.GetCloudModelPath()
            return str(cp.GetProjectGUID()), str(cp.GetModelGUID())
    except Exception:
        pass
    return "", ""


def linked_targets(doc):
    """Models linked in doc (cloud and local), as audit targets. Local links
    whose file isn't there are left out. Nested links are included."""
    out = []
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        try:
            mp = relink.current_path(doc, lt)
            if mp is None:
                continue
            name = revit_utils.element_name(lt)
            if mp.CloudPath:
                region = to_text(getattr(mp, "Region", "") or "") or fd_config.REGION
                label = os.path.splitext(name)[0] if name.lower().endswith(".rvt") else name
                out.append(sources.cloud_target(label, mp.GetProjectGUID(),
                                                mp.GetModelGUID(), region))
            else:
                path = relink.visible_path(mp, "")
                if path and os.path.isfile(path):
                    out.append(sources.local_target(path))
        except Exception:
            pass
    return sorted(sources.dedupe(out), key=lambda t: t["label"].lower())


class DismissDialogs(object):
    """Press the default button on dialogs shown while models open. Each one is logged."""

    def __init__(self, uiapp, log=None):
        self.uiapp = uiapp
        self.log = log
        self.handler = self._on_dialog

    def _on_dialog(self, sender, args):
        try:
            if self.log:
                self.log.warn(u"Dismissed a Revit dialog: {0}".format(to_text(args.DialogId)))
            args.OverrideResult(1)
        except Exception:
            pass

    def __enter__(self):
        if config.DISMISS_DIALOGS and self.uiapp is not None:
            self.uiapp.DialogBoxShowing += self.handler
        return self

    def __exit__(self, *exc):
        if config.DISMISS_DIALOGS and self.uiapp is not None:
            self.uiapp.DialogBoxShowing -= self.handler
        return False
