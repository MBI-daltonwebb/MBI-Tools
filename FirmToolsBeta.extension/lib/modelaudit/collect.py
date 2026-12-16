# -*- coding: utf-8 -*-
"""Read a model's standards into CSV rows. Read-only: nothing is changed.

Ported from the Dynamo "File review" script, with a few extensions:
  - names read through element_name() (Element.Name fails in IronPython for some types)
  - FilterRulesText spells out the filter rules instead of "LogicalAndFilter"
  - fill patterns include their grid geometry
"""
import math

from Autodesk.Revit.DB import (BuiltInCategory, BuiltInParameter, Category, DimensionType,
                               ElementId, ElementLogicalFilter, ElementParameterFilter,
                               ExternalDefinition, Family, FamilySymbol, FillPatternElement,
                               FilteredElementCollector, GraphicsStyleType, InstanceBinding,
                               LabelUtils, LinePatternElement, LogicalAndFilter, Material,
                               ParameterFilterElement, StorageType, TextNoteType, TypeBinding,
                               View, ViewSchedule)

from . import shared  # noqa: F401
from .csvio import to_text
from .inventories import DIMENSION_TYPE_PARAMS, TEXT_TYPE_PARAMS
from formadeploy.revit_utils import element_name


# --- Helpers ---------------------------------------------------------------

def _try(fn, default=u""):
    try:
        value = fn()
        return default if value is None else value
    except Exception:
        return default


def _id_value(element_id):
    try:
        return element_id.Value
    except Exception:
        try:
            return element_id.IntegerValue  # api-ok: 2023 fallback after .Value
        except Exception:
            return -1


def _color(color):
    return _try(lambda: u"{0},{1},{2}".format(color.Red, color.Green, color.Blue))


def _name_of_id(doc, element_id):
    try:
        if element_id is None or element_id == ElementId.InvalidElementId \
                or _id_value(element_id) < 0:
            return u""
        el = doc.GetElement(element_id)
        return element_name(el) if el is not None else to_text(_id_value(element_id))
    except Exception:
        return u""


def _category_name(doc, category_id):
    return _try(lambda: Category.GetCategory(doc, category_id).Name)


def _param_text(doc, param):
    if param is None:
        return u""
    try:
        if not param.HasValue:
            return u""
    except Exception:
        pass
    avs = _try(lambda: param.AsValueString())
    if avs:
        return to_text(avs)
    try:
        st = param.StorageType
        if st == StorageType.String:
            return to_text(param.AsString())
        if st == StorageType.Integer:
            return to_text(param.AsInteger())
        if st == StorageType.Double:
            return to_text(param.AsDouble())
        if st == StorageType.ElementId:
            return _name_of_id(doc, param.AsElementId())
    except Exception:
        pass
    return u""


def _param_by_name(doc, el, name):
    return _try(lambda: _param_text(doc, el.LookupParameter(name)))


def _family_name(el):
    return _try(lambda: el.FamilyName)


def _weight(cat, kind):
    return _try(lambda: cat.GetLineWeight(kind))


def _pattern(doc, cat, kind):
    return _try(lambda: _name_of_id(doc, cat.GetLinePatternId(kind)))


def _by_name(rows, *cols):
    rows.sort(key=lambda r: tuple(to_text(r[c]).lower() for c in cols))
    return rows


# --- Filter rules as text --------------------------------------------------

_EVALUATORS = {
    "FilterStringEquals": u"equals", "FilterStringBeginsWith": u"begins with",
    "FilterStringEndsWith": u"ends with", "FilterStringContains": u"contains",
    "FilterStringGreater": u"is greater than",
    "FilterStringGreaterOrEqual": u"is greater than or equal to",
    "FilterStringLess": u"is less than", "FilterStringLessOrEqual": u"is less than or equal to",
    "FilterNumericEquals": u"equals", "FilterNumericGreater": u"is greater than",
    "FilterNumericGreaterOrEqual": u"is greater than or equal to",
    "FilterNumericLess": u"is less than", "FilterNumericLessOrEqual": u"is less than or equal to",
}


def _type_name(obj):
    return _try(lambda: obj.GetType().Name, type(obj).__name__)


def _rule_param_name(doc, rule):
    pid = _try(lambda: rule.GetRuleParameter(), None)
    if pid is None:
        return u"?"
    v = _id_value(pid)
    if v < 0:
        try:
            from System import Enum
            return to_text(LabelUtils.GetLabelFor(Enum.ToObject(BuiltInParameter, v)))
        except Exception:
            return to_text(v)
    return _name_of_id(doc, pid) or to_text(v)


def _number(value):
    try:
        return u"{0:g}".format(float(value))
    except Exception:
        return to_text(value)


def _rule_text(doc, rule):
    kind = _type_name(rule)
    if kind == "FilterInverseRule":
        return u"NOT " + _rule_text(doc, rule.GetInnerRule())
    if kind == "FilterCategoryRule":
        names = sorted(_category_name(doc, c) for c in rule.GetCategories())
        return u"Category in ({0})".format(u", ".join(names))
    if kind == "SharedParameterApplicableRule":
        return u"{0} exists".format(to_text(_try(lambda: rule.ParameterName)))
    param = _rule_param_name(doc, rule)
    if kind == "HasValueFilterRule":
        return u"{0} has a value".format(param)
    if kind == "HasNoValueFilterRule":
        return u"{0} has no value".format(param)
    op = _EVALUATORS.get(_type_name(_try(lambda: rule.GetEvaluator(), None)), u"?")
    if kind == "FilterStringRule":
        value = u'"{0}"'.format(to_text(_try(lambda: rule.RuleString)))
    elif kind == "FilterElementIdRule":
        value = _name_of_id(doc, rule.RuleValue) or to_text(_id_value(rule.RuleValue))
    else:  # FilterDoubleRule (internal units) / FilterIntegerRule
        value = _number(_try(lambda: rule.RuleValue))
    return u"{0} {1} {2}".format(param, op, value)


def _filter_text(doc, f):
    if f is None:
        return u""
    if isinstance(f, ElementLogicalFilter):
        parts = [_filter_text(doc, x) for x in f.GetFilters()]
        parts = [p for p in parts if p]
        if len(parts) == 1:
            return parts[0]
        joiner = u" AND " if isinstance(f, LogicalAndFilter) else u" OR "
        return u"(" + joiner.join(parts) + u")"
    if isinstance(f, ElementParameterFilter):
        text = u" AND ".join(_rule_text(doc, r) for r in f.GetRules())
        return u"NOT (" + text + u")" if _try(lambda: f.Inverted, False) else text
    return to_text(_type_name(f))


def filter_rules_text(doc, filter_element):
    try:
        return _filter_text(doc, filter_element.GetElementFilter())
    except Exception as ex:
        return u"(couldn't read rules: {0})".format(to_text(ex))


# --- Inventories (each row starts with Document, SourceFile) ---------------

def line_styles(doc, title, src):
    rows = []
    lines = doc.Settings.Categories.get_Item(BuiltInCategory.OST_Lines)
    for sub in lines.SubCategories:
        rows.append([title, src, to_text(sub.Name), _color(sub.LineColor),
                     _weight(sub, GraphicsStyleType.Projection),
                     _pattern(doc, sub, GraphicsStyleType.Projection),
                     _weight(sub, GraphicsStyleType.Cut),
                     _pattern(doc, sub, GraphicsStyleType.Cut)])
    return _by_name(rows, 2)


def line_patterns(doc, title, src):
    rows = []
    for el in FilteredElementCollector(doc).OfClass(LinePatternElement):
        segs = _try(lambda: [u"{0}:{1}".format(s.Type, s.Length)
                             for s in el.GetLinePattern().GetSegments()], [])
        rows.append([title, src, element_name(el), u"; ".join(segs)])
    return _by_name(rows, 2)


def object_styles(doc, title, src):
    rows = []

    def add(cat, parent):
        material = _try(lambda: cat.Material.Name)
        rows.append([title, src, parent, to_text(cat.Name), to_text(_try(lambda: cat.CategoryType)),
                     _color(_try(lambda: cat.LineColor, None)),
                     _weight(cat, GraphicsStyleType.Projection),
                     _pattern(doc, cat, GraphicsStyleType.Projection),
                     _weight(cat, GraphicsStyleType.Cut),
                     _pattern(doc, cat, GraphicsStyleType.Cut), material])
        child_parent = to_text(cat.Name) if not parent else parent + u" > " + to_text(cat.Name)
        for sub in _try(lambda: list(cat.SubCategories), []):
            add(sub, child_parent)

    for cat in doc.Settings.Categories:
        try:
            add(cat, u"")
        except Exception:
            pass
    return _by_name(rows, 2, 3)


def text_note_types(doc, title, src):
    rows = []
    for el in FilteredElementCollector(doc).OfClass(TextNoteType):
        rows.append([title, src, _family_name(el), element_name(el)] +
                    [_param_by_name(doc, el, p) for p in TEXT_TYPE_PARAMS])
    return _by_name(rows, 2, 3)


def dimension_types(doc, title, src):
    rows = []
    for el in FilteredElementCollector(doc).OfClass(DimensionType):
        rows.append([title, src, _family_name(el), element_name(el),
                     to_text(_try(lambda: el.StyleType))] +
                    [_param_by_name(doc, el, p) for p in DIMENSION_TYPE_PARAMS])
    return _by_name(rows, 2, 3)


def fill_patterns(doc, title, src):
    rows = []
    for el in FilteredElementCollector(doc).OfClass(FillPatternElement):
        fp = el.GetFillPattern()
        is_solid = fp.IsSolidFill
        grids = [] if is_solid else list(fp.GetFillGrids())
        geometry = []
        for grid in grids:
            origin = grid.Origin
            values = list(grid.GetSegments())
            segments = u", ".join(u"{0:.12g}".format(float(value)) for value in values)
            # FillGrid has no IsSolidLine: a grid line with no dash segments is solid.
            solid_line = not values
            geometry.append(
                u"angle_deg={0:.12g}; origin_internal=({1:.12g},{2:.12g}); "
                u"offset_internal={3:.12g}; shift_internal={4:.12g}; "
                u"solid_line={5}; segments_internal=[{6}]".format(
                    math.degrees(float(grid.Angle)), float(origin.U), float(origin.V),
                    float(grid.Offset), float(grid.Shift), to_text(solid_line), segments))
        rows.append([title, src, element_name(el),
                     to_text(fp.Target), to_text(is_solid), to_text(len(grids)),
                     u" | ".join(sorted(geometry))])
    return _by_name(rows, 2)


def view_templates(doc, title, src):
    rows = []
    for v in FilteredElementCollector(doc).OfClass(View):
        if not _try(lambda: v.IsTemplate, False):
            continue
        filters = sorted((_name_of_id(doc, fid) for fid in _try(lambda: v.GetFilters(), [])),
                         key=lambda s: s.lower())
        rows.append([title, src, element_name(v), to_text(v.ViewType),
                     to_text(_try(lambda: v.Scale)), to_text(_try(lambda: v.DetailLevel)),
                     u"; ".join(filters)])
    return _by_name(rows, 2)


def view_filters(doc, title, src):
    rows = []
    for el in FilteredElementCollector(doc).OfClass(ParameterFilterElement):
        cats = sorted((n for n in (_category_name(doc, c)
                                   for c in _try(lambda: el.GetCategories(), [])) if n),
                      key=lambda s: s.lower())
        rows.append([title, src, element_name(el), u"; ".join(cats),
                     filter_rules_text(doc, el)])
    return _by_name(rows, 2)


def families(doc, title, src):
    rows = []
    for el in FilteredElementCollector(doc).OfClass(Family):
        rows.append([title, src, element_name(el),
                     to_text(_try(lambda: el.FamilyCategory.Name)),
                     _try(lambda: len(list(el.GetFamilySymbolIds())), 0),
                     to_text(_try(lambda: el.IsInPlace))])
    return _by_name(rows, 2)


def family_types(doc, title, src):
    rows = []
    for el in FilteredElementCollector(doc).OfClass(FamilySymbol):
        fam = _try(lambda: el.Family.Name) or _family_name(el)
        rows.append([title, src, to_text(fam), element_name(el),
                     to_text(_try(lambda: el.Category.Name))])
    return _by_name(rows, 2, 3)


def materials(doc, title, src):
    rows = []
    for m in FilteredElementCollector(doc).OfClass(Material):
        rows.append([title, src, element_name(m), to_text(_try(lambda: m.MaterialClass)),
                     _try(lambda: _name_of_id(doc, m.SurfaceForegroundPatternId)),
                     _color(_try(lambda: m.SurfaceForegroundPatternColor, None)),
                     _try(lambda: _name_of_id(doc, m.CutForegroundPatternId)),
                     _color(_try(lambda: m.CutForegroundPatternColor, None)),
                     to_text(_try(lambda: m.Transparency))])
    return _by_name(rows, 2)


UNREADABLE_CATEGORY = u"(unreadable category)"


def _binding_categories(binding):
    """Category names of a binding. A category Revit can't resolve ("Category is
    unexpectedly NULL", e.g. from a removed add-in) is listed as UNREADABLE_CATEGORY
    instead of failing the whole inventory."""
    names = []
    cats = _try(lambda: binding.Categories, None)
    if cats is None:
        return names
    try:
        it = cats.ForwardIterator()
        it.Reset()
    except Exception:
        return [UNREADABLE_CATEGORY]
    while True:
        try:
            if not it.MoveNext():
                break
        except Exception:
            names.append(UNREADABLE_CATEGORY)
            break
        try:
            names.append(to_text(it.Current.Name))
        except Exception:
            names.append(UNREADABLE_CATEGORY)
    return names


def project_parameters(doc, title, src):
    rows = []
    it = doc.ParameterBindings.ForwardIterator()
    it.Reset()
    while it.MoveNext():
        definition = _try(lambda: it.Key, None)
        name = to_text(_try(lambda: definition.Name)) if definition is not None else u""
        try:
            binding = it.Current
            kind = u"Instance" if isinstance(binding, InstanceBinding) else \
                (u"Type" if isinstance(binding, TypeBinding) else u"")
            cats = sorted(set(_binding_categories(binding)), key=lambda s: s.lower())
        except Exception:
            # One broken binding is listed, not allowed to drop the whole inventory.
            kind, cats = u"", [UNREADABLE_CATEGORY]
        guid = _try(lambda: to_text(definition.GUID)) \
            if isinstance(definition, ExternalDefinition) else u""
        rows.append([title, src, name, kind, u"; ".join(cats), guid,
                     to_text(_try(lambda: definition.Visible))])
    return _by_name(rows, 2)


def schedules(doc, title, src):
    rows = []
    for s in FilteredElementCollector(doc).OfClass(ViewSchedule):
        rows.append([title, src, element_name(s),
                     _try(lambda: _category_name(doc, s.Definition.CategoryId)),
                     _try(lambda: s.Definition.GetFieldCount()),
                     to_text(_try(lambda: s.IsTemplate))])
    return _by_name(rows, 2)


COLLECTORS = {
    "dimension_types": dimension_types, "families": families, "family_types": family_types,
    "fill_patterns": fill_patterns, "line_patterns": line_patterns, "line_styles": line_styles,
    "materials": materials, "object_styles": object_styles,
    "project_parameters": project_parameters, "schedules": schedules,
    "text_note_types": text_note_types, "view_filters": view_filters,
    "view_templates": view_templates,
}


def collect_all(doc, source_file, log=None):
    """{inventory id: rows}. One inventory failing doesn't stop the others."""
    title = to_text(doc.Title)
    out = {}
    for inv_id, fn in sorted(COLLECTORS.items()):
        try:
            out[inv_id] = fn(doc, title, source_file)
        except Exception as ex:
            out[inv_id] = []
            if log:
                log.warn(u"{0}: couldn't read {1} ({2})".format(title, inv_id, to_text(ex)))
    return out
