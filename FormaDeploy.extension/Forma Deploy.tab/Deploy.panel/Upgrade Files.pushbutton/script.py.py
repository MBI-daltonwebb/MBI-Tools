# -*- coding: utf-8 -*-
"""Upgrade local Revit templates (.rte/.rft), models (.rvt) and families (.rfa) to this Revit version.
Each file is opened and saved as a new file in an output folder; originals are never changed."""
__title__ = "Upgrade\nFiles"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import revit_utils, ui, upgrade, upgrader
from formadeploy.log import Log

output = script.get_output()
app = HOST_APP.app
year = app.VersionNumber
LOG_NAME = "_upgrade_log.txt"


def stop(msg):
    forms.alert(msg, exitscript=True)


# 1. Files ----------------------------------------------------------------------
src = forms.pick_folder(title="Folder with Revit files to upgrade")
if not src:
    script.exit()
kinds = ui.pick_checked(["Project Templates (.rte)", "Models (.rvt)", "Families (.rfa)",
                         "Family Templates (.rft)"], True, "Which file types?", "Continue")
if not kinds:
    script.exit()
exts = [e for k, e in (("Project Templates", ".rte"), ("Models", ".rvt"),
                       ("Families", ".rfa"), ("Family Templates", ".rft"))
        if any(x.startswith(k) for x in kinds)]
subs = forms.alert("Include subfolders?", yes=True, no=True)
preserve_subfolders = forms.alert(
    "Recreate the selected folder's path under the output folder?\n\n"
    "Yes lets you select a higher source structure root, such as Imperial, so the "
    "batch folder path is preserved under the output root. "
    "No keeps only the subfolder structure inside the selected folder.", yes=True, no=True)
structure_root = src
if preserve_subfolders:
    structure_root = forms.pick_folder(
        title="Select the source structure root (the folder containing the batch folder)")
    if not structure_root:
        script.exit()
    if not upgrade.is_within(src, structure_root):
        stop("The source structure root must contain the selected batch folder.")
files = upgrade.find_files(src, exts, subfolders=bool(subs))
if not files:
    stop("No {0} files found.".format(" or ".join(exts)))

infos = {}
with forms.ProgressBar(title="Reading versions ({value} of {max_value})") as pb:
    for i, p in enumerate(files, 1):
        infos[p] = upgrader.file_info(p)
        pb.update_progress(i, len(files))


def rel(path):
    return os.path.relpath(path, src)


def label(p):
    info = infos[p]
    return u"{0}  (Revit {1})".format(rel(p), info.get("version") or "?")


older = [p for p in files if (infos[p].get("version") or "0") < str(year)]
labels = [label(p) for p in files]
picked = ui.pick_checked(labels, [p in older for p in files] if older else True,
                         "Tick the files to upgrade to Revit {0}".format(year), "Use ticked files")
if picked is None:
    script.exit()
picked = set(picked)
files = [p for p, l in zip(files, labels) if l in picked]
if not files:
    stop("No files ticked.")

# 2. Output ----------------------------------------------------------------------
out = forms.pick_folder(title="Folder to save the Revit {0} files in".format(year))
if not out:
    script.exit()
run_audit = forms.alert("Audit each file while opening it?\n\nSlower, but fixes some problems "
                        "in old files. Recommended for templates.", yes=True, no=True)

items = upgrade.plan(files, src, out, year, infos,
                     preserve_subfolders=preserve_subfolders,
                     structure_root=structure_root)
todo = [it for it in items if it["action"] == upgrade.UPGRADE]
mirrored_folders = []
if preserve_subfolders or subs:
    try:
        mirrored_folders = upgrade.output_folders(src, structure_root, out,
                                                   subfolders=bool(subs))
    except Exception as ex:
        stop("Couldn't plan the mirrored folder structure: {0}: {1}".format(
            type(ex).__name__, ex))

output.show()
output.print_md("## Upgrade preview: Revit {0}".format(year))
output.print_md("**From:** `{0}`  \n**To:** `{1}`".format(src, out))
output.print_md("**Output folders:** {0}".format(
    "mirrored from `{0}`".format(structure_root) if preserve_subfolders
    else ("subfolder structure of `{0}` preserved".format(src) if subs
          else "all files flat in the output folder")))
output.print_table([[rel(it["source"]), it["version"] or "?", os.path.relpath(it["path"], out),
                     it["action"], it["note"]] for it in items],
                   columns=["File", "Version", "New file", "Action", "Note"])
if not todo:
    stop("Nothing to upgrade. See the notes in the output window.")

preview_lines = [
    u"Batch: {0}".format(src),
    u"Output: {0}".format(out),
    u"Files to upgrade: {0}".format(len(todo)),
]
if preserve_subfolders or subs:
    if preserve_subfolders:
        preview_lines.append(u"Structure root: {0}".format(structure_root))
    preview_lines.append(u"Folders to create ({0}, including empty):".format(
        len(mirrored_folders)))
    for folder in mirrored_folders[:8]:
        preview_lines.append(u"  {0}".format(os.path.relpath(folder, out)))
    if len(mirrored_folders) > 8:
        preview_lines.append(u"  ... and {0} more".format(len(mirrored_folders) - 8))
else:
    preview_lines.append(u"Folder layout: all upgraded files directly in output")
preview_lines.append(u"Output file examples:")
for item in todo[:12]:
    preview_lines.append(u"  {0}".format(os.path.relpath(item["path"], out)))
if len(todo) > 12:
    preview_lines.append(u"  ... and {0} more (full preview in the pyRevit output panel)".format(
        len(todo) - 12))
preview_lines.append(u"\nContinue? Originals won't be changed.")
if not forms.alert(u"\n".join(preview_lines), title="Upgrade Preview", yes=True, no=True):
    script.exit()

# Create the selected batch folder tree, including empty folders.
if preserve_subfolders or subs:
    try:
        upgrade.create_output_folders(src, structure_root, out, subfolders=bool(subs))
    except Exception as ex:
        stop("Couldn't create the mirrored folder structure: {0}: {1}".format(
            type(ex).__name__, ex))

# 3. Upgrade ---------------------------------------------------------------------
log = Log(os.path.join(out, LOG_NAME), echo=output.print_md)
rows, done = [], 0
with revit_utils.SuppressWarnings(app):
    with forms.ProgressBar(title="Upgrading ({value} of {max_value})", cancellable=True) as pb:
        for i, it in enumerate(todo, 1):
            if pb.cancelled:
                rows.append([it["name"], "not started", "cancelled"])
                continue
            pb.title = u"({value} of {max_value})  " + it["name"]
            pb.update_progress(i, len(todo))
            output.update_progress(i, len(todo))
            log.info(u"Upgrading {0} of {1}: {2}".format(i, len(todo), rel(it["source"])))
            try:
                upgrader.upgrade_file(app, it, run_audit=bool(run_audit))
                done += 1
                rows.append([it["name"], "upgraded", it["note"]])
            except Exception as ex:
                log.error(u"  {0}: {1}".format(type(ex).__name__, ex))
                rows.append([it["name"], "failed", u"{0}: {1}".format(type(ex).__name__, ex)])

output.print_md("## Result")
output.print_table(rows, columns=["File", "Status", "Note"])
if log.errors:
    forms.alert("Upgraded {0} of {1}, with {2} error(s). See the output window and {3}.".format(
        done, len(todo), log.errors, LOG_NAME))
else:
    forms.alert("Upgraded {0} file(s) to Revit {1} in:\n{2}".format(done, year, out))
