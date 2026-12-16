# -*- coding: utf-8 -*-
"""Copy the open model and every cloud model it links (links inside links too) into a new
Forma folder with the same names, then repoint the copies' links to each other, so a
translated drawing set lines up with the original (D90).

Step 1 runs in the host model (e.g. the G sheets model) and saves a record.
Step 2 runs with those models closed, makes the copies and relinks them. It's safe to run
step 2 again on the same record: finished models are skipped.
"""
__title__ = "Translation Copy"
__author__ = "Digital Delivery"

import os

from pyrevit import HOST_APP, forms, script

from formadeploy import aps, config, translator, ui
from formadeploy import translateplan as tp
from formadeploy import translatereport
from formadeploy.log import Log, user_downloads_folder

output = script.get_output()
app = HOST_APP.app

STEP1 = "Step 1: read the open model's links and save a record"
STEP2 = "Step 2: make the copies from a saved record"
COLUMNS = ["Model", "Status", "Copy model GUID", "Note"]


def open_file(path):
    """Open with the default app (the browser for .html)."""
    try:
        os.startfile(path)
        return
    except Exception:
        pass
    try:
        from System.Diagnostics import Process, ProcessStartInfo
        info = ProcessStartInfo(path)
        info.UseShellExecute = True
        Process.Start(info)
    except Exception:
        pass


def stop(msg):
    forms.alert(msg, exitscript=True)


def active_doc():
    try:
        uidoc = HOST_APP.uidoc
        return uidoc.Document if uidoc else None
    except Exception:
        return None


def step1():
    doc = active_doc()
    if doc is None or not doc.IsModelInCloud:
        stop("Open the host model (e.g. the G sheets model) from Forma, with its links "
             "loaded, then run step 1.")
    graph = {}
    root = translator.scan_session(app, doc, graph)

    rows, notes, blocking, outside_rows = tp.review(graph, root)
    output.print_md("## Translation copy: models to copy")
    output.print_md("The open model, every model it links, and links loaded inside those.")
    output.print_table(rows, columns=["Model", "Linked into", "Links", "Note"])
    if outside_rows:
        output.print_md("### Not copied: linked only inside other models")
        output.print_md("Links to these are **unloaded** in the copies and listed in the link "
                        "report, so the team can review and reload them.")
        output.print_table(outside_rows, columns=["Model", "Linked into"])
    if notes:
        output.print_md("### Check these")
        for n in notes:
            output.print_md("- " + n)
    if blocking:
        for b in blocking:
            output.print_md("- **Blocked:** " + b)
        stop("Fix the problems listed in the output window, then run step 1 again. "
             "Nothing was saved.")

    keys = tp.copy_set(graph, root)
    picked = ui.pick_checked([graph[k]["name"] for k in keys], True,
                             "Models to copy now (untick to wait: step 2 can copy them later)",
                             "Use ticked models")
    if picked is None:
        script.exit()
    picked = set(picked)
    ticked = [k for k in keys if graph[k]["name"] in picked]
    if root not in ticked:
        stop("The open model itself has to be copied.")
    left = tp.left_out_notes(graph, root, ticked)
    if left:
        output.print_md("### Left out")
        for n in left:
            output.print_md("- " + n)

    url = forms.ask_for_string(
        prompt="Paste the address of the NEW folder in Forma Docs (open the folder and copy the "
               "whole address bar). It must not be the folder the originals are in.",
        title="Translation Copy: target folder")
    if not url:
        script.exit()
    try:
        project_id, folder_urn = aps.parse_acc_url(url)
    except aps.ApsError as ex:
        stop(str(ex))
    label = forms.ask_for_string(default="", prompt="Optional: a name for this set, for the "
                                 "log (e.g. Spanish)", title="Translation Copy") or ""
    if not forms.alert("Save a record to copy {0} model(s) into that folder, names unchanged?\n\n"
                       "Nothing is copied yet.".format(len(ticked)), yes=True, no=True):
        script.exit()

    path = tp.record_path(user_downloads_folder(), graph[root]["name"])
    record = tp.build_record(graph, root, ticked, project_id, folder_urn, config.REGION,
                             label.strip() or folder_urn)
    tp.save(record, path)
    output.print_md("**Record saved:** `{0}`".format(path))
    forms.alert("Record saved in Downloads.\n\nNext: close this model, so none of the listed "
                "models are open or loaded as links (open a blank project if the button needs "
                "one). Then click Translation Copy again and pick step 2.")


def step2():
    path = forms.pick_file(file_ext="json", title="Pick a translation copy record from Downloads",
                           init_dir=user_downloads_folder(), restore_dir=False)
    if not path:
        script.exit()
    try:
        record = tp.load(path)
    except Exception as ex:
        stop("Couldn't read that record:\n{0}".format(ex))
    output.print_md("## Current state")
    output.print_md("**Target folder:** {0}".format(record["target"].get("label")))
    output.print_table(tp.summary_rows(record), columns=COLUMNS)
    left = tp.left_out(record)
    if left:
        picked = ui.pick_checked([m["name"] for m in left], False,
                                 "Left out last time: tick any to copy now (links to them in "
                                 "the earlier copies move to the new copies)", "Continue")
        if picked is None:
            script.exit()
        added, rechecked = tp.include_left_out(
            record, [m["key"] for m in left if m["name"] in set(picked)])
        if added:
            tp.save(record, path)
            output.print_md("**Added:** {0}".format(", ".join(added)))
            if rechecked:
                output.print_md("**Links checked again in:** {0}".format(", ".join(rechecked)))
    done = [m for m in record["models"] if m["status"] == tp.DONE]
    if done and forms.alert(
            "{0} copy(ies) are already done. Check their links again? Links are repointed to "
            "the copies if needed and loaded, unless they were unloaded in the original."
            .format(len(done)), yes=True, no=True):
        tp.relink_again(record)
        tp.save(record, path)
    if tp.is_finished(record):
        stop("Everything in this record is already done.")
    if not forms.alert("Copy {0} model(s) and relink {1} copy(ies)? Links to models outside "
                       "the set are unloaded and listed in a report.\n\nThis can take a while; "
                       "don't use Revit until it finishes. Close other models first: Revit needs "
                       "the memory.".format(
                           len(tp.to_copy(record)),
                           len(tp.to_copy(record)) + len(tp.to_relink(record))),
                       yes=True, no=True):
        script.exit()

    log_path = tp.log_path_for(path)
    output.print_md("**Log:** `{0}`".format(log_path))
    log = Log(log_path, echo=output.print_md)
    output.print_md("## Running")
    try:
        record = translator.run(app, path, log)
    except translator.RunError as ex:
        stop(str(ex))
    output.print_md("## Result")
    output.print_table(tp.summary_rows(record), columns=COLUMNS)
    report_rows = tp.report_rows(record)
    report_path = tp.report_path_for(path)
    html_path = translatereport.html_path_for(path)
    output.print_md("## Links to review ({0})".format(len(report_rows)))
    output.print_md("**Report:** `{0}` (opened in your browser; also `{1}`)".format(
        html_path, report_path))
    if os.path.exists(html_path):
        open_file(html_path)
    if report_rows:
        output.print_table(report_rows, columns=tp.REPORT_COLUMNS)
    if log.errors:
        forms.alert("Finished with {0} error(s). Fix them, then run step 2 again on the same "
                    "record. Log:\n{1}".format(log.errors, log_path))


choice = forms.CommandSwitchWindow.show(
    [STEP1, STEP2],
    message="Copy a model and everything it links into a new Forma folder, names unchanged, "
            "and link the copies to each other.", title="Firm Tools")
if choice == STEP1:
    step1()
elif choice == STEP2:
    step2()
