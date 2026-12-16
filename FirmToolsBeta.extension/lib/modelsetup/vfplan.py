# -*- coding: utf-8 -*-
"""View Templates, filters mode: plan which view filters to add to a model and which of
its view templates get them. Pure Python.

Inputs are plain text, read by viewfilters (Revit):
  picked / target filters: {filter name: "categories | rules"} (viewtemplates.filters)
  target templates: {template name: {"view_type", "can_filter", "controls_filters",
                     "filters": {filter name: state}}}
  state: "visible; on; <overrides>", the same text as a vtplan signature's "Filter: " value.
Names match without regard to case or outer spaces. Element ids never appear.
"""
from . import shared  # noqa: F401  (puts modelaudit on the path)
from modelaudit.csvio import to_text

# What happens to each picked filter in the model
ADD = u"add"              # not in the model: copy it in
SAME = u"same"            # same name, same categories and rules: use it
DIFFERENT = u"different"  # same name, different categories or rules: the model's own is kept

# What happens to each (template, filter)
ASSIGN = u"assign"        # not on the template: add it with the source's graphics
UPDATE = u"update"        # on the template with other graphics, and the user said update
ALREADY = u"already"      # on the template already: left as it is
NO_TEMPLATE = u"no template"   # a picked template name isn't in this model
CANT = u"can't filter"         # the template's view type takes no filters (schedules, ...)

TEMPLATE_TODO = (ASSIGN, UPDATE)
DEFAULT_STATE = u"visible; on"
ALL = u"(all picked filters)"

REPORT_HEADERS = ["Model", "Template", "Filter", "Action", "Result", "Note", "Saved"]


def key(name):
    return to_text(name).strip().lower()


def _by_key(d):
    return dict((key(n), n) for n in d)


def _sorted(names):
    return sorted(names, key=lambda s: to_text(s).lower())


def filter_plan(picked, target_filters):
    """One action per picked filter, sorted by name:
    {"filter", "action", "target_name", "source_rules", "target_rules"}."""
    here = _by_key(target_filters)
    out = []
    for name in _sorted(picked):
        target_name = here.get(key(name))
        if target_name is None:
            action = ADD
            rules = None
        else:
            rules = target_filters[target_name]
            action = SAME if rules == picked[name] else DIFFERENT
        out.append({"filter": name, "action": action, "target_name": target_name,
                    "source_rules": picked[name], "target_rules": rules})
    return out


def templates_to_use(target_templates, wanted):
    """(names in the model to change, wanted names missing from the model).
    wanted None = every template that can take filters."""
    if wanted is None:
        return ([n for n in _sorted(target_templates)
                 if target_templates[n].get("can_filter", True)], [])
    here = _by_key(target_templates)
    found, missing = [], []
    for w in _sorted(set(key(x) for x in wanted)):
        if w in here:
            found.append(here[w])
        else:
            missing.append(next(x for x in wanted if key(x) == w))
    return found, missing


def template_plan(filter_actions, target_templates, wanted, graphics, update_existing):
    """One action per (template, filter), plus one row per picked template that's missing
    or can't take filters. graphics: {source filter name: state} the filter gets; a filter
    missing from it gets DEFAULT_STATE.
    {"template", "filter", "action", "target_template", "state", "note"}."""
    names, missing = templates_to_use(target_templates, wanted)
    out = []
    for m in missing:
        out.append({"template": m, "filter": ALL, "action": NO_TEMPLATE,
                    "target_template": None, "state": u"", "note": u""})
    for t in names:
        info = target_templates[t]
        if not info.get("can_filter", True):
            out.append({"template": t, "filter": ALL, "action": CANT, "target_template": t,
                        "state": u"", "note": u"{0} templates take no filters".format(
                            info.get("view_type") or u"These")})
            continue
        on_template = dict((key(n), s) for n, s in (info.get("filters") or {}).items())
        uncontrolled = (u"the template doesn't control Filters, so its views keep their own"
                        if info.get("controls_filters") is False else u"")
        for fa in filter_actions:
            f = fa["filter"]
            want = (graphics or {}).get(f) or DEFAULT_STATE
            notes = []
            here = on_template.get(key(f))
            if here is None:
                action = ASSIGN
            elif here == want:
                action = ALREADY
            elif update_existing:
                action = UPDATE
                notes.append(u"was: {0}".format(here))
            else:
                action = ALREADY
                notes.append(u"its graphics differ; here: {0}; source: {1}".format(here, want))
            if action in TEMPLATE_TODO and fa["action"] == DIFFERENT:
                notes.append(u"uses the model's own filter (its rules differ)")
            if uncontrolled:
                notes.append(uncontrolled)
            out.append({"template": t, "filter": f, "action": action, "target_template": t,
                        "state": want, "note": u"; ".join(notes)})
    return out


def plan(picked, target_filters, target_templates, wanted, graphics, update_existing):
    """{"filters": filter_plan(...), "templates": template_plan(...)}. A filter is only
    copied in when at least one template will get it."""
    filters = filter_plan(picked, target_filters)
    templates = template_plan(filters, target_templates, wanted, graphics, update_existing)
    used = set(key(a["filter"]) for a in templates if a["action"] in TEMPLATE_TODO)
    for fa in filters:
        if fa["action"] == ADD and key(fa["filter"]) not in used:
            fa["unused"] = True
    return {"filters": filters, "templates": templates}


def filters_to_copy(p):
    return [fa for fa in p["filters"] if fa["action"] == ADD and not fa.get("unused")]


def has_work(p):
    return bool(filters_to_copy(p)) or any(a["action"] in TEMPLATE_TODO
                                           for a in p["templates"])


def describe_filter(fa):
    if fa["action"] == ADD:
        if fa.get("unused"):
            return u"Not copied (no template gets it)"
        return u"Copy into the model"
    if fa["action"] == SAME:
        return u"Already in the model (same rules)"
    return u"Already in the model, rules differ (the model's own is kept)"


def describe_template(a):
    return {ASSIGN: u"Add to the template",
            UPDATE: u"Update its graphics on the template",
            ALREADY: u"Already on the template (left as it is)",
            NO_TEMPLATE: u"Not in this model",
            CANT: u"Can't take filters"}.get(a["action"], a["action"])


def filter_note(fa):
    if fa["action"] == DIFFERENT:
        return u"here: {0}; source: {1}".format(fa["target_rules"], fa["source_rules"])
    return u""


def report_rows(model_label, p, saved=u""):
    rows = []
    for fa in p["filters"]:
        rows.append([model_label, u"-", fa["filter"], describe_filter(fa),
                     fa.get("result") or u"", filter_note(fa), saved])
    for a in p["templates"]:
        rows.append([model_label, a["template"], a["filter"], describe_template(a),
                     a.get("result") or u"", a.get("note") or u"", saved])
    return rows


def counts(p):
    out = {}
    for a in p["templates"]:
        out[a["action"]] = out.get(a["action"], 0) + 1
    return out
