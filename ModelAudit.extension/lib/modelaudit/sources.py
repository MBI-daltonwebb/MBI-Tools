# -*- coding: utf-8 -*-
"""Which models to audit. Pure Python.

A target is a dict:
  local: {"kind": "local", "label": "Model.rvt", "path": "C:\\...\\Model.rvt"}
  cloud: {"kind": "cloud", "label": "Model", "cloud": {"region", "project_guid", "model_guid"}}
"""
import os
import re

# Revit's own backups (Model.0001.rvt) and backup/temp folders aren't models to audit.
_BACKUP_FILE = re.compile(r"\.\d{4}\.(rvt|rte)$", re.IGNORECASE)
_SKIP_DIRS = ("revit_temp",)


def _is_backup_dir(name):
    low = name.lower()
    return low.endswith("_backup") or low in _SKIP_DIRS


def collect_files(folder, include_rvt=True, include_rte=True, recurse=False):
    """Sorted .rvt/.rte paths in folder. Skips Revit backups (Model.0001.rvt)
    and *_backup / Revit_temp folders."""
    exts = tuple(e for e, on in ((".rvt", include_rvt), (".rte", include_rte)) if on)
    if not exts:
        return []
    found = []
    if recurse:
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if not _is_backup_dir(d)]
            for name in files:
                if name.lower().endswith(exts) and not _BACKUP_FILE.search(name):
                    found.append(os.path.join(root, name))
    else:
        for name in os.listdir(folder):
            full = os.path.join(folder, name)
            if os.path.isfile(full) and name.lower().endswith(exts) \
                    and not _BACKUP_FILE.search(name):
                found.append(full)
    return sorted(found, key=lambda p: p.lower())


def local_target(path, base_folder=None):
    label = os.path.relpath(path, base_folder) if base_folder else os.path.basename(path)
    return {"kind": "local", "label": label, "path": path}


def cloud_target(name, project_guid, model_guid, region):
    return {"kind": "cloud", "label": name,
            "cloud": {"region": region, "project_guid": str(project_guid),
                      "model_guid": str(model_guid)}}


def targets_from_job(job):
    """Cloud models from a Forma Deploy job file (already loaded). Models that
    never reached the cloud are left out."""
    out = []
    for m in job.get("models", []):
        cloud = m.get("cloud")
        if not cloud or not cloud.get("model_guid"):
            continue
        out.append(cloud_target(m.get("new_name") or m.get("old_name") or cloud["model_guid"],
                                cloud["project_guid"], cloud["model_guid"],
                                cloud.get("region") or job.get("region") or "US"))
    return sorted(out, key=lambda t: t["label"].lower())


def dedupe(targets):
    """Drop repeats (same file or same cloud model), keeping the first."""
    seen, out = set(), []
    for t in targets:
        if t["kind"] == "cloud":
            k = ("cloud", t["cloud"]["model_guid"].lower())
        else:
            k = ("local", os.path.normcase(os.path.normpath(t["path"])))
        if k not in seen:
            seen.add(k)
            out.append(t)
    return out


def truthy(value):
    """Settings that may arrive as text: 'false', 'no', '0' and '' are False.
    (The Dynamo version used bool('false'), which is True, so 'search
    subfolders' was always on.)"""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() not in ("", "0", "false", "no", "off")
