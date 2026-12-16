---
button: Shared Parameters
title: Shared Parameters (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Shared Parameters

## Purpose
Shared Parameters adds shared parameters to models as project parameters, with the categories, instance or type, and Properties group you choose. Make the setup once, save it, then run it on as many models as you like: the open model, a folder of templates, or a project's Forma models.

**Use it when** models need the firm's shared parameters added in a consistent way.

**Use something else when:**
- Parameters already in the models need a different Properties group: **Parameter Groups**.
- The shared parameter file itself needs editing: **SP File Editor**.
- Families (not projects) need parameters: **Family Batch**.

## Scope
For BIM leads. It adds parameters and missing categories; it never removes categories, never changes a parameter between instance and type, and never touches a different parameter with the same name. Models from another Revit version are skipped (they'd be upgraded). New Yes/No parameters start as **No**; existing values are left alone.

Before you start:
- Have the shared parameter file (the one set in Revit is offered first), or a saved setup `.json`.
- Run **Check only** on several models before adding.
- Linked documents loaded in Revit are read-only: to change one, close its host and use a folder or job file instead.

## Definitions

| Term | Definition |
|---|---|
| Instance / Type | Whether each element has its own value, or each element type |
| Project parameter | A parameter added to the model for chosen categories (shown in Manage > Project Parameters) |
| Properties group | The heading a parameter shows under in the Properties palette |
| Setup | The `.json` that records which parameters, categories, instance/type and group to add |
| Shared parameter file | The `.txt` that defines shared parameters by GUID |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Choose the setup | BIM lead | Click **Shared Parameters**. **Which shared parameters?** Choose **New setup (pick from the shared parameter file)**, the last setup used on this PC, or **Open a saved setup (.json)**.<br>(Insert image here: Which shared parameters?) | Shared parameter file, or setup `.json` |
| 2 | Build a new setup | BIM lead | For a new setup, pick the shared parameter file, then for each set of parameters that share settings:<br>- Tick the parameters (**[hidden]** = not visible in Revit; the description follows the dash).<br>- Tick their categories.<br>- Choose **Instance** or **Type**.<br>- Pick the **Group under (in the Properties palette)**.<br>Answer **Yes** to "Add more..." for another set. At the end, save the setup `.json` so anyone can run it again.<br>(Insert image here: parameter list)<br>(Insert image here: Group under (in the Properties palette)) | |
| 3 | Pick the models | BIM lead | Choose **This open model only**, **Local folder** (`.rvt` and `.rte`), **Forma folder (paste its link)**, **Forma Deploy job file**, or **Models linked in the open model**, then tick the models.<br>(Insert image here: Which models?) | |
| 4 | Check first | BIM lead | For several models choose **Check only (change nothing, just report)**: each model is opened, checked and closed without saving. Read the summary table.<br>(Insert image here: Add them, or check first?) | |
| 5 | Add the parameters | BIM lead | Run again and choose **Add the parameters**. The open model: review and confirm; it's saved or synced. Several models: each is opened, changed, synced (everything relinquished) or saved, and closed. Cloud models whose name doesn't give the Revit year: choose to skip them or open them anyway. | |
| 6 | Read the summary | BIM lead | The summary table shows what each model got and anything skipped or reported. | |

### What You Get
- The parameters in each model, bound to the chosen categories, instance or type, in the chosen Properties group.
- Missing categories added to parameters that were already there (their group unchanged).
- A setup `.json` you can rerun.

### Check the Result
1. In a changed model, open Manage > Project Parameters: the parameters are listed with the right categories.
2. Select an element of one of those categories: the parameter shows under the chosen group.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| "a different parameter named ... is already in the model" | Same name, different GUID or a project parameter | Decide which to keep and fix it by hand (Manage > Project Parameters) |
| Reported: instance vs type differs | Revit can only change that by deleting the parameter and its values | Fix it by hand if needed |
| "The setup's shared parameter file isn't there" | The file moved or you're on another PC | Pick it; parameters match by GUID |
| A model was skipped as another Revit version | It would be upgraded on sync | Upgrade it first, or run in its Revit version |
| Categories noted as missing | The model doesn't have that category | Nothing to do |

## Supporting Documents
- SP File Editor guide: tidy the shared parameter file first.
- Parameter Groups guide.
- Firm Tools Beta user guide (HOWTO.md), Shared Parameters section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Revit 2023: open model, 14 parameters added, 2026-11-16; local folder Check only on 13 files, 2026-11-17) | Dalton Webb | 2026-12-10 |
