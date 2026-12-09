# Shared Parameter Manager — Plan

## Purpose
A WPF-based replacement for Revit's native shared parameter editor, with search,
validation, file comparison, and model audit. Runs from a pyRevit button in
Model Setup > Parameters (location provisional, D63).

## What it replaces / extends
Revit's native editor: two-pane (Groups / Parameters), no search, no validation,
no compare, clunky for large files.
This tool adds: search, group counts, duplicate detection, file diff, and a
read-only view of which parameters are bound in the open model.

## File layout

```
FirmToolsBeta.extension/          (was ModelSetup.extension/Model Setup.tab/Parameters.panel, D99)
  Firm Tools Beta.tab/
    Setup.panel/Setup1.stack/
      SP File Editor.pushbutton/
        script.py.py        WPF host, event wiring, opens SharedParamWindow
        window.xaml         Four-tab layout (Library / Validate / Compare / Model)
  lib/modelsetup/
    spfile.py               EXISTING — parse .txt (read-only)
    spwrite.py              NEW — serialize back to .txt (UTF-16 LE + BOM)
    spcompare.py            NEW — diff two parsed files
    spaudit.py              NEW — compare library vs. open model (Revit API)
tests/
  test_spwrite.py           Round-trip tests: parse → write → parse = same
  test_spcompare.py         Diff edge cases
```

## Tabs

### Library
Three-pane: group TreeView (left) | searchable parameter DataGrid (center) |
property editor (right).
- Group tree shows name + count. Click filters the grid. "All" shows everything.
- DataGrid columns: Name, Data Type, GUID, Description, Visible, Group.
  Sortable; live search filters by name and description.
- Property editor: editable fields for the selected parameter.
  Rename keeps GUID (bindings survive). GUID change shows a warning.
- Toolbar: New File, Open, Save, Save As, Export CSV.
- Unsaved changes indicator in the title bar.

### Validate
Runs automatically when a file opens; re-run button available.
Checks:
- Duplicate GUIDs (same GUID, different names)
- Duplicate names (same name, different GUIDs)
- Parameters with no group assigned
- Parameters with blank or unrecognized data type
Results shown in a DataGrid; clicking a row selects that parameter in Library.

### Compare
Pick File A (or use the currently open file) and File B.
Output DataGrid columns: Status (Added / Removed / Changed), Name, GUID, Field, Old, New.
"Changed" covers: group, data type, description, visible flag, name (GUID match).
Export the diff as CSV.

### Model
Enabled when a Revit document is open; greyed otherwise.
Uses spaudit.py (Revit API) to list shared parameters bound in the active model.
Columns: Name, GUID, In Library (yes/no), Match (GUID/name/none), Data Type match,
Group match.
Flags:
- In model, missing from library
- Name matches but GUID differs (potential collision)
- Data type differs between library and model binding
Read-only; no changes are written to the model from this window.

## Pure modules (IronPython 2.7 + CPython 3 compatible)

### spwrite.py
Input: `{"groups": {id: name}, "params": [...]}` (same shape as spfile.parse output).
Output: valid Revit shared parameter .txt, UTF-16 LE with BOM.
- Assigns stable integer group IDs; existing IDs are preserved on round-trip.
- Writes *GROUP and *PARAM header rows, then GROUP and PARAM rows.
- VISIBLE defaults to 1; DESCRIPTION included even if empty (Revit expects the column).
- No f-strings; .format() throughout.

### spcompare.py
Takes two parse outputs. Match strategy: by GUID first, then by name for unmatched.
Returns:
  {"added": [...], "removed": [...], "changed": [{"param": ..., "field": ...,
   "old": ..., "new": ...}]}
Name-only matches (no GUID match) are flagged separately — likely renames or
GUID collisions that the user should review.

### spaudit.py (Revit API, not pure)
- `clr` import inside function, never at module top.
- Reads `FilteredElementCollector(doc).OfClass(SharedParameterElement)`.
- Returns list of `{"name", "guid", "datatype", "group_name"}` from the model.
- Caller (script.py.py) does the diff against the library.
- Works in Revit 2023+; uses `revit_utils.id_value` if ElementIds are needed.

## Decisions
- D63: button in Parameters.panel, location provisional
- D64: Model tab inside the same window; full CRUD in scope; no model writes
