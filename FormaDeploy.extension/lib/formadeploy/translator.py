# -*- coding: utf-8 -*-
"""Translation Copy, Revit side (D90): read the link set, copy each model into the
new Forma folder with its name unchanged, then repoint the copies' links to each other.

Planning and the run record are in translateplan.py (pure, tested).
"""
import os
import shutil
import tempfile

from System import Guid
from Autodesk.Revit.DB import (ExternalFileUtils, FilteredElementCollector,
                               LinkLoadResultType, ModelPathUtils,
                               RevitLinkInstance, RevitLinkType, SaveAsOptions,
                               WorksetConfiguration, WorksharingSaveAsOptions,
                               WorksharingUtils)

from . import aps, config, revit_utils
from . import translateplan as tp
from . import translatereport


class RunError(Exception):
    pass


# --- Reading links -----------------------------------------------------------
# A link added in Revit from Autodesk Docs has no external file reference
# (GetExternalFileReference raises "elemId does not represent an external file
# reference"), so a cloud link is identified, in order, by: its file reference,
# the document of a loaded instance, its external resource reference, or its name.

CLOUD = "cloud"
LOCAL = "local"
NAME = "name"


def _loaded_docs_by_type(doc):
    """Link type id value -> loaded link document, from the placed instances."""
    out = {}
    for inst in FilteredElementCollector(doc).OfClass(RevitLinkInstance):
        try:
            ldoc = inst.GetLinkDocument()
            if ldoc is not None:
                out.setdefault(revit_utils.id_value(inst.GetTypeId()), ldoc)
        except Exception:
            pass
    return out


def _resource_info(lt):
    """Reference information of each external resource of the link type, as dicts."""
    out = []
    try:
        refs = lt.GetExternalResourceReferences()
    except Exception:
        return out
    for pair in refs:
        try:
            info = pair.Value.GetReferenceInformation()
            out.append(dict((str(kv.Key), str(kv.Value)) for kv in info))
        except Exception:
            pass
    return out


def identify_link(doc, lt, loaded_docs):
    """(CLOUD, model_guid, project_guid) | (LOCAL, path, None) | (NAME, name, None)."""
    name = revit_utils.element_name(lt) or "link {0}".format(lt.Id)
    try:
        mp = ExternalFileUtils.GetExternalFileReference(doc, lt.Id).GetAbsolutePath()
        if mp.CloudPath:
            return CLOUD, str(mp.GetModelGUID()), str(mp.GetProjectGUID())
        return LOCAL, ModelPathUtils.ConvertModelPathToUserVisiblePath(mp) or name, None
    except Exception:
        pass
    ldoc = loaded_docs.get(revit_utils.id_value(lt.Id))
    if ldoc is not None:
        try:
            if ldoc.IsModelInCloud:
                model_guid, project_guid = _cloud_ids(ldoc)
                return CLOUD, model_guid, project_guid
            if ldoc.PathName:
                return LOCAL, ldoc.PathName, None
        except Exception:
            pass
    for info in _resource_info(lt):
        ids = tp.guids_from_info(info)
        if ids:
            return CLOUD, ids[0], ids[1]
    return NAME, name, None


def read_links(doc):
    """(cloud_links, local_paths, problems, by_name) for the top-level Revit links of doc.
    cloud_links are (model_guid, project_guid, name) tuples."""
    cloud, local, problems, by_name = [], [], [], []
    loaded = _loaded_docs_by_type(doc)
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        if lt.IsNestedLink:
            continue  # read from the model that links it directly
        name = revit_utils.element_name(lt) or "link {0}".format(lt.Id)
        try:
            kind, a, b = identify_link(doc, lt, loaded)
        except Exception as ex:
            problems.append("couldn't read link {0} ({1}: {2})".format(
                name, type(ex).__name__, ex))
            continue
        if kind == CLOUD:
            cloud.append((a, b, name))
        elif kind == LOCAL:
            local.append(a)
        else:
            by_name.append(name)
    return cloud, local, problems, by_name


def _cloud_ids(doc):
    cp = doc.GetCloudModelPath()
    return str(cp.GetModelGUID()), str(cp.GetProjectGUID())


def _loaded_link_docs(doc, out=None, depth=0):
    """Model key -> link document, for every link loaded under doc (its links, and links
    attached inside those, at any depth). Only what the open model itself shows, not other
    open models."""
    if out is None:
        out = {}
    if depth > 20:
        return out
    for inst in FilteredElementCollector(doc).OfClass(RevitLinkInstance):
        try:
            ldoc = inst.GetLinkDocument()
            if ldoc is None or not ldoc.IsModelInCloud:
                continue
            key = tp.model_key(_cloud_ids(ldoc)[0])
        except Exception:
            continue
        if key not in out:
            out[key] = ldoc
            _loaded_link_docs(ldoc, out, depth + 1)
    return out


def scan_session(app, doc, graph):
    """Read the open host model and every link document loaded under it (attached links
    inside links load too), and mark those as loaded: the copy set is the host, its links,
    and every loaded one (translateplan.copy_set). Returns the host's key."""
    model_guid, project_guid = _cloud_ids(doc)
    root = tp.add_model(graph, model_guid, project_guid, doc.Title)["key"]
    loaded = _loaded_link_docs(doc)
    tp.set_links(graph, root, *read_links(doc))
    while True:
        tp.resolve_names(graph, root)
        todo = [k for k in tp.unscanned(graph, root) if k in loaded]
        if not todo:
            break
        for key in todo:
            tp.set_links(graph, key, *read_links(loaded[key]))
    for key in loaded:
        if key in graph:
            graph[key]["loaded"] = True
    return root


def open_cloud_source(app, project_guid, model_guid, region):
    """Open a source cloud model as it is, all worksets open. The caller never saves or
    syncs it and closes it with Close(False), so the central isn't changed.
    - Not detached: the API refuses ("Detach option is not valid for cloud model").
    - All worksets open: opening a cloud model with CloseAllWorksets crashed Revit 2025
      (journal: "catch SelectedPartitionsForEdit and do decommitDocument", 0xc0000005).
      All-open is what revit_utils.open_cloud uses and is known to work. It also loads
      the links, which reading links needs."""
    return revit_utils.open_cloud(app, {"project_guid": project_guid,
                                        "model_guid": model_guid}, region)


def _finish_cloud_model(doc):
    """Same checks as Deploy (D9): workshared in the cloud, then sync. Returns a problem or None."""
    problem = revit_utils.cloud_worksharing_problem(doc)
    if problem and config.ENABLE_CLOUD_WORKSHARING and doc.CanEnableCloudWorksharing():
        doc.EnableCloudWorksharing()
        problem = revit_utils.cloud_worksharing_problem(doc)
    if problem == "worksharing isn't enabled" and not config.ENABLE_CLOUD_WORKSHARING:
        problem = None
    if problem is None and doc.IsWorkshared:
        try:
            revit_utils.sync_and_relinquish(doc, config.TRANSLATION_SYNC_COMMENT)
        except Exception as ex:
            problem = "sync with the cloud central failed ({0})".format(ex)
    elif problem is None:
        doc.Save()
    return problem


def unloaded_link_names(doc):
    """Cleaned names of the top-level Revit links that aren't loaded in doc."""
    out = []
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        try:
            if not lt.IsNestedLink and not RevitLinkType.IsLoaded(doc, lt.Id):
                out.append(tp.clean_name(revit_utils.element_name(lt)))
        except Exception:
            pass
    return sorted(set(n for n in out if n))


def open_all_worksets(app, cloud, region):
    """Open a cloud model with every workset opened by id (OpenAllWorksets left the link
    types' workset closed in one copy: "this RevitLinkType is in a closed workset")."""
    from System.Collections.Generic import List
    from Autodesk.Revit.DB import OpenOptions, WorksetConfigurationOption, WorksetId
    path = revit_utils.cloud_path(cloud.get("region") or region, cloud["project_guid"],
                                  cloud["model_guid"])
    config_ = WorksetConfiguration(WorksetConfigurationOption.OpenAllWorksets)
    try:
        ids = List[WorksetId]([w.Id for w in WorksharingUtils.GetUserWorksetInfo(path)])
        config_ = WorksetConfiguration(WorksetConfigurationOption.CloseAllWorksets)
        config_.Open(ids)
    except Exception:
        pass
    opts = OpenOptions()
    opts.SetOpenWorksetsConfiguration(config_)
    return app.OpenDocumentFile(path, opts)


def _save_local_copy(app, model, region, folder):
    """Open the source cloud model and save it as a local file in folder (a new central if
    workshared). Returns (path, workshared). Records which links the original had unloaded.
    The source is closed without saving."""
    doc = open_cloud_source(app, model["project_guid"], model["model_guid"], region)
    try:
        model["unloaded_links"] = unloaded_link_names(doc)
        workshared = doc.IsWorkshared
        path = os.path.join(folder, model["name"] + ".rvt")
        opts = SaveAsOptions()
        opts.OverwriteExistingFile = True
        opts.MaximumBackups = 1
        if workshared:
            wso = WorksharingSaveAsOptions()
            wso.SaveAsCentral = True
            opts.SetWorksharingOptions(wso)
        doc.SaveAs(path, opts)
    finally:
        doc.Close(False)
    return path, workshared


def copy_one(app, record, model, log):
    """Copy one source model into the target folder: a temporary local copy, then the same
    steps Deploy uses (open it detached, SaveAsCloudModel). Returns (copy, problem); copy
    is set whenever the cloud model was created, so it's never created twice."""
    target = record["target"]
    region = record["region"]
    folder = tempfile.mkdtemp(prefix="translation_copy_")
    doc = None
    copy = None
    problem = None
    try:
        try:
            local, workshared = _save_local_copy(app, model, region, folder)
        except Exception as ex:
            raise Exception("couldn't save a local copy of the source ({0}: {1})".format(
                type(ex).__name__, ex))
        log.info("  Saved a temporary local copy.")
        doc = revit_utils.open_local_detached(app, local, workshared)
        name = model["name"] + (".rvt" if config.CLOUD_NAME_WITH_EXTENSION else "")
        doc.SaveAsCloudModel(Guid(aps.without_b(config.HUB_ID)),
                             Guid(aps.without_b(target["project_id"])),
                             target["folder_urn"], name)
        model_guid, project_guid = _cloud_ids(doc)
        copy = {"model_guid": tp.model_key(model_guid),
                "project_guid": tp.model_key(project_guid)}
        problem = _finish_cloud_model(doc)
    finally:
        if doc is not None:
            doc.Close(False)
        shutil.rmtree(folder, ignore_errors=True)
    return copy, problem


def relink_one(app, record, model, log):
    """Repoint the copy's top-level links from the originals to their copies, in place
    (LoadFrom keeps placement, visibility overrides and attach/overlay, D8). Links to models
    outside the copy set are unloaded. A link ends up loaded unless it was unloaded in the
    ORIGINAL. Every link a person should look at gets a row in model["report"].
    Returns the number of links that failed."""
    keep_unloaded = set(n.lower() for n in (model.get("unloaded_links") or []))
    if model.get("unloaded_links") is None:
        log.info("  (the original's unloaded links weren't recorded; links are loaded)")
    rows = []
    model["report"] = rows

    def report(link_name, outcome):
        rows.append(tp.report_row(model["name"], link_name, outcome,
                                  tp.loaded_in_original(model, link_name)))

    doc = open_all_worksets(app, model["copy"], record["region"])
    failed = 0
    try:
        loaded = _loaded_docs_by_type(doc)
        for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
            if lt.IsNestedLink:
                continue  # comes from its parent, which is relinked in its own copy
            name = revit_utils.element_name(lt) or "link {0}".format(lt.Id)
            unload = tp.clean_name(name).lower() in keep_unloaded
            try:
                kind, a, _ = identify_link(doc, lt, loaded)
            except Exception as ex:
                failed += 1
                log.error("  {0}: couldn't read the link ({1})".format(name, ex))
                report(name, tp.NOT_IDENTIFIED)
                continue
            if kind == LOCAL:
                log.info("  {0}: not a cloud model, left on the original".format(name))
                report(name, tp.ON_ORIGINAL_LOCAL)
                continue
            if kind == CLOUD:
                guid = tp.model_key(a)
            else:
                # Known only by name: the original with that name (a copy has the same name,
                # so on a rerun this repoints to the same copy, which does no harm).
                guid = tp.key_for_name(record, name)
                if guid is None:
                    log.warn("  {0}: couldn't identify it, left as it is".format(name))
                    report(name, tp.NOT_IDENTIFIED)
                    continue
            try:
                if tp.is_copy_guid(record, guid):
                    note = " already on the copy"  # a rerun: only fix loaded/unloaded
                    if not unload and not RevitLinkType.IsLoaded(doc, lt.Id):
                        lt.Reload()
                        note += ", reloaded"
                else:
                    target = tp.copy_for(record, guid)
                    status = tp.status_of(record, guid)
                    if target is None and status is None:
                        # Outside the copy set: linked here, not in the host model.
                        if RevitLinkType.IsLoaded(doc, lt.Id):
                            lt.Unload(None)
                        log.info("  {0}: not in the copy set, unloaded".format(name))
                        report(name, tp.UNLOADED_OUTSIDE)
                        continue
                    if target is None and status == tp.LEFT_OUT:
                        log.info("  {0}: left out, still the original".format(name))
                        report(name, tp.ON_ORIGINAL_LEFT_OUT)
                        continue
                    if target is None:
                        failed += 1  # its copy isn't made yet; relink again after it is
                        log.error("  {0}: its copy wasn't made, still points at the "
                                  "original".format(name))
                        report(name, tp.RELINK_FAILED)
                        continue
                    path = revit_utils.cloud_path(record["region"], target["project_guid"],
                                                  target["model_guid"])
                    res = lt.LoadFrom(path, WorksetConfiguration())
                    if res.LoadResult != LinkLoadResultType.LinkLoaded:
                        failed += 1
                        log.error("  {0}: relink failed ({1})".format(name, res.LoadResult))
                        report(name, tp.RELINK_FAILED)
                        continue
                    note = " -> copy"
                if unload:
                    if RevitLinkType.IsLoaded(doc, lt.Id):
                        lt.Unload(None)
                    note += " (unloaded, as in the original)"
                    report(name, tp.KEPT_UNLOADED)
                log.info("  {0}{1}".format(name, note))
            except Exception as ex:
                failed += 1
                log.error("  {0}: relink failed ({1}: {2})".format(name, type(ex).__name__, ex))
                report(name, tp.RELINK_FAILED)
        problem = revit_utils.save_and_relinquish(doc, config.TRANSLATION_SYNC_COMMENT)
        if problem:
            failed += 1
            log.error("  " + problem)
    finally:
        doc.Close(False)
    return failed


# --- Run ---------------------------------------------------------------------

def busy_models(app, record):
    """Names of the record's models that are open in Revit, or loaded as a link in an open
    model. Opening one of those again crashed Revit 2025 (I was loaded as a link in P), so
    this checks by cloud GUID and, because a link document's cloud path can't always be
    read, also by name (copies have the same names, so an open copy counts too)."""
    guids, names = set(), set()
    for d in app.Documents:
        try:
            names.add(tp.clean_name(d.Title).lower())
        except Exception:
            pass
        try:
            if d.IsModelInCloud:
                guids.add(tp.model_key(str(d.GetCloudModelPath().GetModelGUID())))
        except Exception:
            pass
    busy = []
    for m in record["models"]:
        if m["status"] == tp.LEFT_OUT:
            continue
        if (m["key"] in guids or (m.get("copy") or {}).get("model_guid") in guids or
                m["name"].lower() in names):
            busy.append(m["name"])
    return busy


def run(app, path, log):
    """Copy what isn't copied yet, then relink what isn't relinked. Safe to run again."""
    record = tp.load(path)
    busy = busy_models(app, record)
    if busy:
        raise RunError("Close every model that has these open or loaded as a link, then run "
                       "step 2 again (opening one that's already loaded crashes Revit):\n\n" +
                       "\n".join(busy))
    log.info("Record: {0}".format(path))
    log.info("Target folder: {0}".format(record["target"].get("label")))

    with revit_utils.SuppressWarnings(app):
        todo = tp.to_copy(record)
        for i, m in enumerate(todo, 1):
            log.info("Copying {0} of {1}: {2}".format(i, len(todo), m["name"]))
            try:
                copy, problem = copy_one(app, record, m, log)
                m["copy"] = copy
                if problem:
                    m["status"] = tp.FAILED
                    m["error"] = "Copied, but " + problem
                    log.error("  " + m["error"])
                else:
                    m["status"] = tp.COPIED
                    m["error"] = None
            except Exception as ex:
                m["status"] = tp.FAILED
                m["error"] = "Copy failed: {0}: {1}".format(type(ex).__name__, ex)
                log.error("  " + m["error"])
            tp.save(record, path)

        todo = tp.to_relink(record)
        for i, m in enumerate(todo, 1):
            log.info("Relinking {0} of {1}: {2}".format(i, len(todo), m["name"]))
            try:
                failed = relink_one(app, record, m, log)
                if failed:
                    m["status"] = tp.FAILED
                    m["error"] = "Relink: {0} problem(s), see the log".format(failed)
                else:
                    m["status"] = tp.DONE
                    m["error"] = None
            except Exception as ex:
                m["status"] = tp.FAILED
                m["error"] = "Relink failed: {0}: {1}".format(type(ex).__name__, ex)
                log.error("  " + m["error"])
            tp.save(record, path)
    report_path = tp.report_path_for(path)
    n = tp.write_report(record, report_path)
    html_path = translatereport.write_html(record, translatereport.html_path_for(path))
    log.info("Link report: {0} link(s) to review: {1} (also {2})".format(
        n, html_path, report_path))
    return record
