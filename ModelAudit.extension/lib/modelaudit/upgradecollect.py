# -*- coding: utf-8 -*-
"""Read one open model into the record upgradeqa compares (D92). Revit API; read-only.

Every section is read on its own: one that fails is noted in record["errors"] and the
rest are still read. Points are internal coordinates in feet, rounded to 6 places.
"""
import datetime
import math

from Autodesk.Revit.DB import (BuiltInCategory, CategoryType, Dimension, ElementId,
                               FamilyInstance, FilteredElementCollector,
                               FilteredWorksetCollector, IndependentTag, LocationCurve,
                               LocationPoint, RevitLinkInstance, SectionType, TextNote,
                               ViewSchedule, ViewSheet, WorksetKind)

from . import linkcollect, shared  # noqa: F401
from .csvio import to_text
from .upgradeqa import FORMAT
from formadeploy import revit_utils


def _try(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _r(v):
    return None if v is None else round(float(v), 6)


def _xyz(p):
    return None if p is None else [_r(p.X), _r(p.Y), _r(p.Z)]


def _name(el):
    return to_text(_try(lambda: revit_utils.element_name(el), u"")) if el is not None else u""


class _Reader(object):
    def __init__(self, doc):
        self.doc = doc
        self._names = {}

    def get(self, eid):
        if eid is None or eid == ElementId.InvalidElementId:
            return None
        return _try(lambda: self.doc.GetElement(eid))

    def name_of(self, eid):
        """Name of an element by id (views, levels, types), cached."""
        if eid is None:
            return u""
        key = revit_utils.id_value(eid)
        if key not in self._names:
            self._names[key] = _name(self.get(eid))
        return self._names[key]

    def uid(self, eid):
        el = self.get(eid)
        return to_text(el.UniqueId) if el is not None else u""

    def collect(self, cls=None, category=None):
        c = FilteredElementCollector(self.doc)
        c = c.OfClass(cls) if cls is not None else c.OfCategory(category)
        return c.WhereElementIsNotElementType()


    def link_name(self, eid):
        """Name of the link type if eid is a link instance, else None."""
        el = self.get(eid)
        if isinstance(el, RevitLinkInstance):
            return self.name_of(_try(lambda: el.GetTypeId()))
        return None


def _is_model(el):
    cat = _try(lambda: el.Category)
    if cat is None or _try(lambda: el.ViewSpecific, False):
        return False
    return _try(lambda: cat.CategoryType == CategoryType.Model, False)


def counts(r):
    out = {}
    for el in FilteredElementCollector(r.doc).WhereElementIsNotElementType():
        if _is_model(el):
            name = to_text(el.Category.Name)
            out[name] = out.get(name, 0) + 1
    return out


def families(r):
    out = []
    for inst in r.collect(FamilyInstance):
        if not _is_model(inst):
            continue
        sym = _try(lambda: inst.Symbol)
        loc = _try(lambda: inst.Location)
        point = curve = rotation = None
        if isinstance(loc, LocationPoint):
            point = _xyz(_try(lambda: loc.Point))
            rot = _try(lambda: loc.Rotation)
            rotation = None if rot is None else _r(math.degrees(rot))
        elif isinstance(loc, LocationCurve):
            c = _try(lambda: loc.Curve)
            if c is not None:
                curve = [_xyz(_try(lambda: c.GetEndPoint(0))), _xyz(_try(lambda: c.GetEndPoint(1)))]
        host = _try(lambda: inst.Host)
        out.append({"uid": to_text(inst.UniqueId), "id": revit_utils.id_value(inst.Id),
                    "category": to_text(inst.Category.Name),
                    "family": to_text(_try(lambda: sym.FamilyName, u"")),
                    "type": _name(sym), "level": r.name_of(_try(lambda: inst.LevelId)),
                    "host": to_text(host.UniqueId) if host is not None else u"",
                    "facing_flipped": bool(_try(lambda: inst.FacingFlipped, False)),
                    "hand_flipped": bool(_try(lambda: inst.HandFlipped, False)),
                    "mirrored": bool(_try(lambda: inst.Mirrored, False)),
                    "point": point, "curve": curve, "rotation": rotation})
    return out


def dimensions(r):
    out = []
    for d in r.collect(Dimension):
        segs = list(_try(lambda: d.Segments, []) or []) if _try(lambda: d.NumberOfSegments, 0) else []
        parts = segs or [d]
        values = [_r(_try(lambda: p.Value)) for p in parts]
        overrides = [to_text(_try(lambda: p.ValueOverride, u"") or u"") for p in parts]
        position = _try(lambda: d.TextPosition) or _try(lambda: d.Origin)
        link_refs = set()
        for ref in _try(lambda: list(d.References), []) or []:
            if _try(lambda: ref.LinkedElementId != ElementId.InvalidElementId, False):
                name = r.link_name(_try(lambda: ref.ElementId))
                if name:
                    link_refs.add(name)
        out.append({"link_refs": sorted(link_refs),
                    "uid": to_text(d.UniqueId), "id": revit_utils.id_value(d.Id),
                    "type": r.name_of(_try(lambda: d.GetTypeId())),
                    "view": r.name_of(_try(lambda: d.OwnerViewId)),
                    "refs": _try(lambda: d.References.Size),
                    "values": values, "overrides": overrides, "position": _xyz(position)})
    return out


def _tag(r, t, tagged, link_refs=()):
    return {"link_refs": sorted(set(link_refs)),
            "uid": to_text(t.UniqueId), "id": revit_utils.id_value(t.Id),
            "category": to_text(_try(lambda: t.Category.Name, u"")),
            "type": r.name_of(_try(lambda: t.GetTypeId())),
            "view": r.name_of(_try(lambda: t.OwnerViewId)),
            "tagged": tagged, "text": to_text(_try(lambda: t.TagText, u"") or u""),
            "leader": bool(_try(lambda: t.HasLeader, False)),
            "head": _xyz(_try(lambda: t.TagHeadPosition))}


def tags(r):
    out = []
    for t in r.collect(IndependentTag):
        ids = _try(lambda: list(t.GetTaggedLocalElementIds()), []) or []
        # A tag on an element in a link lists the link instance here.
        refs = [n for n in (r.link_name(i) for i in ids) if n]
        out.append(_tag(r, t, sorted(r.uid(i) for i in ids), refs))
    for cat, attr in ((BuiltInCategory.OST_RoomTags, "Room"),
                      (BuiltInCategory.OST_AreaTags, "Area"),
                      (BuiltInCategory.OST_MEPSpaceTags, "Space")):
        for t in r.collect(category=cat):
            target = _try(lambda: getattr(t, attr))
            out.append(_tag(r, t, [to_text(target.UniqueId)] if target is not None else []))
    return out


def texts(r):
    out = []
    for t in r.collect(TextNote):
        out.append({"uid": to_text(t.UniqueId), "id": revit_utils.id_value(t.Id),
                    "type": r.name_of(_try(lambda: t.GetTypeId())),
                    "view": r.name_of(_try(lambda: t.OwnerViewId)),
                    "text": to_text(_try(lambda: t.Text, u"") or u"").strip(),
                    "width": _r(_try(lambda: t.Width)),
                    "position": _xyz(_try(lambda: t.Coord))})
    return out


def sheets(r):
    out = []
    for s in r.collect(ViewSheet):
        vps = []
        for vid in _try(lambda: list(s.GetAllViewports()), []) or []:
            vp = r.get(vid)
            if vp is None:
                continue
            # origin: where the view's projection lands on the sheet. The box center follows
            # the view's extents, which move when anything in the view regenerates.
            origin = _try(lambda: vp.GetProjectionToSheetTransform().Origin)
            vps.append({"uid": to_text(vp.UniqueId), "view": r.name_of(vp.ViewId),
                        "origin": _xyz(origin),
                        "center": _xyz(_try(lambda: vp.GetBoxCenter()))})
        out.append({"uid": to_text(s.UniqueId), "number": to_text(s.SheetNumber),
                    "name": _name(s), "viewports": vps})
    return out


def schedules(r, log=None):
    out = []
    for vs in r.collect(ViewSchedule):
        if (_try(lambda: vs.IsTemplate, False) or
                _try(lambda: vs.IsTitleblockRevisionSchedule, False)):
            continue
        rows = []
        try:
            body = vs.GetTableData().GetSectionData(SectionType.Body)
            for i in range(body.NumberOfRows):
                rows.append(u"\t".join(
                    to_text(vs.GetCellText(SectionType.Body, i, j) or u"")
                    for j in range(body.NumberOfColumns)))
        except Exception as ex:
            if log:
                log.warn(u"Schedule {0}: {1}".format(_name(vs), to_text(ex)))
        out.append({"uid": to_text(vs.UniqueId), "name": _name(vs), "rows": rows})
    return out


def spaces(r):
    out = []
    for cat in (BuiltInCategory.OST_Rooms, BuiltInCategory.OST_Areas,
                BuiltInCategory.OST_MEPSpaces):
        for s in r.collect(category=cat):
            out.append({"uid": to_text(s.UniqueId), "id": revit_utils.id_value(s.Id),
                        "category": to_text(_try(lambda: s.Category.Name, u"")),
                        "number": to_text(_try(lambda: s.Number, u"") or u""),
                        "name": _name(s),
                        "area": _r(_try(lambda: s.Area)),
                        "perimeter": _r(_try(lambda: s.Perimeter)),
                        "volume": _r(_try(lambda: s.Volume))})
    return out


def warnings(r):
    out = []
    for w in r.doc.GetWarnings():
        out.append({"guid": to_text(_try(lambda: w.GetFailureDefinitionId().Guid, u"")),
                    "text": to_text(_try(lambda: w.GetDescriptionText(), u""))})
    return out


def worksets_closed(doc):
    if not doc.IsWorkshared:
        return False
    for ws in FilteredWorksetCollector(doc).OfKind(WorksetKind.UserWorkset):
        if not ws.IsOpen:
            return True
    return False


def collect(doc, target, source, log=None):
    """One model record (see upgradeqa)."""
    r = _Reader(doc)
    record = {"format": FORMAT, "label": target["label"], "source": source,
              "revit": to_text(doc.Application.VersionNumber),
              "read_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
              "errors": {}}
    sections = [("worksets_closed", lambda: worksets_closed(doc)),
                ("counts", lambda: counts(r)), ("families", lambda: families(r)),
                ("dimensions", lambda: dimensions(r)), ("tags", lambda: tags(r)),
                ("texts", lambda: texts(r)), ("sheets", lambda: sheets(r)),
                ("schedules", lambda: schedules(r, log)), ("spaces", lambda: spaces(r)),
                ("links", lambda: linkcollect.collect(doc, target, source)),
                ("warnings", lambda: warnings(r))]
    for key, read in sections:
        try:
            record[key] = read()
        except Exception as ex:
            record[key] = None
            record["errors"][key] = to_text(ex)
            if log:
                log.warn(u"{0}: couldn't read {1}: {2}".format(target["label"], key,
                                                               to_text(ex)))
    if log:
        log.info(u"{0}: {1} family instances, {2} dimensions, {3} tags, {4} text notes, "
                 u"{5} sheets, {6} schedules, {7} rooms/areas/spaces.".format(
                     target["label"], *[len(record.get(k) or []) for k in (
                         "families", "dimensions", "tags", "texts", "sheets", "schedules",
                         "spaces")]))
    return record
