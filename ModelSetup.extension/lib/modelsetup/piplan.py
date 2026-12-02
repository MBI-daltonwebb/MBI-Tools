# -*- coding: utf-8 -*-
"""Project Information across models: compare values and plan what to write.

Pure Python (no Revit API), unit-tested. projinfo reads and writes Revit; this
only decides. Used by the Project Info button (window and runner).

One model's parameters are {key: param}; param is a dict:
  key       "bip:PROJECT_NAME" (built-in), "guid:<guid>" (shared) or
            "name:<name>" (project parameter: only its name can match it)
  name      as Revit shows it
  kind      BUILTIN, SHARED or PROJECT
  spec      TEXT, YESNO, INTEGER, NUMBER or OTHER
  value     the value as text ("" when empty)
  readonly  True when Revit won't let it be set

Edits are {key: {"name", "kind", "spec", "value"}}: the value to write to that
parameter in every model chosen.
"""
BUILTIN = u"built-in"
SHARED = u"shared"
PROJECT = u"project"

TEXT = u"text"
YESNO = u"yes/no"
INTEGER = u"integer"
NUMBER = u"number"
OTHER = u"other"

# What can happen to one parameter in one model.
SET = u"set"
SAME = u"already set"
MISSING = u"not in model"
READONLY = u"read-only"
BAD = u"bad value"

# Grid row tones (colours in the window).
TONE_SAME = u"same"
TONE_DIFFERS = u"differs"
TONE_MISSING = u"missing"
TONE_CHANGE = u"change"

MISSING_MARK = u"—"      # parameter not in that model
UNKNOWN_MARK = u"?"           # model not loaded, values not known

# Built-ins first, in the order Revit's Project Information dialog shows them.
BUILTIN_ORDER = [
    u"PROJECT_ORGANIZATION_NAME", u"PROJECT_ORGANIZATION_DESCRIPTION",
    u"PROJECT_BUILDING_NAME", u"PROJECT_AUTHOR", u"PROJECT_ISSUE_DATE",
    u"PROJECT_STATUS", u"CLIENT_NAME", u"PROJECT_ADDRESS", u"PROJECT_NAME",
    u"PROJECT_NUMBER",
]

HEADERS = [u"Model", u"Set", u"Already set", u"Not in model", u"Couldn't set", u"Saved"]

_YES = (u"yes", u"y", u"true", u"1")
_NO = (u"no", u"n", u"false", u"0")


def key_for(kind, ident):
    """The key that matches a parameter across models."""
    ident = u"{0}".format(ident or u"")
    if kind == BUILTIN:
        return u"bip:" + ident
    if kind == SHARED:
        return u"guid:" + ident.strip().lower()
    return u"name:" + ident


def normalize(spec, text):
    """Text as compared: Yes/No spelled one way, numbers without outer spaces.
    Text values are compared exactly (spaces count)."""
    text = u"" if text is None else u"{0}".format(text)
    if spec == YESNO:
        low = text.strip().lower()
        if low in _YES:
            return u"Yes"
        if low in _NO:
            return u"No"
        return text.strip()
    if spec in (INTEGER, NUMBER):
        return text.strip()
    return text


def same(spec, a, b):
    return normalize(spec, a) == normalize(spec, b)


def check_value(spec, text):
    """Why text can't be written to a parameter of this spec, or None.
    Numbers with units are left to Revit (it reads them in project units)."""
    text = u"" if text is None else u"{0}".format(text)
    if spec == TEXT:
        return None
    if spec == YESNO:
        if text.strip().lower() in _YES + _NO:
            return None
        return u"use Yes or No"
    if spec == INTEGER:
        try:
            int(text.strip())
            return None
        except ValueError:
            return u"use a whole number"
    if spec == NUMBER:
        return None if text.strip() else u"a number can't be empty"
    return u"this kind of parameter can't be set here"


def yesno_int(text):
    """1 for Yes, 0 for No (check_value first)."""
    return 1 if text.strip().lower() in _YES else 0


def _order(param):
    kind = param[u"kind"]
    name = param[u"name"].lower()
    if kind == BUILTIN:
        bip = param[u"key"][4:]
        rank = BUILTIN_ORDER.index(bip) if bip in BUILTIN_ORDER else len(BUILTIN_ORDER)
        return (0, rank, name)
    return (1 if kind == SHARED else 2, 0, name)


def rows(models, edits=None):
    """One row per built-in parameter found in any model, and each shared or
    non-shared project parameter found in the host.

    models: [{"label", "params": {key: param} or None (not loaded)}].
    Returns [{"key", "name", "kind", "spec", "values": [text, MISSING_MARK or
    UNKNOWN_MARK per model], "status", "tone", "new"}], built-ins first, then
    host shared parameters, then host project parameters. Rows no model lets you set
    (read-only everywhere) are left out."""
    edits = edits or {}
    host = next((m for m in models if m.get(u"host")), None)
    if host is None and models and not any(u"host" in m for m in models):
        host = models[0]
    first = {}
    for m in models:
        for key, p in (m.get(u"params") or {}).items():
            if p[u"kind"] != BUILTIN and m is not host:
                continue
            if key not in first:
                first[key] = p
    out = []
    for p in sorted(first.values(), key=_order):
        key = p[u"key"]
        values, found, missing, editable = [], [], 0, False
        for m in models:
            params = m.get(u"params")
            if params is None:
                values.append(UNKNOWN_MARK)
                continue
            mp = params.get(key)
            if mp is None:
                values.append(MISSING_MARK)
                missing += 1
                continue
            values.append(mp[u"value"])
            found.append(mp[u"value"])
            if not mp.get(u"readonly"):
                editable = True
        if not editable:
            continue
        differs = len(set(normalize(p[u"spec"], v) for v in found)) > 1
        edit = edits.get(key)
        if edit is not None:
            status, tone = u"Change", TONE_CHANGE
        elif differs:
            status, tone = u"Differs", TONE_DIFFERS
        elif missing:
            status, tone = u"Missing in {0}".format(missing), TONE_MISSING
        else:
            status, tone = u"Same", TONE_SAME
        out.append({u"key": key, u"name": p[u"name"], u"kind": p[u"kind"],
                    u"spec": p[u"spec"], u"values": values, u"status": status,
                    u"tone": tone, u"new": edit[u"value"] if edit is not None else None})
        for field in (u"group", u"group_label"):
            if field in p:
                out[-1][field] = p[field]
    return out


def filter_rows(all_rows, only_differences=False, search=u""):
    """Rows to show: matching the search (name, any value) and, if asked, only
    those that differ, are missing somewhere, or have a change."""
    search = (search or u"").strip().lower()
    out = []
    for r in all_rows:
        if only_differences and r[u"tone"] == TONE_SAME:
            continue
        if search:
            hay = [r[u"name"].lower()] + [u"{0}".format(v).lower() for v in r[u"values"]]
            if r[u"new"] is not None:
                hay.append(r[u"new"].lower())
            if not any(search in h for h in hay):
                continue
        out.append(r)
    return out


def make_edit(row, value):
    """(edit, problem) for setting a grid row to value. problem is a message
    when the value doesn't suit the parameter; edit is None then."""
    problem = check_value(row[u"spec"], value)
    if problem:
        return None, u"{0}: {1}".format(row[u"name"], problem)
    value = normalize(row[u"spec"], value) if row[u"spec"] == YESNO else value
    edit = {u"name": row[u"name"], u"kind": row[u"kind"], u"spec": row[u"spec"],
            u"value": value}
    for field in (u"group", u"group_label"):
        if field in row:
            edit[field] = row[field]
    return edit, None


def shared_parameter_setup(edits):
    """Setup entries for shared edits, bound to Project Information as instances."""
    parameters = []
    for key in sorted(edits):
        edit = edits[key]
        if edit.get(u"kind") != SHARED or not key.startswith(u"guid:"):
            continue
        parameter = {
            u"guid": key[5:].strip().lower(),
            u"name": edit[u"name"],
            u"datatype": u"YESNO" if edit[u"spec"] == YESNO else u"",
            u"instance": True,
            u"categories": [u"OST_ProjectInformation"],
            u"group": edit.get(u"group", u""),
            u"group_label": edit.get(u"group_label", u""),
        }
        parameters.append(parameter)
    return {u"version": 1, u"shared_parameter_file": u"",
            u"category_names": {u"OST_ProjectInformation": u"Project Information"},
            u"parameters": parameters}


def plan_model(params, edits):
    """What to do in one model: [{"key", "name", "action", "old", "new", "note"}]
    for every edit, in name order. The model's own parameter decides the spec
    (a project parameter matched by name may be a different type)."""
    out = []
    for key in sorted(edits, key=lambda k: edits[k][u"name"].lower()):
        e = edits[key]
        a = {u"key": key, u"name": e[u"name"], u"old": u"", u"new": e[u"value"],
             u"note": u""}
        p = params.get(key)
        if p is None:
            a[u"action"] = MISSING
        else:
            a[u"old"] = p[u"value"]
            problem = check_value(p[u"spec"], e[u"value"])
            if same(p[u"spec"], p[u"value"], e[u"value"]):
                a[u"action"] = SAME
            elif p.get(u"readonly"):
                a[u"action"] = READONLY
            elif problem:
                a[u"action"], a[u"note"] = BAD, problem
            else:
                a[u"action"] = SET
                a[u"spec"] = p[u"spec"]
        out.append(a)
    return out


def linked_write_preview(params):
    """Treat linked-copy read-only flags as unknown for source-model planning.

    The runner checks actual writability again after opening the source model.
    """
    if params is None:
        return None
    return dict((key, dict(param, readonly=False)) for key, param in params.items())


def to_set(actions):
    return [a for a in actions if a[u"action"] == SET]


def needs_model_open(params, edits, add_missing_shared=False):
    """Whether writing requires opening a model with the values currently known."""
    if params is None:
        return True
    actions = plan_model(params, edits)
    if to_set(actions):
        return True
    if add_missing_shared:
        return any(a[u"action"] == MISSING and
                   edits[a[u"key"]].get(u"kind") == SHARED for a in actions)
    return False


def describe(action):
    """One log line for an action (and its result, if it was tried)."""
    a = action
    if a[u"action"] == SET:
        line = u"{0}: '{1}' -> '{2}'".format(a[u"name"], a[u"old"], a[u"new"])
    elif a[u"action"] == SAME:
        line = u"{0}: already '{1}'".format(a[u"name"], a[u"old"])
    elif a[u"action"] == BAD:
        line = u"{0}: not set, {1}".format(a[u"name"], a[u"note"])
    else:
        line = u"{0}: {1}".format(a[u"name"], a[u"action"])
    if a.get(u"binding_added"):
        line += u" (shared parameter added)"
    if a.get(u"result"):
        line += u" ({0})".format(a[u"result"])
    return line


def report_row(label, actions, saved):
    """A row of the summary table (HEADERS)."""
    def names(pred):
        return u", ".join(a[u"name"] for a in actions if pred(a)) or u"-"

    def done(a):
        return (a[u"action"] == SET and a.get(u"result", u"set") == u"set") or \
            a.get(u"binding_added")

    def failed(a):
        return (a[u"action"] in (READONLY, BAD) or
                (a[u"action"] == SET and a.get(u"result", u"set") != u"set") or
                (a[u"action"] == MISSING and
                 a.get(u"result", u"").startswith(u"failed")))

    return [label, names(done),
            names(lambda a: a[u"action"] == SAME and not a.get(u"binding_added")),
            names(lambda a: a[u"action"] == MISSING and
                  not a.get(u"result", u"").startswith(u"failed")),
            names(failed), saved]


def summary(models, edits, chosen):
    """Lines describing what Write would do, for the confirmation popup.
    chosen: labels of the models to write to."""
    lines = []
    for m in models:
        if m[u"label"] not in chosen:
            continue
        if m.get(u"params") is None:
            lines.append(u"{0}: not loaded, checked when it's opened".format(m[u"label"]))
            continue
        actions = plan_model(m[u"params"], edits)
        n_set = len(to_set(actions))
        n_missing = len([a for a in actions if a[u"action"] == MISSING])
        n_bad = len([a for a in actions if a[u"action"] in (BAD, READONLY)])
        bits = [u"{0} to set".format(n_set)]
        if n_missing:
            bits.append(u"{0} not in model".format(n_missing))
        if n_bad:
            bits.append(u"{0} can't be set".format(n_bad))
        lines.append(u"{0}: {1}".format(m[u"label"], u", ".join(bits)))
    return lines


def csv_rows(grid_rows, labels):
    """Header + rows for a CSV export of the grid."""
    out = [[u"Parameter", u"Kind", u"Status", u"New value"] + list(labels)]
    for r in grid_rows:
        out.append([r[u"name"], r[u"kind"], r[u"status"],
                    r[u"new"] if r[u"new"] is not None else u""] + list(r[u"values"]))
    return out
