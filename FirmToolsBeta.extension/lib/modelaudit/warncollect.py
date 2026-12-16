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
            out.Add(ElementId(int(n)))  # api-ok: 2023 fallback
    return out


def element_label(doc, number):
    """A useful human-readable label for one warning instance."""
    from Autodesk.Revit.DB import ElementId
    try:
        el = doc.GetElement(ElementId(number))
    except Exception:
        try:
            el = doc.GetElement(ElementId(int(number)))  # api-ok: 2023 fallback
        except Exception:
            el = None
    if el is None:
        return u"Element ID {0}".format(number)
    parts = []
    try:
        if el.Category is not None and el.Category.Name:
            parts.append(to_text(el.Category.Name))
    except Exception:
        pass
    try:
        name = revit_utils.element_name(el)
        if name:
            parts.append(to_text(name))
    except Exception:
        pass
    if not parts:
        parts.append(el.GetType().Name)
    return u"{0} - Element ID {1}".format(u" / ".join(parts), number)
