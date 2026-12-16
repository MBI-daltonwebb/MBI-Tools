---
button: Batch Export
title: Batch Export (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Batch Export

## Purpose
Batch Export exports from many models in one go: sheets to PDF and DWG, models to IFC and NWC, with file names built from sheet or Project Information parameters. Run it now in your Revit, or schedule it to run overnight in its own Revit.

**Use it when** a project needs a set of sheets or models exported from several models at once.

## Scope
For BIM leads and model authors. Read-only: models are opened detached with all worksets open, exported and closed unsaved. Each model needs the named PDF and DWG setups and sheet set; a model without one is listed as failed for that format and the other formats carry on. NWC needs the Navisworks exporter installed.

Before you start:
- Set up the PDF and DWG export setups (and sheet sets) in the models, with the same names in each.
- For an overnight job: leave the PC on and stay signed in to Windows; sync models first.

## Definitions

| Term | Definition |
|---|---|
| Export settings | Formats, sheets, file name pattern, setups and output folder, saved as a `.json` |
| File name pattern | Sheet or Project Information parameters in braces, plus `{Model}` and `{Date}`, for example `{Project Number}_{Sheet Number} - {Sheet Name}` |
| Sheet set | A named set of sheets saved in each model |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Set up or load an export | BIM lead | Click **Batch Export**. Choose **Set up an export**, **Load saved export settings (.json)**, or **Scheduled exports (see, run now, remove)**.<br>(Insert image here: Batch Export choice) | Saved export settings |
| 2 | Choose formats and sheets | BIM lead | Tick **PDF**, **DWG**, **IFC** and/or **NWC**. Choose every sheet or a sheet set by name. | |
| 3 | Set names and setups | BIM lead | Type the file name pattern. PDF: one per sheet or one combined PDF per model, then a PDF export setup (or Revit's default). DWG: an export setup (or Revit's default). Pick the output folder, a folder per model or not, and save the settings to rerun.<br>(Insert image here: PDF files) | |
| 4 | Pick the models | BIM lead | The open model, a local folder, a Forma folder, a job file, or the models linked in the open model. | |
| 5 | Export now or schedule | BIM lead | **Export now, in this Revit** (keep Revit running), or **Schedule it (overnight, in its own Revit)**: name the job, pick **Once**, **Every night** or **Every week**, and a 24-hour start time. Say **Yes** to a test run now.<br>(Insert image here: Export now or schedule) | |
| 6 | Read the report | BIM lead | `batch_export_report.csv` in the output folder lists every file and anything that failed. For scheduled jobs, **Scheduled exports** shows next and last run and opens `last_run_log.txt`. | |

### What You Get
- PDF, DWG, IFC and NWC files in the output folder, named by your pattern (repeats get ` (2)`).
- `batch_export_report.csv` listing every file and any failure.
- For a scheduled job: a Windows Task Scheduler task under your login.

### Check the Result
1. A combined PDF has as many pages as the model has sheets (or the sheet set has).
2. Open one DWG and check the views are merged (no xref per viewport).
3. The report has no failed rows you didn't expect.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| NWC failed: "the Navisworks exporter isn't installed on this PC" | No Navisworks exporter | Install it, or untick NWC; the other formats still export |
| A model failed for PDF or DWG | It doesn't have the named setup or sheet set | Add it to that model with the same name |
| The report from the last run is gone | The next run into the same folder overwrote it | Use a new output folder per run |
| A scheduled job didn't run | PC off or signed out, or not signed in to Autodesk for Forma models | Leave the PC on and signed in; check `last_run_log.txt` |

## Supporting Documents
- Firm Tools Beta user guide (HOWTO.md), Batch Export section (including overnight jobs).

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (2026-12-08 and 2026-12-09: PDF, DWG, IFC from 3 models; NWC reported as not installed) | Dalton Webb | 2026-12-10 |
