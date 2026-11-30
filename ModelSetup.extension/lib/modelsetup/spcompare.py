# -*- coding: utf-8 -*-
"""Compare two parsed shared parameter files. Pure Python.

Input: two results from spfile.parse() (or spfile.read()).
Output: {"added", "removed", "changed", "name_only"}

Match strategy: by GUID first (authoritative). Params whose GUID doesn't
match anything on the other side are checked by name — a name hit on the
other side with a different GUID goes into name_only (possible rename or
collision) rather than added/removed.

Fields compared for changed: name, datatype, group, description, visible.
"""

_FIELDS = (u"name", u"datatype", u"group", u"description", u"visible")


def compare(a, b):
    """Compare two spfile.parse() results.

    Returns:
      {
        "added":     [param, ...],       in b, not in a (by GUID, no name match)
        "removed":   [param, ...],       in a, not in b (by GUID, no name match)
        "changed":   [{"param": p_b, "field": str, "old": val, "new": val}, ...]
        "name_only": [{"old": p_a, "new": p_b}],  matched by name, different GUIDs
      }
    """
    a_by_guid = {p[u"guid"]: p for p in a.get(u"params", [])}
    b_by_guid = {p[u"guid"]: p for p in b.get(u"params", [])}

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
                old_val = pa.get(field)
                new_val = pb.get(field)
                if old_val != new_val:
                    changed.append({u"param": pb, u"field": field,
                                    u"old": old_val, u"new": new_val})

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
    return u", ".join(parts) if parts else u"No differences"
