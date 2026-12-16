---
button: Parameter Groups
title: Parameter Groups (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Parameter Groups

## Purpose
Parameter Groups moves shared parameters that are already in models to a different group in the Properties palette. Only the group changes: categories, instance or type, and values stay as they are.

**Use it when** project shared parameters show under the wrong heading in the Properties palette.

**Use something else when:**
- The parameters aren't in the models yet: **Shared Parameters** (it leaves an existing parameter's group alone).

## Scope
For BIM leads. One destination group per run; run it again for another group. A selected parameter that isn't bound as a project shared parameter in a model is reported and left unchanged.

Before you start:
- Open a project model that has the parameters you want to move. It supplies the names and GUIDs; no setup or shared parameter file is needed.

## Definitions

| Term | Definition |
|---|---|
| Binding | How a parameter is attached to a model: its categories and instance or type |
| Properties group | The heading a parameter shows under in the Properties palette |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Tick the parameters | BIM lead | With the model open, click **Parameter Groups** and tick the shared parameters to move.<br>(Insert image here: parameter list) | |
| 2 | Pick the destination group | BIM lead | Pick one group in **Properties group for selected parameters**.<br>(Insert image here: Properties group for selected parameters) | |
| 3 | Pick the models | BIM lead | Same choices as Shared Parameters: the open model, a local folder, a Forma folder, a job file, or the models linked in the open model. | |
| 4 | Check first | BIM lead | Choose **Check only**: models are opened and inspected, nothing is saved.<br>(Insert image here: Move the selected parameters, or check first?) | |
| 5 | Move the groups | BIM lead | Run again with **Move groups**. Changes are saved or synced, and workshared changes are relinquished. Cloud models whose name doesn't give the Revit year get the skip / open anyway choice. | |

### What You Get
- The selected parameters under the new Properties group in each model, with their categories, instance or type, and values unchanged.

### Check the Result
1. Select an element in a changed model: the parameter shows under the new group.
2. Its value is the same as before.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Reported: not bound | The parameter isn't a project shared parameter in that model | Add it with Shared Parameters first, if it's needed there |
| A model was skipped as another Revit version | It would be upgraded on sync | Run in its Revit version |

## Supporting Documents
- Shared Parameters guide.
- Firm Tools Beta user guide (HOWTO.md), Parameter Groups section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
