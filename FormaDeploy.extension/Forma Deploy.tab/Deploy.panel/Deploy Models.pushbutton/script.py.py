# -*- coding: utf-8 -*-
"""Upload a folder of linked local models to Forma as cloud models, rename them, and relink them.
Supports multi-building projects: each building gets a code and its own Forma folder."""
__title__ = "Deploy\nModels"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import aps, audit, config, manifest, naming, runner, ui
from formadeploy.log import Log

output = script.get_output()
app = HOST_APP.app


def stop(msg):
    forms.alert(msg, exitscript=True)


def ask(prompt, default="", title="Forma Deploy"):
    value = forms.ask_for_string(default=default, prompt=prompt, title=title)
    if value is None:
        script.exit()
    return value.strip()


if aps.without_b(config.HUB_ID).startswith("00000000"):
    stop("The hub ID isn't set yet. Put it in HUB_ID in lib/formadeploy/config.py.")

# 1. Source folder -----------------------------------------------------------
folder = forms.pick_folder(title="Folder with the local Revit models")
if not folder:
    script.exit()
job_path = os.path.join(folder, config.JOB_FILENAME)
if os.path.exists(job_path):
    stop("This folder already has a deployment job ({0}).\n\nUse Resume Job to continue it, "
         "or delete that file to start over.".format(config.JOB_FILENAME))

paths = audit.list_models(folder)
if not paths:
    stop("No .rvt files in that folder or its subfolders.")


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
                         "Which models should be deployed? Untick any you don't need",
                         "Deploy ticked models")
if picked is None:
    script.exit()
picked = set(picked)
if not picked:
    stop("No models ticked.")
left_out = [p for p in paths if rel_label(p) not in picked]
paths = [p for p in paths if rel_label(p) in picked]
for p in left_out:
    output.print_md("- **Not deployed (unticked):** `{0}`; links to it stay as they are".format(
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
    picked = ui.pick_checked(found, [naming.parse(p) is not None for p in found],
                             "Linked models outside the folder: tick the ones to deploy too",
                             "Add ticked models")
    if picked is None:
        script.exit()
    picked = list(picked)
    declined.update(p for p in found if p not in picked)  # left as is; don't ask again
    with forms.ProgressBar(title="Reading linked models ({value} of {max_value})") as pb:
        for i, p in enumerate(picked, 1):
            audited.append(audit.audit_model(p))
            pb.update_progress(i, len(picked))
for p in missing_links:
    output.print_md("- **Linked model not found:** `{0}` (left as is)".format(p))


# 2. New names (year = this Revit's version) ---------------------------------
year = app.VersionNumber
sample = None
for a in audited:
    sample = naming.parse(a["path"])
    if sample:
        break

pn = naming.clean_pn(ask("New project number (6 digits):", sample.pn if sample else "", "New model names"))
name = ask("New project name (e.g. SANDBOX):", sample.name if sample else "", "New model names")
errors = naming.validate_parts(pn, name, year)
if errors:
    stop("\n".join(errors))

# 3. Buildings ----------------------------------------------------------------
multi = forms.alert("Is this a multi-building project?\n\nYes: each model gets its building name "
                    "(e.g. LIBRARY) and each building goes to its own Forma folder.\nNo: one folder, "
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
    # deployed to several buildings: each tick makes its own cloud model.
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

# 4. Forma folder for each building --------------------------------------------
LINK, PATH = "Paste Forma folder link", "Project ID + folder path"
CREATE = "Create a folder per building (inside one parent folder)"
options = [CREATE, LINK, PATH] if multi else [LINK, PATH]
choice = forms.CommandSwitchWindow.show(options, message="How do you want to pick the Forma folder(s)?")
if not choice:
    script.exit()

folders = {}
to_create = []      # buildings whose folder doesn't exist yet; made after the preview
parent = None       # (project_id, parent_urn, label) when creating
token = None
project_id = None
try:
    if choice == CREATE:
        how = forms.CommandSwitchWindow.show(
            [LINK, PATH], message="Pick the PARENT folder. A subfolder named after each building "
                                  "is made inside it (existing ones are reused).")
        if not how:
            script.exit()
        token = aps.get_token(*aps.load_credentials(), scopes=("data:read", "data:create"))
        if how == LINK:
            url = ask("Open the parent folder in Forma Docs and paste the address:",
                      title="Parent Forma folder")
            pid, purn = aps.parse_acc_url(url)
            plabel = purn
        else:
            pid = aps.clean_project_id(ask("Project ID (or the project's address):",
                                           title="Forma project"))
            plabel = ask("Parent folder path, e.g. Project Files/01 WIP:", "Project Files/",
                         "Parent Forma folder")
            purn = aps.resolve_folder(pid, plabel, token)
        parent = (pid, purn, plabel)
        for code in codes:
            urn = aps.find_child_folder(pid, purn, code, token)
            if urn:
                folders[code] = manifest.folder_entry(pid, urn, "{0}/{1}".format(plabel, code))
            else:
                to_create.append(code)
    for code in ([] if choice == CREATE else codes):
        for_what = " for " + code if code else ""
        if choice == LINK:
            url = ask("Open the Forma folder{0} in Forma Docs and paste the address:".format(for_what),
                      title="Forma folder" + for_what)
            pid, urn = aps.parse_acc_url(url)
            folders[code] = manifest.folder_entry(pid, urn, urn)
        else:
            if project_id is None:
                project_id = aps.clean_project_id(ask("Project ID (or the project's address):",
                                                      title="Forma project"))
                token = aps.get_token(*aps.load_credentials())
            path = ask("Folder path{0}, e.g. Project Files/01 WIP/{1}:".format(for_what, code or "Revit"),
                       "Project Files/", "Forma folder" + for_what)
            folders[code] = manifest.folder_entry(project_id, aps.resolve_folder(project_id, path, token),
                                                  path)
except aps.ApsError as ex:
    stop(str(ex))

project_ids = set(f["project_id"] for f in folders.values())
if len(project_ids) > 1:
    stop("Those folders are in different Forma projects. All buildings must be in one project.")

# 5. Preview ------------------------------------------------------------------
models, blocking, warnings = manifest.build_models(audited, pn, name, year, app_version=app.VersionNumber,
                                                   buildings=[c for c in codes if c])

output.print_md("## Forma deployment preview")
for code in codes:
    if code in to_create:
        where = "{0}/{1}` (new folder, made after you confirm)".format(parent[2], code)
    else:
        where = folders[code]["label"] + "`"
    output.print_md("**Folder{0}:** `{1}".format(" for " + code if code else "", where))
output.print_md("**Region:** {0}".format(config.REGION))
output.print_table([[m["old_name"], m["bldg"] or "-", m["disc"], m["new_name"], str(len(m["links"]))]
                    for m in models],
                   columns=["Current name", "Building", "Discipline", "New cloud name", "Links"])
for w in warnings:
    output.print_md("- **Warning:** " + w)
if blocking:
    for b in blocking:
        output.print_md("- **Blocked:** " + b)
    stop("Fix the problems listed in the output window, then run again. Nothing was uploaded.")

summary = "\n".join("{0}: {1} model(s)".format(c or "All", len([m for m in models if m["bldg"] == c]))
                    for c in codes)
if to_create:
    summary += "\n\nNew Forma folders: " + ", ".join(to_create)
if not forms.alert("Upload {0} models to Forma, then relink them?\n\n{1}\n\nThis can take a while; "
                   "don't use Revit until it finishes.".format(len(models), summary), yes=True, no=True):
    script.exit()

# Make the missing building folders now that the DDL has confirmed.
for code in to_create:
    pid, purn, plabel = parent
    try:
        urn = aps.create_folder(pid, purn, code, token)
    except aps.ApsError as ex:
        stop("Couldn't create the Forma folder '{0}'. Nothing was uploaded.\n\n{1}".format(code, ex))
    folders[code] = manifest.folder_entry(pid, urn, "{0}/{1}".format(plabel, code))
    output.print_md("- Created Forma folder `{0}/{1}`".format(plabel, code))

# 6. Run ----------------------------------------------------------------------
job = manifest.new_job(folder, folders, pn, name, year)
job["models"] = models
manifest.save(job, job_path)

log = Log(os.path.join(folder, config.LOG_FILENAME), echo=output.print_md)
output.print_md("## Running")
try:
    job = runner.run(app, job_path, log)
except runner.RunError as ex:
    stop(str(ex))

output.print_md("## Result")
output.print_table(manifest.summary_rows(job),
                   columns=["Current name", "Model", "Cloud name", "Status", "Note"])
if log.errors:
    forms.alert("Finished with {0} error(s). See the output window and {1}. Fix the cause, then use "
                "Resume Job.".format(log.errors, config.LOG_FILENAME))
else:
    forms.alert("All models are in Forma and relinked.")
