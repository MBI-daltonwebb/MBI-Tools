# -*- coding: utf-8 -*-
"""What to copy and delete when publishing the tester copy (D100). Pure Python.

Files are compared by size and modified time. version.json is written by the publish
script last, so it is never copied or deleted here.
"""
import fnmatch

from . import version

SKIP_DIRS = (u"__pycache__", u".git", u"_backups")
SKIP_FILES = (u"*.pyc", u"*.pyo", u"*_forma_deploy_*", u"_forma_deploy_*", u"*.log",
              u"aps_credentials.json", u"*.secret.json", u"*.rvt", u"*.rfa", u"*.rte",
              u"*.rft", u"Thumbs.db", u"desktop.ini", u"*.tmp")

# Modified times on network shares and OneDrive can be off by up to 2 seconds.
MTIME_SLACK = 2.0


def included(relpath):
    """Whether a file (path relative to the extension folder, / or \\ separators) is published."""
    parts = relpath.replace(u"\\", u"/").split(u"/")
    if any(p in SKIP_DIRS for p in parts[:-1]):
        return False
    name = parts[-1]
    if name == version.VERSION_FILE:
        return False
    return not any(fnmatch.fnmatch(name.lower(), pat.lower()) for pat in SKIP_FILES)


def plan(src, dst):
    """src, dst: {relpath: (size, mtime)}. Returns (copies, deletes), each sorted.
    A file is copied when it's new, its size differs, or the source is newer."""
    copies = []
    for rel, (size, mtime) in src.items():
        if not included(rel):
            continue
        old = dst.get(rel)
        if old is None or old[0] != size or mtime > old[1] + MTIME_SLACK:
            copies.append(rel)
    keep = set(r for r in src if included(r))
    deletes = [r for r in dst if r not in keep and r.replace(u"\\", u"/").split(u"/")[-1] != version.VERSION_FILE]
    return sorted(copies), sorted(deletes)


# Windows' path limit. pyRevit skips buttons whose files are past it without an error
# (2026-12-10: a tester's copy in a deep OneDrive folder lost every stacked button).
MAX_PATH = 260
# Room left for longer file names in later versions.
PATH_MARGIN = 20


def longest_path(root, relpaths):
    """(length, full path) of the longest root + relpath among the published files."""
    best = (0, u"")
    for rel in relpaths:
        if not included(rel):
            continue
        full = root.rstrip(u"\\/") + u"\\" + rel.replace(u"/", u"\\")
        if len(full) > best[0]:
            best = (len(full), full)
    return best


def path_problem(root, relpaths):
    """None if every file fits, else a message (too long, or within PATH_MARGIN of the limit)."""
    length, full = longest_path(root, relpaths)
    if length >= MAX_PATH:
        return (u"Paths are too long here: the deepest file is {0} characters (Windows' limit is {1}), "
                u"so pyRevit will skip buttons. Use a shorter folder, e.g. C:\\FirmTools.\n  {2}"
                ).format(length, MAX_PATH, full)
    if length > MAX_PATH - PATH_MARGIN:
        return (u"Paths are close to the limit: the deepest file is {0} characters (Windows' limit is {1}). "
                u"A shorter folder is safer, e.g. C:\\FirmTools.\n  {2}").format(length, MAX_PATH, full)
    return None


def version_info(published, commit, user, uncommitted):
    """The dict written to version.json."""
    return {u"published": published, u"commit": commit or u"",
            u"published_by": user or u"", u"uncommitted": bool(uncommitted)}
