---
button: View Templates
doc_name: View Templates - Copy View Templates
title: View Templates, Copy View Templates (Firm Tools Beta)
status: Draft
department: FGS Digital Delivery
owner: Dalton Webb, Digital Delivery Specialist, FGS Digital Delivery
created: 2026-12-10
updated: 2026-12-15
---
# View Templates: Copy View Templates

## Purpose
The View Templates button has two jobs. This guide covers the first: **Copy view templates into models**. It copies the view templates you pick from one template or model into other models, and reports how existing templates with the same name differ. Filters come with the templates.

**Use it when** models need the firm's view templates, or you want to see where theirs differ from the standard.

**Use something else when:**
- Only a few filters are needed on the models' own templates, without replacing whole templates: the button's second job, **Add view filters to view templates** (its own guide).

## Scope
For BIM leads. A template with the same name but a different view type is never replaced. If a model already has a filter with the same name, the model's filter is kept and listed under **Filters to check** when its rules differ. Models from another Revit version are skipped.

Models loaded as links in the open model are handled the way Revit's "Open (and Unload)" does: the link is unloaded (for you only when the host is workshared), the model is opened and changed, then the link is loaded again. A nested link can't be unloaded on its own, so that model is skipped; close the host and run again.

Before you start:
- Know the source: the firm template file, or a model open in Revit.
- Run **Check only** first.

## Definitions

| Term | Definition |
|---|---|
| Filter | A rule-based visibility/graphics override carried by a view template |
| View template | A saved set of view settings (scale, detail level, view range, visibility, filters) applied to views |

## Procedure Steps

| Step | Activity | Responsible | Description | Supporting Documents |
|---|---|---|---|---|
| 1 | Choose the job | BIM lead | Click **View Templates**. In **What do you want to do?** choose **Copy view templates into models**.<br>(Insert image here: What do you want to do?) | |
| 2 | Pick the source | BIM lead | **A template or model file (.rte / .rvt)** (opened read-only in the background; a workshared one opens detached) or **A model that's open in Revit**.<br>(Insert image here: Take the view templates from) | Firm template file |
| 3 | Tick the templates | BIM lead | Tick the templates to copy (each shows its view type) and click **Copy these**.<br>(Insert image here: View templates list) | |
| 4 | Pick the models | BIM lead | The open model, a folder, Forma, a job file, or the models linked in the open model. | |
| 5 | Choose what to do with differences | BIM lead | If a model has a template with the same name but different settings: **Replace them** (views using them switch to the new one; the old one is deleted) or **Leave them as they are** (just report the differences).<br>(Insert image here: If a model already has a template with the same name) | |
| 6 | Check first | BIM lead | Choose **Check only (change nothing, just report)**. The report says per template: Copy, Nothing to do, Replace / Left as it is (with what differs: scale, detail level, view range, filters and their overrides, hidden categories, category overrides, phase filter, settings the template doesn't control), or different view type. | |
| 7 | Copy | BIM lead | Run again with **Copy the templates** and confirm. Models are synced or saved and relinquished. | |

### What You Get
- The picked templates and their filters in each model.
- A report `view_templates_<date>_<time>.csv` and a log in Downloads.

### Check the Result
1. In a changed model, View > View Templates lists the copied templates.
2. Views that used a replaced template still use it under the same name.
3. For a model that was loaded as a link: the host shows the link loaded again.

### Problems and Fixes

| Message or symptom | Why | What to do |
|---|---|---|
| Listed under **Filters to check** | The model's own filter with that name has different rules | Decide which rules are right and fix the filter by hand |
| "same name, different view type" | A template of another view type has that name | Rename one by hand; it's never replaced |
| A template failed in one model | A view using it is checked out by someone | Ask them to relinquish, then run again |
| "Revit has this model open as a link..." | It's a nested link, which can't be unloaded on its own | Close the host and run again |
| Revit crashed opening a cloud target | A damaged local cache for that model | Restart Revit, clear that model's local cache, run again |

## Supporting Documents
- View Templates, Add View Filters guide.
- Standards Audit guide (compare templates across models).
- Firm Tools Beta user guide (HOWTO.md), View Templates section.

## Revision History

| No. | Description | Revised by | Date |
|---|---|---|---|
| 1 | First issue. Written from the tool's code and its Revit test runs (Revit 2025, 2026-12-03: elevation and schedule templates copied into 8 SANDBOX models) | Dalton Webb | 2026-12-10 |
| 2 | Split in two: this guide covers copying view templates; adding view filters has its own guide. Added choosing the job and how models loaded as links are opened (D106, not yet tested in Revit) | Dalton Webb | 2026-12-15 |
