# -*- coding: utf-8 -*-
"""View Templates: read template settings (vtplan signatures) and copy templates
from one document into another. Revit API.

Copying uses ElementTransformUtils.CopyElements, which brings the template's filters
along (a filter already in the model under the same name is kept, not overwritten).
Replacing: the old template is renamed, the new one copied in under the real name,
every view and view type that used the old one is switched to the new one, and the old
one is deleted, all in one sub-transaction, so a failure leaves the model as it was.
"""
from Autodesk.Revit.DB import (BuiltInParameter, Category, CategoryType, CopyPasteOptions,
                               DuplicateTypeAction, ElementId, ElementTransformUtils,
                               FilteredElementCollector, IDuplicateTypeNamesHandler,
                               ParameterFilterElement, SubTransaction, Transaction, Transform,
                               View, ViewFamilyType)

from . import shared, vtplan  # noqa: F401
from formadeploy.revit_utils import element_name, id_value
from modelaudit.collect import filter_rules_text
from modelaudit.csvio import to_text

REPLACED_SUFFIX = u" (being replaced)"


def _try(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


# --- Reading ------------------------------------------------------------------------
def templates(doc):
    """{name: View} for every view template in doc."""
    out = {}
    for v in FilteredElementCollector(doc).OfClass(View):
        if _try(lambda: v.IsTemplate, False):
            out[to_text(element_name(v))] = v
    return out


def filters(doc):
    """{filter name: categories + rules text} for every view filter in doc."""
    out = {}
    for f in FilteredElementCollector(doc).OfClass(ParameterFilterElement):
        cats = sorted(to_text(_try(lambda: Category.GetCategory(doc, c).Name, u""))
                      for c in _try(lambda: f.GetCategories(), []))
        out[to_text(element_name(f))] = u"{0} | {1}".format(
            u", ".join(c for c in cats if c), _try(lambda: filter_rules_text(doc, f), u""))
    return out


def _name(doc, element_id):
    if element_id is None or id_value(element_id) == -1:
        return None
    el = _try(lambda: doc.GetElement(element_id))
    return to_text(element_name(el)) if el is not None else None


def _color(c):
    if c is None or not _try(lambda: c.IsValid, False):
        return None
    return u"{0},{1},{2}".format(c.Red, c.Green, c.Blue)


def _overrides_text(doc, ov):
    """Non-default parts of an OverrideGraphicSettings, e.g. 'Proj line weight 3; Halftone'."""
    parts = []

    def add(label, value):
        if value not in (None, u"", -1):
            parts.append(u"{0} {1}".format(label, value))

    add(u"Proj line weight", _try(lambda: ov.ProjectionLineWeight, -1))
    add(u"Proj line color", _color(_try(lambda: ov.ProjectionLineColor)))
    add(u"Proj line pattern", _name(doc, _try(lambda: ov.ProjectionLinePatternId)))
    add(u"Cut line weight", _try(lambda: ov.CutLineWeight, -1))
    add(u"Cut line color", _color(_try(lambda: ov.CutLineColor)))
    add(u"Cut line pattern", _name(doc, _try(lambda: ov.CutLinePatternId)))
    add(u"Surface pattern", _name(doc, _try(lambda: ov.SurfaceForegroundPatternId)))
    add(u"Surface pattern color", _color(_try(lambda: ov.SurfaceForegroundPatternColor)))
    add(u"Surface background", _name(doc, _try(lambda: ov.SurfaceBackgroundPatternId)))
    add(u"Surface background color", _color(_try(lambda: ov.SurfaceBackgroundPatternColor)))
    add(u"Cut pattern", _name(doc, _try(lambda: ov.CutForegroundPatternId)))
    add(u"Cut pattern color", _color(_try(lambda: ov.CutForegroundPatternColor)))
    add(u"Cut background", _name(doc, _try(lambda: ov.CutBackgroundPatternId)))
    add(u"Cut background color", _color(_try(lambda: ov.CutBackgroundPatternColor)))
    if _try(lambda: ov.Halftone, False):
        parts.append(u"Halftone")
    transparency = _try(lambda: ov.Transparency, 0)
    if transparency:
        parts.append(u"Transparency {0}".format(transparency))
    if _try(lambda: ov.SurfaceForegroundPatternVisible, True) is False:
        parts.append(u"Surface pattern off")
    if _try(lambda: ov.CutForegroundPatternVisible, True) is False:
        parts.append(u"Cut pattern off")
    detail = to_text(_try(lambda: ov.DetailLevel, u""))
    if detail and detail != u"Undefined":
        parts.append(u"Detail {0}".format(detail))
    return u"; ".join(parts)


def overrides_text(doc, ov):
    """Non-default parts of an OverrideGraphicSettings as text (also used by viewfilters)."""
    return _overrides_text(doc, ov)


def _param_names(v):
    out = {}
    for p in _try(lambda: list(v.Parameters), []):
        n = _try(lambda: to_text(p.Definition.Name))
        if n:
            out[id_value(p.Id)] = n
    return out


def _view_range(doc, v, sig):
    from Autodesk.Revit.DB import PlanViewPlane
    vr = _try(lambda: v.GetViewRange())
    if vr is None:
        return
    for plane, label in ((PlanViewPlane.TopClipPlane, u"Top"),
                         (PlanViewPlane.CutPlane, u"Cut plane"),
                         (PlanViewPlane.BottomClipPlane, u"Bottom"),
                         (PlanViewPlane.ViewDepthPlane, u"View depth")):
        off = _try(lambda: vr.GetOffset(plane))
        if off is not None:
            sig[u"View range: " + label] = u"{0:.3f} ft".format(off)


def signature(doc, v):
    """vtplan signature of one view template."""
    sig = {u"View type": to_text(v.ViewType)}

    def put(key, value):
        if value not in (None, u""):
            sig[key] = to_text(value)

    put(u"Scale", _try(lambda: v.Scale))
    put(u"Detail level", _try(lambda: v.DetailLevel))
    put(u"Display style", _try(lambda: v.DisplayStyle))
    put(u"Discipline", _try(lambda: v.Discipline))
    put(u"Phase filter", _try(lambda: _name(doc, v.get_Parameter(
        BuiltInParameter.VIEW_PHASE_FILTER).AsElementId())))
    names = _param_names(v)
    nc = sorted(names.get(id_value(i), to_text(id_value(i)))
                for i in _try(lambda: v.GetNonControlledTemplateParameterIds(), []))
    put(u"Not controlled", u"; ".join(nc))
    _view_range(doc, v, sig)

    for fid in _try(lambda: v.GetFilters(), []):
        name = _name(doc, fid) or to_text(id_value(fid))
        parts = [u"visible" if _try(lambda: v.GetFilterVisibility(fid), True) else u"hidden",
                 u"on" if _try(lambda: v.GetIsFilterEnabled(fid), True) else u"off"]
        ov = _try(lambda: _overrides_text(doc, v.GetFilterOverrides(fid)), u"")
        if ov:
            parts.append(ov)
        sig[vtplan.FILTER_PREFIX + name] = u"; ".join(parts)

    for cat in doc.Settings.Categories:
        ctype = _try(lambda: cat.CategoryType)
        if ctype not in (CategoryType.Model, CategoryType.Annotation):
            continue
        cname = to_text(_try(lambda: cat.Name, u""))
        if not cname or not _try(lambda: v.CanCategoryBeHidden(cat.Id), False):
            continue
        if _try(lambda: v.GetCategoryHidden(cat.Id), False):
            sig[u"Hidden: " + cname] = u"hidden"
        ov = _try(lambda: _overrides_text(doc, v.GetCategoryOverrides(cat.Id)), u"")
        if ov:
            sig[u"Override: " + cname] = ov
    return sig


def signatures(doc, views=None):
    """{name: signature} for these templates ({name: View}), or all of doc's."""
    views = templates(doc) if views is None else views
    return dict((name, signature(doc, v)) for name, v in views.items())


# --- Copying ------------------------------------------------------------------------
_HANDLER = []


def _handler():
    """A handler that keeps the model's own types and filters when names clash. Made on
    first use: subclassing a .NET interface differs between IronPython and pythonnet."""
    if not _HANDLER:
        class UseDestination(IDuplicateTypeNamesHandler):
            __namespace__ = "FirmScripts.ViewTemplates"  # pythonnet needs it; IronPython ignores it

            def OnDuplicateTypeNamesFound(self, args):
                return DuplicateTypeAction.UseDestinationTypes
        _HANDLER.append(UseDestination())
    return _HANDLER[0]


def _options():
    opts = CopyPasteOptions()
    try:
        opts.SetDuplicateTypeNamesHandler(_handler())
    except Exception:
        pass  # without it, the API also keeps the destination's types
    return opts


def copy_options():
    """CopyPasteOptions that keep the model's own types and filters on a name clash
    (also used by viewfilters)."""
    return _options()


def _copy(source_doc, source_view, doc):
    from System.Collections.Generic import List
    ids = List[ElementId]()
    ids.Add(source_view.Id)
    new_ids = ElementTransformUtils.CopyElements(source_doc, ids, doc, Transform.Identity,
                                                 _options())
    for nid in new_ids:
        el = doc.GetElement(nid)
        if isinstance(el, View) and _try(lambda: el.IsTemplate, False):
            return el
    raise Exception(u"Revit copied nothing")


def _switch_users(doc, old, new):
    """Point every view and view type that uses old at new. Returns views switched."""
    moved = 0
    for v in FilteredElementCollector(doc).OfClass(View):
        if _try(lambda: v.IsTemplate, False):
            continue
        if id_value(v.ViewTemplateId) == id_value(old.Id):
            v.ViewTemplateId = new.Id
            moved += 1
    for vft in FilteredElementCollector(doc).OfClass(ViewFamilyType):
        if id_value(_try(lambda: vft.DefaultTemplateId, ElementId.InvalidElementId)) == \
                id_value(old.Id):
            vft.DefaultTemplateId = new.Id
    return moved


def _do_one(source_doc, source_views, doc, here, action):
    name = action["name"]
    old = here.get(action["target_name"]) if action["action"] == vtplan.REPLACE else None
    if old is not None:
        old.Name = name + REPLACED_SUFFIX
    new = _copy(source_doc, source_views[name], doc)
    if to_text(element_name(new)) != name:
        new.Name = name
    here_filters = [_name(doc, i) for i in _try(lambda: new.GetFilters(), [])]
    renamed = [f for f in (_name(source_doc, i)
                           for i in _try(lambda: source_views[name].GetFilters(), []))
               if f not in here_filters]
    if old is None:
        result = u"copied"
    else:
        moved = _switch_users(doc, old, new)
        doc.Delete(old.Id)
        result = u"replaced; {0} view(s) switched to it".format(moved)
    if renamed:
        result += u"; filters came in under another name: " + u", ".join(renamed)
    return result


def apply(source_doc, source_views, doc, actions, label):
    """Copy/replace the templates the actions say to, in one transaction. Each one is
    done in its own sub-transaction: a failure undoes only that one. Sets
    action["result"]. Returns True if anything changed."""
    todo = [a for a in actions if a["action"] in vtplan.TODO]
    if not todo:
        return False
    here = templates(doc)
    changed = False
    t = Transaction(doc, u"View Templates from {0}".format(label))
    t.Start()
    try:
        for a in todo:
            sub = SubTransaction(doc)
            sub.Start()
            try:
                a["result"] = _do_one(source_doc, source_views, doc, here, a)
                sub.Commit()
                changed = True
            except Exception as ex:
                sub.RollBack()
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
