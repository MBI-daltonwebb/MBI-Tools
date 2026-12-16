---
button: Translation Copy
title: Translation Copy (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Translation Copy

## Purpose
Translation Copy copies the open model and every Forma model it links into a new Forma folder with the same names, then points the copies' links at each other. Use the copies for a translated (other-language) drawing set: text from linked models comes from the translated copies, and every link keeps its placement, so exports line up with the originals. The originals are not changed.

**Use it when** a project needs a translated drawing set made from copies of its Forma models.

**Use something else when:**
- You're moving local models to Forma: **Deploy Models**.

## Scope
For BIM leads preparing a translated set. Two steps: Step 1 reads the open host model's links and saves a record; Step 2 makes the copies with those models closed. The tool does most of the work, not all of it: plan a cleanup pass after Step 2, because some links need a person to decide. CAD, IFC, image and keynote links in the copies still point at the original files.

Before you start:
- Make a new, empty folder in Forma Docs for the copies.
- Use the same Revit version as the project.
- Open the host model (usually the G sheets model) from Forma with its links loaded.

## Definitions

| Term | Definition |
|---|---|
| Copy set | The host model, every model it links, and links loaded inside those |
| Host model | The model you start from, usually the G sheets model |
| Link report | `..._links_report.html` (and `.csv`) next to the record: links still to sort out |
| Not copied | Models linked only inside other models; unloaded in the copies and listed in the report |
| Record | The `.json` saved in Downloads by Step 1; Step 2 works from it and can be run again on it |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Start Step 1 in the host | BIM lead | With the host model open, click **Translation Copy** and pick **Step 1: read the open model's links and save a record**. Step 1 never opens other models.<br>(Insert image here: Translation Copy step choice) | |
| 2 | Review the copy set | BIM lead | Read the list in the output window, especially **Check these**: local links stay on the original file; models from another ACC project are still copied into the new folder. Two different models with the same name block the run. | |
| 3 | Untick models to wait | BIM lead | In **Models to copy now**, untick any model you don't want copied yet. Links to it keep pointing at the original until you copy it in a later Step 2.<br>(Insert image here: Models to copy now) | |
| 4 | Paste the target folder | BIM lead | Paste the address of the new folder (open it in Forma Docs, copy the whole address bar). Optionally name the set. Confirm: a record is saved in Downloads. Nothing is copied yet.<br>(Insert image here: Translation Copy: target folder) | New, empty Forma folder |
| 5 | Close the models | BIM lead | Close the host model so none of the listed models is open or loaded as a link. Close other models too: Revit needs the memory. | |
| 6 | Run Step 2 | BIM lead | Click **Translation Copy**, pick **Step 2: make the copies from a saved record**, and pick the record. If models were left out last time, tick any to copy now. Confirm **Copy N model(s)...?** and don't use Revit until it finishes.<br>(Insert image here: Pick a translation copy record) | Record (Downloads) |
| 7 | Read the link report | BIM lead | The report opens in your browser when Step 2 finishes. Sections: **Not copied**, **Links to fix**, **Still pointing at the original**, **Unloaded in the original too** (nothing to do).<br>(Insert image here: link report) | Link report (.html, .csv) |
| 8 | Rerun if anything failed | BIM lead | Fix the cause and run Step 2 again on the same record. Finished models are skipped and nothing is copied twice. | Log next to the record |
| 9 | Clean up the links | BIM lead | Open each copy with rows in the report and fix them in Manage Links:<br>- **Still pointing at the original**: repoint to the translated file, or keep the original on purpose.<br>- **Not copied**: reload the highlighted ones where those sheets need them.<br>- **Links to fix**: check each one and point it where it belongs.<br>Finally, open the host copy: every loaded link should be a copy in the new folder, unless you chose otherwise. | Link report |

### What You Get
- A copy of every model in the set, same names, in the new Forma folder, still workshared and synced.
- Each copy's links repointed to the other copies; links that were unloaded in the original stay unloaded.
- A record, a log and a link report in Downloads.

### Check the Result
1. Every model in the record is *done*.
2. The originals have no new version in Forma.
3. Open the host copy: Manage Links shows the copies in the new folder.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Two models with the same name block the run | Different models share a name | Rename one, or leave it out |
| "Some data in file ... needs to be recovered" on a rerun | A crash damaged the model's local cache | Clear that model's local cache, then run Step 2 again |
| Revit crashes on a big set | Not enough memory | Close everything else and run Step 2 again; it carries on |
| A loaded link still shows the original's text | It points at the original | Repoint it in Manage Links (step 9) |

## Supporting Documents
- Firm Tools Beta user guide (HOWTO.md), Translation Copy section, including "After Step 2: your cleanup".

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Revit 2025: F-16 Beddown Tandil set, 9 copies, 2026-12-08; DETAIL MODEL set and copying left-out models, 2026-12-09) | Dalton Webb | 2026-12-10 |
