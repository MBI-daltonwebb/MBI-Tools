# -*- coding: utf-8 -*-
"""Run a job file: upload everything, then rebuild links and complete the job.

No UI in here, so the same code can be driven by the pyRevit buttons today
and by a job file from another system (e.g. a Clarity trigger) later.
Safe to run again on the same job: finished steps are skipped.
"""
from . import config, deploy, linker, linkplan, manifest, relink, revit_utils


class RunError(Exception):
    pass


def run(app, job_path, log):
    job = manifest.load(job_path)
    rebuild_links = job.get("link_mode") == manifest.LINK_MODE_REBUILD_SAME_BUILDING
    placement = job.get("link_placement")
    if placement not in (linker.ORIGIN, linker.SHARED):
        existing = {} if rebuild_links else None
        pending = linkplan.deployment_missing_links(job["models"], existing)
        if pending:
            raise RunError("This job needs a saved link placement. Resume Job and choose how "
                           "new links should be placed.")
    log.info("Job: {0}".format(job_path))
    for bldg, folder in sorted(job["folders"].items()):
        log.info("Target{0}: {1}".format(" for " + bldg if bldg else "",
                                         folder.get("label") or folder["folder_urn"]))
    missing = manifest.missing_folders(job)
    if missing:
        raise RunError("No Forma folder for building(s): " + ", ".join(missing))

    for m in manifest.blocked_models(job):
        log.warn("Blocked, skipped: {0}: {1}".format(m["old_name"], m.get("error") or ""))
    to_upload = [m for m in manifest.active_models(job["models"]) if not m.get("cloud")]
    open_paths = revit_utils.open_document_paths(app)
    blocked = [m["old_name"] for m in to_upload
               if revit_utils.norm(m["source_path"]) in open_paths]
    if blocked:
        raise RunError("Close these models in Revit first: " + ", ".join(blocked))

    with revit_utils.SuppressWarnings(app):
        # Phase 1: upload. Everything goes up before any linking, so it
        # doesn't matter which model links which.
        for i, m in enumerate(to_upload, 1):
            log.info("Uploading {0} of {1}: {2} -> {3}".format(
                i, len(to_upload), m["old_name"], m["new_name"]))
            try:
                cloud, problem = deploy.upload_one(app, job, m, log)
                m["cloud"] = cloud
                if problem:
                    m["status"] = manifest.FAILED
                    m["needs_attention"] = True
                    m["error"] = "Uploaded, but " + problem + \
                        ". Fix it in Forma/Revit, then run Resume Job."
                    log.error("{0}: {1}".format(m["new_name"], m["error"]))
                else:
                    m["status"] = manifest.UPLOADED
                    m["error"] = None
            except Exception as ex:
                m["status"] = manifest.FAILED
                m["error"] = "Upload failed: {0}: {1}".format(type(ex).__name__, ex)
                log.error("{0}: {1}".format(m["old_name"], m["error"]))
            manifest.save(job, job_path)

        # Phase 2: add same-building links, or use legacy relinking for older jobs.
        to_process = [m for m in job["models"]
                      if m.get("cloud") and m["status"] != manifest.RELINKED
                      and not m.get("needs_attention")]
        by_key = dict((m["key"], m) for m in manifest.active_models(job["models"]))
        for i, m in enumerate(to_process, 1):
            action = "Linking" if rebuild_links else "Relinking and linking"
            log.info("{0} {1} of {2}: {3}".format(
                action, i, len(to_process), m["new_name"]))
            try:
                doc = revit_utils.open_cloud(app, m["cloud"], job["region"])
                try:
                    if rebuild_links:
                        needed_worksets = linkplan.deployment_link_worksets(job["models"], m)
                        linker.prune_unused_link_worksets(doc, needed_worksets, log)
                        existing = relink.linked_cloud_model_keys(doc, job["models"])
                        failed = 0
                        items = []
                    else:
                        items = relink.plan(doc, job["models"])
                        failed = relink.execute(items, job["region"], log)
                        existing = set(it.target["key"] for it in items if it.target)
                        existing.update(link["key"] for link in m.get("links", [])
                                        if link.get("key"))
                    missing = linkplan.deployment_missing_links(
                        job["models"], {m["key"]: existing}).get(m["key"], [])
                    waiting = []
                    for it in items:
                        if it.action == relink.SKIP and it.target is not None \
                                and not it.target.get("cloud"):
                            waiting.append(it.target["new_name"])
                    targets = []
                    for key in missing:
                        target = by_key[key]
                        if target.get("cloud"):
                            targets.append({"label": target["new_name"],
                                            "cloud": target["cloud"],
                                            "disc": target.get("disc")})
                        else:
                            waiting.append(target["new_name"])
                    if targets and placement not in (linker.ORIGIN, linker.SHARED):
                        raise RunError("No link placement was saved for new links.")
                    if targets and not doc.IsWorkshared:
                        raise Exception("The cloud host isn't workshared; standard link worksets "
                                        "can't be assigned.")
                    added, failed_to_add = linker.link_into(
                        doc, targets, placement, job["region"], log,
                        only_needed_worksets=rebuild_links) if targets else ([], [])
                    if doc.IsWorkshared:
                        revit_utils.sync_and_relinquish(doc, config.SYNC_COMMENT)
                    else:
                        doc.Save()
                finally:
                    doc.Close(False)
                unique_waiting = []
                for label in waiting:
                    if label not in unique_waiting:
                        unique_waiting.append(label)
                problems = []
                if failed:
                    problems.append("{0} link(s) failed to relink".format(failed))
                if failed_to_add:
                    problems.append("{0} missing link(s) failed to add".format(len(failed_to_add)))
                if problems:
                    m["status"] = manifest.FAILED
                    m["error"] = "; ".join(problems) + "; see the log."
                elif unique_waiting:
                    m["status"] = manifest.UPLOADED
                    m["error"] = "Waiting on models that didn't upload: " + \
                        ", ".join(unique_waiting)
                else:
                    m["status"] = manifest.RELINKED
                    m["error"] = None
            except Exception as ex:
                m["status"] = manifest.FAILED
                action = "Link setup" if rebuild_links else "Relink"
                m["error"] = "{0} failed: {1}: {2}".format(
                    action, type(ex).__name__, ex)
                log.error("{0}: {1}".format(m["new_name"], m["error"]))
            manifest.save(job, job_path)

    done = len([m for m in job["models"] if m["status"] == manifest.RELINKED])
    blocked = len(manifest.blocked_models(job))
    log.info("Finished: {0} of {1} models fully set up{2}.".format(
        done, len(job["models"]),
        "; {0} blocked (fix, then Resume Job)".format(blocked) if blocked else ""))
    return job
