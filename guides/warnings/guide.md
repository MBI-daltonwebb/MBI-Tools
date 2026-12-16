---
button: Warnings
title: Warnings (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Warnings

## Purpose
Warnings groups Revit's warnings by type, most common first, with what to do about the common ones (duplicate instances, overlapping walls, floors and lines, room separation lines over walls, off axis, unenclosed rooms, duplicate marks...). In the open model you can select the elements behind a warning type to fix them.

**Use it when** you're cleaning up a model's warnings, or comparing warning counts across a project.

## Scope
For model authors and BIM leads. Read-only: nothing is fixed for you.

Before you start:
- To fix warnings, open the model and choose **This open model only**.

## Definitions

| Term | Definition |
|---|---|
| Warning type | Revit's warning message, with each instance grouped under it |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Pick the models | Model author | Click **Warnings** and pick the models. Use **This open model only** while fixing. | |
| 2 | Pick the results folder | Model author | A `Warnings_<date>_<time>` folder is made. | |
| 3 | Read the report | Model author | `warnings.html` opens automatically: warning types by count, totals per model, and every warning, with Model and Warning type filters.<br>(Insert image here: warnings.html) | |
| 4 | Select and fix | Model author | Open model only: choose a warning type, then select one or more instances from the list (category, name and Element ID) to find them in Revit, and fix them.<br>(Insert image here: warning instances list) | |

### What You Get
- A `Warnings_<date>_<time>` folder with `warning_types.csv` (one row per type, one count column per model), `warning_models.csv` (totals per model), `warnings.csv` (every warning with element ids) and `warnings.html`.

### Check the Result
1. Run it again after fixing: the counts drop.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| A warning type has no advice | It isn't one of the common types yet | Read Revit's message; fix by hand |

## Supporting Documents
- Firm Tools Beta user guide (HOWTO.md), Warnings section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
