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


# Data type names older shared parameter files use. Newer files use spec IDs
# like 'autodesk.spec.aec:length-2.0.0' (see datatype_known).
KNOWN_DATATYPES = (
    u"TEXT", u"MULTILINETEXT", u"INTEGER", u"NUMBER", u"LENGTH", u"AREA", u"VOLUME",
    u"ANGLE", u"SLOPE", u"CURRENCY", u"MASS_DENSITY", u"URL", u"MATERIAL", u"IMAGE",
    u"YESNO", u"FAMILYTYPE",
)
_SPEC_ID = re.compile(r"^autodesk\.spec[\w.]*:[\w.]+-\d+(\.\d+)*$", re.IGNORECASE)


def datatype_known(datatype, file_types=()):
    """Whether Revit is likely to read this data type: one already used in the
    file (file_types), an older-style name, or a spec ID."""
    dt = (datatype or u"").strip()
    if not dt:
        return False
    return dt in file_types or dt.upper() in KNOWN_DATATYPES or bool(_SPEC_ID.match(dt))


# Older-style discipline type names that a Revit-made file is known to use:
# every one appears in the firm standard "Shared Parameters - BKR.txt", which
# Revit opens. A spec ID from a model is only written as one of these (or a
# KNOWN_DATATYPES name); a guessed token could make Revit reject the whole file.
VERIFIED_DISCIPLINE_DATATYPES = (
    u"HVAC_TEMPERATURE", u"PIPING_FLOW", u"HVAC_DUCT_SIZE", u"HVAC_AIR_FLOW",
    u"PIPING_TEMPERATURE", u"PIPE_SIZE", u"HVAC_PRESSURE", u"PIPING_PRESSURE",
    u"ELECTRICAL_CURRENT", u"HVAC_COOLING_LOAD", u"HVAC_VELOCITY", u"HVAC_HEATING_LOAD",
    u"PIPING_VOLUME", u"ELECTRICAL_POWER", u"ELECTRICAL_POTENTIAL",
    u"HVAC_THERMAL_RESISTANCE", u"ELECTRICAL_FREQUENCY",
    u"HVAC_SPECIFIC_HEAT_OF_VAPORIZATION", u"HVAC_POWER", u"HVAC_SPECIFIC_HEAT",
    u"WEIGHT", u"PIPING_DENSITY", u"HVAC_THERMAL_CONDUCTIVITY", u"ELECTRICAL_WATTAGE",
    u"ELECTRICAL_APPARENT_POWER", u"NOOFPOLES", u"LOADCLASSIFICATION",
    u"HVAC_AIRFLOW_DENSITY", u"WEIGHT_PER_UNIT_LENGTH", u"UNIT_WEIGHT",
    u"PIPING_VELOCITY", u"PIPING_SLOPE", u"PIPING_ROUGHNESS", u"PIPE_MASS",
    u"PIPE_INSULATION_THICKNESS", u"PIPE_DIMENSION", u"HVAC_HEAT_GAIN",
    u"HVAC_HEATING_LOAD_DIVIDED_BY_VOLUME", u"HVAC_FACTOR", u"HVAC_ENERGY",
    u"HVAC_DUCT_LINING_THICKNESS", u"HVAC_DUCT_INSULATION_THICKNESS", u"HVAC_DENSITY",
    u"HVAC_AIRFLOW_DIVIDED_BY_COOLING_LOAD",
)
_DISCIPLINE_PREFIX = {u"hvac": u"HVAC", u"piping": u"PIPING", u"electrical": u"ELECTRICAL"}
# Spec names whose older name doesn't follow DISCIPLINE_CAMEL_CASE.
_SPEC_EXCEPTIONS = {
    u"piping:pipesize": u"PIPE_SIZE",
    u"piping:pipeinsulationthickness": u"PIPE_INSULATION_THICKNESS",
    u"piping:pipedimension": u"PIPE_DIMENSION",
    u"piping:mass": u"PIPE_MASS",
    u"electrical:loadclassification": u"LOADCLASSIFICATION",
    u"aec:numberofpoles": u"NOOFPOLES",
    u"spec:spec.int64": u"INTEGER",
    u"spec:spec.int32": u"INTEGER",
    u"spec:spec.double": u"NUMBER",
}


def _camel_to_upper_snake(text):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", u"_", text).upper()


def _spec_to_token(dt):
    """'autodesk.spec.aec.piping:pipeSize-2.0.0' -> 'PIPE_SIZE' (a candidate, unchecked)."""
    namespace, _, spec = dt.partition(u":")
    spec = re.sub(r"-\d+(\.\d+)*$", u"", spec)
    discipline = namespace.split(u".")[-1].lower()
    key = u"{0}:{1}".format(discipline, spec.lower())
    if key in _SPEC_EXCEPTIONS:
        return _SPEC_EXCEPTIONS[key]
    name = _camel_to_upper_snake(spec.split(u".")[-1])
    if discipline in _DISCIPLINE_PREFIX:
        return u"{0}_{1}".format(_DISCIPLINE_PREFIX[discipline], name)
    return name


def shared_file_datatype(datatype, file_types=()):
    """Convert a Revit spec ID to a shared-parameter-file datatype token.

    Returns None when there's no token known to be safe: Revit may reject the
    entire file when it meets a type token it doesn't support. A token is safe
    when it's a KNOWN_DATATYPES name, in VERIFIED_DISCIPLINE_DATATYPES, or
    already used in the open file (file_types).
    """
    dt = (datatype or u"").strip()
    if not dt:
        return None
    if not dt.lower().startswith(u"autodesk."):
        return dt
    label = datatype_label(dt)
    aliases = {u"STRING": u"TEXT", u"BOOL": u"YESNO", u"BOOLEAN": u"YESNO",
               u"YES/NO": u"YESNO", u"INT": u"INTEGER"}
    if label in aliases:
        return aliases[label]
    if label in KNOWN_DATATYPES:
        return label
    token = _spec_to_token(dt)
    if token in KNOWN_DATATYPES or token in VERIFIED_DISCIPLINE_DATATYPES or \
            token in file_types:
        return token
    return None


def is_family_type(datatype):
    """Family Type parameters need a DATACATEGORY, which only Revit's own
    editor can set."""
    dt = (datatype or u"").strip().lower()
    return dt == u"familytype" or u"familytype" in dt.replace(u"_", u"")


def is_yes_no_datatype(datatype):
    """Whether a shared parameter file data type represents a Yes/No parameter."""
    return datatype_label(datatype) in (u"YESNO", u"YES/NO", u"BOOL", u"BOOLEAN")


def parse(text):
    """Text of a shared parameter file -> {"groups": {id: name}, "params": [...],
    "problems": [...], "skipped_lines": [line numbers of PARAM rows not read]}.

    Each param: {"guid", "name", "datatype", "group", "description", "visible",
    "datacategory", "usermodifiable", "hidewhennoeditable"}. The last three are
    kept as text so spwrite can put them back unchanged: DATACATEGORY is the
    category of a Family Type parameter; USERMODIFIABLE 0 locks a parameter.
    Older files without those columns get Revit's defaults ("", "1", "0").
    Names and descriptions are kept exactly (spaces included).

    Also in the result, so a save can give back what was read:
      "meta": the *META header and META row cells (e.g. VERSION/MINVERSION, 2/1);
      "extra_columns": *PARAM columns this module doesn't know, in file order;
                       each param then has "extra": {column: value}.
    Rows that can't be read are listed in problems, not raised. A parameter
    pointing at a group ID that isn't listed gets group "" (so it can't be
    saved until it's put in a group); groups sharing a name get " (ID n)"
    added so they stay apart. Both are reported in problems.
    """
    groups, params, problems, skipped = {}, [], [], []
    group_line = {}
    gcols, pcols = None, None
    meta = None
    extra_columns = []
    # Revit separates rows with CRLF. splitlines() would also split on characters
    # that can sit inside a description (U+2028, U+0085, form feed...) and cut the
    # row short. A file with old-style CR-only line breaks has no LF at all:
    # split that on CR, or it would read as one line and no parameters.
    rows = text.split(u"\r") if (u"\n" not in text and u"\r" in text) else text.split(u"\n")
    for n, line in enumerate(rows, 1):
        line = line.rstrip(u"\r")
        if not line.strip() or line.startswith(u"#"):
            continue
        cells = line.split(u"\t")
        kind = cells[0].strip()
        if kind == u"*META":
            meta = {"header": [c.strip() for c in cells[1:]], "values": []}
        elif kind == u"META":
            meta = meta or {"header": [], "values": []}
            meta["values"] = [c.strip() for c in cells[1:]]
        elif kind == u"*GROUP":
            gcols = dict((c.strip().upper(), i) for i, c in enumerate(cells))
        elif kind == u"*PARAM":
            pcols = dict((c.strip().upper(), i) for i, c in enumerate(cells))
            extra_columns = [c.strip() for c in cells[1:]
                             if c.strip() and c.strip().upper() not in KNOWN_PARAM_COLUMNS]
        elif kind == u"GROUP":
            cols = gcols or {u"ID": 1, u"NAME": 2}
            gid, gname = _cell(cells, cols, u"ID"), _cell(cells, cols, u"NAME")
            if gid:
                if gid in groups:
                    problems.append(u"Line {0}: group ID {1} is listed twice ('{2}' and "
                                    u"'{3}'); the second is used.".format(
                                        n, gid, groups[gid], gname))
                groups[gid] = gname
                group_line[gid] = n
        elif kind == u"PARAM":
            cols = pcols or {u"GUID": 1, u"NAME": 2, u"DATATYPE": 3, u"DATACATEGORY": 4,
                             u"GROUP": 5}
            guid = norm_guid(_cell(cells, cols, u"GUID"))
            name = _cell(cells, cols, u"NAME", strip=False)
            if not guid or not name.strip():
                problems.append(u"Line {0}: no valid GUID or name.".format(n))
                skipped.append(n)
                continue
            params.append({
                "guid": guid,
                "name": name,
                "datatype": _cell(cells, cols, u"DATATYPE"),
                "group": _cell(cells, cols, u"GROUP"),
                "description": _cell(cells, cols, u"DESCRIPTION", strip=False),
                "visible": _cell(cells, cols, u"VISIBLE") != u"0",
                "datacategory": _cell(cells, cols, u"DATACATEGORY"),
                "usermodifiable": _cell(cells, cols, u"USERMODIFIABLE") or u"1",
                "hidewhennoeditable": _cell(cells, cols, u"HIDEWHENNOEDITABLE") or u"0",
                "hidewhennovalue": _cell(cells, cols, u"HIDEWHENNOVALUE") or u"0",
                "extra": dict((c, _cell(cells, pcols, c.upper(), strip=False))
                              for c in extra_columns),
                "_line": n,
            })
    for gid in sorted(groups, key=_id_key):
        if not groups[gid].strip():
            # A blank name can't be selected (so not renamed or deleted) and
            # blocks saving; give it one the user can see and change.
            groups[gid] = u"(no name, ID {0})".format(gid)
            problems.append(u"Line {0}: group ID {1} has no name; it's shown and saved as "
                            u"'{2}'. Rename it.".format(group_line.get(gid, u"?"), gid,
                                                        groups[gid]))
    _unique_group_names(groups, group_line, problems)
    for p in params:
        gid = p["group"]
        if gid in groups:
            p["group"] = groups[gid]
        else:
            problems.append(u"Line {0}: '{1}' points to group ID {2}, which isn't in the "
                            u"group list. Put it in a group before saving.".format(
                                p["_line"], p["name"], gid or u"(blank)"))
            p["group"] = u""
        del p["_line"]
    problems.extend(_duplicates(params))
    # Safety net: every PARAM row in the text must be read or listed as skipped.
    # If a row hides inside another (e.g. a stray CR), or a future reader change
    # loses rows, saving would drop them without a word.
    unread = len(_PARAM_ROW.findall(text)) - len(params) - len(skipped)
    if unread > 0:
        problems.append(u"{0} parameter row(s) in the file couldn't be told apart from "
                        u"other rows (e.g. a line break inside a description). Saving "
                        u"would leave them out.".format(unread))
    if extra_columns:
        problems.append(u"Columns this editor doesn't know: {0}. They're kept as they are "
                        u"when saving.".format(u", ".join(extra_columns)))
    return {"groups": groups, "params": params, "problems": problems,
            "skipped_lines": skipped, "unread_rows": max(unread, 0), "meta": meta,
            "extra_columns": extra_columns}


# A PARAM row starts a line (after CR, LF or the start of the text).
_PARAM_ROW = re.compile(u"(?:^|[\r\n])[ ]*PARAM\t")


# *PARAM columns read into named fields. Any other column is kept in "extra".
KNOWN_PARAM_COLUMNS = (u"GUID", u"NAME", u"DATATYPE", u"DATACATEGORY", u"GROUP", u"VISIBLE",
                       u"DESCRIPTION", u"USERMODIFIABLE", u"HIDEWHENNOEDITABLE",
                       u"HIDEWHENNOVALUE")


def _unique_group_names(groups, group_line, problems):
    """Groups that share a name get ' (ID n)' added, so the editor (which knows
    groups by name) doesn't merge their parameters into one group."""
    by_name = {}
    for gid in sorted(groups, key=_id_key):
        by_name.setdefault(groups[gid].lower(), []).append(gid)
    for name, gids in sorted(by_name.items()):
        if len(gids) < 2:
            continue
        first = groups[gids[0]]
        for gid in gids[1:]:
            new = u"{0} (ID {1})".format(groups[gid], gid)
            problems.append(u"Line {0}: group '{1}' (ID {2}) has the same name as ID {3}; "
                            u"it's shown and saved as '{4}' so the two stay apart.".format(
                                group_line.get(gid, u"?"), groups[gid], gid, gids[0], new))
            groups[gid] = new
        groups[gids[0]] = first


def _id_key(gid):
    return (0, int(gid), gid) if gid.isdigit() else (1, 0, gid)


def _cell(cells, cols, key, strip=True):
    i = cols.get(key) if cols else None
    if i is None or i >= len(cells):
        return u""
    return cells[i].strip() if strip else cells[i]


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


# Longest description shown in the checklist; longer ones are cut with "...".
LABEL_DESCRIPTION_CHARS = 60


def label(param):
    """Checklist text: 'Identity: Room_Code (TEXT) [hidden] - Code from the brief'.
    [hidden] when the file says VISIBLE = 0 (users won't see it in Revit); the
    description is on one line and cut short."""
    dt = datatype_label(param.get("datatype"))
    head = u"{0}: {1}".format(param["group"], param["name"]) if param.get("group") \
        else param["name"]
    text = u"{0} ({1})".format(head, dt) if dt else head
    if param.get("visible") is False:
        text += u" [hidden]"
    desc = u" ".join((param.get("description") or u"").split())
    if len(desc) > LABEL_DESCRIPTION_CHARS:
        desc = desc[:LABEL_DESCRIPTION_CHARS - 3].rstrip() + u"..."
    if desc:
        text += u" - " + desc
    return text
