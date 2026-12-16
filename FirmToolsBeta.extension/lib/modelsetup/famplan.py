# -*- coding: utf-8 -*-
"""Family Batch: rules for changing a folder of families, and what they'd do to one
family. Pure Python.

Rules (saved as .json so a run can be repeated):
  {"version": 1, "sp_file": path to the shared parameter file (for "add"),
   "add": [{"guid", "name", "instance": bool, "group_id", "group_label",
            "value" (optional: written once the parameter is added)}],
   "rename": [{"from", "to"}], "remove": [name, ...],
   "formulas": [{"name", "formula"}], "values": [{"name", "value"}], "purge": bool}
A value is written to every type of the family, as text the way it's typed in Revit:
"Acme", "600 mm", "2' 6\"", "Yes", or a material's name.
A family's parameters (read by famedit.family_params):
  [{"name", "guid" (lower case, "" if not shared), "instance": bool, "formula"}]
Actions are done in this order: add, rename, formulas, values, remove, purge.
"""
import io
import json
import ntpath
import re

from . import shared  # noqa: F401  (puts modelaudit on the path)
from modelaudit.csvio import to_text

VERSION = 1
ADD, RENAME, FORMULA, VALUE, REMOVE, PURGE = (u"add", u"rename", u"formula", u"value",
                                              u"remove", u"purge")
ORDER = (ADD, RENAME, FORMULA, VALUE, REMOVE, PURGE)
YES = (u"yes", u"y", u"true", u"1", u"on")
NO = (u"no", u"n", u"false", u"0", u"off")
ARROW = u"=>"

REPORT_HEADERS = ["Family", "Change", "Parameter", "Detail", "Result", "Saved"]


# --- Rules ------------------------------------------------------------------------
def new_rules(sp_file=u""):
    return {"version": VERSION, "sp_file": sp_file, "add": [], "rename": [], "remove": [],
            "formulas": [], "values": [], "purge": False}


def parse_pairs(text):
    """'Old => New; Other => Thing' (or one per line) -> ([(left, right)], [problems])."""
    pairs, problems = [], []
    for part in re.split(u"[;\r\n]+", to_text(text)):
        part = part.strip()
        if not part:
            continue
        if ARROW not in part:
            problems.append(u"No '{0}' in: {1}".format(ARROW, part))
            continue
        left, right = part.split(ARROW, 1)
        left, right = left.strip(), right.strip()
        if not left or not right:
            problems.append(u"Something missing in: {0}".format(part))
            continue
        pairs.append((left, right))
    return pairs, problems


def parse_names(text):
    """'A; B' (or one per line) -> ['A', 'B']."""
    return [p.strip() for p in re.split(u"[;\r\n]+", to_text(text)) if p.strip()]


def validate(rules):
    """Problems that stop a run (empty list = fine)."""
    problems = []
    if rules.get("version") != VERSION:
        problems.append(u"Unknown rules version: {0}".format(rules.get("version")))
    if rules.get("add") and not rules.get("sp_file"):
        problems.append(u"Parameters to add, but no shared parameter file.")
    for a in rules.get("add", []):
        if not a.get("guid") or not a.get("name"):
            problems.append(u"A parameter to add has no GUID or name.")
    tos = [r["to"].lower() for r in rules.get("rename", [])]
    if len(set(tos)) != len(tos):
        problems.append(u"Two renames give the same new name.")
    for v in rules.get("values", []):
        if not v.get("name"):
            problems.append(u"A value has no parameter name.")
    keys = [v["name"].lower() for v in value_rules(rules)]
    if len(set(keys)) != len(keys):
        problems.append(u"Two values for the same parameter.")
    if not any(rules.get(k) for k in ("add", "rename", "remove", "formulas", "values",
                                      "purge")):
        problems.append(u"The rules don't change anything.")
    return problems


def summary_lines(rules):
    out = []
    for a in rules.get("add", []):
        out.append(u"Add shared parameter {0} ({1}, group {2})".format(
            a["name"], u"instance" if a.get("instance") else u"type",
            a.get("group_label") or u"Other"))
    for r in rules.get("rename", []):
        out.append(u"Rename {0} to {1}".format(r["from"], r["to"]))
    for f in rules.get("formulas", []):
        out.append(u"Formula of {0}: {1}".format(f["name"], f["formula"]))
    for v in value_rules(rules):
        out.append(u"Value of {0}: {1}".format(v["name"], v["value"]))
    for n in rules.get("remove", []):
        out.append(u"Remove {0}".format(n))
    if rules.get("purge"):
        out.append(u"Purge unused (nested families, types, materials, patterns...)")
    return out


def save(path, rules):
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(to_text(json.dumps(rules, indent=2, ensure_ascii=False)))


def load(path):
    with io.open(path, "r", encoding="utf-8-sig") as f:
        rules = json.loads(f.read())
    base = new_rules()
    base.update(rules)
    return base


def value_rules(rules):
    """Values to write: those given with added parameters first, then the rest."""
    out = [{"name": a["name"], "value": to_text(a["value"]), "added": True}
           for a in rules.get("add", []) if to_text(a.get("value") or u"").strip()]
    out.extend({"name": v["name"], "value": to_text(v.get("value") or u""), "added": False}
               for v in rules.get("values", []))
    return out


def yes_no(text):
    """'Yes'/'no'/'1'... -> 1 or 0; None if it isn't a yes/no word."""
    t = to_text(text).strip().lower()
    if t in YES:
        return 1
    if t in NO:
        return 0
    return None


def int_value(text):
    """Text for an integer or Yes/No parameter -> int. Raises ValueError."""
    yn = yes_no(text)
    if yn is not None:
        return yn
    t = to_text(text).strip()
    try:
        return int(t)
    except ValueError:
        f = float(t)
        if f != int(f):
            raise ValueError(u"{0} isn't a whole number".format(t))
        return int(f)


# --- One family -------------------------------------------------------------------
def _norm(text):
    return u" ".join(to_text(text).split())


def _act(kind, name, detail, do, note=u"", value=None):
    """value: the new name (rename), the formula (formula) or the value (value)."""
    return {"kind": kind, "name": name, "detail": detail, "do": do, "note": note,
            "value": value}


def plan(rules, params):
    """What the rules do to one family with these parameters."""
    by_name = dict((p["name"].lower(), p) for p in params)
    guids = set(p["guid"] for p in params if p.get("guid"))
    names = set(by_name)  # names as they will be after earlier actions
    out = []

    for a in rules.get("add", []):
        detail = u"{0}, {1}".format(u"instance" if a.get("instance") else u"type",
                                    a.get("group_label") or u"Other")
        if a["guid"].lower() in guids:
            out.append(_act(ADD, a["name"], detail, False, u"already there"))
        elif a["name"].lower() in names:
            out.append(_act(ADD, a["name"], detail, False,
                            u"a different parameter already has this name"))
        else:
            out.append(_act(ADD, a["name"], detail, True))
            names.add(a["name"].lower())

    for r in rules.get("rename", []):
        p = by_name.get(r["from"].lower())
        detail = u"to {0}".format(r["to"])
        if p is None:
            out.append(_act(RENAME, r["from"], detail, False, u"not in this family"))
        elif p.get("guid"):
            out.append(_act(RENAME, r["from"], detail, False,
                            u"shared parameters keep their name (it comes from the file)"))
        elif r["to"].lower() in names and r["to"].lower() != r["from"].lower():
            out.append(_act(RENAME, r["from"], detail, False, u"the new name is taken"))
        else:
            out.append(_act(RENAME, r["from"], detail, True, value=r["to"]))
            names.discard(r["from"].lower())
            names.add(r["to"].lower())

    renamed = dict((r["to"].lower(), r["from"].lower()) for r in rules.get("rename", []))
    for f in rules.get("formulas", []):
        key = f["name"].lower()
        p = by_name.get(renamed.get(key, key)) or by_name.get(key)
        if key not in names:
            out.append(_act(FORMULA, f["name"], f["formula"], False, u"not in this family"))
        elif p is not None and _norm(p.get("formula")) == _norm(f["formula"]):
            out.append(_act(FORMULA, f["name"], f["formula"], False, u"already set"))
        else:
            out.append(_act(FORMULA, f["name"], f["formula"], True, value=f["formula"]))

    formulas = dict((f["name"].lower(), f["formula"]) for f in rules.get("formulas", []))
    add_ok = dict((o["name"].lower(), o["do"] or o["note"] == u"already there")
                  for o in out if o["kind"] == ADD)
    for v in value_rules(rules):
        key = v["name"].lower()
        p = by_name.get(renamed.get(key, key)) or by_name.get(key)
        formula = formulas.get(key, p.get("formula") if p is not None else u"")
        if v["added"] and not add_ok.get(key):
            out.append(_act(VALUE, v["name"], v["value"], False, u"the parameter wasn't added"))
        elif key not in names:
            out.append(_act(VALUE, v["name"], v["value"], False, u"not in this family"))
        elif _norm(formula):
            out.append(_act(VALUE, v["name"], v["value"], False,
                            u"it has a formula, which sets its value"))
        else:
            out.append(_act(VALUE, v["name"], v["value"], True, value=v["value"]))

    for n in rules.get("remove", []):
        p = by_name.get(n.lower())
        if p is None or n.lower() not in names:
            out.append(_act(REMOVE, n, u"", False, u"not in this family"))
            continue
        users = [q["name"] for q in params
                 if q["name"].lower() != n.lower() and q.get("formula") and
                 re.search(u"(?<![\\w])" + re.escape(n) + u"(?![\\w])", q["formula"],
                           re.IGNORECASE)]
        if users:
            out.append(_act(REMOVE, n, u"", False,
                            u"used in the formula of " + u", ".join(sorted(users))))
        else:
            out.append(_act(REMOVE, n, u"", True))
            names.discard(n.lower())

    if rules.get("purge"):
        out.append(_act(PURGE, u"", u"", True))
    return out


def has_changes(actions):
    return any(a["do"] for a in actions)


# --- Paths ------------------------------------------------------------------------
def mirrored_path(source, src_root, out_root):
    """source's path under out_root, keeping its subfolders below src_root."""
    try:
        rel = ntpath.relpath(source, src_root)
    except ValueError:  # another drive
        rel = u".."
    if rel.startswith(u".."):
        rel = ntpath.basename(source)
    return ntpath.join(out_root, rel)


def report_rows(label, actions, saved):
    if not actions:
        return [[label, u"", u"", u"", u"nothing to do", saved]]
    rows = []
    for a in actions:
        result = a.get("result") or (a["note"] if not a["do"] else u"to do")
        rows.append([label, a["kind"], a["name"], a["detail"], result, saved])
    return rows
