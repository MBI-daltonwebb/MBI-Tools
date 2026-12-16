# -*- coding: utf-8 -*-
"""View Templates, filters mode: read view filters and template filter settings, copy
picked filters from one document into another, and put them on view templates with
the source's graphics. Revit API; the decisions are in vfplan.

Only rule-based filters (ParameterFilterElement) are offered; selection filters hold
elements of one model. Filters are copied with ElementTransformUtils.CopyElements and
the View Templates handler (a same-name filter already in the model is kept). Graphics
are rebuilt in the target: colors, weights, halftone, transparency and detail level as
they are; line and fill patterns by name, copied in from the source when the model
lacks them. A pattern that can't be found or copied is left out and noted.
"""
from Autodesk.Revit.DB import (BuiltInParameter, ElementId, ElementTransformUtils,
                               FillPatternElement, FilteredElementCollector,
                               LinePatternElement, OverrideGraphicSettings,
                               ParameterFilterElement, SubTransaction, Transaction, Transform)

from . import shared, vfplan, viewtemplates  # noqa: F401
from formadeploy.revit_utils import element_name, id_value
from modelaudit.csvio import to_text


def _try(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _invalid(element_id):
    return element_id is None or id_value(element_id) == -1


# --- Reading ------------------------------------------------------------------------
def filters(doc):
    """{name: ParameterFilterElement} for every rule-based view filter in doc."""
    out = {}
    for f in FilteredElementCollector(doc).OfClass(ParameterFilterElement):
        out[to_text(element_name(f))] = f
    return out


def _filters_param_id(v):
    p = _try(lambda: v.get_Parameter(BuiltInParameter.VIS_GRAPHICS_FILTERS))
    return _try(lambda: id_value(p.Id)) if p is not None else None


def state(doc, v, fid):
    """'visible; on; <overrides>' for one filter on one view: vtplan's text."""
    parts = [u"visible" if _try(lambda: v.GetFilterVisibility(fid), True) else u"hidden",
             u"on" if _try(lambda: v.GetIsFilterEnabled(fid), True) else u"off"]
    ov = _try(lambda: viewtemplates.overrides_text(doc, v.GetFilterOverrides(fid)), u"")
    if ov:
        parts.append(ov)
    return u"; ".join(parts)


def template_info(doc, v):
    """vfplan's description of one template."""
    can = bool(_try(lambda: v.AreGraphicsOverridesAllowed(), False))
    pid = _filters_param_id(v)
    nc = set(id_value(i) for i in _try(lambda: v.GetNonControlledTemplateParameterIds(), []))
    out = {"view_type": to_text(_try(lambda: v.ViewType, u"")), "can_filter": can,
           "controls_filters": (pid not in nc) if pid is not None else None, "filters": {}}
    for fid in _try(lambda: v.GetFilters(), []) if can else []:
        el = _try(lambda: doc.GetElement(fid))
        if el is not None:
            out["filters"][to_text(element_name(el))] = state(doc, v, fid)
    return out


def templates_info(doc):
    """{name: template_info} for every view template in doc."""
    return dict((n, template_info(doc, v)) for n, v in viewtemplates.templates(doc).items())


def templates_using(doc, names):
    """{template name: [picked filter names it uses]} for the source's templates that use
    at least one of names."""
    keys = set(vfplan.key(n) for n in names)
    out = {}
    for tname, v in viewtemplates.templates(doc).items():
        used = []
        for fid in _try(lambda: v.GetFilters(), []):
            el = _try(lambda: doc.GetElement(fid))
            n = to_text(element_name(el)) if el is not None else u""
            if vfplan.key(n) in keys:
                used.append(n)
        if used:
            out[tname] = sorted(used, key=lambda s: s.lower())
    return out


def source_graphics(doc, v, names):
    """From source template v: ({name: state text}, {name: (visible, enabled, overrides)})
    for each of names that v uses. v None: both empty (filters get vfplan.DEFAULT_STATE)."""
    texts, objs = {}, {}
    if v is None:
        return texts, objs
    keys = dict((vfplan.key(n), n) for n in names)
    for fid in _try(lambda: v.GetFilters(), []):
        el = _try(lambda: doc.GetElement(fid))
        n = keys.get(vfplan.key(to_text(element_name(el)) if el is not None else u""))
        if n is None:
            continue
        texts[n] = state(doc, v, fid)
        objs[n] = (_try(lambda: v.GetFilterVisibility(fid), True),
                   _try(lambda: v.GetIsFilterEnabled(fid), True),
                   _try(lambda: v.GetFilterOverrides(fid)))
    return texts, objs


# --- Copying ------------------------------------------------------------------------
def _copy_one(source_doc, element, doc):
    from System.Collections.Generic import List
    ids = List[ElementId]()
    ids.Add(element.Id)
    new_ids = ElementTransformUtils.CopyElements(source_doc, ids, doc, Transform.Identity,
                                                 viewtemplates.copy_options())
    for nid in new_ids:
        el = doc.GetElement(nid)
        if el is not None and type(el) == type(element):
            return el
    raise Exception(u"Revit copied nothing")


class _Patterns(object):
    """Source line/fill pattern ids -> the model's, by name; copies missing ones once."""

    def __init__(self, source_doc, doc):
        self.source_doc, self.doc, self.cache, self.missing = source_doc, doc, {}, []

    def map(self, source_id):
        if _invalid(source_id):
            return None
        solid = _try(lambda: LinePatternElement.GetSolidPatternId())
        if solid is not None and id_value(source_id) == id_value(solid):
            return source_id   # the built-in Solid line pattern: same id in every model
        k = id_value(source_id)
        if k in self.cache:
            return self.cache[k]
        el = _try(lambda: self.source_doc.GetElement(source_id))
        found = None
        if el is not None:
            name = to_text(element_name(el))
            if isinstance(el, FillPatternElement):
                target = _try(lambda: el.GetFillPattern().Target)
                here = _try(lambda: FillPatternElement.GetFillPatternElementByName(
                    self.doc, target, name))
            else:
                here = _try(lambda: LinePatternElement.GetLinePatternElementByName(
                    self.doc, name))
            if here is None:
                here = _try(lambda: _copy_one(self.source_doc, el, self.doc))
            if here is not None:
                found = here.Id
            else:
                self.missing.append(name)
        self.cache[k] = found
        return found


def _map_overrides(src, patterns):
    """A new OverrideGraphicSettings for the model, from the source's src."""
    ov = OverrideGraphicSettings()
    if src is None:
        return ov

    def color(get, setter):
        c = _try(get)
        if c is not None and _try(lambda: c.IsValid, False):
            setter(c)

    def weight(get, setter):
        w = _try(get, -1)
        if w is not None and w > 0:
            setter(w)

    def pattern(get, setter):
        pid = patterns.map(_try(get))
        if pid is not None:
            setter(pid)

    weight(lambda: src.ProjectionLineWeight, ov.SetProjectionLineWeight)
    color(lambda: src.ProjectionLineColor, ov.SetProjectionLineColor)
    pattern(lambda: src.ProjectionLinePatternId, ov.SetProjectionLinePatternId)
    weight(lambda: src.CutLineWeight, ov.SetCutLineWeight)
    color(lambda: src.CutLineColor, ov.SetCutLineColor)
    pattern(lambda: src.CutLinePatternId, ov.SetCutLinePatternId)
    pattern(lambda: src.SurfaceForegroundPatternId, ov.SetSurfaceForegroundPatternId)
    color(lambda: src.SurfaceForegroundPatternColor, ov.SetSurfaceForegroundPatternColor)
    pattern(lambda: src.SurfaceBackgroundPatternId, ov.SetSurfaceBackgroundPatternId)
    color(lambda: src.SurfaceBackgroundPatternColor, ov.SetSurfaceBackgroundPatternColor)
    pattern(lambda: src.CutForegroundPatternId, ov.SetCutForegroundPatternId)
    color(lambda: src.CutForegroundPatternColor, ov.SetCutForegroundPatternColor)
    pattern(lambda: src.CutBackgroundPatternId, ov.SetCutBackgroundPatternId)
    color(lambda: src.CutBackgroundPatternColor, ov.SetCutBackgroundPatternColor)
    for get, setter in ((lambda: src.SurfaceForegroundPatternVisible,
                         ov.SetSurfaceForegroundPatternVisible),
                        (lambda: src.SurfaceBackgroundPatternVisible,
                         ov.SetSurfaceBackgroundPatternVisible),
                        (lambda: src.CutForegroundPatternVisible,
                         ov.SetCutForegroundPatternVisible),
                        (lambda: src.CutBackgroundPatternVisible,
                         ov.SetCutBackgroundPatternVisible)):
        value = _try(get, True)
        if value is False:
            _try(lambda: setter(False))
    if _try(lambda: src.Halftone, False):
        ov.SetHalftone(True)
    t = _try(lambda: src.Transparency, 0)
    if t:
        ov.SetSurfaceTransparency(t)
    detail = _try(lambda: src.DetailLevel)
    if detail is not None and to_text(detail) != u"Undefined":
        _try(lambda: ov.SetDetailLevel(detail))   # API 2022+
    return ov


def _set_graphics(v, fid, graphics, patterns):
    visible, enabled, src = graphics if graphics else (True, True, None)
    v.SetFilterVisibility(fid, bool(visible))
    _try(lambda: v.SetIsFilterEnabled(fid, bool(enabled)))
    v.SetFilterOverrides(fid, _map_overrides(src, patterns))


def apply(source_doc, source_filters, graphics, doc, p, label):
    """Do what plan p says, in one transaction; each filter copy and each (template,
    filter) in its own sub-transaction, so a failure undoes only that one.
    source_filters: {name: ParameterFilterElement} picked in source_doc.
    graphics: {name: (visible, enabled, OverrideGraphicSettings)} from source_graphics.
    Sets "result" on the actions. Returns True if anything changed."""
    if not vfplan.has_work(p):
        return False
    changed = False
    patterns = _Patterns(source_doc, doc)
    t = Transaction(doc, u"View filters from {0}".format(label))
    t.Start()
    try:
        for fa in vfplan.filters_to_copy(p):
            sub = SubTransaction(doc)
            sub.Start()
            try:
                new = _copy_one(source_doc, source_filters[fa["filter"]], doc)
                name = to_text(element_name(new))
                fa["result"] = u"copied" if name == fa["filter"] else \
                    u"copied as {0}".format(name)
                sub.Commit()
                changed = True
            except Exception as ex:
                sub.RollBack()
                fa["result"] = u"failed, not copied: {0}".format(to_text(ex))
        here = dict((vfplan.key(n), f) for n, f in filters(doc).items())
        views = viewtemplates.templates(doc)
        for a in p["templates"]:
            if a["action"] not in vfplan.TEMPLATE_TODO:
                continue
            f = here.get(vfplan.key(a["filter"]))
            if f is None:
                a["result"] = u"not done: the filter isn't in the model"
                continue
            v = views.get(a["target_template"])
            sub = SubTransaction(doc)
            sub.Start()
            try:
                before = len(patterns.missing)
                if a["action"] == vfplan.ASSIGN and not v.IsFilterApplied(f.Id):
                    v.AddFilter(f.Id)
                _set_graphics(v, f.Id, graphics.get(a["filter"]), patterns)
                a["result"] = u"added" if a["action"] == vfplan.ASSIGN else u"updated"
                lost = patterns.missing[before:]
                if lost:
                    a["result"] += u"; pattern(s) not found, left out: " + u", ".join(lost)
                sub.Commit()
                changed = True
            except Exception as ex:
                sub.RollBack()
                patterns.cache.clear()   # patterns copied in this sub-transaction are gone
                a["result"] = u"failed, not changed: {0}".format(to_text(ex))
        if changed:
            t.Commit()
        else:
            t.RollBack()
    except Exception:
        if t.HasStarted() and not t.HasEnded():
            t.RollBack()
        raise
    return changed
