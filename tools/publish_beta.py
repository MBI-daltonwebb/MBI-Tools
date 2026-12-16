# -*- coding: utf-8 -*-
"""Publish the tester copy of Firm Tools Beta to a shared folder (D100).

Run from the repo root (CPython 3):
  python tools/publish_beta.py "<shared folder>"            show what would change, then ask
  python tools/publish_beta.py "<shared folder>" --dry-run  only show what would change
  python tools/publish_beta.py "<shared folder>" --yes      no question

<shared folder> is the folder testers add in pyRevit (Custom Extension Directories); the copy
goes into <shared folder>\\FirmToolsBeta.extension. The copy is made to match the repo:
new and changed files are copied, files removed from the repo are deleted from the copy.
Caches, job files, logs and credentials are never copied. version.json (date, commit,
who published) is written last; About / Update in Revit compares it with what was loaded.

Safety: refuses a folder so deep that file paths pass Windows' 260-character limit (pyRevit
silently skips those buttons; warns within 20 characters of it), refuses a target inside the repo, and refuses to delete from an existing folder
that wasn't published by this script (no version.json) unless you add --force.
"""
import datetime
import getpass
import io
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = "FirmToolsBeta.extension"
SRC = os.path.join(REPO, EXT)
sys.path.insert(0, os.path.join(SRC, "lib"))

from firmtools import publish, version  # noqa: E402


def scan(root):
    """{relpath: (size, mtime)} for every file under root."""
    out = {}
    if not os.path.isdir(root):
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        for name in filenames:
            full = os.path.join(dirpath, name)
            st = os.stat(full)
            out[os.path.relpath(full, root)] = (st.st_size, st.st_mtime)
    return out


def git(*args):
    try:
        return subprocess.check_output(["git"] + list(args), cwd=REPO,
                                       stderr=subprocess.DEVNULL).decode("utf-8").strip()
    except Exception:
        return ""


def prune_empty_dirs(root):
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        if dirpath != root and not os.listdir(dirpath):
            os.rmdir(dirpath)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    flags = set(a for a in argv if a.startswith("--"))
    if len(args) != 1:
        print(__doc__)
        return 2
    target = os.path.abspath(args[0])
    dest = os.path.join(target, EXT)
    if os.path.normcase(target).startswith(os.path.normcase(REPO)):
        print("Refused: the target is inside the repo. Pick the shared folder testers use.")
        return 2
    if not os.path.isdir(target):
        print("Refused: {0} doesn't exist. Create the shared folder first.".format(target))
        return 2

    src, dst = scan(SRC), scan(dest)
    problem = publish.path_problem(dest, list(src))
    if problem:
        print(problem)
        if publish.longest_path(dest, list(src))[0] >= publish.MAX_PATH and "--force" not in flags:
            print("Refused. Pick a shorter shared folder (or add --force to publish anyway).")
            return 2
    copies, deletes = publish.plan(src, dst)
    if dst and version.read(dest) is None and deletes and "--force" not in flags:
        print("Refused: {0} has files but no version.json, so it wasn't published by this script.\n"
              "It would delete {1} file(s) there. Check the folder, then add --force."
              .format(dest, len(deletes)))
        return 2

    commit = git("rev-parse", "--short", "HEAD")
    dirty = bool(git("status", "--porcelain", "--", EXT))
    print("From: {0}\nTo:   {1}\nCommit: {2}{3}".format(
        SRC, dest, commit or "(not a git checkout)",
        "  (WARNING: the extension has uncommitted changes; testers get them too)" if dirty else ""))
    print("Copy {0} file(s), delete {1} file(s).".format(len(copies), len(deletes)))
    for rel in copies[:40]:
        print("  + " + rel)
    for rel in deletes[:40]:
        print("  - " + rel)
    if len(copies) > 40 or len(deletes) > 40:
        print("  ...")
    if "--dry-run" in flags:
        return 0
    if "--yes" not in flags:
        if input("Publish? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Nothing changed.")
            return 1

    for rel in copies:
        out = os.path.join(dest, rel)
        if not os.path.isdir(os.path.dirname(out)):
            os.makedirs(os.path.dirname(out))
        shutil.copy2(os.path.join(SRC, rel), out)
    for rel in deletes:
        os.remove(os.path.join(dest, rel))
    prune_empty_dirs(dest)

    info = publish.version_info(datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                                commit, getpass.getuser(), dirty)
    with io.open(os.path.join(dest, version.VERSION_FILE), "w", encoding="utf-8") as f:
        f.write(json.dumps(info, indent=2))
    print("Published {0}. Testers: Beta panel > About / Update > Reload now."
          .format(version.stamp(info)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
