# -*- coding: utf-8 -*-
"""Audit the standards in a set of models (local or Forma cloud): line, object, text and
dimension styles, view templates and filters, families, materials, parameters and schedules.
Writes CSVs and a comparison dashboard. Models are opened detached and closed without saving."""
__title__ = "Standards\nAudit"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from modelaudit import shared  # noqa: F401  (puts formadeploy on the path)
from modelaudit import picker, runner, ui
from formadeploy.log import Log

output = script.get_output()
cfg = script.get_config()
app = HOST_APP.app
uiapp = HOST_APP.uiapp


# 1-2. Which models? ------------------------------------------------------------
source, targets = picker.choose_targets(HOST_APP.doc, output,
                                        "Which models do you want to audit?",
                                        "audit", "Audit these")
CURRENT = picker.CURRENT

# 3. Where do the results go? ---------------------------------------------------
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
