# Catalog

What's already built that a new tool can reuse, and how the current tools are put together.
Read this before starting a new button.

- **Top half (hand-written):** recipes, a quick lookup by job, and known gaps. Edit it freely.
- **Bottom half (generated):** every button, module, who uses what, repeated code, and every
  public function. Rebuild it with `python tools/make_catalog.py`. `tests/test_catalog.py` fails
  when a module is added or changed and the catalog wasn't rebuilt.

Rules that apply to everything here are in CLAUDE.md (IronPython 2.7 + CPython 3, Revit 2023+,
Revit API kept out of pure modules). Settled choices are in DECISIONS.md.

## Which recipe?

| I want a tool that... | Recipe | Copy from |
|---|---|---|
| reads one or many models and reports (nothing changes) | [R1](#r1-read-models-and-report) | Warnings, Links and Coordinates |
| changes one or many models and syncs | [R2](#r2-change-models-and-sync) | View Templates, Titleblocks |
| works only on the open model | [R3](#r3-open-model-only) | Relink Active, Linked Model Worksets |
| runs long, over many models, and can be resumed | [R4](#r4-job-file-you-can-resume) | Deploy Models + Resume Job, Batch Export (overnight) |
| edits a file, not a model | [R5](#r5-file-tools) | SP File Editor, Family Batch, Upgrade Files |
| any of the above | [R6](#r6-the-split-every-tool-uses) and [R7](#r7-adding-the-button) | |

## Recipes

### R1. Read models and report

Read-only, any number of models. Example: Warnings is 4 modules plus the button.

1. **Which models:** `modelaudit.picker.choose_targets(doc, output, question, verb, button)`. Covers
   the open model, a local folder, a Forma folder, a Deploy job file, and linked models. Returns
   `(source, targets)`; `source == picker.CURRENT` means the open model only.
2. **Read one model:** a `<x>collect.py` (Revit API) with `collect(doc, target, source)` that
   returns a plain dict. Nothing from the Revit API goes in the dict.
3. **Read them all:** `modelaudit.runner.read_models(app, uiapp, targets, log, read=<x>collect.collect, ...)`.
   It opens each model read-only (detached), suppresses warnings and dialogs, closes what it
   opened, and returns `(records, failures)`. Don't write your own loop.
4. **Check:** a `<x>check.py` (pure, tested) that turns records into findings and CSV rows.
5. **Write:** `runner.new_logged_folder(out_root, log, PREFIX, LOG_FILE)` for a dated run folder,
   `csvio.write_csv(...)` for CSVs, a `<x>report.py` for the HTML (see R5 and the gaps below),
   and `runner.write_errors(folder, failures)`.
6. **Button:** pick models, pick the output folder (remembered with `script.get_config()`), confirm,
   `forms.ProgressBar` with `progress`/`cancelled` callbacks, then print a summary.

Files per tool: `<x>collect.py` (Revit), `<x>check.py` (pure + tests), `<x>report.py` (pure + tests),
`<x>runner.py` (glue, no UI), `script.py.py` (UI).

### R2. Change models and sync

Writes to models. Example: View Templates (`vtplan` → `viewtemplates` → `vtrunner`).

1. **Which models:** `picker.choose_targets` as in R1, then
   `modelsetup.ui.ask_open_unknown(app, targets, check_only, say)` for cloud models whose name
   doesn't show the Revit version.
2. **Plan (pure):** a `<x>plan.py` with `plan(...)` that gives a list of action dicts, plus
   `describe(action)` and `report_rows(label, actions, saved)`. Every action can be shown before
   anything changes, so a **Check only** run comes free.
3. **Apply (Revit):** a module with `read(doc)` and `apply(doc, actions)` that does the work in one
   transaction and writes `"result"` back onto each action.
4. **Loop:** copy `modelsetup/vtrunner.py`'s `run`. Steps: `opener.find_open`, then
   `runner.version_problem`, `runner.open_target`, `runner.linked_document_problem`; plan, apply,
   then `revit_utils.save_and_close` (opened here) or `save_and_relinquish` (already open), and
   `runner.save_status` / `CHECK_ONLY` / `NO_CHANGES` for the report. Log every failed close.
   The loop is copied, not shared yet (see the gaps below).
5. **Report:** rows from `report_rows`, shown in the output window and written to CSV.

### R3. Open model only

There's no picker or loop. Use `HOST_APP.doc` and `revit_utils` directly. Still put the decisions in a
pure module (Linked Model Worksets: `worksetplan`) so they can be tested.

### R4. Job file you can resume

For long runs across many models where a crash mustn't lose the work.

- The job is a JSON file with a version number, one entry per model, and a status per model
  (`manifest.PENDING / UPLOADED / RELINKED / FAILED`). Write it after **every** model with `save`.
- Pure module: `new_job`, `load` (with migration from old versions), `save`, `summary_rows`.
  Examples: `formadeploy.manifest`, `formadeploy.folderplan`, `formadeploy.translateplan`,
  `modelaudit.exportjob`.
- Paths: `formadeploy.log.deployment_paths(folder, project_name, tool=...)` gives a matching
  job/log pair in Downloads.
- Resume: the same runner, skipping models whose status is done. Blocked models are flagged and
  skipped, and the rest carry on (D86).
- Overnight: `modelaudit.exportjob` + `exportschedule` write a job folder and a Windows Task
  Scheduler task that starts `pyrevit run` (D83).

### R5. File tools

- Shared parameter file: `spfile` (read), `spwrite` (write, UTF-16 + BOM, gives back exactly what was
  read), `spcompare`, `spmerge`. Always keep a `.bak` and refuse to save what Revit can't load (D65, D66).
- Families: `famplan` (rules, pure) → `famedit` (Revit) → `famrunner`.
- Upgrade files: `formadeploy.upgrade` (plan, pure) → `upgrader` (one file).
- HTML reports: self-contained, one file, no CDN, filter controls in plain JS. Copy
  `modelaudit/warnreport.py` (simplest) or `linkreport.py` (filters by model and level).

### R6. The split every tool uses

| Layer | Name | Revit? | Tested? | Holds |
|---|---|---|---|---|
| Rules / plan | `<x>plan.py`, `<x>check.py` | no | yes | every decision, CSV headers and rows |
| Revit read/write | `<x>collect.py`, `<x>.py` | yes | no (TESTING.md) | API calls only, no decisions |
| Runner | `<x>runner.py` | via imports | no | the loop over models, logging, files; no UI |
| Report | `<x>report.py` | no | yes | the HTML |
| Button | `script.py.py` | pyRevit | no | dialogs and output window only |
| Settings | `config.py` per package | no | | values people change |

If you can't test a decision without Revit, it's in the wrong layer.

### R7. Adding the button

1. A tool still being tried out starts in `FirmToolsLab.extension` with its own `lib/` package,
   importing FirmToolsBeta's `lib/` instead of copying it, and moves to Beta once it passes testing (D102).
   In Beta, pick the panel (Deploy / Setup / Review) and a stack (`<Panel>N.stack`, max three each).
2. Make the `<Name>.pushbutton/script.py.py` folder (keep the `.py.py` name: D18). Add `__title__` on one line for
   a stacked button, two lines for a large one.
3. Put it in the panel's `bundle.yaml` `layout:`.
4. Add an icon in `tools/make_tiles.py` and run it (D101).
5. Add HOWTO.md steps and a `guides/<slug>/` entry.
6. Add tests for the pure modules; list the Revit checks under Open checks in TESTING.md.
7. Run `python tools/make_catalog.py` and `python -m unittest discover tests`.

## Quick lookup

| Need | Use | Notes |
|---|---|---|
| ElementId as a number | `formadeploy.revit_utils.id_value` | `.Value` is 2024+ |
| Element name (IronPython-safe) | `revit_utils.element_name` | |
| Open a local model detached / as is | `revit_utils.open_local_detached` / `open_local` | |
| Open a cloud model | `revit_utils.open_cloud`, `cloud_path` | |
| Open any target read-only | `modelaudit.opener.open_for_audit` | returns `(doc, opened_here)` |
| Is it already open? | `opener.find_open`, `revit_utils.open_document_paths`, `open_cloud_guids` | |
| Linked models as targets | `opener.linked_targets`, `current_target` | |
| Sync / save and close | `revit_utils.save_and_relinquish`, `save_and_close`, `sync_and_relinquish` | return a problem string or None |
| Quiet warnings / dialogs | `revit_utils.SuppressWarnings`, `opener.DismissDialogs` | context managers |
| Worksets | `revit_utils.closed_worksets`, `creator.ensure_worksets`, `worksetplan` | |
| Cloud worksharing check | `revit_utils.cloud_worksharing_problem` | |
| Model names `PN######_NAME[_BLDG]_YEAR_DISC` | `formadeploy.naming` | parse and build, 17 functions |
| Read a local model without opening it | `formadeploy.audit` | version, worksharing, links |
| Forma folder from a pasted link | `modelaudit.formafolder` | |
| ACC folders (APS) | `formadeploy.aps` | needs the APS app |
| Which models? (dialog) | `modelaudit.picker.choose_targets` | |
| Checklist (ticked boxes only) | `formadeploy.ui.pick_checked`, `modelaudit.ui.pick_targets`, `pick_options` | |
| Open a file in its app | `modelaudit.ui.open_file` | |
| CSV in both Pythons | `modelaudit.csvio` | `write_csv`, `read_dicts`, `to_text` |
| Run log | `formadeploy.log.Log(path, echo)` | `.info/.warn/.error` |
| Dated run folder | `modelaudit.runner.new_logged_folder` | |
| Which room an element is in (dRofus-style) | `modelsetup.roomzone` | |
| Shared parameters in a model | `modelsetup.params` | `check`, `apply` |
| Before changing a model (Setup) | `modelsetup.runner.version_problem`, `open_target`, `linked_document_problem` | plus `save_status`, `CHECK_ONLY`, `NO_CHANGES`, `SAVED_OK` |
| Project Information | `modelsetup.projinfo` | incl. unload/reload links |
| Version stamp / update check | `firmtools.version` | |

## Gaps and overlaps

Found when this catalog was first built (2026-12-11). These are the input for the TASKS.md
decision on a common lib.

1. **No shared write loop.** Shared Parameters (`modelsetup.runner`), View Templates, Titleblocks
   and COBie Data copy one open → version check → skip linked → apply → save/close loop; Parameter
   Groups is the same loop with its own "failed, no changes saved" status. A `change_models(...)`
   to match `modelaudit.runner.read_models` would need hooks for: skip this model (View Templates'
   source), "did anything change", skipped/failed report rows, and extra report tables (COBie Data).
   **Project Info stays separate**: links then host, unloads links first, its own open
   (`projinfo.open_for_write`), ownership check, no Check only, host synced at the end.
   Tidied 2026-12-14 (D104): the helpers are public, the linked-model message names no tool,
   every runner logs a failed close, Parameter Groups uses `runner`'s status words.
2. **Four HTML report modules** (`warnreport`, `linkreport`, `upgradereport`, `translatereport`)
   each have their own `escape`, `_table` and page style. One `htmlreport` module would keep them
   matching.
3. **Model picking and UI are split across packages.** Setup buttons import
   `modelaudit.picker`, `modelaudit.opener` and `modelaudit.ui`; there are three `ui.py`s.
4. **Deploy to Folder copies Deploy Models' UI steps 1 to 3** (D94 left this for the catalog review).
5. **Small copied helpers:** `_try` (5 collectors), `_loaded_link_docs` (opener, translator),
   `_version_int` (manifest, upgrade), `_ids` (3). See "Repeated code" below.
6. **`shared.py`** in modelaudit/modelsetup is only a fallback now (D99), but every button still imports it.

<!-- BEGIN GENERATED by tools/make_catalog.py: do not edit below this line -->

## Buttons and the modules they call

| Extension | Panel | Button | Lib modules imported |
|---|---|---|---|
| Beta | Beta | About | `firmtools.publish`, `firmtools.version` |
| Beta | Deploy | Deploy Models | `formadeploy.aps`, `formadeploy.audit`, `formadeploy.config`, `formadeploy.linker`, `formadeploy.linkplan`, `formadeploy.log`, `formadeploy.manifest`, `formadeploy.naming`, `formadeploy.runner`, `formadeploy.ui` |
| Beta | Deploy | Deploy to Folder | `formadeploy.audit`, `formadeploy.folderplan`, `formadeploy.folderrunner`, `formadeploy.linker`, `formadeploy.linkplan`, `formadeploy.log`, `formadeploy.manifest`, `formadeploy.naming`, `formadeploy.ui` |
| Beta | Deploy | Link Models | `formadeploy.aps`, `formadeploy.audit`, `formadeploy.config`, `formadeploy.linker`, `formadeploy.linkplan`, `formadeploy.log`, `formadeploy.manifest`, `formadeploy.naming`, `formadeploy.revit_utils`, `modelaudit.formafolder` |
| Beta | Deploy | Relink Active | `formadeploy.config`, `formadeploy.log`, `formadeploy.manifest`, `formadeploy.relink`, `formadeploy.revit_utils` |
| Beta | Deploy | Resume Job | `formadeploy.audit`, `formadeploy.config`, `formadeploy.linker`, `formadeploy.linkplan`, `formadeploy.log`, `formadeploy.manifest`, `formadeploy.naming`, `formadeploy.runner`, `formadeploy.ui` |
| Beta | Deploy | Translation Copy | `formadeploy.aps`, `formadeploy.config`, `formadeploy.log`, `formadeploy.translateplan`, `formadeploy.translatereport`, `formadeploy.translator`, `formadeploy.ui` |
| Beta | Review | Batch Export | `formadeploy.log`, `formadeploy.ui`, `modelaudit.exporter`, `modelaudit.exportjob`, `modelaudit.exportplan`, `modelaudit.exportrunner`, `modelaudit.exportschedule`, `modelaudit.picker`, `modelaudit.shared`, `modelaudit.ui` |
| Beta | Review | Build Dashboard | `modelaudit.dashboard`, `modelaudit.ui` |
| Beta | Review | Links and Coordinates | `formadeploy.log`, `modelaudit.linkcheck`, `modelaudit.linkpin`, `modelaudit.linkrunner`, `modelaudit.picker`, `modelaudit.shared`, `modelaudit.ui` |
| Beta | Review | Standards Audit | `formadeploy.log`, `modelaudit.picker`, `modelaudit.runner`, `modelaudit.shared`, `modelaudit.ui` |
| Beta | Review | Warnings | `formadeploy.log`, `modelaudit.picker`, `modelaudit.shared`, `modelaudit.ui`, `modelaudit.warncollect`, `modelaudit.warnrunner` |
| Beta | Setup | Family Batch | `formadeploy.log`, `formadeploy.ui`, `formadeploy.upgrade`, `modelaudit.csvio`, `modelsetup.famplan`, `modelsetup.famrunner`, `modelsetup.params`, `modelsetup.shared`, `modelsetup.spfile` |
| Beta | Setup | Linked Model Worksets | `formadeploy.config`, `formadeploy.revit_utils`, `modelaudit.ui`, `modelsetup.shared`, `modelsetup.worksetplan` |
| Beta | Setup | Parameter Groups | `formadeploy.log`, `formadeploy.ui`, `modelaudit.picker`, `modelaudit.ui`, `modelsetup.config`, `modelsetup.grouprunner`, `modelsetup.params`, `modelsetup.shared`, `modelsetup.ui` |
| Beta | Setup | Project Info | `formadeploy.log`, `modelaudit.csvio`, `modelaudit.ui`, `modelsetup.config`, `modelsetup.params`, `modelsetup.piplan`, `modelsetup.pirunner`, `modelsetup.projinfo`, `modelsetup.shared`, `modelsetup.ui` |
| Beta | Setup | SP File Editor | `formadeploy.ui`, `modelsetup.shared`, `modelsetup.spaudit`, `modelsetup.spcompare`, `modelsetup.spfile`, `modelsetup.spmerge`, `modelsetup.spwrite` |
| Beta | Setup | Shared Parameters | `formadeploy.log`, `formadeploy.revit_utils`, `formadeploy.ui`, `modelaudit.picker`, `modelaudit.ui`, `modelsetup.config`, `modelsetup.params`, `modelsetup.runner`, `modelsetup.shared`, `modelsetup.spfile`, `modelsetup.spplan`, `modelsetup.spsetup`, `modelsetup.ui` |
| Beta | Setup | Titleblocks | `formadeploy.log`, `formadeploy.ui`, `modelaudit.csvio`, `modelaudit.picker`, `modelsetup.shared`, `modelsetup.tbplan`, `modelsetup.tbrunner`, `modelsetup.titleblocks`, `modelsetup.ui` |
| Beta | Setup | Upgrade Files | `formadeploy.log`, `formadeploy.revit_utils`, `formadeploy.ui`, `formadeploy.upgrade`, `formadeploy.upgrader` |
| Beta | Setup | Upgrade QA | `formadeploy.log`, `modelaudit.config`, `modelaudit.picker`, `modelaudit.shared`, `modelaudit.ui`, `modelaudit.upgradeqa`, `modelaudit.upgradereport`, `modelaudit.upgraderunner` |
| Beta | Setup | View Templates | `formadeploy.log`, `formadeploy.ui`, `modelaudit.csvio`, `modelaudit.opener`, `modelaudit.picker`, `modelaudit.sources`, `modelaudit.ui`, `modelsetup.shared`, `modelsetup.ui`, `modelsetup.vfplan`, `modelsetup.vfrunner`, `modelsetup.viewfilters`, `modelsetup.viewtemplates`, `modelsetup.vtplan`, `modelsetup.vtrunner` |
| Lab | Review | Model Review | `formadeploy.log`, `modelaudit.linkcheck`, `modelaudit.picker`, `modelaudit.ui`, `reviewall`, `reviewall.plan`, `reviewall.runner`, `reviewall.summary` |
| Lab | Setup | COBie Data | `formadeploy.log`, `modelaudit.csvio`, `modelaudit.picker`, `modelaudit.ui`, `modelsetup.cobieplan`, `modelsetup.cobierunner`, `modelsetup.config`, `modelsetup.shared`, `modelsetup.ui` |

## Modules

Kind: **pure** = no Revit, unit-testable · **Revit (in functions)** = pure at import, Revit inside some functions · **Revit (via x)** = imports a Revit module · **.NET** = clr/System only. Tested = a file in `tests/` imports it. `[Button]` = a button script.

### `firmtools` — extension-wide (About / Update)

| Module | Kind | Tested | Lines | What it does | Used by |
|---|---|---|---|---|---|
| `firmtools` | pure |  | 3 | Extension-wide helpers for Firm Tools Beta (version stamp, publishing). Pure Python. |  |
| `firmtools.publish` | pure | yes | 82 | What to copy and delete when publishing the tester copy (D100). Pure Python. | tools/publish_beta.py, [About] |
| `firmtools.version` | pure | yes | 83 | Which copy of Firm Tools Beta is running, and is a newer one published? Pure Python (D100). | FirmToolsBeta.extension/startup.py, publish, tools/publish_beta.py, [About] |

### `formadeploy` — Deploy panel + shared Revit helpers

| Module | Kind | Tested | Lines | What it does | Used by |
|---|---|---|---|---|---|
| `formadeploy` | pure |  | 8 | Forma Deploy: push local linked Revit models to Forma as cloud models and relink them. | modelaudit.exportschedule, modelaudit.shared, modelsetup.shared |
| `formadeploy.aps` | .NET | yes | 179 | Autodesk Platform Services (APS) helpers for finding an EXISTING ACC folder. | deploy, translator, modelaudit.formafolder, modelaudit.picker, [Deploy Models], [Link Models], [Translation Copy] |
| `formadeploy.audit` | Revit |  | 100 | Read local models WITHOUT opening them: version, worksharing, links. | upgrader, [Deploy Models], [Deploy to Folder], [Link Models], [Resume Job] |
| `formadeploy.config` | pure | yes | 99 | Firm-wide settings for Forma Deploy. Change values here, not in the scripts. | aps, deploy, folderdeploy, linker, linkplan, manifest, naming, runner, translator, modelaudit.formafolder, modelaudit.linkcheck, modelaudit.opener, modelaudit.picker, modelsetup.projinfo, modelsetup.worksetplan, [Deploy Models], [Link Models], [Linked Model Worksets], [Relink Active], [Resume Job], [Translation Copy] |
| `formadeploy.creator` | Revit |  | 24 | Workset helper shared by Link Models, Deploy and Deploy to Folder. | linker |
| `formadeploy.deploy` | Revit |  | 136 | Upload one local model to Forma as a workshared cloud model, and verify it. | folderdeploy, runner |
| `formadeploy.folderdeploy` | Revit |  | 112 | Deploy to Folder: save one local model as a new workshared local central, and verify it. | folderrunner |
| `formadeploy.folderplan` | pure | yes | 127 | Deploy to Folder: the same deployment as Deploy Models, but each model is saved as a workshared local central in a folder (e.g. the project folder on the file server) instead of uploaded to Forma. Pure Python; unit-tested. | folderrunner, [Deploy to Folder] |
| `formadeploy.folderrunner` | Revit (via folderdeploy, linker, revit_utils) |  | 113 | Run a Deploy to Folder job: save every central, then add same-building links. | [Deploy to Folder] |
| `formadeploy.linker` | Revit |  | 292 | Link models that were never linked to each other (e.g. built from the same template): open each host, add an Overlay link to every model it doesn't link yet, place it origin-to-origin or by shared coordinates, then sync/save. | folderrunner, runner, [Deploy Models], [Deploy to Folder], [Link Models], [Resume Job] |
| `formadeploy.linkplan` | pure | yes | 125 | Plan which models to link into which, for models that were never linked (e.g. made separately from seed models). Pure Python: no Revit API. | folderplan, folderrunner, linker, runner, modelaudit.linkcheck, modelsetup.worksetplan, [Deploy Models], [Deploy to Folder], [Link Models], [Resume Job] |
| `formadeploy.log` | pure | yes | 61 | Plain run log: timestamped lines in a file, optionally echoed to the UI. | modelaudit.exportjobrun, modelaudit.picker, [Batch Export], [COBie Data], [Deploy Models], [Deploy to Folder], [Family Batch], [Link Models], [Links and Coordinates], [Model Review], [Parameter Groups], [Project Info], [Relink Active], [Resume Job], [Shared Parameters], [Standards Audit], [Titleblocks], [Translation Copy], [Upgrade Files], [Upgrade QA], [View Templates], [Warnings] |
| `formadeploy.manifest` | pure | yes | 475 | The job file: the one record of a deployment. Pure Python; unit-tested. | deploy, folderplan, folderrunner, relink, runner, modelaudit.picker, [Deploy Models], [Deploy to Folder], [Link Models], [Relink Active], [Resume Job] |
| `formadeploy.naming` | pure | yes | 239 | Parse and build model names. Pure Python (no Revit API); unit-tested. | audit, linker, linkplan, manifest, modelaudit.dashboard, modelaudit.linkcheck, modelsetup.runner, modelsetup.worksetplan, [Deploy Models], [Deploy to Folder], [Link Models], [Resume Job] |
| `formadeploy.relink` | Revit |  | 164 | Repoint links that are already placed to their cloud models. | linker, report, runner, modelaudit.linkcollect, modelaudit.opener, [Relink Active] |
| `formadeploy.report` | Revit |  | 52 | Link health and worksharing checks for an open model. |  |
| `formadeploy.revit_utils` | Revit |  | 230 | Shared Revit API helpers: opening, syncing, cloud paths, worksharing checks. | deploy, folderdeploy, folderrunner, linker, relink, report, runner, translator, upgrader, modelaudit.collect, modelaudit.exporter, modelaudit.linkcollect, modelaudit.opener, modelaudit.runner, modelaudit.upgradecollect, modelaudit.warncollect, modelsetup.cobiedata, modelsetup.cobierunner, modelsetup.famedit, modelsetup.famrunner, modelsetup.grouprunner, modelsetup.params, modelsetup.pirunner, modelsetup.projinfo, modelsetup.runner, modelsetup.tbrunner, modelsetup.titleblocks, modelsetup.vfrunner, modelsetup.viewfilters, modelsetup.viewtemplates, modelsetup.vtrunner, reviewall.runner, [Link Models], [Linked Model Worksets], [Relink Active], [Shared Parameters], [Upgrade Files] |
| `formadeploy.runner` | Revit (via deploy, linker, relink, revit_utils) |  | 153 | Run a job file: upload everything, then rebuild links and complete the job. | [Deploy Models], [Resume Job] |
| `formadeploy.translateplan` | pure | yes | 455 | Translation copies: which Forma cloud models to copy, and the run record. | translatereport, translator, [Translation Copy] |
| `formadeploy.translatereport` | pure | yes | 268 | Self-contained HTML report for Translation Copy (D91). Pure Python, no Revit. | translator, [Translation Copy] |
| `formadeploy.translator` | Revit |  | 463 | Translation Copy, Revit side (D90): read the link set, copy each model into the new Forma folder with its name unchanged, then repoint the copies' links to each other. | [Translation Copy] |
| `formadeploy.ui` | Revit |  | 95 | Small pyRevit UI helpers shared by the buttons. | modelaudit.ui, [Batch Export], [Deploy Models], [Deploy to Folder], [Family Batch], [Parameter Groups], [Resume Job], [SP File Editor], [Shared Parameters], [Titleblocks], [Translation Copy], [Upgrade Files], [View Templates] |
| `formadeploy.upgrade` | pure | yes | 178 | Plan an upgrade of templates, models and families to this Revit version. Pure; unit-tested. | [Family Batch], [Upgrade Files] |
| `formadeploy.upgrader` | Revit |  | 55 | Upgrade one local Revit file (.rte/.rft template, .rvt model, or .rfa family). | modelaudit.linkcollect, modelsetup.famrunner, [Upgrade Files] |

### `mbi_logger`

| Module | Kind | Tested | Lines | What it does | Used by |
|---|---|---|---|---|---|
| `mbi_logger` | pure |  | 12 | Stand-in for MBI Tools' usage logger in the combined test copy. |  |

### `modelaudit` — Review panel + model picking/opening

| Module | Kind | Tested | Lines | What it does | Used by |
|---|---|---|---|---|---|
| `modelaudit` | pure |  | 9 | Model Audit: export a model's standards (styles, types, templates, filters, families, parameters...) to CSV, then compare models in an HTML dashboard. | modelsetup.shared, reviewall |
| `modelaudit.collect` | Revit |  | 424 | Read a model's standards into CSV rows. Read-only: nothing is changed. | runner, modelsetup.viewtemplates, reviewall.runner |
| `modelaudit.config` | pure |  | 38 | Model Audit settings. Change values here, not in the scripts. Hub, region and the APS credentials file are Forma Deploy's (formadeploy/config.py). | exportrunner, exportschedule, linkrunner, opener, warnrunner, reviewall.plan, [Upgrade QA] |
| `modelaudit.csvio` | pure | yes | 105 | CSV read/write that behaves the same in IronPython 2.7 and CPython 3. | collect, dashboard, exporter, exportjob, exportjobrun, exportplan, exportrunner, exportschedule, linkcheck, linkcollect, linkpin, linkreport, linkrunner, opener, runner, upgradecollect, upgradeqa, upgradereport, warncheck, warncollect, warnreport, warnrunner, modelsetup.cobiedata, modelsetup.cobierunner, modelsetup.famedit, modelsetup.famplan, modelsetup.famrunner, modelsetup.grouprunner, modelsetup.pirunner, modelsetup.projinfo, modelsetup.runner, modelsetup.tbplan, modelsetup.tbrunner, modelsetup.titleblocks, modelsetup.vfplan, modelsetup.vfrunner, modelsetup.viewfilters, modelsetup.viewtemplates, modelsetup.vtplan, modelsetup.vtrunner, reviewall.runner, reviewall.summary, tools/make_crosswalk_csv.py, [COBie Data], [Family Batch], [Project Info], [Titleblocks], [View Templates] |
| `modelaudit.dashboard` | pure | yes | 305 | Audit run folder(s) of CSVs -> one self-contained dashboard.html. Pure Python. | runner, upgradeqa, reviewall.runner, [Build Dashboard] |
| `modelaudit.exporter` | Revit |  | 238 | Batch Export: export one open model's sheets (PDF, DWG) and the model itself (IFC, NWC) by exportplan settings. Revit API. Exporting never changes the model. | exportrunner, [Batch Export] |
| `modelaudit.exportjob` | pure | yes | 333 | Batch Export overnight jobs (step 2, D83). Pure Python: the job file, the files that start it, the Windows Task Scheduler task, and the last-run status. | exportjobrun, exportschedule, [Batch Export] |
| `modelaudit.exportjobrun` | Revit (in functions) |  | 59 | Batch Export overnight: run one saved job in the Revit that `pyrevit run` started (D83). Called by the job's run_export.py. No UI: everything goes to the job folder (last_run.json, last_run_log.txt) and the export's own batch_export_report.csv. |  |
| `modelaudit.exportplan` | pure | yes | 166 | Batch Export: settings, file names from a pattern, and the report. Pure Python. | exporter, exportjob, exportrunner, [Batch Export] |
| `modelaudit.exportrunner` | Revit (via exporter, runner) |  | 27 | Batch Export run: open each model read-only (all worksets), export it, close it. No UI here. | exportjobrun, [Batch Export] |
| `modelaudit.exportschedule` | Revit (in functions) |  | 138 | Batch Export overnight jobs: write a job folder and register it with Windows Task Scheduler (schtasks.exe), list jobs, run one now, remove one (D83). Uses .NET for the process; no Revit API, no UI. | [Batch Export] |
| `modelaudit.formafolder` | pure | yes | 88 | List the Revit cloud models in a Forma folder from its pasted link. | picker, [Link Models] |
| `modelaudit.inventories` | pure | yes | 112 | The CSV files an audit run writes. One list, used by the exporter and the dashboard, so the two can't drift apart. Pure Python. | collect, dashboard, runner, reviewall.runner |
| `modelaudit.linkcheck` | pure | yes | 461 | Links & Coordinates: findings from what was read in each model. Pure Python. | linkcollect, linkreport, linkrunner, upgradeqa, reviewall.runner, reviewall.summary, [Links and Coordinates], [Model Review] |
| `modelaudit.linkcollect` | Revit |  | 133 | Read the links and coordinates of one open model into the records linkcheck checks. Revit API; read-only. | linkrunner, upgradecollect, reviewall.runner |
| `modelaudit.linkpin` | Revit |  | 78 | Pin link copies in the open model (D87). Revit API. | modelsetup.titleblocks, [Links and Coordinates] |
| `modelaudit.linkreport` | pure | yes | 228 | Self-contained HTML report for the Links and Coordinates tool. Pure Python. | linkrunner, upgradereport |
| `modelaudit.linkrunner` | Revit (via linkcollect, runner) |  | 53 | Links & Coordinates run: open each model read-only, read its links and coordinates, close it; then check and write the CSVs. No UI here. | reviewall.runner, [Links and Coordinates] |
| `modelaudit.opener` | Revit |  | 272 | Open models for a read-only audit, and find models to audit in an open model. | linkcollect, picker, runner, modelsetup.cobierunner, modelsetup.grouprunner, modelsetup.pirunner, modelsetup.projinfo, modelsetup.runner, modelsetup.tbrunner, modelsetup.vfrunner, modelsetup.vtrunner, reviewall.runner, [View Templates] |
| `modelaudit.picker` | Revit |  | 129 | Ask which models to work on: the open model, a local folder, a Forma folder, a Forma Deploy job file, or the models linked in the open model. Used by Standards Audit and by Model Setup's buttons. pyRevit UI. | [Batch Export], [COBie Data], [Links and Coordinates], [Model Review], [Parameter Groups], [Shared Parameters], [Standards Audit], [Titleblocks], [Upgrade QA], [View Templates], [Warnings] |
| `modelaudit.runner` | Revit (via formadeploy.revit_utils, collect, opener) |  | 150 | Audit a list of targets into a new run folder: the CSVs, a run manifest, errors.log, and dashboard.html. No UI here, so the buttons (or something else later) can drive it. | exportrunner, linkrunner, upgraderunner, warnrunner, reviewall.runner, [Standards Audit] |
| `modelaudit.shared` | pure |  | 16 | Make sure formadeploy can be imported. All packages share one lib folder in FirmToolsBeta.extension (D99), which pyRevit puts on the path; the fallback adds that folder for scripts run some other way (e.g. pyrevit run). | collect, dashboard, exporter, exportjobrun, exportrunner, exportschedule, formafolder, linkcheck, linkcollect, linkrunner, opener, picker, runner, ui, upgradecollect, upgraderunner, warncollect, warnrunner, reviewall.runner, [Batch Export], [Links and Coordinates], [Standards Audit], [Upgrade QA], [Warnings] |
| `modelaudit.sources` | pure | yes | 91 | Which models to audit. Pure Python. | opener, picker, [View Templates] |
| `modelaudit.ui` | Revit (via formadeploy.ui) |  | 48 | pyRevit UI helpers for the Model Audit buttons. | picker, [Batch Export], [Build Dashboard], [COBie Data], [Linked Model Worksets], [Links and Coordinates], [Model Review], [Parameter Groups], [Project Info], [Shared Parameters], [Standards Audit], [Upgrade QA], [View Templates], [Warnings] |
| `modelaudit.upgradecollect` | Revit |  | 286 | Read one open model into the record upgradeqa compares (D92). Revit API; read-only. | upgraderunner |
| `modelaudit.upgradeqa` | pure | yes | 756 | Upgrade QA Compare (D92): what changed between two audit runs of the same models, e.g. before and after a Revit upgrade. Pure Python: reads and writes the run's JSON records; upgradecollect (Revit API) makes them. | upgradecollect, upgradereport, upgraderunner, [Upgrade QA] |
| `modelaudit.upgradereport` | pure | yes | 208 | Upgrade QA Compare output (D92): CSVs and a self-contained HTML report. Pure Python. | [Upgrade QA] |
| `modelaudit.upgraderunner` | Revit (via runner, upgradecollect) |  | 34 | Upgrade QA audit run (D92): open each model with all worksets open, read everything upgradecollect reads, write one JSON record per model to a new UpgradeQA_ run folder. No UI here. Comparing two runs is pure: upgradereport.compare_folders. | [Upgrade QA] |
| `modelaudit.warncheck` | pure | yes | 142 | Warnings: group Revit warnings by type, across models. Pure Python. (Not called warnings.py: that would hide Python's own warnings module.) | upgradeqa, warnreport, warnrunner |
| `modelaudit.warncollect` | Revit (in functions) |  | 76 | Read the Revit warnings of one open model into the record warncheck groups. Revit API; read-only. | warnrunner, reviewall.runner, [Warnings] |
| `modelaudit.warnreport` | pure | yes | 228 | Self-contained HTML report for the Warnings tool. Pure Python. | warnrunner |
| `modelaudit.warnrunner` | Revit (via runner) |  | 40 | Warnings run: read the warnings of each model read-only, then write the CSVs. No UI here. | reviewall.runner, [Warnings] |

### `modelsetup` — Setup panel

| Module | Kind | Tested | Lines | What it does | Used by |
|---|---|---|---|---|---|
| `modelsetup` | pure |  | 11 | Model Setup: put firm standards into models (local or Forma cloud). |  |
| `modelsetup.cobiedata` | Revit |  | 277 | COBie Data in one open model: read elements for cobieplan, find rooms in the architectural link, write the planned values. Revit API; the decisions are in cobieplan (pure). Unverified until TESTING.md says so. | cobierunner |
| `modelsetup.cobieplan` | pure | yes | 312 | COBie / VA data: plan classification and room values for elements. | cobiedata, cobierunner, tools/make_crosswalk_csv.py, [COBie Data] |
| `modelsetup.cobierunner` | Revit (via formadeploy.revit_utils, modelaudit.opener, cobiedata, runner) |  | 110 | COBie Data across a list of models. No UI here. Unverified until TESTING.md says so. | [COBie Data] |
| `modelsetup.config` | pure |  | 59 | Model Setup settings. Change values here, not in the scripts. | cobiedata, [COBie Data], [Parameter Groups], [Project Info], [Shared Parameters] |
| `modelsetup.famedit` | Revit |  | 247 | Family Batch: read a family's parameters and apply famplan actions. Revit API. | famrunner |
| `modelsetup.famplan` | pure | yes | 275 | Family Batch: rules for changing a folder of families, and what they'd do to one family. Pure Python. | famedit, famrunner, [Family Batch] |
| `modelsetup.famrunner` | Revit |  | 129 | Family Batch run: apply rules to a list of family files. No UI here. | [Family Batch] |
| `modelsetup.grouprunner` | Revit |  | 170 | Move selected shared parameters to one Properties palette group. | [Parameter Groups] |
| `modelsetup.params` | Revit |  | 495 | Shared parameters in a Revit model: read what's bound, add, add categories. Revit API. The decisions are made in spplan (pure); this only reads and applies. | famedit, famrunner, grouprunner, pirunner, projinfo, runner, [Family Batch], [Parameter Groups], [Project Info], [Shared Parameters] |
| `modelsetup.piplan` | pure | yes | 364 | Project Information across models: compare values and plan what to write. | pirunner, projinfo, [Project Info] |
| `modelsetup.pirunner` | Revit (via formadeploy.revit_utils, modelaudit.opener, params, projinfo, runner) |  | 260 | Write Project Information values to the host model and its linked models. No UI here; the Project Info button's window decides what to write (piplan). | [Project Info] |
| `modelsetup.projinfo` | Revit |  | 391 | Project Information in Revit models: read, write, find the linked models, and unload/reload links so their files can be opened and changed. Revit API. What to write is decided in piplan (pure). | pirunner, [Project Info] |
| `modelsetup.roomzone` | pure | yes | 159 | Which room an element sits in, with rooms extended up, down and out (the way dRofus extends rooms and spaces), so elements above the ceiling, below the floor line or inside a wall still find their room. Pure Python, unit-tested; cobiedata supplies the room outlines and the element's point. | cobiedata |
| `modelsetup.runner` | Revit |  | 303 | Add a shared parameter setup to a list of models. No UI here. | cobierunner, grouprunner, pirunner, tbrunner, ui, vfrunner, vtrunner, [Shared Parameters] |
| `modelsetup.shared` | pure |  | 15 | Make sure formadeploy (opening, syncing, cloud paths) and modelaudit (picking models) can be imported. All packages share one lib folder in FirmToolsBeta.extension (D99), which pyRevit puts on the path; the fallback adds that folder otherwise. | cobiedata, cobierunner, famedit, famplan, famrunner, grouprunner, params, pirunner, projinfo, runner, tbplan, tbrunner, titleblocks, vfplan, vfrunner, viewfilters, viewtemplates, vtplan, vtrunner, [COBie Data], [Family Batch], [Linked Model Worksets], [Parameter Groups], [Project Info], [SP File Editor], [Shared Parameters], [Titleblocks], [View Templates] |
| `modelsetup.spaudit` | Revit (in functions) |  | 182 | Compare a parsed shared parameter library against the open Revit model. Revit API — not pure Python. Import clr inside functions only. | [SP File Editor] |
| `modelsetup.spcompare` | pure | yes | 128 | Compare two parsed shared parameter files. Pure Python. | [SP File Editor] |
| `modelsetup.spfile` | pure | yes | 364 | Read a Revit shared parameter file (.txt). Pure Python. | params, spaudit, spmerge, spsetup, spwrite, [Family Batch], [SP File Editor], [Shared Parameters] |
| `modelsetup.spgroup` | pure | yes | 23 | Plan moves of bound shared parameters to one Properties palette group. | grouprunner |
| `modelsetup.spmerge` | pure | yes | 78 | Merge shared parameter definitions recovered from a Revit model. | [SP File Editor] |
| `modelsetup.spplan` | pure | yes | 110 | What to do in one model for each parameter in a setup. Pure Python. | params, pirunner, runner, [Shared Parameters] |
| `modelsetup.spsetup` | pure | yes | 156 | A setup: which shared parameters to add and how. Pure Python. | [Shared Parameters] |
| `modelsetup.spwrite` | .NET | yes | 383 | Write a Revit shared parameter file (.txt). Pure Python. | [SP File Editor] |
| `modelsetup.tbplan` | pure | yes | 227 | Titleblocks: plan how a model's sheets move onto the standard titleblock family. Pure Python. | tbrunner, titleblocks, [Titleblocks] |
| `modelsetup.tbrunner` | Revit (via formadeploy.revit_utils, modelaudit.opener, runner, titleblocks) |  | 159 | Titleblocks run: find the titleblock families in a list of models, then put the standard family into each and switch the picked families' titleblocks to it. No UI here. | [Titleblocks] |
| `modelsetup.titleblocks` | Revit |  | 258 | Titleblocks: read the titleblocks on sheets, (re)load the standard titleblock family, and switch titleblocks to it. Revit API. | tbrunner, [Titleblocks] |
| `modelsetup.ui` | Revit |  | 33 | pyRevit dialogs shared by the Model Setup buttons. UI only. | [COBie Data], [Parameter Groups], [Project Info], [Shared Parameters], [Titleblocks], [View Templates] |
| `modelsetup.vfplan` | pure | yes | 185 | View Templates, filters mode: plan which view filters to add to a model and which of its view templates get them. Pure Python. | vfrunner, viewfilters, [View Templates] |
| `modelsetup.vfrunner` | Revit (via formadeploy.revit_utils, modelaudit.opener, runner, viewfilters, viewtemplates) |  | 169 | View Templates, filters mode run: add picked view filters from a source document to a list of models and put them on their view templates. No UI here. | [View Templates] |
| `modelsetup.viewfilters` | Revit |  | 289 | View Templates, filters mode: read view filters and template filter settings, copy picked filters from one document into another, and put them on view templates with the source's graphics. Revit API; the decisions are in vfplan. | vfrunner, [View Templates] |
| `modelsetup.viewtemplates` | Revit |  | 296 | View Templates: read template settings (vtplan signatures) and copy templates from one document into another. Revit API. | vfrunner, viewfilters, vtrunner, [View Templates] |
| `modelsetup.vtplan` | pure | yes | 124 | View Templates: plan which templates to copy into a model, and what differs. Pure Python. | viewtemplates, vtrunner, [View Templates] |
| `modelsetup.vtrunner` | Revit (via formadeploy.revit_utils, modelaudit.opener, runner, viewtemplates) |  | 137 | View Templates run: copy picked templates from a source document into a list of models. No UI here. | [View Templates] |
| `modelsetup.worksetplan` | pure | yes | 52 | Plan preferred link worksets and assignments. Pure Python. | [Linked Model Worksets] |

### `reviewall` — Lab: Model Review (D102)

| Module | Kind | Tested | Lines | What it does | Used by |
|---|---|---|---|---|---|
| `reviewall` | pure |  | 20 | Model Review (all-in-one): Standards Audit, Links and Coordinates and Warnings in one pass, each model opened once. Lab tool (D102): it reuses FirmToolsBeta's lib/. | [Model Review] |
| `reviewall.plan` | pure | yes | 55 | Model Review: the checks, how models are opened, folder and file names. Pure Python (no Revit), unit-tested. | runner, summary, [Model Review] |
| `reviewall.runner` | Revit (via formadeploy.revit_utils, modelaudit.collect, modelaudit.linkcollect, modelaudit.linkrunner, modelaudit.opener, modelaudit.runner, modelaudit.warnrunner) |  | 162 | Model Review run: open each model once (read-only, detached), run every chosen check on it, close it; then write each check's usual results into a subfolder and a summary. Revit API; no UI. The checks themselves are the Review panel's (modelaudit). | [Model Review] |
| `reviewall.summary` | pure | yes | 198 | Model Review summary: one row per model across the checks, and review.html. Pure Python (no Revit), unit-tested. | runner, [Model Review] |

## Repeated code

Candidates for one shared module (see TASKS.md). Hand-check each: some are small on purpose.

### Identical function bodies in more than one module

| Function(s) | Modules |
|---|---|
| `_loaded_docs_by_type, _loaded_link_docs` | `formadeploy.translator`, `modelaudit.opener` |
| `_read_json, load` | `modelaudit.exportjob`, `modelaudit.upgradeqa` |
| `_same_doc` | `modelsetup.vfrunner`, `modelsetup.vtrunner` |
| `_try` | `modelaudit.exporter`, `modelaudit.linkcollect`, `modelaudit.upgradecollect`, `modelsetup.titleblocks`, `modelsetup.viewfilters`, `modelsetup.viewtemplates` |
| `_version_int` | `formadeploy.manifest`, `formadeploy.upgrade` |
| `counts, summary` | `modelsetup.tbplan`, `modelsetup.vtplan` |
| `summary, summary_counts` | `modelaudit.linkcheck`, `modelaudit.upgradeqa` |

### Same helper name in 3+ modules (naming conventions like run/plan/load left out)

| Name | Modules |
|---|---|
| `_ids` | `modelaudit.exporter`, `modelaudit.warncheck`, `modelaudit.warncollect` |
| `_key` | `modelaudit.warncheck`, `modelsetup.tbplan`, `modelsetup.vtplan` |
| `_name` | `modelaudit.upgradecollect`, `modelaudit.upgradeqa`, `modelsetup.viewtemplates` |
| `_norm` | `formadeploy.folderplan`, `formadeploy.linkplan`, `formadeploy.manifest`, `formadeploy.upgrade`, `modelsetup.famplan` |
| `_options` | `modelaudit.linkreport`, `modelaudit.opener`, `modelaudit.upgradereport`, `modelsetup.viewtemplates` |
| `_skip_rows` | `modelsetup.tbrunner`, `modelsetup.vfrunner`, `modelsetup.vtrunner` |
| `_table` | `formadeploy.translatereport`, `modelaudit.linkreport`, `modelaudit.warnreport` |
| `_try` | `modelaudit.collect`, `modelaudit.exporter`, `modelaudit.linkcollect`, `modelaudit.upgradecollect`, `modelsetup.titleblocks`, `modelsetup.viewfilters`, `modelsetup.viewtemplates` |
| `_value` | `formadeploy.ui`, `modelsetup.cobiedata`, `modelsetup.projinfo`, `modelsetup.spcompare` |
| `_xyz` | `modelaudit.linkcheck`, `modelaudit.linkcollect`, `modelaudit.upgradecollect` |
| `build_html` | `formadeploy.translatereport`, `modelaudit.linkreport`, `modelaudit.upgradereport`, `modelaudit.warnreport`, `reviewall.summary` |
| `escape` | `formadeploy.translatereport`, `modelaudit.csvio`, `modelaudit.linkreport`, `modelaudit.warnreport`, `reviewall.summary` |
| `families` | `modelaudit.collect`, `modelaudit.upgradecollect`, `modelsetup.titleblocks` |
| `model_key` | `formadeploy.naming`, `formadeploy.translateplan`, `modelaudit.linkcheck`, `modelaudit.upgradeqa` |
| `new_job` | `formadeploy.folderplan`, `formadeploy.manifest`, `modelaudit.exportjob` |
| `report_rows` | `formadeploy.translateplan`, `modelsetup.famplan`, `modelsetup.tbplan`, `modelsetup.vfplan`, `modelsetup.vtplan` |
| `sheets` | `modelaudit.exporter`, `modelaudit.upgradecollect`, `modelsetup.titleblocks` |
| `summary_lines` | `modelaudit.exportjob`, `modelaudit.exportplan`, `modelsetup.famplan`, `modelsetup.spsetup` |
| `summary_rows` | `formadeploy.folderplan`, `formadeploy.manifest`, `formadeploy.translateplan` |
| `write_report` | `formadeploy.translateplan`, `modelaudit.linkreport`, `modelaudit.warnreport` |
| `write_results` | `modelaudit.linkrunner`, `modelaudit.upgradereport`, `modelaudit.warnrunner` |

## Functions

Public functions and classes of every module: `name(args)` — first docstring line.

<details><summary><code>firmtools.publish</code> — 5 functions, 0 classes</summary>

- `included(relpath)` — Whether a file (path relative to the extension folder, / or \ separators) is published.
- `plan(src, dst)` — src, dst: {relpath: (size, mtime)}.
- `longest_path(root, relpaths)` — (length, full path) of the longest root + relpath among the published files.
- `path_problem(root, relpaths)` — None if every file fits, else a message (too long, or within PATH_MARGIN of the limit).
- `version_info(published, commit, user, uncommitted)` — The dict written to version.json.

</details>

<details><summary><code>firmtools.version</code> — 5 functions, 0 classes</summary>

- `extension_root(path)` — The FirmToolsBeta.extension folder that path is in (or None).
- `read(root)` — version.json of the extension at root as a dict, or None if there isn't a readable one.
- `stamp(info)` — '2026-12-10 12:30 (a26ea8d)' from a version dict; '' for None or an empty one.
- `status(loaded, on_disk)` — (code, message).
- `details(info)` — Extra lines for the About text: who published it and whether the repo had unsaved changes.

</details>

<details><summary><code>formadeploy.aps</code> — 10 functions, 1 classes</summary>

- class `ApsError` — 
- `with_b(id_)`
- `without_b(id_)`
- `clean_project_id(text)` — Accept a bare GUID, 'b.<GUID>' or a whole ACC project URL.
- `parse_acc_url(url)` — Forma/ACC Docs folder address -> (project_id, folder_urn).
- `split_path(folder_path)`
- `item_name(item)`
- `find_child(items, name)`
- `load_credentials(path)`
- `get_token(client_id, client_secret)`
- `resolve_folder(project_id, folder_path, token, hub_id)` — 'Project Files/01 WIP/Revit' -> folder URN.

</details>

<details><summary><code>formadeploy.audit</code> — 5 functions, 0 classes</summary>

- `list_models(folder, subfolders)` — .rvt files in folder and optionally its immediate subfolders (e.g.
- `list_templates(folder)` — .rte templates in folder and its immediate subfolders, same skipping rules.
- `suggest_buildings(paths, root)` — Subfolder names that would work as building names, to pre-fill the prompt.
- `guess_building(path, root, buildings)` — Which of the job's buildings a model is in: from its file name, else its subfolder name, else ''.
- `audit_model(path)`

</details>

<details><summary><code>formadeploy.creator</code> — 1 functions, 0 classes</summary>

- `ensure_worksets(doc, names)` — Create any of these user worksets that don't exist.

</details>

<details><summary><code>formadeploy.deploy</code> — 2 functions, 0 classes</summary>

- `remove_existing_links(doc, log, before)` — Delete placed top-level Revit links without opening their linked models.
- `upload_one(app, job, model, log)` — Returns (cloud_info, problem).

</details>

<details><summary><code>formadeploy.folderdeploy</code> — 2 functions, 0 classes</summary>

- `clear_transmitted(path, log)` — Clear the 'transmitted' flag on a closed central.
- `save_one(app, job, model, log)` — Returns (central_path, problem).

</details>

<details><summary><code>formadeploy.folderplan</code> — 8 functions, 0 classes</summary>

- `folder_entry(path)`
- `new_job(source_folder, folders, new_pn, new_name, new_year)` — folders: {building code or "": folder_entry(path)}.
- `is_folder_job(job)`
- `is_local_drive(path)` — True for a folder on this PC's C: drive (not a shared location).
- `plan_paths(models, folders, exists)` — Give each model its "central_path".
- `link_models(models)` — Job models as linkplan models (for linker): id = key, path = central.
- `links_to_add(models, host, existing_keys)` — (targets, waiting) for one host: same-building peers it doesn't link yet.
- `summary_rows(job)`

</details>

<details><summary><code>formadeploy.folderrunner</code> — 1 functions, 1 classes</summary>

- class `RunError` — 
- `run(app, job_path, log)`

</details>

<details><summary><code>formadeploy.linker</code> — 4 functions, 0 classes</summary>

- `existing_in_doc(doc, models)` — ids of the job's models that doc already links (any placement/path).
- `prune_unused_link_worksets(doc, needed_names, log)` — Remove unused empty link worksets from this deployment host.
- `link_into(doc, targets, placement, region, log, only_needed_worksets)` — Add the target models to doc in one transaction.
- `run(app, models, plan, placement, region, log, comment)` — Open each host in plan, link its targets, save.

</details>

<details><summary><code>formadeploy.linkplan</code> — 9 functions, 0 classes</summary>

- `link_workset(disc)` — Workset for this discipline's links, using preferred names where defined.
- `is_link_workset_name(name)` — Whether a workset name identifies it as link-related.
- `models_from_acc_folder(found)` — ACC folder entries -> cloud models for Link Models.
- `match_model(models, link_path)` — id of the model a link points to, or None.
- `match_guid(models, model_guid)`
- `missing_links(models, existing)` — For each model, the other models it doesn't link yet.
- `deployment_missing_links(models, existing)` — Plan missing links between deployed models in the same building.
- `deployment_link_worksets(models, host)` — Preferred link worksets needed by one host's same-building peers.
- `preview_rows(models, plan, existing)`

</details>

<details><summary><code>formadeploy.log</code> — 2 functions, 1 classes</summary>

- class `Log` —  Methods: `info`, `warn`, `error`
- `user_downloads_folder()` — Return the current user's Downloads folder.
- `deployment_paths(folder, project_name, now, tool)` — Return unique, timestamped job and log paths for a deployment.

</details>

<details><summary><code>formadeploy.manifest</code> — 18 functions, 0 classes</summary>

- `folder_entry(project_id, folder_urn, label)`
- `new_job(source_folder, folders, new_pn, new_name, new_year, hub_id, region, letters)` — folders: {building code or "": folder_entry(...)} letters: new names end in one-letter codes; kept so Resume Job names a model that was blocked the same way.
- `folder_for(job, model)`
- `missing_folders(job)` — Building codes used by models that have no Forma folder.
- `needs_discipline(path)` — True if the discipline can't be read from this file name, so the user has to pick it (or leave the model blocked).
- `discipline_choices(path)` — Discipline codes to offer for a name that doesn't parse; best guess first.
- `is_blocked(model)`
- `active_models(models)` — Models that take part in uploading and linking (blocked ones don't).
- `label(model)` — The new cloud name, or the source name while the model is blocked.
- `build_models(audited, new_pn, new_name, new_year, app_version, buildings, letters, remove_existing_links)` — Turn audit results into job entries.
- `job_letters(job)` — Whether this job's names end in one-letter codes.
- `retry_blocked(job, model, audited, app_version)` — Re-check one blocked model of a job (D86, used by Resume Job).
- `blocked_models(job)`
- `outside_links(audited, exists, skip)` — Local .rvt links that point outside the audited set.
- `match_link(models, link_path, host)` — Find the job model a link should point to, or None.
- `save(job, path)`
- `load(path)`
- `summary_rows(job)`

</details>

<details><summary><code>formadeploy.naming</code> — 15 functions, 2 classes</summary>

- class `InvalidNameError` — 
- class `ParsedName` —  Methods: `key`
- `model_key(bldg, disc)` — 'LIBRARY/ARCH', or just 'ARCH' with no building.
- `base_name(path_or_name)` — 'C:\x\PN.._ARCH.rvt' or 'Autodesk Docs://P/PN.._ARCH.rvt' -> 'PN.._ARCH'.
- `is_backup_file(filename)` — Revit backups look like Model.0001.rvt.
- `normalize_discipline(token, letters)` — Discipline code for a word, or None.
- `discipline_suffix(text)` — Discipline at the end of a template-style name such as Template-2023-A.
- `discipline_in(text)` — Discipline in a free-form name.
- `discipline_of(path_or_name)` — Discipline of a model: from the firm format if it parses (one-letter codes included), else from any recognised word in the name.
- `clean_building(text)` — ' North Tower ' -> 'NORTH-TOWER'.
- `parse(path_or_name, buildings)` — Return a ParsedName, or None if the name doesn't follow the format.
- `clean_pn(text)` — Accept six digits or '######', optionally prefixed with PN.
- `validate_parts(pn, name, year, buildings)`
- `validate_building(bldg)` — None if OK, else the problem.
- `discipline_letter(disc)` — One-letter code for a discipline (ARCH -> A), from config's aliases.
- `uses_letters(parsed_names)` — True if most parsed names or file paths end in a one-letter code.
- `build_name(pn, name, year, disc, bldg, letter)` — New model name.

</details>

<details><summary><code>formadeploy.relink</code> — 6 functions, 1 classes</summary>

- class `RelinkItem` — 
- `current_path(doc, link_type)`
- `visible_path(model_path, fallback)`
- `plan(doc, models)` — Work out what would change, without changing anything.
- `linked_cloud_model_keys(doc, models)` — Return deployed model keys already linked by cloud GUID, failing on unknown links.
- `execute(items, region, log)` — Relink the RELINK items.
- `plan_rows(items)`

</details>

<details><summary><code>formadeploy.report</code> — 2 functions, 0 classes</summary>

- `link_rows(doc)` — [[name, location, status, attachment, nested, problem]], problem_count.
- `worksharing_line(doc)`

</details>

<details><summary><code>formadeploy.revit_utils</code> — 17 functions, 1 classes</summary>

- class `SuppressWarnings` — Delete warnings raised while models open/save so batch runs don't stall.
- `element_name(el)` — Element name that works in IronPython too.
- `id_value(element_id)` — An ElementId's number in any Revit version: .Value is Revit 2024+, .IntegerValue is 2023 and older (removed in 2026).
- `region_value(region)` — 'US' -> ModelPathUtils.CloudRegionUS (falls back to the raw string).
- `cloud_path(region, project_guid, model_guid)`
- `closed_worksets()`
- `open_local_detached(app, path, workshared)` — Open detached with worksets closed, so linked models aren't loaded/upgraded.
- `open_local(app, path, workshared)` — Open a local model as it is (not detached), all worksets open.
- `is_local_central(doc)` — Whether a workshared local document is opened from its central file.
- `relinquish_all(doc)` — Relinquish all owned worksets/elements from a workshared document.
- `save_and_relinquish(doc, comment)` — Sync or save/relinquish.
- `save_and_close(doc, comment)` — Persist/relinquish and close on success; leave open on failure.
- `open_cloud_guids(app)` — Model GUIDs (lowercase) of every cloud model open in this Revit session.
- `open_cloud(app, cloud, region)`
- `sync_and_relinquish(doc, comment)`
- `open_document_paths(app)` — Normalized paths of every model open in this Revit session.
- `norm(path)`
- `cloud_worksharing_problem(doc)` — None if doc is a properly workshared cloud model, else what's wrong.

</details>

<details><summary><code>formadeploy.runner</code> — 1 functions, 1 classes</summary>

- class `RunError` — 
- `run(app, job_path, log)`

</details>

<details><summary><code>formadeploy.translateplan</code> — 34 functions, 0 classes</summary>

- `model_key(guid)`
- `clean_name(name)` — Cloud model name as shown in Forma, without .rvt.
- `add_model(graph, model_guid, project_guid, name)`
- `set_links(graph, key, cloud_links, local_links, problems, by_name)` — Record what one model links.
- `resolve_names(graph, root)` — Match links known only by name to models identified elsewhere in the set (same cloud model name).
- `guids_from_info(info)` — (model_guid, project_guid) from an external resource's reference information (a dict of text), or None.
- `reachable(graph, root)` — Keys of the root and everything it links, at any depth, root first.
- `unscanned(graph, root)` — Models in the set whose own links haven't been read yet.
- `linked_into(graph, root)` — key -> names of the models in the set that link it.
- `copy_set(graph, root)` — The models to copy: the open (host) model, every model it links, and every model loaded in its session (links attached inside its links, which show on its sheets).
- `outside(graph, root)` — Models linked only inside other models of the set (not by the host, not loaded in its session).
- `review(graph, root)` — (rows, notes, blocking, outside_rows) for the preview, for the copy set.
- `left_out_notes(graph, root, ticked)` — Ticked models that link an unticked one: those links stay on the original.
- `build_record(graph, root, ticked, project_id, folder_urn, region, label, now)`
- `to_copy(record)` — Models still to copy.
- `to_relink(record)`
- `copy_for(record, model_guid)` — The copy (dict with project_guid, model_guid) that replaces this source, or None.
- `is_copy_guid(record, model_guid)` — Whether this GUID is one of the copies the run made.
- `relink_again(record)` — Send every finished copy back through the link pass (e.g.
- `left_out(record)`
- `include_left_out(record, keys)` — Copy models that were left out in step 1, in a later step 2 run.
- `key_for_name(record, name)` — Source key of the model in the record with this cloud name, or None.
- `status_of(record, model_guid)` — Status of a source model in the record, or None if it isn't in the set.
- `is_finished(record)`
- `report_row(copy_name, link_name, outcome, loaded_in_original)` — loaded_in_original: True, False or None (not known).
- `loaded_in_original(model, link_name)` — From the unloaded links recorded when the original was opened; None if not recorded.
- `report_rows(record)`
- `report_path_for(path)`
- `write_report(record, path)` — CSV for Excel (UTF-8 with BOM).
- `summary_rows(record)`
- `record_path(folder, host_name, now)`
- `log_path_for(path)`
- `save(record, path)`
- `load(path)`

</details>

<details><summary><code>formadeploy.translatereport</code> — 7 functions, 0 classes</summary>

- `escape(value)`
- `outside_models(rows)` — One row per model that isn't in the copy set: [model, linked in (copies), loaded in the original, what to do].
- `sections(record)`
- `counts(record)`
- `build_html(record, now)`
- `html_path_for(path)`
- `write_html(record, path, now)`

</details>

<details><summary><code>formadeploy.translator</code> — 10 functions, 1 classes</summary>

- class `RunError` — 
- `identify_link(doc, lt, loaded_docs)` — (CLOUD, model_guid, project_guid) \| (LOCAL, path, None) \| (NAME, name, None).
- `read_links(doc)` — (cloud_links, local_paths, problems, by_name) for the top-level Revit links of doc.
- `scan_session(app, doc, graph)` — Read the open host model and every link document loaded under it (attached links inside links load too), and mark those as loaded: the copy set is the host, its links, and every loaded one (translateplan.copy_set).
- `open_cloud_source(app, project_guid, model_guid, region)` — Open a source cloud model as it is, all worksets open.
- `unloaded_link_names(doc)` — Cleaned names of the top-level Revit links that aren't loaded in doc.
- `open_all_worksets(app, cloud, region)` — Open a cloud model with every workset opened by id (OpenAllWorksets left the link types' workset closed in one copy: "this RevitLinkType is in a closed workset").
- `copy_one(app, record, model, log)` — Copy one source model into the target folder: a temporary local copy, then the same steps Deploy uses (open it detached, SaveAsCloudModel).
- `relink_one(app, record, model, log)` — Repoint the copy's top-level links from the originals to their copies, in place (LoadFrom keeps placement, visibility overrides and attach/overlay, D8).
- `busy_models(app, record)` — Names of the record's models that are open in Revit, or loaded as a link in an open model.
- `run(app, path, log)` — Copy what isn't copied yet, then relink what isn't relinked.

</details>

<details><summary><code>formadeploy.ui</code> — 4 functions, 0 classes</summary>

- `pick_letters(prefer_letters)` — Ask how new names end.
- `pick_discipline(label, choices)` — Discipline for a model whose name doesn't parse (D86).
- `pick_split(label, disc)` — Output disciplines for a combined ET/MP source.
- `pick_checked(labels, checked, title, button_name)` — Checklist.

</details>

<details><summary><code>formadeploy.upgrade</code> — 6 functions, 0 classes</summary>

- `find_files(folder, extensions, subfolders)` — Revit files in folder (and every subfolder level), sorted.
- `new_file_name(fname, target_year, source_year)` — File name with the Revit year changed to target_year.
- `is_within(path, root)` — Whether path is root or one of its descendants.
- `output_folders(folder, structure_root, out_root, subfolders)` — Output directories mirroring folder (and optionally its descendants).
- `create_output_folders(folder, structure_root, out_root, subfolders)` — Create the selected batch folder tree under out_root and return its folders.
- `plan(files, src_root, out_root, target_year, infos, exists, preserve_subfolders, structure_root)` — One item per file: {"source", "version", "workshared", "name", "path", "action" (upgrade/skip), "note"}.

</details>

<details><summary><code>formadeploy.upgrader</code> — 2 functions, 0 classes</summary>

- `file_info(path)` — {"version", "workshared"} read from the file without opening it, or {"error"}.
- `upgrade_file(app, item, run_audit)` — item: an upgrade.plan item with action "upgrade".

</details>

<details><summary><code>mbi_logger</code> — 1 functions, 0 classes</summary>

- `log_tool_usage(start_time, *args, **kwargs)`

</details>

<details><summary><code>modelaudit.collect</code> — 15 functions, 0 classes</summary>

- `filter_rules_text(doc, filter_element)`
- `line_styles(doc, title, src)`
- `line_patterns(doc, title, src)`
- `object_styles(doc, title, src)`
- `text_note_types(doc, title, src)`
- `dimension_types(doc, title, src)`
- `fill_patterns(doc, title, src)`
- `view_templates(doc, title, src)`
- `view_filters(doc, title, src)`
- `families(doc, title, src)`
- `family_types(doc, title, src)`
- `materials(doc, title, src)`
- `project_parameters(doc, title, src)`
- `schedules(doc, title, src)`
- `collect_all(doc, source_file, log)` — {inventory id: rows}.

</details>

<details><summary><code>modelaudit.csvio</code> — 5 functions, 0 classes</summary>

- `to_text(value)` — Any value -> text.
- `escape(value)`
- `write_csv(path, headers, rows)`
- `parse(text)` — CSV text -> list of rows (lists of text).
- `read_dicts(path)` — CSV file -> list of {header: value}.

</details>

<details><summary><code>modelaudit.dashboard</code> — 9 functions, 1 classes</summary>

- class `DashboardError` — 
- `is_run_folder(folder)`
- `find_runs(folder)` — The folder itself if it's a run, else its run subfolders (newest name last).
- `source_kind(info)` — 'Cloud' or 'Local' for a document_info row (old runs have no Source column).
- `load_run(folder)` — {"folder", "name", "documents": [info rows], "rows": {inventory id: [rows]}}.
- `model_groups(titles)` — {title: (building, discipline)} read from the firm's model names (PN######_NAME[_BUILDING]_YEAR_DISC); "" where a name doesn't say.
- `build_data(runs, now)` — Loaded runs -> the DATA object the dashboard page reads.
- `to_json(value, out)` — Compact JSON as ASCII text.
- `render_html(data, template_text)`
- `write_dashboard(run_folders, out_path)` — Build the dashboard for these run folders.

</details>

<details><summary><code>modelaudit.exporter</code> — 13 functions, 0 classes</summary>

- `sheet_set_names(doc)`
- `dwg_setup_names(doc)`
- `pdf_setup_names(doc)`
- `sheets(doc, set_name)` — Printable sheets: those in the named sheet set, or every sheet.
- `common_values(doc, model_label, names)` — Model-level values: {Model}, {Date}, and Project Information parameters.
- `sheet_items(doc, views, names)`
- `pdf_options(doc, setup)` — PDFExportOptions from the named setup (matched ignoring case), or Revit's default.
- `export_pdf_sheet(doc, folder, item, opts)`
- `export_pdf_combined(doc, folder, items, name, opts)`
- `export_dwg_sheet(doc, folder, item, opts)`
- `export_ifc(doc, folder, name)`
- `export_nwc(doc, folder, name)`
- `export_model(doc, target, settings, log)` — Export one open model.

</details>

<details><summary><code>modelaudit.exportjob</code> — 23 functions, 0 classes</summary>

- `clean_name(name)`
- `new_job(name, settings, targets, revit, schedule)`
- `new_schedule(kind, time, day)`
- `parse_time(text)` — '22:00', '9:30', '7' -> (hour, minute) on a 24-hour clock, or None.
- `target_problem(t)`
- `validate(job)`
- `save(path, data)`
- `load(path)`
- `schedule_text(schedule)`
- `summary_lines(job)`
- `jobs_root(env, override)` — override (config) wins; else %LOCALAPPDATA%\FirmScripts\Batch Export jobs.
- `task_name(job_name)`
- `next_start(schedule, now)` — The first run after now (a datetime, to the minute).
- `launcher_text(job_path, lib_paths)`
- `batch_text(cli, launcher, revit, cli_log)` — cli: full path to pyrevit.exe, or "" to rely on PATH.
- `cli_candidates(env, pyrevit_home)` — Where pyrevit.exe usually is: the running pyRevit's bin, then PATH, then the usual install folders.
- `find_cli(candidates, exists)`
- `task_xml(job, command, now, user)` — Task Scheduler XML: runs only while `user` is logged on (Revit and the Autodesk sign-in need the desktop), wakes the PC, doesn't start late if the PC was off.
- `quote_args(args)` — One command line for schtasks.exe; arguments with spaces are quoted.
- `create_args(name, xml_path)`
- `parse_query_csv(text)` — schtasks /Query /TN <name> /FO CSV /NH -> (next run, status), or ("", "").
- `new_status(started)`
- `status_line(status)`

</details>

<details><summary><code>modelaudit.exportjobrun</code> — 1 functions, 0 classes</summary>

- `run_job(job_path, revit)`

</details>

<details><summary><code>modelaudit.exportplan</code> — 11 functions, 0 classes</summary>

- `new_settings()`
- `validate(settings)`
- `save(path, settings)`
- `load(path)`
- `summary_lines(settings)`
- `tokens(pattern)` — Parameter names used in a pattern, in order, without repeats.
- `clean_filename(name)` — Safe as a Windows file name: illegal characters become '-', no trailing dots or spaces, at most MAX_NAME characters.
- `fill(pattern, values)` — (file name, [tokens with no value]).
- `unique(names)` — Same order; repeats (ignoring case) get ' (2)', ' (3)'.
- `sheet_names(settings, sheets, common)` — sheets: [{"id", "label", "values": {param: text}}]; common: model-level values ({Model}, {Date}, Project Information).
- `model_file_name(model_label, suffix)`

</details>

<details><summary><code>modelaudit.exportrunner</code> — 1 functions, 0 classes</summary>

- `run(app, uiapp, targets, settings, log, progress, cancelled)` — Returns report rows (exportplan.REPORT_HEADERS); also written to the output folder.

</details>

<details><summary><code>modelaudit.exportschedule</code> — 8 functions, 0 classes</summary>

- `jobs_root()`
- `find_cli()`
- `lib_paths()` — The extension's lib folder (holds modelaudit and formadeploy, D99), so the launcher can import them.
- `schedule(job)` — Write the job folder and create (or replace) its task.
- `list_jobs()` — [{"folder", "job", "status", "next_run", "task_status"}], by name.
- `task_info(job_name)` — (next run, status) as Task Scheduler shows them; ("", "") if there's no task.
- `run_now(job_name)`
- `remove(job_name, folder)` — Delete the task (if there is one) and the job folder.

</details>

<details><summary><code>modelaudit.formafolder</code> — 2 functions, 0 classes</summary>

- `parse_contents(page)` — One page of folder contents -> (subfolders, models).
- `list_models(link, recurse, token)` — Pasted Forma folder link -> [{"name", "project_guid", "model_guid", "region", "folder"}], sorted by folder then name.

</details>

<details><summary><code>modelaudit.inventories</code> — 0 functions, 1 classes</summary>

- class `Inventory` —  Methods: `filename`, `headers`

</details>

<details><summary><code>modelaudit.linkcheck</code> — 23 functions, 0 classes</summary>

- `model_key(kind, model_guid, path)` — Same key for a model and for a link pointing at it: cloud by model GUID, local by normalised path.
- `where(path, is_cloud)` — Cloud / Network / Local / '' for a link path.
- `distance(a, b)`
- `max_offset(points_a, points_b)` — Largest distance between matching points, or None if either side is missing.
- `angle_diff(a, b)` — Smallest difference between two angles in degrees (0..180).
- `expected_workset(link_name, host_label)` — The standard workset for this link in this host (D44/D51), or None when there isn't one: unrecognised discipline, or the host's own discipline (left alone).
- `default_reference(models)` — Label of the model to compare coordinates against: the first ARCH model, else the first model.
- `index_models(models)`
- `placement(inst, link, by_key)` — (text, offset in feet or None) for one placed copy.
- `same_spot_groups(instances)` — Groups (lists) of 2+ copies placed at the same spot.
- `check_model_links(model, by_key, running_year, attachment)` — Findings for the links in one model.
- `check_coordinates(models, reference_label)` — Problems for models whose shared coordinates don't match the reference model's: every model of a project shares one set of coordinates (D78).
- `check_cloud_worksharing(model)` — A Problem if a cloud model's worksharing isn't really set up (D85).
- `check_all(models, reference_label, running_year, attachment)` — Every finding, problems first, then by model and link.
- `finding_rows(findings)`
- `link_rows(models)`
- `coordinate_rows(models, reference_label)`
- `summary(findings)` — (problems, checks).
- `unpinned(model)` — [(link name, instance id)] of every placed copy in the model that isn't pinned.
- `pin_results(models, pinnable_label, outcome, declined)` — One result per unpinned copy: [{"model", "link", "id", "result", "reason"}].
- `apply_pins(models, results)` — Mark copies pinned by this run as pinned, so they drop out of the findings.
- `pin_rows(results)`
- `pin_summary(results)` — (pinned now, failed, not changed).

</details>

<details><summary><code>modelaudit.linkcollect</code> — 1 functions, 0 classes</summary>

- `collect(doc, target, source)` — One model record (see linkcheck) for an open document.

</details>

<details><summary><code>modelaudit.linkpin</code> — 1 functions, 0 classes</summary>

- `pin(doc, ids, log)` — Pin the link copies with these ids.

</details>

<details><summary><code>modelaudit.linkreport</code> — 3 functions, 0 classes</summary>

- `escape(value)`
- `build_html(records, findings, reference, failures, now, pins)`
- `write_report(folder, records, findings, reference, failures, name, now, pins)`

</details>

<details><summary><code>modelaudit.linkrunner</code> — 3 functions, 0 classes</summary>

- `collect(app, uiapp, targets, log, progress, cancelled)` — Read every target.
- `new_folder(out_root, log)` — A new LinkCheck_<date>_<time> folder; the log is kept there too.
- `write_results(folder, records, reference, running_year, failures, log, pins)` — Check the records and write the report and CSVs.

</details>

<details><summary><code>modelaudit.opener</code> — 6 functions, 1 classes</summary>

- class `DismissDialogs` — Press the default button on dialogs shown while models open.
- `find_open(app, target)` — The target's document if it's already open in this Revit session, else None.
- `open_for_audit(app, target, close_worksets)` — (doc, opened_here).
- `source_label(doc, target)` — What goes in the SourceFile column: the local path, or the cloud path as Revit shows it (e.g.
- `cloud_ids(doc)` — (project_guid, model_guid) of a cloud model, else ("", "").
- `current_target(doc)` — (target, reason it can't be audited) for a model open in Revit.
- `linked_targets(doc)` — Models linked in doc (cloud and local), as audit targets.

</details>

<details><summary><code>modelaudit.picker</code> — 2 functions, 0 classes</summary>

- `forma_label()`
- `choose_targets(doc, output, question, verb, button, model_kinds)` — Ask where the models are, then tick which ones.

</details>

<details><summary><code>modelaudit.runner</code> — 5 functions, 0 classes</summary>

- `new_run_folder(out_root, now, prefix)`
- `new_logged_folder(out_root, log, prefix, log_file)` — A new <prefix><date>_<time> folder; a log with no file yet is kept there too.
- `read_models(app, uiapp, targets, log, read, close_worksets, progress, cancelled)` — Open each target read-only (opener.open_for_audit), call read(doc, target, source) and close it again (unless it was already open).
- `write_errors(folder, failures, name)`
- `run(app, uiapp, targets, out_root, log, progress, cancelled)` — Audit every target.

</details>

<details><summary><code>modelaudit.sources</code> — 6 functions, 0 classes</summary>

- `collect_files(folder, include_rvt, include_rte, recurse)` — Sorted .rvt/.rte paths in folder.
- `local_target(path, base_folder)`
- `cloud_target(name, project_guid, model_guid, region)`
- `targets_from_job(job)` — Cloud models from a Forma Deploy job file (already loaded).
- `dedupe(targets)` — Drop repeats (same file or same cloud model), keeping the first.
- `truthy(value)` — Settings that may arrive as text: 'false', 'no', '0' and '' are False.

</details>

<details><summary><code>modelaudit.ui</code> — 4 functions, 0 classes</summary>

- `unique_labels(labels)` — Make repeated labels unique: 'A', 'A (2)', .
- `pick_targets(targets, title, checked, button)` — Checklist of targets (ticked boxes only, see formadeploy.ui).
- `pick_options(options, defaults, title)` — Checklist of yes/no settings -> {option: bool}, or None if closed.
- `open_file(path)` — Open a file with its default app (the browser for dashboard.html).

</details>

<details><summary><code>modelaudit.upgradecollect</code> — 11 functions, 0 classes</summary>

- `counts(r)`
- `families(r)`
- `dimensions(r)`
- `tags(r)`
- `texts(r)`
- `sheets(r)`
- `schedules(r, log)`
- `spaces(r)`
- `warnings(r)`
- `worksets_closed(doc)`
- `collect(doc, target, source, log)` — One model record (see upgradeqa).

</details>

<details><summary><code>modelaudit.upgradeqa</code> — 32 functions, 0 classes</summary>

- `safe_name(label)` — A file name for a model label.
- `save_record(folder, record)` — Write one model record; returns the file name.
- `save_run(folder, models, failures, now)` — run.json: what's in the run.
- `is_run(folder)`
- `find_runs(folder)` — Run folders: the folder itself, or the run folders directly in it, oldest first (names end in the date and time).
- `load_run(folder)` — (run info, [model records]).
- `model_key(label)` — A model's name with the Revit year taken out, so PN123456_A_2023_ARCH and PN123456_A_2026_ARCH pair up.
- `pair_models(before, after)` — ([(before, after)], [before only], [after only]).
- `point_moved(a, b, tol)` — Distance a point moved, if more than tol; else None.
- `points_moved(a, b, tol)`
- `number_changed(a, b, tol)`
- `numbers_changed(a, b, tol)`
- `angle_changed(a, b, tol)`
- `fmt(value)` — Short text for a value in a finding.
- `field_change(kind, a, b)` — (moved, changed, distance) for one field.
- `finding(level, model, area, check, message, category, type_, element, element_id, before, after)`
- `unstable_links(before, after)` — Names (model_key) of links that weren't loaded the same way in both runs.
- `link_instances(record)` — {link instance element id (int): link name} from a record's links data.
- `link_refs(el, instances)` — Links an element references: its link_refs, or for runs made before those were recorded, the links its tagged elements are (tags on linked elements list the link).
- `compare_elements(model, area, before, after, unstable, instances)` — (findings, summary rows) for one element area of one model pair.
- `compare_counts(model, before, after)` — (findings, count rows) for element counts per model category.
- `compare_sheets(model, before, after)`
- `compare_schedules(model, before, after)`
- `compare_spaces(model, before, after)` — Rooms, areas and spaces.
- `compare_links(model, before, after)` — Links (by name, Revit year ignored) and shared coordinates of one model pair.
- `warning_counts(warnings)` — {key: (short type, count)} using the Warnings tool's grouping (D79).
- `compare_warnings(model, before, after)`
- `compare_pair(before, after)` — (findings, summary rows, count rows) for one model pair.
- `link_check_findings(after, running_year, attachment)` — The usual Links and Coordinates findings on the later run (D92).
- `compare_runs(before, after, running_year, attachment)` — Everything for two runs' records.
- `summary_counts(findings)`
- `finding_rows(findings)`

</details>

<details><summary><code>modelaudit.upgradereport</code> — 4 functions, 0 classes</summary>

- `new_compare_folder(out_root, now)`
- `build_html(result, before_name, after_name, now)`
- `write_results(folder, result, before_name, after_name, now)` — Write the CSVs and the HTML report; returns the report's path.
- `compare_folders(before_folder, after_folder, out_root, running_year, attachment, now)` — Load two run folders, compare, write the results to a new UpgradeCompare_ folder.

</details>

<details><summary><code>modelaudit.upgraderunner</code> — 1 functions, 0 classes</summary>

- `audit(app, uiapp, targets, out_root, log, progress, cancelled)` — Returns (folder, [model summaries], failures).

</details>

<details><summary><code>modelaudit.warncheck</code> — 6 functions, 0 classes</summary>

- `classify(text)` — (short name, what to do) for a warning text.
- `group(models)` — Warning types across models, most common first.
- `model_groups(model)` — The groups for one model only.
- `warning_rows(models)`
- `model_rows(models, top)`
- `type_matrix(models)` — (headers, rows): one row per warning type, one count column per model.

</details>

<details><summary><code>modelaudit.warncollect</code> — 3 functions, 0 classes</summary>

- `collect(doc, target, source)`
- `element_ids(numbers)` — ElementIds for these numbers, as a .NET List (for Selection.SetElementIds).
- `element_label(doc, number)` — A useful human-readable label for one warning instance.

</details>

<details><summary><code>modelaudit.warnreport</code> — 3 functions, 0 classes</summary>

- `escape(value)`
- `build_html(records, failures, now)`
- `write_report(folder, records, failures, name, now)`

</details>

<details><summary><code>modelaudit.warnrunner</code> — 3 functions, 0 classes</summary>

- `collect(app, uiapp, targets, log, progress, cancelled)`
- `new_folder(out_root, log)`
- `write_results(folder, records, failures, log)` — Write the HTML report and CSVs.

</details>

<details><summary><code>modelsetup.cobiedata</code> — 2 functions, 1 classes</summary>

- class `RoomFinder` — Finds the room a host element sits in, in this model or a loaded link, with rooms extended up, down and out (roomzone). Methods: `find`
- `read(doc, fields, room_lookup, notes)` — Elements for cobieplan.plan.
- `write(doc, edits, comment)` — Write planned edits in one transaction.

</details>

<details><summary><code>modelsetup.cobieplan</code> — 9 functions, 1 classes</summary>

- class `Plan` —  Methods: `edit_rows`, `exception_rows`, `counts`
- `code_key(code)` — Codes match regardless of case and outer spaces.
- `category_text(omniclass, name)` — COBie category as the COBie Extension writes it: 'Code: Name'.
- `crosswalk_from_rows(rows)` — CSV rows (dicts) -> (table, problems).
- `starter_rows(entries)` — OmniClass entries -> crosswalk rows with the SEPS/JSN Code to fill in.
- `plan(elements, table, fields, overwrite)` — Elements + crosswalk table -> Plan.
- `edit_result(results, edit, check_only)` — What happened to one planned edit.
- `summary_row(label, plan, results, saved, check_only, fields)` — One SUMMARY_HEADERS row.
- `edit_report_rows(label, plan, results, check_only)`
- `exception_report_rows(label, plan)`

</details>

<details><summary><code>modelsetup.cobierunner</code> — 1 functions, 0 classes</summary>

- `run(app, targets, table, check_only, log, comment, fields, overwrite, room_lookup, progress, cancelled, open_unknown)` — Returns (summary rows, edit rows, exception rows), each with the model first.

</details>

<details><summary><code>modelsetup.famedit</code> — 4 functions, 0 classes</summary>

- `family_params(fdoc)`
- `set_value(fdoc, name, text)` — Write text to the parameter in every type.
- `apply(fdoc, actions, rules, definitions)` — Parameter changes in one transaction, each in a sub-transaction (a failure undoes only that one), then purge.
- `purge(doc)` — Purge unused, repeated until nothing more goes.

</details>

<details><summary><code>modelsetup.famplan</code> — 14 functions, 0 classes</summary>

- `new_rules(sp_file)`
- `parse_pairs(text)` — 'Old => New; Other => Thing' (or one per line) -> ([(left, right)], [problems]).
- `parse_names(text)` — 'A; B' (or one per line) -> ['A', 'B'].
- `validate(rules)` — Problems that stop a run (empty list = fine).
- `summary_lines(rules)`
- `save(path, rules)`
- `load(path)`
- `value_rules(rules)` — Values to write: those given with added parameters first, then the rest.
- `yes_no(text)` — 'Yes'/'no'/'1'.
- `int_value(text)` — Text for an integer or Yes/No parameter -> int.
- `plan(rules, params)` — What the rules do to one family with these parameters.
- `has_changes(actions)`
- `mirrored_path(source, src_root, out_root)` — source's path under out_root, keeping its subfolders below src_root.
- `report_rows(label, actions, saved)`

</details>

<details><summary><code>modelsetup.famrunner</code> — 1 functions, 0 classes</summary>

- `run(app, files, rules, src_root, out_root, backup_root, check_only, log, progress, cancelled)` — out_root: save into this folder; None: overwrite the originals, each copied to backup_root first.

</details>

<details><summary><code>modelsetup.grouprunner</code> — 2 functions, 0 classes</summary>

- `change_doc(doc, selected, target_id, target_label, check_only)` — Plan or move selected parameters; their existing binding and categories are retained.
- `run(app, targets, selected, target_id, target_label, check_only, log, comment, progress, cancelled, open_unknown)` — open_unknown: open cloud models whose name doesn't give their Revit version (runner.unknown_versions); they're skipped otherwise.

</details>

<details><summary><code>modelsetup.params</code> — 12 functions, 1 classes</summary>

- class `SharedParameterFile` — with SharedParameterFile(app, path) as definitions: -> {guid: ExternalDefinition}.
- `bic_name(cat)` — 'OST_Doors' for a built-in category, else None.
- `get_category(doc, name)`
- `bindable_categories(doc)` — [(bic name, label)] for every category that can take project parameters, sorted by label.
- `available_names(doc)`
- `parameter_groups()` — [(group id, label)] sorted by label, "Other" first.
- `definition_group(definition)` — (group id, label) of a bound parameter, to keep it when re-inserting.
- `bound_shared_parameters(doc)` — {guid: (definition, binding, group_id, group_label)} for bound shared params.
- `move_binding_group(doc, definition, binding, group_id, group_label)` — Reinsert a parameter with the same binding in a requested group.
- `load_definitions(app, sp_path)` — GUIDs in the file, for checking a setup before a run.
- `existing_parameters(doc)` — (existing, bound) where existing is the list spplan wants and bound is {guid: (definition, binding)} for shared parameters bound in doc.
- `apply(doc, setup, actions, definitions, bound, progress, report, notes)` — Make the ADD / ADD_CATEGORIES changes in one transaction.
- `check(doc, setup)` — (actions, bound) for doc: what would change.

</details>

<details><summary><code>modelsetup.piplan</code> — 17 functions, 0 classes</summary>

- `key_for(kind, ident)` — The key that matches a parameter across models.
- `normalize(spec, text)` — Text as compared: Yes/No spelled one way, numbers without outer spaces.
- `same(spec, a, b)`
- `check_value(spec, text)` — Why text can't be written to a parameter of this spec, or None.
- `yesno_int(text)` — 1 for Yes, 0 for No (check_value first).
- `rows(models, edits)` — One row per built-in parameter found in any model, and each shared or non-shared project parameter found in the host.
- `filter_rows(all_rows, only_differences, search)` — Rows to show: matching the search (name, any value) and, if asked, only those that differ, are missing somewhere, or have a change.
- `make_edit(row, value)` — (edit, problem) for setting a grid row to value.
- `shared_parameter_setup(edits)` — Setup entries for shared edits, bound to Project Information as instances.
- `plan_model(params, edits)` — What to do in one model: [{"key", "name", "action", "old", "new", "note"}] for every edit, in name order.
- `linked_write_preview(params)` — Treat linked-copy read-only flags as unknown for source-model planning.
- `to_set(actions)`
- `needs_model_open(params, edits, add_missing_shared)` — Whether writing requires opening a model with the values currently known.
- `describe(action)` — One log line for an action (and its result, if it was tried).
- `report_row(label, actions, saved)` — A row of the summary table (HEADERS).
- `summary(models, edits, chosen)` — Lines describing what Write would do, for the confirmation popup.
- `csv_rows(grid_rows, labels)` — Header + rows for a CSV export of the grid.

</details>

<details><summary><code>modelsetup.pirunner</code> — 1 functions, 0 classes</summary>

- `run(app, host, chosen, edits, log, comment, progress, cancelled, open_unknown, add_missing_shared, shared_parameter_path)` — chosen: models from projinfo.models() to write to.

</details>

<details><summary><code>modelsetup.projinfo</code> — 8 functions, 0 classes</summary>

- `read(doc)` — {key: param} (piplan format) for the model's Project Information.
- `ownership_problem(doc)` — Why Project Information can't be changed in this workshared model, or None.
- `write(doc, actions)` — Set every SET action in one transaction.
- `open_for_write(app, target)` — Open a model as it is (not detached).
- `target_id(target)`
- `models(app, host)` — (models, skipped).
- `unload(host, type_ids, log)` — Unload the given (top-level) link types so their files can be opened.
- `restore(host, state, log)` — Load the links unload() unloaded again (they now show the new values).

</details>

<details><summary><code>modelsetup.roomzone</code> — 5 functions, 1 classes</summary>

- class `Zone` —  Methods: `contains`
- `in_outline(x, y, loops)` — Even-odd rule over all loops, so islands are holes.
- `outline_distance(x, y, loops)` — Shortest plan distance from the point to any edge of the outline.
- `limits(zone, stacked, top, bottom)` — A room's grown height range at one plan point.
- `match(zones, point, top, bottom, side)` — (zone or None, INSIDE / EXTENDED / AMBIGUOUS / NONE, detail text).
- `first_match(zones, points, top, bottom, side)` — Try each point (e.g.

</details>

<details><summary><code>modelsetup.runner</code> — 10 functions, 0 classes</summary>

- `save_status(workshared, local_central)` — Read workshared before saving: save_and_close closes the doc.
- `name_year(target)` — Revit year in a cloud model's name, or None if the name doesn't follow the firm format.
- `unknown_versions(targets)` — Cloud targets whose Revit version can't be read from their name.
- `version_problem(app, target, open_unknown)` — Why the target can't be changed in this Revit version, or None.
- `open_target(app, target)`
- `unload_links_to(app, target, log)` — Revit's "Open (and Unload)": unload every loaded link to target in the open models, so target can be opened and changed.
- `reload_links(unloaded, log)` — Load again the links unload_links_to unloaded (they show the changed model).
- `linked_document_problem(doc)` — Linked documents are read-only and cannot be transacted or closed.
- `change_doc(doc, setup, definitions, check_only, notes)` — Plan and (unless check_only) apply the setup in an open doc.
- `run(app, targets, setup, sp_path, check_only, log, comment, progress, cancelled, open_unknown)` — Returns report rows (HEADERS).

</details>

<details><summary><code>modelsetup.spaudit</code> — 2 functions, 0 classes</summary>

- `model_shared_params(doc)` — List shared parameters known to the model (bound or unbound).
- `audit(library_data, doc)` — Compare library_data (spfile.parse() result) against the open model.

</details>

<details><summary><code>modelsetup.spcompare</code> — 2 functions, 0 classes</summary>

- `compare(a, b)` — Compare two spfile.parse() results.
- `summary(result)` — One-line summary string for display.

</details>

<details><summary><code>modelsetup.spfile</code> — 10 functions, 0 classes</summary>

- `decode(raw)` — Bytes of a shared parameter file -> text (UTF-16, UTF-8 or ANSI).
- `norm_guid(text)` — '{5F6B...}' -> '5f6b...' (lowercase, no braces).
- `datatype_label(datatype)` — Short readable data type: 'TEXT' stays, 'autodesk.spec.aec:length-2.0.0' -> 'LENGTH'.
- `datatype_known(datatype, file_types)` — Whether Revit is likely to read this data type: one already used in the file (file_types), an older-style name, or a spec ID.
- `shared_file_datatype(datatype, file_types)` — Convert a Revit spec ID to a shared-parameter-file datatype token.
- `is_family_type(datatype)` — Family Type parameters need a DATACATEGORY, which only Revit's own editor can set.
- `is_yes_no_datatype(datatype)` — Whether a shared parameter file data type represents a Yes/No parameter.
- `parse(text)` — Text of a shared parameter file -> {"groups": {id: name}, "params": [...], "problems": [...], "skipped_lines": [line numbers of PARAM rows not read]}.
- `read(path)` — Parse the file at path.
- `label(param)` — Checklist text: 'Identity: Room_Code (TEXT) [hidden] - Code from the brief'.

</details>

<details><summary><code>modelsetup.spgroup</code> — 1 functions, 0 classes</summary>

- `plan(parameters, current_groups, target_group, target_label)` — Return one action per selected parameter: move, already there, or missing.

</details>

<details><summary><code>modelsetup.spmerge</code> — 1 functions, 0 classes</summary>

- `merge_model_params(data, model_params)` — Return (new_data, added, already_present, skipped).

</details>

<details><summary><code>modelsetup.spplan</code> — 6 functions, 0 classes</summary>

- `plan_parameter(wanted, existing, available)` — wanted: one setup parameter.
- `describe(e)`
- `plan_model(setup, existing, available)`
- `counts(actions)`
- `has_changes(actions)`
- `describe_action(action, cat_label)` — 'Room_Code: add on Doors, Rooms' and the like, for the report.

</details>

<details><summary><code>modelsetup.spsetup</code> — 10 functions, 0 classes</summary>

- `new_setup(sp_path)`
- `add_set(setup, params, instance, categories, group, group_label, category_names)` — Add params (from spfile) with one set of settings.
- `kind_label(instance)`
- `validate(setup)` — Problems that make a setup unusable (empty list = fine).
- `normalized(setup)` — Copy with GUIDs lowercased and instance as a bool.
- `save(path, setup)`
- `load(path)` — Read and check a setup file.
- `missing_from_file(setup, file_params)` — Setup parameters whose GUID isn't in the shared parameter file.
- `category_label(setup, bic)`
- `summary_lines(setup)` — One line per parameter: 'Room_Code: Instance, Identity Data.

</details>

<details><summary><code>modelsetup.spwrite</code> — 13 functions, 2 classes</summary>

- class `SharedParameterFileError` — The data would make a file Revit can't load.
- class `SaveError` — Writing failed.
- `clean(text)` — Typed text for a cell: one line, no spaces at the ends.
- `bad_name_chars(name)` — The characters in name that Revit doesn't allow, in order, once each.
- `problems(data)` — Why data can't be written as a shared parameter file (empty = fine).
- `rename_group(data, old, new)` — Rename group old to new in data: same group ID, and every parameter in it follows.
- `serialize(data)` — {"groups": {id: name}, "params": [...]} -> unicode text of a .txt file.
- `encode(data)` — Bytes of the file: UTF-16 LE with BOM, what Revit writes.
- `backup_dir(path)`
- `backup_path(path, when)` — 'S:\Std\Firm.txt' -> 'S:\Std\_backups\Firm.txt.2026-11-30_171500.bak' (.bak, so it isn't picked as a shared parameter file by mistake).
- `list_backups(path)` — Backups of path (exactly '<name>.<date>.bak', so 'Firm.txt' never claims 'Firm.txt.old's backups), newest first.
- `latest_backup(path)`
- `make_backup(path, now, keep)` — Copy path into _backups/ (dated) and remove all but the newest keep.
- `file_hash(path)` — MD5 of the file's bytes, or None if it isn't there.
- `write(path, data, backup, now)` — Save data to path.

</details>

<details><summary><code>modelsetup.tbplan</code> — 14 functions, 0 classes</summary>

- `standard_name(rfa_path)` — 'C:/x/Titleblock-Firm-30x42.rfa' -> 'Titleblock-Firm-30x42' (Revit names a newly loaded family after its file).
- `is_numbered_copy(name, standard)` — True for 'Firm1', 'Firm 2', 'Firm-3', 'Firm_4', 'Firm (2)' when the standard is 'Firm'.
- `checklist(found, standard)` — found: {family name: {"models": n, "sheets": n}} -> [(label, name, ticked)] for the "which titleblocks should be replaced?" list.
- `pick_type(old_type, standard_types)` — The standard type an old titleblock type moves to: the same name, then the same name without a copy number ('30x42 2' -> '30x42'), then the only type if there is one.
- `unmatched(found_types, standard, standard_types, replace, auto_copies, exclude)` — found_types: {(family, type): sheets}.
- `type_key(family, type_name)`
- `wanted(family, standard, replace, auto_copies, exclude)` — Should titleblocks of this family move to the standard? exclude: families the user unticked, never swapped even when they look like numbered copies.
- `plan(standard, standard_types, titleblocks, sheets, replace, auto_copies, exclude, type_map)` — One action per titleblock, plus one per sheet with no titleblock.
- `families_to_delete(families, actions, standard)` — Picked families with nothing left on any sheet once the swaps worked.
- `mark_family_update(actions, family_result, check_only)` — After the family step: sheets already on the standard were changed too when the family was updated in place, so say so; in Check only, say what would happen.
- `is_moved(row)` — A report row for a sheet that was (or would be) moved to the standard family.
- `changed_by_model(rows)` — [(model, sheets updated with the family, sheets moved)] from report rows, in order.
- `summary(actions)` — {'swap': 12, 'standard': 30, ...}.
- `report_rows(model_label, actions, saved, reload_result)`

</details>

<details><summary><code>modelsetup.tbrunner</code> — 2 functions, 0 classes</summary>

- `scan(app, targets, log, progress, cancelled)` — ({family name: {"models": n, "sheets": n}}, {(family, type): sheets}) across the targets.
- `run(app, rfa_path, standard, standard_types, targets, replace, auto_copies, exclude, overwrite_values, delete_old, check_only, log, progress, cancelled, open_unknown, type_map)` — Returns report rows (tbplan.REPORT_HEADERS).

</details>

<details><summary><code>modelsetup.titleblocks</code> — 9 functions, 0 classes</summary>

- `sheet_label(sheet)`
- `instances(doc)` — Every titleblock placed on a sheet, as tbplan titleblocks.
- `sheets(doc, titleblocks)` — Every real sheet (placeholders left out), with how many titleblocks it has.
- `families(doc)` — {family name: Family} for every titleblock family in the model.
- `types_of(doc, family)` — {type name: FamilySymbol}.
- `usage(doc)` — {family name: titleblocks of it on sheets}, every titleblock family included.
- `type_usage(doc)` — {(family, type): titleblocks of it on sheets}, every titleblock type included.
- `rfa_info(app, rfa_path)` — (type names, problem) read from the .rfa itself, opened and closed again.
- `apply(doc, rfa_path, standard, actions, overwrite_values, delete_old, picked_families, comment)` — Reload the standard family, then do the SWAP actions (setting each one's "result").

</details>

<details><summary><code>modelsetup.ui</code> — 1 functions, 0 classes</summary>

- `ask_open_unknown(app, targets, check_only, say)` — Whether to open cloud models whose name doesn't give their Revit version.

</details>

<details><summary><code>modelsetup.vfplan</code> — 12 functions, 0 classes</summary>

- `key(name)`
- `filter_plan(picked, target_filters)` — One action per picked filter, sorted by name: {"filter", "action", "target_name", "source_rules", "target_rules"}.
- `templates_to_use(target_templates, wanted)` — (names in the model to change, wanted names missing from the model).
- `template_plan(filter_actions, target_templates, wanted, graphics, update_existing)` — One action per (template, filter), plus one row per picked template that's missing or can't take filters.
- `plan(picked, target_filters, target_templates, wanted, graphics, update_existing)` — {"filters": filter_plan(...), "templates": template_plan(...)}.
- `filters_to_copy(p)`
- `has_work(p)`
- `describe_filter(fa)`
- `describe_template(a)`
- `filter_note(fa)`
- `report_rows(model_label, p, saved)`
- `counts(p)`

</details>

<details><summary><code>modelsetup.vfrunner</code> — 1 functions, 0 classes</summary>

- `run(app, source_doc, source_label, source_filters, graphics_view, targets, wanted, update_existing, check_only, log, progress, cancelled, open_unknown, choose)` — source_filters: {name: ParameterFilterElement} picked in source_doc.

</details>

<details><summary><code>modelsetup.viewfilters</code> — 7 functions, 0 classes</summary>

- `filters(doc)` — {name: ParameterFilterElement} for every rule-based view filter in doc.
- `state(doc, v, fid)` — 'visible; on; <overrides>' for one filter on one view: vtplan's text.
- `template_info(doc, v)` — vfplan's description of one template.
- `templates_info(doc)` — {name: template_info} for every view template in doc.
- `templates_using(doc, names)` — {template name: [picked filter names it uses]} for the source's templates that use at least one of names.
- `source_graphics(doc, v, names)` — From source template v: ({name: state text}, {name: (visible, enabled, overrides)}) for each of names that v uses.
- `apply(source_doc, source_filters, graphics, doc, p, label)` — Do what plan p says, in one transaction; each filter copy and each (template, filter) in its own sub-transaction, so a failure undoes only that one.

</details>

<details><summary><code>modelsetup.viewtemplates</code> — 7 functions, 0 classes</summary>

- `templates(doc)` — {name: View} for every view template in doc.
- `filters(doc)` — {filter name: categories + rules text} for every view filter in doc.
- `overrides_text(doc, ov)` — Non-default parts of an OverrideGraphicSettings as text (also used by viewfilters).
- `signature(doc, v)` — vtplan signature of one view template.
- `signatures(doc, views)` — {name: signature} for these templates ({name: View}), or all of doc's.
- `copy_options()` — CopyPasteOptions that keep the model's own types and filters on a name clash (also used by viewfilters).
- `apply(source_doc, source_views, doc, actions, label)` — Copy/replace the templates the actions say to, in one transaction.

</details>

<details><summary><code>modelsetup.vtplan</code> — 8 functions, 0 classes</summary>

- `differences(source, target, limit)` — ['Scale: here 48, source 96', ...] for every setting that differs, in a stable order.
- `filters_used(signature)`
- `filter_conflicts(signature, source_filters, target_filters)` — Filters this template uses that the model already has under the same name, but with different categories or rules.
- `plan(selected, target_templates, source_filters, target_filters, replace)` — selected: {name: signature} picked from the source.
- `describe(action)`
- `counts(actions)`
- `report_rows(model_label, actions, saved, limit)`
- `differences_text(action, limit)`

</details>

<details><summary><code>modelsetup.vtrunner</code> — 1 functions, 0 classes</summary>

- `run(app, source_doc, source_label, source_views, targets, replace, check_only, log, progress, cancelled, open_unknown)` — source_views: {name: View} picked in source_doc.

</details>

<details><summary><code>modelsetup.worksetplan</code> — 3 functions, 0 classes</summary>

- `host_discipline(model_name)` — Discipline from the host name, allowing a final one-letter suffix.
- `preferred_worksets(host_disc)` — Preferred link worksets for a host, excluding its own discipline.
- `plan_instances(links, host_disc)` — Split link records into assignments, unrecognized and same-discipline links.

</details>

<details><summary><code>reviewall.plan</code> — 4 functions, 0 classes</summary>

- `check_ids(labels)` — Checklist labels -> check ids, in run order.
- `worksets_setting()` — {check: open with user worksets closed?} from modelaudit/config.py.
- `close_worksets(checks, setting)` — Each model is opened once for every check, so user worksets are closed only if every chosen check is set to close them (otherwise one check would miss elements).
- `report_paths(checks, written)` — {check: report path relative to the run folder} for reports that were written.

</details>

<details><summary><code>reviewall.runner</code> — 1 functions, 0 classes</summary>

- `run(app, uiapp, targets, checks, out_root, log, reference, progress, cancelled)` — Review every target with the chosen checks (plan ids).

</details>

<details><summary><code>reviewall.summary</code> — 6 functions, 0 classes</summary>

- `new_model(label)` — The per-model record the runner fills in.
- `model_rows(models, checks, findings, warn_records)` — Rows under HEADERS.
- `totals(models, checks, findings, warn_records)`
- `escape(value)`
- `build_html(models, checks, rows, tot, reports, now)` — reports: {check: relative path} (plan.report_paths).
- `write(folder, models, checks, findings, warn_records, reports, now)` — Write review.html and review_summary.csv.

</details>

<!-- END GENERATED -->
