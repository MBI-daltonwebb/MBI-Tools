# -*- coding: utf-8 -*-
"""Move selected existing shared parameters to one Properties palette group."""
__title__ = "Param Groups"
__author__ = "Digital Delivery"

import io
import os
import time

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401
from modelsetup import config, grouprunner, params
from modelsetup import ui as ms_ui
from modelaudit import picker
from modelaudit.ui import open_file, unique_labels
from formadeploy import ui as fd_ui
from formadeploy.log import Log

output = script.get_output()
app = HOST_APP.app
doc = HOST_APP.doc
REPORT = config.GROUP_REPORT_FILE


def say(text):
    print(text)
    with io.open(REPORT, "a", encoding="utf-8") as report:
        report.write(text + u"\n")


def stop(message):
    say(message)
    forms.alert(message, exitscript=True)


folder = os.path.dirname(REPORT)
if not os.path.isdir(folder):
    os.makedirs(folder)
with io.open(REPORT, "w", encoding="utf-8") as report:
    report.write(u"Shared Parameter Groups, {0}\n".format(
        time.strftime("%Y-%m-%d %H:%M")))

if doc is None or doc.IsFamilyDocument:
    stop("Open a project model containing the shared parameters to use as the selection list.")
available = params.bound_shared_parameters(doc)
parameters = []
for guid, info in available.items():
    definition, binding, group_id, group_label = info
    parameters.append({"guid": guid, "name": definition.Name,
                       "group_label": group_label or u"Other"})
parameters.sort(key=lambda p: p["name"].lower())
if not parameters:
    stop(u"No bound project shared parameters were found in {0}.".format(doc.Title))
labels = unique_labels([
    u"{0} [{1}] - current group: {2}".format(
        p["name"], p["guid"][:8], p["group_label"])
    for p in parameters
])
parameter_by_label = dict(zip(labels, parameters))
say(u"Parameter list from open model: {0}".format(doc.Title))
picked = fd_ui.pick_checked(
    labels, False, "Shared parameters to move", "Select parameters")
if not picked:
    script.exit()
selected = [parameter_by_label[label] for label in picked]

groups = params.parameter_groups()
group_by_label = dict((group[1], group) for group in groups)
group_labels = sorted(group_by_label.keys(), key=lambda label: label.lower())
target_label = forms.SelectFromList.show(
    group_labels, multiselect=False, button_name="Move to group",
    title="Properties group for selected parameters")
if not target_label:
    script.exit()
target_id, target_label = group_by_label[target_label]

source, targets = picker.choose_targets(
    doc, output, "Which models should have these groups changed?",
    "move parameter groups in", "Move groups")
MOVE = "Move groups"
CHECK = "Check only"
mode = forms.CommandSwitchWindow.show(
    [MOVE, CHECK], message="Move the selected parameters, or check first?", title="Firm Tools")
if not mode:
    script.exit()
check_only = mode == CHECK
if not check_only and not forms.alert(
        u"Move {0} selected parameter(s) to {1} in {2} model(s)?\n\n"
        u"Only the Properties group changes; existing categories, instance/type and values "
        u"are retained. Changes will be saved or synced automatically.".format(
            len(selected), target_label, len(targets)),
        title="Move Parameter Groups", yes=True, no=True):
    script.exit()
open_unknown = ms_ui.ask_open_unknown(app, targets, check_only)

say(u"## Shared parameter groups: {0} -> {1}".format(
    u"check only" if check_only else u"move", target_label))
say(u"Parameters: {0}".format(u", ".join(p["name"] for p in selected)))
log = Log(path=REPORT, echo=say)
with forms.ProgressBar(title="Shared parameter groups...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"{0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    rows = grouprunner.run(
        app, targets, selected, target_id, target_label, check_only, log,
        "Model Setup: shared parameter groups changed",
        progress=progress, cancelled=lambda: pb.cancelled, open_unknown=open_unknown)

say(u"## Summary")
output.print_table(rows, columns=grouprunner.HEADERS)
for row in rows:
    say(u" | ".join(u"{0}".format(value) for value in row))
fine = (u"saved", u"synced", u"saved and relinquished", u"check only", u"no changes")
problems = [row for row in rows
            if row[4] != u"-" or not any(row[5].startswith(status) for status in fine)]
message = u"{0} model(s) done, {1} with problems.".format(len(rows), len(problems))
say(message)
if forms.alert(u"{0}\n\nOpen the full report?".format(message),
               title="Parameter Groups", yes=True, no=True):
    open_file(REPORT)
