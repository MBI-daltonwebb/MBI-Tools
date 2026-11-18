# -*- coding: utf-8 -*-
"""Repoint the already-placed links in the ACTIVE model to their cloud models from a job file.
Placement, overrides and attachment type are kept."""
__title__ = "Relink\nActive"
__author__ = "Digital Delivery"

from pyrevit import HOST_APP, forms, script

from formadeploy import config, manifest, relink, revit_utils
from formadeploy.log import Log, user_downloads_folder

output = script.get_output()
doc = HOST_APP.doc

if doc is None or doc.IsFamilyDocument:
    forms.alert("Open a project model first.", exitscript=True)

job_path = forms.pick_file(file_ext="json", title="Pick a Forma Deploy job file from Downloads",
                           init_dir=user_downloads_folder(), restore_dir=False)
if not job_path:
    script.exit()
job = manifest.load(job_path)

items = relink.plan(doc, job["models"])
output.print_md("## Relink preview: {0}".format(doc.Title))
output.print_table(relink.plan_rows(items), columns=["Link", "Action", "Cloud model", "Note"])

todo = [it for it in items if it.action == relink.RELINK]
if not todo:
    forms.alert("Nothing to relink. See the output window for why.", exitscript=True)
if not forms.alert("Relink {0} link(s) to their cloud models?".format(len(todo)), yes=True, no=True):
    script.exit()

log = Log(echo=output.print_md)
failed = relink.execute(items, job["region"], log)
output.print_table(relink.plan_rows(items), columns=["Link", "Action", "Cloud model", "Result"])
msg = "{0} relinked, {1} failed.".format(len(todo) - failed, failed)
problem = revit_utils.save_and_relinquish(doc, config.SYNC_COMMENT)
if problem:
    log.error("  " + problem)
    msg += "\n\nChanges weren't fully committed: {0}".format(problem)
else:
    if doc.IsWorkshared and revit_utils.is_local_central(doc):
        msg += "\n\nChanges saved to the local central; ownership relinquished."
    elif doc.IsWorkshared:
        msg += "\n\nChanges synced and relinquished."
    else:
        msg += "\n\nChanges saved."
forms.alert(msg)
