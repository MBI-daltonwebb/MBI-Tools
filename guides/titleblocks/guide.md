---
button: Titleblocks
title: Titleblocks (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Titleblocks

## Purpose
Titleblocks puts the standard titleblock family into each model and moves sheets onto it. In each model it loads or updates the standard family (sheets already using it update at once), then moves the sheets from the other titleblock families you pick onto it.

**Use it when** a project's sheets need the standard titleblock, or an updated version of it.

## Scope
For BIM leads. Each sheet moves to the type you mapped it to, or else the standard type with the same name; anything left is reported, not guessed. Consultant or client titleblocks are only changed if you tick them.

Before you start:
- Have the standard titleblock `.rfa` (saved in Revit 2023). Its file name is the family name.
- Run **Check only** first.

## Definitions

| Term | Definition |
|---|---|
| Standard titleblock | The firm's titleblock family the sheets should use |
| Type map | Where each old titleblock type goes when the standard has no type with the same name |
| Numbered copies | Copies of the standard Revit made on load (`Name1`, `Name 2`, `Name (2)`) |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Pick the standard family | BIM lead | Click **Titleblocks** and pick **The standard titleblock family (.rfa)**.<br>(Insert image here: The standard titleblock family) | Standard titleblock `.rfa` |
| 2 | Pick the models | BIM lead | The open model, a folder, Forma, a job file, or the models linked in the open model. | |
| 3 | Choose where the list comes from | BIM lead | **Look in the picked models first** (slower, complete list) or **Use the titleblocks in the model that's open**. | |
| 4 | Tick families to replace | BIM lead | Numbered copies of the standard are ticked for you; consultant or client titleblocks are not. Untick anything to leave alone.<br>(Insert image here: titleblock families to replace) | |
| 5 | Map unmatched types | BIM lead | If some titleblocks have a type with no same-named type in the standard, send them all to one standard type, map them one at a time, or leave them (reported). | |
| 6 | Choose values and cleanup | BIM lead | Pick whose type parameter values win: **Use the .rfa's values** or **Keep the model's type parameter values**. Then, for replaced families once no sheet uses them: **Delete them** or **Keep them in the model**. | |
| 7 | Check, then update | BIM lead | Choose **Check only (change nothing, just report)**, read the window, then run again with **Update the models**.<br>(Insert image here: Update the models, or check first?) | |

### What You Get
- The standard titleblock in each model; sheets updated with it or moved to it.
- Per model: how many sheets were updated with the family and how many were moved, and the moved sheets to check by eye.
- A report `titleblocks_<date>_<time>.csv` (one row per sheet) and a log in Downloads.

### Check the Result
1. Open the moved sheets listed in the window: the titleblock is the standard and the sheet values (number, name, drawn by) are there.
2. In the CSV, filter the Action column on *updated with family* and *moved*.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Sheets listed as *no matching type* | The standard's types are named differently (for example by role, not size) | Run again and map those types (step 5) |
| Titleblock checked out by someone | Another user owns those sheets | Ask them to relinquish, then run again |
| Sheets with no titleblock, or two | Found while checking | Fix those sheets by hand |
| Every model says "loaded or updated" | The family is always reloaded | Expected |

## Supporting Documents
- Firm Tools Beta user guide (HOWTO.md), Titleblocks section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Revit 2025, 2026-12-07: Cobie_Testing, 8 models, then the type map on model A) | Dalton Webb | 2026-12-10 |
