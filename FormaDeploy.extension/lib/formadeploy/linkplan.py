# -*- coding: utf-8 -*-
"""Plan which models to link into which, for models that were never linked
(e.g. built from the same template). Pure Python: no Revit API.

A model here is a dict with at least "id" and "label", plus "path" for
local models and "cloud" ({"model_guid": ...}) for cloud models.
"""
import ntpath

from . import config, naming


def link_workset(disc):
    """Workset for this discipline's links, using preferred names where defined."""
    return config.PREFERRED_LINK_WORKSET_BY_DISC.get(
        disc, config.LINK_WORKSET_ALIASES.get(
            disc, config.LINK_WORKSET_PREFIX + disc))


def is_link_workset_name(name):
    """Whether a workset name identifies it as link-related."""
    return name.lower().startswith("link")


def models_from_acc_folder(found):
    """ACC folder entries -> cloud models for Link Models."""
    models = []
    for item in found:
        name = item["name"]
        folder = item.get("folder") or ""
        label = (folder + "/" if folder else "") + name
        cloud = {"region": item.get("region"), "project_guid": item["project_guid"],
                 "model_guid": item["model_guid"]}
        models.append({"id": str(item["model_guid"]).lower(), "label": label,
                       "cloud": cloud, "disc": naming.discipline_of(name)})
    return models


def _discipline_components(disc):
    return set(config.DISCIPLINE_COMPONENTS.get(disc, (disc,)))


def plan_templates(templates, pn, name, year, out_folder, exists=None, letters=False):
    """Plan new models from templates.

    templates: [(template path, discipline code)].
    Returns (items, blocking). Each item: template, disc, name, path, and the
    worksets the new model gets (own discipline + LINK_ for every other one).
    """
    items, blocking = [], []
    discs = [d for _, d in templates]
    for i, (tpl, disc) in enumerate(templates):
        fname = ntpath.basename(tpl)
        components = _discipline_components(disc)
        if any(components & _discipline_components(other) for j, other in enumerate(discs)
               if i != j):
            blocking.append("More than one {0} or overlapping discipline template ({1}).".format(
                disc, fname))
            continue
        try:
            model_name = naming.build_name(pn, name, year, disc, letter=letters)
        except naming.InvalidNameError as ex:
            blocking.append("{0}: {1}".format(fname, ex))
            continue
        path = ntpath.join(out_folder, model_name + ".rvt")
        if exists and exists(path):
            blocking.append("{0} already exists; move it or pick another folder.".format(path))
            continue
        own_disciplines = set(config.DISCIPLINE_COMPONENTS.get(disc, (disc,)))
        preferred = [code for code, _ in config.PREFERRED_LINK_WORKSETS
                     if code not in own_disciplines]
        other_codes = [d for d in discs if d != disc and d not in
                       [code for code, _ in config.PREFERRED_LINK_WORKSETS]]
        link_worksets = []
        for code in preferred + other_codes:
            workset = link_workset(code)
            if workset not in link_worksets:
                link_worksets.append(workset)
        items.append({"template": tpl, "disc": disc, "name": model_name, "path": path,
                      "worksets": [config.LEVELS_GRIDS_WORKSET, disc] +
                                  link_worksets})
    return items, sorted(set(blocking), key=blocking.index)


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


def deployment_missing_links(models, existing=None):
    """Plan missing links between deployed models in the same building.

    Deployment models use "key" rather than "id"; existing can override the
    source-file links with links discovered in an opened cloud model.
    """
    if existing is None:
        existing = dict((m["key"], [link.get("key") for link in m.get("links", [])
                                    if link.get("key")]) for m in models)
    out = {}
    for host in models:
        have = set(existing.get(host["key"], ()))
        todo = [m["key"] for m in models
                if m["key"] != host["key"]
                and m.get("bldg", "") == host.get("bldg", "")
                and m["key"] not in have]
        if todo:
            out[host["key"]] = todo
    return out


def deployment_link_worksets(models, host):
    """Preferred link worksets needed by one host's same-building peers."""
    host_key = host["key"]
    building = host.get("bldg", "")
    return sorted(set(link_workset(model["disc"]) for model in models
                     if model["key"] != host_key and model.get("bldg", "") == building))


def preview_rows(models, plan, existing):
    by_id = dict((m["id"], m) for m in models)
    rows = []
    for m in models:
        add = [by_id[i]["label"] for i in plan.get(m["id"], [])]
        have = [by_id[i]["label"] for i in existing.get(m["id"], ()) if i in by_id and i != m["id"]]
        rows.append([m["label"], ", ".join(add) or "-", ", ".join(have) or "-"])
    return rows
