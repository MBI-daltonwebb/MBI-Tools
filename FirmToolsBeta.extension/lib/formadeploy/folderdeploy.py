# -*- coding: utf-8 -*-
"""Deploy to Folder: save one local model as a new workshared local central, and verify it.

Same preparation as Deploy Models (deploy.py): a temporary copy with its Revit links
unloaded, opened detached with worksets closed, existing links removed. Then, instead of
SaveAsCloudModel, the model is saved as a central at its "central_path". A source that
isn't workshared gets worksharing (Shared Levels and Grids + its discipline as the default
workset), as Deploy does.
"""
import os

from Autodesk.Revit.DB import (ModelPathUtils, SaveAsOptions, TransmissionData,
                               WorksharingSaveAsOptions)

from . import config, deploy, revit_utils


def _save_as(doc, path, central, overwrite):
    opts = SaveAsOptions()
    opts.OverwriteExistingFile = overwrite
    if central:
        wso = WorksharingSaveAsOptions()
        wso.SaveAsCentral = True
        opts.SetWorksharingOptions(wso)
    doc.SaveAs(path, opts)


def clear_transmitted(path, log):
    """Clear the 'transmitted' flag on a closed central. Returns True if it was set.

    The temporary copy is marked transmitted so its links can be unloaded before opening
    (deploy._copy_with_links_unloaded). A central saved from it keeps the flag, and Revit then
    opens it as a transmitted file without a central location, so the sync fails ("This
    Document does not have a central location"). SaveAsCloudModel clears it; SaveAs doesn't.
    """
    model_path = ModelPathUtils.ConvertUserVisiblePathToModelPath(path)
    data = TransmissionData.ReadTransmissionData(model_path)
    if data is None or not data.IsTransmitted:
        return False
    data.IsTransmitted = False
    TransmissionData.WriteTransmissionData(model_path, data)
    log.info("  Cleared the transmitted flag on the saved central.")
    return True


def save_one(app, job, model, log):
    """Returns (central_path, problem). problem is None when the central is fully set up.

    central_path is returned even when there's a problem, because the file now exists
    and must not be saved again. Raises (nothing saved) if the target already exists.
    """
    path = model["central_path"]
    if os.path.exists(path):
        raise Exception("{0} already exists; it was not overwritten.".format(path))
    folder = os.path.dirname(path)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    copy_path = None
    doc = None
    saved = None
    problem = None
    try:
        source_path = model["source_path"]
        if model.get("source_link_count"):
            copy_path = deploy._copy_with_links_unloaded(
                source_path, model["source_link_count"], log)
            source_path = copy_path
        doc = revit_utils.open_local_detached(app, source_path, model.get("workshared"))
        deploy.remove_existing_links(doc, log, before="saving the local central")

        _save_as(doc, path, central=doc.IsWorkshared, overwrite=False)
        saved = path
        # From here the file exists: report problems instead of raising, so a resumed
        # job knows the central is this model's and doesn't try to save it again.
        if not doc.IsWorkshared and config.ENABLE_CLOUD_WORKSHARING:
            log.info("  Turning on worksharing (the source wasn't workshared).")
            try:
                doc.EnableWorksharing(config.LEVELS_GRIDS_WORKSET, model["disc"])
                _save_as(doc, path, central=True, overwrite=True)
            except Exception as ex:
                problem = "saved, but turning on worksharing failed ({0}: {1})".format(
                    type(ex).__name__, ex)
        model["central_workshared"] = bool(doc.IsWorkshared)

        if problem is None and doc.IsWorkshared:
            if not revit_utils.is_local_central(doc):
                problem = "it was saved, but Revit doesn't report it as its own central"
            else:
                try:
                    revit_utils.relinquish_all(doc)
                except Exception as ex:
                    problem = "saved as central, but relinquishing failed ({0}: {1})".format(
                        type(ex).__name__, ex)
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
    if saved and copy_path:
        try:
            clear_transmitted(saved, log)
        except Exception as ex:
            problem = problem or "saved, but the transmitted flag couldn't be cleared ({0}: {1})" \
                .format(type(ex).__name__, ex)
    return saved, problem
