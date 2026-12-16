---
button: Link Models
title: Link Models (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Link Models

## Purpose
Link Models links a set of models that were never linked to each other: every model gets an Overlay link to every other model it doesn't link yet. Existing links are never duplicated.

**Use it when** a local model set, or a set of cloud models, needs linking separately from a deployment.

**Use something else when:**
- You're deploying to Forma: **Deploy Models** already adds the same-building links.
- Only the open model's links need pointing at Forma copies: **Relink Active**.

## Scope
For BIM leads. Works on cloud models from a Deploy job file, cloud models in an ACC folder, or local models in a folder. Each model is opened, linked, synced or saved, and closed.

Before you start:
- Close the models in Revit.
- For an ACC folder: the APS app credentials must be set up on your PC.
- Know whether the models were made from the same template (origin to origin) or already share coordinates.

## Definitions

| Term | Definition |
|---|---|
| APS app | Autodesk Platform Services app from IT; needed to list models in an ACC folder |
| Job file | The `.json` from Deploy Models in Downloads |
| Overlay | Link type that isn't carried into models that link this one (avoids circular links) |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Choose the models | BIM lead | Click **Link Models**. **Which models do you want to link together?** Choose **Cloud models from a job file**, **Cloud models from an ACC folder**, or **Local models in a folder**.<br>(Insert image here: Which models do you want to link together?) | |
| 2 | Point to them | BIM lead | Job file: pick it (the picker opens in Downloads).<br>ACC folder: paste its Forma Docs address bar and choose whether to include subfolders.<br>Local folder: pick it and answer **Include immediate subfolders?** | Job file, or ACC folder link |
| 3 | Choose placement | BIM lead | **Origin to origin** for models from the same template; **Shared coordinates** only if they already share coordinates.<br>(Insert image here: How should the links be placed?) | |
| 4 | Check and confirm | BIM lead | Check the preview in the output window and confirm. For an ACC folder the preview shows possible links; existing ones are skipped as each model opens. | |
| 5 | Wait and read the result | BIM lead | Each model is opened, linked, synced or saved, and closed. "Done. Every model now links the others." means it finished. | |

### What You Get
- Every model linked to every other model in the set, Overlay, pinned.
- In workshared models, each link on its preferred discipline workset (created if missing).
- For an ACC folder: a standalone log in Downloads.

### Check the Result
1. Open one model and check Manage Links: one link per other model, no duplicates.
2. Run **Links and Coordinates** on the open model.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| "Finished with N error(s)" | A model couldn't be opened, linked or synced | Read the log, fix it, run again (existing links are skipped) |
| ACC folder option fails | The APS app isn't set up on this PC | Use the job file option, or ask the BIM team for the APS app |

## Supporting Documents
- Deploy Models guide.
- Firm Tools Beta user guide (HOWTO.md), Link Models section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
