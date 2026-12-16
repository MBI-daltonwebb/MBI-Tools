# -*- coding: utf-8 -*-
"""Pin link copies in the open model (D87). Revit API.

The only change Links and Coordinates makes, and only to the model that's open: it is
not saved or synced here.
"""
import traceback

from Autodesk.Revit.DB import (CheckoutStatus, ElementId, Transaction, TransactionStatus,
                               WorksharingUtils)

from .csvio import to_text


def _element_id(value):
    try:
        return ElementId(value)
    except Exception:
        return ElementId(int(value))  # api-ok: 2023 fallback


def _owner_problem(doc, eid):
    """Why another user's ownership blocks the change, or None."""
    if not doc.IsWorkshared:
        return None
    try:
        if WorksharingUtils.GetCheckoutStatus(doc, eid) != CheckoutStatus.OwnedByOtherUser:
            return None
    except Exception:
        return None
    owner = u"another user"
    try:
        owner = to_text(WorksharingUtils.GetWorksharingTooltipInfo(doc, eid).Owner) or owner
    except Exception:
        pass
    return u"Owned by {0}; ask them to sync and relinquish, then run again".format(owner)


def pin(doc, ids, log=None):
    """Pin the link copies with these ids. Returns {id: None if pinned, else why not}."""
    out = {}
    tried = []
    t = Transaction(doc, "Pin links")
    t.Start()
    try:
        for iid in ids:
            eid = _element_id(iid)
            inst = doc.GetElement(eid)
            if inst is None:
                out[iid] = u"Not found in the model"
                continue
            problem = _owner_problem(doc, eid)
            if problem:
                out[iid] = problem
                continue
            try:
                inst.Pinned = True
                tried.append(iid)
            except Exception as ex:
                out[iid] = u"Revit refused: {0}".format(to_text(ex))
        status = t.Commit()
    except Exception as ex:
        if t.HasStarted() and not t.HasEnded():
            t.RollBack()
        if log is not None:
            log.error(to_text(traceback.format_exc()))
        for iid in tried:
            out[iid] = u"Change rolled back: {0}".format(to_text(ex))
        return out
    for iid in tried:
        if status != TransactionStatus.Committed:
            out[iid] = u"Change rolled back ({0})".format(to_text(status))
        else:
            inst = doc.GetElement(_element_id(iid))
            stuck = inst is not None and bool(inst.Pinned)
            out[iid] = None if stuck else u"Revit didn't keep the pin"
    return out
