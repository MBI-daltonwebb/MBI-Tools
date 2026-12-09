# -*- coding: utf-8 -*-
"""Warnings: group Revit warnings by type, across models. Pure Python.
(Not called warnings.py: that would hide Python's own warnings module.)

warncollect (Revit API) reads one record per model:
  {"label", "source", "warnings": [warning]}
  warning: {"text", "guid", "severity", "elements": [ids], "additional": [ids]}
  guid is the warning's failure definition (the same for every warning of one type).
"""
import re

from .csvio import to_text

# Common warnings: (text to look for, lower case) -> (short name, what to do).
# First match wins, so the more specific ones come first.
KNOWN = (
    (u"slightly off axis", u"Slightly off axis",
     u"Redraw or rotate it square; off-axis elements cause bad dimensions and views."),
    (u"identical instances in the same place", u"Duplicate instances",
     u"Delete one of each pair; they count twice in schedules."),
    (u"room separation line", u"Room separation line overlap",
     u"Delete the room separation line where a wall already bounds the room."),
    (u"area boundary line", u"Area boundary line overlap",
     u"Delete the extra area boundary line."),
    (u"space separation line", u"Space separation line overlap",
     u"Delete the space separation line where a wall already bounds the space."),
    (u"highlighted walls overlap", u"Walls overlap",
     u"Fix or delete the overlapping wall; one is often a duplicate."),
    (u"highlighted floors overlap", u"Floors overlap",
     u"Fix the floor sketches so they don't overlap."),
    (u"highlighted lines overlap", u"Lines overlap", u"Delete the extra line."),
    (u"not in a properly enclosed region", u"Not enclosed",
     u"Close the boundary, or delete the room/area/space if it isn't needed."),
    (u"multiple rooms are in the same enclosed region", u"Several rooms in one region",
     u"Delete the extra rooms or add a boundary between them."),
    (u"multiple areas are in the same enclosed region", u"Several areas in one region",
     u"Delete the extra areas or add a boundary between them."),
    (u"have duplicate", u"Duplicate values",
     u"Renumber so each Mark or Number is used once."),
    (u"tag is outside of its", u"Tag outside its room/space",
     u"Move the tag into its room or space."),
    (u"joined but do not intersect", u"Joined but not touching",
     u"Unjoin the elements."),
    (u"completely inside another", u"Element inside another",
     u"Delete or fix the element that's inside the other."),
    (u"keep elements joined", u"Can't keep elements joined",
     u"Unjoin them or fix their geometry."),
    (u"insert conflicts with", u"Insert conflicts",
     u"Move or delete the conflicting door/window/opening."),
    (u"is not connected", u"Not connected",
     u"Connect the open end or delete it."),
)

WARNING_HEADERS = ["Model", "Type", "Description", "Severity", "ElementIds", "AdditionalIds",
                   "Source"]
MODEL_HEADERS = ["Model", "Warnings", "Types", "MostCommon", "Source"]
TYPE_HEADERS = ["Type", "Description", "WhatToDo", "Total", "Models"]


def _clean(text):
    return re.sub(r"\s+", u" ", to_text(text)).strip()


def classify(text):
    """(short name, what to do) for a warning text. Unknown ones get the start of
    their first sentence and no advice."""
    low = _clean(text).lower()
    for needle, short, advice in KNOWN:
        if needle in low:
            return short, advice
    first = re.split(r"(?<=[.!?])\s", _clean(text))[0].rstrip(u".")
    if len(first) > 60:
        first = first[:57].rstrip() + u"..."
    return first or u"(no description)", u""


def _key(w):
    return to_text(w.get("guid")).lower() or _clean(w.get("text")).lower()


def group(models):
    """Warning types across models, most common first. Each group:
    {"key", "type", "advice", "text", "count", "elements": [ids], "models": {label: n}}."""
    groups = {}
    for m in models:
        for w in m.get("warnings", []):
            k = _key(w)
            g = groups.get(k)
            if g is None:
                short, advice = classify(w.get("text"))
                g = groups[k] = {"key": k, "type": short, "advice": advice,
                                 "text": _clean(w.get("text")), "count": 0,
                                 "elements": set(), "models": {}}
            g["count"] += 1
            g["models"][m["label"]] = g["models"].get(m["label"], 0) + 1
            g["elements"].update(w.get("elements") or [])
            g["elements"].update(w.get("additional") or [])
    out = list(groups.values())
    for g in out:
        g["elements"] = sorted(g["elements"])
    out.sort(key=lambda g: (-g["count"], g["type"].lower()))
    return out


def model_groups(model):
    """The groups for one model only."""
    return group([model])


def _ids(ids):
    return u"; ".join(to_text(i) for i in ids or [])


def warning_rows(models):
    rows = []
    for m in models:
        for w in m.get("warnings", []):
            rows.append([m["label"], classify(w.get("text"))[0], _clean(w.get("text")),
                         to_text(w.get("severity")), _ids(w.get("elements")),
                         _ids(w.get("additional")), m.get("source") or u""])
    return rows


def model_rows(models, top=3):
    rows = []
    for m in models:
        gs = model_groups(m)
        common = u"; ".join(u"{0} ({1})".format(g["type"], g["count"]) for g in gs[:top])
        rows.append([m["label"], len(m.get("warnings", [])), len(gs), common,
                     m.get("source") or u""])
    return rows


def type_matrix(models):
    """(headers, rows): one row per warning type, one count column per model."""
    labels = [m["label"] for m in models]
    rows = []
    for g in group(models):
        rows.append([g["type"], g["text"], g["advice"], g["count"], len(g["models"])] +
                    [g["models"].get(l, 0) for l in labels])
    return TYPE_HEADERS + labels, rows
