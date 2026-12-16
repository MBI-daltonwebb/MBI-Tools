# -*- coding: utf-8 -*-
"""Export sheets to PDF / DWG and models to IFC / NWC across many models, with file
names built from sheet and project parameters. The settings can be saved and loaded.
Read-only: models are opened detached (all worksets, so everything prints) and closed
without saving. Runs now in this Revit, or is scheduled overnight in its own Revit via
`pyrevit run` and Windows Task Scheduler (D83)."""
__title__ = "Batch\nExport"
__author__ = "Digital Delivery"

from pyrevit import HOST_APP, forms, script

from modelaudit import shared  # noqa: F401  (puts formadeploy on the path)
from modelaudit import exporter, exportjob, exportplan, exportrunner, exportschedule, picker, ui
from formadeploy import ui as fd_ui
from formadeploy.log import Log

output = script.get_output()
app = HOST_APP.app
uiapp = HOST_APP.uiapp
doc = HOST_APP.doc
MAX_ROWS = 500


def stop(msg):
    forms.alert(msg, exitscript=True)


def pick_one(options, title, button="Use this"):
    picked = forms.SelectFromList.show(options, multiselect=False, title=title,
                                       button_name=button)
    if not picked:
        script.exit()
    return picked


def manage_jobs():
    """See this PC's scheduled exports; run one now, open its folder, or remove it."""
    jobs = exportschedule.list_jobs()
    if not jobs:
        stop(u"No scheduled exports on this PC yet.\n\nSet one up: Batch Export, pick the "
             u"models, then 'Schedule it'.")
    labels = ui.unique_labels([u"{0}  |  {1}  |  next: {2}  |  last: {3}".format(
        j["job"]["name"], exportjob.schedule_text(j["job"].get("schedule")),
        j["next_run"] or u"no task", exportjob.status_line(j["status"])) for j in jobs])
    j = jobs[labels.index(pick_one(labels, "Scheduled exports on this PC", "Pick"))]
    job = j["job"]
    output.print_md(u"## Scheduled export: {0}".format(job["name"]))
    output.print_md(u"\n".join(u"- " + l for l in exportjob.summary_lines(job)))
    output.print_md(u"- Task Scheduler: next run {0}, {1}".format(j["next_run"] or u"(no task)",
                                                                  j["task_status"] or u"-"))
    output.print_md(u"- Last run: {0}".format(exportjob.status_line(j["status"])))
    output.print_md(u"- Folder: `{0}`".format(j["folder"]))
    RUN = "Run it now (a second Revit starts and closes when done)"
    FOLDER = "Open its folder (log, settings, task)"
    REMOVE = "Remove it (the task and its folder; exported files stay)"
    action = forms.CommandSwitchWindow.show([RUN, FOLDER, REMOVE], message=job["name"],
                                            title="Firm Tools")
    if action == RUN:
        try:
            exportschedule.run_now(job["name"])
        except Exception as ex:
            stop(u"Couldn't start it:\n{0}".format(ex))
        forms.alert(u"Started. A second Revit opens, exports and closes; leave it alone.\n\n"
                    u"Run this button again ('Scheduled exports') to see how it went.")
    elif action == FOLDER:
        ui.open_file(j["folder"])
    elif action == REMOVE:
        if forms.alert(u"Remove '{0}'? Its task and folder are deleted; files it exported "
                       u"stay where they are.".format(job["name"]), yes=True, no=True):
            exportschedule.remove(job["name"], j["folder"])
            output.print_md(u"Removed.")


def schedule_job(settings, targets):
    """Save the export as an overnight job and register its task."""
    first = exportplan.model_file_name(targets[0]["label"]) if targets else u"Export"
    name = forms.ask_for_string(prompt="Name for this scheduled export (its task and folder):",
                                title="Schedule Batch Export",
                                default=u"{0}{1}".format(first, u" +{0}".format(len(targets) - 1)
                                                         if len(targets) > 1 else u""))
    if not name or not exportjob.clean_name(name):
        script.exit()
    ONCE, DAILY, WEEKLY = "Once (the next time it's this time)", "Every night", "Every week"
    kind = forms.CommandSwitchWindow.show([ONCE, DAILY, WEEKLY], message="How often?",
                                          title="Firm Tools")
    if not kind:
        script.exit()
    sched = exportjob.new_schedule({ONCE: exportjob.ONCE, DAILY: exportjob.DAILY,
                                    WEEKLY: exportjob.WEEKLY}[kind])
    if sched["kind"] == exportjob.WEEKLY:
        sched["day"] = pick_one(list(exportjob.DAYS), "Which day?")
    time_text = forms.ask_for_string(prompt="Start time, 24-hour clock (e.g. 22:00 or 02:30):",
                                     title="Start time", default=exportjob.DEFAULT_TIME)
    if time_text is None:
        script.exit()
    hm = exportjob.parse_time(time_text)
    if hm is None:
        stop(u"'{0}' isn't a time like 22:00.".format(time_text))
    sched["time"] = u"{0:02d}:{1:02d}".format(*hm)
    job = exportjob.new_job(name, settings, targets, app.VersionNumber, sched)
    problems = exportjob.validate(job)
    if problems:
        stop(u"This job can't be scheduled:\n\n" + u"\n".join(problems))
    if any(j["job"]["name"].lower() == job["name"].lower() for j in exportschedule.list_jobs()):
        if not forms.alert(u"There's already a scheduled export named '{0}'. Replace it?".format(
                job["name"]), yes=True, no=True):
            script.exit()
    question = (u"Schedule this?\n\n{0}\n\nAt that time Revit {1} starts by itself (pyRevit's "
                u"'pyrevit run'), opens each model, exports and closes. For it to run:\n"
                u"- leave the PC on and stay signed in to Windows (locked is fine);\n"
                u"- Forma models need you signed in to Autodesk in Revit.\n"
                u"Models are opened from their saved files, so unsaved or unsynced changes "
                u"aren't exported.").format(
        u"\n".join(u"- " + l for l in exportjob.summary_lines(job)), job["revit"])
    if not forms.alert(question, yes=True, no=True):
        script.exit()
    try:
        folder, task, cli = exportschedule.schedule(job)
    except Exception as ex:
        stop(u"Couldn't schedule it:\n{0}".format(ex))
    next_run, _ = exportschedule.task_info(job["name"])
    output.print_md(u"## Batch Export scheduled: {0}".format(job["name"]))
    output.print_md(u"\n".join(u"- " + l for l in exportjob.summary_lines(job)))
    output.print_md(u"- Next run: **{0}**".format(next_run or u"(see Task Scheduler)"))
    output.print_md(u"- Task: `{0}` (Windows Task Scheduler)".format(task))
    output.print_md(u"- Job folder: `{0}`".format(folder))
    if not cli:
        output.print_md(u"**pyrevit.exe wasn't found**, so the job relies on `pyrevit` being on "
                        u"PATH. If the first run does nothing, check `{0}` in the job "
                        u"folder.".format(exportjob.CLI_LOG_FILE))
    output.print_md(u"See it, run it now or remove it: Batch Export > **Scheduled exports**.")
    if forms.alert(u"Scheduled. Next run: {0}\n\nRun it once now to check it works? A second "
                   u"Revit opens, exports and closes.".format(next_run or u"see Task Scheduler"),
                   yes=True, no=True):
        try:
            exportschedule.run_now(job["name"])
            output.print_md(u"Started a test run now.")
        except Exception as ex:
            output.print_md(u"Couldn't start a test run: {0}".format(ex))


# 1. Settings: new or saved ------------------------------------------------------------
NEW = "Set up an export"
LOAD = "Load saved export settings (.json)"
JOBS = "Scheduled exports (see, run now, remove)"
start = forms.CommandSwitchWindow.show([NEW, LOAD, JOBS], message="Batch Export:",
                                       title="Firm Tools")
if not start:
    script.exit()
if start == JOBS:
    manage_jobs()
    script.exit()

if start == LOAD:
    path = forms.pick_file(file_ext="json", title="Batch Export settings")
    if not path:
        script.exit()
    try:
        settings = exportplan.load(path)
    except Exception as ex:
        stop(u"Couldn't read the settings:\n{0}".format(ex))
else:
    settings = exportplan.new_settings()
    formats = fd_ui.pick_checked(list(exportplan.FORMATS),
                                 [f == exportplan.PDF for f in exportplan.FORMATS],
                                 "What to export? (PDF/DWG: sheets; IFC/NWC: the model)", "Next")
    if not formats:
        script.exit()
    settings["formats"] = formats
    open_model = doc is not None and not doc.IsFamilyDocument
    if any(f in exportplan.SHEET_FORMATS for f in formats):
        ALL = "Every sheet in each model"
        sets = exporter.sheet_set_names(doc) if open_model else []
        if sets:
            choice = pick_one([ALL] + sets, "Which sheet set?")
            settings["sheet_set"] = u"" if choice == ALL else choice
        else:
            found = ("The open model has no sheet sets." if open_model
                     else "No model is open to list sheet sets from.")
            name = forms.ask_for_string(
                prompt=found + " Type a sheet set name; each model exports its set with that "
                       "name. Leave blank to export every sheet.",
                title="Which sheet set?", default="")
            if name is None:
                script.exit()
            settings["sheet_set"] = name.strip()
        pattern = forms.ask_for_string(
            prompt="File names: sheet or Project Information parameters in braces, plus "
                   "{Model} and {Date}.", title="File names",
            default=exportplan.DEFAULT_PATTERN)
        if not pattern:
            script.exit()
        settings["pattern"] = pattern
    if exportplan.PDF in formats:
        ONE, EACH = "One PDF per sheet", "One combined PDF per model"
        settings["combine_pdf"] = forms.CommandSwitchWindow.show(
            [ONE, EACH], message="PDF files:", title="Firm Tools") == EACH
        DEFAULT = "Revit's default PDF settings"
        setups = exporter.pdf_setup_names(doc) if open_model else []
        if setups:
            choice = pick_one([DEFAULT] + setups, "PDF export setup")
            settings["pdf_setup"] = u"" if choice == DEFAULT else choice
    if exportplan.DWG in formats:
        DEFAULT = "Revit's default DWG settings"
        setups = exporter.dwg_setup_names(doc) if open_model else []
        if setups:
            choice = pick_one([DEFAULT] + setups, "DWG export setup")
            settings["dwg_setup"] = u"" if choice == DEFAULT else choice
    out = forms.pick_folder(title="Where should the exported files go?")
    if not out:
        script.exit()
    settings["out_folder"] = out
    settings["subfolder_per_model"] = forms.alert(
        "Put each model's files in a folder named after the model?", yes=True, no=True)

problems = exportplan.validate(settings)
if problems:
    stop(u"These settings can't be used:\n\n" + u"\n".join(problems))
summary = u"\n".join(u"- " + l for l in exportplan.summary_lines(settings))
if start == NEW and forms.alert(u"{0}\n\nSave these settings to use again?".format(summary),
                                yes=True, no=True):
    save_path = forms.save_file(file_ext="json", default_name="batch_export_settings")
    if save_path:
        exportplan.save(save_path, settings)

# 2. Which models? ------------------------------------------------------------------------
source, targets = picker.choose_targets(doc, output, "Which models do you want to export?",
                                        "export", "Export these", model_kinds=(True, False))
NOW = "Export now, in this Revit"
LATER = "Schedule it (overnight, in its own Revit)"
when = forms.CommandSwitchWindow.show([NOW, LATER], message="When?", title="Firm Tools")
if not when:
    script.exit()
if when == LATER:
    schedule_job(settings, targets)
    script.exit()
if not forms.alert(u"Export {0} model(s)?\n\n{1}\n\nEach is opened (workshared models detached, "
                   u"all worksets open), exported and closed without saving. A model that's "
                   u"already open is exported as it is.".format(len(targets), summary),
                   yes=True, no=True):
    script.exit()

# 3. Run --------------------------------------------------------------------------------
output.print_md("## Batch Export")
output.print_md(summary)
log = Log(path=None, echo=output.print_md)
with forms.ProgressBar(title="Exporting...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"Exporting {0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    rows = exportrunner.run(app, uiapp, targets, settings, log, progress=progress,
                            cancelled=lambda: pb.cancelled)

problems = [r for r in rows if r[4] != u"exported"]
if problems:
    output.print_table(problems[:MAX_ROWS], columns=exportplan.REPORT_HEADERS)
output.print_md(u"Files and `{0}` are in `{1}`.".format(exportrunner.REPORT_FILE,
                                                       settings["out_folder"]))
ui.open_file(settings["out_folder"])
