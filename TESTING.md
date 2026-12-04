# Testing log

Newest entry at the top. One entry per test session at work. Keep it short:
what was run, what happened, the exact error text, and what to try next.

### 2026-12-04: Links and Coordinates pins links in the open model (D87)
- Change (unverified): after reading the open model, unpinned link copies are listed and
  "Pin them now?" is asked. Yes: `linkpin.pin` sets `Pinned = True` in one transaction "Pin links",
  skipping copies owned by another user (`WorksharingUtils.GetCheckoutStatus`), then re-reads each
  to confirm the pin stuck. Not saved. Folder/Forma/job-file runs pin nothing; their unpinned
  links are listed as *Not changed*. Results in the window's Pinning table, the HTML report and
  `link_pinning.csv`. Link Health button folder deleted. 327 unit tests pass on Windows.
- Next, on a COPY of a model with two unpinned links:
  - Run on the open model, answer Yes: both pinned (pin icon on), Pinning table says Pinned, no
    Not pinned findings, `links.csv` says "Yes (this run)". Undo (Ctrl+Z) removes the pins as one step.
  - Run again: "Every placed link copy was already pinned"; no prompt.
  - Answer No: rows say Not changed / You chose not to pin.
  - Workshared: have someone else own a link's workset; that copy is Not pinned with their name.
  - Run on a folder: no prompt; unpinned links listed as Not changed (opened read-only).
  - Confirm the Link Health button is gone from the Forma Deploy tab after reloading pyRevit.

### 2026-12-04: Links and Coordinates, cloud worksharing check (from Link Health, D85)
- Change (unverified): `linkcollect` records `cloud_worksharing` per model; `linkcheck` makes a
  **Problem** `Cloud worksharing` finding when an open cloud model fails
  `cloud_worksharing_problem`. Detached cloud copies are *Not checked* (no finding).
  Relies on `Document.IsDetached`. 322 unit tests; the 4 Upgrade Files errors on Linux are the
  Windows-path tests (not yet confirmed on Windows).
- Next: open a deployed cloud model, run Links and Coordinates on the open model: no Cloud
  worksharing finding. Run it on a Forma folder: no worksharing findings at all. If an
  error mentions `IsDetached`, note the Revit version.

### 2026-12-03: Deploy Models, new worksets stayed owned after sync
- Result: Cobie_Testing deployment: all 8 models uploaded, linked, reported RELINKED and
  "Finished: 8 of 8 models fully set up." Opening model 2 (ELEC) afterwards, the seven new
  `Link_*` worksets still showed Owner = `dalton.webbW`; `Linked_Models` (pre-existing) was not
  owned. Log had no sync error.
- Cause: `sync_and_relinquish` relied on `SynchronizeWithCentralOptions.SetRelinquishOptions`,
  but per the Revit API, "newly added and modified elements cannot be relinquished until they
  have been synchronized with central." The sync pushed the fresh worksets to central, but the
  relinquish pass inside the same call couldn't release them because they weren't in central
  yet when it ran.
- Fix (unverified): `revit_utils.sync_and_relinquish` now calls `WorksharingUtils.RelinquishOwnership`
  via `relinquish_all` after the sync, matching the Save + RelinquishOwnership pattern already used
  by `creator.create_central`. Affects every caller of `sync_and_relinquish` and `save_and_relinquish`
  (Deploy, Link setup, Relink Active, Shared Parameters, Project Info, View Templates, Parameter
  Groups, Linked Model Worksets, Upload Files). 321 unit tests still pass.
- Next: Resume the same Cobie_Testing job (or redeploy a sandbox), open each cloud model, and
  confirm the Opening Worksets dialog shows no owner on the new `Link_*` worksets. Also confirm
  Relink Active, Shared Parameters, and Linked Model Worksets still sync without errors on a
  workshared cloud model.

### 2026-12-03: Deploy / Link Models pin new link instances
- Change (unverified): `linker._link_one` sets `instance.Pinned = True` on every newly-created
  `RevitLinkInstance`. Affects Deploy's same-building link additions and the Link Models button
  (cloud, ACC folder, and local folder). Relink Active and Deploy's relink path use
  `RevitLinkType.LoadFrom`, which preserves the existing instance's pinned state and is unchanged.
- Next: after any new deployment or Link Models run, select a newly-added link in Revit and
  confirm the pin icon is on (and that Links and Coordinates no longer flags it as unpinned).

### 2026-12-03: View Templates schedule retest
- Result: User confirmed the schedule-copy fix worked.
- Next: Finish the remaining View Templates checks.

### 2026-12-03: View Templates, Revit 2025
- Result: Elevation templates copied across the eight SANDBOX models. The two schedule templates
  failed in each destination: `The view type does not support Visibility/Graphics Overriddes.`
- Next: Rerun the schedule copies to confirm they succeed.

### 2026-12-03: Model Audit exports
- Result: User confirmed Export findings and Export results were tested and work as expected.
- Next: none.

## Open checks (Forma Deploy): unverified until tested in Revit
- [x] Cloud name: `.rvt` added or not (`CLOUD_NAME_WITH_EXTENSION`)
- [x] Deploy: asks for project name first; writes unique timestamped job/log files to Downloads;
      the source folder no longer blocks future runs; job pickers open in Downloads; Resume Job
      and Link Models append to the job's saved log path
- [x] Workshared source ends up properly workshared in the cloud (Link Health = OK)
- [x] Non-workshared source ends up workshared in the cloud
- [ ] Link Health recognizes loaded cloud links whose stored path is relative; local unloaded
      links remain Local
- [ ] Deploy: workshared and non-workshared sources with older Revit links; links remain unloaded
      during opening, are removed before cloud save, aren't temporarily upgraded, and source files
      remain unchanged
- [ ] Deploy: same-building links are rebuilt as Overlay on preferred `Link_...` worksets
      (created if missing); placement is honored and Resume Job doesn't duplicate additions
- [ ] Deploy: cloud copies retain only needed Link-prefixed worksets; empty unused legacy names
      (including hyphenated names) are removed; source files keep theirs; combined MP links use
      `Link_Mechanical`; populated Link worksets and unrelated worksets are retained
- [ ] Deploy: cross-building, unticked, missing, and outside-job links are absent from cloud copies
- [ ] Deploy: older-version workshared model uploads with user worksets closed; no closed-workset
      errors, worksets are preserved, and ownership is relinquished after sync
- [ ] Resume Job after a stopped run doesn't re-upload
- [ ] Multi-building: models go to the right building folder; only same-building links are added
- [ ] One-letter names: `..._2024_A` models are read; "One letter" gives `..._2025_A` cloud names
- [ ] SITE: Deploy recognizes `..._2025_SITE`; Create Models makes SITE and preferred link worksets; SITE stays full in one-letter naming
- [ ] General: Deploy recognizes `..._2025_GEN` and `..._2025_G`; Create Models and Deploy use
      `Link_General` for GEN links and don't create `LINK_GEN`
- [ ] Fire Protection: Deploy reads both `..._2025_FP` and `..._2025_F` as FIRE
- [ ] MP template: choose combined `_MP` or separate `_MECH` and `_PLUM` outputs; combined overlaps with separate MECH/PLUM are blocked
- [ ] ET template: choose combined `_ET` or separate `_ELECT` and `_TELE` outputs; combined overlaps with separate ELECT/TELE are blocked
- [ ] Deploy: MP prompt offers combined, MECH only, PLUM only, or separate MECH + PLUM; ET prompt offers combined or separate ELECT + TELE
- [ ] Deploy: non-standard source files ending `-YEAR-A`, `-YEAR-MP`, `-YEAR-G`, or `-YEAR-ET` are accepted
- [ ] Deploy / Create Models: literal project number `######` and project names with spaces produce correctly named local/cloud models
- [ ] Multi-building: one model ticked for two buildings uploads twice; each copy links its own building
- [ ] pyRevit `TemplateListItem` pre-ticking works in the building picker
- [ ] Deploy model picker: unticked models aren't uploaded; links to them are removed from cloud copies
- [ ] Create Models: template → workshared central with the right worksets (default workset = discipline); no worksets remain checked out after creation
- [ ] Create Models: enabling worksharing after the first save, then saving as central, works
- [ ] Create Models / Link Models: preferred link worksets are created except the host's discipline, and links use the matching preferred workset
- [ ] Button icons show on the light and dark ribbon (`icon.png` / `icon.dark.png`)
- [ ] After reloading pyRevit, all 12 buttons show their descriptions when hovered
- [ ] Link Models (cloud): links are added as Overlay and placed origin-to-origin; sync works
- [ ] Link Models (shared coordinates): what happens when the models don't share coordinates
- [ ] Link Models (local folder): saving/relinquishing a workshared central file opened directly works
- [ ] Link Models (local folder): asks whether to include immediate subfolders; No scans selected folder only
- [ ] Link Models (ACC folder): lists cloud models directly without a job file; subfolder option
      works, existing links aren't duplicated, the standalone Downloads log is written, and cloud
      changes sync/relinquish
- [ ] Workshared sync failure is reported; no tool reports success after a save-only fallback
- [ ] Link Models: an existing link isn't duplicated
- [ ] Linked models outside the folder: the list appears; ticked ones join the same-building
      link rebuild; unticked links are removed from cloud copies
- [ ] Upgrade Files: an older `.rte` opens and saves as a `.rte` in this version (still a template)
- [ ] Upgrade Files: older `.rfa` files open and save as `.rfa` files in this version; originals
      remain unchanged and output subfolders are preserved
- [ ] Upgrade Files: older `.rft` family templates open and save as `.rft` files in this version;
      original templates remain unchanged
- [ ] Upgrade Files: choosing folder mirroring recreates `_MBI\Annotations` under the output root;
      choosing No preserves only the internal subfolder structure under the batch folder (no flat
      output); missing folders are created in both cases
- [ ] Upgrade Files: batch folder `...\Imperial\_MBI\Annotations\Architectural` plus structure
      root `...\Imperial` creates `...\output\_MBI\Annotations\Architectural`, including empty
      subfolders; only the selected batch folder is processed; confirmation popup shows output
      folders and sample file paths
- [ ] Upgrade Files: a workshared `.rvt` opens with all user worksets closed; linked models are not upgraded; output is a new central with worksets preserved, no ownership checked out, and original central's date unchanged
- [ ] Upgrade Files: "Audit while opening" works and no dialog stalls the batch
- [ ] Upgrade Files: the icon shows on the light and dark ribbon

## Open checks (Model Setup / Shared Parameters): unverified until tested in Revit
- [ ] Family Batch: button loads on the Families panel; new rules can be saved and loaded again
- [ ] Family Batch: Check only on a folder copy reports the right actions and changes no file dates
- [ ] Family Batch: Add shared parameter works in Revit 2023 (ForgeTypeId group, else BuiltInParameterGroup)
      and lands in the picked group as instance/type
- [ ] Family Batch: rename, formula and remove work; a failure in one leaves the others done
- [ ] Family Batch: Purge (2023 Performance Adviser rule) removes unused nested families/types; numbers look
      like Revit's own Purge Unused
- [ ] Family Batch: output folder mirrors subfolders and has every family; overwrite makes the backup first;
      other-version families are skipped
- [ ] View Templates: button loads on the new Views panel; source from a file (opened detached, closed after) and
      from an open model
- [ ] View Templates: Check only on a project vs the firm template: Copy / Nothing to do / Replace look right;
      the differences listed are real (compare two templates by hand); identical templates show no differences
- [ ] View Templates: Copy brings the template and its filters; a same-name filter in the model is kept and listed
      under Filters to check; no "Name 1" duplicates appear
- [ ] View Templates: Replace switches every view (and view type default) to the new template, deletes the old
      one, and the name stays the same; a view checked out by someone else makes only that template fail
- [ ] View Templates: the duplicate-names handler works in IronPython (and pythonnet, if CPython is used)
- [ ] View Templates: cloud/workshared models sync and relinquish; other-version models are skipped
- [ ] Linked Model Worksets: creates the preferred nine named worksets except the host discipline; moves all recognized link instances except same-discipline links; host ending `_G` is recognized as GEN with or without a year; unknown host name offers discipline selection; `STRUC` maps to Structural; unrecognized links stay put; created worksets and moved links sync/save, ownership is relinquished, and the active model remains open
- [ ] The Model Setup tab and button load (IronPython); the icon shows on the light and dark ribbon
- [ ] Parameter Groups: lists bound shared parameters from the active model without a setup file; Check only reports current and destination groups; Move changes only selected groups, retaining categories, instance/type, and values, then saves/syncs and relinquishes
- [ ] Standards Audit still works after its model picking moved to `modelaudit/picker.py`
- [ ] The shared parameter file lists every parameter (Revit's UTF-16 file); Revit's own shared parameter file setting is put back afterwards
- [ ] Category list: the usual categories are there; annotation ones are marked
- [ ] Group list: names read right; "Other" works; the parameter lands in the chosen group
- [ ] Open model: new parameters are added with the right categories and instance/type; changes are synced/saved and relinquished (other pending document changes are included)
- [ ] New Yes/No parameters: all selected-category instances or types are explicitly set to No; existing parameters and values remain unchanged
- [ ] Parameter already there (same GUID) with fewer categories: missing ones added, existing kept, group unchanged
- [ ] Same name, different GUID / project parameter: skipped and reported, model untouched
- [ ] Instance vs type differs: skipped and reported
- [ ] Shared parameter only in a family (not bound): added as a project parameter
- [ ] Local folder of `.rte` templates: each opens, gets the parameters, is saved, still a template
- [ ] Workshared local central: changes saved to the central
- [ ] Relink Active: changes are synced/saved and relinquished automatically; other pending document changes are included
- [ ] Forma job file / linked models: each cloud model opens (not detached), syncs, relinquishes (check Forma version history and that nothing stays borrowed)
- [ ] Shared Parameters linked-model selection: a model Revit has loaded as a link is reported as skipped, with no transaction or close attempt
- [ ] Model from another Revit version is skipped, not upgraded
- [ ] Cloud model whose name has no Revit year (Shared Parameters and Parameter Groups): Add asks skip / open anyway; Skip reports "its name doesn't give its Revit version"; Open anyway adds and syncs; Check only opens it without asking
- [ ] Batch Add on a workshared local central: the end popup doesn't count "saved and relinquished" as a problem
- [ ] Parameter checklist: hidden (VISIBLE = 0) parameters show [hidden]; descriptions show after a dash, cut at 60 characters
- [ ] SP File Editor loads (IronPython, WPF window); icon on the light and dark ribbon
- [ ] SP File Editor save: open a COPY of the firm file, save with no edits, then Compare the copy with the original: no differences; Revit (Manage > Shared Parameters) opens the saved copy and lists every group and parameter
- [ ] SP File Editor save: a locked parameter (USERMODIFIABLE 0) and a Family Type parameter (DATACATEGORY set) keep those columns after a save (check in Notepad)
- [ ] SP File Editor save: the first save writes `_backups\<file>.txt.<date>_<time>.bak` next to the file with the original contents; a second save in the same window doesn't make another; no `.saving` file is left behind
- [ ] SP File Editor save: works on the real network folder (S: drive / OneDrive) where the file lives: the one-step replace or its fallback succeeds; the file's permissions are unchanged afterwards
- [ ] SP File Editor save: a parameter with no group is refused with a list and the file is unchanged; deleting a group that has parameters is refused
- [ ] SP File Editor save: change the file in Notepad while the editor has it open, then Save: the "changed since you opened it" warning appears; No leaves the Notepad change in place
- [ ] SP File Editor: Compare with Backup after a save lists only the edits made
- [ ] SP File Editor: Data Type is greyed (with the grey note) for a parameter from the file; a new parameter shows the list (file types first); New GUID unlocks it; FAMILYTYPE isn't offered
- [ ] SP File Editor: the parameter list can't be edited in place (no typing in cells, Visible ticks don't change)
- [ ] SP File Editor: a name with `[` or `:` is refused; a name already used asks first; + Parameter with (All groups) selected asks to pick a group
- [ ] SP File Editor: clicking rows on Validate / Model doesn't reload the table
- [ ] SP File Editor: Rename (button and double-click) renames the group, keeps its parameters and stays selected; a name another group has is refused; after Save, Notepad shows the same group ID with the new name; Revit's own editor shows the renamed group
- [ ] SP File Editor: Enter in Description doesn't add a line break; closing with unsaved changes asks Yes / No / Cancel and Cancel keeps the window open
- [ ] SP File Editor: Apply with a NEW group name keeps the parameter's data type and description (bug fixed in the second review)
- [ ] SP File Editor: a parameter with a blank data type (edit a copy in Notepad) can be given one and the file saved; a group with a blank name shows as "(no name, ID n)" and can be renamed
- [ ] SP File Editor: a new parameter's Data Type locks after Save; FAMILYTYPE isn't in the list even when the file has Family Type parameters; Apply with nothing changed leaves the unsaved mark off; double-clicking the group list's scrollbar or empty space doesn't open Rename; Export CSV to a name ending .txt is refused
- [ ] SP File Editor: **From Model** opens an unchecked multi-select list; only checked model-only parameters import with the same GUID and data type into "Imported from Model"; existing GUIDs are unchanged on repeat import; missing data types and Family Type parameters without categories are reported; Save As writes a Revit-readable file; the model is unchanged
- [ ] SP File Editor: **From Model** converts the model's spec IDs to Revit shared-file type tokens (for example String → TEXT and Boolean → YESNO); unknown spec IDs are skipped; the resulting file opens via `OpenSharedParameterFile` in Revit 2025 and newer
- [ ] Check only: report matches what Add does, nothing saved
- [ ] Project Info loads (IronPython, WPF); model columns show full names (underscores kept); the "Write to" ticks toggle
- [ ] Project Info grid: built-ins found across models are listed; shared and non-shared project parameters come from the host only, while matching linked values still compare; an unloaded link shows `?`
- [ ] Project Info Write, workshared host: instance `UnloadLocally(None)` / `RevertLocalUnloadStatus()` work in Revit 2023 and 2025; restored links reload current values; nobody else sees them unloaded
- [ ] Project Info Write, non-workshared host: links unload and load again; confirm latest values are visible in Project Info
- [ ] Project Info Write: models whose panel values already match aren't opened or unloaded; models needing changes open and only differing values change; changed cloud models sync/relinquish (check Forma version history); even if the host has no edits, it syncs last and relinquishes all ownership; Revit 2025 completes without crashing and restored links show current values
- [ ] Project Info: Yes/No, number, Project Issue Date, Project Status, and shared parameters write to linked source models even though their loaded link copies are read-only; equal values report "already set"; a missing parameter is "not in model"; a model owned by another user is skipped with their name
- [ ] Project Info: with **Add missing shared parameters** off, missing parameters are only reported; with it on, an edited shared parameter is added to Project Information from the current/picked shared parameter file and its value is written; existing group/value and unrelated categories remain intact; conflicting name/type and absent definition are reported without replacement
- [ ] Project Info: a nested link (link of a link) that can't be unloaded is reported "still loaded as a link", with no transaction or close attempt
- [ ] Last setup is offered on the next run; a saved `.json` opens on another PC (shared parameter file path asked if missing)

### 2026-11-20: Interior discipline naming
- Result: the full unit suite now passes: 148 tests.
- Change: `INT` is the canonical Interior discipline code. `INTR` and `_I`/`I` now read as `INT`;
  the preferred workset remains `Link_Interiors`.
- Next: verify at work that existing `_INTR` and `_INT` model names behave as intended and that
  new names use `_INT`.

### 2026-11-19: Deploy legacy link workset cleanup
- Result: the attached Revit screenshots show unused legacy `Link-...` worksets alongside the
  preferred worksets containing the deployed links. Cleanup behavior remains unverified in Revit.
- Change: Deploy now considers every empty unused user workset whose name begins with `Link`,
  including legacy separators/casing. Populated worksets and unrelated worksets remain untouched.
- Next: update the extension and Resume the existing job in a sandbox. Confirm empty legacy
  `Link-...` worksets are removed, needed worksets and links remain, populated worksets are kept,
  and the source models are unchanged.

### 2026-11-18: Link Models from ACC folder
- Result: the new ACC-folder conversion test passed and the modified Python files parsed. The full
  suite previously had two `INTR`/`INT` naming failures; ACC listing and Revit behavior
  remain unverified.
- Change: Link Models can list cloud models directly from an ACC folder, include subfolders, and
  create a standalone Downloads log without a Deploy job file.
- Next: at work, verify listing and subfolders, existing links are skipped, cloud models sync and
  relinquish, the log is written, and local-folder linking still works.

### 2026-11-18: Workset cleanup checkout
- Result: Resume reached link setup but both models failed while deleting unused `Link_Architecture`
  with `Workset cannot be deleted. Parameter name: worksetId`.
- Change: the keep-set is derived from the selected same-building disciplines. Unused empty worksets
  are now checked out and preflighted before deletion; cleanup failures are reported but don't block
  link setup.
- Next: update the extension at work and Resume the existing Downloads job. Confirm worksets for
  linked disciplines remain, unused empty standard worksets are removed, and links are added.

### 2026-11-18: Revit 2025 refused workset deletion
- Result: both cloud models uploaded, then link setup failed with
  `Workset cannot be deleted. Parameter name: worksetId`. No model was marked complete.
- Fix: move the active workset to one that will remain before deleting unused worksets; restore
  the original active workset when it wasn't deleted, or after a rollback.
- Next: update the extension at work and Resume the same job. Confirm worksets prune and links
  are added before starting any new deployment.

### 2026-11-18: Revit 2025 workset API import
- Result: Deploy stopped at import with `ImportError: Cannot import name WorksetDeleteBehavior`.
- Fix: removed the unavailable enum; unused worksets are confirmed empty before calling
  `WorksetTable.DeleteWorkset` with default settings. Twenty-five targeted workset tests passed
  and `linker.py` parsed successfully.
- Next: restart Deploy and confirm the button loads; then verify workset pruning in a sandbox.

### 2026-11-18: Deploy link removal and rebuild behavior
- Result: 142 tests passed when excluding two known naming tests; all eight modified Python files
  parsed. The full 144-test suite has one failure and one error from the pre-existing `config.py`
  change that maps `INTR` to `INT`; Revit/API behavior is unverified.
- Change: new jobs remove source Revit links before cloud save and create only same-building links.
- Next: test on a sandbox job. Confirm old linked files aren't loaded/upgraded, source files are
  unchanged, cloud models have only same-building links on the expected worksets, and Resume Job
  doesn't duplicate links. Confirm cross-building and unticked links are absent as intended.

### 2026-11-18: Preferred worksets for General and combined MP
- Result: targeted workset tests pass; Revit workset deletion remains unverified.
- Change: GEN maps to `Link_General`; combined MP maps to `Link_Mechanical`. Deploy removes
  empty unused standard link worksets from cloud copies only and creates only worksets used by
  that host. Populated or nonstandard worksets are retained.
- Next: verify on a sandbox job that unused empty standard worksets are removed, needed ones remain,
  populated/nonstandard worksets are preserved, and all links land on the expected worksets.

### 2026-11-18: Deploy, automatic links and Downloads job files
- Result: `python -m unittest discover tests` passed (142 tests); all modified Python files
  parsed successfully. Revit/API behavior is still unverified.
- Change: Deploy plans and adds missing Overlay links within each building while opening each cloud
  model for relinking. New links use the selected placement and preferred worksets; workset creation
  failures are now reported instead of falling back to the active workset. Deploy writes unique
  project-named job/log files to Downloads and opens job pickers there by default.
- Next: in Revit, run twice from one source folder, confirm both job files are in Downloads and
  the source folder doesn't block the second run; verify Resume Job and Link Models open there
  and reuse the saved log. Also verify automatic link placement/worksets and sync.

### 2026-11-17: Parameter Groups tool
- Result: implemented a separate button that lists bound shared parameters from the active model
  without a setup file, applies one destination group per run, and uses the Shared Parameters
  model picker.
- Behavior is unverified in Revit. It uses `BindingMap.ReInsert` with the existing binding and
  reports parameters not bound in a model without changing them.
- Next: test Check only, then move one shared parameter on a copy. Confirm its Properties group,
  categories, instance/type, values, and persistence; also test a folder batch and a Revit version
  with the other parameter-group API overload.

### 2026-11-17: Shared Parameters, local-folder check-only
- Result: 13 local files were checked. Twelve current-version models reported all 14 parameters
  as needing to be added on Sheets. One `.rte` was skipped because it is saved in Revit 2021
  while Revit 2023 is running. The summary reported 13 models done, 1 with problems.
- Nothing was changed or saved (check-only).
- This confirms the local-folder route can open and inspect the listed files; it does not exercise
  the linked-model picker or resolve the `Linked_Model_Plum.rvt` reference warning.
- Next: test Add on a copy of a current-version model and confirm the resulting bindings and
  persistence.

### 2026-11-16: Shared Parameters, open-model report
- Result: the initial report confirmed all 14 parameters were added to Project1 and checked in
  the model, but ended with "Nothing is saved yet: save or sync Project1 to keep them." After the
  fix, the user confirmed the open-model run worked.
- Cause: the open-model path still exited without saving/syncing, contrary to D35.
- Fix: it now saves, or syncs and relinquishes for workshared models; any persistence problem
  appears in the final report.
- Next: verify by closing and reopening the model (and check Forma version history for cloud
  models).

### 2026-11-17: Shared Parameters, linked model transaction error
- Result: batch run failed on `MBI Project Template-2023-A.rvt` with
  "Document is a linked file. Transactions can only be used in primary documents", followed by
  "Cannot close a linked file."
- Cause: Revit returned a linked `Document` for a selected model already loaded as a link. The
  runner attempted a transaction and its error cleanup tried to close the linked document.
- Fix (unverified): linked documents are now reported as skipped with instructions to close the
  host and rerun from a local folder or Forma job file. Error cleanup no longer tries to close
  linked documents and reports close failures without masking the original failure.
- Next: reload pyRevit; select linked models while the host is open and confirm the linked target
  is skipped cleanly. Then close the host and run on the same models from a local folder.

## Open checks (Model Audit): unverified until tested in Revit
- [ ] Both buttons load (IronPython): Standards Audit and Build Dashboard appear on the Model Audit tab
- [ ] Dashboard Building / Discipline pickers: right buildings and disciplines from real project model names
- [x] Dashboard Export findings: the report panel opens; all differing records appear (including more than 300 in one inventory); Download .md works from a dashboard opened from disk in the work browser (Edge/Chrome); Copy all works where Download doesn't (e.g. a Teams/OneDrive preview); counts look right on a real project; Copilot accepts the .md
- [x] Dashboard Export results: choosing one inventory downloads every original occurrence and setting for selected models as CSV, including matching records, identical duplicates, and records beyond the 250-row display limit; search and Differences only don't filter it
- [ ] Fill Patterns: CSV includes grid count and angle/origin/offset/shift/solid-line/segment geometry; the findings report flags identical geometry under different names; older runs without geometry don't create same-settings findings
- [ ] `formadeploy` imports from Model Audit (shared.py path fallback)
- [ ] Local folder run of Template Review: counts in `run_manifest.csv` match the last Dynamo run
- [ ] Closed user worksets (`CLOSE_WORKSETS`): counts match a run with it set to False
- [ ] Workshared local central opens detached; the central file's date doesn't change
- [ ] Cloud model from a job file opens detached and closes; nothing synced (check Forma version history)
- [ ] Single-user cloud model falls back to a normal open
- [ ] Linked-models option finds cloud links (project + model GUID, region)
- [ ] A model already open is audited and left open
- [ ] "This open model only": audits the active model (local and cloud) with no checklist, leaves it open; family or never-saved model gives a clear message
- [ ] Dialogs during open are dismissed and logged, and the run doesn't stall
- [ ] FilterRulesText reads sensibly (strings, numbers, NOT rules, AND/OR groups)
- [ ] Dashboard opens in the browser after the run; time to build it from IronPython on ~10 models
- [ ] Cancel on the progress bar stops after the current model
- [ ] Forma folder link (needs the APS app): lists cloud models, subfolders option works
- [ ] Batch Export: button loads on the new Export panel; settings save and load
- [ ] Batch Export: PDF per sheet from a model that's NOT the active document (background export) is named by
      the pattern; combined PDF works; paper size follows the sheet
- [ ] Batch Export: DWG with a named export setup and with the default; one file per sheet, views merged
- [ ] Batch Export: IFC (inside a rolled-back transaction) and NWC (exporter installed) from a detached model
- [ ] Batch Export: a model without the sheet set is reported, the rest carry on; cloud models from a job file work
- [ ] Batch Export overnight (D83): Schedule it makes the job folder and the task (schtasks imports task.xml,
      UTF-16); Task Scheduler shows it under your login, "Run only when user is logged on", wake to run
- [ ] Batch Export overnight: pyrevit.exe is found (else the .bat uses `pyrevit` from PATH)
- [ ] Batch Export overnight: `pyrevit run run_export.py --revit=2023 --purge` with NO model starts Revit, runs
      the launcher and closes Revit. If it needs a model, note the exact error from last_run_cli.txt
- [ ] Batch Export overnight: in the launcher `__revit__` is the UIApplication (else the Application fallback works);
      dialogs are dismissed; PDF export works in that Revit; last_run.json and last_run_log.txt are written
- [ ] Batch Export overnight: Forma models open in the scheduled Revit (Autodesk sign-in kept); a run at night
      with the screen locked works; Scheduled exports lists next/last run; Run now and Remove work
- [ ] Links and Coordinates: button loads (IronPython) and its run finishes on the open model and on a folder of 3+ models
- [ ] Links and Coordinates: with user worksets closed (`LINK_CHECK_CLOSE_WORKSETS`), placed links are still found
      (no false "no copies"); status reads `InClosedWorkset`; pinned and workset values are right
- [ ] Links and Coordinates: shared coordinates read right: compare `coordinates.csv` with Manage > Coordinates >
      Report Shared Coordinates at the internal origin, and true north with Project Position (sign may be flipped)
- [ ] Links and Coordinates: a link placed by Shared Coordinates shows "Shared coordinates"; one moved 10 ft
      shows "Off by 10.00 ft"; a rotated one is flagged; works from the loaded link (open model) and from
      the link's own record (folder run)
- [ ] Links and Coordinates: detached cloud and local models are matched to the links that point at them
      (placement isn't "Not checked" when the linked model is in the run)
- [ ] Links and Coordinates: a missing local link, an unloaded link, an Attachment link, two copies at the same
      spot, an unpinned link and a link on the wrong workset are each reported once
- [ ] Links and Coordinates: older local link reports its Revit version (BasicFileInfo on a linked file)
- [ ] Links and Coordinates: still runs after the shared open/read/close loop moved to `runner.read_models`
- [ ] Links and Coordinates: `links_and_coordinates.html` opens and shows coordinates, findings,
      link placements and failures; model filters and finding-level filter narrow the right rows
- [ ] Warnings: button loads; on the open model the counts per type match Manage > Warnings
- [ ] Warnings: Select links in the pyRevit window select and zoom to the elements (pyRevit linkify)
- [ ] Warnings: picking a type at the end selects all its elements and zooms to them
- [ ] Warnings: on a folder/job run with user worksets closed (`WARNINGS_CLOSE_WORKSETS`) the counts match
      the same models opened normally
- [ ] Warnings: the names for common types match real Revit 2023 warning texts (`warncheck.KNOWN`)

---

### 2026-11-13: Shared Parameters, fourth try (Revit 2023, open model)
- Result: the progress bar ran, but the output panel stayed BLANK, so none of the result lines
  (or "Done") could be read. It has probably been blank on every run so far, including the plan
  printed before the confirmation. Nothing was in Manage > Project Parameters afterwards (this
  run already had the third try's shared parameter file fix).
- Likely cause of nothing being added: each parameter was added with its group as a ForgeTypeId
  (`BindingMap.Insert(def, binding, ForgeTypeId)`). That overload may only exist from Revit 2024;
  in 2023 every call would fail and the reason went to the blank panel.
- Fix (unverified): Insert/ReInsert try the ForgeTypeId group, then the BuiltInParameterGroup
  (matched by name), then no group (default group, noted in the report). The end popup now shows
  the first problem's reason itself.
- Cause of the blank panel: unknown. Everything went through `output.print_md`.
- Change (unverified): result lines are printed as plain text, and also written to
  `%APPDATA%\\FirmScripts\\shared_params_report.txt` (new each run). The run ends with a popup
  giving the counts that offers to open that file.
- Next: run it, read the popup, open the report and paste it here. Note whether the panel shows
  text now. Check Manage > Project Parameters.

### 2026-11-13: Shared Parameters, third try (Revit 2023, open model)
- Result: the progress bar ran through quickly, but nothing was created (not in Manage > Project
  Parameters).
- Cause (likely, two candidates): (1) Revit's shared parameter file setting was switched back
  BEFORE the parameters were added, which may leave the definitions unusable; (2) the commit's
  status was never checked, so if Revit undid the transaction the tool still said "Done".
- Fix (unverified): the file stays set until the parameters are added (`SharedParameterFile`);
  the commit status is checked; Revit's messages are printed; and after the commit the tool looks
  in the model and only counts parameters that are really there. Anything else is listed under
  "Not added" with the reason.
- Next: same test on a copy. Copy the whole output panel here (each line, "Revit's messages",
  "Not added", "Done"), then check Manage > Project Parameters.

### 2026-11-13: Shared Parameters, first tries (Revit 2023, open model)
- Result: same both times. New setup with everything ticked; the confirmation said "add 14
  parameter(s) and add categories to 0" (right: none were in the model). After Yes the output
  panel showed the list, then nothing more: no "Done" line, no error.
- Cause: unknown. All 14 are added in one transaction with no feedback until the end, so it was
  either still working (every category ticked = every element in the model), waiting on a Revit
  dialog behind a window, or stuck.
- Change (unverified): progress bar, one output line per parameter with its time, a "Finishing"
  step for the commit, warnings deleted during it (no dialog), and any error printed in full.
- Found while looking (not this problem): `ElementId.Value` (Revit 2024+) in
  `modelaudit/opener.py` made every link unreadable in 2023, probably why "Models linked in the
  open model" found nothing (Model Audit entry below); fixed with `revit_utils.id_value`. And
  `BuiltInParameterGroup` is no longer imported at the top (Revit 2025 removed it).
- Next: on a copy, try 2-3 parameters on 2-3 categories first, then the full set. Note how long
  each line takes and whether "Done" appears. If it sticks: can you click in Revit? Is a dialog
  hiding behind a window (Alt+Tab)? Check Manage > Project Parameters afterwards.

### 2026-11-13: Model Audit, Build Dashboard
- Result: failed after picking the run folder.
- Error text: `UnicodeDecodeError: 'unknown' codec can't decode byte 0xe9 ... Unable to translate
  bytes [E9]` in `json\encoder.py py_encode_basestring_ascii`, from `dashboard.render_html`.
- Cause: IronPython 2.7's json crashes on accented text (0xE9 = "é" in a name) when ensure_ascii
  is on. CPython (the unit tests) doesn't, so the tests missed it.
- Fix (unverified): the dashboard data is written by our own `dashboard.to_json` (plain ASCII,
  tested with accents, emoji, control characters). Forma Deploy's job file had the same risk;
  `manifest.save` now uses ensure_ascii=False.
- Next: pull, run Build Dashboard on the same folder. Note how long it takes for that many models.

### 2026-11-13: Model Audit, first try (cloud models)
- Result: failed on both cloud options.
- Forma folder link: stopped with the APS message. That's expected: listing a Forma folder needs the
  APS app from IT (D29). The option is now labelled "needs the APS app from IT" when there's no
  credentials file on the PC, and the message says it's an app the ACC admin adds, not a personal account.
- Linked models: "has no linked models that can be opened". Cause unknown: the old code skipped every
  link it couldn't read without saying why.
- Fix (unverified): loaded links are now read from their open linked document (cloud IDs or file
  path); unloaded links from their absolute path (the stored path can be relative). Every skipped
  link is listed in the output with its reason.
- Next: pull, open the host model (links loaded), run Standards Audit > Models linked in the open
  model. If it still finds nothing, copy the "Links ... that can't be audited" list here.

### 2026-11-11: Multi-building assignment
- Result: failed. After assigning models to the first building, the next building only listed the
  last model left; the others had been assigned without being ticked.
- Cause: pyRevit's SelectFromList returns ticked rows AND the highlighted row (the last one clicked).
- Fix (unverified): every checklist now reads the ticked boxes only (`formadeploy/ui.py`). After
  assigning, Deploy shows a building summary to confirm.
- Follow-up: the same model often needs to go to several buildings. Each building's list now
  starts fresh with every model; one model ticked for two buildings becomes two cloud models,
  and links go to the copy in the host's own building.
- Next: pull, run Deploy with several buildings using the same models; check the summary,
  the cloud names per building folder, and that each copy links within its own building.

### 2026-11-10: First run, relink stage
- Result: partly. Upload ran; relinking failed for each model.
- Error text: `Relink failed: Name`
- Cause: in pyRevit IronPython, `RevitLinkType.Name` raises `AttributeError: Name`. The crash happened
  before any link matching.
- Fix (unverified): `revit_utils.element_name()` falls back to `Element.Name.__get__` and type-name
  parameters. A link that can't be read now fails only that link. Errors now include the exception type.
- Next: pull, then use Resume Job on the same job file (uploads are kept; only relink reruns).

## Template
### YYYY-MM-DD: <what was tested>
- Revit / pyRevit version:
- Models used:
- Result: worked / failed / partly
- Error text (copy exactly):
- Notes / next step:
