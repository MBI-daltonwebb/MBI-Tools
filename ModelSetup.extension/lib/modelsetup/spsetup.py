# -*- coding: utf-8 -*-
"""A setup: which shared parameters to add and how. Pure Python.

Saved as JSON so the same setup can be run on other models later, or shared:

{
  "version": 1,
  "shared_parameter_file": "S:\\Standards\\Firm_SharedParameters.txt",
  "category_names": {"OST_Doors": "Doors", ...},       # labels, for showing only
  "parameters": [
    {"guid": "5f6b...", "name": "Room_Code", "datatype": "TEXT",
     "instance": true, "categories": ["OST_Doors", "OST_Rooms"],
     "group": "autodesk.parameter.group:identityData-1.0.0",
     "group_label": "Identity Data"}
  ]
}

Categories are stored by their built-in name (OST_Doors) so a setup works in
any model, whatever the Revit language.
"""
import io
import json

from . import spfile

VERSION = 1


def new_setup(sp_path):
    return {"version": VERSION, "shared_parameter_file": sp_path or u"",
            "category_names": {}, "parameters": []}


def add_set(setup, params, instance, categories, group, group_label, category_names=None):
    """Add params (from spfile) with one set of settings. A parameter that's
    already in the setup gets the new categories added; its group stays.
    Returns problems (a parameter already set as instance and now as type)."""
    problems = []
    by_guid = dict((p["guid"], p) for p in setup["parameters"])
    cats = _unique(categories)
    for p in params:
        have = by_guid.get(p["guid"])
        if have is not None:
            if have["instance"] != bool(instance):
                problems.append(u"{0} is already in the setup as {1}; left as it was.".format(
                    p["name"], kind_label(have["instance"]).lower()))
                continue
            have["categories"] = _unique(have["categories"] + cats)
            continue
        item = {"guid": p["guid"], "name": p["name"], "datatype": p.get("datatype", u""),
                "instance": bool(instance), "categories": list(cats),
                "group": group or u"", "group_label": group_label or u""}
        setup["parameters"].append(item)
        by_guid[item["guid"]] = item
    if category_names:
        setup.setdefault("category_names", {}).update(category_names)
    return problems


def _unique(items):
    seen, out = set(), []
    for i in items:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


def kind_label(instance):
    return u"Instance" if instance else u"Type"


def validate(setup):
    """Problems that make a setup unusable (empty list = fine)."""
    if not isinstance(setup, dict):
        return [u"Not a setup file."]
    problems = []
    params = setup.get("parameters")
    if not isinstance(params, list) or not params:
        return [u"The setup has no parameters."]
    seen = {}
    for i, p in enumerate(params, 1):
        if not isinstance(p, dict):
            problems.append(u"Parameter {0} can't be read.".format(i))
            continue
        name = p.get("name") or u"Parameter {0}".format(i)
        if not spfile.norm_guid(p.get("guid")):
            problems.append(u"{0}: no valid GUID.".format(name))
        if not p.get("categories"):
            problems.append(u"{0}: no categories.".format(name))
        if "instance" not in p:
            problems.append(u"{0}: instance or type isn't set.".format(name))
        key = (p.get("name") or u"").lower()
        if key in seen and seen[key] != spfile.norm_guid(p.get("guid")):
            problems.append(u"{0} is in the setup twice with different GUIDs.".format(name))
        seen[key] = spfile.norm_guid(p.get("guid"))
    return problems


def normalized(setup):
    """Copy with GUIDs lowercased and instance as a bool."""
    out = dict(setup)
    out["parameters"] = []
    for p in setup.get("parameters", []):
        q = dict(p)
        q["guid"] = spfile.norm_guid(p.get("guid"))
        q["instance"] = bool(p.get("instance"))
        q["categories"] = _unique(list(p.get("categories") or []))
        q.setdefault("group", u"")
        q.setdefault("group_label", u"")
        out["parameters"].append(q)
    out.setdefault("category_names", {})
    out.setdefault("shared_parameter_file", u"")
    return out


def save(path, setup):
    text = json.dumps(setup, indent=2, sort_keys=True, ensure_ascii=False)
    if not isinstance(text, type(u"")):
        text = text.decode("utf-8")
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(text)


def load(path):
    """Read and check a setup file. Raises ValueError with the problems."""
    with io.open(path, "r", encoding="utf-8-sig") as f:
        try:
            setup = json.loads(f.read())
        except ValueError as ex:
            raise ValueError(u"Not a valid setup file ({0}).".format(ex))
    problems = validate(setup)
    if problems:
        raise ValueError(u"\n".join(problems))
    return normalized(setup)


def missing_from_file(setup, file_params):
    """Setup parameters whose GUID isn't in the shared parameter file."""
    have = set(p["guid"] for p in file_params)
    return [p for p in setup["parameters"] if p["guid"] not in have]


def category_label(setup, bic):
    return setup.get("category_names", {}).get(bic) or bic.replace(u"OST_", u"")


def summary_lines(setup):
    """One line per parameter: 'Room_Code: Instance, Identity Data. Doors, Rooms'."""
    out = []
    for p in setup["parameters"]:
        cats = u", ".join(sorted(category_label(setup, c) for c in p["categories"]))
        out.append(u"{0}: {1}, {2}. {3}".format(
            p["name"], kind_label(p["instance"]), p.get("group_label") or u"Other", cats))
    return out
