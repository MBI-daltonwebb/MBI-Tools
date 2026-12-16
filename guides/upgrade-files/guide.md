---
button: Upgrade Files
title: Upgrade Files (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Upgrade Files

## Purpose
Upgrade Files upgrades local project templates (`.rte`), models (`.rvt`), families (`.rfa`) and family templates (`.rft`) to the Revit version you run it in. Each file is opened and saved as a new file in an output folder; the originals are never changed.

**Use it when** the firm's templates, seed models or family library need a newer Revit version.

**Use something else when:**
- You want to check what the upgrade changed: **Upgrade QA** (before and after).

## Scope
For BIM leads. Local files only: nothing goes to the cloud. Workshared models are opened detached (the original central isn't touched) and saved as new centrals with their worksets; linked models aren't upgraded with them. Nothing is overwritten. `.rft` behaviour still needs confirming in Revit before you rely on it.

Before you start:
- Run it in the Revit version you want to upgrade to.
- Make an empty output folder.

## Definitions

| Term | Definition |
|---|---|
| Batch folder | The folder of files to upgrade |
| Structure root | A folder above the batch folder; its path below is recreated under the output folder |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Pick the files | BIM lead | Click **Upgrade Files**. Pick the **Folder with Revit files to upgrade**, tick the file types, and choose whether to scan subfolders (backup and archive folders are skipped).<br>(Insert image here: Folder with Revit files to upgrade) | |
| 2 | Choose the folder layout | BIM lead | Choose whether to recreate the batch folder's path under the output folder. If Yes, pick the structure root (for example batch `...\Imperial\_MBI\Annotations\Architectural`, root `...\Imperial`). | |
| 3 | Tick the files | BIM lead | Files older than this Revit are pre-ticked; the list shows each version. | |
| 4 | Pick the output folder | BIM lead | Pick the **Folder to save the Revit 20XX files in**, then review the popup showing where files will go (full list in the output window). | Empty output folder |
| 5 | Audit while opening | BIM lead | Choose whether to audit while opening: slower, but repairs some problems in old files. Recommended for templates. | |
| 6 | Check the preview and confirm | BIM lead | **Upgrade Preview** shows file → new file name (a Revit year in the name is changed). Skipped files say why. Confirm.<br>(Insert image here: Upgrade Preview) | |

### What You Get
- A new copy of each file in this Revit version, in the output folder.
- The result table and `_upgrade_log.txt` in the output folder.

### Check the Result
1. Open a few upgraded files in this Revit: no upgrade prompt.
2. For templates and seed models, run **Upgrade QA** before and after.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| "already exists in the output folder" | A previous upgraded copy is there | Pick an empty output folder, or remove the old copy |
| Skipped: already this version or newer | Nothing to upgrade | Nothing to do |
| Skipped: unreadable | The file couldn't be read | Open it by hand to see Revit's error |

## Supporting Documents
- Upgrade QA guide.
- Firm Tools Beta user guide (HOWTO.md), Upgrade Files section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
