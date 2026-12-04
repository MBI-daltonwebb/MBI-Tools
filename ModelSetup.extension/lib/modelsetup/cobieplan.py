# -*- coding: utf-8 -*-
"""COBie / VA data: plan classification and room values for elements.

Pure Python (no Revit API), unit-tested. The Revit side (still to build) reads
elements and their room from the architectural link, calls plan(), writes the
edits and the exceptions CSV. This only decides.

Crosswalk (the governed lookup, one CSV for the firm, also feeds the ACC
classification import). Columns:
  Source         SEPS (room code -> OmniClass 13) or JSN (equipment -> OmniClass 23)
  Code           the SEPS room code or JSN, e.g. USCL1, M7850
  OmniClass      e.g. 13-51 17 25
  OmniClass Name e.g. Soiled Utility Room, Healthcare
  VA Scope       Yes / No (in the VA FM Data v1.0 scope)
  Status         Approved / Proposed. Only Approved rows are used: a Proposed
                 row is a suggestion (from a person or the in-house agent)
                 waiting for review.

One element is a dict:
  id         element id as text
  kind       ROOM or COMPONENT
  code       the SEPS room code (rooms) or JSN (components); "" if none
  type_id    components only: the type's id (classification goes on the type)
  values     {parameter name: current value as text}; instance and type
             parameters together, a missing parameter is simply absent
  room       components only: {"guid", "number", "name"} of the room found in
             the architectural link, or None when no room was found

Nothing already filled in is overwritten unless overwrite=True: a different
value already there is reported, never replaced (same rule as Model Setup:
never risk losing data).
"""
ROOM = u"room"
COMPONENT = u"component"

SEPS = u"SEPS"
JSN = u"JSN"
APPROVED = u"approved"

INSTANCE = u"instance"
TYPE = u"type"

# Parameter names. To confirm in Revit against the COBie Extension's shared
# parameter file and the VA export profile before the button is built.
DEFAULT_FIELDS = {
    "room_category": u"COBie.Space.Category",       # rooms: "13-xx xx xx: Name"
    "type_category": u"COBie.Type.Category",        # types: "23-xx xx xx: Name"
    "component_space": u"COBie.Component.Space",    # components: room number
    "room_guid": u"VA.Room.GUID",                   # components: arch room GUID
}

# Exception reasons (exceptions CSV).
NO_CODE = u"no SEPS/JSN code"
UNMATCHED = u"code not in crosswalk (approved rows)"
NO_ROOM = u"no room found in the architectural link"
TYPE_CONFLICT = u"instances of one type have different codes"
KEPT = u"different value already there, kept"
NO_PARAM = u"parameter not in model"

EDIT_HEADERS = [u"Element", u"On", u"Parameter", u"Old", u"New"]
EXCEPTION_HEADERS = [u"Element", u"Reason", u"Detail"]
CROSSWALK_HEADERS = [u"Source", u"Code", u"OmniClass", u"OmniClass Name", u"VA Scope", u"Status"]


def _t(value):
    return u"" if value is None else u"{0}".format(value).strip()


def code_key(code):
    """Codes match regardless of case and outer spaces."""
    return _t(code).upper()


def category_text(omniclass, name):
    """COBie category as the COBie Extension writes it: 'Code: Name'."""
    omniclass, name = _t(omniclass), _t(name)
    return u"{0}: {1}".format(omniclass, name) if name else omniclass


def crosswalk_from_rows(rows):
    """CSV rows (dicts) -> (table, problems).

    table: {(source, CODE): {"omniclass", "name", "va"}} from Approved rows.
    problems: text lines. The same approved code mapped two different ways is a
    problem and that code is left out, so it shows up as unmatched, not guessed.
    """
    table, problems, proposed, unset, conflicted = {}, [], 0, 0, set()
    for i, row in enumerate(rows, 2):  # row 1 is the header
        status = _t(row.get(u"Status")).lower()
        if status != APPROVED:
            if status == u"proposed":
                proposed += 1
            elif not status and _t(row.get(u"Code")):
                unset += 1
            continue
        source = _t(row.get(u"Source")).upper()
        code = code_key(row.get(u"Code"))
        oc = _t(row.get(u"OmniClass"))
        if source not in (SEPS, JSN):
            problems.append(u"Row {0}: Source must be SEPS or JSN, not '{1}'".format(i, source))
            continue
        if not code or not oc:
            problems.append(u"Row {0}: Code and OmniClass are both needed".format(i))
            continue
        want = u"13-" if source == SEPS else u"23-"
        if not oc.startswith(want):
            problems.append(u"Row {0}: {1} {2} should map to a {3} code, not {4}".format(
                i, source, code, want.rstrip(u"-"), oc))
            continue
        key = (source, code)
        entry = {"omniclass": oc, "name": _t(row.get(u"OmniClass Name")),
                 "va": _t(row.get(u"VA Scope")).lower() in (u"yes", u"y", u"true", u"1")}
        if key in conflicted:
            continue
        if key in table and table[key]["omniclass"] != oc:
            problems.append(u"Row {0}: {1} {2} is mapped to both {3} and {4}; left out".format(
                i, source, code, table[key]["omniclass"], oc))
            del table[key]
            conflicted.add(key)
            continue
        table[key] = entry
    if proposed:
        problems.append(u"{0} proposed row(s) waiting for review were not used".format(proposed))
    if unset:
        problems.append(u"{0} row(s) with a code but no Status were not used".format(unset))
    return table, problems


NOT_IN_SCOPE = u"not in va scope"
PARENT_ONLY = u"hierarchy parent only"


def starter_rows(entries):
    """OmniClass entries -> crosswalk rows with the SEPS/JSN Code to fill in.

    entries: (omniclass, name, VA requirement) from the crosswalk workbook
    (COBie/classifications/OmniClass to VA COBie Crosswalk.xlsx). Keeps the
    codes in the VA scope, without hierarchy-only parents. Table 13 rows get
    Source SEPS, Table 23 rows JSN. Code and Status are left blank: a row is
    used once someone fills its Code and sets Status to Approved. Copy a row
    when several codes map to one OmniClass class.
    """
    out = []
    for oc, name, requirement in entries:
        oc, req = _t(oc), _t(requirement).lower()
        if not req or req in (NOT_IN_SCOPE, PARENT_ONLY):
            continue
        if oc.startswith(u"13-"):
            source = SEPS
        elif oc.startswith(u"23-"):
            source = JSN
        else:
            continue
        out.append({u"Source": source, u"Code": u"", u"OmniClass": oc,
                    u"OmniClass Name": _t(name), u"VA Scope": u"Yes", u"Status": u""})
    return out


class Plan(object):
    def __init__(self):
        self.edits = []        # (element id, INSTANCE/TYPE, parameter, old, new)
        self.exceptions = []   # (element id, reason, detail)
        self.va = set()        # element ids whose class is in the VA scope

    def edit_rows(self):
        return [list(e) for e in self.edits]

    def exception_rows(self):
        return [list(e) for e in self.exceptions]

    def counts(self):
        out = {u"edits": len(self.edits), u"exceptions": len(self.exceptions),
               u"in VA scope": len(self.va)}
        for _, reason, _ in self.exceptions:
            out[reason] = out.get(reason, 0) + 1
        return out


def _want(plan, element_id, on, values, param, new, overwrite):
    """Add an edit when the value isn't already right."""
    if param not in values:
        plan.exceptions.append((element_id, NO_PARAM, param))
        return
    old = _t(values.get(param))
    if old == new:
        return
    if old and not overwrite:
        plan.exceptions.append((element_id, KEPT, u"{0}: has '{1}', crosswalk says '{2}'".format(
            param, old, new)))
        return
    plan.edits.append((element_id, on, param, old, new))


def plan(elements, table, fields=None, overwrite=False):
    """Elements + crosswalk table -> Plan. Elements are processed in the order
    given, so reports are stable."""
    f = dict(DEFAULT_FIELDS)
    f.update(fields or {})
    p = Plan()
    types = {}  # type id -> {"codes": {CODE: first element id}, "values", "first"}

    for el in elements:
        eid = _t(el.get("id"))
        values = el.get("values") or {}
        code = code_key(el.get("code"))
        if el.get("kind") == ROOM:
            if not code:
                p.exceptions.append((eid, NO_CODE, u""))
                continue
            hit = table.get((SEPS, code))
            if not hit:
                p.exceptions.append((eid, UNMATCHED, u"SEPS {0}".format(code)))
                continue
            if hit["va"]:
                p.va.add(eid)
            _want(p, eid, INSTANCE, values, f["room_category"],
                  category_text(hit["omniclass"], hit["name"]), overwrite)
            continue

        # Component: room on the instance, classification on its type.
        room = el.get("room")
        if room:
            _want(p, eid, INSTANCE, values, f["component_space"], _t(room.get("number")), overwrite)
            _want(p, eid, INSTANCE, values, f["room_guid"], _t(room.get("guid")), overwrite)
        else:
            p.exceptions.append((eid, NO_ROOM, u""))
        tid = _t(el.get("type_id"))
        if not code:
            p.exceptions.append((eid, NO_CODE, u""))
            continue
        t = types.setdefault(tid, {"codes": {}, "values": values, "first": eid})
        t["codes"].setdefault(code, eid)

    for tid in sorted(types, key=lambda k: types[k]["first"]):
        t = types[tid]
        codes = sorted(t["codes"])
        if len(codes) > 1:
            p.exceptions.append((tid, TYPE_CONFLICT, u", ".join(
                u"{0} (e.g. {1})".format(c, t["codes"][c]) for c in codes)))
            continue
        hit = table.get((JSN, codes[0]))
        if not hit:
            p.exceptions.append((tid, UNMATCHED, u"JSN {0}".format(codes[0])))
            continue
        if hit["va"]:
            p.va.add(tid)
        _want(p, tid, TYPE, t["values"], f["type_category"],
              category_text(hit["omniclass"], hit["name"]), overwrite)
    return p
