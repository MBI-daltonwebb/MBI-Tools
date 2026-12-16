---
button: Relink Active
title: Relink Active (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Relink Active

## Purpose
Relink Active points the links in the model you have open at their cloud models from a Deploy job file. Placement, visibility overrides and Overlay/Attachment stay the same.

**Use it when** a model still links the local originals after a deployment, and you want those links on the Forma copies.

**Use something else when:**
- Several closed models need linking: **Link Models**.

## Scope
For BIM leads and model authors. Only the open model changes. On a workshared model the tool syncs, so any other pending changes in that model are synced too.

Before you start:
- Open the model.
- Have the Deploy job file (Downloads) for the project.

## Definitions

| Term | Definition |
|---|---|
| Job file | The `.json` from Deploy Models in Downloads: which local model became which cloud model |
| Relink | Point an existing link at a different file, keeping where and how it's placed |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Pick the job file | BIM lead | With the model open, click **Relink Active** and pick the job file.<br>(Insert image here: Pick a Forma Deploy job file) | Job file (Downloads) |
| 2 | Check and confirm | BIM lead | Check the preview in the output window, then confirm **Relink N link(s)...?**<br>(Insert image here: Relink confirmation) | |
| 3 | Let it save | BIM lead | The tool saves or syncs the model and relinquishes ownership. | |

### What You Get
- The open model's links pointing at the cloud models, placement and overrides unchanged.

### Check the Result
1. Manage Links shows cloud paths for the relinked models.
2. Links sit where they did before.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| "Open a project model first." | No model is open | Open the model, then click again |
| "Nothing to relink." | No link matches a model in the job | See the output window for why; check you picked the right job file |

## Supporting Documents
- Deploy Models guide.
- Firm Tools Beta user guide (HOWTO.md), Relink Active section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
