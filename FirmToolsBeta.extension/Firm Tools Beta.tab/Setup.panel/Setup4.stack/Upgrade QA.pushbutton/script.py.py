# -*- coding: utf-8 -*-
"""Upgrade QA (D92): audit a set of models before and after a Revit upgrade, then compare
any two runs. Family instances, dimensions, tags and text notes are matched by UniqueId;
also element counts, sheets and viewports, schedules, rooms/areas, links, shared coordinates
and warnings. Models are opened detached with all worksets open and closed without saving."""
__title__ = "Upgrade QA"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from modelaudit import shared  # noqa: F401  (puts formadeploy on the path)
from modelaudit import config, picker, ui, upgradeqa, upgradereport, upgraderunner
from formadeploy.log import Log

output = script.get_output()
cfg = script.get_config()
app = HOST_APP.app
uiapp = HOST_APP.uiapp
MAX_ROWS = 300

AUDIT = "Audit models (before or after an upgrade)"
COMPARE = "Compare two audit runs"


def pick_out_root():
    OTHER = "Choose a folder..."
    last = cfg.get_option("upgrade_out_root", "")
    out_root = None
    if last and os.path.isdir(last):
        choice = forms.CommandSwitchWindow.show([last, OTHER],
                                                message="Where should the audit run go?",
                                                title="Firm Tools")
        if not choice:
            script.exit()
        out_root = None if choice == OTHER else choice
    if not out_root:
        out_root = forms.pick_folder(title="Where to save Upgrade QA runs")
        if not out_root:
            script.exit()
    cfg.upgrade_out_root = out_root
    script.save_config()
    return out_root


def pick_run(runs, title, default=None):
    names = [os.path.basename(r) for r in runs]
    ordered = ([default] if default in names else []) + \
        [n for n in reversed(names) if n != default]
    picked = forms.SelectFromList.show(ordered, multiselect=False, button_name="Use this run",
                                       title=title)
    if not picked:
        script.exit()
    return runs[names.index(picked)]


def compare(before, after):
    output.print_md("## Upgrade QA Compare")
    output.print_md(u"Earlier: `{0}`  \nLater: `{1}`".format(before, after))
    with forms.ProgressBar(title="Comparing runs...", indeterminate=True):
        folder, html, result = upgradereport.compare_folders(
            before, after, os.path.dirname(after), app.VersionNumber, config.LINK_ATTACHMENT)
    findings = result["findings"]
    problems, checks = upgradeqa.summary_counts(findings)
    output.print_md(u"**{0} model(s) paired, {1} not paired. {2} problem(s), {3} to check."
                    u"**".format(len(result["pairs"]),
                                 len(result["only_before"]) + len(result["only_after"]),
                                 problems, checks))
    if findings:
        output.print_table(upgradeqa.finding_rows(findings[:MAX_ROWS]),
                           columns=upgradeqa.FINDING_HEADERS)
        if len(findings) > MAX_ROWS:
            output.print_md(u"Showing the first {0}; all {1} are in `{2}`.".format(
                MAX_ROWS, len(findings), upgradereport.FINDINGS_FILE))
    else:
        output.print_md("**Nothing changed between the two runs.**")
    output.print_md(u"Results: `{0}` ({1}, {2}, {3}, {4})".format(
        folder, upgradereport.HTML_FILE, upgradereport.FINDINGS_FILE,
        upgradereport.SUMMARY_FILE, upgradereport.COUNTS_FILE))
    ui.open_file(html)


mode = forms.CommandSwitchWindow.show([AUDIT, COMPARE], message="Upgrade QA: what do you want "
                                      "to do? Audit the models before the upgrade and again "
                                      "after, then compare the two runs.", title="Firm Tools")
if not mode:
    script.exit()

if mode == COMPARE:
    folder = forms.pick_folder(title="An Upgrade QA run folder, or the folder that holds them")
    if not folder:
        script.exit()
    runs = upgradeqa.find_runs(os.path.dirname(folder) if upgradeqa.is_run(folder) else folder)
    if len(runs) < 2:
        forms.alert("Need two Upgrade QA runs to compare; found {0} in:\n{1}\n\nA run folder "
                    "has run.json in it.".format(len(runs), folder), exitscript=True)
    later = pick_run(runs, "Later run (after the upgrade; top = newest)")
    earlier = pick_run([r for r in runs if r != later],
                       "Earlier run (before the upgrade; top = newest)")
    compare(earlier, later)
    script.exit()

# Audit ---------------------------------------------------------------------------
source, targets = picker.choose_targets(HOST_APP.doc, output,
                                        "Which models do you want to audit for Upgrade QA?",
                                        "audit", "Audit these", model_kinds=(True, True))
out_root = pick_out_root()
if source == picker.CURRENT:
    question = (u"Audit {0} as it is now?\n\nIt's read and left open. If it has closed "
                u"worksets, their elements read as missing: for a full audit, close the model "
                u"and pick it from its folder or Forma instead.").format(targets[0]["label"])
else:
    question = (u"Audit {0} model(s)?\n\nEach is opened (workshared models detached, so the "
                u"central is never touched) with ALL worksets open, read and closed without "
                u"saving. This is slower than Standards Audit on big models.\n\nRun folder goes "
                u"in:\n{1}").format(len(targets), out_root)
if not forms.alert(question, yes=True, no=True):
    script.exit()

output.print_md("## Upgrade QA audit")
log = Log(path=None, echo=output.print_md)
with forms.ProgressBar(title="Reading models...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"Reading {0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    folder, summaries, failures = upgraderunner.audit(app, uiapp, targets, out_root, log,
                                                      progress=progress,
                                                      cancelled=lambda: pb.cancelled)

output.print_md(u"**{0} model(s) read, {1} failed.**".format(len(summaries), len(failures)))
if summaries:
    output.print_table(
        [[s["label"], s["revit"], s["families"], s["dimensions"], s["tags"], s["schedules"],
          u"Yes" if s["worksets_closed"] else u"",
          u", ".join(sorted(s["errors"])) or u""] for s in summaries],
        columns=["Model", "Revit", "Family instances", "Dimensions", "Tags", "Schedules",
                 "Worksets closed", "Not read"])
for label, err, _ in failures:
    output.print_md(u"- Couldn't read **{0}**: {1}".format(label, err))
output.print_md(u"Run folder: `{0}`".format(folder))

# Single run effort (D92): compare straight away with an earlier run.
earlier_runs = [r for r in upgradeqa.find_runs(out_root) if r != folder]
if summaries and earlier_runs and forms.alert(
        "Compare this run with an earlier Upgrade QA run now?", yes=True, no=True):
    compare(pick_run(earlier_runs, "Earlier run to compare against (top = newest)"), folder)
