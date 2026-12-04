# -*- coding: utf-8 -*-
"""Read the links and coordinates of one open model into the records linkcheck
checks. Revit API; read-only.

Shared coordinates of a point: doc.ActiveProjectLocation.GetTotalTransform().Inverse
applied to the point in the model's own (internal) coordinates.
"""
import math
import os

from Autodesk.Revit.DB import (BasePoint, FilteredElementCollector, RevitLinkInstance,
                               RevitLinkType, XYZ)

from . import linkcheck, opener, shared  # noqa: F401
from .csvio import to_text
from formadeploy import relink, revit_utils, upgrader


def _try(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _xyz(p):
    return [p.X, p.Y, p.Z]


def _to_shared(doc):
    """Function: internal XYZ -> shared XYZ for doc."""
    t = doc.ActiveProjectLocation.GetTotalTransform().Inverse
    return t.OfPoint


def _samples(to_shared, transform=None):
    out = []
    for x, y, z in linkcheck.SAMPLE_POINTS:
        p = XYZ(x, y, z)
        if transform is not None:
            p = transform.OfPoint(p)
        out.append(_xyz(to_shared(p)))
    return out


def _workset_name(doc, element):
    if not doc.IsWorkshared:
        return u""
    return _try(lambda: to_text(doc.GetWorksetTable().GetWorkset(element.WorksetId).Name), u"")


def _instance_record(doc, inst, to_shared):
    ldoc = _try(inst.GetLinkDocument)
    link_samples = None
    if ldoc is not None:
        link_samples = _try(lambda: _samples(_to_shared(ldoc)))
    return {"id": revit_utils.id_value(inst.Id),
            "pinned": _try(lambda: bool(inst.Pinned)),
            "workset": _workset_name(doc, inst),
            "samples": _try(lambda: _samples(to_shared, inst.GetTotalTransform())),
            "link_samples": link_samples}


def _link_record(doc, lt, instances, to_shared):
    name = to_text(revit_utils.element_name(lt)) or u"(unnamed link)"
    mp = relink.current_path(doc, lt)
    path = to_text(relink.visible_path(mp, u"")) if mp is not None else u""
    is_cloud = bool(mp is not None and _try(lambda: mp.CloudPath, False))
    guid = _try(lambda: str(mp.GetModelGUID()), u"") if is_cloud else u""
    if not guid:
        # A loaded cloud link whose stored path doesn't say so (was Link Health; D85).
        for inst in instances:
            ldoc = _try(inst.GetLinkDocument)
            if ldoc is not None and _try(lambda: ldoc.IsModelInCloud, False):
                is_cloud = True
                guid = opener.cloud_ids(ldoc)[1]
                break
    kind = linkcheck.where(path, is_cloud)
    file_exists = file_version = None
    if kind in (linkcheck.LOCAL, linkcheck.NETWORK) and path:
        file_exists = os.path.isfile(path)
        if file_exists:
            file_version = upgrader.file_info(path).get("version")
    return {"name": name, "path": path, "where": kind,
            "key": linkcheck.model_key("cloud" if is_cloud else "local", guid,
                                       None if is_cloud else path),
            "status": _try(lambda: to_text(lt.GetLinkedFileStatus()), u"?"),
            "attachment": _try(lambda: to_text(lt.AttachmentType), u""),
            "nested": bool(_try(lambda: lt.IsNestedLink, False)),
            "file_exists": file_exists, "file_version": file_version,
            "instances": [_instance_record(doc, i, to_shared) for i in instances]}


def _cloud_worksharing(doc, target):
    """None (not a cloud model), WS_OK, WS_NOT_CHECKED or what's wrong (D85).
    A detached copy has no central model to check."""
    if _try(lambda: doc.IsDetached, False):
        return linkcheck.WS_NOT_CHECKED if target["kind"] == "cloud" else None
    if not _try(lambda: doc.IsModelInCloud, False):
        return None
    problem = _try(lambda: revit_utils.cloud_worksharing_problem(doc), linkcheck.WS_NOT_CHECKED)
    return to_text(problem) if problem else linkcheck.WS_OK


def collect(doc, target, source):
    """One model record (see linkcheck) for an open document."""
    to_shared = _to_shared(doc)
    loc = doc.ActiveProjectLocation
    angle = _try(lambda: math.degrees(loc.GetProjectPosition(XYZ.Zero).Angle))
    pbp = _try(lambda: _xyz(to_shared(BasePoint.GetProjectBasePoint(doc).Position)))
    survey = _try(lambda: _xyz(BasePoint.GetSurveyPoint(doc).Position))

    by_type = {}
    for inst in FilteredElementCollector(doc).OfClass(RevitLinkInstance):
        by_type.setdefault(revit_utils.id_value(inst.GetTypeId()), []).append(inst)
    links = []
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        links.append(_link_record(doc, lt, by_type.get(revit_utils.id_value(lt.Id), []),
                                  to_shared))
    links.sort(key=lambda l: l["name"].lower())

    # Identify the model by its target: a detached copy has no path or cloud ID of its own.
    if target["kind"] == "cloud":
        key = linkcheck.model_key("cloud", target["cloud"]["model_guid"])
    else:
        key = linkcheck.model_key("local", path=target["path"])
    return {"label": target["label"], "source": source, "kind": target["kind"], "key": key,
            "path": target.get("path") or u"", "workshared": bool(doc.IsWorkshared),
            "site": _try(lambda: to_text(loc.Name), u""),
            "origin": _xyz(to_shared(XYZ.Zero)), "angle": angle, "pbp": pbp,
            "survey": survey, "samples": _samples(to_shared), "links": links,
            "cloud_worksharing": _cloud_worksharing(doc, target)}
