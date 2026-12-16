# -*- coding: utf-8 -*-
"""Which copy of Firm Tools Beta is running, and is a newer one published? Pure Python (D100).

tools/publish_beta.py writes version.json into the published copy. startup.py records the
stamp of the copy pyRevit loaded; the About / Update button reads version.json again and
compares. A copy with no version.json is a development copy (the repo).
"""
import io
import json
import os

VERSION_FILE = u"version.json"
ENV_LOADED = u"FIRMTOOLSBETA_LOADED_VERSION"

DEV = u"dev"
CURRENT = u"current"
UPDATE = u"update"
UNKNOWN = u"unknown"


def extension_root(path):
    """The FirmToolsBeta.extension folder that path is in (or None)."""
    p = os.path.abspath(path)
    while True:
        if p.lower().endswith(u".extension"):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            return None
        p = parent


def read(root):
    """version.json of the extension at root as a dict, or None if there isn't a readable one."""
    path = os.path.join(root, VERSION_FILE)
    if not os.path.isfile(path):
        return None
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (IOError, OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def stamp(info):
    """'2026-12-10 12:30 (a26ea8d)' from a version dict; '' for None or an empty one."""
    if not info:
        return u""
    when = info.get(u"published") or u""
    commit = info.get(u"commit") or u""
    if when and commit:
        return u"{0} ({1})".format(when, commit)
    return when or commit


def status(loaded, on_disk):
    """(code, message). loaded: stamp recorded at startup ('' / None if not recorded).
    on_disk: version dict read now (None for a development copy)."""
    now = stamp(on_disk)
    if not now:
        return DEV, (u"Development copy: no version stamp (running from the repo, not a "
                     u"published tester copy). Reload picks up ribbon changes.")
    if not loaded:
        return UNKNOWN, (u"Published copy: {0}.\nCouldn't tell which copy this Revit loaded "
                         u"(the startup record is missing). Reload to be sure you have it.").format(now)
    if loaded == now:
        return CURRENT, u"Up to date: {0}.".format(now)
    return UPDATE, (u"A newer copy was published: {0}.\nThis Revit is running: {1}.\n"
                    u"Reload to update the ribbon.").format(now, loaded)


def details(info):
    """Extra lines for the About text: who published it and whether the repo had unsaved changes."""
    if not info:
        return []
    out = []
    if info.get(u"published_by"):
        out.append(u"Published by {0}.".format(info[u"published_by"]))
    if info.get(u"uncommitted"):
        out.append(u"Note: published with changes that weren't committed yet.")
    return out
