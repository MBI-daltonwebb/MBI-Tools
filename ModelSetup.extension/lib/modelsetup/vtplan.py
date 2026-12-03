# -*- coding: utf-8 -*-
"""View Templates: plan which templates to copy into a model, and what differs.
Pure Python.

A template signature (read by viewtemplates.signature) is a flat dict of setting -> text:
  "View type", "Scale", "Detail level", "Display style", "Discipline", "Phase filter",
  "Not controlled", "View range: <plane>", "Filter: <name>", "Hidden: <category>",
  "Override: <category>". Settings left at Revit's default aren't in it, so a missing
  key means "default". Element ids never appear (they differ between models); names do.
"""
from . import shared  # noqa: F401  (puts modelaudit on the path)
from modelaudit.csvio import to_text

COPY = u"copy"            # not in the model: copy it
REPLACE = u"replace"      # same name, different settings: replace it
SAME = u"same"            # same name, same settings: nothing to do
KEEP = u"keep"            # same name, different settings, and the user said leave them
OTHER_TYPE = u"other type"  # same name but a different kind of view: never replaced

TODO = (COPY, REPLACE)

FILTER_PREFIX = u"Filter: "

REPORT_HEADERS = ["Model", "Template", "Action", "Result", "Differences", "Filters to check",
                  "Saved"]


def _key(name):
    return to_text(name).strip().lower()


def differences(source, target, limit=None):
    """['Scale: here 48, source 96', ...] for every setting that differs, in a stable
    order. limit: at most this many, then '... and N more'."""
    out = []
    for k in sorted(set(source) | set(target), key=lambda s: s.lower()):
        a, b = source.get(k), target.get(k)
        if a == b:
            continue
        out.append(u"{0}: here {1}, source {2}".format(k, b if b is not None else u"(default)",
                                                       a if a is not None else u"(default)"))
    if limit is not None and len(out) > limit:
        out = out[:limit] + [u"... and {0} more".format(len(out) - limit)]
    return out


def filters_used(signature):
    return [k[len(FILTER_PREFIX):] for k in signature if k.startswith(FILTER_PREFIX)]


def filter_conflicts(signature, source_filters, target_filters):
    """Filters this template uses that the model already has under the same name, but
    with different categories or rules. After copying, the template uses the model's
    filter (Revit keeps the one already there), so check them."""
    out = []
    t = dict((_key(n), r) for n, r in target_filters.items())
    for name in sorted(filters_used(signature), key=lambda s: s.lower()):
        here = t.get(_key(name))
        if here is not None and here != source_filters.get(name):
            out.append(name)
    return out


def plan(selected, target_templates, source_filters, target_filters, replace):
    """selected: {name: signature} picked from the source.
    target_templates: {name: signature} in the model.
    replace: replace same-name templates whose settings differ.
    Returns one action per selected template, sorted by name:
    {"name", "action", "target_name", "differences", "filter_conflicts"}."""
    existing = dict((_key(n), n) for n in target_templates)
    out = []
    for name in sorted(selected, key=lambda s: s.lower()):
        sig = selected[name]
        here_name = existing.get(_key(name))
        diffs = []
        if here_name is None:
            action = COPY
        else:
            here = target_templates[here_name]
            if here.get(u"View type") != sig.get(u"View type"):
                action = OTHER_TYPE
                diffs = [u"View type: here {0}, source {1}".format(here.get(u"View type"),
                                                                   sig.get(u"View type"))]
            else:
                diffs = differences(sig, here)
                action = SAME if not diffs else (REPLACE if replace else KEEP)
        conflicts = (filter_conflicts(sig, source_filters, target_filters)
                     if action in TODO else [])
        out.append({"name": name, "action": action, "target_name": here_name,
                    "differences": diffs, "filter_conflicts": conflicts})
    return out


def describe(action):
    return {COPY: u"Copy (not in the model)",
            REPLACE: u"Replace (settings differ; its views switch to the new one)",
            SAME: u"Nothing to do (already the same)",
            KEEP: u"Left as it is (settings differ)",
            OTHER_TYPE: u"Left as it is (same name, different view type)"}.get(
                action["action"], action["action"])


def counts(actions):
    out = {}
    for a in actions:
        out[a["action"]] = out.get(a["action"], 0) + 1
    return out


def report_rows(model_label, actions, saved=u"", limit=5):
    rows = []
    for a in actions:
        rows.append([model_label, a["name"], describe(a), a.get("result") or u"",
                     u"; ".join(differences_text(a, limit)),
                     u", ".join(a.get("filter_conflicts") or []), saved])
    return rows


def differences_text(action, limit=5):
    diffs = action.get("differences") or []
    if len(diffs) > limit:
        return diffs[:limit] + [u"... and {0} more".format(len(diffs) - limit)]
    return diffs
