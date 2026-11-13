# -*- coding: utf-8 -*-
"""Plan an upgrade of standard templates/models to this Revit version. Pure; unit-tested.

Revit only upgrades a file by opening it in the newer version and saving it,
so each file is opened and saved as a new file in an output folder. Sources
are never changed or overwritten. A Revit year in the file name (e.g.
"Firm Mechanical 2025.rte") is changed to the new year.
"""
import ntpath
import os
import re

EXTENSIONS = (".rte", ".rvt")

UPGRADE = "upgrade"
SKIP = "skip"

_YEAR = re.compile(r"(?<![0-9])(20\d{2})(?![0-9])")
_BACKUP = re.compile(r"\.\d{4}\.(rvt|rte|rfa)$", re.IGNORECASE)
_SKIP_DIR_WORDS = ("backup", "archive", "revit_temp", "superseded")


def _skip_dir(name):
    low = name.lower()
    return name.startswith(("_", ".")) or any(w in low for w in _SKIP_DIR_WORDS)


def find_files(folder, extensions=EXTENSIONS, subfolders=True):
    """Templates/models in folder (and every subfolder level), sorted. Skips Revit
    backups (name.0001.rte) and folders starting with _ or named backup/archive."""
    exts = tuple(e.lower() for e in extensions)
    out = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if subfolders and not _skip_dir(d))
        for f in sorted(files):
            if f.lower().endswith(exts) and not _BACKUP.search(f):
                out.append(os.path.join(root, f))
    return out


def new_file_name(fname, target_year, source_year=None):
    """File name with the Revit year changed to target_year.

    The source version is replaced wherever it appears; if it isn't known,
    the last year in the name older than the target. Names without a year
    are unchanged.
    """
    target = str(target_year)
    base, ext = os.path.splitext(fname)
    if source_year and str(source_year) != target and _has_year(base, str(source_year)):
        return _YEAR.sub(lambda m: target if m.group(1) == str(source_year) else m.group(1),
                         base) + ext
    older = [m for m in _YEAR.finditer(base) if 2000 < int(m.group(1)) < int(target)]
    if not older:
        return fname
    m = older[-1]
    return base[:m.start()] + target + base[m.end():] + ext


def _has_year(base, year):
    return any(m.group(1) == year for m in _YEAR.finditer(base))


def _version_int(value):
    try:
        return int(str(value).strip()[:4])
    except (TypeError, ValueError):
        return None


def _norm(path):
    return ntpath.normcase(ntpath.normpath(path or ""))


def _out_dir(source, src_root, out_root):
    """Same subfolder under out_root as source has under src_root."""
    try:
        rel = os.path.relpath(os.path.dirname(source), src_root)
    except ValueError:  # different drive
        rel = "."
    if rel == "." or rel.startswith(".."):
        return out_root
    return os.path.join(out_root, rel)


def plan(files, src_root, out_root, target_year, infos, exists=os.path.exists):
    """One item per file: {"source", "version", "workshared", "name", "path",
    "action" (upgrade/skip), "note"}.

    infos: {path: {"version": "2024", "workshared": bool}}, or {"error": text}
    when the file couldn't be read. Never overwrites: a file whose output
    already exists (or that two sources would both write) is skipped.
    """
    target = _version_int(target_year)
    items, taken = [], set()
    for src in files:
        info = infos.get(src) or {}
        ver = info.get("version")
        name = new_file_name(os.path.basename(src), target_year, ver)
        path = os.path.join(_out_dir(src, src_root, out_root), name)
        item = {"source": src, "version": ver, "workshared": bool(info.get("workshared")),
                "name": name, "path": path, "action": UPGRADE, "note": ""}
        src_ver = _version_int(ver)
        if info.get("error"):
            item["action"], item["note"] = SKIP, "couldn't read it: " + info["error"]
        elif src_ver is not None and target is not None and src_ver > target:
            item["action"], item["note"] = SKIP, "newer than this Revit ({0})".format(src_ver)
        elif src_ver is not None and src_ver == target:
            item["action"], item["note"] = SKIP, "already Revit {0}".format(src_ver)
        elif _norm(path) == _norm(src):
            item["action"], item["note"] = SKIP, "the new file would replace the original"
        elif _norm(path) in taken:
            item["action"], item["note"] = SKIP, "another file has the same new name"
        elif exists(path):
            item["action"], item["note"] = SKIP, "already exists in the output folder"
        elif src_ver is None:
            item["note"] = "version unknown"
        if item["action"] == UPGRADE:
            taken.add(_norm(path))
            if item["workshared"]:
                item["note"] = (item["note"] + "; " if item["note"] else "") + \
                    "saved as a new workshared central"
        items.append(item)
    return items
