# Tasks

Tag: `[work]` needs Revit or the office · `[home]` planning/building · `[you]` a decision only you can make.
Move items to Done with the date. Big decisions go in DECISIONS.md.

## Now
- [ ] [work] Clone the repo and add it as a pyRevit custom extension folder (the tab is now Firm Tools Beta, D99)
- [ ] [work] Set `HUB_ID` in `FirmToolsBeta.extension/lib/formadeploy/config.py`
- [x] 2026-12-08 · SANDBOX test run: Deploy has been run and works at the office (Dalton); results weren't logged as they went
- [ ] [work] Deploy: go through the 41 unticked Forma Deploy open checks in TESTING.md and tick the ones already seen, so the log matches reality

- [ ] [work] Model Audit: pull, reload pyRevit, run Standards Audit on the Template Review folder; work through the Model Audit checks in TESTING.md
- [ ] [work] Shared Parameters: on a copy of a model, make a setup and add it to the open model; then "Check only" on a folder; work through its TESTING.md checks

- [ ] [work] Titleblocks (D89): on copies of two models, work through the 2026-12-07 checks in TESTING.md
- [x] 2026-12-09 · Titleblocks: its own icon (Tabler layout-board, D99)
- [x] 2026-12-08 · Deploy to Folder button (D94): `folderplan.py` (pure, 12 tests), `folderdeploy.py`, `folderrunner.py`, button on the Forma Deploy tab; HOWTO section
- [ ] [work] Deploy to Folder: run SANDBOX into a test folder on the file server; work through its open checks in TESTING.md
- [x] 2026-12-08 · Create Models into a file-server folder: dropped, Create Models retired (D95); Deploy to Folder covers it
- [x] 2026-12-08 · Deploy to Folder: Resume finished the test job, 5 of 5 *linked* (transmitted-flag fix works)
- [ ] [you] Combined ET links go on `LINK_ET` in Deploy Models and Deploy to Folder. Use Link_Electrical (like MP → Link_Mechanical)?
- [x] 2026-12-09 · Deploy to Folder: its own icon (Tabler folder-up, D99)
- [ ] [home] Deploy to Folder: guide in `guides/` once it has passed a run

## Revit 2026 readiness (REVIT-VERSIONS.md, started 2026-12-16)
- [x] 2026-12-16 · REVIT-VERSIONS.md: 2025 → 2026 API crosswalk, checked against the code
- [x] 2026-12-16 · `tools/check_revit_api.py` + `tests/test_check_revit_api.py`: unit tests fail on removed/renamed Revit API; existing 2023 fallbacks marked `# api-ok`
- [ ] [work] Confirm the installed pyRevit supports Revit 2026; load Firm Tools Beta in 2026
- [ ] [work] Revit 2026 smoke run: Links and Coordinates, Warnings (ElementId from a number), Project Info, COBie Data
- [ ] [home] COBie setup files / BIMLink mappings: anything keyed on "OmniClass Number" / "OmniClass Title"? (2026 shows "Classification Number" / "Classification Title")
- [ ] [home] Model Audit: decide whether parameter-name columns should map OmniClass ↔ Classification names so a 2025 and 2026 model compare cleanly

## View Templates: add view filters (D105, started 2026-12-14)
- [x] 2026-12-14 · Second job on the View Templates button: pick filters from a file or open model,
  copy into models, put on templates by name or all, graphics from a source template;
  `vfplan` (pure, 11 tests), `viewfilters`, `vfrunner`; HOWTO section
- [ ] [work] Reload pyRevit; work through the 2026-12-14 View filters checks in TESTING.md (Check only first)
- [x] 2026-12-15 · Guides: View Templates split in two (Dalton): `guides/view-templates/` (Copy View
  Templates, revision 2: job choice, linked targets D106) and `guides/view-filters/` (Add View Filters,
  revision 1 from the 2026-12-14 runs). `doc_name` front matter names the Word files when one button
  has several guides; old `View Templates - Guide.docx` moved to `guides/build/_old/`
- [ ] [you] Should a same-name filter with different rules ever be updated to the source's rules? (now: never, D105)
- [x] 2026-12-14 · Open (and Unload) for linked targets in both View Templates jobs (D106)
- [ ] [home] Same `runner.unload_links_to` / `reload_links` in Shared Parameters (`runner.py`), Parameter
  Groups (`grouprunner`), Titleblocks (`tbrunner`) and COBie Data (`cobierunner`, lab) once D106 passes:
  they still skip local models loaded as links. Project Info has its own unload/restore; Review tools
  only read, so linked copies are fine there

## Model Review: all-in-one Review button (lab, D102; started 2026-12-11)
- [x] 2026-12-11 · `FirmToolsLab.extension`: Model Review button runs Standards Audit, Links and
  Coordinates and Warnings with each model opened once; `reviewall/` (`plan`, `summary` pure, 8 tests; `runner`)
- [ ] [work] Reload pyRevit: Firm Tools Lab tab shows (if not, add the repo folder's lab extension path in pyRevit)
- [ ] [work] Run it on the open model, then a folder of 3+ models; work through its TESTING.md checks
- [ ] [work] Time it against the three buttons run one after another on the same models
- [ ] [you] Add Batch Export as an optional fourth check? (needs every workset open, so models open slower)
- [ ] [home] Once it passes: move into the Review panel (large button?) per README "When a lab tool passes"

## Combine coworkers' tools into MBI Tools (started 2026-12-10)
Goal (Dalton): Firm Tools Beta, the firm's existing MBI Tools extension and a coworker's tools become one
pyRevit extension, kept in this repo (renamed on GitHub to `MBI-daltonwebb/MBI-Tools`). Changes D97/D99/D100
(those keep MBI naming out of the beta and leave About / Update behind): add a D-entry once the layout is settled.
- [ ] [you] Get a copy of the MBI Tools extension; put it in `incoming/mbi-tools/` (not on the pyRevit path)
- [ ] [you] Coworker's repo: get read access (collaborator on GitHub) or a zip; pick: copy files only, or bring in its git history
- [ ] [you] Cutover date with the coworker: after it, their changes go in this repo, not theirs
- [ ] [home] Inventory both: buttons, bundle types (pushbutton/.cs/.dll invoke/.dyn content), libs, IronPython vs CPython, Revit versions, clashing names
- [ ] [you] Combined layout: panels and which duplicate tools win (D-entry)
- [x] 2026-12-10 · Icons: tiles in panel color (D101), `tools/make_tiles.py`; applied to the repo and the AppData test copy
- [ ] [work] Draft combined layout in the AppData test copy, check in Revit after a restart (Reload keeps old panel order):
  MBI panels first, condensed from 9 to 4 with stacked buttons and MBI's names on one line:
  Help (Update Tools, Request Form) · Family (Family Export, Interior Data Sheets) · Room (Center Room Tags,
  Renumber Rooms) · Annotation (Toggle Grid/Level Bubbles, Set View Annotation Crop | Text Note Alignment,
  Text Note Case Converter, Set Filled Region Line Style); then Beta, Deploy, Setup (+ Project Setup), Review.
  Empty old panel folders (Datum, Drafting, Renumber, Sheets, Text, Views) deleted 2026-12-10
- [x] 2026-12-11 · Test copy has no `lib/mbi_logger.py`: do-nothing stand-in added to the test copy and the repo `lib/` (real logger still to port)
- [ ] [you] MBI icons: keep MBI blue or give their panels tile colors too
- [ ] [home] Port buttons into the panel layout, logic into `lib/` packages, per CLAUDE.md rules; HOWTO, icons, tests
- [ ] [work] Every button opens in Revit 2023 and the firm's newer versions; log in TESTING.md
- [x] 2026-12-10 · Inventory of MBI Tools (Yuriy Chernets, v0.1 beta, from Dalton's %APPDATA%\pyRevit\Extensions copy):
  13 pushbuttons in 10 panels (Help, Setup, Sheets, Family, Room, Renumber, Datum, Drafting, Views, Text), all pyRevit
  Python + WPF xaml, no DLLs/C#/Dynamo; `script.py` names (not `.py.py`, cf. D18); every button calls `lib/mbi_logger.py`
  (usage row per click to an Azure append blob, local queue in %LOCALAPPDATA%\MBI_Tools_Logger); Update Tools is a placeholder
- [ ] [you] Logger: the Azure SAS token is hard-coded in `mbi_logger.py`. Before it enters this repo, move it out of source
  (installer-set env var `MBI_LOGGER_BLOB_SAS_TOKEN` or a config file the installer drops); ask Yuriy/IT whether to rotate it
- [ ] [home] Logger: finds the caller by 'MBI Tools.tab' + 'script.py' in the path; make it work for the merged tab and
  `script.py.py`, then add it to every Firm Tools Beta button
- [ ] [work] D18 recheck: MBI Tools' `script.py` buttons load at work, so `script.py.py` may not be needed
- [ ] [you] Release plan (discussed 2026-12-10): repo = final home; shipped as an installer through Intune Company
  Portal. Decide: release cadence + hotfix rule, pilot group before everyone, who builds/uploads the Intune package (IT?),
  install location and how the extension path gets into each user's pyRevit config. Replaces D99/D100's shared-folder publish: D-entry

## Next
- [x] 2026-11-30 · SP File Editor: `spwrite.py` — serialize back to Revit .txt (UTF-16 LE + BOM); 20 passing tests
- [x] 2026-11-30 · SP File Editor: `spcompare.py` — diff two parsed files by GUID, fall back to name
- [x] 2026-11-30 · SP File Editor: `window.xaml` — four-tab WPF layout (Library, Validate, Compare, Model)
- [x] 2026-11-30 · SP File Editor: Library, Validate, Compare, Model tabs + property editor in `script.py.py`
- [x] 2026-11-30 · SP File Editor: `spaudit.py` (Revit API) — compare library vs. open model shared parameters
- [x] 2026-11-30 · SP File Editor: button in `Model Setup.tab/Parameters.panel/SP File Editor.pushbutton/` (D63)
- [ ] [work] SP File Editor: test in Revit — open the firm shared parameter file, validate, compare two files, run Model audit tab; work through its TESTING.md save checks on a COPY first
- [x] 2026-11-30 · SP File Editor: saves no longer change untracked columns, write broken rows, or write files Revit can't load; `.bak` before the first overwrite; asks before closing unsaved
- [x] 2026-11-30 · SP File Editor second review (D65, D66): saves give back exactly what was read; checked temp-file save; dated backups (10); warns if the file changed on disk; data type locked for existing parameters and picked from a list; names Revit refuses blocked; duplicate names asked; read-only list; Compare checks every column, duplicates, unsaved edits, Compare with Backup; Validate shows exactly what blocks saving
- [x] 2026-11-30 · SP File Editor: Rename group (button or double-click; same group ID, parameters follow)
- [x] 2026-12-02 · SP File Editor: selectively recover shared parameter definitions from the active model into an Imported from Model group; additive by GUID
- [ ] [work] SP File Editor: test From Model recovery on a copy of a project; Save As and confirm GUIDs/types in Revit's shared parameter editor
- [x] 2026-12-01 · Project Info button: see and set Project Information across the host and all linked models (D67); `piplan.py` + 21 tests
- [ ] [work] Project Info: test on a copy of a project with loaded links; work through its TESTING.md checks
- [ ] [work] Project Info: test the optional missing shared-parameter addition on a copy of a project
- [ ] [home] Project Info: its own icon (uses the Parameter Groups icon for now)
- [ ] [home] Project Info: fill values from the job file / ERP instead of picking them (backlog "Project info filler")
- [ ] [home] SP File Editor: group counts not shown, Validate row → select parameter, Model tab never checks data types
- [ ] [you] Shared Parameters: keep one firm setup `.json` next to the shared parameter file? (Where?)
- [ ] [home] Shared Parameters: "values can vary by group instance" option, if it's needed
- [x] 2026-12-03 · Shared Parameters into families: done by Family Batch (D81)
- [ ] [work] Upgrade Files: try it on the templates and seed models folders in a newer Revit; work through its TESTING.md checks
- [ ] [home] Model Audit: fix whatever the first run turns up
- [ ] [work] Model Audit: try "Forma folder link" once the APS app exists
- [ ] [home] Fix whatever the SANDBOX run turns up
- [x] 2026-12-04 · Blocked models: flag and skip, the rest deploy, Resume picks them up (D86)
- [x] 2026-12-16 · Build D86: `manifest.build_models` splits per-model blocks from whole-run stops; *blocked*
  status in the job; discipline picker in the Deploy preview for names that don't parse; Resume Job
  re-checks blocked models (asks for a renamed file), uploads, links both ways; tests; HOWTO step 8
- [ ] [work] D86: deploy a set with one badly named model; deploy the rest; rename it; Resume Job
- [ ] [you] Multi-building job with a model that has no building: stop the run (current) or just warn?
- [ ] [you] Replace the popup chain with one Deploy window? (Decide after using the popups)
- [x] 2026-12-08 · Create Models multi-building: dropped, Create Models retired (D95)
- [ ] [work] Ask IT/ACC admin about an APS app (needed for the "folder path" option)
- [ ] [home] Design Automation for Revit: APS documents `SaveAsCloudModel` (workshared) since Revit 2022; the hands-on spike is in ProjectStartup/TASKS.md

- [x] 2026-12-11 · CATALOG.md (D103): recipes, quick lookup, gaps (hand-written) + buttons, modules,
  who-uses-what, repeated code, every public function (`tools/make_catalog.py`); `tests/test_catalog.py`
- [ ] [you] Catalog gaps: move cross-tool code into one common lib, or just tidy in place? CATALOG.md
  "Gaps and overlaps" lists what would move (write loop, HTML report helpers, picker/ui, copied helpers)
- [x] 2026-12-14 · Setup runners tidied (D104): `modelsetup.runner` helpers public (`version_problem`,
  `open_target`, `linked_document_problem`); linked-model message no longer says "run Shared Parameters";
  View Templates and Titleblocks log failed closes; COBie Data uses the shared linked check; Parameter
  Groups uses `runner`'s status words; dead `IsLinked` checks removed
- [ ] [work] D104: run View Templates, Titleblocks, Parameter Groups and Shared Parameters
  once each (Check only is enough) on a folder of 2 models; work through the D104 checks in TESTING.md
- [ ] [home] Catalog gap 1: `change_models(...)` shared write loop for Shared Parameters, View Templates,
  Titleblocks, COBie Data and Parameter Groups (hooks: skip check, changed test, skip rows, extra
  tables). Project Info stays its own. After the D104 checks pass
- [ ] [home] Catalog gap 2: one `htmlreport` module (escape, tables, filters, page style) for
  warnreport, linkreport, upgradereport, translatereport
- [ ] [home] Catalog gap 4: Deploy to Folder's UI steps 1 to 3 into a shared module with Deploy Models (D94)

- [x] 2026-12-07 · Translation Copy button (D90): `translateplan.py` (pure, 19 tests),
  `translator.py`, button on the Forma Deploy tab; HOWTO section
- [x] 2026-12-07 · Translation Copy: first run, Cobie_Testing I set -> Korean folder, 8 copied and relinked
- [ ] [work] Translation Copy (D91): F-16 Beddown Tandil run from TMM-G; review the link report
- [ ] [work] Translation Copy: check the Korean I copy (links, placement, overrides, sheet export
  vs original); a fresh run to confirm unloaded links in the original stay unloaded
- [x] 2026-12-09 · Translation Copy: its own icon (Tabler language, D99)
- [ ] [home] Translation Copy: fix whatever the first run turns up
- [x] 2026-12-10 · Translation Copy: HOWTO says up front that a cleanup pass follows Step 2, with an "After Step 2: your cleanup" checklist by report section
- [ ] [home] Translation Copy: add the same cleanup checklist as the last step of its guide when the guide is written (GUIDES.PLAN.md)

## Tool guides (GUIDES.PLAN.md, proposed 2026-12-07)
Reorganize first, then guides. Word (firm template) + OneNote, built from `guides/` in the repo.
- [x] 2026-12-08 · Ribbon mockup: `mockups/ribbon/` (own pyRevit extension folder; buttons only show an
  alert). Mockup A = one tab, three panels with large + stacked buttons; Mockup B = one panel, three
  drop-downs. Tabler outline icons colored by group, light + dark. Rebuild: `mockups/build_mock.py`
- [ ] [work] Ribbon mockup: add `mockups\ribbon` in pyRevit Custom Extension Directories, reload, compare
  A and B and the icons at ribbon size (large and stacked 16 px)
- [x] 2026-12-09 · Reorganization layout (Dalton, D97): Mockup A (one tab, panels Deploy / Setup /
  Review, large + stacked buttons, Tabler icons by panel) for the test period; Mockup B (three
  drop-downs) when the tools move into MBI Tools. Mockup rebuilt for the current 22 buttons
  (Create Models gone per D95; Deploy to Folder, COBie Data added). Old mockup in `mockups/_to_delete/`
- [x] 2026-12-09 · Panel name (Dalton): "Deploy", not "Forma" (it also holds Deploy to Folder); D97 amended, mockup rebuilt
- [x] 2026-12-09 · Reorganization (Dalton, D99): one extension with one lib, `FirmToolsBeta.extension`,
  tab "Firm Tools Beta"; testers get a shared copy (robocopy, README.md "Tester copy")
- [x] 2026-12-09 · Reorganization built: 22 buttons moved into Deploy / Setup / Review (Mockup A
  layout), Tabler icons from the mockup on every button (the 7 borrowed icons are gone), short
  one-line labels on stacked buttons, libs merged, path hacks removed, tests and tools repointed
  (468 of 472 pass on Linux; the 4 are Upgrade Files tests with `C:\` paths), HOWTO reordered by
  panel, CLAUDE.md/README/docs updated. Old folders in `_to_delete/` (git-ignored)
- [ ] [home] Project Info / Shared Parameters / COBie Data: check the shared parameter file with
  `spfile` + `spwrite.problems()` before Revit opens it, and name the bad parameters instead of
  Revit's "Error in readParamDatabase" (2026-12-10, BKR file: 148 Family Type params with no category)
- [x] 2026-12-10 · BKR playground file: saved by the first SP File Editor (`4749b9a`, fixed in `520328a`);
  repaired from the standard `Shared Parameters - BKR.txt` (TESTING 2026-12-10)
- [ ] [work] SP File Editor: open a COPY of the standard BKR file in Revit, save with no edits, Compare
  with the original (no differences, 148 Family Type categories and 5 locks kept); delete any other
  files saved with the Nov 30 version
- [ ] [work] Reorganization: in pyRevit remove the old extension folder entries if any and the
  `mockups\ribbon` entry, reload; every button opens; log in TESTING.md (2026-12-09 open checks)
- [ ] [you] Delete `_to_delete/` (old FormaDeploy/ModelAudit/ModelSetup shells) and `.claude/worktrees/` by hand
- [ ] [you] Tester copy: pick the shared folder (short path: deep OneDrive/SharePoint paths drop buttons, 2026-12-10) and who tests first
- [x] 2026-12-10 · About / Update button (Beta panel, far left; first tried in the Review slide-out), `startup.py`, `tools/publish_beta.py`,
  `lib/firmtools` (10 tests) (D100)
- [ ] [work] About / Update: checks in TESTING.md 2026-12-10; first real publish with `tools/publish_beta.py`
- [x] 2026-12-10 · Guides: rebuilt; "Where it is" reads Firm Tools Beta > panel (under Scope)
- [ ] [home] After the reorganization: catch up TESTING.md's open checks (144 open on 2026-12-07) from
  past test chats in this project and what Dalton confirms; one dated entry per result, ticks with it
- [x] 2026-12-07 · Guides: firm template added (`guides/_template/KB Article or SOP_V2.docx`)
- [x] 2026-12-10 · Guides (Dalton): OneNote = Tool Guides page in TECH REVIEWS (WIP), one subpage per guide
- [x] 2026-12-07 · Guides framework: `guides/` (README, `_template/` guide + shot list,
  `common/setup.md`, `common/picking-models.md`), `tools/build_guides.py` (Word + OneNote HTML,
  `--check`, `--new`; "Where it is" read from the button folder), `tests/test_build_guides.py` (7 tests),
  `guides/build/` git-ignored. Builds with plain Word styles until the template is added
- [x] 2026-12-07 · Guides: Word build fills the KB template (header band name + Created/Revised,
  its sections, headings, bullets, numbered steps, shaded-header tables, rule lines, closing line);
  guide template reorganized into the KB sections (Summary, Overview, Content / Details, Related,
  Definitions & Acronyms, Revision History, Lessons Learned)
- [x] 2026-12-10 · Guides: KB template replaced by the firm `MBI Procedure Template.docx` (no header label question)
- [ ] [work] Guides: open `guides/build/Deploy Models - Guide.docx` in Word and check it looks like the
  template (checked so far only in LibreOffice)
- [x] 2026-12-07 · Guides: Deploy Models guide written from the code (15 steps, problems table from
  runner/script messages); built to `guides/build/Deploy Models - Guide.docx` (6 pages)
- [x] 2026-12-07 · Guides (Dalton): status goes in the Revision History table, no status line; popups
  show "(Insert image here: ...)" until a screenshot is in `img/`
- [ ] [home] HOWTO Deploy / Troubleshooting say "needs attention"; the result table actually shows
  **failed** with "Uploaded, but ..." in the Note (runner.py). Fix HOWTO wording
- [ ] [work] Guides: Deploy Models screenshots (names in guide.md image lines) during its TESTING.md run in Revit
- [x] 2026-12-07 · Guides: Deploy Models on OneNote (Digital Practice WIP Notebook > TECH REVIEWS (WIP)
  > Automation Ideas > Deploy Models): Claude in Chrome (your sign-in), guide HTML copied to the clipboard
  and pasted; headings, lists, tables kept. Built-in browser isn't signed in to MBI
- [x] 2026-12-07 · Guides (Dalton): OneNote paste test: the Claude Docs version
  (claude.ai/artifact/Bj3XVi8yBi8NNGpWmySnjA) pastes into OneNote better than the built HTML; the Word
  build is good. VS Code markdown preview pastes in gray (carries the theme's text color)
- [x] 2026-12-07 · Guides: Deploy Models marked tested (Revit 2025, Cobie_Testing 8 models, 2026-12-03);
  the "not yet tested" note came from reading TESTING.md's open checks instead of its run entries
- [x] 2026-12-07 · Guides (Dalton): don't write "at work" in guides or notes (personal-account work is
  still work); untested = "not yet tested in Revit"
- [x] 2026-12-07 · Guides: HTML build keeps each run of steps in one list (OneNote ignores `<ol start>`);
  screenshot notes and sub-bullets go inside the step before them
- [x] 2026-12-07 · Guides (Dalton): OneNote = TECH REVIEWS (WIP) section in the Standards Development
  notebook; trying Claude through OneNote on the web first
- [ ] [work] Guides: take the pilot's screenshots during its TESTING.md run
- [x] 2026-12-10 · Guides: builder fills the MBI Procedure template (cover: Document Status, Revision
  History, Review and Approval; 1 Purpose, 2 Scope, 3 Definitions, 4 Procedure Steps with box-and-wire
  diagram + step chart + 4.3-4.5, 5 Supporting Documents, END line); guide_template.md in that shape;
  10 build tests
- [x] 2026-12-10 · Guides: 22 written (every button but COBie Data, per Dalton), from HOWTO, the button
  scripts' prompts and TESTING run entries (status in each Revision History row); all built to Word
- [ ] [home] Guides: paste the 22 into OneNote under Tool Guides (Claude in Chrome wasn't connected
  2026-12-10)
- [ ] [you] Guides cover page: Document Number, Classification Code, Reviewer and Approver are left as
  the template's placeholders; Accountable Department set to FGS Digital Delivery; header's
  "Design-Build" kept as in the template. Change any?
- [ ] [work] Guides: open a few of the Word files in Word (checked so far in LibreOffice only)
- [ ] [home] Guides: COBie Data guide once the COBie tool settles
- [x] 2026-12-11 · Revit Custom Tools FigJam board (figma.com/board/FVWv7ySd82rG4kdihnV9Ay): one card per
  Firm Tools Beta button by panel, with status (tested in Revit / in testing / not tested yet / in
  development, from TESTING.md), plus an "Add your tools" zone with a blank card and three lanes for coworkers
- [ ] [home] FigJam board: update a card's status when a tool's TESTING.md entry changes it
- [x] 2026-12-11 · FigJam board: each card says what the tool works on (open model, linked models,
  folder, Forma, job file...) and what it changes; pill colors match their status. Dalton's statuses
  recorded in TESTING.md (2026-12-11, not itemized); 9 guides' revision rows updated to match
- [ ] [you] Guides: add the same "Works on / Changes" lines to each guide's Scope?
- [ ] [home] Guides: once COBie Data has a guide, make `--check` a unit test; CLAUDE.md rule to update
  a guide with its button
- [ ] [home] `test_formadeploy.UpgradeTests` (4 tests) error on Linux with "The structure root must
  contain every source file": check they pass on Windows; make the paths OS-neutral if not

## New tools (picked 2026-12-02)
Order not set yet. Skipped: Excel round-trip and project-wide find/replace (Ideate covers them).
- [x] 2026-12-02 · Links and Coordinates button on the Model Audit tab (D77): `linkcheck.py` (pure, 21 tests),
  `linkcollect.py`, `linkrunner.py`; CSVs + pyRevit window. Replaces the backlog "link health across a folder"
  and "coordinate drift".
- [ ] [work] Links and Coordinates: run it on the open model, then on a project's models (folder or job file);
  work through its TESTING.md checks, especially the closed-worksets one and the coordinate numbers
- [ ] [home] Links and Coordinates: its own icon (uses Link Health's for now)
- [ ] [home] Links and Coordinates: findings into the dashboard / Power BI, if the CSVs aren't enough
- [x] 2026-12-03 · Links and Coordinates answers: Overlay is typical (Attachment stays a Check); coordinates that
  differ from the reference are Problems (D78); stays on the Model Audit tab for now
- [x] 2026-12-04 · Link Health retired; its cloud worksharing check is now a Links and Coordinates
  finding, open model only (D85). HOWTO, README, PLAN updated
- [x] 2026-12-04 · Deleted `FormaDeploy.extension/.../Link Health.pushbutton/`
- [ ] [home] `report.worksharing_line`/`link_rows` and the "Link Health" icon in
  `tools/make_icons.py` are now unused (Links and Coordinates and Warnings borrow that icon: give them their own)
- [x] 2026-12-04 · Links and Coordinates pins unpinned links in the open model (asks first) and
  reports every unpinned link and what was done (D87): `linkpin.py`, `link_pinning.csv`, Pinning section
- [ ] [work] D87: on a copy of a model with an unpinned link, run Links and Coordinates on the open
  model, answer Yes; work through its TESTING.md checks
- [ ] [you] D87: also pin links across a folder / Forma models (open, pin, sync like Model Setup)?
- [ ] [work] D85: Links and Coordinates on an open cloud model shows no Cloud worksharing problem; on a
  folder of Forma models it says nothing about worksharing (Not checked)
- [x] 2026-12-03 · Warnings button on the Model Audit tab (D79): `warncheck.py` (pure, tested), `warncollect.py`,
  `warnrunner.py`; per type / per model / every warning CSVs; open model: Select links + select-and-zoom
- [x] 2026-12-03 · Warnings HTML report: `warnreport.py`; summary and detailed tables in `warnings.html`,
  opened automatically with the run folder CSVs; filter every warning by model and warning type
- [x] 2026-12-03 · Links and Coordinates HTML report: `linkreport.py`; coordinates, findings,
  links/placements, failures and model/level filters in `links_and_coordinates.html`, opened after the run
- [x] 2026-12-03 · Warnings Revit picker: warning type first, then a multi-select list of every
  instance for that type with category/name and Element ID
- [ ] [work] Warnings: test on the open model and a folder; work through its TESTING.md checks
- [ ] [home] Warnings: careful fixes for safe types (room separation lines over walls, duplicate instances),
  each one previewed; add names for any common types the first runs show without one
- [ ] [home] Warnings: own icon (uses Link Health's for now)
- [x] 2026-12-03 · Batch Export step 1 on the Model Audit tab, Export panel (D82): `exportplan.py` (pure, tested),
  `exporter.py`, `exportrunner.py`; PDF/DWG per sheet, IFC/NWC per model; settings .json
- [ ] [work] Batch Export: try PDF and DWG on two models, then IFC/NWC; work through its TESTING.md checks
- [x] 2026-12-09 · Final tab/panel layout for every tool: D97
- [x] 2026-12-03 · Batch Export step 2, overnight jobs (D83): `exportjob.py` (pure, tested), `exportjobrun.py`,
  `exportschedule.py`; "Schedule it" and "Scheduled exports" in the button; `pyrevit run` + Task Scheduler
- [ ] [work] Batch Export overnight: schedule a 2-model PDF job, "Run it now", check last_run_cli.txt and
  last_run_log.txt; then a real night run with the PC locked; work through its TESTING.md checks
- [ ] [home] Batch Export overnight: if `pyrevit run` needs a model, pass the first model (or a blank one) and
  let the launcher skip it
- [ ] [home] Batch Export overnight: email or Teams note when a run finishes (needs IT for mail/webhook)
- [ ] [you] Batch Export: a second run into the same folder overwrites `batch_export_report.csv`.
      Date-stamp the report name, or keep one report? (2026-12-09)
- [ ] [you] Batch Export: DWG export leaves a `.pcp` per sheet (Revit's plot settings). Delete them
      after export, or keep? The raster images beside the DWGs are needed and stay. (2026-12-09)
- [ ] [home] Batch Export: own icon (uses Build Dashboard's for now)
- [x] 2026-12-03 · Family Batch button on Model Setup's Families panel (D81): `famplan.py` (pure, tested),
  `famedit.py`, `famrunner.py`; rules .json; Check only; output folder or overwrite with backup
- [ ] [work] Family Batch: Check only, then changes, on a COPY of a family folder; work through its TESTING.md checks
- [x] 2026-12-11 · Family Batch: Set values, and a value for added shared parameters (TESTING.md 2026-12-11)
- [ ] [you] Family Batch: different values per type (e.g. from a CSV of family/type/parameter/value)?
- [ ] [home] Family Batch: change a parameter's Properties group; set values on types; own icon
- [x] 2026-12-03 · View Templates button on Model Setup's Views panel (D80): `vtplan.py` (pure, tested),
  `viewtemplates.py`, `vtrunner.py`
- [ ] [work] View Templates: Check only, then Copy on a copy of a project; work through its TESTING.md checks
- [ ] [home] View Templates: own icon (uses Project Info's for now)

- [x] 2026-12-08 · Upgrade QA Compare (picked 2026-12-04): before/after a Revit upgrade, compare the
  Standards Audit runs and the shared coordinates of each model and flag what changed; reuses
  Upgrade Files, Standards Audit and Links and Coordinates. Design first (DECISIONS entry)
- [x] 2026-12-07 · Upgrade QA Compare scope (Dalton): use the Standards Audit system, switched to
  instances: dimensions, tags and family instances, broken down by category and type, with
  coordinates
- [x] 2026-12-07 · Upgrade QA Compare answers (Dalton): compare any two separate audit runs; "moved"
  is much tighter than Links and Coordinates (nothing should move); model families only; dimension
  values use the same tolerance
- [x] 2026-12-07 · Upgrade QA Compare design (D92): all six extra checks kept, plus links and shared
  coordinates, all in one audit pass; rooms/areas are Check (new room calculation)
- [x] 2026-12-08 · Built D92: Upgrade QA button; `upgradeqa`/`upgradereport` (pure, tested),
  `upgradecollect`, `upgraderunner`; HOWTO, Model Audit README/HOWTO, CLAUDE.md
- [ ] [home] Upgrade QA: its own icon (uses Build Dashboard's for now)
- [x] 2026-12-09 · Upgrade QA rolled out to teams for feedback (D92); known limit: every linked
  model must be loaded in both runs
- [ ] [you] Upgrade QA: collect team feedback; log what comes back in TESTING.md
- [ ] [home] Upgrade QA, if feedback asks: list unloaded links in the audit table so a bad run shows
  before the compare
- [ ] [work] D92: audit a model set in 2023, upgrade with Upgrade Files, audit again, Compare; time a
  run with all worksets open on the largest model

## Backlog: script ideas
- COBie Readiness Audit: OmniClass/SEPS fill rates per category across a project's models, HTML
  report. Tabled 2026-12-04 until the COBie parameters are worked out (see COBie/)
- Create building folders automatically (built and removed, see D24/D25); revisit with the Clarity trigger
- Standard worksets setup; move links/grids/levels onto them
- Project info filler from the job file
- Grids/levels copy-monitor from ARCH into consultant models
- Model health dashboard (warnings, size, CAD imports, in-place families) → Power BI
- Local cloud cache cleaner
- Relink after a model is moved or renamed in Forma (by GUID via APS)
- Archive back to local for closeout

## Done
- 2026-12-08 · Create Models retired; new projects start from seed `.rvt` models through Deploy / Deploy to Folder (D95)
- 2026-11-23 · Upgrade Files: add Revit family templates (`.rft`) as a selectable input type
- 2026-11-23 · Upgrade Files: process one family folder at a time while recreating its path from a selected structure root
- 2026-11-23 · Upgrade Files: optionally mirror source subfolders, including `_MBI`, into the output
- 2026-11-20 · Upgrade Files: upgrade standalone `.rfa` families alongside templates and models
- 2026-11-20 · Naming standard: Interior discipline is now `INT`; legacy `INTR` and `_I` read as `INT` (D57)
- 2026-11-20 · All pyRevit pushbuttons: add concise hover tooltips (`bundle.yaml`)
- 2026-11-18 · Model Audit: include every finding and every source record occurrence in exports (D55)
- 2026-11-18 · Model Audit: collect and compare Fill Pattern grid geometry (D54)
- 2026-11-18 · Model Audit: export all records for a selected inventory as CSV (D53)
- 2026-11-18 · Link Models: link cloud models directly from an ACC folder without a Deploy job/log
- 2026-11-18 · Forma Deploy / Model Setup: named GEN/MP link worksets; trim unused empty Link-prefixed worksets from cloud copies (D51-D52, D56)
- 2026-11-18 · Forma Deploy: remove source links before cloud save; rebuild only same-building links (D50)
- 2026-11-18 · Forma Deploy: save per-project job and log files in Downloads; default job pickers there (D49)
- 2026-11-18 · Forma Deploy: ask for project name up front and save a unique deployment log in Downloads (D48)
- 2026-11-18 · Forma Deploy: relink existing links and add missing same-building links on preferred worksets during deployment (D47; replaced by D50)
- 2026-11-17 · Model Setup: separate Parameter Groups tool to choose existing shared parameters from the open model and move them to one Properties group across model sources (D46)
- 2026-11-16 · Model Setup: standard discipline link worksets, omit host discipline, move matching links (D44)
- 2026-11-16 · Forma Deploy: allow `######` project numbers and spaces in project names (D42)
- 2026-11-16 · Deploy/Create Models: ET combined/split choices and MP deployment options (D41)
- 2026-11-13 · Shared Parameters button (new Model Setup tab): shared param file → setup → open model, folder or Forma models (D32, D33)
- 2026-11-13 · Upgrade Files button: local templates/models to this Revit version (D31)
- 2026-11-13 · HOWTO.md: one user guide for every button
- 2026-11-13 · Model Audit: Dynamo "File review" ported to pyRevit (local, Forma link, job file, linked models) + dashboard builder (D27–D30)
- 2026-11-09 · Forma Deploy v1: Deploy, Resume, Relink Active, Link Health; multi-building; 36 unit tests
- 2026-11-10 · GitHub repo, CLAUDE.md, TESTING.md, TASKS.md, DECISIONS.md
- 2026-11-10 · Deploy offers to add linked models that live outside the source folder (D16)
- 2026-11-10 · Link Models button: links never-linked models to each other (D19)
- 2026-11-10 · Deploy: tick which models in the folder to deploy (D20)
- 2026-11-10 · Create Models button: templates → workshared centrals with standard worksets, linked (D21)
- 2026-11-10 · Button icons in the Edo palette (light + dark ribbon)
