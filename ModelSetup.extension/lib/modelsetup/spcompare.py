# -*- coding: utf-8 -*-
"""Compare two parsed shared parameter files. Pure Python.

Input: two results from spfile.parse() (or spfile.read()).
Output: {"added", "removed", "changed", "name_only"}

Match strategy: by GUID first (authoritative). Params whose GUID doesn't
match anything on the other side are checked by name — a name hit on the
other side with a different GUID goes into name_only (possible rename or
collision) rather than added/removed.

Fields compared for changed: every column of the file (name, datatype, group,
description, visible, datacategory, usermodifiable, hidewhennoeditable) and
any column spfile doesn't know ("extra:<column>"), so comparing a backup with
the saved file shows everything a save changed.

A GUID used more than once in one file is reported in "duplicates" (only the
first of them is compared).
"""

_FIELDS = (u"name", u"datatype", u"group", u"description", u"visible",
           u"datacategory", u"usermodifiable", u"hidewhennoeditable", u"hidewhennovalue")

# Revit's defaults for files that don't have these columns.
_DEFAULTS = {u"usermodifiable": u"1", u"hidewhennoeditable": u"0",
             u"hidewhennovalue": u"0", u"datacategory": u""}


def _value(p, field):
    v = p.get(field)
    if v is None:
        return _DEFAULTS.get(field)
    return v


def _first_by_guid(params, side, duplicates):
    out = {}
    for p in params:
        g = p[u"guid"]
        if g in out:
            duplicates.append({u"side": side, u"guid": g, u"name": p[u"name"],
                               u"first": out[g][u"name"]})
            continue
        out[g] = p
    return out


def compare(a, b):
    """Compare two spfile.parse() results.

    Returns:
      {
        "added":     [param, ...],       in b, not in a (by GUID, no name match)
        "removed":   [param, ...],       in a, not in b (by GUID, no name match)
        "changed":   [{"param": p_b, "field": str, "old": val, "new": val}, ...]
        "name_only": [{"old": p_a, "new": p_b}],  matched by name, different GUIDs
        "duplicates": [{"side": "A"/"B", "guid", "name", "first"}],
      }
    """
    duplicates = []
    a_by_guid = _first_by_guid(a.get(u"params", []), u"A", duplicates)
    b_by_guid = _first_by_guid(b.get(u"params", []), u"B", duplicates)

    a_by_name = {p[u"name"].lower(): p for p in a.get(u"params", [])}
    b_by_name = {p[u"name"].lower(): p for p in b.get(u"params", [])}

    added, removed, changed, name_only = [], [], [], []

    # params in a: removed or changed
    for guid, pa in a_by_guid.items():
        pb = b_by_guid.get(guid)
        if pb is None:
            # check if the name moved to a different GUID
            match = b_by_name.get(pa[u"name"].lower())
            if match and match[u"guid"] != guid:
                name_only.append({u"old": pa, u"new": match})
            else:
                removed.append(pa)
        else:
            for field in _FIELDS:
                old_val = _value(pa, field)
                new_val = _value(pb, field)
                if old_val != new_val:
                    changed.append({u"param": pb, u"field": field,
                                    u"old": old_val, u"new": new_val})
            ea, eb = pa.get(u"extra") or {}, pb.get(u"extra") or {}
            for col in sorted(set(ea) | set(eb)):
                if ea.get(col, u"") != eb.get(col, u""):
                    changed.append({u"param": pb, u"field": u"extra:" + col,
                                    u"old": ea.get(col, u""), u"new": eb.get(col, u"")})

    # params in b not in a: added (unless already captured as name_only)
    name_only_new_guids = {e[u"new"][u"guid"] for e in name_only}
    for guid, pb in b_by_guid.items():
        if guid in a_by_guid:
            continue
        if guid in name_only_new_guids:
            continue
        match = a_by_name.get(pb[u"name"].lower())
        if match and match[u"guid"] != guid:
            # already in name_only from the a-side loop above
            continue
        added.append(pb)

    return {
        u"added": added,
        u"removed": removed,
        u"changed": changed,
        u"name_only": name_only,
        u"duplicates": duplicates,
    }


def summary(result):
    """One-line summary string for display."""
    parts = []
    if result[u"added"]:
        parts.append(u"{0} added".format(len(result[u"added"])))
    if result[u"removed"]:
        parts.append(u"{0} removed".format(len(result[u"removed"])))
    if result[u"changed"]:
        parts.append(u"{0} field change(s)".format(len(result[u"changed"])))
    if result[u"name_only"]:
        parts.append(u"{0} name-only match(es) — review GUIDs".format(len(result[u"name_only"])))
    if result.get(u"duplicates"):
        parts.append(u"{0} duplicate GUID(s)".format(len(result[u"duplicates"])))
    return u", ".join(parts) if parts else u"No differences"
