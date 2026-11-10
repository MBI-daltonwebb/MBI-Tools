# -*- coding: utf-8 -*-
"""Plan which models to link into which, for models that were never linked
(e.g. built from the same template). Pure Python: no Revit API.

A model here is a dict with at least "id" and "label", plus "path" for
local models and "cloud" ({"model_guid": ...}) for cloud models.
"""
import ntpath

from . import naming


def _norm(path):
    return ntpath.normcase(ntpath.normpath(path or ""))


def match_model(models, link_path):
    """id of the model a link points to, or None.

    Exact path first, then file name (without .rvt), which must match exactly
    one model: two models with the same file name count as no match.
    """
    target = _norm(link_path)
    for m in models:
        if m.get("path") and _norm(m["path"]) == target:
            return m["id"]
    name = naming.base_name(link_path or "").lower()
    if not name:
        return None
    hits = [m["id"] for m in models
            if naming.base_name(m.get("path") or m["label"]).lower() == name]
    return hits[0] if len(hits) == 1 else None


def match_guid(models, model_guid):
    guid = str(model_guid or "").lower()
    for m in models:
        cloud = m.get("cloud") or {}
        if guid and str(cloud.get("model_guid", "")).lower() == guid:
            return m["id"]
    return None


def missing_links(models, existing):
    """For each model, the other models it doesn't link yet.

    existing: {id: iterable of ids that model already links}.
    Returns {host id: [target ids]} in model order, hosts with nothing to add left out.
    """
    out = {}
    for host in models:
        have = set(existing.get(host["id"], ()))
        todo = [m["id"] for m in models if m["id"] != host["id"] and m["id"] not in have]
        if todo:
            out[host["id"]] = todo
    return out


def preview_rows(models, plan, existing):
    by_id = dict((m["id"], m) for m in models)
    rows = []
    for m in models:
        add = [by_id[i]["label"] for i in plan.get(m["id"], [])]
        have = [by_id[i]["label"] for i in existing.get(m["id"], ()) if i in by_id and i != m["id"]]
        rows.append([m["label"], ", ".join(add) or "-", ", ".join(have) or "-"])
    return rows
