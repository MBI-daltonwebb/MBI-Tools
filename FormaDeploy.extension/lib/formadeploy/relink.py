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
        return ExternalFileUtils.GetExternalFileReference(doc, link_type.Id).GetPath()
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

    items = []
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        mp = current_path(doc, lt)
        shown = visible_path(mp, lt.Name) if mp is not None else lt.Name

        if lt.IsNestedLink:
            items.append(RelinkItem(lt, shown, SKIP,
                                    reason="nested link: fixed when its parent model is relinked"))
            continue

        target = manifest.match_link(models, shown) or manifest.match_link(models, lt.Name)
        if target is None:
            items.append(RelinkItem(lt, shown, SKIP, reason="not part of this deployment"))
            continue

        cloud = target.get("cloud")
        if not cloud:
            items.append(RelinkItem(lt, shown, SKIP, target,
                                    "{0} isn't uploaded yet".format(target["new_name"])))
            continue
        if own_guid and cloud["model_guid"].lower() == own_guid:
            items.append(RelinkItem(lt, shown, SKIP, target, "points at this model itself"))
            continue

        try:
            if mp is not None and mp.CloudPath and \
                    str(mp.GetModelGUID()).lower() == cloud["model_guid"].lower():
                items.append(RelinkItem(lt, shown, ALREADY, target))
                continue
        except Exception:
            pass

        items.append(RelinkItem(lt, shown, RELINK, target))
    return items


def execute(items, region, log):
    """Relink the RELINK items. Returns the number that failed."""
    failed = 0
    for it in items:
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
            it.result = "failed: {0}".format(ex)
            log.error("  {0}: {1}".format(it.link_name, it.result))
    return failed


def plan_rows(items):
    return [[it.link_name, it.action,
             it.target["new_name"] if it.target else "", it.reason or it.result]
            for it in items]
