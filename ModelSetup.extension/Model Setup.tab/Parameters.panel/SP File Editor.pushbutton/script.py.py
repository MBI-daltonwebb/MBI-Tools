# -*- coding: utf-8 -*-
"""Shared Parameter File Editor — WPF window.

Library tab:  open, edit, create, delete, save Revit shared parameter files.
Validate tab: duplicate GUIDs/names, missing groups, blank data types.
Compare tab:  diff two shared parameter files.
Model tab:    compare the open file against the active Revit model (greyed when
              no project model is open).
"""
__title__ = "SP File\nEditor"
__author__ = "Digital Delivery"

import io
import os
import sys
import uuid

import clr
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")

from System.Windows import MessageBox, MessageBoxButton, MessageBoxResult

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401
from modelsetup import spfile, spwrite, spcompare, spaudit

app = HOST_APP.app

try:
    doc = HOST_APP.doc
    _HAS_DOC = doc is not None and not doc.IsFamilyDocument
except Exception:
    doc = None
    _HAS_DOC = False

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _pick_txt(title="Shared parameter file"):
    return forms.pick_file(file_ext="txt", title=title)


def _save_txt(title="Save shared parameter file"):
    return forms.save_file(file_ext="txt", default_name="SharedParameters")


def _save_csv(title="Export as CSV"):
    return forms.save_file(file_ext="csv", default_name="SharedParameters")


def _alert(msg, title="SP File Editor"):
    MessageBox.Show(msg, title)


def _confirm(msg, title="SP File Editor"):
    r = MessageBox.Show(msg, title, MessageBoxButton.YesNo)
    return r == MessageBoxResult.Yes


def _datatype_label(dt):
    return spfile.datatype_label(dt or u"")


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

class DotDict(object):
    """Wraps a plain dict as an object with attributes so WPF binding works.
    Use for DataGrid rows that come from plain dicts.
    """
    def __init__(self, d):
        for k, v in d.items():
            setattr(self, str(k), u"{0}".format(v) if v is not None else u"")

    def get(self, key, default=u""):
        return getattr(self, str(key), default)

class GroupItem(object):
    """Wraps one group for the GroupList ListBox."""
    ALL_LABEL = u"(All groups)"

    def __init__(self, name=None, all_=False):
        self._name = name or u""
        self._all = all_

    @property
    def Label(self):
        if self._all:
            return self.ALL_LABEL
        return u"{0}".format(self._name)

    @property
    def name(self):
        return u"" if self._all else self._name

    @property
    def is_all(self):
        return self._all


class ParamRow(object):
    """One row in the ParamGrid DataGrid."""
    def __init__(self, param):
        self._p = param

    def __getitem__(self, key):
        return self._p.get(key)

    @property
    def name(self):
        return self._p.get(u"name") or u""

    @property
    def TypeLabel(self):
        return _datatype_label(self._p.get(u"datatype"))

    @property
    def group(self):
        return self._p.get(u"group") or u""

    @property
    def visible(self):
        return bool(self._p.get(u"visible", True))

    @property
    def description(self):
        return self._p.get(u"description") or u""

    @property
    def guid(self):
        return self._p.get(u"guid") or u""

    @property
    def raw(self):
        return self._p


# ---------------------------------------------------------------------------
# Window
# ---------------------------------------------------------------------------

XAML_PATH = os.path.join(os.path.dirname(__file__), "window.xaml")


class SPEditorWindow(forms.WPFWindow):
    def __init__(self):
        forms.WPFWindow.__init__(self, XAML_PATH)

        self._path = None      # currently open file path
        self._dirty = False    # unsaved changes
        self._data = None      # {"groups": {}, "params": []}
        self._search = u""

        self._setup_events()
        self._refresh_all()
        self._update_model_tab_state()

    # -----------------------------------------------------------------------
    # Event wiring
    # -----------------------------------------------------------------------

    def _setup_events(self):
        self.BtnNew.Click    += self._on_new
        self.BtnOpen.Click   += self._on_open
        self.BtnSave.Click   += self._on_save
        self.BtnSaveAs.Click += self._on_save_as
        self.BtnExport.Click += self._on_export_csv

        self.BtnAddGroup.Click    += self._on_add_group
        self.BtnDeleteGroup.Click += self._on_delete_group
        self.GroupList.SelectionChanged += self._on_group_changed

        self.BtnAddParam.Click    += self._on_add_param
        self.BtnDeleteParam.Click += self._on_delete_param
        self.ParamGrid.SelectionChanged += self._on_param_selected

        self.TxtSearch.TextChanged += self._on_search_changed
        self.TxtSearch.GotFocus    += lambda s, e: (
            setattr(s, "Text", u"") if s.Text == s.Tag else None)
        self.TxtSearch.LostFocus   += lambda s, e: (
            setattr(s, "Text", s.Tag) if not s.Text else None)

        self.BtnApplyProps.Click += self._on_apply_props
        self.BtnNewGuid.Click    += self._on_new_guid

        self.BtnRevalidate.Click += self._on_validate

        self.BtnPickA.Click      += self._on_pick_a
        self.BtnPickB.Click      += self._on_pick_b
        self.BtnUseOpen.Click    += self._on_use_open_as_b
        self.BtnRunCompare.Click += self._on_run_compare
        self.BtnExportCompare.Click += self._on_export_compare

        self.BtnRefreshModel.Click += self._on_refresh_model

        self.Tabs.SelectionChanged += self._on_tab_changed

    # -----------------------------------------------------------------------
    # File state
    # -----------------------------------------------------------------------

    def _set_dirty(self, dirty=True):
        self._dirty = dirty
        self.TxtDirty.Visibility = _visible() if dirty else _collapsed()

    def _set_path(self, path):
        self._path = path
        self.TxtFilePath.Text = path or u"Unsaved new file"
        self.TxtFilePath.Foreground = _gray() if not path else _black()

    def _status(self, msg):
        self.TxtStatus.Text = msg

    # -----------------------------------------------------------------------
    # Load / save
    # -----------------------------------------------------------------------

    def _load_file(self, path):
        try:
            data = spfile.read(path)
        except Exception as ex:
            _alert(u"Couldn't read the file:\n{0}".format(ex))
            return
        self._data = data
        self._set_path(path)
        self._set_dirty(False)
        self._refresh_all()
        self._run_validate()
        self._status(u"Opened: {0} groups, {1} parameters.".format(
            len(data[u"groups"]), len(data[u"params"])))
        if data.get(u"problems"):
            self._status(self.TxtStatus.Text +
                         u"  Warning: {0} problem(s) — see Validate tab.".format(
                             len(data[u"problems"])))

    def _save_to(self, path):
        try:
            spwrite.write(path, self._data)
            self._set_path(path)
            self._set_dirty(False)
            self._status(u"Saved: {0}".format(path))
        except Exception as ex:
            _alert(u"Save failed:\n{0}".format(ex))

    def _ask_discard(self):
        if self._dirty:
            return _confirm(u"You have unsaved changes. Discard them?")
        return True

    # -----------------------------------------------------------------------
    # Toolbar handlers
    # -----------------------------------------------------------------------

    def _on_new(self, s, e):
        if not self._ask_discard():
            return
        self._data = {u"groups": {}, u"params": []}
        self._set_path(None)
        self._set_dirty(False)
        self._refresh_all()
        self._status(u"New file.")

    def _on_open(self, s, e):
        if not self._ask_discard():
            return
        path = _pick_txt()
        if path:
            self._load_file(path)

    def _on_save(self, s, e):
        if self._data is None:
            return
        if not self._path:
            self._on_save_as(s, e)
            return
        self._save_to(self._path)

    def _on_save_as(self, s, e):
        if self._data is None:
            return
        path = _save_txt()
        if path:
            self._save_to(path)

    def _on_export_csv(self, s, e):
        if self._data is None:
            _alert(u"Open a shared parameter file first.")
            return
        path = _save_csv()
        if not path:
            return
        try:
            _write_params_csv(path, self._data[u"params"])
            self._status(u"Exported: {0}".format(path))
        except Exception as ex:
            _alert(u"Export failed:\n{0}".format(ex))

    # -----------------------------------------------------------------------
    # Library tab — groups
    # -----------------------------------------------------------------------

    def _refresh_groups(self):
        self.GroupList.Items.Clear()
        all_item = GroupItem(all_=True)
        self.GroupList.Items.Add(all_item)
        for gid, gname in sorted(self._data[u"groups"].items(),
                                  key=lambda kv: kv[1].lower()):
            count = sum(1 for p in self._data[u"params"] if p.get(u"group") == gname)
            item = GroupItem(gname)
            item._display = u"{0} ({1})".format(gname, count)
            self.GroupList.Items.Add(item)
        self.GroupList.SelectedIndex = 0

    def _selected_group(self):
        item = self.GroupList.SelectedItem
        if item is None or item.is_all:
            return None
        return item.name

    def _on_group_changed(self, s, e):
        self._refresh_params()

    def _on_add_group(self, s, e):
        if self._data is None:
            return
        name = forms.ask_for_string(prompt=u"Group name:", title=u"Add Group")
        if not name:
            return
        name = name.strip()
        if not name:
            return
        existing_names = set(self._data[u"groups"].values())
        if name in existing_names:
            _alert(u"A group named '{0}' already exists.".format(name))
            return
        ids = [int(k) for k in self._data[u"groups"].keys()
               if k.isdigit()] or [0]
        new_id = str(max(ids) + 1)
        self._data[u"groups"][new_id] = name
        self._set_dirty()
        self._refresh_groups()
        self._status(u"Group added: {0}".format(name))

    def _on_delete_group(self, s, e):
        if self._data is None:
            return
        gname = self._selected_group()
        if not gname:
            _alert(u"Select a group first (not 'All groups').")
            return
        members = [p for p in self._data[u"params"] if p.get(u"group") == gname]
        msg = u"Delete group '{0}'?".format(gname)
        if members:
            msg += u"\n\n{0} parameter(s) will lose their group assignment.".format(len(members))
        if not _confirm(msg):
            return
        self._data[u"groups"] = {k: v for k, v in self._data[u"groups"].items()
                                  if v != gname}
        for p in members:
            p[u"group"] = u""
        self._set_dirty()
        self._refresh_groups()
        self._refresh_params()
        self._status(u"Group deleted: {0}".format(gname))

    # -----------------------------------------------------------------------
    # Library tab — parameters
    # -----------------------------------------------------------------------

    def _visible_params(self):
        gname = self._selected_group()
        params = self._data[u"params"] if self._data else []
        if gname:
            params = [p for p in params if p.get(u"group") == gname]
        if self._search:
            q = self._search.lower()
            params = [p for p in params
                      if q in (p.get(u"name") or u"").lower()
                      or q in (p.get(u"description") or u"").lower()]
        return params

    def _refresh_params(self):
        self.ParamGrid.ItemsSource = None
        self.ParamGrid.ItemsSource = [ParamRow(p) for p in self._visible_params()]
        self._clear_props()

    def _refresh_all(self):
        if self._data is None:
            self._data = {u"groups": {}, u"params": []}
        self._refresh_groups()
        self._refresh_params()

    def _on_search_changed(self, s, e):
        txt = self.TxtSearch.Text
        self._search = u"" if txt == self.TxtSearch.Tag else txt
        self._refresh_params()

    def _on_add_param(self, s, e):
        if self._data is None:
            return
        name = forms.ask_for_string(prompt=u"Parameter name:", title=u"Add Parameter")
        if not name:
            return
        name = name.strip()
        if not name:
            return
        new_guid = str(uuid.uuid4()).lower()
        gname = self._selected_group() or u""
        self._data[u"params"].append({
            u"guid": new_guid,
            u"name": name,
            u"datatype": u"TEXT",
            u"group": gname,
            u"description": u"",
            u"visible": True,
        })
        self._set_dirty()
        self._refresh_all()
        self._status(u"Parameter added: {0}".format(name))

    def _on_delete_param(self, s, e):
        selected = list(self.ParamGrid.SelectedItems)
        if not selected:
            return
        names = u", ".join(r.name for r in selected[:5])
        if len(selected) > 5:
            names += u", … ({0} total)".format(len(selected))
        if not _confirm(
                u"Delete {0} parameter(s)?\n\n{1}\n\n"
                u"This cannot be undone. Parameters already bound in Revit models "
                u"are unaffected by removing them from the library file.".format(
                    len(selected), names)):
            return
        to_remove = set(id(r.raw) for r in selected)
        self._data[u"params"] = [p for p in self._data[u"params"]
                                  if id(p) not in to_remove]
        self._set_dirty()
        self._refresh_all()
        self._status(u"{0} parameter(s) deleted.".format(len(selected)))

    # -----------------------------------------------------------------------
    # Property editor
    # -----------------------------------------------------------------------

    def _clear_props(self):
        self.PropPanel.IsEnabled = False
        self.PropName.IsReadOnly = False
        self.PropDatatype.IsReadOnly = False
        self.PropDescription.IsReadOnly = False
        self.PropVisible.IsEnabled = True
        self.PropName.Text = u""
        self.PropGuid.Text = u""
        self.PropDatatype.Text = u""
        self.PropDescription.Text = u""
        self.PropVisible.IsChecked = True
        self.PropGroup.Text = u""
        self.TxtMultiSelect.Visibility = _collapsed()
        self.TxtGuidWarning.Visibility = _collapsed()

    def _populate_group_combo(self):
        """Rebuild the Group combo items, then return the sorted name list."""
        self.PropGroup.Items.Clear()
        names = sorted(set(self._data[u"groups"].values()))
        for gname in names:
            self.PropGroup.Items.Add(gname)
        return names

    def _fill_props(self, param):
        self.PropPanel.IsEnabled = True
        self.TxtMultiSelect.Visibility = _collapsed()
        self.PropName.IsReadOnly = False
        self.PropDatatype.IsReadOnly = False
        self.PropDescription.IsReadOnly = False
        self.PropName.Text = param.get(u"name") or u""
        self.PropGuid.Text = param.get(u"guid") or u""
        self.PropDatatype.Text = param.get(u"datatype") or u""
        self.PropDescription.Text = param.get(u"description") or u""
        self.PropVisible.IsEnabled = True
        self.PropVisible.IsChecked = bool(param.get(u"visible", True))
        # Populate combo FIRST, then set Text so it isn't wiped by Items.Clear()
        self._populate_group_combo()
        self.PropGroup.Text = param.get(u"group") or u""
        self.TxtGuidWarning.Visibility = _collapsed()

    def _fill_props_multi(self, selected):
        """Multi-select: only Group and Visible are editable; applied to all."""
        self.PropPanel.IsEnabled = True
        self.TxtMultiSelect.Visibility = _visible()
        self.TxtMultiSelect.Text = (
            u"{0} parameters selected.\nGroup and Visible apply to all.".format(len(selected)))
        self.PropName.IsReadOnly = True
        self.PropDatatype.IsReadOnly = True
        self.PropDescription.IsReadOnly = True
        self.PropName.Text = u""
        self.PropGuid.Text = u""
        self.PropDatatype.Text = u""
        self.PropDescription.Text = u""
        # Common group if all selected share one, else blank
        groups = set(r.raw.get(u"group") or u"" for r in selected)
        self._populate_group_combo()
        self.PropGroup.Text = list(groups)[0] if len(groups) == 1 else u""
        # Common visible if unanimous, else indeterminate
        visibles = set(bool(r.raw.get(u"visible", True)) for r in selected)
        self.PropVisible.IsEnabled = True
        self.PropVisible.IsChecked = list(visibles)[0] if len(visibles) == 1 else None
        self.TxtGuidWarning.Visibility = _collapsed()
        self._status(u"{0} parameters selected.".format(len(selected)))

    def _on_param_selected(self, s, e):
        selected = list(self.ParamGrid.SelectedItems)
        if len(selected) == 0:
            self._clear_props()
        elif len(selected) == 1:
            self._fill_props(selected[0].raw)
        else:
            self._fill_props_multi(selected)

    def _on_apply_props(self, s, e):
        selected = list(self.ParamGrid.SelectedItems)
        if not selected:
            return
        new_group = self.PropGroup.Text.strip()
        new_visible = self.PropVisible.IsChecked  # may be None (indeterminate)
        if len(selected) == 1:
            p = selected[0].raw
            p[u"name"] = self.PropName.Text.strip()
            p[u"datatype"] = self.PropDatatype.Text.strip() or u"TEXT"
            p[u"description"] = self.PropDescription.Text.strip()
            p[u"group"] = new_group
            if new_visible is not None:
                p[u"visible"] = bool(new_visible)
            self._set_dirty()
            self._refresh_params()
            self._status(u"Parameter updated: {0}".format(p[u"name"]))
        else:
            # Bulk: apply group and/or visible to all selected
            changed = 0
            for row in selected:
                p = row.raw
                if new_group:
                    p[u"group"] = new_group
                if new_visible is not None:
                    p[u"visible"] = bool(new_visible)
                changed += 1
            self._set_dirty()
            self._refresh_params()
            self._status(u"{0} parameter(s) updated.".format(changed))

    def _on_new_guid(self, s, e):
        selected = list(self.ParamGrid.SelectedItems)
        if len(selected) != 1:
            return
        row = selected[0]
        if not _confirm(u"Replace the GUID with a new random one?\n\n"
                        u"WARNING: any Revit model that has this parameter bound will "
                        u"no longer match it by GUID. Only do this for a brand-new "
                        u"parameter that hasn't been used in any model yet."):
            return
        new_g = str(uuid.uuid4()).lower()
        row.raw[u"guid"] = new_g
        self.PropGuid.Text = new_g
        self.TxtGuidWarning.Visibility = _visible()
        self._set_dirty()

    # -----------------------------------------------------------------------
    # Validate tab
    # -----------------------------------------------------------------------

    def _on_tab_changed(self, s, e):
        selected = self.Tabs.SelectedItem
        if selected is not None and selected.Header == u"Validate":
            self._run_validate()
        if selected is not None and selected.Header == u"Model":
            self._on_refresh_model(None, None)

    def _on_validate(self, s, e):
        self._run_validate()

    def _run_validate(self):
        if self._data is None:
            self.TxtValidateEmpty.Visibility = _visible()
            self.ValidateGrid.ItemsSource = None
            return
        self.TxtValidateEmpty.Visibility = _collapsed()
        rows = _validate(self._data)
        self.ValidateGrid.ItemsSource = [DotDict(r) for r in rows]
        self._status(u"Validation: {0} issue(s) found.".format(len(rows)))

    # -----------------------------------------------------------------------
    # Compare tab
    # -----------------------------------------------------------------------

    def _on_pick_a(self, s, e):
        path = _pick_txt(u"File A — baseline")
        if path:
            self.TxtFileA.Text = path

    def _on_pick_b(self, s, e):
        path = _pick_txt(u"File B — compare to")
        if path:
            self.TxtFileB.Text = path

    def _on_use_open_as_b(self, s, e):
        if self._path:
            self.TxtFileB.Text = self._path
        elif self._data:
            _alert(u"The open file hasn't been saved yet. Save it first, then use 'Use Open File'.")
        else:
            _alert(u"No file is open.")

    def _on_run_compare(self, s, e):
        path_a = self.TxtFileA.Text.strip()
        path_b = self.TxtFileB.Text.strip()
        if not path_a or not os.path.isfile(path_a):
            _alert(u"Choose a valid File A first.")
            return
        if not path_b or not os.path.isfile(path_b):
            _alert(u"Choose a valid File B first.")
            return
        try:
            data_a = spfile.read(path_a)
            data_b = spfile.read(path_b)
        except Exception as ex:
            _alert(u"Couldn't read the files:\n{0}".format(ex))
            return
        result = spcompare.compare(data_a, data_b)
        self.CompareGrid.ItemsSource = [DotDict(r) for r in _compare_rows(result)]
        self.TxtCompareSummary.Text = spcompare.summary(result)
        self._status(u"Compare done. {0}".format(spcompare.summary(result)))

    def _on_export_compare(self, s, e):
        source = self.CompareGrid.ItemsSource
        if not source:
            _alert(u"Run a comparison first.")
            return
        path = _save_csv(u"Export comparison")
        if not path:
            return
        try:
            headers = [u"status", u"name", u"guid", u"field", u"old", u"new"]
            rows = list(source)
            _write_csv(path, headers, [[r.get(h, u"") for h in headers] for r in rows])
            self._status(u"Comparison exported: {0}".format(path))
        except Exception as ex:
            _alert(u"Export failed:\n{0}".format(ex))

    # -----------------------------------------------------------------------
    # Model tab
    # -----------------------------------------------------------------------

    def _update_model_tab_state(self):
        self.TabModel.IsEnabled = _HAS_DOC

    def _on_refresh_model(self, s, e):
        if not _HAS_DOC:
            self.TxtModelEmpty.Visibility = _visible()
            self.ModelGrid.ItemsSource = None
            return
        if self._data is None or not self._data.get(u"params"):
            self.TxtModelEmpty.Text = (
                u"Open a shared parameter file first, then refresh.")
            self.TxtModelEmpty.Visibility = _visible()
            self.ModelGrid.ItemsSource = None
            return
        self.TxtModelEmpty.Visibility = _collapsed()
        self._status(u"Auditing model…")
        try:
            audit_rows = spaudit.audit(self._data, doc)
        except Exception as ex:
            _alert(u"Audit failed:\n{0}".format(ex))
            self._status(u"Audit failed.")
            return
        self.ModelGrid.ItemsSource = [DotDict(r) for r in audit_rows]
        model_name = getattr(doc, u"Title", u"model")
        self.TxtModelTitle.Text = u"Open Model ({0}) vs Library".format(model_name)
        self._status(u"Audit done: {0} parameter(s) checked.".format(len(audit_rows)))


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def _validate(data):
    rows = []
    params = data.get(u"params", [])
    by_guid, by_name = {}, {}
    for p in params:
        g = p.get(u"guid") or u""
        n = (p.get(u"name") or u"").lower()
        by_guid.setdefault(g, []).append(p)
        by_name.setdefault(n, []).append(p)

    for g, ps in sorted(by_guid.items()):
        if len(ps) > 1:
            rows.append({u"severity": u"Error",
                         u"check": u"Duplicate GUID",
                         u"detail": u"GUID {0} used by: {1}".format(
                             g, u", ".join(p.get(u"name", u"?") for p in ps))})

    for n, ps in sorted(by_name.items()):
        guids = set(p.get(u"guid") for p in ps)
        if len(guids) > 1:
            rows.append({u"severity": u"Error",
                         u"check": u"Duplicate name",
                         u"detail": u"'{0}' has {1} different GUIDs".format(
                             ps[0].get(u"name"), len(guids))})

    for p in params:
        if not (p.get(u"group") or u"").strip():
            rows.append({u"severity": u"Warning",
                         u"check": u"No group",
                         u"detail": u"'{0}' has no group assigned".format(
                             p.get(u"name", u"?"))})
        if not (p.get(u"datatype") or u"").strip():
            rows.append({u"severity": u"Warning",
                         u"check": u"Blank data type",
                         u"detail": u"'{0}' has no data type".format(
                             p.get(u"name", u"?"))})

    for prob in data.get(u"problems", []):
        rows.append({u"severity": u"Error", u"check": u"Parse error", u"detail": prob})

    return rows


# ---------------------------------------------------------------------------
# Compare row helpers
# ---------------------------------------------------------------------------

def _compare_rows(result):
    rows = []
    for p in result[u"added"]:
        rows.append({u"status": u"Added", u"name": p[u"name"], u"guid": p[u"guid"],
                     u"field": u"", u"old": u"", u"new": u""})
    for p in result[u"removed"]:
        rows.append({u"status": u"Removed", u"name": p[u"name"], u"guid": p[u"guid"],
                     u"field": u"", u"old": u"", u"new": u""})
    for c in result[u"changed"]:
        p = c[u"param"]
        rows.append({u"status": u"Changed", u"name": p[u"name"], u"guid": p[u"guid"],
                     u"field": c[u"field"],
                     u"old": u"{0}".format(c[u"old"]),
                     u"new": u"{0}".format(c[u"new"])})
    for m in result[u"name_only"]:
        rows.append({u"status": u"GUID mismatch",
                     u"name": m[u"old"][u"name"],
                     u"guid": u"{0} → {1}".format(m[u"old"][u"guid"], m[u"new"][u"guid"]),
                     u"field": u"guid", u"old": m[u"old"][u"guid"], u"new": m[u"new"][u"guid"]})
    return rows


# ---------------------------------------------------------------------------
# CSV export helpers
# ---------------------------------------------------------------------------

def _write_params_csv(path, params):
    headers = [u"name", u"guid", u"datatype", u"group", u"visible", u"description"]
    rows = [[u"{0}".format(p.get(h, u"")) for h in headers] for p in params]
    _write_csv(path, headers, rows)


def _write_csv(path, headers, rows):
    with io.open(path, u"w", encoding=u"utf-8-sig") as f:
        f.write(u",".join(u'"{0}"'.format(h) for h in headers) + u"\r\n")
        for row in rows:
            f.write(u",".join(u'"{0}"'.format(
                u"{0}".format(v).replace(u'"', u'""')) for v in row) + u"\r\n")


# ---------------------------------------------------------------------------
# WPF visibility shorthands
# ---------------------------------------------------------------------------

def _visible():
    from System.Windows import Visibility
    return Visibility.Visible


def _collapsed():
    from System.Windows import Visibility
    return Visibility.Collapsed


def _gray():
    from System.Windows.Media import Brushes
    return Brushes.Gray


def _black():
    from System.Windows.Media import Brushes
    return Brushes.Black


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

window = SPEditorWindow()
window.ShowDialog()
