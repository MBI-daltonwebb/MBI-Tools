# -*- coding: utf-8 -*-
"""Continue a deployment that stopped or had errors. Finished steps are skipped."""
__title__ = "Resume\nJob"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import config, manifest, runner
from formadeploy.log import Log

output = script.get_output()
app = HOST_APP.app

job_path = forms.pick_file(file_ext="json", title="Pick the {0} file".format(config.JOB_FILENAME))
if not job_path:
    script.exit()
try:
    job = manifest.load(job_path)
except Exception as ex:
    forms.alert("Couldn't read that job file:\n{0}".format(ex), exitscript=True)

output.print_md("## Current state")
output.print_table(manifest.summary_rows(job),
                   columns=["Current name", "Model", "Cloud name", "Status", "Note"])

flagged = [m for m in job["models"] if m.get("needs_attention")]
if flagged:
    names = "\n".join(m["new_name"] for m in flagged)
    if forms.alert("These models uploaded but need fixing in Forma first:\n\n{0}\n\nHave you fixed "
                   "them? Yes = relink them now. No = leave them out.".format(names), yes=True, no=True):
        for m in flagged:
            m["needs_attention"] = False
            m["status"] = manifest.UPLOADED
            m["error"] = None
        manifest.save(job, job_path)

if all(m["status"] == manifest.RELINKED for m in job["models"]):
    forms.alert("Everything in this job is already done.", exitscript=True)
if not forms.alert("Continue this deployment?", yes=True, no=True):
    script.exit()

log = Log(os.path.join(os.path.dirname(job_path), config.LOG_FILENAME), echo=output.print_md)
output.print_md("## Running")
try:
    job = runner.run(app, job_path, log)
except runner.RunError as ex:
    forms.alert(str(ex), exitscript=True)

output.print_md("## Result")
output.print_table(manifest.summary_rows(job),
                   columns=["Current name", "Discipline", "Cloud name", "Status", "Note"])
forms.alert("Finished with {0} error(s).".format(log.errors) if log.errors
            else "All models are in Forma and relinked.")
