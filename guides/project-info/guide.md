---
button: Project Info
title: Project Info (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Project Info

## Purpose
Project Info shows Project Information side by side for the open model and every model linked in it, and writes the values you pick to them in one run. Use it to make the project name, number, client, address and other fields match across a project's models.

**Use it when** Project Information differs between a host model and its linked models, or needs setting in all of them.

## Scope
For BIM leads. Built-in parameters found across the models are listed; shared and non-shared project parameters are listed only when they exist in the open host. Only values that differ are written. Missing built-in or non-shared parameters aren't added. Models from another Revit version are skipped.

Before you start:
- Open the host model (the one that links the others).
- Load the links if you want to see their values (an unloaded link shows `?` but can still be written to).
- To add missing shared parameters, have the shared parameter file that contains them.

## Definitions

| Term | Definition |
|---|---|
| Host model | The open model that links the others; changed last and kept open |
| Project Information | The model's project-wide fields (Manage > Project Information) |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Open the grid | BIM lead | Click **Project Info**. Each row is a parameter, each column a model (host first). Yellow = the models don't agree, red = missing from some (`—`), green = changed by you. **Only differences** and the search box narrow the list.<br>(Insert image here: Project Info window) | |
| 2 | Set the values | BIM lead | Select one or more rows, then type a value and **Set this value**, **Use the host's value**, or pick a model and **Use that model's value**. Nothing is written yet; **Undo change** forgets it. | |
| 3 | Add missing shared parameters | BIM lead | Optional: tick **Add missing shared parameters** to add an edited shared parameter to models that don't have it (the tool uses Revit's shared parameter file, or asks for one). Leave it off to only report missing ones. | Shared parameter file |
| 4 | Untick models to leave alone | BIM lead | Untick models you don't want changed (for example a consultant's model). | |
| 5 | Write to models | BIM lead | Click **Write to models...**, read the list of changes and confirm. Only models that need changes are opened. Links are unloaded (for you only, in a workshared host), changed, synced or saved, closed, and restored. The host is changed last and synced or saved.<br>(Insert image here: Write to models confirmation) | |
| 6 | Read the result | BIM lead | The result table shows each value set, already set, not in model, or skipped (for example, someone else editing Project Information). **Export CSV** saves the grid. | |

### What You Get
- Matching Project Information in the models you ticked.
- Optionally, missing shared parameters added to Project Information with their values.
- A CSV of every model's values, if you export it.

### Check the Result
1. Open Project Info again: the rows you set are no longer yellow.
2. Open a changed linked model and check Manage > Project Information.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| "Revit couldn't open the selected shared parameter file" | The file has an error Revit won't load (for example Family Type parameters without a category) | Fix it in SP File Editor, or use the firm standard file |
| A model shows `?` | Its link isn't loaded | Load it to see values; it can still be written to |
| Skipped: someone else is editing | Another user owns Project Information | Ask them to sync and relinquish, then run again |
| "still loaded as a link" | A nested link couldn't be unloaded | Unload it in Manage Links, then run again |
| Reported: not set (read-only) | The parameter is read-only in that model | Set it in that model by hand |

## Supporting Documents
- SP File Editor guide (fixing a shared parameter file).
- Firm Tools Beta user guide (HOWTO.md), Project Info section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
