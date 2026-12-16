---
button: Deploy to Folder
title: Deploy to Folder (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Deploy to Folder

## Purpose
Deploy to Folder sets up a file-based project: it takes the same folder of local models Deploy Models uses, renames them to the firm standard, and saves each one as a new workshared central in a folder you pick (normally the project's Revit folder on the file server). Then it links the models in each building. The source files are not changed.

**Use it when** the project lives on the file server instead of Forma.

**Use something else when:**
- The project goes to Forma: **Deploy Models**.
- The models are already centrals and only need linking: **Link Models** (local models in a folder).

## Scope
For BIM leads setting up file-based projects. Same naming, ET/MP split and building steps as Deploy Models. Existing Revit links are removed from the new centrals; links between models in the same building are added again with relative paths. A file that already exists in the target folder is never overwritten.

Before you start:
- Run it in the Revit version the project will use.
- Close the models in Revit.
- Create the project's Revit folder on the file server (one per building if you want them separate; buildings can share a folder). Avoid the C: drive: the tool warns you.
- Know the project number and name.

## Definitions

| Term | Definition |
|---|---|
| Central | The main workshared model file on the server; each person works in a local copy and syncs to it |
| DISC | Discipline code at the end of a model name: ARCH, STRU, MECH, PLUM, ELECT, FIRE, TELE, INT, SITE, GEN, MP, ET |
| Job file | The `.json` in Downloads (named `..._folder_deploy_...`) that records the run, used to resume it |
| Overlay | Link type that isn't carried into models that link this one (avoids circular links) |
| Relative path | A link path stored relative to the host model, so the set still links after the folder moves |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Start a new deployment | BIM lead | Click **Deploy to Folder** and choose **New deployment**. (To continue a run, choose **Resume a Deploy to Folder job**: see step 10.)<br>(Insert image here: New deployment or resume?) | |
| 2 | Enter the project name | BIM lead | In **New model names**, enter the project name (spaces allowed). | |
| 3 | Pick the models | BIM lead | In **Folder with the template files (.rvt)**, pick the folder of local models (the same one Deploy Models uses). Tick the models to deploy; add linked models from outside the folder if asked. | Deploy Models guide, steps 2 to 4 |
| 4 | Split ET or MP | BIM lead | Only for a combined ET or MP model: choose combined or separate, as in Deploy Models.<br>(Insert image here: How should this MP template be deployed?) | |
| 5 | Enter number, name ending, buildings | BIM lead | Enter the project number, choose **Full code** or **One letter**, and answer **Is this a multi-building project?** (building names and models per building if Yes). | Deploy Models guide, steps 6 and 7 |
| 6 | Pick the target folder | BIM lead | In **Folder to save the new centrals in**, pick the project's Revit folder on the file server. On a multi-building project you're asked once per building.<br>(Insert image here: Folder to save the new centrals in) | Project folder on the file server |
| 7 | Check the preview | BIM lead | The output window lists each current name and its new central path. Anything **Blocked** (including a file that already exists, or a path over 250 characters) stops the run: fix it and start again. | |
| 8 | Choose link placement and confirm | BIM lead | Pick **Origin to origin** or **Shared coordinates** for the new links, then confirm **Save N new centrals...?** Don't use Revit until it finishes.<br>(Insert image here: How should new links be placed?) | Job and log files (Downloads) |
| 9 | Read the result | BIM lead | The **Result** table and closing message: "All centrals are saved..." means it's done. Otherwise fix what the table says. | |
| 10 | Resume if needed | BIM lead | Run **Deploy to Folder** again, choose **Resume a Deploy to Folder job** and pick the job file from Downloads. Centrals already done are skipped. (**Resume Job** is only for Forma deployments.)<br>(Insert image here: Pick a Deploy to Folder job file) | Job file (Downloads) |

### What You Get
- One new workshared central per model in the target folder: `<folder>\<new name>.rvt`.
- A model that wasn't workshared gets worksharing: Shared Levels and Grids, with its discipline as the default workset.
- Links between models in the same building: Overlay, pinned, relative paths, on the preferred `Link_...` workset. Ownership is relinquished.
- Source files unchanged. Job and log files in Downloads named `..._folder_deploy_...`.

### Check the Result
1. Every model in the Result table finished as *linked*.
2. Open one central normally: Revit should offer to create a new local.
3. Check its links in Manage Links: loaded, relative paths, on `Link_...` worksets.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| **Blocked:** file already exists | A central with that name is in the target folder | Pick an empty folder, or move the old file |
| Warning about the C: drive | The target is on this PC, not the file server | Pick the file-server folder unless you're testing |
| **Blocked:** path too long | The full path is over 250 characters | Pick a shorter target folder |
| "These centrals were saved but need fixing first" (on Resume) | A central saved but couldn't be confirmed | Fix it in Revit, then answer the prompt to retry |
| A combined ET model's links go on `LINK_ET` | There's no preferred workset for ET | Expected for now |

## Supporting Documents
- Deploy Models guide: the same steps for Forma, with more detail on each choice.
- Link Models guide: linking centrals later.
- Firm Tools Beta user guide (HOWTO.md): naming rules, multi-building.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Revit 2025, 2026-12-08: 5 templates saved as centrals in a test folder, then Resume). A file-server target hasn't been run yet | Dalton Webb | 2026-12-10 |
