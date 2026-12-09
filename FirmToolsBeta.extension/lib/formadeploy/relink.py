# -*- coding: utf-8 -*-
"""Repoint links that are already placed to their cloud models.

RevitLinkType.LoadFrom swaps the source file of a link type, so every
instance keeps its placement, pinning, visibility overrides and
attachment/overlay setting. It must run OUTSIDE a transaction.
"""
from Autodesk.Revit.DB import (ExternalFileUtils, FilteredElementCollector,
                               LinkLoadResultType, ModelPathUtils, RevitLinkType,
                               WorksetConfiguration)

from . import manifest, revit_utils

RELINK = "relink"
ALREADY = "already linked"
SKIP = "skip"
ERROR = "error"  # couldn't even read the link; counts as a failure


class RelinkItem(object):
    def __init__(self, link_type, link_name, action, target=None, reason=""):
        self.link_type = link_type
        self.link_name = link_name
        self.action = action
        self.target = target
        self.reason = reason
        self.result = ""


def current_path(doc, link_type):
    try:
        return ExternalFileUtils.GetExternalFileReference(
            doc, link_type.Id).GetAbsolutePath()
    except Exception:
        return None


def visible_path(model_path, fallback):
    try:
        return ModelPathUtils.ConvertModelPathToUserVisiblePath(model_path)
    except Exception:
        return fallback


def plan(doc, models):
    """Work out what would change, without changing anything."""
    own_guid = None
    try:
        if doc.IsModelInCloud:
            own_guid = str(doc.GetCloudModelPath().GetModelGUID()).lower()
    except Exception:
        pass

    # The job model this document is, so links prefer models in its building.
    host = None
    if own_guid:
        for m in models:
            if (m.get("cloud") or {}).get("model_guid", "").lower() == own_guid:
                host = m
                break

    items = []
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        try:
            items.append(_plan_one(doc, lt, models, own_guid, host))
        except Exception as ex:
            name = revit_utils.element_name(lt) or "link {0}".format(lt.Id)
            items.append(RelinkItem(lt, name, ERROR,
                                    reason="couldn't read this link ({0}: {1})".format(
                                        type(ex).__name__, ex)))
    return items


def linked_cloud_model_keys(doc, models):
    """Return deployed model keys already linked by cloud GUID, failing on unknown links."""
    by_guid = dict((str((m.get("cloud") or {}).get("model_guid", "")).lower(), m["key"])
                   for m in models if (m.get("cloud") or {}).get("model_guid"))
    found = set()
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        if lt.IsNestedLink:
            continue
        name = revit_utils.element_name(lt) or "link {0}".format(lt.Id)
        mp = current_path(doc, lt)
        if mp is None:
            raise Exception("couldn't read link path for {0}".format(name))
        try:
            if not mp.CloudPath:
                raise ValueError("the link isn't a cloud model")
            guid = str(mp.GetModelGUID()).lower()
        except Exception as ex:
            raise Exception("couldn't identify cloud link {0} ({1}: {2})".format(
                name, type(ex).__name__, ex))
        key = by_guid.get(guid)
        if key is None:
            raise Exception("link {0} points to a cloud model outside this deployment".format(name))
        found.add(key)
    return found


def _plan_one(doc, lt, models, own_guid, host=None):
    name = revit_utils.element_name(lt)
    mp = current_path(doc, lt)
    shown = visible_path(mp, name) if mp is not None else name

    if lt.IsNestedLink:
        return RelinkItem(lt, shown, SKIP,
                          reason="nested link: fixed when its parent model is relinked")

    target = manifest.match_link(models, shown, host) or (
        name and manifest.match_link(models, name, host))
    if not target:
        return RelinkItem(lt, shown, SKIP, reason="not part of this deployment")

    cloud = target.get("cloud")
    if not cloud:
        return RelinkItem(lt, shown, SKIP, target,
                          "{0} isn't uploaded yet".format(target["new_name"]))
    if own_guid and cloud["model_guid"].lower() == own_guid:
        return RelinkItem(lt, shown, SKIP, target, "points at this model itself")

    try:
        if mp is not None and mp.CloudPath and \
                str(mp.GetModelGUID()).lower() == cloud["model_guid"].lower():
            return RelinkItem(lt, shown, ALREADY, target)
    except Exception:
        pass

    return RelinkItem(lt, shown, RELINK, target)


def execute(items, region, log):
    """Relink the RELINK items. Returns the number that failed."""
    failed = 0
    for it in items:
        if it.action == ERROR:
            failed += 1
            log.error("  {0}: {1}".format(it.link_name, it.reason))
            continue
        if it.action != RELINK:
            continue
        cloud = it.target["cloud"]
        try:
            path = revit_utils.cloud_path(cloud.get("region") or region,
                                          cloud["project_guid"], cloud["model_guid"])
            res = it.link_type.LoadFrom(path, WorksetConfiguration())
            if res.LoadResult == LinkLoadResultType.LinkLoaded:
                it.result = "relinked"
                log.info("  {0} -> {1}".format(it.link_name, it.target["new_name"]))
            else:
                failed += 1
                it.result = "failed: {0}".format(res.LoadResult)
                log.error("  {0}: {1}".format(it.link_name, it.result))
        except Exception as ex:
            failed += 1
            it.result = "failed: {0}: {1}".format(type(ex).__name__, ex)
            log.error("  {0}: {1}".format(it.link_name, it.result))
    return failed


def plan_rows(items):
    return [[it.link_name, it.action,
             it.target["new_name"] if it.target else "", it.reason or it.result]
            for it in items]
