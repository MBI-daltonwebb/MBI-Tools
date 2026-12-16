---
button: Deploy Models
title: Deploy Models (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-07
updated: 2026-12-10
---
# Deploy Models

## Purpose
Deploy Models moves a project's local Revit models to Forma as workshared cloud models with firm names, linked to each other. It renames the models to `PN######_NAME_YEAR_DISC`, upgrades them to the Revit version you run it in, uploads them to your Forma folder, and links the models in each building. Your local files are not changed: the tool works on detached copies.

**Use it when** a project's models (or the seed models for a new project) are on a local or network drive and need to go to Forma.

**Use something else when:**
- The project stays on the file server, not Forma: **Deploy to Folder**.
- A Deploy run stopped or ended with errors: **Resume Job**.
- The models are already in Forma and only need linking: **Link Models**.
- Only the model you have open needs its links pointed at the Forma copies: **Relink Active**.

## Scope
For BIM leads and anyone setting up a project in Forma. Covers one Forma project, one or several buildings. Every existing Revit link is removed from the cloud copies; links between the deployed models in the same building are added again. Links across buildings, to unticked models, or to models outside the job are not kept.

Before you start:
- Run it in the Revit version the project will use. That version becomes the year in the names; older models are upgraded, newer ones are blocked.
- Close the models in Revit.
- Create the Forma folder(s) in ACC (one per building for a multi-building project, all in the same Forma project) and keep the folder open in your browser.
- Know the project number (six digits, or `######` if there isn't one yet) and the project name.
- File names must give the discipline: `PN123456_NAME_2023_ARCH`, or template-style names ending `-YEAR-DISC` (`MBI Project Template-2023-A.rvt`). One model per discipline per building.

## Definitions

| Term | Definition |
|---|---|
| APS app | Autodesk Platform Services app from IT; only needed for the "Project ID + folder path" option |
| Cloud model | A Revit model saved to Forma; the team opens it from there instead of a server |
| Detached copy | A copy opened without its central model, so the original file is never changed |
| DISC | Discipline code at the end of a model name: ARCH, STRU, MECH, PLUM, ELECT, FIRE, TELE, INT, SITE, GEN, MP, ET |
| Forma | Autodesk's cloud (Forma / ACC Docs) where the project's Revit models are stored and shared |
| Job file | The `.json` in Downloads that records a Deploy run, used by Resume Job and Link Models |
| Origin to origin / Shared coordinates | How a link is placed: by each model's internal origin, or by the shared coordinate system |
| Overlay | Link type that isn't carried into models that link this one (avoids circular links) |
| Workshared | A model several people can work in at once, split into worksets |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Start Deploy Models | BIM lead | Click **Deploy Models**. In **New model names**, enter the project name (spaces allowed, for example `San Diego`) and click OK. It goes into the new names and labels this run's job and log files in Downloads.<br>(Insert image here: New model names: project name) | |
| 2 | Pick the models folder | BIM lead | In **Folder with the local Revit models**, pick the folder. Models in subfolders one level down are included (one subfolder per building works). Folders starting with `_`, or named backup or archive, are skipped. | |
| 3 | Tick the models | BIM lead | In **Which models should be deployed?**, untick models the project doesn't need, then click **Deploy ticked models**. Links to unticked models are removed from the cloud copies.<br>(Insert image here: Which models should be deployed?) | |
| 4 | Add outside links | BIM lead | Only if the models link to models outside the folder: **Linked models outside the folder** lists them. Tick the ones to deploy too and click **Add ticked models**. It can appear again if those models link further models.<br>(Insert image here: Linked models outside the folder) | |
| 5 | Split ET or MP | BIM lead | Only for a combined ET or MP model. ET: **One combined ET model** or **Separate ELECT and TELE models**. MP: **One combined MP model**, **MECH only**, **PLUM only**, or **Separate MECH and PLUM models**.<br>(Insert image here: How should this MP template be deployed?) | |
| 6 | Enter number and name ending | BIM lead | Enter the project number: six digits, or `######`. It's pre-filled from the first model's name when it has one. Then choose how names end: **Full code (..._2025_ARCH)** or **One letter (..._2025_A)**.<br>(Insert image here: Project number)<br>(Insert image here: How should the discipline be written?) | Naming rules (HOWTO section 7) |
| 7 | Answer multi-building | BIM lead | **Is this a multi-building project?** **No**: one folder, no building names. **Yes**:<br>- Enter the building names, comma separated (pre-filled from subfolder names; spaces become hyphens).<br>- For each building, tick its models and click **Assign to** that building. A model can go to more than one building; every model must be assigned.<br>- Check the summary and click **Yes**.<br>(Insert image here: Is this a multi-building project?) | Multi-building (HOWTO section 8) |
| 8 | Paste the Forma folder | BIM lead | **How do you want to pick the Forma folder(s)?** Choose **Paste Forma folder link**. In **Forma folder**, open the folder in Forma Docs, copy the whole address bar, paste it and click OK (once per building). Use **Project ID + folder path** only if the APS app is set up on your PC.<br>(Insert image here: Forma folder: paste the address) | Forma folder(s) in ACC |
| 9 | Check the preview | BIM lead | The pyRevit output window lists each model's current name, building, discipline, new cloud name, source links removed and same-building links to add, then warnings. Anything **Blocked** stops the run and nothing is uploaded: fix it and start again.<br>(Insert image here: Forma deployment preview) | |
| 10 | Choose link placement | BIM lead | Only if links will be added: **Origin to origin** for models from the same template; **Shared coordinates** only if the models already share coordinates.<br>(Insert image here: How should new links be placed?) | |
| 11 | Confirm and wait | BIM lead | Confirm **Upload N models to Forma...?** with **Yes**. Don't use Revit until it finishes. The output window shows the log file's path and each step.<br>(Insert image here: Upload models to Forma?) | Job and log files (Downloads) |
| 12 | Read the result | BIM lead | Read the **Result** table and the closing message. "All models are in Forma..." means it's done. "Finished with N error(s)" or "Deployment is incomplete": fix what the Note column says, then run **Resume Job**.<br>(Insert image here: Result table) | Resume Job guide |

### What You Get
- Cloud models in your Forma folder(s), named `PN######_NAME_YEAR_DISC` (or `PN######_NAME_BUILDING_YEAR_DISC`), workshared, in the Revit version you ran it in.
- Each model linked to the other deployed models in its building: **Overlay**, pinned, on its `Link_...` workset (made if missing), placed the way you chose.
- Cloud copies keep only the `Link_...` worksets they need; your local files and templates keep theirs.
- Your local files are unchanged.
- Job and log files in Downloads: `<project name>_forma_deploy_<date and time>_job.json` and `..._log.txt`. Keep the job file until the project is set up.

### Check the Result
1. In the Result table every model's Status is **relinked** and the Note column is empty.
2. In Forma, the folder has every model with its new name.
3. Open one or two cloud models and run **Links and Coordinates** on the open model: links loaded, pinned, on the right worksets, coordinates lined up, cloud worksharing OK.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| **Blocked:** name isn't `PN######_...` | The discipline can't be read from the file name | Rename the file to the firm format, or untick it in the first list |
| **Blocked:** is Revit 20XX; this is Revit 20YY | The model is newer than the Revit you're running | Run Deploy Models in that Revit version |
| **Blocked:** more than one ARCH model | Two models with the same discipline in one building | Keep one per discipline per building; untick the extra one |
| "Close these models in Revit first" | A model in the set is open | Close it and run again |
| "Those folders are in different Forma projects" | Building folders came from different projects | Use folders in one Forma project |
| "These models weren't assigned to any building" | A model wasn't ticked for any building | Run again and assign it, or untick it in the first list |
| "No .rvt files in that folder or its subfolders" | Wrong folder, or models deeper than one subfolder | Pick the folder that holds the models |
| "The hub ID isn't set yet" | The tool isn't configured on this PC | Ask the BIM team to set the hub ID |
| Status **failed**, Note "Uploaded, but ..." | Cloud worksharing couldn't be confirmed, so it wasn't linked | Check the model in Revit/Forma, then **Resume Job** and answer Yes to retry it |
| Status **failed**, Note "Upload failed: ..." | The upload stopped (the Note has Revit's error) | Fix the cause, then **Resume Job**; models already up are skipped |
| A link is missing after the run | It linked another building, an unticked model, or one outside the job | Expected. Add it with **Link Models** or **Relink Active** if needed |

## Supporting Documents
- Resume Job guide: finish a run that stopped or had errors.
- Deploy to Folder guide: the same process for file-server projects.
- Link Models and Relink Active guides: linking after the fact.
- Links and Coordinates guide: check the deployed models.
- Firm Tools Beta user guide (HOWTO.md): workflows A (new project), B (existing local project), C (multi-building), naming rules.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Revit 2025: 8-model Cobie_Testing deployment 2026-12-03; SANDBOX run 2026-12-08) | Dalton Webb | 2026-12-10 |
