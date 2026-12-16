---
button: Standards Audit
title: Standards Audit (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Standards Audit

## Purpose
Standards Audit reads the standards in a set of models or templates (line styles, view filters, view templates, materials, families and more) and writes them to CSV files and a dashboard that compares the models side by side. It replaces the Dynamo "File review" graph.

**Use it when** you need to see how a project's models, or the firm templates, differ in their standards.

**Use something else when:**
- You want to combine earlier runs into one comparison: **Build Dashboard**.
- You want to put standards into models: the **Setup** panel tools.

## Scope
For BIM leads. Read-only: models are opened, read and closed without saving; workshared models open detached, so the central is never touched.

Before you start:
- Know where the models are: a local folder, a Forma folder (needs the APS app), a Deploy job file, or the models linked in the open model.
- Pick a results folder with room for one subfolder per run.

## Definitions

| Term | Definition |
|---|---|
| Inventory | One kind of standard that's read and compared (line styles, view filters, materials...) |
| Run | One `ModelAudit_<date>_<time>` folder: one CSV per inventory, a log and `dashboard.html` |
| Baseline | The model the others are compared against in the dashboard |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Choose where the models are | BIM lead | Click **Standards Audit** and pick **Local folder** (subfolders on/off, `.rvt` / `.rte`), **Forma folder (paste its link)**, **Forma Deploy job file**, or **Models linked in the open model**.<br>(Insert image here: Which models do you want to audit?) | |
| 2 | Tick the models | BIM lead | Tick the models to audit. | |
| 3 | Pick the results folder | BIM lead | Pick where results go. A new `ModelAudit_<date>_<time>` folder is made. Let it run. | |
| 4 | Read the dashboard | BIM lead | `dashboard.html` opens when it's done. Pick a **Baseline** (or **None**), and use **Export findings** for a Markdown report or **Export results** for one inventory as CSV.<br>(Insert image here: dashboard.html) | |

### What You Get
- A `ModelAudit_<date>_<time>` folder: one CSV per inventory, a log, and `dashboard.html`.

### Check the Result
1. The dashboard lists every model you ticked.
2. Spot-check one inventory against a model in Revit (for example its line styles).

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Forma folder option says it needs the APS app | Listing an ACC folder needs the APS app | Use a Deploy job file or the linked models instead, or ask IT for the APS app |
| A model is missing from the dashboard | It failed to open (see the log) | Fix it and audit it again into the same results folder, then Build Dashboard |

## Supporting Documents
- Build Dashboard guide.
- Model Audit how-to: `FirmToolsBeta.extension/docs/model-audit-howto.md`.
- Firm Tools Beta user guide (HOWTO.md), Standards Audit section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (first cloud runs 2026-11-13; dashboard exports confirmed 2026-12-03) | Dalton Webb | 2026-12-10 |
