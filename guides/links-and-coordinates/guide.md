---
button: Links and Coordinates
title: Links and Coordinates (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-11
---
# Links and Coordinates

## Purpose
Links and Coordinates checks the links and shared coordinates of many models at once: broken, local, attached, duplicated, unpinned or misplaced links, links on the wrong workset, and models whose coordinates don't match the reference. It also checks that the open cloud model is really workshared, and offers to pin its unpinned links.

**Use it when** a project's models have just been deployed or linked, or before a coordination issue.

## Scope
For BIM leads. Read-only, except that it offers to pin unpinned links in the open model (and doesn't save). Other models are opened detached, so their unpinned links are only listed. The cloud worksharing check runs on the open model only.

Before you start:
- For the most complete check, run it on all of a project's models together.
- Know the reference model for coordinates (usually ARCH).

## Definitions

| Term | Definition |
|---|---|
| Problem | Fix it: link not found, a cloud model linking a local file, a link on C: in a shared model, two copies at one spot, coordinates differing from the reference, cloud worksharing not set up |
| Check | Look at it: unloaded, Attachment instead of Overlay, older Revit, not placed, not pinned, not on its `Link_...` workset, not placed by shared coordinates |
| Reference model | The model whose coordinates the others are compared with |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Pick the models | BIM lead | Click **Links and Coordinates** and pick the models (the open model, a local folder, a Forma folder, a job file, or the models linked in the open model). | |
| 2 | Pick the reference | BIM lead | Pick the reference model for coordinates (the ARCH model is suggested).<br>(Insert image here: reference model) | |
| 3 | Pick the results folder | BIM lead | A new `LinkCheck_<date>_<time>` folder is made. Let it run. | |
| 4 | Pin links in the open model | BIM lead | If the open model has unpinned links, it lists them and asks **Pin them now?** **Yes** pins them (ones owned by someone else are skipped). Save or sync to keep the pins.<br>(Insert image here: Pin them now?) | |
| 5 | Read the report | BIM lead | `links_and_coordinates.html` opens automatically: coordinates, findings, links and placements, pinning, with filters. Fix the **Problem** rows, then look at the **Check** rows.<br>(Insert image here: links_and_coordinates.html) | |

### What You Get
- A `LinkCheck_<date>_<time>` folder with `link_findings.csv`, `links.csv`, `coordinates.csv`, `link_pinning.csv`, `links_and_coordinates.html`, a log and `errors.log`.
- Findings and coordinates in the pyRevit window too.

### Check the Result
1. No **Problem** rows, or each one explained.
2. After pinning, the open model's unpinned links show as pinned on a second run.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Placement says *Not checked* | The linked model wasn't in the same run | Run all the project's models together |
| Link not on its `Link_...` workset | Wrong workset | **Linked Model Worksets** |
| Link points at the wrong file | Not relinked | **Relink Active** |
| Link saved in an older Revit | Not upgraded | **Upgrade Files** |

## Supporting Documents
- Relink Active, Linked Model Worksets and Upgrade Files guides.
- Firm Tools Beta user guide (HOWTO.md), Links and Coordinates section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; reported tested in Revit by Dalton, 2026-12-11 (not itemized) | Dalton Webb | 2026-12-10 |
