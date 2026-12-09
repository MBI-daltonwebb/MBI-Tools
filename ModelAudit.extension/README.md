# Model Audit (pyRevit)

Audits the standards in a set of Revit models or templates, local or on Forma, and
compares them in a dashboard. Replaces the Dynamo "File review" script
(`reference/dynamo/File review.dyn`). It's read-only: models are never saved.

**New to it? Start with the step-by-step [How to use Model Audit](HOWTO.md).** This README is the technical overview.

## Install
It sits next to `FormaDeploy.extension` in the same repo folder, so if that folder is already
a pyRevit custom extension directory, a **Model Audit** tab appears after a pyRevit reload.
It uses Forma Deploy's lib (cloud paths, job files, APS), so keep both extensions together.

## Buttons
| Button | What it does |
|---|---|
| **Standards Audit** | Pick the models → pick where results go → each model is opened, read and closed without saving → CSVs + `dashboard.html` in a new `ModelAudit_<date>_<time>` folder, and the dashboard opens. |
| **Links and Coordinates** | Pick the models and a reference model → each is opened, read and closed without saving → `links_and_coordinates.html`, `link_findings.csv`, `links.csv`, `coordinates.csv` in a new `LinkCheck_<date>_<time>` folder. The HTML report opens automatically and filters findings and links by model, and findings by level. Broken/local/attached/duplicate/unpinned links, link worksets, placement by shared coordinates, and coordinates that differ from the reference (D77, D78). |
| **Warnings** | Pick the models → Revit warnings grouped by type with what to do, per model and across models → `warnings.html`, `warning_types.csv`, `warning_models.csv`, `warnings.csv` in a new `Warnings_<date>_<time>` folder. The HTML report opens automatically and filters every warning by model and warning type; for the open model, choose a warning type, then select and zoom to individual or multiple instances (D79). |
| **Upgrade QA** | Audit models before and after a Revit upgrade (all worksets open) → one `.json` per model in an `UpgradeQA_<date>_<time>` folder; then compare two runs → `upgrade_qa.html`, `upgrade_findings.csv`, `upgrade_summary.csv`, `upgrade_counts.csv` in an `UpgradeCompare_<date>_<time>` folder. Family instances, dimensions, tags and text notes matched by UniqueId; counts, sheets/viewports, schedules, rooms/areas, links, coordinates, warnings (D92). |
| **Batch Export** (Export panel) | Saved or new export settings → pick models → sheets to PDF (Revit's own PDF export) and DWG (named setup), models to IFC and NWC, file names from sheet/Project Information parameters → files and `batch_export_report.csv` in the output folder (D82). Or **Schedule it**: the same export runs overnight in its own Revit via `pyrevit run` and Windows Task Scheduler (D83). |
| **Build Dashboard** | Pick a run folder, or a folder of runs and tick which ones. Builds one dashboard from them, e.g. your templates from one run against a project's cloud models from another. Also reads the old Dynamo run folders. |

## Where the models come from
| Option | Needs | Notes |
|---|---|---|
| **This open model only** | nothing | The active model or template, read as it is (unsaved changes included) and left open. No checklist. Must have been saved once; not a family. |
| **Local folder** | nothing | Choose subfolders on/off and `.rvt` / `.rte`. Revit backups (`Model.0001.rvt`) and `*_backup` folders are skipped. |
| **Forma folder (paste its link)** | the APS app + `%APPDATA%\FormaDeploy\aps_credentials.json` | Same link you paste in Forma Deploy. Lists the cloud models in the folder (and subfolders if you want). Until IT sets up the APS app this option says so and stops. |
| **Forma Deploy job file** | nothing | Every model that job put on Forma, by its saved cloud ID. |
| **Models linked in the open model** | nothing | Every cloud or local model the open model links (open the ARCH or coordination model). Can include the open model itself. |

You then tick which of the found models to audit.

## How models are opened
- Workshared models (local or cloud) open **detached**, so the central is never touched and
  nothing syncs. Single-user cloud models can't be detached, so they open normally. No model
  is ever saved.
- User worksets are closed (`CLOSE_WORKSETS` in `lib/modelaudit/config.py`), which is faster
  and stops links on those worksets loading. Types, styles and templates aren't on user
  worksets. This is unverified: see TESTING.md.
- A model that's already open in Revit is audited as it is and left open.
- Revit warnings are deleted and dialogs are dismissed while models open (safe, since nothing is
  saved). Each dismissed dialog is logged.

## What a run folder holds
`document_info.csv` (one row per model, now including Source = Local/Cloud and the cloud IDs),
one CSV per inventory (dimension types, families, family types, fill patterns, line patterns,
line styles, materials, object styles, project parameters, schedules, text note types, view
filters, view templates), `run_manifest.csv` (status and counts per model), `errors.log`,
`audit_log.txt` and `dashboard.html`.

The inventory CSVs retain the Dynamo columns, with two additions: **FilterRulesText** now
spells out the rules (e.g. `(System Classification contains "Domestic Cold" AND NOT Comments
equals "x")`) instead of `LogicalAndFilter`, and Fill Patterns include grid count and geometry
(angles, origins, offsets, shifts and segments). Comparing a filter between an old Dynamo run and
a new run will therefore always show that column as different. Old runs still load, but lack the
new Fill Pattern geometry fields, so their geometry can't be compared.

## The dashboard
The same page as before. The template is `lib/modelaudit/dashboard_template.html` (no data);
the data is written into each copy. Records are matched by each inventory's identifying
columns, case-sensitively, so "Dash dot" and "Dash Dot" show up as different. Records with a
blank identifying field are listed as "Unidentified record". Models with the same title get
`[Local]`/`[Cloud]` (and the run name if needed) added, so they're never merged.

**Export findings** includes every differing record in its details section. **Export results**
exports all occurrences in one selected inventory, including identical duplicate rows.

## Tests
`python -m unittest discover tests` covers CSV reading/writing, file finding, job files,
Forma folder parsing, the dashboard builder, the link checks (`linkcheck`), warning
grouping (`warncheck`), export file naming (`exportplan`) and overnight export jobs (`exportjob`). Everything that opens or reads a model needs Revit.
