# -*- coding: utf-8 -*-
"""Link health and worksharing checks for an open model."""
from Autodesk.Revit.DB import (FilteredElementCollector, RevitLinkInstance,
                               RevitLinkType)

from . import relink, revit_utils


def link_rows(doc):
    """[[name, location, status, attachment, nested, problem]], problem_count."""
    rows, problems = [], 0
    cloud_link_ids = set()
    for instance in FilteredElementCollector(doc).OfClass(RevitLinkInstance):
        linked_doc = instance.GetLinkDocument()
        if linked_doc is not None and linked_doc.IsModelInCloud:
            cloud_link_ids.add(revit_utils.id_value(instance.GetTypeId()))
    for lt in FilteredElementCollector(doc).OfClass(RevitLinkType):
        mp = relink.current_path(doc, lt)
        name = revit_utils.element_name(lt)
        shown = relink.visible_path(mp, name) if mp is not None else name
        is_cloud = ((mp is not None and mp.CloudPath) or
                    revit_utils.id_value(lt.Id) in cloud_link_ids)
        if is_cloud:
            where = "Cloud"
        elif shown.startswith("\\\\"):
            where = "Network"
        else:
            where = "Local"
        try:
            status = str(lt.GetLinkedFileStatus())
        except Exception:
            status = "?"
        issues = []
        if where != "Cloud":
            issues.append("not a cloud path")
        if status not in ("Loaded", "?"):
            issues.append(status)
        if issues:
            problems += 1
        rows.append([shown, where, status, str(lt.AttachmentType),
                     "yes" if lt.IsNestedLink else "", ", ".join(issues)])
    return rows, problems


def worksharing_line(doc):
    if not doc.IsModelInCloud:
        return "This model is not a cloud model."
    problem = revit_utils.cloud_worksharing_problem(doc)
    if problem is None:
        return "Cloud worksharing is set up correctly."
    return "Cloud worksharing problem: " + problem + "."
