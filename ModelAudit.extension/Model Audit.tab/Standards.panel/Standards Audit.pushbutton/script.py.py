# -*- coding: utf-8 -*-
"""Audit the standards in a set of models (local or Forma cloud): line, object, text and
dimension styles, view templates and filters, families, materials, parameters and schedules.
Writes CSVs and a comparison dashboard. Models are opened detached and closed without saving."""
__title__ = "Standards\nAudit"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from modelaudit import shared  # noqa: F401  (puts formadeploy on the path)
from modelaudit import formafolder, opener, runner, sources, ui
from formadeploy import aps, manifest
from formadeploy import config as fd_config
from formadeploy.log import Log

output = script.get_output()
cfg = script.get_config()
app = HOST_APP.app
uiapp = HOST_APP.uiapp

CURRENT = "This open model only"
LOCAL = "Local folder"
FORMA = "Forma folder (paste its link)"
if not os.path.exists(fd_config.APS_CREDENTIALS_FILE):
    FORMA = "Forma folder link (needs the APS app from IT; not set up on this PC)"
JOB = "Forma Deploy job file"
LINKED = "Models linked in the open model"


def stop(msg):
    forms.alert(msg, exitscript=True)


# 1. Where are the models? ------------------------------------------------------
source = forms.CommandSwitchWindow.show([CURRENT, LOCAL, FORMA, JOB, LINKED],
                                        message="Which models do you want to audit?")
if not source:
    script.exit()

targets = []
if source == CURRENT:
    target, reason = opener.current_target(HOST_APP.doc)
    if target is None:
        stop(reason)
    targets = [target]

elif source == LOCAL:
    folder = forms.pick_folder(title="Folder with the Revit models / templates")
    if not folder:
        script.exit()
    SUB, RVT, RTE = "Include subfolders", "Include models (.rvt)", "Include templates (.rte)"
    opts = ui.pick_options([SUB, RVT, RTE], [False, True, True], "Which files?")
    if opts is None:
        script.exit()
    files = sources.collect_files(folder, include_rvt=opts[RVT], include_rte=opts[RTE],
                                  recurse=opts[SUB])
    if not files:
        stop("No Revit files found in:\n{0}".format(folder))
    targets = [sources.local_target(p, folder) for p in files]

elif source == FORMA:
    link = forms.ask_for_string(
        prompt="Open the folder in Forma Docs and paste the whole address bar:",
        title="Forma folder link")
    if not link:
        script.exit()
    sub = forms.CommandSwitchWindow.show(["This folder only", "Include subfolders"],
                                         message="Include models in subfolders?")
    if not sub:
        script.exit()
    try:
        found = formafolder.list_models(link.strip(), recurse=(sub == "Include subfolders"))
    except aps.ApsError as ex:
        stop("Couldn't list the models in that folder.\n\n{0}\n\nRevit can't list a Forma "
             "folder by itself. It takes an APS app that IT/the ACC admin adds to the account "
             "(Account Admin > Custom Integrations); your own Autodesk login isn't enough. "
             "Until then, use a Forma Deploy job file or the models linked in an open "
             "model.".format(ex))
    if not found:
        stop("No Revit cloud models in that folder.")
    targets = [sources.cloud_target((m["folder"] + "/" if m["folder"] else "") + m["name"],
                                    m["project_guid"], m["model_guid"], m["region"])
               for m in found]

elif source == JOB:
    job_path = forms.pick_file(file_ext="json", title="Forma Deploy job file")
    if not job_path:
        script.exit()
    try:
        job = manifest.load(job_path)
    except Exception as ex:
        stop("Couldn't read that job file:\n{0}".format(ex))
    targets = sources.targets_from_job(job)
    if not targets:
        stop("None of the models in that job are in the cloud yet.")

else:
    doc = HOST_APP.doc
    if doc is None or doc.IsFamilyDocument:
        stop("Open a project model that links the models you want to audit.")
    targets, skipped = opener.linked_targets(doc)
    if skipped:
        output.print_md("**Links in {0} that can't be audited:**".format(doc.Title))
        for line in skipped:
            output.print_md("- " + line)
    if not targets:
        stop("{0} has no linked models that can be opened.\n\n{1}".format(
            doc.Title, "\n".join(skipped[:15]) if skipped else
            "It has no Revit links at all (checked RevitLinkType)."))
    if forms.alert("Also audit {0} itself?".format(doc.Title), yes=True, no=True):
        host, _ = opener.current_target(doc)
        if host is not None:
            targets.insert(0, host)

# 2. Which of them? -------------------------------------------------------------
if source != CURRENT:
    targets = ui.pick_targets(targets, "Models to audit ({0} found)".format(len(targets)))
    if not targets:
        script.exit()

# 3. Where do the results go? ---------------------------------------------------
OTHER = "Choose a folder..."
out_root = None
last = cfg.get_option("out_root", "")
if last and os.path.isdir(last):
    choice = forms.CommandSwitchWindow.show([last, OTHER],
                                            message="Where should the results go?")
    if not choice:
        script.exit()
    out_root = None if choice == OTHER else choice
if not out_root:
    out_root = forms.pick_folder(title="Where to save the audit results")
    if not out_root:
        script.exit()
cfg.out_root = out_root
script.save_config()

if source == CURRENT:
    question = ("Audit {0}?\n\nIt's read as it is now (including unsaved changes) and left "
                "open. Nothing is saved. Results go in a new folder in:\n{1}").format(
                    targets[0]["label"], out_root)
else:
    question = ("Audit {0} model(s)?\n\nEach one is opened (workshared models detached, "
                "so the central is never touched), read, and closed without saving. "
                "Results go in a new folder in:\n{1}").format(len(targets), out_root)
if not forms.alert(question, yes=True, no=True):
    script.exit()

# 4. Run -----------------------------------------------------------------------
output.print_md("## Standards Audit")
log = Log(path=None, echo=output.print_md)
with forms.ProgressBar(title="Auditing models...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"Auditing {0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    result = runner.run(app, uiapp, targets, out_root, log,
                        progress=progress, cancelled=lambda: pb.cancelled)

output.print_md("**{0} audited, {1} failed.** Results: `{2}`".format(
    result["ok"], result["failed"], result["folder"]))
if result["dashboard"]:
    output.print_md("Dashboard: `{0}`".format(result["dashboard"]))
    ui.open_file(result["dashboard"])
