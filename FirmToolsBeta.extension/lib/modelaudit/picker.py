# -*- coding: utf-8 -*-
"""Ask which models to work on: the open model, a local folder, a Forma folder,
a Forma Deploy job file, or the models linked in the open model.
Used by Standards Audit and by Model Setup's buttons. pyRevit UI.
"""
import os

from pyrevit import forms, script

from . import formafolder, opener, shared, sources, ui  # noqa: F401
from formadeploy import aps, manifest
from formadeploy import config as fd_config
from formadeploy.log import user_downloads_folder

CURRENT = "This open model only"
LOCAL = "Local folder"
JOB = "Forma Deploy job file"
LINKED = "Models linked in the open model"


def forma_label():
    if not os.path.exists(fd_config.APS_CREDENTIALS_FILE):
        return "Forma folder link (needs the APS app from IT; not set up on this PC)"
    return "Forma folder (paste its link)"


def _stop(msg):
    forms.alert(msg, exitscript=True)


def choose_targets(doc, output, question, verb, button, model_kinds=None):
    """Ask where the models are, then tick which ones. Exits the script if the
    user closes a window. Returns (source, targets); source is one of the
    constants above (or forma_label()).

    question: "Which models do you want to audit?"
    verb: used in "Also <verb> <host> itself?" (linked models).
    button: the checklist button, e.g. "Audit these".
    model_kinds: for a local folder, (include .rvt, include .rte) defaults.
    """
    forma = forma_label()
    source = forms.CommandSwitchWindow.show([CURRENT, LOCAL, forma, JOB, LINKED],
                                            message=question, title="Firm Tools")
    if not source:
        script.exit()

    targets = []
    if source == CURRENT:
        target, reason = opener.current_target(doc)
        if target is None:
            _stop(reason)
        return source, [target]

    if source == LOCAL:
        folder = forms.pick_folder(title="Folder with the Revit models / templates")
        if not folder:
            script.exit()
        rvt, rte = model_kinds or (True, True)
        SUB, RVT, RTE = "Include subfolders", "Include models (.rvt)", "Include templates (.rte)"
        opts = ui.pick_options([SUB, RVT, RTE], [False, rvt, rte], "Which files?")
        if opts is None:
            script.exit()
        files = sources.collect_files(folder, include_rvt=opts[RVT], include_rte=opts[RTE],
                                      recurse=opts[SUB])
        if not files:
            _stop("No Revit files found in:\n{0}".format(folder))
        targets = [sources.local_target(p, folder) for p in files]

    elif source == forma:
        link = forms.ask_for_string(
            prompt="Open the folder in Forma Docs and paste the whole address bar:",
            title="Forma folder link")
        if not link:
            script.exit()
        sub = forms.CommandSwitchWindow.show(["This folder only", "Include subfolders"],
                                             message="Include models in subfolders?",
                                             title="Firm Tools")
        if not sub:
            script.exit()
        try:
            found = formafolder.list_models(link.strip(), recurse=(sub == "Include subfolders"))
        except aps.ApsError as ex:
            _stop("Couldn't list the models in that folder.\n\n{0}\n\nRevit can't list a Forma "
                  "folder by itself. It takes an APS app that IT/the ACC admin adds to the "
                  "account (Account Admin > Custom Integrations); your own Autodesk login isn't "
                  "enough. Until then, use a Forma Deploy job file or the models linked in an "
                  "open model.".format(ex))
        if not found:
            _stop("No Revit cloud models in that folder.")
        targets = [sources.cloud_target((m["folder"] + "/" if m["folder"] else "") + m["name"],
                                        m["project_guid"], m["model_guid"], m["region"])
                   for m in found]

    elif source == JOB:
        job_path = forms.pick_file(file_ext="json", title="Forma Deploy job file from Downloads",
                                   init_dir=user_downloads_folder(), restore_dir=False)
        if not job_path:
            script.exit()
        try:
            job = manifest.load(job_path)
        except Exception as ex:
            _stop("Couldn't read that job file:\n{0}".format(ex))
        targets = sources.targets_from_job(job)
        if not targets:
            _stop("None of the models in that job are in the cloud yet.")

    else:
        if doc is None or doc.IsFamilyDocument:
            _stop("Open a project model that links the models you want.")
        targets, skipped = opener.linked_targets(doc)
        if skipped:
            output.print_md("**Links in {0} that can't be used:**".format(doc.Title))
            for line in skipped:
                output.print_md("- " + line)
        if not targets:
            _stop("{0} has no linked models that can be opened.\n\n{1}".format(
                doc.Title, "\n".join(skipped[:15]) if skipped else
                "It has no Revit links at all (checked RevitLinkType)."))
        if forms.alert("Also {0} {1} itself?".format(verb, doc.Title), yes=True, no=True):
            host, _ = opener.current_target(doc)
            if host is not None:
                targets.insert(0, host)

    targets = ui.pick_targets(targets, "Models ({0} found)".format(len(targets)),
                              button=button)
    if not targets:
        script.exit()
    return source, targets
