# -*- coding: utf-8 -*-
"""Repoint the already-placed links in the ACTIVE model to their cloud models from a job file.
Placement, overrides and attachment type are kept."""
__title__ = "Relink\nActive"
__author__ = "Digital Delivery"

from pyrevit import HOST_APP, forms, script

from formadeploy import config, manifest, relink
from formadeploy.log import Log

output = script.get_output()
doc = HOST_APP.doc

if doc is None or doc.IsFamilyDocument:
    forms.alert("Open a project model first.", exitscript=True)

job_path = forms.pick_file(file_ext="json", title="Pick the {0} file".format(config.JOB_FILENAME))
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
if doc.IsWorkshared:
    msg += "\n\nSync with central to keep the changes."
forms.alert(msg)
