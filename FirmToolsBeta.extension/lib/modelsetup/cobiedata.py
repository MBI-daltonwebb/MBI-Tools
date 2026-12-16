# -*- coding: utf-8 -*-
"""COBie Data in one open model: read elements for cobieplan, find rooms in the
architectural link, write the planned values. Revit API; the decisions are in
cobieplan (pure). Unverified until TESTING.md says so.

Rooms come from this model. Components are the categories in
config.COBIE_COMPONENT_CATEGORIES. A component's code (JSN) is read from the
component, or else from its type. Values are text parameters only.

Room lookup (config.COBIE_ROOM_LOOKUP, off until tested): each room in this
model and in every loaded link becomes a roomzone.Zone (its boundary loops and
height range, in its own model's coordinates). The element's point (insertion
point, curve midpoint, bounding-box center) is moved into each model's
coordinates and matched with the rooms extended up, down and out by
config.COBIE_ROOM_EXTEND_TOP_FT / _BOTTOM_FT / _SIDE_FT, the way dRofus extends
rooms (roomzone has the rules).
"""
from Autodesk.Revit.DB import (BuiltInCategory, CheckoutStatus, ElementId,
                               FilteredElementCollector, LocationCurve, LocationPoint,
                               ModelUpdatesStatus, RevitLinkInstance, SpatialElementBoundaryOptions,
                               StorageType, Transaction, Transform, WorksharingUtils)

from . import cobieplan, config, roomzone, shared  # noqa: F401
from formadeploy import revit_utils
from modelaudit.csvio import to_text


def _eid_text(element_id):
    return u"{0}".format(revit_utils.id_value(element_id))


def _element_id(text):
    """ElementId from its number as text: Int64 on Revit 2024+, int before."""
    from System import Int64
    try:
        return ElementId(Int64(int(text)))
    except Exception:
        return ElementId(int(text))  # api-ok: 2023 fallback after Int64


def _value(param):
    if param is None:
        return None
    try:
        if param.StorageType == StorageType.String:
            return to_text(param.AsString())
        return to_text(param.AsValueString())
    except Exception:
        return u""


def _read(el, name):
    """Text value of a parameter by name, or None if the element hasn't got it."""
    if el is None or not name:
        return None
    return _value(el.LookupParameter(name))


def _values(el, names):
    out = {}
    for n in names:
        v = _read(el, n)
        if v is not None:
            out[n] = v
    return out


def _categories():
    out = []
    for name in config.COBIE_COMPONENT_CATEGORIES:
        bic = getattr(BuiltInCategory, name, None)
        if bic is not None:
            out.append(bic)
    return out


def _rooms(doc):
    """Placed rooms (area > 0) of a document."""
    out = []
    for r in FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Rooms) \
            .WhereElementIsNotElementType():
        try:
            if r.Area > 0:
                out.append(r)
        except Exception:
            pass
    return out


def _zones(rdoc):
    """roomzone.Zone for every placed room of a document (its own coordinates)."""
    opts = SpatialElementBoundaryOptions()
    out = []
    for room in _rooms(rdoc):
        box = room.get_BoundingBox(None)
        if box is None:
            continue
        loops = []
        try:
            for segments in room.GetBoundarySegments(opts) or []:
                pts = []
                for seg in segments:
                    for q in list(seg.GetCurve().Tessellate())[:-1]:
                        pts.append((q.X, q.Y))
                if len(pts) >= 3:
                    loops.append(pts)
        except Exception:
            continue
        if loops:
            out.append(roomzone.Zone(_room_info(room), loops, box.Min.Z, box.Max.Z))
    return out


class RoomFinder(object):
    """Finds the room a host element sits in, in this model or a loaded link,
    with rooms extended up, down and out (roomzone)."""

    def __init__(self, doc):
        self.sources = []      # (inverse transform, zones)
        self.unloaded = 0      # link instances whose document isn't loaded
        own = _zones(doc)
        if own:
            self.sources.append((Transform.Identity, own))
        for li in FilteredElementCollector(doc).OfClass(RevitLinkInstance):
            ldoc = li.GetLinkDocument()
            if ldoc is None:
                self.unloaded += 1
                continue
            zones = _zones(ldoc)
            if zones:
                self.sources.append((li.GetTotalTransform().Inverse, zones))

    @staticmethod
    def _points(el):
        out = []
        loc = el.Location
        if isinstance(loc, LocationPoint):
            out.append(loc.Point)
        elif isinstance(loc, LocationCurve):
            out.append(loc.Curve.Evaluate(0.5, True))
        box = el.get_BoundingBox(None)
        if box is not None:
            out.append(box.Min.Add(box.Max).Divide(2.0))
        return out

    def find(self, el):
        """(room info or None, roomzone match kind, detail)."""
        best = (None, roomzone.NONE, u"")
        rank = {roomzone.INSIDE: 0, roomzone.EXTENDED: 1, roomzone.AMBIGUOUS: 2,
                roomzone.NONE: 3}
        points = self._points(el)
        for inverse, zones in self.sources:
            local = [inverse.OfPoint(p) for p in points]
            zone, kind, detail = roomzone.first_match(
                zones, [(q.X, q.Y, q.Z) for q in local], config.COBIE_ROOM_EXTEND_TOP_FT,
                config.COBIE_ROOM_EXTEND_BOTTOM_FT, config.COBIE_ROOM_EXTEND_SIDE_FT)
            if rank[kind] < rank[best[1]]:
                best = (zone.info if zone is not None else None, kind, detail)
                if kind == roomzone.INSIDE:
                    break
        return best


def _room_info(room):
    guid = _read(room, config.COBIE_ROOM_GUID_SOURCE_PARAM) \
        if config.COBIE_ROOM_GUID_SOURCE_PARAM else None
    return {"guid": guid if guid else to_text(room.UniqueId),
            "number": to_text(room.Number),
            "name": to_text(revit_utils.element_name(room))}


def read(doc, fields, room_lookup=None, notes=None):
    """Elements for cobieplan.plan. fields: cobieplan field names (defaults + any
    given). room_lookup: None = config.COBIE_ROOM_LOOKUP."""
    f = dict(cobieplan.DEFAULT_FIELDS)
    f.update(fields or {})
    lookup = config.COBIE_ROOM_LOOKUP if room_lookup is None else room_lookup
    finder = None
    if lookup:
        finder = RoomFinder(doc)
        if notes is not None:
            if not finder.sources:
                notes.append(u"no rooms in this model or its loaded links")
            if finder.unloaded:
                notes.append(u"{0} link(s) not loaded, their rooms weren't searched".format(
                    finder.unloaded))
    out = []
    for r in _rooms(doc):
        out.append({"id": _eid_text(r.Id), "kind": cobieplan.ROOM,
                    "code": _read(r, config.COBIE_ROOM_CODE_PARAM) or u"",
                    "values": _values(r, [f["room_category"]])})
    for bic in _categories():
        for el in FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType():
            tid = el.GetTypeId()
            if tid is None or tid == ElementId.InvalidElementId:
                continue
            typ = doc.GetElement(tid)
            code = _read(el, config.COBIE_JSN_PARAM) or _read(typ, config.COBIE_JSN_PARAM) or u""
            values = _values(el, [f["component_space"], f["room_guid"]])
            values.update(_values(typ, [f["type_category"]]))
            item = {"id": _eid_text(el.Id), "kind": cobieplan.COMPONENT,
                    "type_id": _eid_text(tid), "code": code, "values": values,
                    "room_lookup": bool(lookup)}
            if lookup:
                item["room"], item["room_match"], item["room_detail"] = finder.find(el)
            out.append(item)
    return out


def _blocked(doc, element_id):
    """Reason this element can't be changed by us now, or None."""
    if not doc.IsWorkshared:
        return None
    try:
        if WorksharingUtils.GetCheckoutStatus(doc, element_id) == \
                CheckoutStatus.OwnedByOtherUser:
            return cobieplan.OWNED
    except Exception:
        pass
    try:
        if WorksharingUtils.GetModelUpdatesStatus(doc, element_id) == \
                ModelUpdatesStatus.UpdatedInCentral:
            return cobieplan.UPDATED
    except Exception:
        pass
    return None


def write(doc, edits, comment=u"COBie Data"):
    """Write planned edits in one transaction. Returns (results, exceptions):
    results {(element id, parameter): cobieplan.WRITTEN or a reason},
    exceptions [(element id, reason, detail)] for elements not changed."""
    results, problems = {}, []
    by_element = {}
    for e in edits:
        by_element.setdefault(e[0], []).append(e)
    t = Transaction(doc, comment)
    t.Start()
    written = 0
    try:
        for eid, items in by_element.items():
            element_id = _element_id(eid)
            el = doc.GetElement(element_id)
            reason = None if el is not None else u"element not found"
            reason = reason or _blocked(doc, element_id)
            if reason:
                for e in items:
                    results[(eid, e[2])] = reason
                problems.append((eid, reason, u", ".join(e[2] for e in items)))
                continue
            for e in items:
                param = el.LookupParameter(e[2])
                if param is None or param.IsReadOnly or param.StorageType != StorageType.String:
                    why = u"{0}: {1}".format(cobieplan.NOT_SET, u"not a writable text parameter")
                    results[(eid, e[2])] = why
                    problems.append((eid, cobieplan.NOT_SET, e[2]))
                    continue
                try:
                    ok = param.Set(e[4])
                    detail = e[2]
                except Exception as ex:
                    ok = False
                    detail = u"{0}: {1}".format(e[2], to_text(ex))
                if not ok:
                    problems.append((eid, cobieplan.NOT_SET, detail))
                results[(eid, e[2])] = cobieplan.WRITTEN if ok else cobieplan.NOT_SET
                if ok:
                    written += 1
    except Exception:
        t.RollBack()
        raise
    if written:
        t.Commit()
    else:
        t.RollBack()
    return results, problems
