# -*- coding: utf-8 -*-
"""Upload one local model to Forma as a workshared cloud model, and verify it."""
import os
import shutil
import tempfile

from System import Guid
from Autodesk.Revit.DB import (ExternalFileReferenceType, FilteredElementCollector,
                               ModelPathUtils, RevitLinkType, Transaction, TransmissionData)

from . import aps, config, manifest, revit_utils


def _copy_with_links_unloaded(path, expected_links, log):
    """Make a temporary copy with Revit links marked unloaded before opening it."""
    fd, copy_path = tempfile.mkstemp(suffix=".rvt", prefix="forma_deploy_")
    os.close(fd)
    try:
        shutil.copyfile(path, copy_path)
        model_path = ModelPathUtils.ConvertUserVisiblePathToModelPath(copy_path)
        data = TransmissionData.ReadTransmissionData(model_path)
        if data is None:
            raise Exception("couldn't read the source model's external reference data")
        unloaded = 0
        for ref_id in data.GetAllExternalFileReferenceIds():
            ref = data.GetLastSavedReferenceData(ref_id)
            if ref.ExternalFileReferenceType == ExternalFileReferenceType.RevitLink:
                data.SetDesiredReferenceData(ref_id, ref.GetPath(), ref.PathType, False)
                unloaded += 1
        if unloaded != expected_links:
            raise Exception("expected {0} Revit link reference(s), found {1}".format(
                expected_links, unloaded))
        data.IsTransmitted = True
        TransmissionData.WriteTransmissionData(model_path, data)
        log.info("  Prepared a temporary copy with {0} Revit link(s) unloaded.".format(
            unloaded))
        return copy_path
    except Exception:
        if os.path.exists(copy_path):
            try:
                os.remove(copy_path)
            except Exception as cleanup_ex:
                log.warn("  Temporary source copy couldn't be removed ({0}: {1}).".format(
                    type(cleanup_ex).__name__, cleanup_ex))
        raise


def remove_existing_links(doc, log, before="the cloud save"):
    """Delete placed top-level Revit links without opening their linked models.

    before: what comes next, for the log ("the cloud save"; Deploy to Folder passes its own).
    """
    link_types = [lt for lt in FilteredElementCollector(doc).OfClass(RevitLinkType)
                  if not lt.IsNestedLink]
    if not link_types:
        log.info("  No existing Revit links to remove.")
        return

    transaction = Transaction(doc, "Remove source model links")
    transaction.Start()
    try:
        for link_type in link_types:
            doc.Delete(link_type.Id)
        transaction.Commit()
    except Exception:
        if transaction.HasStarted() and not transaction.HasEnded():
            transaction.RollBack()
        raise

    remaining = [lt for lt in FilteredElementCollector(doc).OfClass(RevitLinkType)
                 if not lt.IsNestedLink]
    if remaining:
        raise Exception("Could not remove all source Revit links before {0}.".format(before))
    log.info("  Removed {0} existing Revit link(s) before {1}.".format(len(link_types), before))


def upload_one(app, job, model, log):
    """Returns (cloud_info, problem). problem is None when the model is fully set up.

    cloud_info is returned even when there's a problem, because the model
    now exists in Forma and must not be uploaded again.
    """
    folder = manifest.folder_for(job, model)  # fail before the slow open, not after
    copy_path = None
    doc = None
    try:
        source_path = model["source_path"]
        if job.get("link_mode") == manifest.LINK_MODE_REBUILD_SAME_BUILDING:
            if model.get("source_link_count"):
                copy_path = _copy_with_links_unloaded(
                    source_path, model["source_link_count"], log)
                source_path = copy_path
        doc = revit_utils.open_local_detached(app, source_path, model.get("workshared"))
        if job.get("link_mode") == manifest.LINK_MODE_REBUILD_SAME_BUILDING:
            remove_existing_links(doc, log)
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
        try:
            if doc is not None:
                doc.Close(False)
        finally:
            if copy_path and os.path.exists(copy_path):
                try:
                    os.remove(copy_path)
                except Exception as ex:
                    log.warn("  Temporary source copy couldn't be removed ({0}: {1}).".format(
                        type(ex).__name__, ex))
    return cloud, problem
