# -*- coding: utf-8 -*-
"""Check the links and shared coordinates of a set of models (local or Forma): broken or
local links, attach vs overlay, duplicate copies, pins, link worksets, links not placed by
shared coordinates, and models whose shared coordinates differ from a reference model.
Read-only: models are opened detached and closed without saving."""
__title__ = "Links and\nCoordinates"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from modelaudit import shared  # noqa: F401  (puts formadeploy on the path)
from modelaudit import linkcheck, linkrunner, picker, ui
from formadeploy.log import Log

output = script.get_output()
cfg = script.get_config()
app = HOST_APP.app
uiapp = HOST_APP.uiapp
MAX_ROWS = 300


# 1-2. Which models? ------------------------------------------------------------
source, targets = picker.choose_targets(HOST_APP.doc, output,
                                        "Which models do you want to check?",
                                        "check", "Check these", model_kinds=(True, False))

# 3. Which model's coordinates are the reference? --------------------------------
reference = linkcheck.default_reference(targets)
if len(targets) > 1:
    labels = [t["label"] for t in targets]
    ordered = [reference] + [l for l in labels if l != reference]
    picked = forms.SelectFromList.show(
        ordered, multiselect=False, button_name="Use this one",
        title="Compare shared coordinates against which model? (top = suggested)")
    if picked:
        reference = picked

# 4. Where do the results go? ---------------------------------------------------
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
    out_root = forms.pick_folder(title="Where to save the link check results")
    if not out_root:
        script.exit()
cfg.out_root = out_root
script.save_config()

if source == picker.CURRENT:
    question = ("Check the links and coordinates of {0}?\n\nIt's read as it is now and left "
                "open. Nothing is saved. Results go in a new folder in:\n{1}").format(
                    targets[0]["label"], out_root)
else:
    question = ("Check the links and coordinates of {0} model(s)?\n\nEach one is opened "
                "(workshared models detached, so the central is never touched), read, and "
                "closed without saving. Coordinates are compared against {1}. Results go in "
                "a new folder in:\n{2}").format(len(targets), reference, out_root)
if not forms.alert(question, yes=True, no=True):
    script.exit()

# 5. Run -----------------------------------------------------------------------
output.print_md("## Links and Coordinates")
log = Log(path=None, echo=output.print_md)
folder = linkrunner.new_folder(out_root, log)
with forms.ProgressBar(title="Reading models...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"Reading {0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    records, failures = linkrunner.collect(app, uiapp, targets, log, progress=progress,
                                           cancelled=lambda: pb.cancelled)

if reference not in [r["label"] for r in records]:
    reference = linkcheck.default_reference(records)
findings = linkrunner.write_results(folder, records, reference, app.VersionNumber,
                                    failures, log)

# 6. Report --------------------------------------------------------------------
problems, checks = linkcheck.summary(findings)
output.print_md("**{0} model(s) read, {1} failed. {2} problem(s), {3} to check.**".format(
    len(records), len(failures), problems, checks))
for label, err, _ in failures:
    output.print_md(u"- Couldn't read **{0}**: {1}".format(label, err))

if records:
    output.print_md(u"### Shared coordinates (reference: {0})".format(reference or u"none"))
    output.print_table(
        [[r["label"], r.get("site") or u""] +
         [u"{0:.2f}".format(v) for v in (r.get("origin") or [])] +
         [u"" if r.get("angle") is None else u"{0:.2f}".format(r["angle"])]
         for r in records],
        columns=["Model", "Site", "Origin E/W (ft)", "Origin N/S (ft)", "Origin Elev (ft)",
                 "True north (deg)"])

if findings:
    output.print_md("### Findings")
    rows = [[f["level"], f["model"], f["link"], f["check"], f["message"],
             u"" if f.get("id") is None else u"{0}".format(f["id"])]
            for f in findings[:MAX_ROWS]]
    output.print_table(rows, columns=["Level", "Model", "Link", "Check", "What it means",
                                      "Element id"])
    if len(findings) > MAX_ROWS:
        output.print_md("Showing the first {0}; all {1} are in `{2}`.".format(
            MAX_ROWS, len(findings), linkrunner.FINDINGS_FILE))
elif records:
    output.print_md("**No link or coordinate problems found.**")

output.print_md(u"Results: `{0}` ({1}, {2}, {3}, {4})".format(
    folder, linkrunner.HTML_FILE, linkrunner.FINDINGS_FILE, linkrunner.LINKS_FILE,
    linkrunner.COORDINATES_FILE))
ui.open_file(os.path.join(folder, linkrunner.HTML_FILE))
