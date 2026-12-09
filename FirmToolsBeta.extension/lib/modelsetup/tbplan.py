# -*- coding: utf-8 -*-
"""Titleblocks: plan how a model's sheets move onto the standard titleblock family.
Pure Python.

The standard family comes from one .rfa; its family name is the file name. In each model
the .rfa is (re)loaded, then every titleblock on a sheet whose family was picked for
replacing, or is a numbered copy of the standard ("Name1", "Name 2", "Name-3", "Name (2)"),
is switched to the standard family. Titleblocks of other families are reported and left.

A titleblock (read by titleblocks.instances):
  {"id": int, "sheet": "A101 - Floor Plan", "family": name, "type": name,
   "owner": "" or the user who has it checked out}
A sheet (titleblocks.sheets): {"label": "A101 - Floor Plan", "count": titleblocks on it}
"""
import re

from . import shared  # noqa: F401  (puts modelaudit on the path)
from modelaudit.csvio import to_text

STANDARD = u"already standard"  # already on the standard family: nothing to do
SWAP = u"moved"                 # move to the standard family
NO_TYPE = u"no matching type"   # picked, but the standard family has no type to match
NOT_PICKED = u"not picked"      # another family nobody asked to replace: left alone
CHECKED_OUT = u"checked out"    # picked, but another user owns it: left alone
NO_TITLEBLOCK = u"no titleblock"  # a sheet with nothing on it to swap

UPDATED = u"updated with family"            # on the standard, and the family was updated
WOULD_UPDATE = u"would be updated with family"
WOULD_MOVE = u"would be moved"              # Result of a SWAP in Check only

TODO = (SWAP,)

# What happened to the standard family in a model (the "load or update" report row).
FAMILY_UPDATED = u"updated (was already in the model)"
FAMILY_ADDED = u"added (wasn't in the model)"
FAMILY_SAME = u"already up to date"
FAMILY_WOULD_UPDATE = u"would be updated (already in the model)"
FAMILY_WOULD_ADD = u"would be added (not in the model)"

REPORT_HEADERS = ["Model", "Sheet", "Before", "Action", "After", "Result", "Note", "Saved"]

_COPY_SUFFIX = re.compile(u"^[ _.\\-]*\\(?\\d{1,3}\\)?$")


def _key(name):
    return to_text(name).strip().lower()


def standard_name(rfa_path):
    """'C:/x/Titleblock-Firm-30x42.rfa' -> 'Titleblock-Firm-30x42' (Revit names a newly
    loaded family after its file)."""
    name = re.split(u"[\\\\/]", to_text(rfa_path))[-1]
    return name[:-4] if name.lower().endswith(u".rfa") else name


def is_numbered_copy(name, standard):
    """True for 'Firm1', 'Firm 2', 'Firm-3', 'Firm_4', 'Firm (2)' when the standard is 'Firm'.
    The standard itself is not a copy of itself."""
    n, s = _key(name), _key(standard)
    if not s or n == s or not n.startswith(s):
        return False
    return bool(_COPY_SUFFIX.match(n[len(s):]))


def checklist(found, standard):
    """found: {family name: {"models": n, "sheets": n}} -> [(label, name, ticked)] for the
    "which titleblocks should be replaced?" list. The standard family isn't listed (it's
    reloaded anyway). Numbered copies come first, ticked; the rest unticked, by name."""
    rows = []
    for name, use in found.items():
        if _key(name) == _key(standard):
            continue
        copy = is_numbered_copy(name, standard)
        label = u"{0}   [{1} sheet(s) in {2} model(s)]{3}".format(
            name, use.get("sheets", 0), use.get("models", 0),
            u"   (copy of the standard)" if copy else u"")
        rows.append((not copy, _key(name), label, name, copy))
    rows.sort()
    return [(r[2], r[3], r[4]) for r in rows]


def pick_type(old_type, standard_types):
    """The standard type an old titleblock type moves to: the same name, then the same name
    without a copy number ('30x42 2' -> '30x42'), then the only type if there is one.
    None if nothing fits (it's left and reported)."""
    by_key = dict((_key(t), t) for t in standard_types)
    if _key(old_type) in by_key:
        return by_key[_key(old_type)]
    for t in sorted(standard_types, key=lambda x: -len(x)):
        if is_numbered_copy(old_type, t):
            return t
    if len(standard_types) == 1:
        return standard_types[0]
    return None


def unmatched(found_types, standard, standard_types, replace, auto_copies=True, exclude=()):
    """found_types: {(family, type): sheets}. The (family, type) pairs that will be swapped
    but have no automatic match in the standard family, so the user must say where they go.
    Sorted by family, then type."""
    out = [k for k in found_types
           if wanted(k[0], standard, replace, auto_copies, exclude)
           and pick_type(k[1], standard_types) is None]
    return sorted(out, key=lambda k: (_key(k[0]), _key(k[1])))


def type_key(family, type_name):
    return u"{0} : {1}".format(_key(family), _key(type_name))


def wanted(family, standard, replace, auto_copies=True, exclude=()):
    """Should titleblocks of this family move to the standard? exclude: families the user
    unticked, never swapped even when they look like numbered copies."""
    if _key(family) == _key(standard) or _key(family) in set(_key(e) for e in exclude):
        return False
    if _key(family) in set(_key(r) for r in replace):
        return True
    return bool(auto_copies and is_numbered_copy(family, standard))


def plan(standard, standard_types, titleblocks, sheets, replace, auto_copies=True,
         exclude=(), type_map=None):
    """One action per titleblock, plus one per sheet with no titleblock.
    Action: {"sheet", "before", "action", "after", "id", "note"} (+ "result" once run).
    type_map: {type_key(family, type): standard type} chosen by the user; it comes before
    the automatic match.
    """
    type_map = type_map or {}
    counts = dict((s["label"], s.get("count", 0)) for s in sheets)
    actions = []
    for tb in sorted(titleblocks, key=lambda t: (_key(t["sheet"]), t["id"])):
        before = u"{0} : {1}".format(tb["family"], tb["type"])
        note = u""
        if counts.get(tb["sheet"], 1) > 1:
            note = u"{0} titleblocks on this sheet".format(counts[tb["sheet"]])
        a = {"sheet": tb["sheet"], "before": before, "id": tb["id"], "after": u"",
             "note": note, "to_type": None}
        if _key(tb["family"]) == _key(standard):
            a["action"] = STANDARD
        elif not wanted(tb["family"], standard, replace, auto_copies, exclude):
            a["action"] = NOT_PICKED
        elif tb.get("owner"):
            a["action"] = CHECKED_OUT
            a["note"] = u"; ".join(x for x in (note, u"owned by " + tb["owner"]) if x)
        else:
            to_type = type_map.get(type_key(tb["family"], tb["type"])) or \
                pick_type(tb["type"], standard_types)
            if to_type is None:
                a["action"] = NO_TYPE
                a["note"] = u"; ".join(x for x in (note, u"standard types: " +
                                                   u", ".join(standard_types)) if x)
            else:
                a["action"] = SWAP
                a["to_type"] = to_type
                a["after"] = u"{0} : {1}".format(standard, to_type)
        actions.append(a)
    for s in sorted(sheets, key=lambda x: _key(x["label"])):
        if not s.get("count"):
            actions.append({"sheet": s["label"], "before": u"", "action": NO_TITLEBLOCK,
                            "after": u"", "id": None, "note": u"", "to_type": None})
    return actions


def families_to_delete(families, actions, standard):
    """Picked families with nothing left on any sheet once the swaps worked.
    families: {name: titleblocks of it on sheets, before the run}."""
    left = {}
    for a in actions:
        if a["action"] == NO_TITLEBLOCK:
            continue
        fam = a["before"].split(u" : ")[0]
        done = a["action"] == SWAP and not to_text(a.get("result", u"")).startswith(u"failed")
        if not done:
            left[_key(fam)] = left.get(_key(fam), 0) + 1
    return sorted([f for f in families if _key(f) != _key(standard) and not left.get(_key(f))],
                  key=lambda s: s.lower())


def mark_family_update(actions, family_result, check_only=False):
    """After the family step: sheets already on the standard were changed too when the
    family was updated in place, so say so; in Check only, say what would happen."""
    updated = family_result.startswith(FAMILY_UPDATED) or \
        family_result.startswith(FAMILY_WOULD_UPDATE)
    for a in actions:
        if a["action"] == STANDARD and updated:
            a["action"] = WOULD_UPDATE if check_only else UPDATED
        elif a["action"] == SWAP and check_only and not a.get("result"):
            a["result"] = WOULD_MOVE
    return actions


def is_moved(row):
    """A report row for a sheet that was (or would be) moved to the standard family."""
    return row[3] == SWAP and row[5] in (u"done", WOULD_MOVE)


def changed_by_model(rows):
    """[(model, sheets updated with the family, sheets moved)] from report rows, in order."""
    order, counts = [], {}
    for r in rows:
        if r[3] not in (UPDATED, WOULD_UPDATE) and not is_moved(r):
            continue
        if r[0] not in counts:
            order.append(r[0])
            counts[r[0]] = [0, 0]
        counts[r[0]][0 if r[3] in (UPDATED, WOULD_UPDATE) else 1] += 1
    return [(m, counts[m][0], counts[m][1]) for m in order]


def summary(actions):
    """{'swap': 12, 'standard': 30, ...}"""
    out = {}
    for a in actions:
        out[a["action"]] = out.get(a["action"], 0) + 1
    return out


def report_rows(model_label, actions, saved=u"", reload_result=u""):
    rows = []
    if reload_result:
        rows.append([model_label, u"(standard family)", u"", u"load or update", u"",
                     reload_result, u"", saved])
    for a in actions:
        rows.append([model_label, a["sheet"], a["before"], a["action"], a["after"],
                     a.get("result") or u"", a.get("note") or u"", saved])
    return rows
