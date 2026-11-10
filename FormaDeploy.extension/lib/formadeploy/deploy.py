# -*- coding: utf-8 -*-
"""Upload one local model to Forma as a workshared cloud model, and verify it."""
from System import Guid

from . import aps, config, manifest, revit_utils


def upload_one(app, job, model, log):
    """Returns (cloud_info, problem). problem is None when the model is fully set up.

    cloud_info is returned even when there's a problem, because the model
    now exists in Forma and must not be uploaded again.
    """
    folder = manifest.folder_for(job, model)  # fail before the slow open, not after
    doc = revit_utils.open_local_detached(app, model["source_path"], model.get("workshared"))
    try:
        name = model["new_name"] + (".rvt" if config.CLOUD_NAME_WITH_EXTENSION else "")
        doc.SaveAsCloudModel(Guid(aps.without_b(job["hub_id"])),
                             Guid(aps.without_b(folder["project_id"])),
                             folder["folder_urn"], name)

        cp = doc.GetCloudModelPath()
        cloud = {
            "project_guid": str(cp.GetProjectGUID()),
            "model_guid": str(cp.GetModelGUID()),
            "region": job["region"],
        }

        problem = revit_utils.cloud_worksharing_problem(doc)
        if problem and config.ENABLE_CLOUD_WORKSHARING and doc.CanEnableCloudWorksharing():
            log.info("  Turning on cloud worksharing ({0}).".format(problem))
            doc.EnableCloudWorksharing()
            problem = revit_utils.cloud_worksharing_problem(doc)
        if problem == "worksharing isn't enabled" and not config.ENABLE_CLOUD_WORKSHARING:
            problem = None  # not workshared, and the firm said that's fine

        if problem is None and doc.IsWorkshared:
            # A sync only works against a real central, so this also proves the setup.
            try:
                revit_utils.sync_and_relinquish(doc, config.SYNC_COMMENT)
            except Exception as ex:
                problem = "sync with the cloud central failed ({0})".format(ex)
        elif problem is None:
            doc.Save()
    finally:
        doc.Close(False)
    return cloud, problem
