# -*- coding: utf-8 -*-
"""Read the Revit warnings of one open model into the record warncheck groups.
Revit API; read-only."""
from . import shared  # noqa: F401
from .csvio import to_text
from formadeploy import revit_utils


def _ids(collection):
    out = []
    try:
        for eid in collection:
            out.append(revit_utils.id_value(eid))
    except Exception:
        pass
    return out


def collect(doc, target, source):
    warnings = []
    for w in doc.GetWarnings():
        try:
            guid = to_text(w.GetFailureDefinitionId().Guid)
        except Exception:
            guid = u""
        try:
            severity = to_text(w.GetSeverity())
        except Exception:
            severity = u""
        warnings.append({"text": to_text(w.GetDescriptionText()), "guid": guid,
                         "severity": severity, "elements": _ids(w.GetFailingElements()),
                         "additional": _ids(w.GetAdditionalElements())})
    return {"label": target["label"], "source": source, "warnings": warnings}


def element_ids(numbers):
    """ElementIds for these numbers, as a .NET List (for Selection.SetElementIds)."""
    from Autodesk.Revit.DB import ElementId
    from System.Collections.Generic import List
    out = List[ElementId]()
    for n in numbers:
        try:
            out.Add(ElementId(n))
        except Exception:
            out.Add(ElementId(int(n)))
    return out
