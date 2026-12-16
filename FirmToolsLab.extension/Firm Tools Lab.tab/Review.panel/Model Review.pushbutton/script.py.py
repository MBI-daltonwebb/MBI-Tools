# -*- coding: utf-8 -*-
"""All-in-one model review (lab, D102): run Standards Audit, Links and Coordinates and
Warnings on a set of models in one pass. Each model is opened once (workshared models
detached), read by every chosen check, and closed without saving. Results: one folder with
review.html (summary) and a subfolder per check holding that check's usual reports."""
__title__ = "Model\nReview"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

import reviewall  # noqa: F401  (puts FirmToolsBeta's lib on the path if needed)
from reviewall import plan, runner, summary
from modelaudit import linkcheck, picker, ui
from formadeploy.log import Log

output = script.get_output()
cfg = script.get_config()
app = HOST_APP.app
uiapp = HOST_APP.uiapp


# 1. Which checks? --------------------------------------------------------------
labels = [label for _, label in plan.CHECKS]
picked = ui.pick_options(labels, [True] * len(labels), "Which checks?")
if picked is None:
    script.exit()
checks = plan.check_ids([l for l in labels if picked[l]])
if not checks:
    forms.alert("Tick at least one check.", exitscript=True)

# 2-3. Which models? ------------------------------------------------------------
source, targets = picker.choose_targets(HOST_APP.doc, output,
                                        "Which models do you want to review?",
                                        "review", "Review these", model_kinds=(True, False))

# 4. Coordinates reference (Links only) ------------------------------------------
reference = None
if plan.LINKS in checks:
    reference = linkcheck.default_reference(targets)
    if len(targets) > 1:
        names = [t["label"] for t in targets]
        ordered = [reference] + [n for n in names if n != reference]
        choice = forms.SelectFromList.show(
            ordered, multiselect=False, button_name="Use this one",
            title="Compare shared coordinates against which model? (top = suggested)")
        if choice:
            reference = choice

# 5. Where do the results go? ---------------------------------------------------
OTHER = "Choose a folder..."
out_root = None
last = cfg.get_option("out_root", "")
if last and os.path.isdir(last):
    choice = forms.CommandSwitchWindow.show([last, OTHER],
                                            message="Where should the results go?",
                                            title="Firm Tools")
    if not choice:
        script.exit()
    out_root = None if choice == OTHER else choice
if not out_root:
    out_root = forms.pick_folder(title="Where to save the review results")
    if not out_root:
        script.exit()
cfg.out_root = out_root
script.save_config()

names = u", ".join(plan.SHORT[c] for c in checks)
if source == picker.CURRENT:
    question = (u"Review {0} ({1})?\n\nIt's read as it is now and left open. Nothing is "
                u"changed or saved (links aren't pinned; use Links and Coordinates for that). "
                u"Results go in a new folder in:\n{2}").format(targets[0]["label"], names,
                                                              out_root)
else:
    question = (u"Review {0} model(s) ({1})?\n\nEach one is opened once (workshared models "
                u"detached, so the central is never touched), read by every check, and closed "
                u"without saving. Results go in a new folder in:\n{2}").format(
                    len(targets), names, out_root)
if not forms.alert(question, yes=True, no=True):
    script.exit()

# 6. Run -------------------------------------------------------------------------
output.print_md("## Model Review")
log = Log(path=None, echo=output.print_md)
with forms.ProgressBar(title="Reviewing models...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"Reviewing {0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    result = runner.run(app, uiapp, targets, checks, out_root, log, reference=reference,
                        progress=progress, cancelled=lambda: pb.cancelled)

# 7. Report ----------------------------------------------------------------------
tot = result["totals"]
output.print_md(u"**{0} reviewed, {1} couldn't be opened.**".format(tot["opened"],
                                                                     tot["failed"]))
output.print_table(result["rows"], columns=summary.HEADERS)
for cid in checks:
    rel = result["reports"].get(cid)
    if rel:
        output.print_md(u"- {0}: `{1}`".format(plan.SHORT[cid], os.path.join(
            result["folder"], rel.replace("/", os.sep))))
output.print_md(u"Results: `{0}`".format(result["folder"]))
ui.open_file(result["summary"])
