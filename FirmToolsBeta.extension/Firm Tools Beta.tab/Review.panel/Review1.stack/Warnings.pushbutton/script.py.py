# -*- coding: utf-8 -*-
"""Group the Revit warnings of one or more models by type, with what to do about each.
For the open model, select and zoom to the elements of one warning type.
Read-only: models are opened detached and closed without saving."""
__title__ = "Warnings"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from modelaudit import shared  # noqa: F401  (puts formadeploy on the path)
from modelaudit import picker, ui, warncollect, warnrunner
from formadeploy.log import Log

output = script.get_output()
cfg = script.get_config()
app = HOST_APP.app
uiapp = HOST_APP.uiapp
MAX_LINK_IDS = 200  # elements per "select" link in the output window


# 1-2. Which models? ------------------------------------------------------------
source, targets = picker.choose_targets(HOST_APP.doc, output,
                                        "Whose warnings do you want to see?",
                                        "check", "Check these", model_kinds=(True, False))
CURRENT = source == picker.CURRENT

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
    out_root = forms.pick_folder(title="Where to save the warnings results")
    if not out_root:
        script.exit()
cfg.out_root = out_root
script.save_config()

if not CURRENT:
    question = ("Read the warnings of {0} model(s)?\n\nEach one is opened (workshared models "
                "detached, so the central is never touched), read, and closed without saving. "
                "Results go in a new folder in:\n{1}").format(len(targets), out_root)
    if not forms.alert(question, yes=True, no=True):
        script.exit()

# 4. Run -----------------------------------------------------------------------
output.print_md("## Warnings")
log = Log(path=None, echo=output.print_md)
folder = warnrunner.new_folder(out_root, log)
with forms.ProgressBar(title="Reading warnings...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"Reading {0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    records, failures = warnrunner.collect(app, uiapp, targets, log, progress=progress,
                                           cancelled=lambda: pb.cancelled)
groups = warnrunner.write_results(folder, records, failures, log)

# 5. Report --------------------------------------------------------------------
for label, err, _ in failures:
    output.print_md(u"- Couldn't read **{0}**: {1}".format(label, err))

if len(records) > 1:
    output.print_md("### Per model")
    output.print_table([[r["label"], len(r["warnings"])] for r in
                        sorted(records, key=lambda r: -len(r["warnings"]))],
                       columns=["Model", "Warnings"])

if groups:
    output.print_md("### By type (most common first)")
    rows = []
    for g in groups:
        row = [g["type"], g["count"]]
        if len(records) > 1:
            row.append(len(g["models"]))
        row.append(g["advice"] or g["text"])
        if CURRENT:
            ids = g["elements"]
            # A Python list: linkify treats anything else as one id.
            row.append(output.linkify(list(warncollect.element_ids(ids[:MAX_LINK_IDS])),
                                      title=u"Select {0}".format(len(ids)))
                       if ids else u"")
        rows.append(row)
    columns = ["Type", "Count"] + (["Models"] if len(records) > 1 else []) + ["What to do"]
    if CURRENT:
        columns.append("Elements")
    output.print_table(rows, columns=columns)
    if CURRENT and any(len(g["elements"]) > MAX_LINK_IDS for g in groups):
        output.print_md("Links select up to {0} elements; the rest are in `{1}`.".format(
            MAX_LINK_IDS, warnrunner.WARNINGS_FILE))
elif records:
    output.print_md("**No warnings.**")

output.print_md(u"Results: `{0}` ({1}, {2}, {3}, {4})".format(
    folder, warnrunner.HTML_FILE, warnrunner.TYPES_FILE, warnrunner.MODELS_FILE,
    warnrunner.WARNINGS_FILE))

# 6. Open model: choose a warning type, then every instance of that type ----------
if CURRENT and groups and HOST_APP.uidoc is not None:
    groups_with_instances = [g for g in groups if g["elements"]]
    type_names = [u"{0} ({1} instances)".format(g["type"], len(g["elements"]))
                  for g in groups_with_instances]
    by_type_name = dict(zip(type_names, groups_with_instances))

    while True:
        picked_type = forms.SelectFromList.show(
            type_names, multiselect=False, button_name="Show instances",
            title="Warning type (close to finish)")
        if not picked_type:
            break

        group = by_type_name[picked_type]
        numbers = sorted(set(group["elements"]),
                         key=lambda n: int(n) if str(n).isdigit() else str(n))
        labels = ui.unique_labels([warncollect.element_label(HOST_APP.doc, n) for n in numbers])
        by_label = dict(zip(labels, numbers))

        picked_instances = forms.SelectFromList.show(
            labels, multiselect=True, button_name="Select and zoom",
            title="{0}: all instances".format(group["type"]))
        if not picked_instances:
            continue

        picked_numbers = [by_label[label] for label in picked_instances]
        ids = warncollect.element_ids(picked_numbers)
        HOST_APP.uidoc.Selection.SetElementIds(ids)
        try:
            HOST_APP.uidoc.ShowElements(ids)
        except Exception as ex:
            output.print_md(u"Selected the instances, but couldn't zoom to them: {0}".format(ex))
ui.open_file(os.path.join(folder, warnrunner.HTML_FILE))
