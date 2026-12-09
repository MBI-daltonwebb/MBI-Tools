# -*- coding: utf-8 -*-
"""Open models for a read-only audit, and find models to audit in an open model.

Workshared models (local or cloud) open DETACHED: the central model is never
touched, nothing is synced, and every model is closed without saving.
A model that's already open in Revit is audited as it is and left open.
"""
import os

from Autodesk.Revit.DB import (BasicFileInfo, DetachFromCentralOption, ExternalFileUtils,
                               FilteredElementCollector, ModelPathUtils, OpenOptions,
                               RevitLinkInstance, RevitLinkType, WorksetConfiguration,
                               WorksetConfigurationOption)

from . import config, shared, sources  # noqa: F401
from .csvio import to_text
from formadeploy import config as fd_config
from formadeploy import relink, revit_utils


def _worksets(close_worksets=None):
    if close_worksets is None:
        close_worksets = config.CLOSE_WORKSETS
    option = (WorksetConfigurationOption.CloseAllWorksets if close_worksets
              else WorksetConfigurationOption.OpenAllWorksets)
    return WorksetConfiguration(option)


def _options(detach, close_worksets=None):
    opts = OpenOptions()
    opts.Audit = False
    if detach:
        opts.DetachFromCentralOption = DetachFromCentralOption.DetachAndPreserveWorksets
        opts.SetOpenWorksetsConfiguration(_worksets(close_worksets))
    return opts


def find_open(app, target):
    """The target's document if it's already open in this Revit session, else None."""
    return _already_open(app, target)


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


def open_for_audit(app, target, close_worksets=None):
    """(doc, opened_here). Close the doc afterwards only if opened_here.
    close_worksets: None uses config.CLOSE_WORKSETS."""
    doc = _already_open(app, target)
    if doc is not None:
        return doc, False
    if target["kind"] == "cloud":
        c = target["cloud"]
        path = revit_utils.cloud_path(c.get("region") or fd_config.REGION,
                                      c["project_guid"], c["model_guid"])
        try:
            return app.OpenDocumentFile(path, _options(True, close_worksets)), True
        except Exception:
            # Single-user (non-workshared) cloud models can't be detached.
            return app.OpenDocumentFile(path, _options(False)), True
    path = target["path"]
    workshared = path.lower().endswith(".rvt") and _local_is_workshared(path)
    mp = ModelPathUtils.ConvertUserVisiblePathToModelPath(path)
    return app.OpenDocumentFile(mp, _options(workshared, close_worksets)), True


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


def _strip_rvt(name):
    return os.path.splitext(name)[0] if name.lower().endswith(".rvt") else name


def _loaded_link_docs(doc):
    """{link type id value: the linked Document} for links that are loaded."""
    out = {}
    for inst in FilteredElementCollector(doc).OfClass(RevitLinkInstance):
        try:
            ldoc = inst.GetLinkDocument()
            if ldoc is not None:
                out.setdefault(revit_utils.id_value(inst.GetTypeId()), ldoc)
        except Exception:
            pass
    return out


def _target_from_doc(ldoc, name):
    if ldoc.IsModelInCloud:
        pg, mg = cloud_ids(ldoc)
        if mg:
            return sources.cloud_target(_strip_rvt(ldoc.Title or name), pg, mg,
                                        fd_config.REGION)
    if ldoc.PathName and os.path.isfile(ldoc.PathName):
        return sources.local_target(ldoc.PathName)
    return None


def current_target(doc):
    """(target, reason it can't be audited) for a model open in Revit. The
    runner finds it already open, reads it as it is and leaves it open."""
    if doc is None:
        return None, "No model is open."
    if doc.IsFamilyDocument:
        return None, u"{0} is a family. Open a project model or template.".format(doc.Title)
    target = _target_from_doc(doc, doc.Title)
    if target is None:
        return None, u"{0} hasn't been saved yet. Save it first.".format(doc.Title)
    return target, None


def _guid_or_none(text):
    import re
    m = re.search(u"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
                  to_text(text or u""))
    return m.group(0) if m else None


def _target_from_resource(lt, name):
    """(target, reason) for a link to a cloud model. Revit keeps those as external
    RESOURCE references, not file references, so an unloaded cloud link has no file path.
    Its reference information names the project and model GUIDs."""
    try:
        refs = lt.GetExternalResourceReferences()
    except Exception as ex:
        return None, u"no file or cloud reference ({0})".format(to_text(ex))
    keys = []
    for ref in list(refs.Values):
        try:
            info = ref.GetReferenceInformation()
        except Exception:
            continue
        values = dict((to_text(k), to_text(info[k])) for k in list(info.Keys))
        keys.extend(sorted(values))
        project = model = region = None
        for k, v in values.items():
            low = k.lower()
            if u"region" in low and v:
                region = v
            elif u"project" in low and _guid_or_none(v):
                project = _guid_or_none(v)
            elif u"model" in low and _guid_or_none(v):
                model = _guid_or_none(v)
        if project and model:
            return sources.cloud_target(_strip_rvt(name), project, model,
                                        region or fd_config.REGION), None
    return None, u"cloud link, couldn't read its IDs (keys: {0})".format(
        u", ".join(keys) or u"none")


def _target_from_reference(doc, lt, name):
    """(target, reason it couldn't be used)."""
    try:
        is_file = ExternalFileUtils.IsExternalFileReference(doc, lt.Id)
    except Exception:
        is_file = True
    if not is_file:
        return _target_from_resource(lt, name)
    ref = ExternalFileUtils.GetExternalFileReference(doc, lt.Id)
    if ref is None:
        return None, "no file reference"
    mp = None
    for get in (ref.GetAbsolutePath, ref.GetPath):  # GetPath can be relative
        try:
            mp = get()
            if mp is not None:
                break
        except Exception:
            pass
    if mp is None:
        return None, "no path stored"
    if mp.CloudPath:
        region = to_text(getattr(mp, "Region", "") or "") or fd_config.REGION
        return sources.cloud_target(_strip_rvt(name), mp.GetProjectGUID(),
                                    mp.GetModelGUID(), region), None
    path = relink.visible_path(mp, "")
    if path and os.path.isfile(path):
        return sources.local_target(path), None
    return None, u"file not found: {0}".format(path or "(no path)")


def linked_targets(doc):
    """Models linked in doc (cloud and local), as audit targets.
    Returns (targets, skipped) where skipped is ["link name: reason"].
    A loaded link is read from its open document (most reliable); an
    unloaded one from its stored path."""
    out, skipped = [], []
    loaded = _loaded_link_docs(doc)
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        name = u"?"
        try:
            name = to_text(revit_utils.element_name(lt)) or u"(unnamed link)"
            target, reason = None, None
            ldoc = loaded.get(revit_utils.id_value(lt.Id))
            if ldoc is not None:
                target = _target_from_doc(ldoc, name)
            if target is None:
                target, reason = _target_from_reference(doc, lt, name)
            if target is not None:
                out.append(target)
            else:
                skipped.append(u"{0}: {1}".format(name, reason or "couldn't find its file"))
        except Exception as ex:
            skipped.append(u"{0}: couldn't read the link ({1}: {2})".format(
                name, type(ex).__name__, to_text(ex)))
    return sorted(sources.dedupe(out), key=lambda t: t["label"].lower()), skipped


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
