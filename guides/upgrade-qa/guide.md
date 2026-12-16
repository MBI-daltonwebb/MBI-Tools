---
button: Upgrade QA
title: Upgrade QA (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Upgrade QA

## Purpose
Upgrade QA checks what a Revit upgrade changed. Audit the models before the upgrade, audit the upgraded models, then compare the two runs. The report lists anything missing, moved or changed, so you can confirm an upgrade before teams use the new files.

**Use it when** templates, seed models or project models are upgraded to a new Revit version.

## Scope
For BIM leads. Read-only: models are opened detached with all worksets open, read and closed without saving. Compared: family instances, dimensions, tags and text notes (by element), element counts per category, sheets and viewports, every schedule cell, room/area/space values, links and shared coordinates, and warning types.

Before you start:
- Have every linked model loaded in both runs (tags and dimensions on linked elements can't be checked otherwise).
- If you audit the open model, close it first when it has closed worksets.

## Definitions

| Term | Definition |
|---|---|
| Audit run | A `UpgradeQA_<date>_<time>` folder with one `.json` per model |
| Problem | Anything missing, moved or changed (tolerance 0.001 ft, about 1/64", and 0.001°) |
| Check | New or more elements, new warning types, room/area/volume changes (Revit's room calculation changed) |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Audit before | BIM lead | Click **Upgrade QA**, choose **Audit models (before or after an upgrade)**, pick the models (same choices as Standards Audit) and where runs go.<br>(Insert image here: Upgrade QA: what do you want to do?) | |
| 2 | Upgrade | BIM lead | Upgrade the models (for example with **Upgrade Files**). | Upgrade Files guide |
| 3 | Audit after | BIM lead | Run **Audit models** again on the upgraded models. | |
| 4 | Compare | BIM lead | Answer **Compare this run with an earlier run now?** with Yes, or later choose **Compare two audit runs**, pick the folder, then the later and the earlier run. Models pair by name with the Revit year ignored. | |
| 5 | Read the report | BIM lead | `upgrade_qa.html` opens automatically: filter by Model, Area and Level. Work through the **Problem** rows, then judge the **Check** rows.<br>(Insert image here: upgrade_qa.html) | `upgrade_findings.csv`, `upgrade_summary.csv` |

### What You Get
- A `UpgradeCompare_<date>_<time>` folder next to the later run with `upgrade_qa.html`, `upgrade_findings.csv` (every difference), `upgrade_summary.csv` (instances by category and type) and `upgrade_counts.csv`.

### Check the Result
1. No **Problem** rows, or each one explained.
2. "Links loaded differently" doesn't appear (otherwise rerun with the same links loaded).

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| "Links loaded differently" | A link was loaded in one run and not the other | Load every link and audit again; meanwhile those tags and dimensions are Check |
| Many elements missing in the open model | It had closed worksets | Close the model and audit it from a folder or Forma |
| Room or area values changed | Revit's room calculation changed | Expected: judge the difference shown |

## Supporting Documents
- Upgrade Files guide.
- Links and Coordinates guide (its findings also run on the later run).
- Firm Tools Beta user guide (HOWTO.md), Upgrade QA section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Revit 2025, 2026-12-09: SANDBOX ARCH and STRU audited twice from Forma and compared) | Dalton Webb | 2026-12-10 |
