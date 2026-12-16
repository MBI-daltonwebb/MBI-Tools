# Testing log

Newest entry at the top. One entry per test session in Revit. Keep it short:
what was run, what happened, the exact error text, and what to try next.
When an entry confirms an item in an "Open checks" list, tick it there in the same edit, with
the date in italics under it; a partial result gets a "Seen <date>" note under the item instead.

### 2026-12-16: Deploy skips blocked models; Resume Job picks them up (D86, not run in Revit yet)
- Written 2026-12-04 on branch `claude/recursing-noyce-e546fe`; ported onto FirmToolsBeta 2026-12-16.
- Change (unverified): `manifest.build_models` now puts a model with a name it can't read a
  discipline from, or an invalid ET/MP choice, into the job as status `blocked` (no key, no new
  name, reason in Note); the rest deploy. Still stops the whole run: newer Revit, two models for
  one discipline / overlapping MP-ET in a building, folders in different Forma projects.
  Deploy asks you to **pick the discipline** (best guess first) for a name that doesn't parse, or
  leave it blocked. Job files store `letters`. Resume Job: "re-check blocked models?"; a missing
  file → "renamed?" → pick it; `manifest.retry_blocked` then replaces the entry with pending
  model(s) and sets finished models in the same building back to *uploaded* so links are added
  both ways. Runner, link plans and `match_link` ignore blocked models.
- 531 of 535 unit tests pass (CPython 3.10). The 4 `UpgradeTests` plan errors use Windows `C:\`
  paths and fail the same way on main without D86 when run on Linux.
- Next, in SANDBOX (copy of a small set, one building is enough):
  - Rename one model so it has no discipline (e.g. `Structure model.rvt`). Deploy, choose
    **Leave it blocked**: preview shows it as BLOCKED (skipped), the others deploy and link;
    end message says 1 blocked. Job `.json` has `"status": "blocked"` for it.
  - Rename that file to `PN..._YEAR_STRU.rvt`. Resume Job → Yes → "isn't there any more" → Yes
    → pick the renamed file: it uploads, then every model in the building gets a link to it and
    it links them (check Manage Links in two of them); all rows `relinked`.
  - Deploy again with the bad name and **pick STRU** instead: no block, named `..._STRU`.
  - Resume a job with a still-bad name and say No to the rename: stays blocked, nothing else redone.
  - Confirm a newer-Revit file still stops the whole run before any upload.

### 2026-12-14: "Missing WPF resource key" warnings in Revit 2023 (fix not run yet)
- Seen: orange warnings at the top of the output window in Revit 2023 (pyRevit 7.0.1,
  IronPython forms): "Missing WPF resource key 'pyRevit.DefaultWindowTitle' on CommandSwitchWindow;
  using fallback 'User Input'." One per choice window.
- Cause: pyRevit (`forms/_ipy.py`) looks up a default title only when `show()` gets no title, and that
  key is missing in 7.0.1. Our 52 calls passed none (Deploy to Folder's 4 did).
- Fix (unverified in Revit): every `CommandSwitchWindow.show` passes `title="Firm Tools"`; rule in CLAUDE.md.
- Open checks:
  - [ ] Revit 2023: View Templates (either job) shows no orange warnings; choice windows titled "Firm Tools"
  - [ ] Revit 2025: same buttons still fine

### 2026-12-14: View Templates, Add view filters: linked targets skipped (Revit 2023, local)
- Run 10:40 (Revit 2023): source the open local copy of PN123456_test_2023_A, graphics from
  "03 - Floor Plans_Overall Plans", Add, targets local F and I (.rvt). Both skipped: "Revit has this
  model open as a link, so it can't be changed while linked." A links them; nothing changed.
- Fix (D106, unverified in Revit): when opening gives back the link, both View Templates jobs unload
  it (for you only in a workshared host), open and change the model, then load the link again.
  Cloud targets unchanged: they already opened on their own while linked (2025 runs above).
- Open checks:
  - [ ] Same run again: log shows "unloaded the link in ... (for you only)", F and I changed and
    saved/relinquished, then "link loaded again"; A shows the links loaded afterwards
  - [ ] Check only with linked targets: links unloaded and loaded again, nothing changed
  - [ ] Non-workshared host: link unloaded and loaded again
  - [ ] Copy view templates job: same on a linked target
  - [ ] A nested link: still skipped with the linked-model message
  - [ ] Cloud targets linked in the open model: no "unloaded the link" lines, run as before
- pyRevit also showed "Missing WPF resource key 'pyRevit.DefaultWindowTitle' on CommandSwitchWindow"
  (pyRevit 7.0.1 at work; harmless, from pyRevit itself).

### 2026-12-14: View Templates, Add view filters: Check only on 7 cloud models
- Run 10:12 (Revit 2025): source open model A, filters Mechanical - Black and Plumbing - Black,
  graphics from "03 - Floor Plans_Overall Plans", per-model template pick, Check only; targets
  cloud E, F, I, M, P, S, T (one after another).
- Result: all 7 opened (E 24 templates / 20 can take filters, F 10/10, I 5/5, M 9/9, P 11/11,
  S 21/19, T 30/29), each showed its own list, both filters "Copy into the model" everywhere,
  13 template picks "Add to the template", nothing changed, no errors or crash (I opened fine this
  time, unlike the View Templates crash of journal 0079).
- Next: the real run on these; then the same on a folder-based project (local centrals).

### 2026-12-14: View Templates, Add view filters: copies, assigns and updates graphics on I
- 09:12 run (Revit 2025): source open model A, 4 door filters, target cloud I, "Pick them from each
  model's own templates": I opened (5 templates, all can take filters), Architectural Plan ticked.
  All 4 filters copied, all 4 added to Architectural Plan, synced. No errors.
- 09:49 run: graphics from A's "03 - Floor Plan_Floor Plans", 3 fire filters, Update chosen: filters
  "Already in the model (same rules)", the 3 on Architectural Plan "updated (was: visible; on)", synced.
- 10:06 Check only with the 09:49 picks: all 3 "Already on the template", no note, so I's graphics now
  read back the same as A's "03 - Floor Plan_Floor Plans" (visibility, on/off, overrides text):
  the overrides stick. The plain "visible; on" after 09:12 was that run's graphics template
  (it didn't override these filters), not a failure.
- Still open: a pattern the target lacks; "No graphics"; list position; folder of models; Revit 2023.

### 2026-12-14: View Templates, Add view filters: first run did nothing (template names)
- Run: Revit 2025, source = open model PN123456_Cobie-testing_2025_A, 4 door filters (DOOR-FIRE-45 MIN,
  DOOR-FIRE-90 MIN, DOOR-FIRE-NONE, DOORS - BLACK), graphics from "03 - Floor Plans_Overall Plans",
  templates picked by name (5 "03 - ..." names), Add (real run), target cloud PN123456_Cobie-testing_2025_I.
- Result: I opened, every picked template "Not in this model", each filter "Not copied (no template
  gets it)", Saved "no changes", closed. No crash, no error.
- Reading: by-name picking only offered A's names (A was both source and open model); I's templates
  are named differently. Works as written, wrong design for this case.
- Fix (not run yet): new first choice "Pick them from each model's own templates as it opens" (D105
  amended). Also confirms: open/close of a cloud target, missing-template and unused-filter rows.
- 09:05 rerun: same result, "Templates I pick now by name" again with 03 - Floor Plan_Demo Plan,
  03 - Floor Plan_Floor Plans, 03 - Floor Plans_Overall Plans: names from A (source and active
  model), not I. Added: the by-name choice now names the models its list comes from, and the log
  shows the model opened, its template count and, when a picked name is missing, its templates.
- Next: rerun on I with "Pick them from each model's own templates", Check only, then Add.

### 2026-12-14: View Templates, Add view filters (D105) (not run yet)
- Change (unverified in Revit): View Templates first asks which job; the new one adds picked view
  filters from a file or open model to models and puts them on their templates. `vfplan` pure,
  tested (`tests/test_vfplan.py`, 11); `viewfilters` and `vfrunner` use the Revit API. The copy
  templates job is unchanged apart from the first question (its code moved into a function).
- Open checks:
  - [ ] Copy view templates job still runs as before (Check only on the open model)
  - [ ] Filters job, open model as target, Check only: report lists each filter (copy / already
    there / rules differ) and each template + filter; nothing changes
    Seen 2026-12-14: Check only on cloud I (not the open model) listed each filter and template, nothing changed
  - [ ] Real run on a copy, graphics from a source template: filters added to the picked templates;
    visibility, on/off, colors, weights, patterns, halftone, transparency match the source in V/G
    Seen 2026-12-14: 4 filters copied into I and added to Architectural Plan, synced; after an Update,
    a Check only read the overrides back identical to the source's (no V/G check by eye yet)
  - [ ] A fill or line pattern the target lacks: copied in (or noted as left out if it can't be)
  - [ ] "No graphics": filters added visible, on, no overrides
  - [ ] Where new filters land in the template's list (expected: at the bottom, taking priority)
  - [x] Template already has the filter with other graphics: left + reported; with Update: changed
    *2026-12-14* (Update on I, 3 filters; the next Check only found them the same as the source)
  - [ ] Same-name filter with different rules in the target: kept, listed with both rules
  - [ ] Filter whose categories a template's view type can't use (e.g. a section template): row
    says failed, the rest still done
  - [ ] Template that doesn't control V/G Overrides Filters: noted in the report
  - [ ] "Every view template": schedule/legend templates skipped, not failed
  - [x] "Pick them from each model": I's own templates listed
    *2026-12-14* (pre-fill after Check only and close-to-skip not tried yet)
  - [ ] Folder of 2 models: each synced/saved and closed; Revit 2023: same results
    Seen 2026-12-14: 7 cloud models in one Check only run, each opened and closed, no errors
- Next: Check only on the open model, then a real run on a copy.

### 2026-12-14: View Templates, Check only: Revit crashed opening the 2nd target (journal 0079)
- Run: Revit 2025, source = open model PN123456_Cobie-testing_2025_A (37 templates), Check only, cloud
  targets in the Sandbox. E opened (all worksets, so its 7 links loaded incl. I), checked, closed
  08:35:45. Opening I at 08:35:49: "Reading BasicFileInfo from ...2025_I.rvt failed. The local model
  has to be recreated", cache rebuilt, then crash at "catch SelectedPartitionsForEdit and do
  decommitDocument", `0xc0000005`. No report written (E's result lost).
- Reading: the same crash point as Translation Copy's four (journals 0060, 0061, 0065, 0069): a cloud
  model opened with `Application.OpenDocumentFile`. Not from D104 (the open code only changed name).
  This time the model's local had been loaded as a link of the previous target seconds before.
- Recover: restart Revit, delete `751231ce-9792-4600-ae90-1fe21dabc5c8*` in
  CollaborationCache\PT7YC9886RKXTFHM\209e8672-5c9b-4efa-9b31-6d8c9766045c\ and its CentralCache, rerun.
- Proposed (not built): Check only opens targets detached, read-only, user worksets closed
  (`opener.open_for_audit`), for the Setup tools; real runs unchanged.

### 2026-12-14: Setup runners tidied (D104) (not run yet)
- Change (unverified in Revit): `modelsetup.runner`'s `_version_problem`, `_open`,
  `_linked_document_problem` renamed `version_problem`, `open_target`, `linked_document_problem`
  and every caller updated (View Templates, Titleblocks, Project Info, COBie Data, Parameter Groups).
  Linked-model message is now tool-neutral ("…Close the host model (or unload the link), then run
  again."). View Templates and Titleblocks log a failed close (after a failure, after a run, and in
  the Titleblocks scan). Parameter Groups' Saved column uses `runner`'s words (same text as before).
- Open checks:
  - [ ] View Templates, Titleblocks, Parameter Groups, Shared Parameters each run (Check
    only) on a folder of 2 models with no error; Saved column as before
  - [ ] Parameter Groups real run on a copy: Saved says synced / saved / saved and relinquished as before
  - [ ] Any one of them on a model loaded as a link in the open host: skipped with the new message
  - [ ] Project Info write on a copy with one linked model that needs a change: link opens, value written
- COBie Data (also changed) moved to the Lab tab on 2026-12-14; it's tested with the rest of COBie.
- Next: Check only on each, then one real Parameter Groups run.

### 2026-12-15: Model Review (lab) on the open model; two Standards inventories fixed
- Run: Model Review, all three checks, open model BLDG-H-JFT-E. Finished: 1 reviewed; 2785
  standards items, 0 link problems / 6 to check, 5 unpinned link copies not changed, 11 warnings of
  2 types. Model read and left open.
- Two Standards inventories failed (the same code as Standards Audit, so that button had these too):
  - `fill_patterns`: `'FillGrid' object has no attribute 'IsSolidLine'`. FillGrid has no such
    property. Change: solid line = the grid has no dash segments (same True/False text in the CSV).
  - `project_parameters`: `Category is unexpectedly NULL.` One binding has a category Revit can't
    resolve. Change: categories are read one by one; one Revit can't read is listed as
    `(unreadable category)`, and a broken binding gets its own row instead of failing the inventory.
  - Both unverified in Revit.
- Open checks:
  - [ ] Re-run on BLDG-H-JFT-E: no "couldn't read" warnings; fill_patterns.csv and project_parameters.csv have rows
  - [ ] project_parameters.csv: find the `(unreadable category)` row; note which parameter it is
  - [ ] Standards Audit button on the same model: same two inventories now read
- Next: re-run, then a folder of 3+ models.

### 2026-12-11: Model Review (lab, D102): all-in-one review (not run yet)
- Change (unverified in Revit): new `FirmToolsLab.extension`, tab Firm Tools Lab, button Model Review.
  One pass of Standards Audit + Links and Coordinates + Warnings: each model opened once (detached,
  user worksets closed), every chosen check read from it, closed without saving. Results in
  `ModelReview_<date>_<time>\` with `review.html` summary and Standards\ / Links\ / Warnings\
  subfolders holding each button's usual files. Pure parts tested (`tests/test_reviewall.py`, 8).
- Open checks:
  - [x] Firm Tools Lab tab loads with the Model Review button and icon
    *2026-12-15*
  - [x] Open model, all three checks: runs, model left open and unchanged, review.html opens
    *2026-12-15 (BLDG-H-JFT-E)*
  - [ ] Each report link in review.html opens; Standards\dashboard.html matches a Standards Audit run
  - [ ] Folder of 3+ models (one workshared): each opened once (log shows one "Reviewing" per model)
  - [ ] Links: unpinned copies listed as "Not changed" in Links\link_pinning.csv
    Seen 2026-12-15: log says 5 not changed; CSV not opened yet
  - [ ] Only Warnings ticked: Standards and Links show "-" in review.html, no Standards\ or Links\ folder
  - [ ] A model that can't open (e.g. a bad path): row says "Couldn't open", the rest still run
  - [ ] Cancel mid-run: summary written for the models done
  - [ ] Revit 2023: same results
- Next: run on the open model, then a folder.

### 2026-12-11: Family Batch: Set values, and a value for added shared parameters (not run yet)
- Change (unverified in Revit): new **Set values (every type)** choice (`Name => value`), and
  Add shared parameters can give each new parameter a value, written once it's added (D81 rules
  file gets `values` and an optional `value` per add; older rules files still load). Text, Integer
  and Yes/No, lengths and other unit values via `FamilyManager.SetValueString` (project units),
  materials by name. Skipped when the parameter has a formula. 10 new tests in `test_famplan.py`.
- Also: MBI buttons in the combined test copy failed with `No module named mbi_logger`;
  a do-nothing `lib/mbi_logger.py` was added to the test copy and the repo (no usage logging yet).
- Open checks:
  - [ ] Family Export (MBI) runs to the end with no mbi_logger error
  - [ ] Add a shared text parameter with a value: every type has it
  - [ ] Set values on a family with 3+ types: text, `600 mm` length, Yes/No, a material name
  - [ ] Value on a parameter with a formula: reported skipped, nothing else fails
  - [ ] Revit 2023: same results
- Next: Check only on a copy of a family folder, then make the changes.

### 2026-12-11: Tool status reported by Dalton (not itemized)
- Dalton has been running his own tests of every tool (not following the open-check lists) and set
  each tool's status on the Revit Custom Tools FigJam board. Reported **tested in Revit**: Deploy Models,
  Deploy to Folder, Resume Job, Translation Copy, Link Models, Relink Active, Shared Parameters,
  Parameter Groups, Project Info, SP File Editor, View Templates, Linked Model Worksets, Titleblocks,
  Upgrade Files, Upgrade QA, Standards Audit, Build Dashboard, Links and Coordinates, Warnings, Batch
  Export. **In testing**: About / Update. **Not tested yet**: Family Batch. **In development**: COBie Data.
- Results weren't logged as runs happened, so the open checks below stay unticked; from now on results
  are logged with their checks (Dalton, 2026-12-11).
- Next: tick open checks as each one is seen again.

### 2026-12-10: SP File Editor: Import from Model skipped 28 parameters (unsupported data type)
- Result: importing from `PN123456_Cobie-testing_2025_A` (Revit 2025) offered 5, skipped 28 with
  "unsupported shared parameter file data type", e.g. `autodesk.spec:spec.int64-2.0.0`,
  `autodesk.spec.aec.piping:pipeSize-2.0.0`, `autodesk.spec.aec.electrical:potential-2.0.0`.
- Cause: `spfile.shared_file_datatype` only turned spec IDs into the 16 basic names (TEXT, LENGTH...);
  integers (`spec.int64`) and every HVAC/piping/electrical type were dropped.
- Change (unverified in Revit): spec IDs now map to the older names Revit writes in the file
  (`INTEGER`, `NUMBER`, `PIPE_SIZE`, `ELECTRICAL_POTENTIAL`, `NOOFPOLES`, `LOADCLASSIFICATION`...),
  but only to names in `VERIFIED_DISCIPLINE_DATATYPES` (all used in `Shared Parameters - BKR.txt`) or
  already in the open file; anything else is still skipped. 2 new tests in `test_spmerge.py`.
- Open checks:
  - [ ] Import from Model on the same model: the 28 are offered (only Family Type ones without a category skipped)
  - [ ] Save to a COPY, then Manage > Shared Parameters opens it in Revit (no "Error in readParamDatabase")
  - [ ] Add one imported MEP parameter (e.g. Voltage) to a project from the saved copy: unit shows as Electrical Potential
  - [ ] Repeat the import in Revit 2023 (firm version, D34) on a 2023 model: same result, and 2023 opens the saved copy
- Next: re-import, save to a copy, open it in Revit.

### 2026-12-10: Coworker's copy: every stacked button missing (Revit 2025.5): path too long
- Result: on a coworker's computer the tab showed only the large buttons (About / Update, Deploy
  Models, Shared Parameters, Standards Audit, Batch Export); all 7 stacks were missing, no error.
  Cause (Dalton confirmed): their copy sat in a very long folder path; the stacked buttons are one
  folder deeper (`<Panel>N.stack\`) and went past Windows' 260-character limit, so pyRevit skipped them.
- Change (unverified in Revit): `publish_beta.py` refuses a target where any published file would pass
  260 characters (warns within 20); About / Update warns (with the deepest path) when the copy it runs
  from is too deep. From Dalton's repo the deepest published file is 207 characters; from `C:\FirmTools\` 130.
- Next: coworker uses a short folder (the published tester copy); all 23 buttons show.

### 2026-12-10: About / Update in Revit, from the repo
- Result: the Review slide-out appeared with About / Update in it; the dialog said "Development copy"
  with the right path (pyRevit 6.5.5). Dalton: the slide-out is hard to find. Change (unverified): moved
  to a **Beta** panel at the far left; no warning icon for "Development copy" / "Up to date".
- Next: reload, check the Beta panel, click Reload now.

### 2026-12-10: About / Update button and publish script (D100)
- Change (unverified in Revit): **About / Update** in the Review panel's slide-out; `startup.py` in
  the extension root records the loaded `version.json` stamp; `tools/publish_beta.py` publishes the
  tester copy. Publish tested on a scratch folder: 200 files copied, caches skipped, a stale file
  deleted on the next run, version.json written; refuses a target inside the repo and an unpublished
  folder with files. 10 unit tests.
- Open checks:
  - [x] Review panel shows the slide-out arrow; About / Update is inside it, not on the panel face
    *2026-12-10* (works, but hard to find: moved to its own Beta panel at the far left, D100 amended)
  - [ ] Beta panel is first on the tab, About / Update as a large button
  - [ ] From the repo: says "Development copy"; Reload now reloads pyRevit and the tab comes back
    Seen 2026-12-10: "Development copy" message and the loaded-from path correct (shown with a warning icon; now none); Reload not clicked yet
  - [ ] startup.py runs (a published copy says "Up to date", not "Couldn't tell which copy"); if not, note the pyRevit version (D18-style naming?)
  - [ ] Publish to the shared folder, add it on a test computer: "Up to date"; publish again: "A newer copy was published"; Reload now: "Up to date"
  - [ ] Reload with a pyRevit output window open: no crash
- Next: reload, open the slide-out, run the checks above.

### 2026-12-10: Project Info: Revit can't open "Shared Parameters - BKR playgorund.txt"
- Result: Project Info (from the new Setup panel, so the button opens) stopped with "Revit couldn't
  open the selected shared parameter file ... Error in readParamDatabase. No model was changed."
- Cause (found by reading the file with `spfile`/`spwrite`): 148 FAMILYTYPE parameters have an empty
  DATACATEGORY (84 in Mechanical - Air Terminal, 35 Mechanical, 21 Plumbing, 8 others); Revit can't
  load a Family Type parameter without its category. Also not as Revit writes it (likely harmless,
  fixed in the copy): UTF-8 instead of UTF-16, GUIDs in braces, no HIDEWHENNOVALUE column, 60 names
  with garbled θ/° (UTF-8 read as ANSI). The rest is clean: 96 groups, 3,520 parameters, no duplicates.
- Copy to try: `Claude outputs/Shared Parameters - BKR playgorund (fixed, no Family Type).txt` (3,372
  parameters, written by `spwrite`). The 148 left out: `Claude outputs/BKR Family Type parameters missing a category.txt`.
- Next: Project Info with the fixed copy. If Revit opens it, the missing categories were the cause.
- Update (same day): the firm standard `Shared Parameters - BKR.txt` has all 148 categories, no braces and
  HIDEWHENNOVALUE; same 3,520 GUIDs. The playground was the standard plus one edit (12 USACE parameters
  moved to a new group "USACE-Project_Instance"), saved by the FIRST SP File Editor (`4749b9a`,
  2026-11-30), which wrote every DATACATEGORY empty, USERMODIFIABLE always 1 (5 locks lost) and GUIDs as
  `{UPPER}`. Fixed the same day in `520328a`; today's reader/writer round-trips the standard file
  exactly (CPython). Repaired copy, standard + the USACE move: `Claude outputs/Shared Parameters - BKR
  playgorund (repaired).txt` (3,520 parameters, 96 groups). Use it instead of the "no Family Type" copy.
- Next: Project Info with the repaired copy; then the SP File Editor save checks below on a COPY of
  the standard file (open, save with no edits, Compare: no differences; Family Type categories kept).

### 2026-12-09: Firm Tools Beta tab loads (D99)
- Result: after reload, the tab shows Deploy (6), Setup (11), Review (5): all 22 buttons, in the
  Mockup A layout. Large buttons wrap to two lines, stacked labels fit on one line, icons colored by
  panel (light theme). Buttons not clicked yet.
- Next: click each button to its first dialog; Link Models, Standards Audit, Project Info past
  model picking; Batch Export overnight launcher.

### 2026-12-09: Reorganization into Firm Tools Beta (D99)
- Change (unverified): the three extensions are now one, `FirmToolsBeta.extension`, tab **Firm Tools
  Beta**, panels Deploy / Setup / Review. Buttons, scripts and lib code are unchanged apart from:
  one `lib/`, `shared.py` path fallbacks, Link Models' ModelAudit path hack removed, Batch Export's
  overnight launcher gets one lib path instead of two, stacked buttons have one-line titles, every
  button has the Tabler icon from the mockup. Unit tests: 468 of 472 on Linux (4 Upgrade Files tests
  use `C:\` paths; run them on Windows).
- Open checks:
  - [ ] Old tabs (Forma Deploy, Model Audit, Model Setup) gone after reload; Mockup A/B tabs gone after removing `mockups\ribbon`
    Seen 2026-12-09: not in the visible part of the tab bar (screenshot cropped)
  - [x] Firm Tools Beta tab: Deploy, Setup, Review in that order; large and stacked buttons as in HOWTO section 1
    *2026-12-09*
  - [x] Stacked labels fit on one line (Links and Coords, Link Worksets, Translation Copy, SP File Editor are the longest)
    *2026-12-09*
  - [ ] Icons readable at 16 px, light and dark theme
    Seen 2026-12-09: light theme, all 22 readable and colored by panel; dark theme not checked
  - [ ] Every button opens its first dialog (22), in IronPython; Link Models, Standards Audit and Project Info (they import across packages) get past their first step
  - [ ] Batch Export: schedule an overnight job; the launcher runs (one lib path)
  - [ ] Tester copy: robocopy to a shared folder, add it on a second computer, tab loads
- Next: reload at work, work through the checks above.

### 2026-12-09: Translation Copy, partial batch: BLDG-D-FCM set (first half of the D98 test)
- Result: step 1 in BLDG-D-FCM-G; ticked G, M, S, P; left out A, E, T, I, F. Step 2 copied and
  relinked the 4 (17:19-17:30, no errors, no crash). Links from the copies to the 5 left-out
  models stay on the originals, listed as "Still on the original: left out" (19 rows; G's are
  loaded, as in the original). The left-out part of step 1 works.
- Note: no set name was typed, so the report header shows the folder URN instead of a name.
- Next (rest of D98): step 2 again on `BLDG-D-FCM-G_translation_copy_20261209_171827.json`, tick
  the 5 left out. Expect them copied, G, M, S, P relinked again, and their links on the new copies.

### 2026-12-09: Translation Copy, copy left-out models later (D98)
- Change (unverified): step 2 lists models left out in step 1 (none ticked); ticked ones go back
  to pending and the finished copies that link them are relinked again (`include_left_out`).
  Step 1's checklist now says unticked models can be copied later. 27 unit tests.
- Next: step 1 on a small set, untick one model, step 2. Then step 2 again on the same record,
  tick it: it's copied, and the earlier copies' links to it now show the new copy (Manage Links);
  the report no longer lists it as "Still on the original: left out".

### 2026-12-09: Translation Copy, DETAIL MODEL set finished after clearing the cache
- Result: Dalton renamed his CollaborationCache and reran step 2 on the same record: T copied, all
  9 relinked, no crash (16:47-16:58). Report: 61 links. A and I link the building I models
  (BLDG-A-TMM-I, BLDG-C-CMM-I, ...), which aren't in the set: unloaded and listed as not copied.
  E, F, M, P, S, T link old local files (Linked_Model_*, USACE_Revit2021_*, KAAB-13-0001-*,
  placeholders): left on the original. `Linked_Model_Fire.rvt` in M and P couldn't be identified
  (left as it was). The originals had those links unloaded.
- Change: the "checking workset owners" pre-check is removed (it never read a cloud model, cost
  up to ~1 min per model, and the ownership theory was ruled out).
- Next: open DETAIL MODEL-G's copy and compare a sheet export with the original.

### 2026-12-09: Translation Copy, DETAIL MODEL set: crash opening the 9th original (journal 0069)
- Result: step 1 in DETAIL MODEL-G; step 2 from a blank project with nothing else open. G, A, E, F,
  I, M, P, S copied (about 1.5 min each). Opening the original DETAIL MODEL-T crashed Revit at the
  same point as before ("catch SelectedPartitionsForEdit and do decommitDocument", `0xc0000005`),
  16:37:51. T's local was built fresh seconds before; RAM 4 GB free, Revit 7 GB. Record intact:
  8 copied, T pending.
- Reading: four crashes now at this exact point, with stale and fresh locals, low and plenty of
  memory, a link loaded and nothing loaded. Common factor: opening a cloud model through
  `Application.OpenDocumentFile`. Looks like an intermittent Revit 2025 bug (~1 open in 10 today).
  No code change known to prevent it; the run resumes from the record.
- Next: restart Revit, delete T's half-built cache (`8ecbb32b-82f6-48bb-87b9-7870c1f0a975*` in
  CollaborationCache\PT7YC9886RKXTFHM\13bf3d95-2d1a-4548-9d0e-8a450f9f3ec4\ and its CentralCache
  subfolder), run step 2 on `DETAIL_MODEL-G_translation_copy_20261209_162000.json`. Consider
  reporting the four journals (0060, 0061, 0065, 0069) to Autodesk.

### 2026-12-09: Upgrade QA (D92), SANDBOX ARCH + STRU twice (Forma)
- Result: UpgradeQA_20261209_131440 vs _132701, no upgrade. 68 findings: 40 Problem Tags Moved
  (all keynote tags, all by the same 266.5 ft), 6 Problem Links Changed: where, 6 Check Links
  Changed: status, plus the usual Links and Coordinates findings on the later run.
- Cause: in the first run ARCH's ELECT/FIRE/INTR/MECH/PLUM/TELE links were Unloaded; in the second
  all were Loaded. The 40 keynote tags tag elements inside those links (tagged id = the link
  instance), so their head position reads differently when the link isn't loaded. An unloaded
  link also reports no path, hence "where" blank -> Cloud. Dalton: auditing only some models
  makes things that reference other models move.
- Fix (unverified in Revit; checked against these two runs): the audit records `link_refs` (links a
  tag or dimension points into); older runs work it out from the tagged UniqueId (its last part
  is the link instance id). A link loaded in one run and not the other gets one Check (`Run`,
  `Links loaded differently`), and moves/changes of tags and dimensions on it are Check, not
  Problem. A blank "where" or path from an unloaded link is no longer a finding. Rerun of
  these two runs: 63 findings, 0 Tags Problems; the 4 Problems left are real (STRU, a cloud
  model, links local files in Downloads).
- Next: audit with the same links loaded in both runs; Compare. Expect only the Links and
  Coordinates findings.

### 2026-12-09: Upgrade QA (D92), first Compare (same model twice, no upgrade)
- Result: Compare of UpgradeQA_20261209_085520 vs _090130 (BLDG-A-TMM-A, Revit 2025, the open model,
  read 6 minutes apart) ran; the `_num` fix is confirmed. 34 findings, all Problem: 31 Viewports
  Moved, 2 Dimensions Changed: values, 1 Dimensions Moved. Family instances (215), tags (614) and
  text notes (577) matched exactly; schedules, rooms, counts, links: no findings. Audit .json
  about 1.1 MB for this model.
- Viewports: noise. 31 of 109 outline centers (`GetBoxCenter`) shifted 0.01-0.4 ft; the outline
  follows the view's extents. Fix (unverified): the audit also records
  `GetProjectionToSheetTransform().Origin` and Compare uses it; runs with only the center get
  Check, not Problem, with a note to audit again.
- Dimensions: read straight from Revit, so probably real, not noise: id 15693039 (01_FP_DOC)
  12.14 -> 179.66 ft, text moved 96 ft; id 16561152 (TRANSVERSE BUILDING SECTION AREA A - Callout 1)
  segments 7.53 + 11.15 -> 11.15 + 0. Confirmed real: Dalton edited the live model between the
  two runs to see what the compare catches. So the dimension checks work; the viewport findings
  were the only noise.
- Next: audit the same model twice more with no edits between, Compare: expect no findings.

### 2026-12-09: Upgrade QA (D92), audit works; Compare crashed
- Result: audit of BLDG-A-TMM-A (Revit 2025, the open model) read everything: 215 family
  instances, 1668 dimensions, 614 tags, 577 text notes, 34 sheets, 117 schedules, 27 rooms/areas/
  spaces; 0 failed. So the `dashboard.to_json` fix (2026-12-08) is confirmed.
- Compare of UpgradeQA_20261209_085520 vs UpgradeQA_20261209_090130 crashed in `upgradeqa._num`:
  `SystemError: Object reference not set to an instance of an object.` IronPython's `float(None)`
  raises a .NET NullReferenceException, not TypeError, so it wasn't caught (an empty rotation).
- Fix (unverified): `_num` returns None for None/empty before calling float and catches any error;
  test added.
- Next: rerun **Compare two audit runs** on the same two runs (no new audit needed). If both are
  the same unchanged model, expect no findings; anything listed is noise to look at.

### 2026-12-09: Batch Export, two runs checked from the output folder
- Runs: (1) 2026-12-08 evening, PN123456_123456_2025_FIRE and _GEN, not the open model;
  (2) 2026-12-09 morning, BLDG-A-TMM-A, already open (read in place, left open). Both: PDF, DWG,
  IFC, NWC; every sheet; `{Sheet Number} - {Sheet Name}`; one combined PDF per model; Revit's
  default DWG setup; a folder per model, into Downloads\Export testing.
- Checked the files (not opened in Revit/CAD; counted and inspected):
  - Combined PDFs: 13, 3 and 34 pages, matching each model's sheet count. Paper size follows the
    sheet (A1 and A3 mixed in BLDG-A; a 17.4" x 5.2" HOME page in GEN).
  - DWG: one per sheet (13 + 3 + 34 = 50), named by the pattern, no extra view files, so views are
    merged. Revit also writes a `.pcp` per DWG and the sheets' raster images (logos) beside them.
  - IFC: BLDG-A 266k lines with geometry; FIRE and GEN have no building elements (template models).
  - NWC failed on every model: `the Navisworks exporter isn't installed on this PC`, reported, and
    the other formats carried on.
- Found: `batch_export_report.csv` had a BOM at the start of EVERY row. IronPython's `utf-8-sig`
  writes a BOM on each `write()` call. Fixed in `csvio.write_csv` (all audit CSVs too),
  `translateplan`, Project Info and SP File Editor: one write per file. `csvio.read_dicts` now drops
  stray BOMs so older CSVs read cleanly. Tests added.
- Found: the report is overwritten by the next run into the same folder (run 1's report is gone).
- Fixed: the summary printed twice ("Finished: ..." from the runner's log, then a bold copy from the
  button). The "Which sheets?" prompts are now "Which sheet set?", and the type-a-name box says why
  it appeared (no sets in the open model, or no model open).
- Added: a PDF export setup picker (after "PDF files:"), like the DWG one; unverified.
- Next: reload pyRevit; a run with a named sheet set (one model without it), a named PDF setup and a named DWG setup;
  one PDF per sheet; save and reload the settings; open one DWG to see the images resolve.

### 2026-12-08: Deploy to Folder, Resume after the transmitted-flag fix
- Ran: Deploy to Folder → Resume on `test_folder_deploy_20261208_155235_182000_job.json`.
- Result: only ARCH, GEN and ET were picked up (FIRE and MP skipped as *linked*); nothing was saved
  again. Each logged "Cleared the transmitted flag on the saved central", got its 4 links and saved.
  Finished: 5 of 5 centrals *linked*. The transmitted-flag fix works.
- Not yet checked by eye: link type/pin/relative path/worksets owned in each central, opening a
  central normally (new local offered), a file-server target and a second PC.
- Next: open one central normally and check its links; then a run into a file-server folder.

### 2026-12-08: Deploy to Folder, first run (5 MBI templates → C:\Users\...\Downloads\test)
- Ran: A, FP, G, MP, ET templates (ET as one combined model), one building, target on C: (warned as
  expected). Job `test_folder_deploy_20261208_155235_182000_job.json` in Downloads.
- Phase 1: all 5 saved as centrals with new names; source links removed.
- Phase 2: links added in all 5 (4 each), worksets pruned/created. FIRE and MP finished *linked*.
  ARCH, GEN and ET failed on save: `sync/relinquish failed (Exception: This Document does not have a
  central location: Worksharing needs to be enabled and central model saved.)` Their links were not
  saved (the model is closed without saving after a failed save).
- Cause: exactly the three models that had links went through the temporary copy, which is marked
  *transmitted* so its links can be unloaded. SaveAs as central keeps that flag; reopened, Revit
  treats the file as transmitted with no central. (Deploy Models' SaveAsCloudModel clears it.)
- Fix: `folderdeploy.clear_transmitted` clears the flag on the saved central after phase 1, and
  phase 2 clears it before opening (so this job's three files are repaired on resume).
- Also seen: a combined ET model's links go on `LINK_ET` (no preferred workset for ET; MP uses
  Link_Mechanical). Same in Deploy Models; question in TASKS.md. The log still says "before the
  cloud save" (shared message from deploy.py).
- Next: reload pyRevit, Deploy to Folder → Resume → pick that job. Expect ARCH, GEN, ET to finish
  *linked*. Then open one central normally: Revit should offer to create a new local.

### 2026-12-08: Deploy to Folder, first click
- Result: button loads. pyRevit printed `WARNING [pyrevit.forms._ipy] Missing WPF resource key
  'pyRevit.DefaultWindowTitle' on CommandSwitchWindow; using fallback 'User Input'.` A pyRevit
  warning, not an error: the popup still shows, titled "User Input". It appears when
  `CommandSwitchWindow.show` gets no `title`; no button in the repo passes one.
- Fix: Deploy to Folder's four choice popups now pass `title="Deploy to Folder"`.
- Next: reload pyRevit, confirm the warning is gone, carry on with the run.

### 2026-12-08: Deploy Models, SANDBOX run passed (reported, not itemized)
- Dalton has been running Deploy Models at the office and reports the SANDBOX run passed.
  Results weren't logged as runs happened, so the Forma Deploy open checks below are still unticked.
- Next: go through the open checks and tick what's already been seen (TASKS.md).

### 2026-12-08: Translation Copy, F-16 Beddown Tandil run finished (folder TEST)
- Result: 9 copies (TMM-G, A, E, I, F, M, S, P, T), all *done* after a rerun. A PC crash at 10:21
  stopped the first relink pass at TMM-M (journal 0066 just stops; TMM-M is 1.18 GB uncompressed,
  Revit ~10 GB used). The rerun failed on the G and A copies with "Some data in file ... needs to
  be recovered" (their local caches, damaged by the crash); after that they finished. Copy pass
  took ~3.5 min/model for G and A, ~1 min for E-T; relink ~5 min/model. "Checking workset
  owners" took 8 min and couldn't read any model: remove it. BLDG-H-JFT-A: unloaded in F, in
  the report as not copied.
- Open question: the record says every TMM link in the originals of E, I, F, M, S, P, T is
  unloaded (G and A: all loaded). Confirm in Manage Links on one original; if they're really
  loaded, the detection is wrong and the copies need their links reloaded.
- Change: the HTML report has sections: Not copied (one row per outside model), Links to fix,
  Still pointing at the original, Unloaded in the original too (collapsed). Rendered from this
  run's record. 31 unit tests.

### 2026-12-08: Upgrade QA (D92), first audit run
- Result: one model (PN123456_123456_2025_FIRE, Revit 2025). Every section read: 0 family
  instances, 305 dimensions, 1 tag, 391 text notes, 13 sheets, 9 schedules, 3 rooms/areas/
  spaces. Saving failed: `1571597L is not JSON serializable`, so the model counted as failed.
- Cause: IronPython gives ElementId numbers as `long` (Int64 ids, Revit 2024+), which its json
  refuses.
- Fix: `upgradeqa.save_record` wrote such values as plain ints; also removed a duplicate error
  line in the log.
- Rerun 14:26: same read, saving failed again: `'unknown' codec can't decode byte 0xa7` (a `§`,
  likely in a text note). IronPython's json.dumps also fails on non-ASCII text.
- Fix (unverified): Upgrade QA now writes JSON with `dashboard.to_json`, the writer the dashboard
  already uses in Revit for exactly these two problems (long ids, non-ASCII text); the
  `_json_default` workaround is gone. Test with a long id and `§`/accented text added.
- Next: rerun the same audit; expect 1 read, 0 failed. Then confirm the 0 family instances is
  right for that model (no sprinklers or other loadable families placed?). If it has some,
  the model-category filter in `upgradecollect.families` is too strict.

### 2026-12-08: Upgrade QA (D92), built, not yet run in Revit
- Change (unverified): new **Upgrade QA** button (Model Audit tab, Standards panel). Audit writes
  one JSON per model to `UpgradeQA_<date>_<time>` (all worksets open); Compare writes
  `upgrade_qa.html` and three CSVs to `UpgradeCompare_<date>_<time>`. Compare logic and report
  have unit tests; everything that reads Revit (`upgradecollect`) is untested.
- API to watch, in order of risk: `Dimension.Segments`/`TextPosition` on spot and angular
  dimensions; `IndependentTag.GetTaggedLocalElementIds`; room/area/space tags (`Room`, `Area`,
  `Space`); `ViewSchedule.GetCellText` on every schedule; `FamilySymbol.FamilyName`. A failing
  section shows as *Not read* in the audit table and as a Problem in the compare.
- Next, in Revit:
  1. Audit one small model twice with no changes, Compare: expect no findings at all. Any
     finding here is noise to fix first (e.g. a value that isn't stable between reads).
  2. Move one door 1", change one schedule value, delete one wall; audit, Compare: expect
     Moved, Changed: values, Missing and Fewer elements (Walls).
  3. A real upgrade: audit 2023 models, Upgrade Files to a newer Revit, audit the output,
     Compare. Note the run time with all worksets open on the largest model and the size of
     its .json.

### 2026-12-08: Translation Copy, set limited to the host model; unload + link report (D91)
- Change (unverified): the copy set is the host, its links and links loaded under it (walked
  from the host's own link instances, so other open models don't count). Links to anything
  else are unloaded in the copies and listed in `<record>_links_report.csv` (UTF-8 with BOM for
  Excel) and in the output window. This morning's "found and added in step 2" is removed.
  Step 2 also writes `<record>_links_report.html` (`translatereport.py`, same look as the Links and
  Coordinates report) and opens it in the browser; to-reload rows highlighted at the top, a copy
  filter. 35 unit tests.
- Next (F-16 Beddown Tandil): restart Revit, delete JFT-M's half-made local (see next entry),
  open TMM-G only, step 1: JFT-A (and JFT-M if known) under "Not copied". Close TMM-G, step 2
  from a blank project. Open the TMM model that links JFT-A: JFT-A unloaded, in the report as
  "Unloaded: not in the copy set". Open the report in Excel; check the columns read well.

- Result: step 1 in `BLDG-A-TMM-G`. `BLDG-H-JFT-A` is linked in another model of the set but
  not in G, so it wasn't loaded; Dalton said Yes to "open each one briefly". JFT-A opened fine
  (fresh local), its links loaded (incl. JFT-M), it closed; then opening `BLDG-H-JFT-M` (also a
  fresh local) crashed at the same point as before ("catch SelectedPartitionsForEdit and do
  decommitDocument", `0xc0000005`). Revit was using ~13 GB with ~750 MB RAM free.
- Reading: a broken local isn't the whole story (JFT-M's local was new). Opening cloud models
  through the API crashes Revit 2025 now and then at this point; extra opens and low memory
  likely raise the odds.
- Change (unverified): step 1 never opens a model; the "open each one briefly" prompt is gone.
  Step 2 already opens every source with its links loaded, so it reads the links there and adds
  any model linked inside a source that isn't in the record yet (`translateplan.add_found`,
  logged "Found X linked in Y; added to the copy list"), then copies it in the same run; a
  same-name clash is logged and not copied. The step 2 prompt asks to close other models for
  memory. 26 unit tests.
- Next: restart Revit. Delete JFT-M's half-made local (CollaborationCache\PT7YC9886RKXTFHM\
  13bf3d95-2d1a-4548-9d0e-8a450f9f3ec4\ items starting `2f63ea4c-67c6-4263-abed-76475abd2e72`).
  Open TMM-G, run step 1 (JFT-A listed, "its own links weren't read"), save the record, close
  TMM-G, run step 2 from a blank project. Expect JFT-M (and anything else inside JFT-A) "found"
  and copied. If it crashes again, send the journal.

- Result: step 2 again on the same record with "check their links again". F relinked all 7 links
  to the copies (opening every workset by id fixed the closed-workset error). I, S and T: every
  link "already on the copy, reloaded". A, E, M, P: already on the copies, nothing to change.
  All 8 *done*. Verified so far: copying (cloud -> temp local -> SaveAsCloudModel), relink by
  `LoadFrom`, workset-by-id open, reload on rerun.
- Still to check in Revit: open the Korean I copy; Manage Links shows only Korean copies, all
  loaded; placement and link view overrides match the original; export one sheet from each and
  compare; the originals have no new version in Forma. A fresh run (new record) to confirm the
  original's unloaded links are recorded and kept unloaded.

- Result: after deleting I's cached local, step 2 ran with no crash. All 8 copied into the Korean
  folder ("Saved a temporary local copy" each), so saving an open cloud model as a local file
  works. Relink: I, A, E, M, P, S, T done; F failed on all 7 links with "The element "this
  RevitLinkType" is in a closed workset." In I, S and T every link was logged
  "-> copy (unloaded)": the code kept the COPY's unloaded state, which likely came from making the
  copy with worksets closed, not from the original. The I (sheets) copy probably has all links
  unloaded.
- Changes (unverified): (1) when an original is opened for copying, its unloaded top-level links
  are recorded (`unloaded_links`); after relinking, only those are unloaded, everything else is
  loaded. Records made before this have no list, so every link is loaded. (2) Copies reopen with
  every workset opened by id (`GetUserWorksetInfo` + `WorksetConfiguration.Open`), for F's
  closed-workset error. (3) Step 2 asks whether to check links again on finished copies; a link
  already on its copy is reloaded if it should be loaded. 25 unit tests.
- Next: reload pyRevit, run step 2 on the same record, say Yes to "check their links again".
  Expect F relinked and I, S, T links loaded. Then open the I copy: Manage Links shows the Korean
  copies, loaded; placement and view overrides match the original; export one sheet from each
  and compare. Did the originals have any links unloaded on purpose? If so, unload those in the
  copies by hand (this record has no list).

- Result: from a new blank project, step 2 read the workset owners of all 8 models without
  opening them (I, A, E, F, M, P, S, T; no stop, so Dalton owns no worksets: the ownership idea
  is ruled out). It then opened I, Revit reused the same cached local (`Cloud Local`, local=1)
  and crashed at the same point (14:38:41). The I cache hadn't been deleted yet.
- Next: (1) open I in Revit normally from the Model Browser. If that crashes too, the cached
  local is broken: close Revit, delete the `751231ce-...` items in the CollaborationCache folder
  (path in the next entry), retry step 2. (2) If the normal open works, the API open of an
  existing cloud model is the problem; change approach (plan B: user opens each source, the
  tool saves the open model as the local copy).

### 2026-12-07: Translation Copy, both crashes explained
- Journal 0060 (13:44 crash): at 13:42 Dalton opened P from the Model Browser; P loads I as a
  link. Step 2 then opened I as its own document while it was loaded as a link in P -> crash at
  "catch SelectedPartitionsForEdit and do decommitDocument", `0xc0000005`. The "close these
  models first" check missed it: it went by cloud GUID only, and a link document's cloud path
  apparently couldn't be read.
- Journal 0061 (14:28 crash): only SANDBOX ARCH and its SANDBOX links were open. Revit reused
  I's local cache (`Cloud Local`, local=1), the one the 13:44 crash left half-made, and crashed
  at the same point. The `OpenAllWorksets` change made no difference.
- Changes (unverified): the busy check also matches every open document's name (copies share
  names, so an open copy blocks too) and lists what to close; step 2 also stops, without opening
  anything, if the user owns worksets in a source (`GetUserWorksetInfo`), a possible cause left
  over from the 12-03 Deploy run.
- Next: with Revit closed, delete I's cached local: in
  `%LOCALAPPDATA%\Autodesk\Revit\Autodesk Revit 2025\CollaborationCache\PT7YC9886RKXTFHM\209e8672-5c9b-4efa-9b31-6d8c9766045c\`
  the `751231ce-9792-4600-ae90-1fe21dabc5c8*` file(s) and folder(s) only. Start Revit with no
  Cobie model open (a blank project or SANDBOX is fine), reload pyRevit, run step 2.

### 2026-12-07: Translation Copy, Revit crashed opening the first source
- Result: Step 2 rerun crashed Revit 2025 while opening `PN123456_Cobie-testing_2025_I` from
  the cloud. Journal 0060: right after the elements loaded, "catch SelectedPartitionsForEdit and
  do decommitDocument" then `captureTryCrash 0xc0000005` (access violation). Nothing was saved
  locally or in Forma.
- Cause (likely): the open used `CloseAllWorksets` on a cloud model; the crash is where Revit
  applies the workset (partition) selection. Every cloud open that has worked here
  (`revit_utils.open_cloud`, Deploy relink) uses `OpenAllWorksets`.
- Change (unverified): sources now open with `revit_utils.open_cloud` (all worksets open, not
  detached), then save as a temporary local central as before. Slower, because links load.
- Next: reopen Revit, reload pyRevit, run Step 2 on the same record. If it crashes again,
  send the newest journal; if it stops at "couldn't save a local copy of the source", send
  the exact text.

### 2026-12-07: Translation Copy, step 2 can't detach cloud models
- Result: Step 1 in the I model listed all 8 models (I, A, E, F, M, P, S, T); the link fix worked.
  Step 2 (target folder "Korean"): every model failed before anything was created with
  "Detach option is not valid for cloud model. Parameter name: Open Options". Nothing was made
  in Forma; the record still has every model without a copy, so it can be rerun.
- Cause: the Revit API won't open a cloud model detached. (Model Audit's opener falls back
  to a normal open for the same reason.)
- Change (unverified): each source opens normally (worksets closed), is saved as a temporary
  local central in %TEMP%, and is closed without saving or syncing. That file then goes through
  the Deploy path that is known to work (open detached, `SaveAsCloudModel`, sync). Step 1's
  "read their links" opens the same way, with worksets open.
- Next: reload pyRevit, run Step 2 again on the same record. Check that the originals have no
  new version in Forma (nothing synced), and that the copies appear in Korean. If it fails at
  "couldn't save a local copy of the source", send the exact text.

### 2026-12-07: Translation Copy, step 1 found no links
- Result: Cobie_Testing, step 1 in `PN123456_Cobie-testing_2025_I`: 0 links; every link
  (A, E, F, M, P, S, T) failed with "elemId does not represent an external file reference.
  Parameter name: elemId".
- Cause: links added from Autodesk Docs have no external file reference, so
  `ExternalFileUtils.GetExternalFileReference` throws (Links and Coordinates already works
  around this, D85).
- Change (unverified): a cloud link is now identified by, in order: its file reference, the
  document of a loaded instance, its external resource reference (key names guessed: any GUID
  values under keys mentioning model and project), then its name matched to a model found
  elsewhere in the set. Unread models are opened with worksets open so their links load.
  Relink in step 2 uses the same lookup. 22 unit tests.
- Next: run step 1 again in the I model. Expect A, E, F, M, P, S, T listed with a link count.
  If a link shows "couldn't be identified", note whether it's loaded in the I model.
  In step 2, check that `LoadFrom` with a cloud path works on a link that was added from
  Autodesk Docs (exact error text if not).

### 2026-12-07: Translation Copy, new button (D90)
- Change (unverified): Step 1 reads the open cloud model's links and the links inside every
  link document already loaded, optionally opens unread ones detached to follow their links, and
  saves a record in Downloads. Step 2 opens each source detached from the cloud,
  `SaveAsCloudModel` into the pasted folder with the same name, syncs, then repoints each copy's
  top-level links to the copies with `LoadFrom` and re-unloads links that were unloaded.
  19 unit tests pass (Linux). Nothing below has run in Revit.
- Next, in SANDBOX with an empty target folder:
  - Step 1 in the G model with links loaded: every model listed; an overlay link's own links
    show "not read" until you say Yes; after Yes, models linked only inside it appear.
  - Step 2 with the G model closed: does the button run with no model open, or does it need a
    blank project? Note which.
  - Copies appear in the new folder with the same names (check `CLOUD_NAME_WITH_EXTENSION`),
    workshared, nobody owns worksets afterwards.
  - Open the copied G: every link points at the copies (Manage Links shows the new folder),
    placement unchanged, view overrides on links unchanged, an unloaded link is still unloaded,
    a nested link inside a copied ARCH shows the copied model.
  - Export one sheet from the original G and the copied G; they should line up.
  - Run Step 2 again on the same record: "already done", nothing copied twice.
  - Step 2 with the original G still open: stops with "Close these models first".

### 2026-12-07: Titleblocks shows which sheets changed
- Change (unverified in Revit): sheets already on the standard now read *updated with family*
  when the family was updated in place (Check only: *would be updated with family*); moved
  sheets read *moved* / *would be moved*. Window adds "Sheets changed" (per model: updated
  with the family, moved to it) and a list of moved sheets to check by eye. `tbplan.
  mark_family_update`, `changed_by_model`, `is_moved`; 4 new tests (21).
- Next: Check only on Cobie_Testing: counts match the CSV filtered on Action; a model where the
  family is added fresh shows 0 updated.

### 2026-12-07: Linked-models picker dropped an unloaded cloud link (model M)
- Result: Titleblocks run from model A with "linked models": 7 of 8 models; M listed as
  "couldn't read the link (Exception: elemId does not represent an external file reference)".
  M is linked directly in A but was **unloaded**. Titleblock results otherwise as expected.
  This run was before the wording change (log still said "loaded or updated").
- Cause: a link to a cloud model is an external *resource* reference, not a file reference.
  Loaded links were read from their open document; unloaded ones went to
  `ExternalFileUtils.GetExternalFileReference`, which throws for cloud links.
- Fix (unverified): `opener._target_from_reference` checks `IsExternalFileReference`; if not,
  `_target_from_resource` reads `RevitLinkType.GetExternalResourceReferences()` and takes the
  project/model GUIDs (and region) from `GetReferenceInformation()` by key name. If it can't, the
  skip reason lists the keys it saw. Shared with Model Audit's linked-models option.
  (A first guess, nested links, was wrong and was taken out.)
- Next: with M unloaded in A, run Titleblocks Check only from linked models: M in the list
  and opens. If skipped, copy the "keys: ..." text here so the key names can be fixed.

### 2026-12-07: Titleblocks button, type map run on model A + wording
- Result: type map worked on model A (`22X34 Proposal TBLK : MBI` mapped). The second
  titleblock on A0.0 - COVER turned out to be a text-only titleblock someone made; left as is.
- Feedback: the windows didn't say the standard family gets loaded/updated first; it went
  straight to "replace titleblocks". Reworded (unverified): models question "Load or update
  <family> in which models?"; checklist "<family> is loaded or updated in every model. Also move
  sheets from these families to it"; confirm lists the steps (1 load/update, 2 move sheets,
  3 delete); button "Update the models". Log/report say "updated (was already in the model)" or
  "added (wasn't in the model)"; actions now read "already standard" / "moved".
- Next: run Check only once and read the windows and log for wording.

### 2026-12-07: Titleblocks button, first run on Cobie_Testing (8 models) + type map
- Result: standard `ANSI D_USACE` (types `Border`, `Cover`), scan, 7 families ticked, update,
  delete unused on. All 8 models: family loaded, synced, no errors. **Confirmed working:**
  reload with `IFamilyLoadOptions`, `ChangeTypeId` across families (F: 1 swap), deleting unused
  families (F, S, T), checked-in sync. Sheets with no titleblock and other families reported.
- Problem: model A, 14 sheets on `22X34 Proposal TBLK : MBI` were *no matching type*: the
  standard's types are named by role (`Border`, `Cover`), not size, so nothing matched by name.
  The family stayed in A (correct: still in use).
- Also seen: every model reports "loaded or updated" and syncs even with no swaps (E, M, P),
  because the reload always overwrites. Left as is for now.
- Fix (unverified): after ticking families, types with no same-name match are listed with
  their sheet counts; send them all to one standard type, one by one, or leave them.
  `tbplan.unmatched` / `type_map`, 3 new tests (17).
- Next: run again on model A, map `22X34 Proposal TBLK : MBI` -> `Border` one by one, then
  check A0.0 - COVER (it has two titleblocks: the Proposal one and `Project Name_Cover Sheet`)
  and that sheet values (number, name, drawn by) survived on the swapped sheets.

### 2026-12-07: Titleblocks button (D89)
- Change (unverified): new Model Setup > Families > **Titleblocks** button (`tbplan` pure, 14 unit
  tests; `titleblocks`, `tbrunner` Revit API). Not yet run in Revit. Things only Revit can confirm:
  - `IFamilyLoadOptions` subclass: out params set via `.Value` (IronPython) or returned as a
    tuple (pythonnet). If loading errors or never overwrites, note the engine and error text.
  - `doc.LoadFamily(path, opts)` vs `(path, opts, None)` fallback.
  - `Category.BuiltInCategory` check in `rfa_info` (falls back to id -2000280).
  - What survives `ChangeTypeId` to a *different* family: sheet values should stay (they live
    on the sheet); titleblock instance parameters (revision rows, key plan checkboxes) may not.
- Next, on COPIES of two models with sheets:
  - Model A: firm titleblock under its own name on most sheets, `Name 2` on a few, a PBK
    titleblock on one. Model B: `Name1` on some sheets, one sheet with no titleblock.
  - Scan, tick `Name 2`, `Name1` (pre-ticked), leave PBK unticked. Check only: every sheet in
    the CSV; PBK row says *not picked*; empty sheet says *no titleblock*. Nothing changed.
  - Run for real: copies swapped to the matching type; PBK untouched; sheet numbers, names,
    drawn by, revisions still right on swapped sheets. Undo after the run is one step.
  - Edit a type parameter in the model's copy of the standard, run with "Keep the model's
    values": it stays. Run with "Use the .rfa's values": it's reset.
  - Delete unused on: `Name 2` and `Name1` gone from the Project Browser; PBK still there.
  - Workshared: someone else owns a sheet's titleblock: that row is *checked out* with their
    name, the rest swap and sync.
  - A type with no match (e.g. `36x48`, standard has only `24x36`, `30x42`): *no matching type*.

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
- [x] Deploy to Folder (D94): button loads; New and Resume both start
  *2026-12-08*
- [ ] Deploy to Folder: SANDBOX into an empty file-server folder; preview shows `<folder>\<new name>.rvt` per model
  *Seen 2026-12-08: preview correct, but into a C: test folder, not the file server.*
- [ ] Deploy to Folder: each new file is a central (File > Save shows it's the central; Revit offers "create new local" when opened normally)
- [ ] Deploy to Folder: source models and their folder are unchanged afterwards
- [ ] Deploy to Folder: same-building links present, Overlay, pinned, relative path, on the preferred `Link_` worksets; no worksets left owned
  *Seen 2026-12-08: all 5 centrals saved with 4 same-building links each after Resume; type, pin, relative path and ownership not checked by eye yet.*
- [ ] Deploy to Folder: open a central from a second PC; links resolve
- [ ] Deploy to Folder: log says "Removed N existing Revit link(s) before saving the local central" (no "cloud save" wording)
- [ ] Deploy to Folder: a target file that already exists blocks the run (nothing overwritten)
- [ ] Deploy to Folder: a non-workshared source comes out workshared (Shared Levels and Grids + discipline workset)
- [x] Deploy to Folder: stop part way (or one model fails), then Resume: saved centrals aren't saved again; links are added
  *2026-12-08 (three models failed linking, Resume finished them)*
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
      *Seen 2026-12-03 (Cobie_Testing, 8 models, Revit 2025): all linked, `Link_*` worksets created.
      Overlay, placement and Resume duplicates not recorded.*
- [ ] Deploy: cloud copies retain only needed Link-prefixed worksets; empty unused legacy names
      (including hyphenated names) are removed; source files keep theirs; combined MP links use
      `Link_Mechanical`; populated Link worksets and unrelated worksets are retained
- [ ] Deploy: cross-building, unticked, missing, and outside-job links are absent from cloud copies
- [ ] Deploy: older-version workshared model uploads with user worksets closed; no closed-workset
      errors, worksets are preserved, and ownership is relinquished after sync
      *2026-12-03: new `Link_*` worksets stayed owned after sync; fix in, not yet retested.*
- [ ] Resume Job after a stopped run doesn't re-upload
- [ ] Multi-building: models go to the right building folder; only same-building links are added
- [ ] One-letter names: `..._2024_A` models are read; "One letter" gives `..._2025_A` cloud names
- [ ] SITE: Deploy recognizes `..._2025_SITE`; SITE stays full in one-letter naming
      *2026-12-08: Create Models part dropped (D95).*
- [ ] General: Deploy recognizes `..._2025_GEN` and `..._2025_G`; Deploy uses
      `Link_General` for GEN links and don't create `LINK_GEN`
- [ ] Fire Protection: Deploy reads both `..._2025_FP` and `..._2025_F` as FIRE
- [ ] ~~MP template: choose combined `_MP` or separate `_MECH` and `_PLUM` outputs; combined overlaps with separate MECH/PLUM are blocked~~
      *2026-12-08: dropped, Create Models retired (D95).*
- [ ] ~~ET template: choose combined `_ET` or separate `_ELECT` and `_TELE` outputs; combined overlaps with separate ELECT/TELE are blocked~~
      *2026-12-08: dropped, Create Models retired (D95).*
- [ ] Deploy: MP prompt offers combined, MECH only, PLUM only, or separate MECH + PLUM; ET prompt offers combined or separate ELECT + TELE
- [ ] Deploy: non-standard source files ending `-YEAR-A`, `-YEAR-MP`, `-YEAR-G`, or `-YEAR-ET` are accepted
- [ ] Deploy: literal project number `######` and project names with spaces produce correctly named local/cloud models
- [ ] Multi-building: one model ticked for two buildings uploads twice; each copy links its own building
- [ ] pyRevit `TemplateListItem` pre-ticking works in the building picker
- [ ] Deploy model picker: unticked models aren't uploaded; links to them are removed from cloud copies
- [ ] ~~Create Models: template → workshared central with the right worksets (default workset = discipline); no worksets remain checked out after creation~~
      *2026-12-08: dropped, Create Models retired (D95).*
- [ ] ~~Create Models: enabling worksharing after the first save, then saving as central, works~~
      *2026-12-08: dropped, Create Models retired (D95).*
- [ ] Link Models: preferred link worksets are created except the host's discipline, and links use the matching preferred workset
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
      *Seen 2026-12-03 (Revit 2025): elevation and schedule templates copied into all 8 SANDBOX models.
      Filters and duplicates not recorded.*
- [ ] View Templates: Replace switches every view (and view type default) to the new template, deletes the old
      one, and the name stays the same; a view checked out by someone else makes only that template fail
- [ ] View Templates: the duplicate-names handler works in IronPython (and pythonnet, if CPython is used)
- [ ] View Templates: cloud/workshared models sync and relinquish; other-version models are skipped
- [ ] Linked Model Worksets: creates the preferred nine named worksets except the host discipline; moves all recognized link instances except same-discipline links; host ending `_G` is recognized as GEN with or without a year; unknown host name offers discipline selection; `STRUC` maps to Structural; unrecognized links stay put; created worksets and moved links sync/save, ownership is relinquished, and the active model remains open
- [ ] The Model Setup tab and button load (IronPython); the icon shows on the light and dark ribbon
- [ ] COBie Data: button loads on the Parameters panel (IronPython); the crosswalk CSV reads (UTF-8 with BOM) and
      the approved-code count and problems show in the output
- [ ] COBie Data: Check only on one ARCH model reports rooms with a SEPS code in `Room Code`; nothing is saved;
      both CSVs land in Downloads and open in Excel
- [ ] COBie Data: Check only on one MECH model reads JSN from the instance or else the type; one type edit per type;
      a type with two JSNs is listed as a conflict
- [ ] COBie Data: Write sets only text parameters; a different existing value is kept (Keep) or replaced (Replace);
      an element checked out by another user is skipped and listed; the model syncs and relinquishes
- [ ] COBie Data: `ElementId` from text works on Revit 2023 (int) and 2024+ (Int64)
- [ ] COBie Data room lookup (with `COBIE_ROOM_LOOKUP = True` on a test copy): the MEP model's arch link loads when the
      runner opens it (all worksets open); room boundaries come back from the link; equipment inside rooms matches
      `inside`; ceiling-hosted and wall-mounted families match `extended` (listed to check); a device in a wall
      centre between two rooms is listed as between two rooms; note which extension distances were needed
- [ ] Parameter Groups: lists bound shared parameters from the active model without a setup file; Check only reports current and destination groups; Move changes only selected groups, retaining categories, instance/type, and values, then saves/syncs and relinquishes
- [ ] Standards Audit still works after its model picking moved to `modelaudit/picker.py`
- [ ] The shared parameter file lists every parameter (Revit's UTF-16 file); Revit's own shared parameter file setting is put back afterwards
- [ ] Category list: the usual categories are there; annotation ones are marked
- [ ] Group list: names read right; "Other" works; the parameter lands in the chosen group
- [x] Open model: new parameters are added with the right categories and instance/type; changes are synced/saved and relinquished (other pending document changes are included)
      *2026-11-16: 14 parameters added to Project1; after the save fix, run confirmed working.*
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
      Seen 2026-12-09: button loads and runs; save/load not tried yet
- [ ] Batch Export: PDF per sheet from a model that's NOT the active document (background export) is named by
      the pattern; combined PDF works; paper size follows the sheet
      Seen 2026-12-09: combined PDF from models that weren't open, page counts right, paper size
      follows the sheet; one PDF per sheet not tried yet
- [ ] Batch Export: PDF export setup (2026-12-09): the picker lists the open model's setups from Revit's
      Export PDF dialog; a named setup's paper/quality/colour show in the PDF; file names still follow
      the pattern; a model without that setup is listed as failed for PDF only
- [ ] Batch Export: DWG with a named export setup and with the default; one file per sheet, views merged
      Seen 2026-12-09: default setup, one file per sheet, no view files (merged); named setup not tried
- [ ] Batch Export: IFC (inside a rolled-back transaction) and NWC (exporter installed) from a detached model
      Seen 2026-12-09: IFC from models that weren't open, and from the open one; NWC without the
      exporter is reported; NWC with it not tried
- [ ] Batch Export: a model without the sheet set is reported, the rest carry on; cloud models from a job file work
      Seen 2026-12-09: a failed format (NWC) is reported and the rest carry on; missing set not tried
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
