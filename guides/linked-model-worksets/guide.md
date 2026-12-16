---
button: Linked Model Worksets
title: Linked Model Worksets (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Linked Model Worksets

## Purpose
Linked Model Worksets creates the firm's link worksets in the open workshared model and moves each linked model onto the workset for its discipline (for example ARCH to `Link_Architecture`). The workset for the host model's own discipline is left out.

**Use it when** a model's links are on the wrong worksets, or its link worksets are missing.

## Scope
For BIM leads and model managers. Only works in a workshared model. It doesn't remove old worksets, change links of the host's own discipline, or move nested links or other elements. Linked models whose names don't give a discipline are listed and left where they are.

Before you start:
- Open the host model (workshared).

## Definitions

| Term | Definition |
|---|---|
| Link worksets | `Link_Architecture`, `Link_Electrical`, `Link_Fire`, `Link_General`, `Link_Interiors`, `Link_Mechanical` (also combined MP), `Link_Plumbing`, `Link_Structural`, `Link_Telecom` |
| Host discipline | The open model's discipline, read from its name (`STRUC` counts as structural) |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Run it | BIM lead | With the host model open, click **Linked Model Worksets**. If the host's discipline can't be read from its name, pick it.<br>(Insert image here: select this model's discipline) | |
| 2 | Review and confirm | BIM lead | Review the worksets to create and the link instances to move, then confirm. The worksets are created even when there are no links to move.<br>(Insert image here: Linked Model Worksets preview) | |
| 3 | Let it save | BIM lead | The tool creates the worksets, moves the links, and saves or syncs the model with ownership relinquished. | |

### What You Get
- The link worksets (except the host's own) in the model.
- Each recognized link instance on its discipline's workset.

### Check the Result
1. Manage > Worksets lists the new `Link_...` worksets.
2. Select a link: its Workset is the matching `Link_...` one.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| The button says the model isn't workshared | It only works in workshared models | Enable worksharing first |
| A link was listed as unrecognized | Its name doesn't give a discipline | Move it by hand, or rename the model |
| Sync failure reported | Another user owns something it needed | Ask them to sync and relinquish, then run again |

## Supporting Documents
- Links and Coordinates guide (checks link worksets across a project).
- Firm Tools Beta user guide (HOWTO.md), Linked Model Worksets section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
