---
button: SP File Editor
title: SP File Editor (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# SP File Editor

## Purpose
SP File Editor replaces Revit's own shared parameter editor (Manage > Shared Parameters). It opens a shared parameter file (`.txt`) in one window where you can search, edit, check and compare it, and save it the way Revit writes it. It only changes the `.txt` file: nothing in any Revit model is changed from it.

**Use it when** the shared parameter file needs parameters added, renamed, regrouped, described or checked.

**Use something else when:**
- Parameters from the file need to go into models: **Shared Parameters**.
- Parameters in models need another Properties group: **Parameter Groups**.

## Scope
For BIM leads who maintain the shared parameter file. The firm file is used by every project: practise on a copy first and tell the team before saving changes to the real one. A project model doesn't have to be open; if one is, the **Model** tab checks it against the file. Family Type parameters can't be created here (they need a category only Revit's editor can set).

Before you start:
- Close Revit's own Shared Parameters dialog, so the two don't both edit the file.
- Work on a copy of the file until you're sure.

## Definitions

| Term | Definition |
|---|---|
| Data Type | What a parameter holds (TEXT, LENGTH, YESNO...). Locked once saved: models may already use it |
| GUID | A parameter's permanent ID. Renaming keeps it; models match parameters by GUID |
| Group (in the file) | How the file sorts parameters; models don't keep the file's group names |
| Visible | Off = the parameter exists but users won't see it in Revit (`[hidden]` in Shared Parameters) |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Open the file | BIM lead | Click **SP File Editor**, then **Open** and pick the `.txt`. The path shows at the top (an orange asterisk next to it = unsaved changes); the bottom line says how many groups and parameters were read. **New** starts an empty file. **From Model** recovers definitions from the open project into an **Imported from Model** group.<br>(Insert image here: SP File Editor window) | Copy of the shared parameter file |
| 2 | Find and edit | BIM lead | On **Library**, click a group (or **(All groups)**), search, and click a parameter. Change **Name**, **Data Type** (new parameters only), **Group**, **Description** or **Visible** on the right, then **Apply**. Ctrl/Shift-click several to change Group or Visible together.<br>(Insert image here: Library tab) | |
| 3 | Add or remove | BIM lead | Click a group, then **+ Parameter**; set its data type before saving. **+ Group** adds a group; **Rename** renames one (same ID). **Delete** removes parameters, or an empty group. | |
| 4 | Validate | BIM lead | Open **Validate** (or **Run Again**). Fix every **Blocks saving** row; look at **Warning** rows; **In the file** rows describe the file as it was opened.<br>(Insert image here: Validate tab) | |
| 5 | Compare | BIM lead | On **Compare**, pick File A and File B (or **Use Open File**, unsaved edits included) and click **Compare**. **Compare with Backup** checks a save in one click. Look at **GUID mismatch** rows first.<br>(Insert image here: Compare tab) | Earlier copy of the file |
| 6 | Check against a model | BIM lead | With a project open, the **Model** tab shows each parameter as ok, missing from model, not in library, or name match, GUID differs. | |
| 7 | Save | BIM lead | **Save** writes over the file (or **Save As**). A file Revit couldn't load is never saved: you get the list to fix. If the file changed on disk since you opened it, you're warned first. The first save each session copies the old file to `_backups` (newest 10 kept). | `_backups` folder |

### What You Get
- The shared parameter file with your edits, written the way Revit writes it; columns and rows you didn't touch kept exactly as read.
- A dated backup of the file before your first save.
- Optional CSV exports of the parameter list or a comparison.

### Check the Result
1. **Compare with Backup** lists only the changes you meant to make.
2. In Revit, Manage > Shared Parameters opens the saved file and lists every group and parameter.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Save refused with a list | The file wouldn't load in Revit (no name, no group, duplicate GUID, bad characters...) | Fix each row on **Validate**, then save |
| "changed since you opened it" | Someone saved the file meanwhile | Click **No**, **Save As** your version, then **Compare** the two |
| Import from Model skipped some parameters | Their data type isn't one the file can hold yet | See the report; add them in Revit's editor if needed |
| A deleted parameter is needed again | Re-creating it gives a new GUID | Copy its row back from a `_backups` file |

## Supporting Documents
- Shared Parameters guide.
- Firm Tools Beta user guide (HOWTO.md), SP File Editor section (full details of every tab).

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
