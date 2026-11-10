# -*- coding: utf-8 -*-
"""Create a workshared central model from a Revit template (.rte).

Templates can't be workshared, so each template becomes a new .rvt:
  1. new project from the template, saved to the target path
  2. worksharing on: levels/grids workset + default workset named after the
     discipline (e.g. "MECH")
  3. a LINK_<DISC> workset for every other discipline in the set
  4. saved as central, ownership relinquished, closed
"""
from Autodesk.Revit.DB import (RelinquishOptions, SaveAsOptions, TransactWithCentralOptions,
                               Transaction, Workset, WorksetTable, WorksharingSaveAsOptions,
                               WorksharingUtils)

from . import config


def _save_as(doc, path, central, overwrite):
    opts = SaveAsOptions()
    opts.OverwriteExistingFile = overwrite
    if central:
        wso = WorksharingSaveAsOptions()
        wso.SaveAsCentral = True
        opts.SetWorksharingOptions(wso)
    doc.SaveAs(path, opts)


def ensure_worksets(doc, names):
    """Create any of these user worksets that don't exist. Needs no open transaction."""
    todo = [n for n in names if WorksetTable.IsWorksetNameUnique(doc, n)]
    if not todo:
        return []
    t = Transaction(doc, "Standard worksets")
    t.Start()
    try:
        for n in todo:
            Workset.Create(doc, n)
        t.Commit()
    except Exception:
        t.RollBack()
        raise
    return todo


def create_central(app, item):
    """item: a linkplan.plan_templates item. Raises on failure (the half-made
    file may exist at item['path'])."""
    doc = app.NewProjectDocument(item["template"])
    try:
        _save_as(doc, item["path"], central=False, overwrite=False)
        doc.EnableWorksharing(config.LEVELS_GRIDS_WORKSET, item["disc"])
        ensure_worksets(doc, [w for w in item["worksets"]
                              if w not in (config.LEVELS_GRIDS_WORKSET, item["disc"])])
        _save_as(doc, item["path"], central=True, overwrite=True)
        try:
            WorksharingUtils.RelinquishOwnership(doc, RelinquishOptions(True),
                                                 TransactWithCentralOptions())
        except Exception:
            pass
    finally:
        doc.Close(False)
