# -*- coding: utf-8 -*-
"""Project Information across the open model and every model linked in it.

A window (like the SP File Editor) shows each Project Information parameter
against every model, with differences and missing ones coloured. Pick values
(type one, use the host's, or another model's), tick the models to write to,
then Write: each linked model is opened, changed, synced or saved and closed;
links are reloaded, then the current host is synced/relinquished (D70). Logic lives in
modelsetup.piplan (pure), projinfo and pirunner (Revit API).
"""
__title__ = "Project\nInfo"
__author__ = "Digital Delivery"

import io
import os
import time

import clr
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")

from System.Windows import MessageBox, MessageBoxButton, MessageBoxResult
from System.Windows.Controls import DataGridLength, DataGridTextColumn, TextBlock
from System.Windows.Data import Binding

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401  (puts formadeploy and modelaudit on the path)
from modelsetup import config, params as shared_params, piplan, pirunner, projinfo
from modelsetup import ui as ms_ui
from modelaudit.csvio import to_text
from modelaudit.ui import open_file
from formadeploy.log import Log

XAML_PATH = os.path.join(os.path.dirname(__file__), "window.xaml")
TITLE = "Project Info"
REPORT = config.PROJECT_INFO_REPORT_FILE
FIXED_COLUMNS = 4  # Parameter, Kind, Status, New value

output = script.get_output()
app = HOST_APP.app
doc = HOST_APP.doc


# ---------------------------------------------------------------------------
# Report and popups
# ---------------------------------------------------------------------------

def _start_report():
    folder = os.path.dirname(REPORT)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    with io.open(REPORT, "w", encoding="utf-8") as f:
        f.write(u"Project Info, {0}\n".format(time.strftime("%Y-%m-%d %H:%M")))


def say(text):
    """One report line: to the output panel and the report file."""
    text = text.replace(u"**", u"")
    print(text)
    try:
        with io.open(REPORT, "a", encoding="utf-8") as f:
            f.write(text + u"\n")
    except Exception:
        pass


def _alert(msg):
    MessageBox.Show(msg, TITLE)


def _confirm(msg):
    return MessageBox.Show(msg, TITLE, MessageBoxButton.YesNo) == MessageBoxResult.Yes


def _short_list(items, most=15):
    text = u"\n".join(u"- " + i for i in items[:most])
    if len(items) > most:
        text += u"\n... and {0} more".format(len(items) - most)
    return text


def _shared_parameter_path(edits, needed_keys):
    wanted = dict((key[5:].lower(), edits[key][u"name"]) for key in needed_keys
                  if key in edits and key.startswith(u"guid:"))
    if not wanted:
        return None
    path = app.SharedParametersFilename
    read_problem = None
    if path and os.path.isfile(path):
        try:
            found = shared_params.load_definitions(app, path)
            if set(wanted).issubset(found):
                return path
        except Exception as ex:
            read_problem = to_text(ex)
    elif path:
        read_problem = u"the file doesn't exist"
    param_list = _short_list([wanted[g] for g in sorted(wanted)])
    if path:
        reason = read_problem or u"it doesn't contain all the required definitions"
        forms.alert(u"The current shared parameter file couldn't be used ({0}). Choose the file "
                    u"that contains these parameters:\n\n{1}".format(reason, param_list))
    else:
        forms.alert(u"No shared parameter file is set in Revit. Choose the file "
                    u"that contains these parameters:\n\n{0}".format(param_list))
    path = forms.pick_file(file_ext="txt", title="Shared parameter file")
    if not path:
        script.exit()
    try:
        found = shared_params.load_definitions(app, path)
    except Exception as ex:
        forms.alert(u"Revit couldn't open the selected shared parameter file:\n{0}\n\n"
                    u"{1}\n\nNo model was changed.".format(path, to_text(ex)),
                    exitscript=True)
    missing = [wanted[g] for g in sorted(wanted) if g not in found]
    if missing:
        forms.alert(u"These edited parameters aren't in that shared parameter file:\n\n{0}"
                    .format(_short_list(missing)), exitscript=True)
    return path


# ---------------------------------------------------------------------------
# Rows the WPF controls bind to
# ---------------------------------------------------------------------------

class ModelEntry(object):
    """A model in the "Write to" list (TemplateListItem shows .name)."""

    def __init__(self, m):
        self.m = m
        self.name = m[u"label"] + (u"  (host)" if m[u"host"] else u"") + \
            (u"  ?" if m.get(u"params") is None else u"")


class GridRow(object):
    """One DataGrid row: fixed columns plus m0, m1 ... for each model's value."""

    def __init__(self, row):
        self.row = row
        self.name = row[u"name"]
        self.kind = row[u"kind"]
        self.status = row[u"status"]
        self.tone = row[u"tone"]
        self.new = row[u"new"] if row[u"new"] is not None else u""
        for i, v in enumerate(row[u"values"]):
            setattr(self, "m{0}".format(i), v)


# ---------------------------------------------------------------------------
# Window
# ---------------------------------------------------------------------------

class ProjectInfoWindow(forms.WPFWindow):

    def __init__(self, host):
        forms.WPFWindow.__init__(self, XAML_PATH)
        self.host = host
        self.models = []      # projinfo.models() + "params" read from each
        self.entries = []     # TemplateListItem per model, same order
        self.skipped = []     # links that couldn't be used
        self.edits = {}       # key -> piplan edit
        self.all_rows = []
        self.result = None    # (chosen models, edits) when Write is confirmed
        self._writing = False

        self.BtnRefresh.Click += lambda s, e: self._load()
        self.BtnExport.Click += self._on_export
        self.ChkOnlyDiff.Checked += lambda s, e: self._refresh_grid()
        self.ChkOnlyDiff.Unchecked += lambda s, e: self._refresh_grid()
        self.TxtSearch.TextChanged += lambda s, e: self._refresh_grid()
        self.BtnAll.Click += lambda s, e: self._tick_all(True)
        self.BtnNone.Click += lambda s, e: self._tick_all(False)
        self.ParamGrid.SelectionChanged += self._on_selection
        self.BtnSet.Click += self._on_set
        self.BtnUseHost.Click += lambda s, e: self._use_model(0)
        self.BtnUseSource.Click += self._on_use_source
        self.BtnClear.Click += self._on_clear
        self.BtnClearAll.Click += self._on_clear_all
        self.BtnWrite.Click += self._on_write
        self.Closing += self._on_closing

        self._load()

    # --- loading ------------------------------------------------------------

    def _status(self, msg):
        self.TxtStatus.Text = msg

    def _load(self):
        ticked = dict((e.item.m[u"label"], e.checked) for e in self.entries)
        try:
            self.models, self.skipped = projinfo.models(app, self.host)
        except Exception as ex:
            _alert(u"Couldn't list the models:\n{0}".format(ex))
            return
        unknown = 0
        for m in self.models:
            m[u"params"] = None
            if m[u"doc"] is None:
                unknown += 1
                continue
            try:
                params = projinfo.read(m[u"doc"])
                m[u"params"] = params if m[u"host"] else \
                    piplan.linked_write_preview(params)
            except Exception:
                unknown += 1
        self.entries = [forms.TemplateListItem(ModelEntry(m),
                                               checked=ticked.get(m[u"label"], True))
                        for m in self.models]
        self.ModelList.ItemsSource = self.entries
        self.CmbSource.ItemsSource = [m[u"label"] for m in self.models]
        self.CmbSource.SelectedIndex = 0
        self.TxtSkipped.Text = (u"Links that can't be used:\n" + u"\n".join(self.skipped)
                                if self.skipped else u"")
        self._build_columns()
        self._refresh_grid()
        self._status(u"{0} model(s): the host and {1} link(s){2}.".format(
            len(self.models), len(self.models) - 1,
            u"; {0} not loaded (values unknown)".format(unknown) if unknown else u""))

    def _build_columns(self):
        cols = self.ParamGrid.Columns
        while cols.Count > FIXED_COLUMNS:
            cols.RemoveAt(cols.Count - 1)
        for i, m in enumerate(self.models):
            col = DataGridTextColumn()
            header = TextBlock()  # a plain string header would eat underscores
            header.Text = m[u"label"] + (u" (host)" if m[u"host"] else u"")
            col.Header = header
            col.Binding = Binding("m{0}".format(i))
            col.Width = DataGridLength(150)
            cols.Add(col)

    def _refresh_grid(self, keep=None):
        keep = set(keep if keep is not None else self._selected_keys())
        self.all_rows = piplan.rows(self.models, self.edits)
        shown = piplan.filter_rows(self.all_rows, bool(self.ChkOnlyDiff.IsChecked),
                                   self.TxtSearch.Text)
        items = [GridRow(r) for r in shown]
        self.ParamGrid.ItemsSource = items
        for it in items:
            if it.row[u"key"] in keep:
                self.ParamGrid.SelectedItems.Add(it)
        self.TxtChanges.Text = (u"{0} change(s) not written yet".format(len(self.edits))
                                if self.edits else u"")
        self._on_selection(None, None)

    # --- selection and changes ----------------------------------------------

    def _selected(self):
        return [it.row for it in self.ParamGrid.SelectedItems]

    def _selected_keys(self):
        try:
            return [r[u"key"] for r in self._selected()]
        except Exception:
            return []

    def _on_selection(self, s, e):
        rows = self._selected()
        if not rows:
            self.TxtSelected.Text = u"Select one or more parameters."
            self.TxtValues.Text = u""
            return
        if len(rows) > 1:
            self.TxtSelected.Text = u"{0} parameters selected.".format(len(rows))
            self.TxtValues.Text = u""
            return
        r = rows[0]
        self.TxtSelected.Text = u"{0} ({1}, {2})".format(r[u"name"], r[u"kind"], r[u"spec"])
        lines = [u"{0}: {1}".format(m[u"label"], v)
                 for m, v in zip(self.models, r[u"values"])]
        if r[u"new"] is not None:
            lines.append(u"")
            lines.append(u"New value: {0}".format(r[u"new"]))
        self.TxtValues.Text = u"\n".join(lines)
        self.TxtNewValue.Text = r[u"new"] if r[u"new"] is not None else (
            r[u"values"][0] if r[u"values"][0] not in (piplan.MISSING_MARK,
                                                      piplan.UNKNOWN_MARK) else u"")

    def _apply(self, value_for):
        """value_for(row) -> value or None (skip). Shows what couldn't be used."""
        rows = self._selected()
        if not rows:
            _alert(u"Select one or more parameters first.")
            return
        problems, keys = [], []
        for r in rows:
            value = value_for(r)
            if value is None:
                problems.append(u"{0}: that model doesn't have it".format(r[u"name"]))
                continue
            edit, problem = piplan.make_edit(r, value)
            if problem:
                problems.append(problem)
                continue
            self.edits[r[u"key"]] = edit
            keys.append(r[u"key"])
        self._refresh_grid(keep=[r[u"key"] for r in rows])
        if problems:
            _alert(u"Not changed:\n" + _short_list(problems))
        self._status(u"{0} parameter(s) changed, {1} left out.".format(len(keys),
                                                                       len(problems)))

    def _on_set(self, s, e):
        value = self.TxtNewValue.Text or u""
        self._apply(lambda r: value)

    def _use_model(self, index):
        def value_for(r):
            v = r[u"values"][index]
            return None if v in (piplan.MISSING_MARK, piplan.UNKNOWN_MARK) else v
        self._apply(value_for)

    def _on_use_source(self, s, e):
        if self.CmbSource.SelectedIndex < 0:
            _alert(u"Pick a model in the list first.")
            return
        self._use_model(self.CmbSource.SelectedIndex)

    def _on_clear(self, s, e):
        for r in self._selected():
            self.edits.pop(r[u"key"], None)
        self._refresh_grid()

    def _on_clear_all(self, s, e):
        if self.edits and _confirm(u"Forget all {0} change(s)?".format(len(self.edits))):
            self.edits = {}
            self._refresh_grid()

    def _tick_all(self, value):
        for e in self.entries:
            e.checked = value

    # --- export, write, close -------------------------------------------------

    def _on_export(self, s, e):
        path = forms.save_file(file_ext="csv", default_name="ProjectInfo")
        if not path:
            return
        if not path.lower().endswith(u".csv"):
            _alert(u"Export only to a .csv file.")
            return
        rows = piplan.csv_rows(self.all_rows, [m[u"label"] for m in self.models])
        try:
            text = u"".join(u",".join(u'"{0}"'.format(u"{0}".format(v).replace(u'"', u'""'))
                                      for v in row) + u"\r\n" for row in rows)
            with io.open(path, "w", encoding="utf-8-sig") as f:
                f.write(text)  # one write: IronPython's utf-8-sig adds a BOM per write()
        except Exception as ex:
            _alert(u"Couldn't write the CSV:\n{0}".format(ex))
            return
        self._status(u"Exported {0} row(s) to {1}".format(len(rows) - 1, path))

    def _on_write(self, s, e):
        if not self.edits:
            _alert(u"Nothing to write yet. Select parameters and set a value first.")
            return
        chosen = [en.item.m for en in self.entries if en.checked]
        if not chosen:
            _alert(u"Tick at least one model to write to.")
            return
        missing_shared = [
            key for key, edit in self.edits.items()
            if edit.get(u"kind") == piplan.SHARED and any(
                en.item.m.get(u"params") is None or
                key not in en.item.m[u"params"] for en in self.entries if en.checked)
        ]
        add_missing = bool(self.ChkAddMissing.IsChecked) and bool(missing_shared)
        lines = piplan.summary(self.models, self.edits, set(m[u"label"] for m in chosen))
        changes = [u"{0} = '{1}'".format(ed[u"name"], ed[u"value"])
                   for ed in sorted(self.edits.values(), key=lambda x: x[u"name"].lower())]
        add_note = (u"Missing edited shared parameters will be added to Project Information "
                    u"using the selected shared parameter file.\n\n" if add_missing else u"")
        msg = (u"Write {0} change(s) to {1} model(s)?\n\n{2}{3}\n\n{4}\n\n"
               u"Models shown as already matching aren't opened; unknown models and models "
               u"that need edits are checked, changed if needed, synced/relinquished or saved, "
               u"and closed. Links are unloaded only as needed (for you only in a workshared "
               u"host), then restored so Revit reloads them. The host is changed last, then "
               u"synced/relinquished if workshared or saved otherwise. "
               u"A workshared host is synced at the end even if it has no edits; this can "
               u"include other pending host changes. Only selected Project Info values that "
               u"differ are written.").format(
            len(self.edits), len(chosen), add_note, _short_list(changes, 10),
            _short_list(lines, 20))
        if not _confirm(msg):
            return
        self.result = (chosen, dict(self.edits), add_missing, missing_shared)
        self._writing = True
        self.Close()

    def _on_closing(self, s, e):
        if self._writing or not self.edits:
            return
        if not _confirm(u"Close without writing {0} change(s)?".format(len(self.edits))):
            e.Cancel = True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if doc is None or doc.IsFamilyDocument:
    forms.alert(u"Open a project model (the host that links the models).", exitscript=True)
if doc.IsLinked:
    forms.alert(u"The active document is a link. Open the host model.", exitscript=True)

window = ProjectInfoWindow(doc)
window.ShowDialog()
if not window.result:
    script.exit()

chosen, edits, add_missing_shared, missing_shared = window.result
shared_parameter_path = (_shared_parameter_path(edits, missing_shared)
                         if add_missing_shared else None)
try:
    _start_report()
except Exception:
    pass
log = Log(path=None, echo=say)
open_unknown = ms_ui.ask_open_unknown(app, [m[u"target"] for m in chosen if not m[u"host"]],
                                      False, say)
say(u"## Project Info: {0} change(s), {1} model(s)".format(len(edits), len(chosen)))
for ed in sorted(edits.values(), key=lambda x: x[u"name"].lower()):
    say(u"- {0} = '{1}'".format(ed[u"name"], ed[u"value"]))

started = time.time()
with forms.ProgressBar(title="Project Info...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"{0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i, n)

    rows = pirunner.run(app, doc, chosen, edits, log, config.PROJECT_INFO_SYNC_COMMENT,
                        progress=progress, cancelled=lambda: pb.cancelled,
                        open_unknown=open_unknown,
                        add_missing_shared=add_missing_shared,
                        shared_parameter_path=shared_parameter_path)

say(u"## Summary")
output.print_table(rows, columns=pirunner.HEADERS)
for r in rows:
    try:
        with io.open(REPORT, "a", encoding="utf-8") as f:
            f.write(u" | ".join(u"{0}".format(c) for c in r) + u"\n")
    except Exception:
        pass
problems = [r for r in rows if r[4] != u"-" or r[5] not in pirunner.SAVED_OK]
message = u"{0} model(s) done, {1} with problems, in {2:.0f} s.".format(
    len(rows), len(problems), time.time() - started)
say(message)
if forms.alert(u"{0}\n\nOpen the full report?".format(message), title=TITLE,
               yes=True, no=True):
    open_file(REPORT)
