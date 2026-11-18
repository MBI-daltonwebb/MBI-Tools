# -*- coding: utf-8 -*-
"""Continue a deployment that stopped or had errors. Finished steps are skipped."""
__title__ = "Resume\nJob"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import config, linker, linkplan, manifest, runner
from formadeploy.log import Log, user_downloads_folder

output = script.get_output()
app = HOST_APP.app

job_path = forms.pick_file(file_ext="json", title="Pick a Forma Deploy job file from Downloads",
                           init_dir=user_downloads_folder(), restore_dir=False)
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
if job.get("link_placement") not in (linker.ORIGIN, linker.SHARED) \
        and linkplan.deployment_missing_links(job["models"]):
    placement = forms.CommandSwitchWindow.show(
        [linker.ORIGIN, linker.SHARED],
        message="This job needs links that are missing from the source models. How should new "
                "links be placed?\n\nOrigin to origin: models from the same template.\n"
                "Shared coordinates: only if the models already share coordinates.")
    if not placement:
        script.exit()
    job["link_placement"] = placement
    manifest.save(job, job_path)
if not forms.alert("Continue this deployment?", yes=True, no=True):
    script.exit()

log_path = job.get("log_path") or os.path.join(os.path.dirname(job_path), config.LOG_FILENAME)
if not os.path.isdir(os.path.dirname(log_path)):
    forms.alert("The deployment log folder was not found:\n{0}".format(
        os.path.dirname(log_path)), exitscript=True)
output.print_md("**Deployment log:** `{0}`".format(log_path))
log = Log(log_path, echo=output.print_md)
output.print_md("## Running")
try:
    job = runner.run(app, job_path, log)
except runner.RunError as ex:
    forms.alert(str(ex), exitscript=True)

output.print_md("## Result")
output.print_table(manifest.summary_rows(job),
                   columns=["Current name", "Discipline", "Cloud name", "Status", "Note"])
if log.errors:
    forms.alert("Finished with {0} error(s). See log:\n{1}".format(log.errors, log_path))
elif all(m["status"] == manifest.RELINKED for m in job["models"]):
    forms.alert("All models are in Forma; existing links are relinked and missing links are added.")
else:
    forms.alert("The deployment is incomplete. Review the result table, fix the listed issue, then "
                "use Resume Job.")
