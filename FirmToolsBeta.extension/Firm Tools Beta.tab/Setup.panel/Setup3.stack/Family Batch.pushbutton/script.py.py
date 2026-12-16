# -*- coding: utf-8 -*-
"""Change a folder of families in one go: add shared parameters (and give them a value),
rename, remove, set formulas, set values, purge unused. The rules can be saved and loaded again. Check only first;
output goes to another folder, or the originals are overwritten after a backup."""
__title__ = "Family Batch"
__author__ = "Digital Delivery"

import os
import time

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401  (puts formadeploy and modelaudit on the path)
from modelsetup import famplan, famrunner, params, spfile
from modelaudit import csvio
from formadeploy import upgrade
from formadeploy import ui as fd_ui
from formadeploy.log import Log, user_downloads_folder

output = script.get_output()
app = HOST_APP.app
MAX_ROWS = 500


def stop(msg):
    forms.alert(msg, exitscript=True)


def ask(prompt, title):
    text = forms.ask_for_string(prompt=prompt, title=title)
    if text is None:
        script.exit()
    return text


# 1. Rules: new or saved --------------------------------------------------------------
NEW = "Make new rules"
LOAD = "Load saved rules (.json)"
start = forms.CommandSwitchWindow.show([NEW, LOAD], message="Family Batch rules:",
                                       title="Firm Tools")
if not start:
    script.exit()

if start == LOAD:
    rules_path = forms.pick_file(file_ext="json", title="Family Batch rules")
    if not rules_path:
        script.exit()
    try:
        rules = famplan.load(rules_path)
    except Exception as ex:
        stop(u"Couldn't read the rules:\n{0}".format(ex))
else:
    ADD, RENAME, FORMULA, VALUES, REMOVE, PURGE = (
        "Add shared parameters", "Rename parameters", "Set formulas",
        "Set values (every type)", "Remove parameters",
        "Purge unused (nested families, types, materials...)")
    kinds = fd_ui.pick_checked([ADD, RENAME, FORMULA, VALUES, REMOVE, PURGE], False,
                               "What should change in each family?", "Next")
    if not kinds:
        script.exit()
    rules = famplan.new_rules()

    if ADD in kinds:
        sp_path = forms.pick_file(file_ext="txt", title="Shared parameter file",
                                  init_dir=os.path.dirname(app.SharedParametersFilename or u""))
        if not sp_path:
            script.exit()
        parsed = spfile.read(sp_path)
        file_params = parsed["params"]
        if not file_params:
            stop(u"No parameters could be read from:\n{0}".format(sp_path))
        labels = [spfile.label(p) for p in file_params]
        picked = fd_ui.pick_checked(labels, False, "Parameters to add to every family",
                                    "Add these")
        if not picked:
            script.exit()
        INST, TYPE = "Instance", "Type"
        kind = forms.CommandSwitchWindow.show([INST, TYPE], message="Instance or type parameters?",
                                              title="Firm Tools")
        if not kind:
            script.exit()
        groups = params.parameter_groups()
        group_label = forms.SelectFromList.show([g[1] for g in groups], multiselect=False,
                                                title="Properties group",
                                                button_name="Use this group")
        if not group_label:
            script.exit()
        group_id = [g[0] for g in groups if g[1] == group_label][0]
        rules["sp_file"] = sp_path
        give_values = forms.alert(u"Give the new parameters a value?\n\nYou'll be asked for "
                                  u"each one; leave it empty for none. The value goes in every "
                                  u"type.", yes=True, no=True)
        for l in picked:
            p = file_params[labels.index(l)]
            value = u""
            if give_values:
                value = forms.ask_for_string(
                    prompt=u"Value for {0} (empty = none). Type it as in Revit: text, "
                           u"600 mm, Yes/No, a material name.".format(p["name"]),
                    title="Value for the new parameter") or u""
            rules["add"].append({"guid": p["guid"], "name": p["name"],
                                 "instance": kind == INST, "group_id": group_id,
                                 "group_label": group_label, "value": value.strip()})

    if RENAME in kinds:
        pairs, problems = famplan.parse_pairs(ask(
            u"Old name {0} new name; separate pairs with ;".format(famplan.ARROW),
            "Rename parameters"))
        if problems:
            stop(u"\n".join(problems))
        rules["rename"] = [{"from": a, "to": b} for a, b in pairs]

    if FORMULA in kinds:
        pairs, problems = famplan.parse_pairs(ask(
            u"Parameter {0} formula; separate them with ;  e.g.  Area {0} Width * Depth".format(
                famplan.ARROW), "Set formulas"))
        if problems:
            stop(u"\n".join(problems))
        rules["formulas"] = [{"name": a, "formula": b} for a, b in pairs]

    if VALUES in kinds:
        pairs, problems = famplan.parse_pairs(ask(
            u"Parameter {0} value; separate them with ;  e.g.  Manufacturer {0} Acme; "
            u"Width {0} 600 mm; Has Door {0} Yes".format(famplan.ARROW), "Set values"))
        if problems:
            stop(u"\n".join(problems))
        rules["values"] = [{"name": a, "value": b} for a, b in pairs]

    if REMOVE in kinds:
        rules["remove"] = famplan.parse_names(ask(
            u"Parameter names to remove; separate them with ;", "Remove parameters"))

    rules["purge"] = PURGE in kinds

problems = famplan.validate(rules)
if problems:
    stop(u"These rules can't be used:\n\n" + u"\n".join(problems))
summary = u"\n".join(u"- " + l for l in famplan.summary_lines(rules))
if start == NEW and forms.alert(u"The rules:\n{0}\n\nSave them to use again?".format(summary),
                                yes=True, no=True):
    save_path = forms.save_file(file_ext="json", default_name="family_batch_rules")
    if save_path:
        famplan.save(save_path, rules)

# 2. Which families? -------------------------------------------------------------------
folder = forms.pick_folder(title="Folder of families (.rfa)")
if not folder:
    script.exit()
SUB = "Include subfolders"
sub = forms.CommandSwitchWindow.show([SUB, "This folder only"],
                                     message="Families in subfolders too?", title="Firm Tools")
if not sub:
    script.exit()
files = upgrade.find_files(folder, (".rfa",), subfolders=(sub == SUB))
if not files:
    stop(u"No families (.rfa) in:\n{0}".format(folder))
labels = [os.path.relpath(f, folder) for f in files]
picked = fd_ui.pick_checked(labels, True, u"Families ({0} found)".format(len(files)),
                            "Change these")
if not picked:
    script.exit()
files = [files[labels.index(l)] for l in picked]

# 3. Where do the results go? ----------------------------------------------------------
stamp = time.strftime("%Y%m%d_%H%M%S")
COPIES = "Save them in another folder (subfolders kept; originals untouched)"
OVERWRITE = "Overwrite the originals (each is copied to a _backup folder first)"
where = forms.CommandSwitchWindow.show([COPIES, OVERWRITE], message="Where do the results go?",
                                       title="Firm Tools")
if not where:
    script.exit()
out_root = backup_root = None
if where == COPIES:
    out_root = forms.pick_folder(title="Folder for the changed families")
    if not out_root:
        script.exit()
    if upgrade.is_within(out_root, folder) or upgrade.is_within(folder, out_root):
        stop(u"Pick an output folder outside the families folder (and not above it).")
else:
    backup_root = os.path.join(folder, u"_backup_family_batch_{0}".format(stamp))

CHECK = "Check only (open each family, report, change nothing)"
APPLY = "Make the changes"
mode = forms.CommandSwitchWindow.show([CHECK, APPLY], message="Check first, or make the changes?",
                                      title="Firm Tools")
if not mode:
    script.exit()
check_only = mode == CHECK
if not check_only:
    question = (u"Change {0} famil(ies)?\n\n{1}\n\n{2}\n\nFamilies saved in another Revit version "
                u"are skipped.").format(
        len(files), summary,
        u"Saved into:\n{0}".format(out_root) if out_root else
        u"Each original is copied to:\n{0}\nbefore it's overwritten.".format(backup_root))
    if not forms.alert(question, yes=True, no=True):
        script.exit()

# 4. Run --------------------------------------------------------------------------------
output.print_md(u"## Family Batch: {0}".format(u"check only" if check_only else u"changes"))
output.print_md(summary)
log = Log(path=os.path.join(user_downloads_folder(),
                            u"family_batch_{0}_log.txt".format(stamp)), echo=None)
with forms.ProgressBar(title="Families...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"{0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    rows = famrunner.run(app, files, rules, folder, out_root, backup_root, check_only, log,
                         progress=progress, cancelled=lambda: pb.cancelled)

report = os.path.join(user_downloads_folder(), u"family_batch_{0}.csv".format(stamp))
csvio.write_csv(report, famplan.REPORT_HEADERS, rows)
failed = [r for r in rows if r[4].startswith(u"failed") or r[4].startswith(u"skipped")]
output.print_md(u"**{0} famil(ies); {1} row(s) failed or skipped.**".format(
    len(files), len(failed)))
output.print_table(rows[:MAX_ROWS], columns=famplan.REPORT_HEADERS)
if len(rows) > MAX_ROWS:
    output.print_md(u"Showing the first {0} rows; all {1} are in the report.".format(
        MAX_ROWS, len(rows)))
output.print_md(u"Report: `{0}`. Log: `{1}`.".format(report, log.path))
