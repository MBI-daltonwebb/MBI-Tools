---
button: Build Dashboard
title: Build Dashboard (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Build Dashboard

## Purpose
Build Dashboard combines Standards Audit runs into one dashboard, for example the firm templates from one run against a project's cloud models from another. Old Dynamo "File review" run folders work too.

**Use it when** you want to compare models that were audited in separate runs, or every building of a multi-building project.

## Scope
For BIM leads. It reads run folders only; no model is opened.

Before you start:
- Have the Standards Audit run folders (or a folder that holds several runs).

## Definitions

| Term | Definition |
|---|---|
| Run folder | A `ModelAudit_<date>_<time>` folder from Standards Audit |
| Baseline | The model the others are compared against; **None** compares the models with each other |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Pick the runs | BIM lead | Click **Build Dashboard**. Pick one run folder, or a folder of runs and tick which ones.<br>(Insert image here: pick the runs) | Run folders |
| 2 | Open the dashboard | BIM lead | The dashboard opens. Use the **Building** and **Discipline** pickers to show one building or one discipline (read from the model names). | |
| 3 | Set the baseline | BIM lead | Pick the **Baseline** model, or **None**. | |
| 4 | Export | BIM lead | **Export findings** (top right): a Markdown report on the ticked models, with **Download .md** and **Copy all** (use Copy all if nothing downloads, for example from a Teams or OneDrive preview). **Export results**: every record of one inventory as CSV.<br>(Insert image here: Export findings) | |

### What You Get
- One dashboard comparing every model in the runs you picked.
- Optional findings report (Markdown, ready for review or Copilot) and CSV exports.

### Check the Result
1. Every model from the picked runs is in the dashboard.
2. For a multi-building project, the Building picker lists each building.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| **Download .md** does nothing | The dashboard is open in a preview (Teams, OneDrive) | Use **Copy all**, or open the file from disk in Edge or Chrome |

## Supporting Documents
- Standards Audit guide.
- Model Audit how-to: `FirmToolsBeta.extension/docs/model-audit-howto.md`, Export findings.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Export findings and Export results confirmed 2026-12-03) | Dalton Webb | 2026-12-10 |
