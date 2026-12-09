---
button: Deploy Models
status: Tested
tested_in: Revit 2025
created: 2026-12-07
updated: 2026-12-07
---
# Deploy Models

## Summary
How to move a project's local Revit models to Forma as workshared cloud models with firm names,
linked to each other. For BIM leads and anyone setting up a project in Forma.

## Overview
Deploy Models takes a folder of local Revit models, renames them to the firm standard
(`PN######_NAME_YEAR_DISC`), upgrades them to the Revit version you run it in, uploads them to
your Forma folder as workshared cloud models, and links them to each other. Your local files
are not changed: the tool works on detached copies.

Every existing Revit link is removed from the cloud copies, then the tool adds fresh links
between the deployed models in the same building. A job file and a log are saved in your
Downloads folder so a run that stops can be finished with **Resume Job**.

**Use it when** you have a project's models on a local or network drive and need them in Forma.

**Use something else when:**
- You're starting a new project: run Deploy Models on the seed models folder; the seed files
  aren't changed.
- The project is file-based (centrals on the file server, no Forma): **Deploy to Folder**.
- A Deploy run stopped or ended with errors: **Resume Job**.
- The models are already in Forma and only need linking: **Link Models**.
- Only the model you have open needs its links pointed at the Forma copies: **Relink Active**.
- You need a copy of a project's Forma models for a translated drawing set: **Translation Copy**.

## Content / Details

### Before you start
- **Revit version:** run it in the Revit version the project will use. That version becomes the
  year in the new names, and older models are upgraded. Models saved in a newer Revit are blocked.
- **Close the models** in Revit.
- **Forma folder(s):** create them in ACC first, one per building for a multi-building project,
  all in the same Forma project. Keep the folder open in your browser: you'll paste its address.
  You need permission to upload to it.
- **Project number and name:** six digits (or `######` if there isn't one yet), and the
  project name. Spaces are allowed in the name.
- **File names:** the tool reads the discipline from the file name. Standard names
  (`PN123456_NAME_2023_ARCH`) and template-style names ending `-YEAR-DISC`
  (`MBI Project Template-2023-A.rvt`) work. Anything else is blocked in the preview.
- **One model per discipline** per building.
- **Time:** large sets take a while. Don't use Revit until it finishes.

### Steps
1. Click **Deploy Models**.
2. In **New model names**, enter the project name (for example `San Diego`) and click OK. It goes
   into the new model names and labels this run's job and log files in Downloads.
   ![New model names: project name](img/02-project-name.png)
3. In **Folder with the local Revit models**, pick the folder. Models in subfolders one level
   down are included (useful for one subfolder per building). Folders starting with `_`, or named
   backup or archive, are skipped.
4. In **Which models should be deployed?**, untick any models the project doesn't need, then
   click **Deploy ticked models**. Links to unticked models are removed from the cloud copies.
   ![Which models should be deployed?](img/04-pick-models.png)
5. Only if the models link to models outside the folder: **Linked models outside the folder**
   lists them. Tick the ones to deploy too and click **Add ticked models**. Unticked ones won't be
   linked in the cloud. This can appear again if the added models link further models.
   ![Linked models outside the folder](img/05-outside-links.png)
6. Only for a combined ET or MP template: choose how to deploy it.
   ET: **One combined ET model** or **Separate ELECT and TELE models**.
   MP: **One combined MP model**, **MECH only**, **PLUM only**, or **Separate MECH and PLUM models**.
   ![How should this MP template be deployed?](img/06-mp-et.png)
7. Enter the **project number**: six digits, or `######` if there isn't one. It's pre-filled from
   the first model's name when it has one.
   ![Project number](img/07-project-number.png)
8. Choose how names end: **Full code (..._2025_ARCH)** or **One letter (..._2025_A)**. The style
   your current models use is listed first.
   ![How should the discipline be written?](img/08-name-ending.png)
9. **Is this a multi-building project?** Click **No** for one Forma folder with no building names.
   Click **Yes** to give each model a building name and send each building to its own folder,
   then:
   ![Is this a multi-building project?](img/09-multi-building.png)
- Enter the building names, comma separated (for example `LIBRARY, GYM`). They're pre-filled
  from the subfolder names. Letters, numbers and hyphens; spaces become hyphens.
- For each building, tick its models and click **Assign to** that building. A model can go to
  more than one building; each tick becomes its own cloud model. Every model must be assigned.
- Check the summary of what goes where and click **Yes**.
10. **How do you want to pick the Forma folder(s)?** Choose **Paste Forma folder link**. (Use
    **Project ID + folder path** only if the APS app from IT is set up on your PC.)
    ![How do you want to pick the Forma folder(s)?](img/10-folder-choice.png)
11. In **Forma folder**, open the folder in Forma Docs, copy the whole address bar, paste it and
    click OK. For a multi-building project you're asked once per building.
    ![Forma folder: paste the address](img/11-forma-link.png)
12. **Check the preview** in the pyRevit output window. It shows the folder, each model's current
    name, building, discipline, new cloud name, how many source links will be removed and how many
    same-building links will be added, then any warnings. If anything is marked **Blocked**, the
    tool stops here and nothing is uploaded: fix it and run Deploy Models again.
    ![Forma deployment preview](img/12-preview.png)
13. Only if links will be added: choose how they're placed. **Origin to origin** for models made
    from the same template. **Shared coordinates** only if the models already share coordinates.
    ![How should new links be placed?](img/13-placement.png)
14. Confirm **Upload N models to Forma...?** with **Yes**. Leave Revit alone until it finishes.
    The output window shows the log file's path and each step as it runs.
    ![Upload models to Forma?](img/14-confirm.png)
15. Read the **Result** table and the closing message:
    "All models are in Forma..." means it's done. "Finished with N error(s)" or "Deployment is
    incomplete" means fix what the table's Note column says, then run **Resume Job**.
    ![Result table](img/15-result.png)

### What you get
- **Cloud models** in your Forma folder(s), named `PN######_NAME_YEAR_DISC` (or
  `PN######_NAME_BUILDING_YEAR_DISC`), workshared, in the Revit version you ran it in.
- **Links:** every old Revit link is removed. Each model is linked to the other deployed models
  in its building as **Overlay**, pinned, on its `Link_...` workset (made if missing), placed the
  way you chose. Links across buildings, to unticked models, or to models outside the job are not
  kept.
- **Worksets:** cloud copies keep only the `Link_...` worksets they need. Your local files and
  templates keep theirs.
- **Your local files are unchanged.**
- **Job and log files** in Downloads: `<project name>_forma_deploy_<date and time>_job.json` and
  `..._log.txt`. Resume Job and Link Models use the job file; keep it until the project is set up.

### Check the result
1. In the Result table every model's Status is **relinked** and the Note column is empty.
2. In Forma, the folder has every model with its new name.
3. Open one or two of the cloud models and run **Links and Coordinates** on the open model: links
   loaded, pinned, on the right worksets, coordinates lined up, cloud worksharing OK.

### Problems and fixes
| Message or symptom | Why | What to do |
|---|---|---|
| **Blocked:** name isn't `PN######_...` | The discipline can't be read from the file name | Rename the file to the firm format, or untick it in the first list |
| **Blocked:** is Revit 20XX; this is Revit 20YY | The model is newer than the Revit you're running | Run Deploy Models in that Revit version |
| **Blocked:** more than one ARCH model | Two models with the same discipline in one building | Keep one per discipline per building; untick the extra one |
| "Close these models in Revit first" | A model in the set is open | Close it and run again |
| "Those folders are in different Forma projects" | Building folders were pasted from different projects | Use folders in one Forma project |
| "These models weren't assigned to any building" | A model wasn't ticked for any building | Run again and assign it, or untick it in the first list |
| "No .rvt files in that folder or its subfolders" | Wrong folder, or the models are deeper than one subfolder | Pick the folder that holds the models |
| "The hub ID isn't set yet" | The tool isn't configured on this PC | Ask the BIM team to set the hub ID |
| Status **failed**, Note "Uploaded, but ..." | The model went up, but cloud worksharing couldn't be confirmed, so it wasn't linked | Check the model in Revit/Forma, then **Resume Job** and answer Yes to retry it |
| Status **failed**, Note "Upload failed: ..." | The upload itself stopped (the Note has Revit's error) | Fix the cause, then **Resume Job**; models already up are skipped |
| A link is missing after the run | The source linked a model in another building, an unticked model, or one outside the job | Expected. Add it with **Link Models** or **Relink Active** if it's needed |

## Related Articles / Supporting Documents
- **Deploy to Folder**: the same steps for a file-based project.
- **Resume Job**: finish a Deploy run that stopped or had errors.
- **Link Models** and **Relink Active**: linking after the fact.
- **Links and Coordinates**: check the deployed models.
- Firm Revit tools user guide (HOWTO): workflows A (new project), B (existing local project),
  C (multi-building), naming rules.

## Definitions & Acronyms
| Term | Definition |
|---|---|
| Forma | Autodesk's cloud (Forma / ACC Docs) where the project's Revit models are stored and shared |
| Cloud model | A Revit model saved to Forma; the team opens it from there instead of a server |
| Workshared | A model several people can work in at once, split into worksets |
| Detached copy | A copy opened without its central model, so the original file is never changed |
| Overlay | Link type that isn't carried into models that link this one (avoids circular links) |
| Origin to origin / Shared coordinates | How a link is placed: by each model's internal origin, or by the shared coordinate system |
| Job file | The `.json` in Downloads that records a Deploy run, used by Resume Job and Link Models |
| APS app | An Autodesk Platform Services app from IT; only needed for the "Project ID + folder path" option |
| DISC | Discipline code at the end of a model name: ARCH, STRU, MECH, PLUM, ELECT, FIRE, TELE, INT, SITE, GEN, MP, ET |

## Revision History
| Version | Date Published | Owner | Changes Made |
|---|---|---|---|
| 1.0 | 2026-12-07 | Dalton Webb | Written from the tool's code and its Revit test runs (Revit 2025: 8-model Cobie_Testing deployment, 2026-12-03) |

## Lessons Learned
None yet.
