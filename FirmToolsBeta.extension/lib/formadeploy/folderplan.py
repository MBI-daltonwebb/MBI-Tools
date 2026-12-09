# -*- coding: utf-8 -*-
"""Deploy to Folder: the same deployment as Deploy Models, but each model is saved
as a workshared local central in a folder (e.g. the project folder on the file
server) instead of uploaded to Forma. Pure Python; unit-tested.

The job file is a normal Deploy job (manifest) with job["target"] = "folder".
Each building's entry in job["folders"] holds a folder path instead of a Forma
folder. Each model gets "central_path" (where its central goes) and, once
saved, "central" (the saved path). Deploy Models' Resume Job doesn't run these
jobs; Deploy to Folder resumes them itself.
"""
import ntpath

from . import linkplan, manifest

TARGET = "folder"

PENDING = manifest.PENDING   # not saved yet
SAVED = "saved"              # central saved, links not added yet
LINKED = "linked"            # done
FAILED = manifest.FAILED     # see "error"; has "central" if the save worked

# Revit and Windows refuse longer full paths for a central (and its backup folder).
MAX_PATH = 250


def folder_entry(path):
    return {"path": path, "label": path}


def new_job(source_folder, folders, new_pn, new_name, new_year):
    """folders: {building code or "": folder_entry(path)}"""
    job = manifest.new_job(source_folder, folders, new_pn, new_name, new_year)
    job["target"] = TARGET
    job.pop("hub_id", None)
    return job


def is_folder_job(job):
    return job.get("target") == TARGET


def _norm(path):
    return ntpath.normcase(ntpath.normpath(path or ""))


def is_local_drive(path):
    """True for a folder on this PC's C: drive (not a shared location)."""
    return _norm(path).startswith("c:")


def plan_paths(models, folders, exists=None):
    """Give each model its "central_path". Returns (blocking, warnings).

    Never overwrite: an existing file at the target blocks the run, unless the
    model already records it as its own saved central (a resumed job).
    """
    blocking, warnings = [], []
    seen = {}
    sources = set(_norm(m.get("source_path")) for m in models)
    for code in sorted(folders):
        if is_local_drive(folders[code]["path"]):
            warnings.append("{0}: {1} is on this PC's C: drive; other people can't open "
                            "centrals there.".format(code or "Target folder",
                                                     folders[code]["path"]))
    for m in models:
        entry = folders.get(m.get("bldg") or "")
        if entry is None:
            blocking.append("{0}: no target folder for building '{1}'.".format(
                m["new_name"], m.get("bldg") or "(none)"))
            continue
        path = ntpath.join(entry["path"], m["new_name"] + ".rvt")
        m["central_path"] = path
        n = _norm(path)
        if n in seen:
            blocking.append("{0} and {1} would both be saved as {2}.".format(
                seen[n], m["old_name"], path))
            continue
        seen[n] = m["old_name"]
        if n in sources:
            blocking.append("{0} is one of the source models; pick another target "
                            "folder.".format(path))
            continue
        if len(path) > MAX_PATH:
            blocking.append("{0}: the path is {1} characters (limit {2}); pick a shorter "
                            "folder.".format(path, len(path), MAX_PATH))
            continue
        own = m.get("central") and _norm(m["central"]) == n
        if exists and not own and exists(path):
            blocking.append("{0} already exists; move it or pick another folder. Existing "
                            "files are never overwritten.".format(path))
    return blocking, warnings


def link_models(models):
    """Job models as linkplan models (for linker): id = key, path = central."""
    out = []
    for m in models:
        out.append({"id": m["key"], "label": m["new_name"], "disc": m.get("disc"),
                    "path": m.get("central") or m.get("central_path"),
                    "workshared": True})
    return out


def links_to_add(models, host, existing_keys):
    """(targets, waiting) for one host: same-building peers it doesn't link yet.

    targets are linker models for peers already saved; waiting are the new
    names of peers that haven't been saved (their link is added on resume).
    """
    missing = linkplan.deployment_missing_links(
        models, {host["key"]: set(existing_keys)}).get(host["key"], [])
    by_key = dict((m["key"], m) for m in models)
    lm = dict((x["id"], x) for x in link_models(models))
    targets, waiting = [], []
    for key in missing:
        if by_key[key].get("central"):
            targets.append(lm[key])
        else:
            waiting.append(by_key[key]["new_name"])
    return targets, waiting


def summary_rows(job):
    return [[m["old_name"], m["key"], m.get("central") or m.get("central_path") or m["new_name"],
             m["status"], m.get("error") or ""] for m in job["models"]]
