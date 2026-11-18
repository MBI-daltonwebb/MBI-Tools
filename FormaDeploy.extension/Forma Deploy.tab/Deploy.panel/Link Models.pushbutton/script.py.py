# -*- coding: utf-8 -*-
"""Link models that were never linked to each other (e.g. built from the same template).
Each model gets an Overlay link to every other model it doesn't link yet."""
__title__ = "Link\nModels"
__author__ = "Digital Delivery"

import datetime
import os
import sys

from pyrevit import HOST_APP, forms, script

_modelaudit_lib = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..",
    "ModelAudit.extension", "lib"))
if os.path.isdir(_modelaudit_lib) and _modelaudit_lib not in sys.path:
    sys.path.append(_modelaudit_lib)

from formadeploy import aps, audit, config, linker, linkplan, manifest, naming, revit_utils
from formadeploy.log import Log, user_downloads_folder
from modelaudit import formafolder

output = script.get_output()
app = HOST_APP.app


def stop(msg):
    forms.alert(msg, exitscript=True)


# 1. Which models -------------------------------------------------------------
JOB = "Cloud models from a job file"
ACC = "Cloud models from an ACC folder"
if not os.path.isfile(config.APS_CREDENTIALS_FILE):
    ACC = "ACC folder (needs APS app from IT; not set up on this PC)"
FOLDER = "Local models in a folder"
source = forms.CommandSwitchWindow.show(
    [JOB, ACC, FOLDER], message="Which models do you want to link together?")
if not source:
    script.exit()

models, existing = [], {}
region = config.REGION
log_path = None
if source == JOB:
    job_path = forms.pick_file(file_ext="json", title="Pick a Forma Deploy job file from Downloads",
                               init_dir=user_downloads_folder(), restore_dir=False)
    if not job_path:
        script.exit()
    job = manifest.load(job_path)
    region = job.get("region") or region
    log_dir = os.path.dirname(job_path)
    log_path = job.get("log_path")
    skipped = [m["new_name"] for m in job["models"] if not m.get("cloud")]
    for m in job["models"]:
        if m.get("cloud"):
            # No "path": one source model can be in several buildings, so match
            # cloud links by model GUID and names by the new cloud name.
            models.append({"id": m["key"], "label": m["new_name"], "cloud": m["cloud"],
                           "disc": m.get("disc")})
            # New Deploy jobs rebuild links in the cloud; legacy jobs may still record source links.
            existing[m["key"]] = [l["key"] for l in m.get("links", []) if l.get("key")]
    if skipped:
        output.print_md("**Not uploaded, left out:** " + ", ".join(skipped))
    open_guids = revit_utils.open_cloud_guids(app)
    busy = [m["label"] for m in models if m["cloud"]["model_guid"].lower() in open_guids]
elif source == FOLDER:
    folder = forms.pick_folder(title="Folder with the local Revit models")
    if not folder:
        script.exit()
    log_dir = folder
    subfolders = forms.alert("Include immediate subfolders?", yes=True, no=True)
    paths = audit.list_models(folder, subfolders=bool(subfolders))
    audited = []
    with forms.ProgressBar(title="Reading models ({value} of {max_value})") as pb:
        for i, p in enumerate(paths, 1):
            audited.append(audit.audit_model(p))
            pb.update_progress(i, len(paths))
    newer = [a["path"] for a in audited
             if a["version"] and int(a["version"]) > int(app.VersionNumber)]
    if newer:
        stop("These models are from a newer Revit than this one:\n\n" + "\n".join(newer))
    for a in audited:
        models.append({"id": revit_utils.norm(a["path"]), "label": naming.base_name(a["path"]),
                       "path": a["path"], "workshared": a["workshared"],
                       "disc": naming.discipline_of(a["path"])})
    for a in audited:
        ids = [linkplan.match_model(models, l) for l in a["links"]]
        existing[revit_utils.norm(a["path"])] = [i for i in ids if i]
    open_paths = revit_utils.open_document_paths(app)
    busy = [m["label"] for m in models if revit_utils.norm(m["path"]) in open_paths]
else:
    if not os.path.isfile(config.APS_CREDENTIALS_FILE):
        stop("Listing an ACC folder needs the APS app credentials file:\n{0}\n\nAsk IT/your "
             "ACC admin to set up the app, or choose a job file or local folder instead.".format(
                 config.APS_CREDENTIALS_FILE))
    link = forms.ask_for_string(
        prompt="Open the ACC folder in Forma Docs and paste the whole address bar:",
        title="ACC folder link")
    if not link:
        script.exit()
    subfolders = forms.CommandSwitchWindow.show(
        ["This folder only", "Include subfolders"],
        message="Include models in subfolders?")
    if not subfolders:
        script.exit()
    try:
        found = formafolder.list_models(link.strip(), recurse=(subfolders == "Include subfolders"))
    except aps.ApsError as ex:
        stop("Couldn't list the models in that ACC folder.\n\n{0}".format(ex))
    if not found:
        stop("No Revit cloud models in that ACC folder.")
    models = linkplan.models_from_acc_folder(found)
    log_dir = user_downloads_folder()
    open_guids = revit_utils.open_cloud_guids(app)
    busy = [m["label"] for m in models if m["cloud"]["model_guid"].lower() in open_guids]

if len(models) < 2:
    stop("Need at least two .rvt models to link together.\n\nRevit templates (.rte) can't be "
         "linked: use Create Models to make workshared models from them first.")
if busy:
    stop("Close these models in Revit first:\n\n" + "\n".join(busy))

# 2. Placement ----------------------------------------------------------------
placement = forms.CommandSwitchWindow.show(
    [linker.ORIGIN, linker.SHARED],
    message="How should the links be placed?\n\nOrigin to origin: models from the same template.\n"
            "Shared coordinates: only if the models already share coordinates.")
if not placement:
    script.exit()

# 3. Preview ------------------------------------------------------------------
plan = linkplan.missing_links(models, existing)
if source == ACC:
    output.print_md("## Link models preview ({0}, Overlay)".format(placement))
    output.print_md("Potential links; existing links are checked and skipped as each model opens.")
    by_id = dict((m["id"], m) for m in models)
    output.print_table(
        [[m["label"], ", ".join(by_id[i]["label"] for i in plan.get(m["id"], [])) or "-"]
         for m in models],
        columns=["Model", "Potential links"])
else:
    output.print_md("## Link models preview ({0}, Overlay)".format(placement))
    output.print_table(linkplan.preview_rows(models, plan, existing),
                       columns=["Model", "Links to add", "Already linked"])
if not plan:
    stop("Every model already links every other model. Nothing to do.")
count = sum(len(v) for v in plan.values())
note = "" if source == JOB else "\n\nThe local files are opened and saved in place."
if source == ACC:
    note = "\n\nExisting links are checked as each model opens and won't be duplicated."
    question = ("Check up to {0} link(s) across {1} model(s)?{2}\n\nThis can take a while; "
                "don't use Revit until it finishes.")
else:
    question = ("Add {0} link(s) across {1} model(s)?{2}\n\nThis can take a while; "
                "don't use Revit until it finishes.")
if not forms.alert(question.format(count, len(plan), note), yes=True, no=True):
    script.exit()

# 4. Run ----------------------------------------------------------------------
if not log_path:
    if source == ACC:
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        stem = "ACC_link_models_{0}".format(stamp)
        log_path = os.path.join(log_dir, stem + "_log.txt")
        suffix = 2
        while os.path.exists(log_path):
            log_path = os.path.join(log_dir, "{0}_{1}_log.txt".format(stem, suffix))
            suffix += 1
    else:
        log_path = os.path.join(log_dir, config.LOG_FILENAME)
if not os.path.isdir(os.path.dirname(log_path)):
    stop("The log folder was not found:\n{0}".format(os.path.dirname(log_path)))
log = Log(log_path, echo=output.print_md)
output.print_md("**Log:** `{0}`".format(log_path))
output.print_md("## Linking")
rows = linker.run(app, models, plan, placement, region, log, config.SYNC_COMMENT)
output.print_md("## Result")
output.print_table(rows, columns=["Model", "Added", "Already linked", "Note"])
if log.errors:
    forms.alert("Finished with {0} error(s). See the output window and log:\n{1}".format(
        log.errors, log_path))
else:
    forms.alert("Done. Every model now links the others.")
