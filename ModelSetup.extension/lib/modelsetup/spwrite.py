# -*- coding: utf-8 -*-
"""Write a Revit shared parameter file (.txt). Pure Python.

Inverse of spfile.parse(). Input is the same shape spfile.parse() returns:
  {"groups": {id: name}, "params": [...]}

Each param must have: guid, name, datatype, group (name), description, visible.
Group IDs from the input dict are preserved on round-trip; params whose group
name has no matching ID get the next available integer assigned.
"""
import io


_HEADER = u"\r\n".join([
    u"# This is a Revit shared parameter file.",
    u"# Do not edit manually.",
    u"*META\tVERSION\tMINVERSION",
    u"META\t2\t1",
])

_GROUP_HEADER = u"*GROUP\tID\tNAME"
_PARAM_HEADER = (u"*PARAM\tGUID\tNAME\tDATATYPE\tDATACATEGORY\t"
                 u"GROUP\tVISIBLE\tDESCRIPTION\tUSERMODIFIABLE\tHIDEWHENNOEDITABLE")


def _write_guid(guid):
    return u"{{{0}}}".format((guid or u"").upper())


def _build_group_map(groups, params):
    """Return (name_to_id dict, ordered [(id, name)] for writing).

    Preserves IDs from groups dict. Assigns new sequential integers for group
    names that appear in params but have no entry in groups.
    """
    name_to_id = {}
    for gid, gname in groups.items():
        name_to_id[gname] = gid

    used_ids = set(str(gid) for gid in groups.keys())
    next_id = 1

    def _next():
        n = next_id
        while str(n) in used_ids:
            n += 1
        used_ids.add(str(n))
        return str(n)

    ordered = list(groups.items())  # [(id, name)]
    seen_names = set(name_to_id.keys())

    for p in params:
        gname = p.get(u"group") or u""
        if gname and gname not in seen_names:
            new_id = _next()
            name_to_id[gname] = new_id
            ordered.append((new_id, gname))
            seen_names.add(gname)

    return name_to_id, ordered


def serialize(data):
    """{"groups": {id: name}, "params": [...]} -> unicode text of a .txt file.

    Call write() to encode and save to disk.
    """
    groups = data.get(u"groups") or {}
    params = data.get(u"params") or []

    name_to_id, ordered_groups = _build_group_map(groups, params)

    lines = [_HEADER, u"", _GROUP_HEADER]
    for gid, gname in ordered_groups:
        lines.append(u"GROUP\t{0}\t{1}".format(gid, gname))

    lines.append(u"")
    lines.append(_PARAM_HEADER)

    for p in params:
        gname = p.get(u"group") or u""
        gid = name_to_id.get(gname, u"")
        visible = u"0" if not p.get(u"visible", True) else u"1"
        lines.append(u"PARAM\t{0}\t{1}\t{2}\t\t{3}\t{4}\t{5}\t1\t0".format(
            _write_guid(p.get(u"guid") or u""),
            p.get(u"name") or u"",
            p.get(u"datatype") or u"TEXT",
            gid,
            visible,
            p.get(u"description") or u"",
        ))

    lines.append(u"")
    return u"\r\n".join(lines)


def write(path, data):
    """Serialize data and save as UTF-16 LE with BOM (what Revit expects)."""
    text = serialize(data)
    raw = text.encode(u"utf-16-le")
    bom = b"\xff\xfe"
    with io.open(path, u"wb") as f:
        f.write(bom + raw)
