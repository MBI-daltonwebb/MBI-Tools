---
button: Resume Job
title: Resume Job (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# Resume Job

## Purpose
Resume Job finishes a Deploy Models run that stopped or ended with errors. It reads the run's job file, uploads the models that aren't in Forma yet, and adds the missing same-building links. Models that are already done are skipped.

**Use it when** Deploy Models ended with errors or was interrupted after you confirmed the upload.

**Use something else when:**
- Deploy Models stopped at the preview (before you confirmed): run **Deploy Models** again; no job file was written.
- It was a **Deploy to Folder** run: run Deploy to Folder again and choose **Resume**.

## Scope
For whoever ran the deployment. Works on one job file at a time. It doesn't change models already marked *relinked*.

Before you start:
- Fix the cause of the error shown in the Result table's Note column.
- Close the project's models in Revit.
- Find the job file: `<project name>_forma_deploy_<date and time>_job.json` in Downloads.

## Definitions

| Term | Definition |
|---|---|
| Job file | The `.json` in Downloads that records a Deploy run: each model, its cloud name and its status |
| Status | Where a model is: *pending* (not uploaded), *uploaded* (links not added yet), *relinked* (done), *failed* |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Pick the job file | BIM lead | Click **Resume Job**. In **Pick a Forma Deploy job file from Downloads**, pick the run's `.json` (the picker opens in Downloads; you can browse elsewhere).<br>(Insert image here: Pick a Forma Deploy job file) | Job file (Downloads) |
| 2 | Read the current state | BIM lead | The output window shows each model's status. | |
| 3 | Retry fixed models | BIM lead | If some models uploaded but need fixing in Forma, the tool lists them and asks whether you've fixed them. Answer **Yes** to retry them.<br>(Insert image here: These models uploaded but need fixing) | |
| 4 | Choose link placement | BIM lead | Only if the job has no placement saved yet: **Origin to origin** or **Shared coordinates**. | |
| 5 | Confirm | BIM lead | Answer **Continue this deployment?** with **Yes**. Don't use Revit until it finishes. It writes to the same log as the original run.<br>(Insert image here: Continue this deployment?) | |
| 6 | Read the result | BIM lead | The Result table and closing message, as in Deploy Models. Run Resume Job again if anything is still failed. | |

### What You Get
- The rest of the deployment done: missing uploads, then missing same-building links.
- The same job file and log, updated.

### Check the Result
1. Every model's Status is **relinked**.
2. Open one of the models that failed before and check its links (Links and Coordinates on the open model).

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| "Everything in this job is already done." | Every model is relinked | Nothing to do |
| "Couldn't read that job file" | Not a Deploy job file, or it was edited | Pick the right `.json` from Downloads |
| "The deployment log folder was not found" | The log's folder moved | Put the job and log back in Downloads, or run from where they are |
| A model keeps failing | The cause in its Note isn't fixed | Fix it in Revit/Forma first, then resume |

## Supporting Documents
- Deploy Models guide.
- Firm Tools Beta user guide (HOWTO.md), Resume Job section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code; used in the Deploy Models test runs in Revit 2025 (2026-11-18), no run logged on its own | Dalton Webb | 2026-12-10 |
