---
button: About
title: About / Update (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-10
---
# About / Update

## Purpose
About / Update tells you which copy of Firm Tools Beta you're running, and whether a newer copy has been published. If there is one, **Reload now** loads it.

**Use it when** you've been told there's an update, buttons are missing, or you want to know which version you have.

## Scope
For everyone testing Firm Tools Beta. It reads the copy's version and reloads pyRevit; it doesn't change any model. Reloading closes any open pyRevit windows. When a release moves or renames buttons, restart Revit instead of reloading.

Before you start:
- Save your work.

## Definitions

| Term | Definition |
|---|---|
| Published copy | The tester copy in the shared folder that the BIM team updates |
| Development copy | Running straight from the repo, with no version stamp |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Open About / Update | Tester | On the **Firm Tools Beta** tab, click **About / Update** in the **Beta** panel at the far left.<br>(Insert image here: About / Update window) | |
| 2 | Read the status | Tester | **Up to date**: nothing to do. **A newer copy was published**: go to step 3. **Development copy**: you're running from the repo. The window also shows where the copy is loaded from, and warns if that folder's path is too long. | |
| 3 | Reload | Tester | Click **Reload now**. It takes a few seconds and closes any open pyRevit windows. If buttons were added, moved or renamed, restart Revit instead. | |

### What You Get
- The latest published buttons on your ribbon.

### Check the Result
1. Open About / Update again: it says **Up to date**.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Small stacked buttons are missing, no error | The copy's folder path is too long (Windows' 260-character limit) | Use a short folder such as `C:\FirmTools` for the tester copy |
| "Couldn't reload from here" | pyRevit refused the reload | Use the **pyRevit** tab > **Reload** |
| Buttons in the wrong place after an update | A reload doesn't fully rebuild moved panels | Close Revit and open it again |

## Supporting Documents
- Firm Tools Beta user guide (HOWTO.md), section 1 Setup.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test run from the repo (2026-12-10: "Development copy" shown correctly); a published-copy update isn't logged yet | Dalton Webb | 2026-12-10 |
