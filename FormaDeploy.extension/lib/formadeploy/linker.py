# -*- coding: utf-8 -*-
"""Link models that were never linked to each other (e.g. built from the same
template): open each host, add an Overlay link to every model it doesn't link
yet, place it origin-to-origin or by shared coordinates, then sync/save.

Planning is in linkplan (pure). Models are linkplan dicts: "id", "label",
"path" (local) or "cloud" (cloud), "workshared" for local models, and "disc"
so each link lands on its preferred discipline workset (created if missing).
"""
from Autodesk.Revit.DB import (AttachmentType, BuiltInParameter, ElementId,
                               DeleteWorksetSettings, ElementWorksetFilter,
                               FilteredElementCollector, FilteredWorksetCollector,
                               ImportPlacement, ModelPathUtils, RevitLinkInstance,
                               RevitLinkOptions, RevitLinkType, SubTransaction, Transaction,
                               WorksetConfiguration, WorksetId, WorksetKind,
                               WorksetTable, WorksharingUtils)
from System.Collections.Generic import List

from . import config, creator, linkplan, naming, relink, revit_utils

ORIGIN = "Origin to origin"
SHARED = "Shared coordinates"


def _model_path(model, region):
    cloud = model.get("cloud")
    if cloud:
        return revit_utils.cloud_path(cloud.get("region") or region,
                                      cloud["project_guid"], cloud["model_guid"])
    return ModelPathUtils.ConvertUserVisiblePathToModelPath(model["path"])


def existing_in_doc(doc, models):
    """ids of the job's models that doc already links (any placement/path)."""
    found = set()
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        try:
            if lt.IsNestedLink:
                continue
            mp = relink.current_path(doc, lt)
            mid = None
            if mp is not None:
                try:
                    if mp.CloudPath:
                        mid = linkplan.match_guid(models, mp.GetModelGUID())
                except Exception:
                    pass
                if mid is None:
                    mid = linkplan.match_model(models, relink.visible_path(mp, ""))
            if mid is None:
                mid = linkplan.match_model(models, revit_utils.element_name(lt))
            if mid is not None:
                found.add(mid)
        except Exception:
            pass
    return found


def _set_overlay(link_type):
    try:
        link_type.AttachmentType = AttachmentType.Overlay
        return
    except Exception:
        pass
    p = link_type.get_Parameter(BuiltInParameter.RVT_LINK_REFERENCE_TYPE)
    if p is not None and not p.IsReadOnly:
        p.Set(1)  # 0 = Attachment, 1 = Overlay


def _link_one(doc, target, placement, region):
    opts = RevitLinkOptions(not target.get("cloud"), WorksetConfiguration())
    res = RevitLinkType.Create(doc, _model_path(target, region), opts)
    type_id = res.ElementId
    if type_id is None or type_id == ElementId.InvalidElementId:
        raise Exception("link not loaded ({0})".format(res.LoadResult))
    _set_overlay(doc.GetElement(type_id))
    where = ImportPlacement.Shared if placement == SHARED else ImportPlacement.Origin
    RevitLinkInstance.Create(doc, type_id, where)


def _workset_ids(doc, targets, log, only_needed=False):
    """Create preferred worksets for targets, optionally limiting them to this host's links."""
    if not doc.IsWorkshared:
        return {}
    host_disc = naming.discipline_of(doc.Title)
    own = set(config.DISCIPLINE_COMPONENTS.get(host_disc, (host_disc,)))
    discs = sorted(set(t["disc"] for t in targets if t.get("disc") and t["disc"] not in own))
    if only_needed:
        names = sorted(set(linkplan.link_workset(disc) for disc in discs))
    else:
        preferred = [disc for disc, _ in config.PREFERRED_LINK_WORKSETS if disc not in own]
        legacy = [disc for disc in discs if disc not in config.PREFERRED_LINK_WORKSET_BY_DISC]
        names = [linkplan.link_workset(disc) for disc in preferred + legacy]
    made = creator.ensure_worksets(doc, names)
    if made:
        log.info("  new worksets: " + ", ".join(made))
    by_name = dict((ws.Name, ws.Id) for ws in
                   FilteredWorksetCollector(doc).OfKind(WorksetKind.UserWorkset))
    for disc in discs:
        if disc not in own and linkplan.link_workset(disc) not in by_name:
            raise Exception("Link workset '{0}' is unavailable after creation.".format(
                linkplan.link_workset(disc)))
    return dict((d, by_name[linkplan.link_workset(d)]) for d in discs
                if d not in own and linkplan.link_workset(d) in by_name)


def prune_unused_link_worksets(doc, needed_names, log):
    """Remove empty standard link worksets not needed by this deployment host."""
    if not doc.IsWorkshared:
        return []
    managed = set(config.PREFERRED_LINK_WORKSET_BY_DISC.values())
    codes = set(config.DISCIPLINES) | set(config.PREFERRED_LINK_WORKSET_BY_DISC)
    managed.update(config.LINK_WORKSET_PREFIX + code for code in codes)
    needed = set(needed_names)
    worksets = list(FilteredWorksetCollector(doc).OfKind(WorksetKind.UserWorkset))
    unused = [ws for ws in worksets if ws.Name in managed and ws.Name not in needed]
    empty, occupied = [], []
    for workset in unused:
        elements = FilteredElementCollector(doc).WherePasses(
            ElementWorksetFilter(workset.Id)).ToElementIds()
        (occupied if elements.Count else empty).append((workset, elements.Count))
    for workset, count in occupied:
        log.warn("  kept unused link workset '{0}': it contains {1} element(s).".format(
            workset.Name, count))
    if not empty:
        return []

    workset_ids = List[WorksetId]()
    for workset, _ in empty:
        workset_ids.Add(workset.Id)
    try:
        checked_out = WorksharingUtils.CheckoutWorksets(doc, workset_ids)
    except Exception as ex:
        log.warn("  unused link worksets weren't pruned: checkout failed ({0}: {1}); "
                 "continuing with linking.".format(type(ex).__name__, ex))
        return []
    checked_out_ids = set(revit_utils.id_value(workset_id) for workset_id in checked_out)
    table = doc.GetWorksetTable()
    original_active = table.GetActiveWorksetId()
    original_active_value = revit_utils.id_value(original_active)
    if original_active_value in checked_out_ids:
        retained = [workset for workset in worksets
                    if revit_utils.id_value(workset.Id) not in checked_out_ids]
        if retained:
            table.SetActiveWorksetId(retained[0].Id)
    deletable = []
    for workset, count in empty:
        workset_value = revit_utils.id_value(workset.Id)
        if workset_value not in checked_out_ids:
            log.warn("  kept unused link workset '{0}': Revit couldn't check it out.".format(
                workset.Name))
            continue
        try:
            can_delete = WorksetTable.CanDeleteWorkset(
                doc, workset.Id, DeleteWorksetSettings())
        except Exception as ex:
            log.warn("  kept unused link workset '{0}': deletion check failed ({1}: {2}).".format(
                workset.Name, type(ex).__name__, ex))
            continue
        if not can_delete:
            log.warn("  kept unused link workset '{0}': Revit reports it can't be deleted.".format(
                workset.Name))
            continue
        deletable.append((workset, count))
    if not deletable:
        table.SetActiveWorksetId(original_active)
        return []

    deleting_ids = set(revit_utils.id_value(workset.Id) for workset, _ in deletable)
    if original_active_value in deleting_ids and not any(
            revit_utils.id_value(workset.Id) not in deleting_ids for workset in worksets):
        table.SetActiveWorksetId(original_active)
        log.warn("  unused link worksets weren't pruned: no retained workset can remain active.")
        return []

    transaction = Transaction(doc, "Remove unused link worksets")
    try:
        transaction.Start()
        for workset, _ in deletable:
            settings = DeleteWorksetSettings()
            try:
                WorksetTable.DeleteWorkset(doc, workset.Id, settings)
            except Exception as ex:
                raise Exception("couldn't delete unused workset '{0}' ({1}: {2})".format(
                    workset.Name, type(ex).__name__, ex))
        transaction.Commit()
    except Exception as ex:
        if transaction.HasStarted() and not transaction.HasEnded():
            transaction.RollBack()
        table.SetActiveWorksetId(original_active)
        log.warn("  unused link worksets weren't pruned ({0}: {1}); continuing with linking.".format(
            type(ex).__name__, ex))
        return []

    remaining = set(ws.Name for ws in
                    FilteredWorksetCollector(doc).OfKind(WorksetKind.UserWorkset))
    not_removed = [ws.Name for ws, _ in deletable if ws.Name in remaining]
    if not_removed:
        log.warn("  unused link worksets remain: " + ", ".join(not_removed))
    if original_active_value not in deleting_ids:
        table.SetActiveWorksetId(original_active)
    names = [ws.Name for ws, _ in deletable if ws.Name not in remaining]
    if names:
        log.info("  removed unused link worksets: " + ", ".join(names))
    return names


def link_into(doc, targets, placement, region, log, only_needed_worksets=False):
    """Add the target models to doc in one transaction. Returns (added, failed) labels.
    In a workshared model each link goes on its preferred discipline workset."""
    added, failed = [], []
    ws_ids = _workset_ids(doc, targets, log, only_needed_worksets)
    table = doc.GetWorksetTable() if ws_ids else None
    original_ws = table.GetActiveWorksetId() if table else None
    t = Transaction(doc, "Link models")
    t.Start()
    try:
        for target in targets:
            st = SubTransaction(doc)
            st.Start()
            try:
                if table:
                    table.SetActiveWorksetId(ws_ids.get(target.get("disc"), original_ws))
                _link_one(doc, target, placement, region)
                st.Commit()
                added.append(target["label"])
                log.info("  + {0}".format(target["label"]))
            except Exception as ex:
                st.RollBack()
                failed.append(target["label"])
                log.error("  {0}: {1}: {2}".format(target["label"], type(ex).__name__, ex))
        t.Commit()
    except Exception:
        if t.HasStarted() and not t.HasEnded():
            t.RollBack()
        raise
    finally:
        if table and original_ws is not None:
            try:
                table.SetActiveWorksetId(original_ws)
            except Exception:
                pass
    return added, failed


def run(app, models, plan, placement, region, log, comment):
    """Open each host in plan, link its targets, save. Returns result rows:
    [host, added, already linked, failed/problem]."""
    by_id = dict((m["id"], m) for m in models)
    rows = []
    hosts = [m for m in models if m["id"] in plan]
    with revit_utils.SuppressWarnings(app):
        for i, host in enumerate(hosts, 1):
            log.info("Linking into {0} of {1}: {2}".format(i, len(hosts), host["label"]))
            try:
                if host.get("cloud"):
                    doc = revit_utils.open_cloud(app, host["cloud"], region)
                else:
                    doc = revit_utils.open_local(app, host["path"], host.get("workshared"))
            except Exception as ex:
                msg = "couldn't open ({0}: {1})".format(type(ex).__name__, ex)
                log.error("  " + msg)
                rows.append([host["label"], "-", "-", msg])
                continue
            try:
                have = existing_in_doc(doc, models)
                targets = [by_id[t] for t in plan[host["id"]] if t not in have]
                already = [by_id[t]["label"] for t in plan[host["id"]] if t in have]
                added, failed = link_into(doc, targets, placement, region, log) if targets else ([], [])
            except Exception as ex:
                doc.Close(False)
                msg = "failed ({0}: {1}); nothing saved".format(type(ex).__name__, ex)
                log.error("  " + msg)
                rows.append([host["label"], "-", "-", msg])
                continue
            problem = revit_utils.save_and_close(doc, comment) if added else None
            if not added:
                doc.Close(False)
            if problem:
                log.error("  " + problem)
            notes = []
            if failed:
                notes.append("failed: " + ", ".join(failed))
            if problem:
                notes.append(problem)
            note = "; ".join(notes)
            rows.append([host["label"], ", ".join(added) or "-", ", ".join(already) or "-",
                         note or "OK"])
    return rows
