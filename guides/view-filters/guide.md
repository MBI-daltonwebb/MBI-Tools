---
button: View Templates
doc_name: View Templates - Add View Filters
title: View Templates, Add View Filters (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-15
updated: 2026-12-15
---
# View Templates: Add View Filters

## Purpose
The View Templates button has two jobs. This guide covers the second: **Add view filters to view templates**. It brings the view filters you pick from one template or model into other models and puts them on those models' own view templates, with the graphics you choose. Whole templates aren't copied, so the templates' other settings stay as they are.

**Use it when** a few filters (for example door fire ratings, or discipline colors) need to go on the view templates models already have.

**Use something else when:**
- Models need whole view templates from the firm template: the button's first job, **Copy view templates into models** (its own guide).

## Scope
For BIM leads. Only rule-based filters are listed; selection filters belong to one model. A filter already in a model under the same name is used as it is; if its categories or rules differ from the source's, the report says so and the model's own is kept, never changed. A filter is only copied in when at least one template gets it. Models from another Revit version are skipped.

Models loaded as links in the open model are handled the way Revit's "Open (and Unload)" does: the link is unloaded (for you only when the host is workshared), the model is opened and changed, then the link is loaded again. A nested link is skipped.

Before you start:
- Know the source of the filters: a template or model file, or a model open in Revit.
- If the graphics should match, know which source template already uses those filters the way you want.
- Run **Check only** first.

## Definitions

| Term | Definition |
|---|---|
| Graphics | A filter's visibility, on/off, line and pattern overrides, colors, halftone, transparency and detail level on a template |
| Rule-based filter | A view filter defined by categories and rules (not a picked selection) |
| V/G Overrides Filters | The template setting that controls filters; a template that doesn't control it leaves filters to each view |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Choose the job | BIM lead | Click **View Templates**. In **What do you want to do?** choose **Add view filters to view templates**.<br>(Insert image here: What do you want to do?) | |
| 2 | Pick the source | BIM lead | **A template or model file (.rte / .rvt)** or **A model that's open in Revit**. | Firm template file |
| 3 | Tick the filters | BIM lead | Tick the filters (each shows its categories) and click **Add these**.<br>(Insert image here: View filters list) | |
| 4 | Choose the graphics | BIM lead | **Copy the graphics from a template in** the source, then pick the template (the list says which of your filters each one uses); or **No graphics: add them visible and on, with no overrides**. Line and fill patterns are matched by name and copied in when a model doesn't have them.<br>(Insert image here: Visibility and overrides for the filters) | |
| 5 | Pick the models | BIM lead | The open model, a folder, Forma, a job file, or the models linked in the open model. | |
| 6 | Choose the templates | BIM lead | **Put the filters on which view templates?**<br>- **Pick them from each model's own templates as it opens**: use this when template names differ between models. Each model shows its own list; ticks carry over to models with the same names, and from Check only to the real run. Close the window to skip a model.<br>- **Every view template in each model (that can take filters)**.<br>- **Templates I pick now by name**: names from the source and the open model; a name a model doesn't have is reported.<br>(Insert image here: Put the filters on which view templates?) | |
| 7 | Choose what to do with filters already there | BIM lead | If a template already has one of the filters: **Leave it as it is (just report the difference)** or **Update its graphics to match the source**.<br>(Insert image here: If a template already has one of these filters) | |
| 8 | Check first | BIM lead | Choose **Check only (change nothing, just report)** and read the report: per filter (copy into the model, already in the model, rules differ) and per template (add, already on the template, graphics differ). | |
| 9 | Add the filters | BIM lead | Run again with **Add the filters** and confirm. Models are synced or saved and relinquished. | |

### What You Get
- The picked filters in each model (only where a template gets them), on the chosen templates, with the chosen graphics.
- A report `view_filters_<date>_<time>.csv` and a log in Downloads.

### Check the Result
1. In a changed model, open a template's V/G Overrides > Filters: the filters are listed with the expected visibility and overrides.
2. Run **Check only** again with the same picks: every filter reads "Already on the template", with no difference noted.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Every template "Not in this model" and filters "Not copied" | Picked by name, but the models' templates have other names | Run again with **Pick them from each model's own templates as it opens** |
| A filter's rules differ from the source's | The model has its own filter with that name | The model's is kept; fix it by hand if the source's rules are right |
| A pattern left out and noted | The line or fill pattern couldn't be found by name | Load the pattern into the model, then run again with Update |
| Note: template doesn't control V/G Overrides Filters | Its views keep their own filters | Turn that setting on in the template if it should control filters |
| "Revit has this model open as a link..." | It's a nested link | Close the host and run again |

## Supporting Documents
- View Templates, Copy View Templates guide.
- Firm Tools Beta user guide (HOWTO.md), View Templates section, "Adding view filters".
- D105 and D106 (DECISIONS.md) for why the filters job is part of this button.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Revit 2025, 2026-12-14: filters copied, added and graphics updated on cloud model I; Check only on 7 cloud models). Not yet tested: a missing pattern, No graphics, a folder of local models, models loaded as links (D106) | Dalton Webb | 2026-12-15 |
