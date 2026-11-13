# -*- coding: utf-8 -*-
"""What to do in one model for each parameter in a setup. Pure Python.

What the model already has is a list of dicts (read in Revit by params.py):
  {"guid": "5f6b..." or None (project parameter), "name": "Room_Code",
   "bound": True/False (False = only in families), "instance": True/False/None,
   "categories": ["OST_Doors", ...]}

Rules (D32):
- Not there at all: add it on the setup's categories that exist in this model.
- There with the same GUID: add any of the setup's categories it's missing,
  keep the ones it already has, keep its group.
- There with the same GUID but type instead of instance (or the other way):
  skip. Revit can only switch it by deleting it, which loses its values.
- Another parameter with the same name (different GUID, or a project
  parameter): skip. Never rename, replace or delete anything.
"""
ADD = "add"
ADD_CATEGORIES = "add categories"
OK = "already there"
SKIP = "skipped"


def plan_parameter(wanted, existing, available=None):
    """wanted: one setup parameter. available: built-in category names that can
    take parameters in this model (None = don't check).
    Returns {"guid", "name", "action", "categories", "missing_categories", "note"}.
    For ADD, categories is what to bind; for ADD_CATEGORIES, what to add."""
    cats = list(wanted["categories"])
    missing = [c for c in cats if available is not None and c not in available]
    cats = [c for c in cats if c not in missing]
    result = {"guid": wanted["guid"], "name": wanted["name"], "action": SKIP,
              "categories": [], "missing_categories": missing, "note": u""}

    same = [e for e in existing if e.get("guid") == wanted["guid"] and e.get("bound")]
    if same:
        have = same[0]
        if bool(have.get("instance")) != bool(wanted["instance"]):
            result["note"] = (u"it's a {0} parameter in this model, the setup says {1}. "
                              u"Revit can only change that by deleting it (losing its "
                              u"values); change it by hand if needed.").format(
                                  _kind(have.get("instance")), _kind(wanted["instance"]))
            return result
        to_add = [c for c in cats if c not in (have.get("categories") or [])]
        result["action"] = ADD_CATEGORIES if to_add else OK
        result["categories"] = to_add
        return result

    clash = [e for e in existing if e.get("guid") != wanted["guid"]
             and (e.get("name") or u"").lower() == wanted["name"].lower()]
    if clash:
        result["note"] = u"a different parameter named '{0}' is already in the model ({1}).".format(
            clash[0].get("name"), describe(clash[0]))
        return result

    if not cats:
        result["note"] = u"none of its categories can take parameters in this model."
        return result
    result["action"] = ADD
    result["categories"] = cats
    return result


def _kind(instance):
    return u"instance" if instance else u"type"


def describe(e):
    if not e.get("guid"):
        what = u"a project parameter"
    else:
        what = u"shared parameter GUID {0}".format(e["guid"])
    if not e.get("bound"):
        what += u", only in families"
    return what


def plan_model(setup, existing, available=None):
    return [plan_parameter(p, existing, available) for p in setup["parameters"]]


def counts(actions):
    out = {ADD: 0, ADD_CATEGORIES: 0, OK: 0, SKIP: 0}
    for a in actions:
        out[a["action"]] = out.get(a["action"], 0) + 1
    return out


def has_changes(actions):
    return any(a["action"] in (ADD, ADD_CATEGORIES) for a in actions)


def describe_action(action, cat_label=None):
    """'Room_Code: add on Doors, Rooms' and the like, for the report."""
    label = cat_label or (lambda c: c.replace(u"OST_", u""))
    cats = u", ".join(sorted(label(c) for c in action["categories"]))
    act = action["action"]
    if act == ADD:
        text = u"add on {0}".format(cats)
    elif act == ADD_CATEGORIES:
        text = u"add categories {0}".format(cats)
    elif act == OK:
        text = u"already there"
    else:
        text = u"skipped: " + action["note"]
    if action.get("missing_categories") and act != SKIP:
        text += u" (not in this model: {0})".format(
            u", ".join(sorted(label(c) for c in action["missing_categories"])))
    return u"{0}: {1}".format(action["name"], text)
