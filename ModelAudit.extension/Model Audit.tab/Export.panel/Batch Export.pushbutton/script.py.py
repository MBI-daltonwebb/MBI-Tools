# -*- coding: utf-8 -*-
"""Export sheets to PDF / DWG and models to IFC / NWC across many models, with file
names built from sheet and project parameters. The settings can be saved and loaded.
Read-only: models are opened detached (all worksets, so everything prints) and closed
without saving."""
__title__ = "Batch\nExport"
__author__ = "Digital Delivery"

from pyrevit import HOST_APP, forms, script

from modelaudit import shared  # noqa: F401  (puts formadeploy on the path)
from modelaudit import exporter, exportplan, exportrunner, picker, ui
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


# 1. Settings: new or saved ------------------------------------------------------------
NEW = "Set up an export"
LOAD = "Load saved export settings (.json)"
start = forms.CommandSwitchWindow.show([NEW, LOAD], message="Batch Export:")
if not start:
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
        ALL = "Every sheet"
        sets = exporter.sheet_set_names(doc) if open_model else []
        if sets:
            choice = pick_one([ALL] + sets, "Which sheets? (sheet sets from {0})".format(doc.Title))
            settings["sheet_set"] = u"" if choice == ALL else choice
        else:
            name = forms.ask_for_string(
                prompt="Sheet set name (each model needs one with this name). Leave empty for "
                       "every sheet.", title="Which sheets?", default="")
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
            [ONE, EACH], message="PDF files:") == EACH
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

ok = sum(1 for r in rows if r[4] == u"exported")
output.print_md(u"**{0} file(s) exported; {1} problem(s).**".format(ok, len(rows) - ok))
problems = [r for r in rows if r[4] != u"exported"]
if problems:
    output.print_table(problems[:MAX_ROWS], columns=exportplan.REPORT_HEADERS)
output.print_md(u"Files and `{0}` are in `{1}`.".format(exportrunner.REPORT_FILE,
                                                       settings["out_folder"]))
ui.open_file(settings["out_folder"])
