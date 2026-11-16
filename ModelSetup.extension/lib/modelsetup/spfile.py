# -*- coding: utf-8 -*-
"""Read a Revit shared parameter file (.txt). Pure Python.

The file is tab-separated. Revit saves it as UTF-16; hand-edited copies are
often UTF-8 or ANSI, so all three are read. Columns are found from the
*GROUP / *PARAM header rows, because older files have fewer columns.

    *GROUP  ID  NAME
    GROUP   1   Identity
    *PARAM  GUID  NAME  DATATYPE  DATACATEGORY  GROUP  VISIBLE  DESCRIPTION ...
    PARAM   5f6b...  Room_Code  TEXT    1  1  Code from the brief ...

Only names, GUIDs and data types are in the file. Which categories a
parameter goes on, instance or type, and its Properties group are chosen
in Revit and kept in a setup (see spsetup).
"""
import io
import re

_GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def decode(raw):
    """Bytes of a shared parameter file -> text (UTF-16, UTF-8 or ANSI)."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8")
    # UTF-16 without a BOM: every other byte is zero in plain text.
    if len(raw) > 3 and raw[1:2] == b"\x00" and raw[3:4] == b"\x00":
        return raw.decode("utf-16-le")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def norm_guid(text):
    """'{5F6B...}' -> '5f6b...' (lowercase, no braces). '' if it isn't a GUID."""
    g = (text or u"").strip().strip("{}").lower()
    return g if _GUID.match(g) else u""


def datatype_label(datatype):
    """Short readable data type: 'TEXT' stays, 'autodesk.spec.aec:length-2.0.0' -> 'LENGTH'."""
    dt = (datatype or u"").strip()
    if u":" in dt:
        dt = dt.split(u":", 1)[1]
        dt = re.sub(r"-\d+(\.\d+)*$", u"", dt)
        dt = dt.split(u".")[-1]
    return dt.upper()


def is_yes_no_datatype(datatype):
    """Whether a shared parameter file data type represents a Yes/No parameter."""
    return datatype_label(datatype) in (u"YESNO", u"YES/NO", u"BOOL", u"BOOLEAN")


def parse(text):
    """Text of a shared parameter file -> {"groups": {id: name}, "params": [...],
    "problems": [...]}.

    Each param: {"guid", "name", "datatype", "group", "description", "visible"}.
    Rows that can't be read are listed in problems, not raised.
    """
    groups, params, problems = {}, [], []
    gcols, pcols = None, None
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith(u"#"):
            continue
        cells = line.split(u"\t")
        kind = cells[0].strip()
        if kind == u"*GROUP":
            gcols = dict((c.strip().upper(), i) for i, c in enumerate(cells))
        elif kind == u"*PARAM":
            pcols = dict((c.strip().upper(), i) for i, c in enumerate(cells))
        elif kind == u"GROUP":
            cols = gcols or {u"ID": 1, u"NAME": 2}
            gid, gname = _cell(cells, cols, u"ID"), _cell(cells, cols, u"NAME")
            if gid:
                groups[gid] = gname
        elif kind == u"PARAM":
            cols = pcols or {u"GUID": 1, u"NAME": 2, u"DATATYPE": 3, u"GROUP": 5}
            guid = norm_guid(_cell(cells, cols, u"GUID"))
            name = _cell(cells, cols, u"NAME")
            if not guid or not name:
                problems.append(u"Line {0}: no valid GUID or name.".format(n))
                continue
            params.append({
                "guid": guid,
                "name": name,
                "datatype": _cell(cells, cols, u"DATATYPE"),
                "group": _cell(cells, cols, u"GROUP"),
                "description": _cell(cells, cols, u"DESCRIPTION"),
                "visible": _cell(cells, cols, u"VISIBLE") != u"0",
            })
    for p in params:
        p["group"] = groups.get(p["group"], p["group"])
    problems.extend(_duplicates(params))
    return {"groups": groups, "params": params, "problems": problems}


def _cell(cells, cols, key):
    i = cols.get(key)
    if i is None or i >= len(cells):
        return u""
    return cells[i].strip()


def _duplicates(params):
    out, by_guid, by_name = [], {}, {}
    for p in params:
        by_guid.setdefault(p["guid"], []).append(p)
        by_name.setdefault(p["name"].lower(), []).append(p)
    for guid, ps in sorted(by_guid.items()):
        if len(ps) > 1:
            out.append(u"GUID {0} is used {1} times ({2}).".format(
                guid, len(ps), u", ".join(p["name"] for p in ps)))
    for name, ps in sorted(by_name.items()):
        if len(set(p["guid"] for p in ps)) > 1:
            out.append(u"'{0}' is in the file {1} times with different GUIDs.".format(
                ps[0]["name"], len(ps)))
    return out


def read(path):
    """Parse the file at path."""
    with io.open(path, "rb") as f:
        return parse(decode(f.read()))


def label(param):
    """Checklist text: 'Identity: Room_Code (TEXT)'."""
    dt = datatype_label(param.get("datatype"))
    head = u"{0}: {1}".format(param["group"], param["name"]) if param.get("group") \
        else param["name"]
    return u"{0} ({1})".format(head, dt) if dt else head
