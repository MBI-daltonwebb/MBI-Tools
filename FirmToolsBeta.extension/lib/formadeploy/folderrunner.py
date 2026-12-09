# -*- coding: utf-8 -*-
"""Run a Deploy to Folder job: save every central, then add same-building links.

Mirrors runner.py (Deploy Models) with local centrals instead of cloud models.
Safe to run again on the same job: saved centrals aren't saved twice, and linked
models are skipped.
"""
from . import folderdeploy, folderplan, linker, linkplan, manifest, revit_utils

SYNC_COMMENT = "Deploy to Folder: initial central setup"


class RunError(Exception):
    pass


def run(app, job_path, log):
    job = manifest.load(job_path)
    if not folderplan.is_folder_job(job):
        raise RunError("That's a Deploy Models (Forma) job; use Resume Job for it.")
    placement = job.get("link_placement")
    if placement not in (linker.ORIGIN, linker.SHARED) and \
            linkplan.deployment_missing_links(job["models"], {}):
        raise RunError("This job needs a saved link placement.")
    log.info("Job: {0}".format(job_path))
    for bldg, folder in sorted(job["folders"].items()):
        log.info("Target{0}: {1}".format(" for " + bldg if bldg else "", folder["path"]))
    missing = manifest.missing_folders(job)
    if missing:
        raise RunError("No target folder for building(s): " + ", ".join(missing))

    to_save = [m for m in job["models"] if not m.get("central")]
    open_paths = revit_utils.open_document_paths(app)
    blocked = [m["old_name"] for m in to_save
               if revit_utils.norm(m["source_path"]) in open_paths]
    blocked += [m["new_name"] for m in job["models"]
                if m.get("central") and revit_utils.norm(m["central"]) in open_paths]
    if blocked:
        raise RunError("Close these models in Revit first: " + ", ".join(blocked))

    with revit_utils.SuppressWarnings(app):
        # Phase 1: save every central before any linking.
        for i, m in enumerate(to_save, 1):
            log.info("Saving {0} of {1}: {2} -> {3}".format(
                i, len(to_save), m["old_name"], m["central_path"]))
            try:
                saved, problem = folderdeploy.save_one(app, job, m, log)
                m["central"] = saved
                if problem:
                    m["status"] = folderplan.FAILED
                    m["needs_attention"] = True
                    m["error"] = "Saved, but " + problem + \
                        ". Fix it in Revit, then resume the job from Deploy to Folder."
                    log.error("{0}: {1}".format(m["new_name"], m["error"]))
                else:
                    m["status"] = folderplan.SAVED
                    m["error"] = None
            except Exception as ex:
                m["status"] = folderplan.FAILED
                m["error"] = "Save failed: {0}: {1}".format(type(ex).__name__, ex)
                log.error("{0}: {1}".format(m["old_name"], m["error"]))
            manifest.save(job, job_path)

        # Phase 2: add same-building links (relative paths, Overlay, preferred worksets).
        to_link = [m for m in job["models"]
                   if m.get("central") and m["status"] != folderplan.LINKED
                   and not m.get("needs_attention")]
        lmodels = folderplan.link_models(job["models"])
        for i, m in enumerate(to_link, 1):
            log.info("Linking {0} of {1}: {2}".format(i, len(to_link), m["new_name"]))
            try:
                # Also repairs centrals saved before this fix (resume of an older job).
                folderdeploy.clear_transmitted(m["central"], log)
                doc = revit_utils.open_local(app, m["central"],
                                             m.get("central_workshared", True))
                problem = None
                try:
                    needed = linkplan.deployment_link_worksets(job["models"], m)
                    linker.prune_unused_link_worksets(doc, needed, log)
                    existing = linker.existing_in_doc(doc, lmodels)
                    targets, waiting = folderplan.links_to_add(job["models"], m, existing)
                    if targets and placement not in (linker.ORIGIN, linker.SHARED):
                        raise RunError("No link placement was saved for new links.")
                    added, failed = linker.link_into(
                        doc, targets, placement, job.get("region"), log,
                        only_needed_worksets=True) if targets else ([], [])
                    problem = revit_utils.save_and_relinquish(doc, SYNC_COMMENT)
                finally:
                    doc.Close(False)
                problems = []
                if failed:
                    problems.append("{0} link(s) failed to add; see the log".format(len(failed)))
                if problem:
                    problems.append(problem)
                if problems:
                    m["status"] = folderplan.FAILED
                    m["error"] = "; ".join(problems)
                elif waiting:
                    m["status"] = folderplan.SAVED
                    m["error"] = "Waiting on models that weren't saved: " + ", ".join(waiting)
                else:
                    m["status"] = folderplan.LINKED
                    m["error"] = None
            except Exception as ex:
                m["status"] = folderplan.FAILED
                m["error"] = "Link setup failed: {0}: {1}".format(type(ex).__name__, ex)
                log.error("{0}: {1}".format(m["new_name"], m["error"]))
            manifest.save(job, job_path)

    done = len([m for m in job["models"] if m["status"] == folderplan.LINKED])
    log.info("Finished: {0} of {1} centrals fully set up.".format(done, len(job["models"])))
    return job
