# -*- coding: utf-8 -*-
"""Upload local models to Forma, replace their links, and add same-building model links.
Supports multi-building projects: each building gets a code and its own Forma folder."""
__title__ = "Deploy\nModels"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import aps, audit, config, linker, linkplan, manifest, naming, runner, ui
from formadeploy.log import Log, deployment_paths, user_downloads_folder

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

# The name identifies this run's job and log files in Downloads.
name = ask("Project name (spaces allowed, e.g. San Diego):", title="New model names")
if not name:
    stop("Enter a project name.")
downloads_folder = user_downloads_folder()
if not os.path.isdir(downloads_folder):
    stop("The Downloads folder was not found:\n{0}".format(downloads_folder))
try:
    job_path, log_path = deployment_paths(downloads_folder, name)
except ValueError as ex:
    stop(str(ex))

# 1. Source folder -----------------------------------------------------------
folder = forms.pick_folder(title="Folder with the local Revit models")
if not folder:
    script.exit()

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

# A name the discipline can't be read from: pick it, or leave that model blocked
# (it's skipped; the rest deploy and Resume Job picks it up later; D86).
for a in audited:
    if manifest.needs_discipline(a["path"]):
        picked_disc = ui.pick_discipline(rel_label(a["path"]),
                                         manifest.discipline_choices(a["path"]))
        if picked_disc is None:
            script.exit()
        if picked_disc:
            a["picked_disc"] = picked_disc

# Combined templates can be deployed as one model or split into discipline models.
for a in audited:
    if manifest.needs_discipline(a["path"]) and not a.get("picked_disc"):
        continue  # left blocked
    disc = a.get("picked_disc") or naming.discipline_of(a["path"])
    if disc in ("ET", "MP"):
        discs = ui.pick_split(rel_label(a["path"]), disc)
        if discs is None:
            script.exit()
        a["deploy_discs"] = discs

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
choice = forms.CommandSwitchWindow.show([LINK, PATH], message="How do you want to pick the Forma folder(s)?",
                                        title="Firm Tools")
if not choice:
    script.exit()

folders = {}
token = None
project_id = None
try:
    for code in codes:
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
                                                   buildings=[c for c in codes if c], letters=letters,
                                                   remove_existing_links=True)
missing_links = linkplan.deployment_missing_links(models, {})
missing_link_count = sum(len(keys) for keys in missing_links.values())

output.print_md("## Forma deployment preview")
output.print_md("**Link policy:** All existing Revit links are removed before the cloud save. "
                "Deploy then links only the selected models in the same building; cross-building, "
                "unticked, and outside-job links are not preserved.")
for code in codes:
    output.print_md("**Folder{0}:** `{1}`".format(" for " + code if code else "", folders[code]["label"]))
output.print_md("**Region:** {0}".format(config.REGION))
output.print_table([[m["old_name"], m["bldg"] or "-", m["disc"] or "-",
                     m["new_name"] or "BLOCKED (skipped)",
                     str(m["source_link_count"]), str(len(missing_links.get(m["key"], [])))]
                    for m in models],
                   columns=["Current name", "Building", "Discipline", "New cloud name",
                            "Source links removed", "Same-building links to add"])
for w in warnings:
    output.print_md("- **Warning:** " + w)
# One model's problem: that model is skipped, the rest deploy (D86).
blocked = manifest.blocked_models({"models": models})
for m in blocked:
    output.print_md("- **Blocked, skipped:** {0}: {1}".format(m["old_name"], m["error"]))
# A problem for the whole run: nothing is uploaded.
if blocking:
    for b in blocking:
        output.print_md("- **Stops the run:** " + b)
    stop("Fix the problems listed in the output window, then run again. Nothing was uploaded.")
to_deploy = manifest.active_models(models)
if not to_deploy:
    stop("Every model is blocked (see the output window). Fix them, then run again. "
         "Nothing was uploaded.")

placement = None
if missing_link_count:
    placement = forms.CommandSwitchWindow.show(
        [linker.ORIGIN, linker.SHARED],
        message="Deploy will add missing links between models in the same building as Overlay, "
                "on their preferred Link_ worksets (created if missing).\n\nHow should new links "
                "be placed?\n\nOrigin to origin: models from the same template.\n"
                "Shared coordinates: only if the models already share coordinates.",
                title="Firm Tools")
    if not placement:
        script.exit()

summary = "\n".join("{0}: {1} model(s)".format(c or "All",
                                                len([m for m in to_deploy if m["bldg"] == c]))
                    for c in codes)
if blocked:
    summary += ("\n\n{0} blocked model(s) will be skipped (listed in the output window). "
                "Fix them, then use Resume Job to deploy and link them.".format(len(blocked)))
link_summary = "remove existing links and add {0} same-building link(s)".format(
    missing_link_count)
if not forms.alert("Upload {0} models to Forma, then {1}?\n\n{2}\n\nThis can take a while; "
                   "don't use Revit until it finishes.".format(len(to_deploy), link_summary, summary),
                   yes=True, no=True):
    script.exit()

# 6. Run ----------------------------------------------------------------------
job = manifest.new_job(folder, folders, pn, name, year, letters=letters)
job["models"] = models
job["link_placement"] = placement
job["log_path"] = log_path
manifest.save(job, job_path)

output.print_md("**Deployment log:** `{0}`".format(log_path))
log = Log(log_path, echo=output.print_md)
output.print_md("## Running")
try:
    job = runner.run(app, job_path, log)
except runner.RunError as ex:
    stop(str(ex))

output.print_md("## Result")
output.print_table(manifest.summary_rows(job),
                   columns=["Current name", "Model", "Cloud name", "Status", "Note"])
if log.errors:
    forms.alert("Finished with {0} error(s). See the output window and log:\n{1}\n\nFix the "
                "cause, then use Resume Job.".format(log.errors, log_path))
elif all(m["status"] == manifest.RELINKED for m in job["models"]):
    forms.alert("All models are in Forma; source links were removed and same-building links "
                "were added.")
elif all(m["status"] in (manifest.RELINKED, manifest.BLOCKED) for m in job["models"]):
    forms.alert("The other models are in Forma and linked. {0} blocked model(s) were skipped: "
                "fix them (see the Note column), then use Resume Job to deploy and link "
                "them.".format(len(manifest.blocked_models(job))))
else:
    forms.alert("Deployment is incomplete. Review the result table, fix the listed issue, then use "
                "Resume Job.")
