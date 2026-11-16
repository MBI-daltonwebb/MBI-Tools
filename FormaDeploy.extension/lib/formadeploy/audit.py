# -*- coding: utf-8 -*-
"""Read local models WITHOUT opening them: version, worksharing, links."""
import os
import re

from Autodesk.Revit.DB import (BasicFileInfo, ExternalFileReferenceType, ModelPathUtils,
                               TransmissionData)

from . import naming


_SKIP_DIR_WORDS = ("backup", "archive", "revit_temp", "superseded")


def _files(folder, ext):
    return [os.path.join(folder, f) for f in sorted(os.listdir(folder))
            if f.lower().endswith(ext) and not re.search(r"\.\d{4}\.[a-z]{3}$", f.lower())]


def _skip_dir(name):
    low = name.lower()
    return name.startswith(("_", ".")) or any(w in low for w in _SKIP_DIR_WORDS)


def _list(folder, ext, subfolders=True):
    out = _files(folder, ext)
    if subfolders:
        for d in sorted(os.listdir(folder)):
            full = os.path.join(folder, d)
            if os.path.isdir(full) and not _skip_dir(d):
                out.extend(_files(full, ext))
    return out


def list_models(folder, subfolders=True):
    """.rvt files in folder and optionally its immediate subfolders (e.g. one per building),
    skipping Revit backups and backup/archive folders."""
    return _list(folder, ".rvt", subfolders=subfolders)


def list_templates(folder):
    """.rte templates in folder and its immediate subfolders, same skipping rules."""
    return _list(folder, ".rte")


def _subfolder(path, root):
    """Immediate subfolder of root the model is in; '' if it's in root or outside it."""
    try:
        sub = os.path.relpath(os.path.dirname(path), root)
    except ValueError:  # different drive
        return ""
    if sub in (".", "") or sub.startswith("..") or os.sep in sub or "/" in sub:
        return ""
    return naming.clean_building(sub)


def suggest_buildings(paths, root):
    """Subfolder names that would work as building names, to pre-fill the prompt."""
    out = []
    for p in paths:
        sub = _subfolder(p, root)
        if sub and sub not in out and naming.validate_building(sub) is None:
            out.append(sub)
    return out


def guess_building(path, root, buildings):
    """Which of the job's buildings a model is in: from its file name, else its
    subfolder name, else ''."""
    parsed = naming.parse(path, buildings)
    if parsed and parsed.bldg:
        return parsed.bldg
    sub = _subfolder(path, root)
    return sub if sub in [naming.clean_building(b) for b in buildings] else ""


def _version(info):
    raw = getattr(info, "Format", None) or getattr(info, "SavedInVersion", "") or ""
    m = re.search(r"(20\d{2})", str(raw))
    return m.group(1) if m else None


def audit_model(path):
    info = BasicFileInfo.Extract(path)
    result = {
        "path": path,
        "version": _version(info),
        "workshared": bool(info.IsWorkshared),
        "links": [],
    }
    td = TransmissionData.ReadTransmissionData(
        ModelPathUtils.ConvertUserVisiblePathToModelPath(path))
    if td is not None:
        for ref_id in td.GetAllExternalFileReferenceIds():
            ref = td.GetLastSavedReferenceData(ref_id)
            if ref.ExternalFileReferenceType == ExternalFileReferenceType.RevitLink:
                result["links"].append(
                    ModelPathUtils.ConvertModelPathToUserVisiblePath(ref.GetPath()))
    return result
