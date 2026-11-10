# -*- coding: utf-8 -*-
"""Run a job file: upload everything, then relink everything.

No UI in here, so the same code can be driven by the pyRevit buttons today
and by a job file from another system (e.g. a Clarity trigger) later.
Safe to run again on the same job: finished steps are skipped.
"""
from . import config, deploy, manifest, relink, revit_utils


class RunError(Exception):
    pass


def run(app, job_path, log):
    job = manifest.load(job_path)
    log.info("Job: {0}".format(job_path))
    for bldg, folder in sorted(job["folders"].items()):
        log.info("Target{0}: {1}".format(" for " + bldg if bldg else "",
                                         folder.get("label") or folder["folder_urn"]))
    missing = manifest.missing_folders(job)
    if missing:
        raise RunError("No Forma folder for building(s): " + ", ".join(missing))

    to_upload = [m for m in job["models"] if not m.get("cloud")]
    open_paths = revit_utils.open_document_paths(app)
    blocked = [m["old_name"] for m in to_upload
               if revit_utils.norm(m["source_path"]) in open_paths]
    if blocked:
        raise RunError("Close these models in Revit first: " + ", ".join(blocked))

    with revit_utils.SuppressWarnings(app):
        # Phase 1: upload. Everything goes up before any relinking, so it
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

        # Phase 2: relink inside each cloud model.
        to_relink = [m for m in job["models"]
                     if m.get("cloud") and m["status"] != manifest.RELINKED
                     and not m.get("needs_attention")]
        for i, m in enumerate(to_relink, 1):
            log.info("Relinking {0} of {1}: {2}".format(i, len(to_relink), m["new_name"]))
            try:
                doc = revit_utils.open_cloud(app, m["cloud"], job["region"])
                try:
                    items = relink.plan(doc, job["models"])
                    failed = relink.execute(items, job["region"], log)
                    if doc.IsWorkshared:
                        revit_utils.sync_and_relinquish(doc, config.SYNC_COMMENT)
                    else:
                        doc.Save()
                finally:
                    doc.Close(False)
                waiting = [it.link_name for it in items
                           if it.action == relink.SKIP and it.target is not None
                           and not it.target.get("cloud")]
                if failed:
                    m["status"] = manifest.FAILED
                    m["error"] = "{0} link(s) failed to relink; see the log.".format(failed)
                elif waiting:
                    m["status"] = manifest.UPLOADED
                    m["error"] = "Waiting on models that didn't upload: " + ", ".join(waiting)
                else:
                    m["status"] = manifest.RELINKED
                    m["error"] = None
            except Exception as ex:
                m["status"] = manifest.FAILED
                m["error"] = "Relink failed: {0}: {1}".format(type(ex).__name__, ex)
                log.error("{0}: {1}".format(m["new_name"], m["error"]))
            manifest.save(job, job_path)

    done = len([m for m in job["models"] if m["status"] == manifest.RELINKED])
    log.info("Finished: {0} of {1} models fully set up.".format(done, len(job["models"])))
    return job
