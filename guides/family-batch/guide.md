---
button: Family Batch
title: Family Batch (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Family Batch

## Purpose
Family Batch makes the same changes to every family in a folder: add shared parameters, rename or remove parameters, set formulas, and purge unused items. Save the rules to run them again on another folder.

**Use it when** a library of families needs the same parameter changes.

**Use something else when:**
- The families are in an older Revit version: run **Upgrade Files** first.
- Projects (not families) need shared parameters: **Shared Parameters**.

## Scope
For BIM leads and content managers. Families saved in another Revit version are skipped, and so is a family that's open in Revit. Shared parameters keep their names (they come from the file). A parameter used in another's formula isn't removed.

Before you start:
- Work on a copy of the family folder, or let the tool back up the originals.
- Have the shared parameter file if you're adding parameters.

## Definitions

| Term | Definition |
|---|---|
| Rules | The changes to make, saved as a `.json` you can load again |
| Purge unused | Removes unused nested families and types, repeated until nothing more goes |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Make or load rules | BIM lead | Click **Family Batch**. Choose **Make new rules** or **Load saved rules (.json)**. For new rules, tick what should change:<br>- **Add shared parameters**: file, parameters, instance or type, Properties group.<br>- **Rename parameters**: `Old name => New name; Other => Another`.<br>- **Set formulas**: `Area => Width * Depth`.<br>- **Remove parameters**: `Name; Other name`.<br>- **Purge unused**.<br>Save the rules if you'll reuse them.<br>(Insert image here: Family Batch rules) | Shared parameter file |
| 2 | Pick the families | BIM lead | Pick the **Folder of families (.rfa)**, choose whether to include subfolders, and untick any family to leave alone.<br>(Insert image here: Families in subfolders too?) | |
| 3 | Choose where results go | BIM lead | **Save them in another folder** (originals untouched) or **Overwrite the originals** (each is copied to a `_backup_family_batch_<date>_<time>` folder first).<br>(Insert image here: Where do the results go?) | |
| 4 | Check first | BIM lead | Choose **Check only**: each family is opened and the report says what would change and why anything wouldn't. | |
| 5 | Make the changes | BIM lead | Run again with **Make the changes**. | |

### What You Get
- Changed families in the output folder (unchanged ones copied as they are, subfolders kept), or the originals changed with a backup folder.
- A report `family_batch_<date>_<time>.csv` and a log in Downloads.

### Check the Result
1. Open one changed family: Family Types shows the added, renamed or removed parameters and formulas.
2. Load it into a test project and check the parameters.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Family skipped: other Revit version | It was saved in another version | Run **Upgrade Files** first |
| Family skipped: open in Revit | It's open | Close it and run again |
| Reported: name taken / already there / not in this family | The change doesn't apply to that family | Nothing to do, or adjust the rule |
| A `.0001.rfa` file appears | Revit's own backup of an overwritten family | Delete it if not needed; the tools skip these |

## Supporting Documents
- Upgrade Files guide.
- Firm Tools Beta user guide (HOWTO.md), Family Batch section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; not tested in Revit yet | Dalton Webb | 2026-12-10 |
