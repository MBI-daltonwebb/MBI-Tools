# -*- coding: utf-8 -*-
"""Create workshared central models from the team's Revit templates, with standard
worksets, then link them together. Deploy them to Forma afterwards with Deploy Models."""
__title__ = "Create\nModels"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import audit, config, creator, linker, linkplan, naming, ui
from formadeploy.log import Log

output = script.get_output()
app = HOST_APP.app


def stop(msg):
    forms.alert(msg, exitscript=True)


def ask(prompt, default="", title="Create Models"):
    value = forms.ask_for_string(default=default, prompt=prompt, title=title)
    if value is None:
        script.exit()
    return value.strip()


# 1. Templates ----------------------------------------------------------------
tpl_folder = forms.pick_folder(title="Folder with the Revit templates (.rte)")
if not tpl_folder:
    script.exit()
templates = audit.list_templates(tpl_folder)
if not templates:
    stop("No .rte templates in that folder or its subfolders.")


def rel(path):
    return os.path.relpath(path, tpl_folder)


picked = ui.pick_checked([rel(p) for p in templates], True,
                         "Which disciplines does this project need? Untick the rest",
                         "Use ticked templates")
if picked is None:
    script.exit()
picked = set(picked)
templates = [p for p in templates if rel(p) in picked]
if not templates:
    stop("No templates ticked.")

# Discipline for each template: from its file name, else ask.
pairs = []
for p in templates:
    disc = naming.discipline_in(p)
    if disc is None:
        disc = forms.CommandSwitchWindow.show(
            list(config.DISCIPLINES),
            message="Which discipline is this template?\n\n{0}".format(rel(p)))
        if not disc:
            script.exit()
    if disc == "MP":
        mode = forms.CommandSwitchWindow.show(
            ["One combined MP model", "MECH only", "PLUM only",
             "Separate MECH and PLUM models"],
            message="How should the MP template be used?\n\n{0}".format(rel(p)))
        if mode == "One combined MP model":
            pairs.append((p, "MP"))
        elif mode == "MECH only":
            pairs.append((p, "MECH"))
        elif mode == "PLUM only":
            pairs.append((p, "PLUM"))
        elif mode == "Separate MECH and PLUM models":
            pairs.extend([(p, "MECH"), (p, "PLUM")])
        else:
            script.exit()
    elif disc == "ET":
        mode = forms.CommandSwitchWindow.show(
            ["One combined ET model", "Separate ELECT and TELE models"],
            message="How should the ET template be used?\n\n{0}".format(rel(p)))
        if mode == "One combined ET model":
            pairs.append((p, "ET"))
        elif mode == "Separate ELECT and TELE models":
            pairs.extend([(p, "ELECT"), (p, "TELE")])
        else:
            script.exit()
    else:
        pairs.append((p, disc))

# 2. Names and output folder ----------------------------------------------------
year = app.VersionNumber
pn = naming.clean_pn(ask("Project number (6 digits, or ###### if unavailable):",
                         title="New model names"))
name = ask("Project name (spaces allowed, e.g. San Diego):", title="New model names")
errors = naming.validate_parts(pn, name, year)
if errors:
    stop("\n".join(errors))
letters = ui.pick_letters()
if letters is None:
    script.exit()

out_folder = forms.pick_folder(title="Folder to save the new models in")
if not out_folder:
    script.exit()

items, blocking = linkplan.plan_templates(pairs, pn, name, year, out_folder, exists=os.path.exists,
                                          letters=letters)

# 3. Preview --------------------------------------------------------------------
output.print_md("## Create models preview")
output.print_md("**Save to:** `{0}`".format(out_folder))
output.print_table([[rel(it["template"]), it["disc"], it["name"], ", ".join(it["worksets"])]
                    for it in items],
                   columns=["Template", "Discipline", "New model", "Worksets"])
if blocking:
    for b in blocking:
        output.print_md("- **Blocked:** " + b)
    stop("Fix the problems listed in the output window, then run again. Nothing was created.")

placement = None
if len(items) > 1:
    placement = forms.CommandSwitchWindow.show(
        [linker.ORIGIN, linker.SHARED],
        message="After creating them, the models are linked to each other (Overlay, each on "
                "its LINK_ workset).\n\nHow should the links be placed?")
    if not placement:
        script.exit()

if not forms.alert("Create {0} workshared model(s){1}?\n\nThis can take a while; don't use Revit "
                   "until it finishes.".format(len(items), " and link them" if placement else ""),
                   yes=True, no=True):
    script.exit()

# 4. Create -----------------------------------------------------------------------
log = Log(os.path.join(out_folder, config.LOG_FILENAME), echo=output.print_md)
output.print_md("## Creating")
created, rows = [], []
for i, it in enumerate(items, 1):
    log.info("Creating {0} of {1}: {2}".format(i, len(items), it["name"]))
    try:
        creator.create_central(app, it)
        created.append(it)
        rows.append([it["name"], "created", ""])
    except Exception as ex:
        log.error("  {0}: {1}".format(type(ex).__name__, ex))
        rows.append([it["name"], "failed", "{0}: {1}".format(type(ex).__name__, ex)])
output.print_table(rows, columns=["Model", "Status", "Note"])

# 5. Link -------------------------------------------------------------------------
if placement and len(created) > 1:
    output.print_md("## Linking")
    models = [{"id": it["path"], "label": it["name"], "path": it["path"], "workshared": True,
               "disc": it["disc"]} for it in created]
    plan = linkplan.missing_links(models, {})
    link_rows = linker.run(app, models, plan, placement, config.REGION, log,
                           "Create Models: link models")
    output.print_table(link_rows, columns=["Model", "Added", "Already linked", "Note"])

if log.errors:
    forms.alert("Finished with {0} error(s). See the output window and {1}.".format(
        log.errors, config.LOG_FILENAME))
else:
    forms.alert("Created {0} workshared model(s) in:\n{1}\n\nNext: Deploy Models on that folder "
                "to put them in Forma.".format(len(created), out_folder))
