# -*- coding: utf-8 -*-
"""Upgrade one local Revit file (.rte template or .rvt model) to this Revit version.

Opening a file in a newer Revit upgrades it in memory; saving it as a new file
makes the upgrade permanent. The source file is never saved. Local files only.
"""
import os

from Autodesk.Revit.DB import (BasicFileInfo, DetachFromCentralOption, ModelPathUtils,
                               OpenOptions, RelinquishOptions, SaveAsOptions,
                               TransactWithCentralOptions, WorksetConfiguration,
                               WorksetConfigurationOption, WorksharingSaveAsOptions,
                               WorksharingUtils)

from . import audit


def file_info(path):
    """{"version", "workshared"} read from the file without opening it, or {"error"}."""
    try:
        info = BasicFileInfo.Extract(path)
        return {"version": audit._version(info), "workshared": bool(info.IsWorkshared)}
    except Exception as ex:
        return {"error": "{0}: {1}".format(type(ex).__name__, ex)}


def _open(app, path, workshared, run_audit):
    opts = OpenOptions()
    opts.Audit = bool(run_audit)
    if workshared:
        # Detached: the original central is never touched; worksets are kept.
        opts.DetachFromCentralOption = DetachFromCentralOption.DetachAndPreserveWorksets
        opts.SetOpenWorksetsConfiguration(
            WorksetConfiguration(WorksetConfigurationOption.OpenAllWorksets))
    return app.OpenDocumentFile(ModelPathUtils.ConvertUserVisiblePathToModelPath(path), opts)


def upgrade_file(app, item, run_audit=False):
    """item: an upgrade.plan item with action "upgrade". Raises on failure."""
    folder = os.path.dirname(item["path"])
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    doc = _open(app, item["source"], item["workshared"], run_audit)
    try:
        opts = SaveAsOptions()
        opts.OverwriteExistingFile = False
        opts.Compact = True
        opts.MaximumBackups = 1
        if doc.IsWorkshared:
            wso = WorksharingSaveAsOptions()
            wso.SaveAsCentral = True
            opts.SetWorksharingOptions(wso)
        doc.SaveAs(item["path"], opts)
        if doc.IsWorkshared:
            try:
                WorksharingUtils.RelinquishOwnership(doc, RelinquishOptions(True),
                                                     TransactWithCentralOptions())
            except Exception:
                pass
    finally:
        doc.Close(False)
