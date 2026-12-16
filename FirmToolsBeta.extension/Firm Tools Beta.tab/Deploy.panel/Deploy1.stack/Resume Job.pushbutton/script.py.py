# -*- coding: utf-8 -*-
"""Continue a deployment that stopped or had errors. Finished steps are skipped."""
__title__ = "Resume Job"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import audit, config, linker, linkplan, manifest, naming, runner, ui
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

rebuild_links = job.get("link_mode") == manifest.LINK_MODE_REBUILD_SAME_BUILDING
flagged = [m for m in job["models"] if m.get("needs_attention")]
if flagged:
    names = "\n".join(m["new_name"] for m in flagged)
    if forms.alert("These models uploaded but need fixing in Forma first:\n\n{0}\n\nHave you fixed "
                   "them? Yes = {1} now. No = leave them out.".format(
                       names, "continue link setup" if rebuild_links else "relink"),
                   yes=True, no=True):
        for m in flagged:
            m["needs_attention"] = False
            m["status"] = manifest.UPLOADED
            m["error"] = None
        manifest.save(job, job_path)

# Blocked models (D86): skipped by Deploy for a problem with that model only.
# Re-check each; a renamed file is picked here. Once cleared it is uploaded,
# then linked both ways with the other models in its building.
blocked = manifest.blocked_models(job)
if blocked:
    output.print_md("## Blocked models")
    for m in blocked:
        output.print_md("- `{0}`: {1}".format(m["source_path"], m.get("error") or ""))
    if forms.alert("{0} model(s) were blocked and skipped (listed in the output window).\n\n"
                   "Have you fixed them (renamed the file, or ready to pick the discipline)? "
                   "Yes = re-check them now. No = leave them blocked.".format(len(blocked)),
                   yes=True, no=True):
        for m in blocked:
            path = m["source_path"]
            if not os.path.isfile(path):
                if not forms.alert("{0} isn't there any more:\n{1}\n\nWas it renamed? Yes = pick "
                                   "the renamed file. No = leave it blocked.".format(
                                       m["old_name"], path), yes=True, no=True):
                    continue
                path = forms.pick_file(file_ext="rvt", init_dir=os.path.dirname(path),
                                       restore_dir=False,
                                       title="Pick the renamed file for " + m["old_name"])
                if not path:
                    continue
            try:
                audited = audit.audit_model(path)
            except Exception as ex:
                m["error"] = "Couldn't read {0}: {1}".format(path, ex)
                output.print_md("- **Still blocked:** " + m["error"])
                continue
            if manifest.needs_discipline(path):
                picked_disc = ui.pick_discipline(os.path.basename(path),
                                                 manifest.discipline_choices(path))
                if picked_disc is None:
                    script.exit()
                if picked_disc:
                    audited["picked_disc"] = picked_disc
            if audited.get("picked_disc") or not manifest.needs_discipline(path):
                disc = audited.get("picked_disc") or naming.discipline_of(path)
                if disc in ("ET", "MP"):
                    discs = ui.pick_split(os.path.basename(path), disc)
                    if discs is None:
                        script.exit()
                    audited["deploy_discs"] = discs
            problem, warnings = manifest.retry_blocked(job, m, audited, app.VersionNumber)
            for w in warnings:
                output.print_md("- **Warning:** " + w)
            if problem:
                output.print_md("- **Still blocked:** {0}: {1}".format(m["old_name"], problem))
            else:
                output.print_md("- **Cleared:** {0}; it will be uploaded and linked.".format(
                    os.path.basename(path)))
        manifest.save(job, job_path)

if all(m["status"] in (manifest.RELINKED, manifest.BLOCKED) for m in job["models"]):
    left = len(manifest.blocked_models(job))
    forms.alert("Everything in this job is already done{0}.".format(
        "" if not left else ", except {0} blocked model(s). Fix them, then Resume Job "
        "again".format(left)), exitscript=True)
pending_links = linkplan.deployment_missing_links(
    job["models"], {} if rebuild_links else None)
if job.get("link_placement") not in (linker.ORIGIN, linker.SHARED) and pending_links:
    placement = forms.CommandSwitchWindow.show(
        [linker.ORIGIN, linker.SHARED],
        message=("This job rebuilds links between models in the same building. How should "
                 "they be placed?\n\nOrigin to origin: models from the same template.\n"
                 "Shared coordinates: only if the models already share coordinates."
                 if rebuild_links else
                 "This job needs links that are missing from the source models. How should new "
                 "links be placed?\n\nOrigin to origin: models from the same template.\n"
                 "Shared coordinates: only if the models already share coordinates."),
                 title="Firm Tools")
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
    if job.get("link_mode") == manifest.LINK_MODE_REBUILD_SAME_BUILDING:
        forms.alert("All models are in Forma; source links were removed and same-building links "
                    "were added.")
    else:
        forms.alert("All models are in Forma; existing links are relinked and missing links "
                    "are added.")
elif all(m["status"] in (manifest.RELINKED, manifest.BLOCKED) for m in job["models"]):
    forms.alert("The other models are in Forma and linked. {0} model(s) are still blocked: fix "
                "them (see the Note column), then use Resume Job again.".format(
                    len(manifest.blocked_models(job))))
else:
    forms.alert("The deployment is incomplete. Review the result table, fix the listed issue, then "
                "use Resume Job.")
