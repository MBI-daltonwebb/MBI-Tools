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
from modelsetup import spfile, spwrite, spcompare, spaudit, spmerge
from formadeploy import ui as fd_ui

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


def _save_csv(title="Export as CSV", protect=None):
    """Where to export a CSV, or None. Only a .csv name is accepted, so a typed
    name can never overwrite a shared parameter file (protect: the open file)."""
    path = forms.save_file(file_ext="csv", default_name="SharedParameters")
    if not path:
        return None
    if not path.lower().endswith(u".csv") or (
            protect and os.path.normcase(os.path.abspath(path)) ==
            os.path.normcase(os.path.abspath(protect))):
        _alert(u"Export only to a .csv file. Nothing was written to:\n{0}".format(path))
        return None
    return path


def _alert(msg, title="SP File Editor"):
    MessageBox.Show(msg, title)


def _confirm(msg, title="SP File Editor"):
    r = MessageBox.Show(msg, title, MessageBoxButton.YesNo)
    return r == MessageBoxResult.Yes


def _ask_yes_no_cancel(msg, title="SP File Editor"):
    """'yes', 'no' or 'cancel'."""
    r = MessageBox.Show(msg, title, MessageBoxButton.YesNoCancel)
    if r == MessageBoxResult.Yes:
        return "yes"
    if r == MessageBoxResult.No:
        return "no"
    return "cancel"


def _short_list(items, most=15):
    text = u"\n".join(u"- " + i for i in items[:most])
    if len(items) > most:
        text += u"\n... and {0} more".format(len(items) - most)
    return text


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
    def usermodifiable(self):
        return self._p.get(u"usermodifiable", u"1") != u"0"

    @property
    def hidewhennovalue(self):
        return self._p.get(u"hidewhennovalue") == u"1"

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
        self._backed_up = set()  # files copied to _backups in this window (first save only)
        self._skipped_ok = False  # user agreed to drop unreadable rows on save
        # Data type of every parameter as the file was opened, by GUID. Models may
        # already use these, so their data type is locked (D65).
        self._opened_types = {}
        # GUIDs taken out on purpose (Delete, or replaced by New GUID). Any other
        # GUID from the opened file missing at save time means something went
        # wrong, and the save is refused.
        self._removed_guids = set()
        self._disk_hash = None   # file contents when opened/saved: was it changed since?
        self._compare_b_open = False  # Compare's File B is the editor's data (unsaved edits)

        self._setup_events()
        self._refresh_all()
        self._update_model_tab_state()

    # -----------------------------------------------------------------------
    # Event wiring
    # -----------------------------------------------------------------------

    def _setup_events(self):
        self.BtnNew.Click    += self._on_new
        self.BtnOpen.Click   += self._on_open
        self.BtnImportModel.Click += self._on_import_model
        self.BtnSave.Click   += self._on_save
        self.BtnSaveAs.Click += self._on_save_as
        self.BtnExport.Click += self._on_export_csv

        self.BtnAddGroup.Click    += self._on_add_group
        self.BtnRenameGroup.Click += self._on_rename_group
        self.GroupList.MouseDoubleClick += self._on_group_double_click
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
        self.BtnUseBackup.Click  += self._on_use_backup
        self.BtnRunCompare.Click += self._on_run_compare
        self.BtnExportCompare.Click += self._on_export_compare

        self.BtnRefreshModel.Click += self._on_refresh_model

        self.Tabs.SelectionChanged += self._on_tab_changed

        self.Closing += self._on_closing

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
            disk_hash = spwrite.file_hash(path)
            data = spfile.read(path)
        except Exception as ex:
            _alert(u"Couldn't read the file:\n{0}".format(ex))
            return
        self._data = data
        self._skipped_ok = False
        self._removed_guids = set()
        self._disk_hash = disk_hash
        self._opened_types = dict((p[u"guid"], p.get(u"datatype") or u"")
                                  for p in data[u"params"])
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
        """Write the file. Returns True if it was saved.

        Refused (nothing written) if Revit couldn't load the result. The first
        save over an existing file in this window copies it to <file>.bak."""
        found = spwrite.problems(self._data)
        if found:
            _alert(u"Not saved: Revit couldn't load the file as it is. Fix these first "
                   u"(the Validate tab lists them too):\n\n{0}".format(_short_list(found)))
            return False
        # Parameters from the opened file that are gone, but weren't deleted or
        # given a new GUID here: something lost them. Never save that.
        now = set(p.get(u"guid") for p in self._data[u"params"])
        vanished = [g for g in self._opened_types
                    if g not in now and g not in self._removed_guids]
        if vanished:
            _alert(u"Not saved: {0} parameter(s) from the file are missing although they "
                   u"weren't deleted (GUIDs {1}). This shouldn't happen: close the editor "
                   u"without saving and report it.".format(
                       len(vanished), u", ".join(sorted(vanished)[:5])))
            return False
        skipped = self._data.get(u"skipped_lines") or []
        unread = self._data.get(u"unread_rows") or 0
        if (skipped or unread) and not self._skipped_ok:
            parts = []
            if skipped:
                parts.append(u"{0} row(s) couldn't be read (lines {1})".format(
                    len(skipped), u", ".join(u"{0}".format(n) for n in skipped[:20])))
            if unread:
                parts.append(u"{0} parameter row(s) couldn't be told apart from other rows"
                             .format(unread))
            if not _confirm(
                    u"In the original file, {0}. They aren't in the editor, so saving "
                    u"leaves them out.\n\nSave anyway?".format(u", and ".join(parts))):
                return False
            self._skipped_ok = True
        # Someone else (or Revit's own editor) may have saved the file since it
        # was opened here. Overwriting would throw their changes away.
        if self._path and path == self._path and os.path.isfile(path):
            try:
                now_hash = spwrite.file_hash(path)
            except Exception:
                now_hash = None
            if now_hash != self._disk_hash:
                if not _confirm(
                        u"{0} has been changed since you opened it (by someone else, or in "
                        u"Revit). Saving now would throw those changes away.\n\n"
                        u"Safer: click No, use Save As to keep your version under another "
                        u"name, then Compare the two.\n\nOverwrite anyway?".format(
                            os.path.basename(path))):
                    return False
        try:
            saved = spwrite.write(path, self._data, backup=path not in self._backed_up)
        except Exception as ex:
            _alert(u"{0}".format(ex))
            return False
        self._backed_up.add(path)
        try:
            self._disk_hash = spwrite.file_hash(path)
        except Exception:
            self._disk_hash = None
        # What's in the file now is what others can add to models from here on:
        # lock the data types of parameters added and saved in this session too,
        # and check against this set from now on.
        self._opened_types = dict((p[u"guid"], p.get(u"datatype") or u"")
                                  for p in self._data[u"params"])
        self._removed_guids = set()
        self._set_path(path)
        self._set_dirty(False)
        msg = u"Saved: {0}".format(path)
        if saved:
            msg += u"  (the file as it was: _backups\\{0})".format(os.path.basename(saved))
        self._status(msg)
        return True

    def _on_closing(self, s, e):
        if not self._dirty:
            return
        answer = _ask_yes_no_cancel(u"Save your changes before closing?")
        if answer == "cancel":
            e.Cancel = True
        elif answer == "yes" and not self._save(None, None):
            e.Cancel = True

    def _save(self, s, e):
        """Save to the open file (or ask where). Returns True if saved."""
        if self._data is None:
            return False
        if not self._path:
            path = _save_txt()
            return bool(path) and self._save_to(path)
        return self._save_to(self._path)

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
        self._opened_types = {}
        self._removed_guids = set()
        self._disk_hash = None
        self._skipped_ok = False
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

    def _on_import_model(self, s, e):
        if not _HAS_DOC:
            _alert(u"Open a project model in Revit first.")
            return
        try:
            model_params = spaudit.model_shared_params(doc)
            base_data = self._data or {u"groups": {}, u"params": []}
            _, candidates, existing, skipped = spmerge.merge_model_params(
                base_data, model_params)
        except Exception as ex:
            _alert(u"Couldn't read shared parameters from the active model:\n{0}".format(ex))
            return
        if not candidates:
            details = [u"No new parameters were imported.",
                       u"Already in the editor: {0}.".format(len(existing)),
                       u"Skipped because required data couldn't be recovered: {0}."
                       .format(len(skipped))]
            if skipped:
                details.append(_short_list(
                    [u"{0}: {1}".format(name, reason) for name, reason in skipped]))
            _alert(u"\n".join(details))
            return

        candidates_by_label = {}
        for param in candidates:
            label = u"{0} | {1} | {2}".format(
                param[u"name"], param[u"guid"], _datatype_label(param[u"datatype"]))
            candidates_by_label[label] = param
        labels = sorted(candidates_by_label, key=lambda label: label.lower())
        picked = fd_ui.pick_checked(
            labels, False, u"Select shared parameters to recover from {0}".format(
                getattr(doc, u"Title", u"model")), "Import selected")
        if picked is None:
            return
        selected_params = [candidates_by_label[label] for label in picked
                           if label in candidates_by_label]
        if not selected_params:
            self._status(u"No parameters selected for import.")
            return

        merged, added, _, _ = spmerge.merge_model_params(base_data, selected_params)
        preview = u"Import {0} shared parameter(s) from '{1}' into the editor?\n\n" \
                  u"Existing GUIDs will be left unchanged. Imported parameters go into " \
                  u"the '{2}' group. The active model will not be modified.".format(
                      len(added), getattr(doc, u"Title", u"model"), spmerge.MODEL_GROUP)
        if existing:
            preview += u"\n\nAlready in the editor: {0}.".format(len(existing))
        if skipped:
            preview += u"\n\nSkipped: {0} (missing data or unsupported Family Type " \
                       u"category).".format(len(skipped))
            preview += u"\n" + _short_list(
                [u"{0}: {1}".format(name, reason) for name, reason in skipped])
        if not _confirm(preview):
            return

        self._data = merged
        self._opened_types.update((p[u"guid"], p[u"datatype"]) for p in added)
        self._removed_guids.difference_update(p[u"guid"] for p in added)
        self._set_dirty()
        self._refresh_all()
        self._run_validate()
        self._status(u"Imported {0} parameter(s); {1} already present, {2} skipped."
                     .format(len(added), len(existing), len(skipped)))

    def _on_save(self, s, e):
        self._save(s, e)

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
        path = _save_csv(protect=self._path)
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

    def _refresh_groups(self, select=None):
        """Rebuild the group list; select the group named select, else (All groups)."""
        self.GroupList.Items.Clear()
        all_item = GroupItem(all_=True)
        self.GroupList.Items.Add(all_item)
        index = 0
        for gid, gname in sorted(self._data[u"groups"].items(),
                                  key=lambda kv: kv[1].lower()):
            count = sum(1 for p in self._data[u"params"] if p.get(u"group") == gname)
            item = GroupItem(gname)
            item._display = u"{0} ({1})".format(gname, count)
            self.GroupList.Items.Add(item)
            if select is not None and gname == select:
                index = self.GroupList.Items.Count - 1
        self.GroupList.SelectedIndex = index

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
        name = spwrite.clean(name)
        if not name:
            return
        existing_names = set(g.lower() for g in self._data[u"groups"].values())
        if name.lower() in existing_names:
            _alert(u"A group named '{0}' already exists.".format(name))
            return
        ids = [int(k) for k in self._data[u"groups"].keys()
               if k.isdigit()] or [0]
        new_id = str(max(ids) + 1)
        self._data[u"groups"][new_id] = name
        self._set_dirty()
        self._refresh_groups()
        self._status(u"Group added: {0}".format(name))

    def _on_group_double_click(self, s, e):
        """Rename only when a group itself was double-clicked (not the scrollbar
        or the empty space under the list)."""
        from System.Windows.Controls import ItemsControl
        try:
            item = ItemsControl.ContainerFromElement(self.GroupList, e.OriginalSource)
        except Exception:
            item = None
        if item is not None:
            self._on_rename_group(s, e)

    def _on_rename_group(self, s, e):
        """Rename the selected group. Same group ID; its parameters stay in it."""
        if self._data is None:
            return
        old = self._selected_group()
        if not old:
            if s == self.BtnRenameGroup:  # a double-click on (All groups) does nothing
                _alert(u"Select a group first (not '(All groups)').")
            return
        new = forms.ask_for_string(default=old, prompt=u"New name for '{0}':".format(old),
                                   title=u"Rename Group")
        if new is None or spwrite.clean(new) == old:
            return
        problem = spwrite.rename_group(self._data, old, new)
        if problem:
            _alert(problem)
            return
        new = spwrite.clean(new)
        self._set_dirty()
        self._refresh_groups(select=new)
        self._status(u"Group renamed: {0} -> {1}".format(old, new))

    def _on_delete_group(self, s, e):
        if self._data is None:
            return
        gname = self._selected_group()
        if not gname:
            _alert(u"Select a group first (not 'All groups').")
            return
        members = [p for p in self._data[u"params"] if p.get(u"group") == gname]
        if members:
            # Revit needs every parameter in a group, so a group with parameters
            # can't just go: they'd be left with none and the file wouldn't load.
            _alert(u"'{0}' still has {1} parameter(s). Move them to another group first "
                   u"(select them, pick the group on the right, Apply), or delete them."
                   .format(gname, len(members)))
            return
        if not _confirm(u"Delete the empty group '{0}'?".format(gname)):
            return
        self._data[u"groups"] = {k: v for k, v in self._data[u"groups"].items()
                                  if v != gname}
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

    def _name_ok(self, name, param=None):
        """Checks a typed name; says why not. param: the one being renamed."""
        bad = spwrite.bad_name_chars(name)
        if bad:
            _alert(u"Revit doesn't allow these in a parameter name: {0}".format(u" ".join(bad)))
            return False
        same = [p for p in self._data[u"params"]
                if p is not param and spwrite.clean(p.get(u"name")).lower() == name.lower()]
        if same:
            return _confirm(
                u"'{0}' is already the name of another parameter (GUID {1}, group {2}).\n\n"
                u"Two parameters with one name get mixed up in schedules, tags and "
                u"families. Use the name anyway?".format(
                    name, same[0].get(u"guid"), same[0].get(u"group") or u"none"))
        return True

    def _on_add_param(self, s, e):
        if self._data is None:
            return
        gname = self._selected_group()
        if not gname:
            _alert(u"First select the group the new parameter goes in (on the left). "
                   u"No groups yet? Click + Group.")
            return
        name = forms.ask_for_string(prompt=u"Parameter name:", title=u"Add Parameter")
        if not name:
            return
        name = spwrite.clean(name)
        if not name or not self._name_ok(name):
            return
        new_guid = str(uuid.uuid4()).lower()
        self._data[u"params"].append({
            u"guid": new_guid,
            u"name": name,
            u"datatype": u"TEXT",
            u"group": gname,
            u"description": u"",
            u"visible": True,
        })
        self._set_dirty()
        self._refresh_params()
        self._status(u"Parameter added to {0}: {1} (data type TEXT: click it to change "
                     u"that before saving).".format(gname, name))

    def _on_delete_param(self, s, e):
        selected = list(self.ParamGrid.SelectedItems)
        if not selected:
            return
        names = u", ".join(r.name for r in selected[:5])
        if len(selected) > 5:
            names += u", … ({0} total)".format(len(selected))
        if not _confirm(
                u"Delete {0} parameter(s) from the file?\n\n{1}\n\n"
                u"Models and families that already have them keep them, but they can't "
                u"be added from this file any more.\n\n"
                u"If one is needed again later, bring it back with its SAME GUID (copy "
                u"its row from a backup in the _backups folder). Re-creating it with a new "
                u"GUID makes a different parameter that won't match the models.\n\n"
                u"Until you save, closing without saving undoes this.".format(
                    len(selected), names)):
            return
        to_remove = set(id(r.raw) for r in selected)
        self._removed_guids.update(r.raw.get(u"guid") for r in selected)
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
        self.PropDatatype.IsEnabled = True
        self.PropDatacategory.IsReadOnly = False
        self.PropDescription.IsReadOnly = False
        self.PropUserModifiable.IsEnabled = True
        self.PropVisible.IsEnabled = True
        self.PropName.Text = u""
        self.PropGuid.Text = u""
        self.PropDatatype.Text = u""
        self.PropDatacategory.Text = u""
        self.PropDescription.Text = u""
        self.PropUserModifiable.IsChecked = True
        self.PropVisible.IsChecked = True
        self.PropHideWhenNoValue.IsChecked = False
        self.PropHideWhenNoValue.IsEnabled = True
        self.PropGroup.Text = u""
        self.TxtMultiSelect.Visibility = _collapsed()
        self.TxtGuidWarning.Visibility = _collapsed()
        self.TxtTypeLocked.Visibility = _collapsed()

    def _file_types(self):
        return sorted(set(p.get(u"datatype") for p in self._data[u"params"]
                          if p.get(u"datatype")))

    def _populate_type_combo(self):
        """Data types already in the file first, then the other standard names."""
        # Family Type isn't offered: it needs a category this editor can't set.
        in_file = [dt for dt in self._file_types() if not spfile.is_family_type(dt)]
        extras = [dt for dt in spfile.KNOWN_DATATYPES
                  if dt not in in_file and not spfile.is_family_type(dt)]
        self.PropDatatype.ItemsSource = in_file + extras

    def _type_locked(self, param):
        """True if the parameter was in the file when it was opened with this
        data type: models and families may use it, and a different type under
        the same GUID breaks them. A new GUID makes it a new parameter.
        A blank type isn't locked: Revit can't have used it, and the file can't
        be saved until it's set."""
        return bool(self._opened_types.get(param.get(u"guid")))

    def _populate_group_combo(self):
        """Rebuild the Group combo items, then return the sorted name list."""
        names = sorted(set(self._data[u"groups"].values()))
        self.PropGroup.ItemsSource = names
        return names

    def _fill_props(self, param):
        self.PropPanel.IsEnabled = True
        self.TxtMultiSelect.Visibility = _collapsed()
        self.PropName.IsReadOnly = False
        self.PropDescription.IsReadOnly = False
        self.PropName.Text = param.get(u"name") or u""
        self.PropGuid.Text = param.get(u"guid") or u""
        # Fill the list FIRST, then set Text so it isn't wiped by Items.Clear()
        self._populate_type_combo()
        self.PropDatatype.Text = param.get(u"datatype") or u""
        locked = self._type_locked(param)
        self.PropDatatype.IsEnabled = not locked
        self.TxtTypeLocked.Visibility = _visible() if locked else _collapsed()
        is_family_type = spfile.is_family_type(param.get(u"datatype"))
        self.PropDatacategory.Text = param.get(u"datacategory") or u""
        self.PropDatacategory.IsReadOnly = not is_family_type
        self.PropDescription.Text = param.get(u"description") or u""
        self.PropUserModifiable.IsEnabled = True
        self.PropUserModifiable.IsChecked = param.get(u"usermodifiable", u"1") != u"0"
        self.PropVisible.IsEnabled = True
        self.PropVisible.IsChecked = bool(param.get(u"visible", True))
        self.PropHideWhenNoValue.IsEnabled = True
        self.PropHideWhenNoValue.IsChecked = param.get(u"hidewhennovalue") == u"1"
        # Populate combo FIRST, then set Text so it isn't wiped by Items.Clear()
        self._populate_group_combo()
        self.PropGroup.Text = param.get(u"group") or u""
        self.TxtGuidWarning.Visibility = _collapsed()

    def _fill_props_multi(self, selected):
        """Multi-select: only Group and Visible are editable; applied to all."""
        self.PropPanel.IsEnabled = True
        self.TxtMultiSelect.Visibility = _visible()
        self.TxtMultiSelect.Text = (
            u"{0} parameters selected.\n"
            u"Group, User Modifiable, Visible, and Hide When No Value apply to all.".format(len(selected)))
        self.PropName.IsReadOnly = True
        self.PropDatatype.IsEnabled = False
        self.TxtTypeLocked.Visibility = _collapsed()
        self.PropDatacategory.Text = u""
        self.PropDatacategory.IsReadOnly = True
        self.PropDescription.IsReadOnly = True
        self.PropName.Text = u""
        self.PropGuid.Text = u""
        self.PropDatatype.Text = u""
        self.PropDescription.Text = u""
        # Common group if all selected share one, else blank
        groups = set(r.raw.get(u"group") or u"" for r in selected)
        self._populate_group_combo()
        self.PropGroup.Text = list(groups)[0] if len(groups) == 1 else u""
        # Common value if unanimous, else indeterminate (None)
        umods = set(r.raw.get(u"usermodifiable", u"1") != u"0" for r in selected)
        self.PropUserModifiable.IsEnabled = True
        self.PropUserModifiable.IsChecked = list(umods)[0] if len(umods) == 1 else None
        visibles = set(bool(r.raw.get(u"visible", True)) for r in selected)
        self.PropVisible.IsEnabled = True
        self.PropVisible.IsChecked = list(visibles)[0] if len(visibles) == 1 else None
        hwnvs = set(r.raw.get(u"hidewhennovalue") == u"1" for r in selected)
        self.PropHideWhenNoValue.IsEnabled = True
        self.PropHideWhenNoValue.IsChecked = list(hwnvs)[0] if len(hwnvs) == 1 else None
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
        # Read EVERY field before anything refreshes: _ensure_group() rebuilds the
        # group list, which clears this panel (a new group name used to reset the
        # data type to TEXT and erase the description).
        # clean(): a tab or line break would split the row in the saved file.
        new_group = spwrite.clean(self.PropGroup.Text)
        new_usermod = self.PropUserModifiable.IsChecked  # may be None (indeterminate)
        new_visible = self.PropVisible.IsChecked  # may be None (indeterminate)
        new_hwnv = self.PropHideWhenNoValue.IsChecked  # may be None (indeterminate)
        new_name = spwrite.clean(self.PropName.Text)
        new_datatype = spwrite.clean(self.PropDatatype.Text)
        new_datacategory = spwrite.clean(self.PropDatacategory.Text)
        new_description = spwrite.clean(self.PropDescription.Text)
        if len(selected) == 1:
            if not new_name:
                _alert(u"The name can't be blank.")
                return
            if not new_group:
                _alert(u"Pick a group: Revit needs every parameter in one.")
                return
            if not new_datatype:
                _alert(u"The data type can't be blank.")
                return
            p = selected[0].raw
            old_type = p.get(u"datatype") or u""
            name_changed = new_name != spwrite.clean(p.get(u"name"))
            if name_changed and not self._name_ok(new_name, p):
                return
            if new_datatype != old_type:
                if self._type_locked(p):
                    _alert(u"{0} was in the file when you opened it, so models and families "
                           u"may already use it as {1}. Changing its data type would break "
                           u"them. Make a new parameter instead.".format(p.get(u"name"),
                                                                         old_type))
                    return
                if spfile.is_family_type(new_datatype):
                    _alert(u"Family Type parameters need a category, which this editor "
                           u"can't set. Make them in Revit's own editor "
                           u"(Manage > Shared Parameters).")
                    return
                if not spfile.datatype_known(new_datatype, self._file_types()) and \
                        not _confirm(u"'{0}' isn't a data type used in this file or a "
                                     u"standard one. Revit won't read the parameter if it's "
                                     u"wrong.\n\nUse it anyway?".format(new_datatype)):
                    return
            groups_before = dict(self._data[u"groups"])
            new_group = self._ensure_group(new_group)
            before = dict(p)
            # Only change what was edited: the panel shows trimmed text, and the
            # file's own spaces should survive an Apply of other fields.
            if name_changed:
                p[u"name"] = new_name
            if new_description != spwrite.clean(p.get(u"description")):
                p[u"description"] = new_description
            p[u"datatype"] = new_datatype
            if spfile.is_family_type(new_datatype):
                p[u"datacategory"] = new_datacategory
            p[u"group"] = new_group
            p[u"usermodifiable"] = u"1" if new_usermod else u"0"
            if new_visible is not None:
                p[u"visible"] = bool(new_visible)
            if new_hwnv is not None:
                p[u"hidewhennovalue"] = u"1" if new_hwnv else u"0"
            if p == before and self._data[u"groups"] == groups_before:
                self._status(u"Nothing changed: {0}".format(p[u"name"]))
                return
            self._set_dirty()
            self._refresh_params()
            self._status(u"Parameter updated: {0}".format(p[u"name"]))
        else:
            # Bulk: apply group and/or visible to all selected
            groups_before = dict(self._data[u"groups"])
            if new_group:
                new_group = self._ensure_group(new_group)
            changed = 0
            for row in selected:
                p = row.raw
                before = dict(p)
                if new_group:
                    p[u"group"] = new_group
                if new_usermod is not None:
                    p[u"usermodifiable"] = u"1" if new_usermod else u"0"
                if new_visible is not None:
                    p[u"visible"] = bool(new_visible)
                if new_hwnv is not None:
                    p[u"hidewhennovalue"] = u"1" if new_hwnv else u"0"
                if p != before:
                    changed += 1
            if not changed and self._data[u"groups"] == groups_before:
                self._status(u"Nothing changed in the {0} selected parameters.".format(
                    len(selected)))
                return
            self._set_dirty()
            self._refresh_params()
            self._status(u"{0} of {1} selected parameter(s) changed.".format(
                changed, len(selected)))

    def _ensure_group(self, gname):
        """A group name typed in the Group box becomes a real group (next free ID),
        so the group list, counts and Delete see it before the file is saved.
        Returns the group's name as stored: one that differs only in capitals is
        the same group (the file can't hold both)."""
        for existing in self._data[u"groups"].values():
            if existing.lower() == gname.lower():
                return existing
        ids = [int(k) for k in self._data[u"groups"].keys() if k.isdigit()] or [0]
        self._data[u"groups"][str(max(ids) + 1)] = gname
        self._refresh_groups()
        return gname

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
        self._removed_guids.add(row.raw.get(u"guid"))
        row.raw[u"guid"] = new_g
        self.PropGuid.Text = new_g
        self.TxtGuidWarning.Visibility = _visible()
        # A new GUID is a new parameter to Revit, so its data type can be set.
        self.PropDatatype.IsEnabled = True
        self.TxtTypeLocked.Visibility = _collapsed()
        self._set_dirty()

    # -----------------------------------------------------------------------
    # Validate tab
    # -----------------------------------------------------------------------

    def _on_tab_changed(self, s, e):
        # SelectionChanged bubbles up from the grids, lists and combo boxes inside
        # the tabs; only react when the tab itself changed.
        if e is not None and e.OriginalSource != self.Tabs:
            return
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
            self._compare_b_open = False
            self.TxtFileB.Text = path

    OPEN_LABEL = u"(the file in the editor, with unsaved edits)"

    def _on_use_open_as_b(self, s, e):
        if not self._data or not (self._data.get(u"params") or self._data.get(u"groups")):
            _alert(u"No file is open.")
            return
        self._compare_b_open = True
        self.TxtFileB.Text = self.OPEN_LABEL

    def _on_use_backup(self, s, e):
        """A = the newest backup of the open file, B = the editor's data: shows
        everything changed since the backup (e.g. to check a save)."""
        if not self._path:
            _alert(u"Open a file first. Backups are made the first time it's saved.")
            return
        latest = spwrite.latest_backup(self._path)
        if not latest:
            _alert(u"There's no backup of {0} yet: one is made the first time you save "
                   u"it in a session (in the _backups folder next to it).".format(
                       os.path.basename(self._path)))
            return
        self.TxtFileA.Text = latest
        self._on_use_open_as_b(s, e)
        self._on_run_compare(s, e)

    def _on_run_compare(self, s, e):
        path_a = self.TxtFileA.Text.strip()
        path_b = self.TxtFileB.Text.strip()
        if not path_a or not os.path.isfile(path_a):
            _alert(u"Choose a valid File A first.")
            return
        if not self._compare_b_open and (not path_b or not os.path.isfile(path_b)):
            _alert(u"Choose a valid File B first.")
            return
        try:
            data_a = spfile.read(path_a)
            data_b = self._data if self._compare_b_open else spfile.read(path_b)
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
        path = _save_csv(u"Export comparison", protect=self._path)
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
        self.BtnImportModel.IsEnabled = _HAS_DOC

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
    """Rows for the Validate tab. "Blocks saving" are exactly what Save refuses
    (spwrite.problems); "Warning" saves but should be looked at; "In the file"
    describes the file as it was opened."""
    rows = []
    params = data.get(u"params", [])
    for prob in spwrite.problems(data):
        rows.append({u"severity": u"Blocks saving", u"check": u"Fix before saving",
                     u"detail": prob})

    by_name = {}
    for p in params:
        by_name.setdefault(spwrite.clean(p.get(u"name")).lower(), []).append(p)
    for n, ps in sorted(by_name.items()):
        guids = set(p.get(u"guid") for p in ps)
        if n and len(guids) > 1:
            rows.append({u"severity": u"Warning", u"check": u"Duplicate name",
                         u"detail": u"'{0}' is used by {1} parameters with different GUIDs "
                                    u"({2})".format(spwrite.clean(ps[0].get(u"name")),
                                                    len(guids), u", ".join(sorted(guids)))})

    for p in params:
        dt = p.get(u"datatype") or u""
        if dt and not spfile.datatype_known(dt) and \
                sum(1 for q in params if q.get(u"datatype") == dt) == 1:
            rows.append({u"severity": u"Warning", u"check": u"Unusual data type",
                         u"detail": u"'{0}' is the only parameter of type '{1}': check "
                                    u"Revit can read it".format(p.get(u"name"), dt)})

    for prob in data.get(u"problems", []):
        rows.append({u"severity": u"In the file", u"check": u"As opened", u"detail": prob})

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
    for d in result.get(u"duplicates", []):
        rows.append({u"status": u"Duplicate GUID",
                     u"name": d[u"name"], u"guid": d[u"guid"],
                     u"field": u"in file " + d[u"side"],
                     u"old": d[u"first"], u"new": d[u"name"]})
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
    lines = [u",".join(u'"{0}"'.format(h) for h in headers)]
    lines.extend(u",".join(u'"{0}"'.format(u"{0}".format(v).replace(u'"', u'""')) for v in row)
                 for row in rows)
    with io.open(path, u"w", encoding=u"utf-8-sig") as f:
        f.write(u"".join(l + u"\r\n" for l in lines))  # one write: IronPython BOM per write()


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
