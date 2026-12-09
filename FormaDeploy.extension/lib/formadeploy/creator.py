# -*- coding: utf-8 -*-
"""Workset helper shared by Link Models, Deploy and Deploy to Folder.

Create Models (templates -> centrals) was retired in D95; only ensure_worksets is left.
"""
from Autodesk.Revit.DB import Transaction, Workset, WorksetTable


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
