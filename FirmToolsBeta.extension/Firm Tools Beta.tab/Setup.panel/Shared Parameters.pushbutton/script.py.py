# -*- coding: utf-8 -*-
"""Add shared parameters to models: pick them from the shared parameter file, choose
categories, instance/type and group, then add them to the open model, a folder of models
or templates, or Forma cloud models. The setup is saved so it can be run on other models."""
__title__ = "Shared\nParameters"
__author__ = "Digital Delivery"

import io
import os
import time
import traceback

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401  (puts formadeploy and modelaudit on the path)
from modelsetup import config, params, runner, spfile, spplan, spsetup
from modelsetup import ui as ms_ui
from modelaudit import picker
from modelaudit.ui import open_file, unique_labels as unique
from formadeploy import revit_utils
from formadeploy import ui as fd_ui
from formadeploy.log import Log

output = script.get_output()
app = HOST_APP.app
doc = HOST_APP.doc
REPORT = config.REPORT_FILE


def _start_report():
    folder = os.path.dirname(REPORT)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    with io.open(REPORT, "w", encoding="utf-8") as f:
        f.write(u"Shared Parameters, {0}\n".format(time.strftime("%Y-%m-%d %H:%M")))


def say(text):
    """One line of the report: to the output panel (plain text) and to the report
    file, so results can be read even when the panel stays blank (2026-11-13)."""
    text = text.replace(u"**", u"")
    print(text)
    try:
        with io.open(REPORT, "a", encoding="utf-8") as f:
            f.write(text + u"\n")
    except Exception:
        pass


def finish(title, message):
    """Popup with the outcome; offers to open the full report."""
    say(message)
    if forms.alert(u"{0}\n\nOpen the full report?".format(message), title=title,
                   yes=True, no=True):
        open_file(REPORT)


def stop(msg):
    say(msg)
    forms.alert(msg, exitscript=True)


try:
    _start_report()
except Exception:
    pass


def show_setup(setup, title):
    say(u"**{0}** ({1} parameter(s), from `{2}`)".format(
        title, len(setup["parameters"]), setup.get("shared_parameter_file") or u"?"))
    for line in spsetup.summary_lines(setup):
        say(u"- " + line)


# 1. Which parameters, and how? -------------------------------------------------
def pick_sp_file():
    current = app.SharedParametersFilename
    OTHER = "Choose a file..."
    if current and os.path.isfile(current):
        choice = forms.CommandSwitchWindow.show(
            [current, OTHER], message="Which shared parameter file?", title="Firm Tools")
        if not choice:
            script.exit()
        if choice != OTHER:
            return current
    path = forms.pick_file(file_ext="txt", title="Shared parameter file")
    if not path:
        script.exit()
    return path


def new_setup():
    if doc is None or doc.IsFamilyDocument:
        stop("Open a project model or template first: the list of categories comes from it.")
    sp_path = pick_sp_file()
    data = spfile.read(sp_path)
    if data["problems"]:
        say(u"**Notes on the shared parameter file:**")
        for p in data["problems"]:
            say(u"- " + p)
    if not data["params"]:
        stop(u"No parameters found in:\n{0}".format(sp_path))

    file_params = sorted(data["params"], key=lambda p: (p["group"].lower(), p["name"].lower()))
    p_labels = unique([spfile.label(p) for p in file_params])
    p_by_label = dict(zip(p_labels, file_params))
    cats = params.bindable_categories(doc)
    c_labels = unique([c[1] for c in cats])
    c_by_label = dict(zip(c_labels, [c[0] for c in cats]))
    groups = params.parameter_groups()
    g_by_label = dict((g[1], g) for g in groups)

    setup = spsetup.new_setup(sp_path)
    n = 1
    while True:
        picked = fd_ui.pick_checked(p_labels, False, u"Shared parameters to add (set {0})".format(n),
                                    "Next")
        if not picked:
            if setup["parameters"]:
                break
            script.exit()
        picked_cats = fd_ui.pick_checked(
            c_labels, False, u"Categories for these {0} parameter(s)".format(len(picked)), "Next")
        if not picked_cats:
            script.exit()
        kind = forms.CommandSwitchWindow.show(
            ["Instance", "Type"], message=u"Instance or type parameter(s)?", title="Firm Tools")
        if not kind:
            script.exit()
        group_label = forms.SelectFromList.show(
            [g[1] for g in groups], multiselect=False, button_name="Select",
            title="Group under (in the Properties palette)")
        if not group_label:
            script.exit()
        group = g_by_label[group_label]
        bics = [c_by_label[l] for l in picked_cats]
        names = dict((c_by_label[l], l) for l in picked_cats)
        problems = spsetup.add_set(setup, [p_by_label[l] for l in picked], kind == "Instance",
                                   bics, group[0], group[1], names)
        for p in problems:
            say(u"**Note:** " + p)
        if not forms.alert("Add more parameters with different categories or settings?",
                           yes=True, no=True):
            break
        n += 1

    show_setup(setup, "New setup")
    if forms.alert("Save this setup to a file, to run it again or share it?\n\n"
                   "(The last setup is also kept on this PC.)", yes=True, no=True):
        path = forms.save_file(file_ext="json", default_name="Shared parameters setup")
        if path:
            spsetup.save(path, setup)
            say(u"Setup saved: `{0}`".format(path))
    return setup


def last_setup():
    try:
        return spsetup.load(config.LAST_SETUP_FILE)
    except Exception:
        return None


NEW = "New setup (pick from the shared parameter file)"
OPEN = "Open a saved setup (.json)"
last = last_setup()
choices = [NEW, OPEN]
LAST = None
if last is not None:
    LAST = u"Last setup: {0} parameter(s) ({1}{2})".format(
        len(last["parameters"]),
        u", ".join(p["name"] for p in last["parameters"][:3]),
        u", ..." if len(last["parameters"]) > 3 else u"")
    choices.insert(0, LAST)
choice = forms.CommandSwitchWindow.show(choices, message="Which shared parameters?",
                                        title="Firm Tools")
if not choice:
    script.exit()
if choice == LAST:
    setup = last
    show_setup(setup, "Last setup")
elif choice == OPEN:
    path = forms.pick_file(file_ext="json", title="Shared parameter setup")
    if not path:
        script.exit()
    try:
        setup = spsetup.load(path)
    except Exception as ex:
        stop(u"Couldn't use that setup:\n{0}".format(ex))
    show_setup(setup, os.path.basename(path))
else:
    setup = new_setup()

# The shared parameter file has the definitions Revit needs to add them.
sp_path = setup.get("shared_parameter_file")
if not sp_path or not os.path.isfile(sp_path):
    forms.alert(u"The setup's shared parameter file isn't there:\n{0}\n\n"
                u"Pick the file it's in now.".format(sp_path or "(none)"))
    sp_path = forms.pick_file(file_ext="txt", title="Shared parameter file")
    if not sp_path:
        script.exit()
    setup["shared_parameter_file"] = sp_path
try:
    definitions = params.load_definitions(app, sp_path)
except Exception as ex:
    stop(u"Couldn't read the shared parameter file:\n{0}".format(ex))
# Keep it as the last setup on this PC.
try:
    folder = os.path.dirname(config.LAST_SETUP_FILE)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    spsetup.save(config.LAST_SETUP_FILE, setup)
except Exception as ex:
    say(u"**Note:** couldn't keep this setup as the last one ({0}).".format(ex))

missing = [p["name"] for p in setup["parameters"] if p["guid"] not in definitions]
if len(missing) == len(setup["parameters"]):
    stop(u"None of the setup's parameters are in:\n{0}".format(sp_path))
if missing and not forms.alert(
        u"Not in the shared parameter file (by GUID), so they can't be added:\n{0}\n\n"
        u"Carry on with the rest?".format(u"\n".join(missing)), yes=True, no=True):
    script.exit()

# 2. Which models? ---------------------------------------------------------------
source, targets = picker.choose_targets(doc, output,
                                        "Which models should get these parameters?",
                                        "add them to", "Add to these")
log = Log(path=None, echo=say)


def cat_label(c):
    return spsetup.category_label(setup, c)


# 3a. The open model: show what changes, confirm, change it, and persist it.
if source == picker.CURRENT:
    actions, bound = params.check(doc, setup)
    say(u"## {0}".format(doc.Title))
    for a in actions:
        say(u"- " + spplan.describe_action(a, cat_label))
    if not spplan.has_changes(actions):
        stop(u"Nothing to add to {0}. See the list in the output window.".format(doc.Title))
    c = spplan.counts(actions)
    if not forms.alert(u"In {0}: add {1} parameter(s) and add categories to {2}?\n\n"
                       u"Changes will be saved. If workshared, all pending changes in this "
                       u"document will be synced and ownership relinquished.".format(
                           doc.Title, c[spplan.ADD], c[spplan.ADD_CATEGORIES]),
                       yes=True, no=True):
        script.exit()
    say(u"**Adding...** (one line per parameter as it's done)")

    def report(a, seconds):
        line = u"- {0}: {1}".format(a["name"], a.get("result", u"?"))
        if "initialized" in a:
            line += u" (set to No on {0} element(s))".format(a["initialized"])
        say(u"{0} ({1:.1f} s)".format(line, seconds))
        if a.get("group_note"):
            say(u"    group: " + a["group_note"])

    started = time.time()
    made = 0
    notes = []
    with forms.ProgressBar(title="Adding shared parameters...") as pb:
        def progress(i, n, text):
            if text == params.FINISHING:
                pb.title = text
            else:
                pb.title = u"{0} of {1}: {2}".format(i, n, text)
            pb.update_progress(i - 1, n)

        try:
            # The shared parameter file stays set in Revit until they're added.
            # Warnings are deleted (and don't open a dialog that waits behind a window).
            with params.SharedParameterFile(app, sp_path) as sp_definitions:
                with revit_utils.SuppressWarnings(app):
                    made = params.apply(doc, setup, actions, sp_definitions, bound,
                                        progress=progress, report=report, notes=notes)
        except Exception as ex:
            say(u"**Error, nothing was changed:** {0}".format(ex))
            say(traceback.format_exc())
            script.exit()
    if notes:
        say(u"**Revit's messages:**")
        for n in notes:
            say(u"- " + n)
    failed = [a for a in actions if a.get("result", u"").startswith(u"failed")]
    if failed:
        say(u"**Not added ({0}):**".format(len(failed)))
        for a in failed:
            say(u"- {0}: {1}".format(a["name"], a["result"]))
    persistence = u"No verified changes to save."
    if made:
        problem = revit_utils.save_and_relinquish(doc, config.SYNC_COMMENT)
        if problem:
            persistence = u"Save/sync problem: {0}".format(problem)
        else:
            persistence = (u"Changes saved; worksharing synced and ownership relinquished."
                           if doc.IsWorkshared else u"Changes saved.")
    finish("Shared Parameters",
           u"{0}: {1} change(s) are in the model (checked after adding), {2} not added, "
           u"in {3:.0f} s.{4}\n\n{5}".format(
               doc.Title, made, len(failed), time.time() - started,
               u"\n\nFirst problem: {0}: {1}".format(failed[0]["name"], failed[0]["result"])
               if failed else u"", persistence))
    script.exit()

# 3b. Several models.
ADD = "Add the parameters"
CHECK = "Check only (change nothing, just report)"
mode = forms.CommandSwitchWindow.show([ADD, CHECK], message="Add them, or check first?",
                                      title="Firm Tools")
if not mode:
    script.exit()
check_only = mode == CHECK
if check_only:
    question = (u"Check {0} model(s)?\n\nEach is opened, checked and closed without "
                u"saving.").format(len(targets))
else:
    question = (u"Add the parameters to {0} model(s)?\n\nEach is opened, changed, then synced "
                u"with central (cloud and workshared models, everything relinquished) or saved, "
                u"and closed. Models already open in Revit are changed and saved or synced too "
                u"(with any other pending changes in them) and left open. Models from another "
                u"Revit version are skipped.").format(len(targets))
if not forms.alert(question, yes=True, no=True):
    script.exit()

# Cloud models whose name doesn't give their Revit version: skip or open?
open_unknown = ms_ui.ask_open_unknown(app, targets, check_only, say)

say(u"## Shared parameters: {0}".format(u"check only" if check_only else u"add"))
with forms.ProgressBar(title="Shared parameters...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"{0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    rows = runner.run(app, targets, setup, sp_path, check_only, log, config.SYNC_COMMENT,
                      progress=progress, cancelled=lambda: pb.cancelled,
                      open_unknown=open_unknown)

say(u"## Summary")
output.print_table(rows, columns=runner.HEADERS)
for r in rows:
    try:
        with io.open(REPORT, "a", encoding="utf-8") as f:
            f.write(u" | ".join(u"{0}".format(c) for c in r) + u"\n")
    except Exception:
        pass
failed_models = [r for r in rows if r[5] != u"-" or r[6] not in runner.SAVED_OK]
finish("Shared Parameters",
       u"{0} model(s) done, {1} with problems.".format(len(rows), len(failed_models)))
