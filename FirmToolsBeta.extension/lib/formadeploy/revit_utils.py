# -*- coding: utf-8 -*-
"""Shared Revit API helpers: opening, syncing, cloud paths, worksharing checks."""
import os

from System import Guid
from Autodesk.Revit.DB import (BuiltInParameter, DetachFromCentralOption, Element,
                               ModelPathUtils, OpenOptions, RelinquishOptions,
                               SynchronizeWithCentralOptions, TransactWithCentralOptions,
                               WorksetConfiguration, WorksetConfigurationOption,
                               WorksharingUtils)


def element_name(el):
    """Element name that works in IronPython too.

    In pyRevit's IronPython, `type_element.Name` (e.g. RevitLinkType) raises
    AttributeError: Name, so fall back to the Element.Name getter, then to
    the type-name parameters.
    """
    try:
        return el.Name
    except Exception:
        pass
    try:
        return Element.Name.__get__(el)
    except Exception:
        pass
    for bip in (BuiltInParameter.SYMBOL_NAME_PARAM, BuiltInParameter.ALL_MODEL_TYPE_NAME):
        try:
            p = el.get_Parameter(bip)
            if p is not None and p.AsString():
                return p.AsString()
        except Exception:
            pass
    return ""


def id_value(element_id):
    """An ElementId's number in any Revit version: .Value is Revit 2024+,
    .IntegerValue is 2023 and older (removed in 2026)."""  # api-ok: docstring
    try:
        return element_id.Value
    except AttributeError:
        return element_id.IntegerValue  # api-ok: 2023 fallback after .Value


def region_value(region):
    """'US' -> ModelPathUtils.CloudRegionUS (falls back to the raw string)."""
    return getattr(ModelPathUtils, "CloudRegion" + (region or "US").upper(), region)


def cloud_path(region, project_guid, model_guid):
    return ModelPathUtils.ConvertCloudGUIDsToCloudPath(
        region_value(region), Guid(project_guid), Guid(model_guid))


def _all_worksets():
    return WorksetConfiguration(WorksetConfigurationOption.OpenAllWorksets)


def closed_worksets():
    return WorksetConfiguration(WorksetConfigurationOption.CloseAllWorksets)


def open_local_detached(app, path, workshared):
    """Open detached with worksets closed, so linked models aren't loaded/upgraded.

    The worksets are preserved. Older versions of the host model upgrade on open.
    """
    opts = OpenOptions()
    opts.Audit = False
    if workshared:
        opts.DetachFromCentralOption = DetachFromCentralOption.DetachAndPreserveWorksets
        opts.SetOpenWorksetsConfiguration(closed_worksets())
    return app.OpenDocumentFile(ModelPathUtils.ConvertUserVisiblePathToModelPath(path), opts)


def open_local(app, path, workshared):
    """Open a local model as it is (not detached), all worksets open."""
    opts = OpenOptions()
    opts.Audit = False
    if workshared:
        opts.SetOpenWorksetsConfiguration(_all_worksets())
    return app.OpenDocumentFile(ModelPathUtils.ConvertUserVisiblePathToModelPath(path), opts)


def is_local_central(doc):
    """Whether a workshared local document is opened from its central file."""
    if not doc.IsWorkshared or doc.IsModelInCloud or not doc.PathName:
        return False
    try:
        central_path = ModelPathUtils.ConvertModelPathToUserVisiblePath(
            doc.GetWorksharingCentralModelPath())
    except Exception:
        return False
    return os.path.normcase(os.path.normpath(central_path)) == \
        os.path.normcase(os.path.normpath(doc.PathName))


def relinquish_all(doc):
    """Relinquish all owned worksets/elements from a workshared document."""
    WorksharingUtils.RelinquishOwnership(doc, RelinquishOptions(True),
                                         TransactWithCentralOptions())


def save_and_relinquish(doc, comment):
    """Sync or save/relinquish. Returns a problem string or None."""
    workshared = doc.IsWorkshared
    local_central = is_local_central(doc) if workshared else False
    if local_central:
        try:
            doc.Save()
        except Exception as ex:
            return "save failed ({0}: {1})".format(type(ex).__name__, ex)
        try:
            relinquish_all(doc)
        except Exception as ex:
            return "saved to local central, but relinquishing ownership failed ({0}: {1})".format(
                type(ex).__name__, ex)
    elif workshared:
        try:
            sync_and_relinquish(doc, comment)
        except Exception as ex:
            return "sync/relinquish failed ({0}: {1})".format(type(ex).__name__, ex)
    else:
        try:
            doc.Save()
        except Exception as ex:
            return "save failed ({0}: {1})".format(type(ex).__name__, ex)
    return None


def save_and_close(doc, comment):
    """Persist/relinquish and close on success; leave open on failure."""
    problem = save_and_relinquish(doc, comment)
    if problem is None:
        doc.Close(False)
    return problem


def open_cloud_guids(app):
    """Model GUIDs (lowercase) of every cloud model open in this Revit session."""
    out = set()
    for d in app.Documents:
        try:
            if d.IsModelInCloud:
                out.add(str(d.GetCloudModelPath().GetModelGUID()).lower())
        except Exception:
            pass
    return out


def open_cloud(app, cloud, region):
    opts = OpenOptions()
    opts.SetOpenWorksetsConfiguration(_all_worksets())
    path = cloud_path(cloud.get("region") or region, cloud["project_guid"], cloud["model_guid"])
    return app.OpenDocumentFile(path, opts)


def sync_and_relinquish(doc, comment):
    # Revit can only relinquish items that already exist in central, so the
    # sync's own relinquish pass skips worksets created this session. Push
    # them to central first, then explicitly relinquish so fresh Link_
    # worksets don't stay owned by the current user.
    swc = SynchronizeWithCentralOptions()
    swc.SetRelinquishOptions(RelinquishOptions(True))
    swc.Comment = comment
    doc.SynchronizeWithCentral(TransactWithCentralOptions(), swc)
    relinquish_all(doc)


def open_document_paths(app):
    """Normalized paths of every model open in this Revit session."""
    paths = set()
    for d in app.Documents:
        if d.PathName:
            paths.add(os.path.normcase(os.path.normpath(d.PathName)))
    return paths


def norm(path):
    return os.path.normcase(os.path.normpath(path))


def cloud_worksharing_problem(doc):
    """None if doc is a properly workshared cloud model, else what's wrong.

    Catches the 'shows as a cloud model, has worksets, but worksharing isn't
    really set up' state: the central model must be the cloud model itself.
    """
    if not doc.IsModelInCloud:
        return "it isn't a cloud model"
    if not doc.IsWorkshared:
        return "worksharing isn't enabled"
    try:
        central = doc.GetWorksharingCentralModelPath()
    except Exception:
        central = None
    if central is None or not central.CloudPath:
        return "it has worksets, but its central model isn't in the cloud"
    try:
        own = doc.GetCloudModelPath().GetModelGUID()
        if central.GetModelGUID() != own:
            return "its central model is a different cloud model"
    except Exception:
        pass
    return None


class SuppressWarnings(object):
    """Delete warnings raised while models open/save so batch runs don't stall."""

    def __init__(self, app):
        self.app = app
        self.handler = self._on_failures

    def _on_failures(self, sender, args):
        try:
            args.GetFailuresAccessor().DeleteAllWarnings()
        except Exception:
            pass

    def __enter__(self):
        self.app.FailuresProcessing += self.handler
        return self

    def __exit__(self, *exc):
        self.app.FailuresProcessing -= self.handler
        return False
