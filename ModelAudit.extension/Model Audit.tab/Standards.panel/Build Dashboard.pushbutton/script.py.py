# -*- coding: utf-8 -*-
"""Build a comparison dashboard from one or more audit run folders, e.g. your templates
from one run against a project's cloud models from another. Also reads the Dynamo runs."""
__title__ = "Build\nDashboard"
__author__ = "Digital Delivery"

import datetime
import os

from pyrevit import forms, script

from modelaudit import dashboard, ui

output = script.get_output()

folder = forms.pick_folder(title="An audit run folder, or the folder that holds the runs")
if not folder:
    script.exit()

runs = dashboard.find_runs(folder)
if not runs:
    forms.alert("No audit runs in:\n{0}\n\nA run folder has document_info.csv in it.".format(
        folder), exitscript=True)

if len(runs) > 1:
    names = [os.path.basename(r) for r in runs]
    # Newest run ticked by default (names end in the date and time).
    picked = ui.pick_options(names, [n == names[-1] for n in names],
                             "Runs to put in the dashboard")
    if picked is None:
        script.exit()
    runs = [r for r, n in zip(runs, names) if picked[n]]
    if not runs:
        script.exit()

if len(runs) == 1:
    out_path = os.path.join(runs[0], dashboard.DASHBOARD_FILE)
else:
    out_path = os.path.join(folder, "dashboard_{0}.html".format(
        datetime.datetime.now().strftime("%Y%m%d_%H%M%S")))

try:
    with forms.ProgressBar(title="Building dashboard...", indeterminate=True):
        path = dashboard.write_dashboard(runs, out_path)
except dashboard.DashboardError as ex:
    forms.alert(str(ex), exitscript=True)

output.print_md("Dashboard from {0} run(s): `{1}`".format(len(runs), path))
ui.open_file(path)
