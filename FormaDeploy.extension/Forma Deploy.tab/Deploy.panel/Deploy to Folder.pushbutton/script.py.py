# -*- coding: utf-8 -*-
"""Deploy to Folder: the same steps as Deploy Models, but each model is saved as a new
workshared local central in a folder (e.g. the project folder on the file server) instead of
uploaded to Forma. Then same-building links are added (relative paths). D94."""
__title__ = "Deploy to\nFolder"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import (audit, folderplan, folderrunner, linker, linkplan, manifest, naming,
                         ui)
from formadeploy.log import Log, deployment_paths, user_downloads_folder

output = script.get_output()
app = HOST_APP.app
TITLE = "Deploy to Folder"


def stop(msg):
    forms.alert(msg, exitscript=True)


def ask(prompt, default="", title=TITLE):
    value = forms.ask_for_string(default=default, prompt=prompt, title=title)
    if value is None:
        script.exit()
    return value.strip()


def run_job(job_path, log_path):
    output.print_md("**Log:** `{0}`".format(log_path))
    log = Log(log_path, echo=output.print_md)
    output.print_md("## Running")
    try:
        job = folderrunner.run(app, job_path, log)
    except folderrunner.RunError as ex:
        stop(str(ex))
    output.print_md("## Result")
    output.print_table(folderplan.summary_rows(job),
                       columns=["Current name", "Model", "Central", "Status", "Note"])
    if log.errors:
        forms.alert("Finished with {0} error(s). See the output window and log:\n{1}\n\nFix the "
                    "cause, then run Deploy to Folder and pick Resume.".format(log.errors, log_path))
    elif all(m["status"] == folderplan.LINKED for m in job["models"]):
        forms.alert("All centrals are saved; source links were removed and same-building links "
                    "were added.")
    else:
        forms.alert("Incomplete. Review the result table, fix the listed issue, then run Deploy "
                    "to Folder and pick Resume.")


NEW, RESUME = "New deployment", "Resume a Deploy to Folder job"
mode = forms.CommandSwitchWindow.show([NEW, RESUME], message="New deployment or resume?",
                                      title=TITLE)
if not mode:
    script.exit()

if mode == RESUME:
    job_path = forms.pick_file(file_ext="json", title="Pick a Deploy to Folder job file",
                               init_dir=user_downloads_folder(), restore_dir=False)
    if not job_path:
        script.exit()
    try:
        job = manifest.load(job_path)
    except Exception as ex:
        stop("Couldn't read that job file:\n{0}".format(ex))
    if not folderplan.is_folder_job(job):
        stop("That's a Deploy Models (Forma) job. Use Resume Job for it.")
    output.print_md("## Current state")
    output.print_table(folderplan.summary_rows(job),
                       columns=["Current name", "Model", "Central", "Status", "Note"])
    flagged = [m for m in job["models"] if m.get("needs_attention")]
    if flagged and forms.alert("These centrals were saved but need fixing first:\n\n{0}\n\n"
                               "Have you fixed them? Yes = add their links now. No = leave them "
                               "out.".format("\n".join(m["new_name"] for m in flagged)),
                               yes=True, no=True):
        for m in flagged:
            m["needs_attention"] = False
            m["status"] = folderplan.SAVED
            m["error"] = None
    blocking, _ = folderplan.plan_paths([m for m in job["models"] if not m.get("central")],
                                        job["folders"], exists=os.path.exists)
    if blocking:
        for b in blocking:
            output.print_md("- **Blocked:** " + b)
        stop("Fix the problems listed in the output window, then resume again.")
    manifest.save(job, job_path)
    run_job(job_path, job.get("log_path") or os.path.splitext(job_path)[0] + "_log.txt")
    script.exit()

# The name identifies this run's job and log files in Downloads.
name = ask("Project name (spaces allowed, e.g. San Diego):", title="New model names")
if not name:
    stop("Enter a project name.")
downloads_folder = user_downloads_folder()
if not os.path.isdir(downloads_folder):
    stop("The Downloads folder was not found:\n{0}".format(downloads_folder))
try:
    job_path, log_path = deployment_paths(downloads_folder, name, tool="folder_deploy")
except ValueError as ex:
    stop(str(ex))

# 1. Source folder -----------------------------------------------------------
folder = forms.pick_folder(title="Folder with the template files (.rvt)")
if not folder:
    script.exit()

paths = audit.list_models(folder)
if not paths:
    stop("No .rvt models in that folder or its subfolders. (Revit templates, .rte, "
         "aren't read.)")


def rel_label(path):
    try:
        rel = os.path.relpath(path, folder)
    except ValueError:  # different drive
        return path
    return path if rel.startswith("..") else rel


def label(a):
    return rel_label(a["path"])


# Pick which models to deploy (not every project has every discipline).
picked = ui.pick_checked([rel_label(p) for p in paths], True,
                         "Which models should be saved as centrals? Untick any you don't need",
                         "Use ticked models")
if picked is None:
    script.exit()
picked = set(picked)
if not picked:
    stop("No models ticked.")
left_out = [p for p in paths if rel_label(p) not in picked]
paths = [p for p in paths if rel_label(p) in picked]
for p in left_out:
    output.print_md("- **Not deployed (unticked):** `{0}`; links to it will be removed".format(
        rel_label(p)))

audited = []
with forms.ProgressBar(title="Reading models ({value} of {max_value})") as pb:
    for i, p in enumerate(paths, 1):
        audited.append(audit.audit_model(p))
        pb.update_progress(i, len(paths))


# 1b. Linked models outside the folder ----------------------------------------
# Offer to add them; repeat in case an added model links further models.
declined = set()
while True:
    found, missing_links = manifest.outside_links(audited, skip=left_out)
    found = [p for p in found if p not in declined]
    if not found:
        break
    picked = ui.pick_checked(found, [naming.discipline_of(p) is not None for p in found],
                             "Linked models outside the folder: tick the ones to deploy too",
                             "Add ticked models")
    if picked is None:
        script.exit()
    picked = list(picked)
    declined.update(p for p in found if p not in picked)  # don't ask again
    with forms.ProgressBar(title="Reading linked models ({value} of {max_value})") as pb:
        for i, p in enumerate(picked, 1):
            audited.append(audit.audit_model(p))
            pb.update_progress(i, len(picked))
for p in missing_links:
    output.print_md("- **Linked model not found:** `{0}` (its link will be removed)".format(p))

# Combined templates can be deployed as one model or split into discipline models.
for a in audited:
    disc = naming.discipline_of(a["path"])
    if disc == "ET":
        mode = forms.CommandSwitchWindow.show(
            ["One combined ET model", "Separate ELECT and TELE models"],
            message="How should this ET template be deployed?\n\n{0}".format(rel_label(a["path"])), title=TITLE)
        if mode == "One combined ET model":
            a["deploy_discs"] = ["ET"]
        elif mode == "Separate ELECT and TELE models":
            a["deploy_discs"] = ["ELECT", "TELE"]
        else:
            script.exit()
    elif disc == "MP":
        mode = forms.CommandSwitchWindow.show(
            ["One combined MP model", "MECH only", "PLUM only",
             "Separate MECH and PLUM models"],
            message="How should this MP template be deployed?\n\n{0}".format(rel_label(a["path"])), title=TITLE)
        if mode == "One combined MP model":
            a["deploy_discs"] = ["MP"]
        elif mode == "MECH only":
            a["deploy_discs"] = ["MECH"]
        elif mode == "PLUM only":
            a["deploy_discs"] = ["PLUM"]
        elif mode == "Separate MECH and PLUM models":
            a["deploy_discs"] = ["MECH", "PLUM"]
        else:
            script.exit()

# 2. New names (year = this Revit's version) ---------------------------------
year = app.VersionNumber
sample = None
for a in audited:
    sample = naming.parse(a["path"])
    if sample:
        break

pn = naming.clean_pn(ask("New project number (6 digits, or ###### if unavailable):",
                         sample.pn if sample else "", "New model names"))
errors = naming.validate_parts(pn, name, year)
if errors:
    stop("\n".join(errors))
letters = ui.pick_letters(naming.uses_letters([a["path"] for a in audited]))
if letters is None:
    script.exit()

# 3. Buildings ----------------------------------------------------------------
multi = forms.alert("Is this a multi-building project?\n\nYes: each model gets its building name "
                    "(e.g. LIBRARY) and each building gets its own target folder.\nNo: one folder, "
                    "no building names.", yes=True, no=True)
codes = [""]
if multi:
    codes_text = ask("Building names, comma separated (e.g. LIBRARY, GYM, NORTH-TOWER).\n"
                     "Letters, numbers and hyphens; spaces become hyphens.",
                     ", ".join(audit.suggest_buildings(paths, folder)), "Buildings")
    codes = []
    for c in codes_text.split(","):
        c = naming.clean_building(c)
        if c and c not in codes:
            codes.append(c)
    problems = [p for p in (naming.validate_building(c) for c in codes) if p]
    problems += naming.validate_parts(pn, name, year, codes)
    if not codes:
        problems.append("Enter at least one building name.")
    if problems:
        stop("\n".join(problems))

    # Every building gets the full list, so one model (e.g. a template) can be
    # deployed to several buildings: each tick makes its own central.
    guesses = dict((a["path"], audit.guess_building(a["path"], folder, codes)) for a in audited)
    assigned, used = [], set()
    for code in codes:
        picked = ui.pick_checked([label(a) for a in audited],
                                 [guesses[a["path"]] == code for a in audited],
                                 "Tick the models for {0} (a model can go to more than one building)"
                                 .format(code), "Assign to " + code)
        if picked is None:
            script.exit()
        picked = set(picked)
        for a in audited:
            if label(a) in picked:
                copy = dict(a)
                copy["bldg"] = code
                assigned.append(copy)
                used.add(a["path"])
    unused = [label(a) for a in audited if a["path"] not in used]
    if unused:
        stop("These models weren't assigned to any building:\n\n" + "\n".join(unused) +
             "\n\nRun again and assign them, or untick them in the first list.")
    summary = "\n\n".join("{0}:\n{1}".format(code, "\n".join(
        "  " + label(a) for a in assigned if a["bldg"] == code) or "  (none)") for code in codes)
    if not forms.alert("Check the buildings:\n\n" + summary, yes=True, no=True):
        script.exit()
    audited = assigned
else:
    for a in audited:
        a["bldg"] = ""

# 4. Target folder for each building ----------------------------------------------
folders = {}
for code in codes:
    for_what = " for " + code if code else ""
    target = forms.pick_folder(title="Folder to save the new centrals in{0} "
                                     "(e.g. the project's Revit folder on the file server)"
                               .format(for_what))
    if not target:
        script.exit()
    folders[code] = folderplan.folder_entry(target)

# 5. Preview ------------------------------------------------------------------
models, blocking, warnings = manifest.build_models(audited, pn, name, year, app_version=app.VersionNumber,
                                                   buildings=[c for c in codes if c], letters=letters,
                                                   remove_existing_links=True)
path_blocking, path_warnings = folderplan.plan_paths(models, folders, exists=os.path.exists)
blocking += path_blocking
warnings += path_warnings
missing_links = linkplan.deployment_missing_links(models, {})
missing_link_count = sum(len(keys) for keys in missing_links.values())

output.print_md("## Deploy to Folder preview")
output.print_md("**Link policy:** All existing Revit links are removed before the central is "
                "saved. Then only the selected models in the same building are linked (relative "
                "paths); cross-building, unticked, and outside-job links are not preserved.")
for code in codes:
    output.print_md("**Folder{0}:** `{1}`".format(" for " + code if code else "", folders[code]["path"]))
output.print_table([[m["old_name"], m["bldg"] or "-", m["disc"], m.get("central_path") or m["new_name"],
                     str(m["source_link_count"]), str(len(missing_links.get(m["key"], [])))]
                    for m in models],
                   columns=["Current name", "Building", "Discipline", "New central",
                            "Source links removed", "Same-building links to add"])
for w in warnings:
    output.print_md("- **Warning:** " + w)
if blocking:
    for b in blocking:
        output.print_md("- **Blocked:** " + b)
    stop("Fix the problems listed in the output window, then run again. Nothing was saved.")

placement = None
if missing_link_count:
    placement = forms.CommandSwitchWindow.show(
        [linker.ORIGIN, linker.SHARED],
        message="Links between models in the same building are added as Overlay, on their "
                "preferred Link_ worksets (created if missing).\n\nHow should new links "
                "be placed?\n\nOrigin to origin: models from the same template.\n"
                "Shared coordinates: only if the models already share coordinates.", title=TITLE)
    if not placement:
        script.exit()

summary = "\n".join("{0}: {1} model(s)".format(c or "All", len([m for m in models if m["bldg"] == c]))
                    for c in codes)
if not forms.alert("Save {0} new centrals, then remove existing links and add {1} same-building "
                   "link(s)?\n\n{2}\n\nThis can take a while; don't use Revit until it "
                   "finishes.".format(len(models), missing_link_count, summary),
                   yes=True, no=True):
    script.exit()

# 6. Run ----------------------------------------------------------------------
job = folderplan.new_job(folder, folders, pn, name, year)
job["models"] = models
job["link_placement"] = placement
job["log_path"] = log_path
manifest.save(job, job_path)
run_job(job_path, log_path)
