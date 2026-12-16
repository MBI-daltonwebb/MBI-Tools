# Decisions

Settled choices, so they aren't argued again. To change one, add a new entry that
replaces it (e.g. "Replaces D4"), and mark the old entry "Replaced by D18". Newest at the bottom.

## Forma Deploy

**D1 · 2026-11-09 · pyRevit (Python).** Code runs in both IronPython 2.7 and CPython 3.
Why: quick to change and easy to deploy to one Digital Delivery Lead.

**D2 · 2026-11-09 · The tools never create Forma folders.** They only find existing ones. Replaced by D24, back in force by D25.
Why: the ERP (Clarity) automation owns the folder structure.

**D3 · 2026-11-09 · Run by one Digital Delivery Lead, with a preview before any upload.**
Why: controlled rollout; mistakes are caught before anything reaches Forma.

**D4 · 2026-11-09 · Hub ID is hard-coded in `config.py`.** Region is US.

**D5 · 2026-11-09 · Naming: `PN######_NAME[_BUILDING]_YEAR_DISC`.** DISC is one of
ARCH, ELECT, INT, MECH, PLUMB. Old and new names share the discipline, which is the matching key.
Discipline list replaced by D17.

**D6 · 2026-11-09 · YEAR = Revit version, taken from the running Revit.** Older models
upgrade on open; a newer model blocks the run.

**D7 · 2026-11-09 · Two phases: upload everything, then relink everything.**
Why: it doesn't matter who links whom, and circular links are fine.

**D8 · 2026-11-09 · Relink in place with `RevitLinkType.LoadFrom`.** It keeps placement,
overrides and attachment/overlay type.

**D9 · 2026-11-09 · Verify cloud worksharing after every upload, and fail loudly.**
Why: the old tool left models that looked like cloud models with worksets but weren't workshared.

**D10 · 2026-11-09 · A job file is the single record of a run.** It's saved after every
model, so Resume never redoes work. The core logic has no UI, so a Clarity trigger could drive it later.

**D11 · 2026-11-09 · Link matching goes by exact path, then by name (discipline + building
+ project number).** If a link could match more than one model, it's left alone; never guess.

**D12 · 2026-11-09 · Folder from a pasted Forma link by default.** The APS
"project + folder path" option works once an APS app is approved.

**D13 · 2026-11-09 · Multi-building: optional, free-form building names entered per job.**
Names go after the project name, with letters, numbers and hyphens. Each building gets its own
Forma folder, all in one Forma project. A single-building job asks for no building at all.

**D16 · 2026-11-10 · Linked models outside the source folder can be added to the job.**
Deploy lists them and the DDL ticks which ones to deploy; models named in the firm format are pre-ticked.
Unticked or missing ones keep their local link. Why: at work, some linked models weren't in the folder.

**D17 · 2026-11-10 · Discipline codes: ARCH, ELECT, INTR, MECH, PLUMB, STRU, FIRE, TELE.** Replaces D5's list.
Set at work in `config.py`. Old `INT` file names still read as INTR. Replaced by D22.

**D18 · 2026-11-10 · Button scripts are named `script.py.py`.** pyRevit at work didn't pick up
the buttons as `script.py`; with `script.py.py` they work. Don't rename them back. New buttons use the same name.

**D19 · 2026-11-10 · Link Models: every model links every other, as Overlay.** Placement
(origin to origin or shared coordinates) is asked each run. Works on cloud models from a job file
or local models in a folder. Overlay avoids circular nesting when everything links everything.

**D20 · 2026-11-10 · Deploy asks which models in the folder to deploy.** All start ticked.
Why: not every project has every discipline. Unticked models aren't uploaded, aren't offered as
outside links, and links to them stay as they are.

**D21 · 2026-11-10 · Templates are a starting point only, never deployed.** Create Models makes a
workshared central `.rvt` from each team template (teams pre-fill templates with families).
Worksets: Shared Levels and Grids, the discipline code as the default workset, and LINK_<DISC>
for every other discipline; links go on their LINK_ workset (Link Models too). Replaced by D44.
Create Models retired by D95.

**D22 · 2026-11-11 · Plumbing code is PLUM (was PLUMB).** Replaces D17's PLUMB. Changed at work in
`config.py`; old `PLUMB` and `PLUMBING` names still read as PLUM.

**D23 · 2026-11-11 · One source model can be deployed to several buildings.** Adds to D13.
Each building's list starts with every model; each tick becomes its own cloud model. Links
prefer the model in the host's own building. Why: buildings are often set up from the same models.

**D24 · 2026-11-11 · Deploy can create a Forma folder per building.** Replaces D2. For a
multi-building job the DDL picks one parent folder; a subfolder named after each building is
reused if it exists, otherwise created after the preview is confirmed. Needs the APS app with
the data:create scope. Picking existing folders still works. Other folders are never created. Replaced by D25.

**D25 · 2026-11-11 · Folder creation removed; D2 applies again.** Replaces D24. The DDL is in ACC
anyway to copy each folder link, so they create the building folders there. Revisit once a more
automated setup (e.g. the Clarity trigger) exists.

**D26 · 2026-11-13 · One-letter discipline codes are read in old names.** Replaced by D57.
A=ARCH, E=ELECT, I=INTR,
M=MECH, P=PLUM, S=STRU, F=FIRE, T=TELE, only right after the year (`..._2024_A`). Deploy and Create
Models ask whether new names end in the full code or the letter; the style most old models use is
listed first. Worksets keep full codes (MECH, LINK_ARCH). Template names ignore single letters
("Rev A"), and one-letter buildings are allowed.

**D31 · 2026-11-13 · Upgrade Files: local templates/models to this Revit version, as new files.**
`.rte` and `.rvt`, local only (no cloud). Each file is opened in the running Revit and saved to an
output folder (subfolders recreated, compacted); originals are never saved and nothing is
overwritten. A Revit year in the file name becomes the new year. Workshared models open detached
and are saved as a new central. Why: standard templates need moving to each new Revit release.

**D58 · 2026-11-20 · Upgrade Files also handles standalone families.** Supersedes D31's file-type
scope: `.rte`, `.rvt`, and `.rfa` are supported locally, using the same output-folder, subfolder
preservation, no-overwrite, and original-preserving behavior. Families are opened and saved as
new `.rfa` files in the running Revit version.

**D59 · 2026-11-23 · Upgrade Files makes source-folder mirroring optional.** When scanning
subfolders, users choose whether to recreate paths relative to the selected source root under the
output root or place all outputs directly in the output root. Underscore folders (for example
`_MBI`) are scanned and can be mirrored; backup/archive folders remain excluded.

**D60 · 2026-11-23 · Upgrade Files separates the batch folder from the structure root.**
Supersedes D59's mirroring-root behavior. Users can select one batch folder to upgrade, then
select a containing source structure root to preserve its path under the output root. The selected
batch folder tree, including empty subfolders, is recreated; other sibling batches are untouched.

**D61 · 2026-11-23 · Upgrade Files includes Revit family templates.** `.rft` files can be
selected separately from `.rfa` families, and the planned output retains the `.rft` extension.
Opening and saving family templates through the Revit API must be verified in Revit.

**D62 · 2026-11-25 · Upgrade Files always preserves subfolder structure relative to the scan root.** Supersedes D59's "place all outputs directly in the output root" option. When subfolders are scanned, files in subfolders are always placed in matching subfolders under the output root (relative to the selected batch folder). The "No" answer to the folder-mirroring question now means "keep the internal subfolder structure but don't add the structure-root path above the batch folder." Why: placing files from multiple subfolders flat in one output folder is confusing and causes name collisions; users who pick "include subfolders" expect subfolder structure in the output.

**D86 · 2026-12-04 · Deploy: a blocked model is flagged and skipped, the rest deploy; Resume Job
picks it up once fixed.** Replaces the hard stop for problems with one model: a name that isn't
`PN######_..._DISC` or an invalid discipline choice. That model goes into the job as *blocked* with
the reason; it isn't uploaded or linked. In the preview the DDL can **pick the discipline** for a
model whose name doesn't parse (sometimes a different name is needed on purpose), so most of
these never block. Resume Job re-checks blocked models; if the file was renamed it asks for the new
one, uploads it, then adds the missing same-building links both ways. Still a hard stop for the
whole run: a source in a **newer** Revit (a cloud model can't be made from a newer file), two models
for one discipline in a building, overlapping models, and folders in different Forma projects
(the tool can't tell which is right, and PLAN says never guess). Built 2026-12-16; unverified in
Revit (see TESTING.md).

**D90 · 2026-12-07 · Translation Copy: copy a model set into a new Forma folder for a translated
drawing set, names unchanged.** New button on the Forma Deploy tab, separate from Deploy (no
renaming, no job file, no link rebuilding). Language translation needs its own copies of the
models. **Step 1** runs in the open host model (usually the G sheets model) with its links loaded:
it reads the host's cloud links, then the links inside every link document Revit already has
loaded. Models whose own links aren't known (overlay or unloaded links) are read in step 2: it
opens every source anyway and adds any model linked inside it to the copy list, so links
inside links are followed to any depth without extra opens (2026-12-08: an extra open in
step 1 crashed Revit) (Dalton: models linked into the other models must come too, so exports align with the
originals). Links added from Autodesk Docs have no file path, so a link is identified by its
loaded model, its resource reference, or its name matched within the set. Preview lists every model, what links it, and flags: links not read, local (non-cloud)
links left on the original, models from another ACC project, two models with one name (blocks).
Any model can be unticked; links to it stay on the original. The DDL pastes the new folder's
address (D2/D25 stand: the folder is made by hand). A record `.json` goes to Downloads. **Step 2**
runs with all of those models closed: the Revit API won't detach a cloud model, so each source
is opened normally, saved as a temporary local central and closed without saving or syncing
(the original isn't changed); that file is opened detached and saved with `SaveAsCloudModel`
into the folder, same name, kept workshared and synced (D9 checks), as Deploy does. Then each
copy's top-level links are repointed from the originals to the copies with `LoadFrom` (D8), so
placement, visibility overrides and attach/overlay stay the same; links unloaded in the ORIGINAL are
unloaded again; all others end up loaded. Nested links follow their parent. Step 2 can be run again: a model is never copied
twice, and finished copies are skipped. CAD, IFC and other non-Revit links still point at the
originals.

**D91 · 2026-12-08 · Translation Copy: the copy set is the host model's set; other links are
unloaded and reported.** Replaces D90's "links inside links are followed to any depth". The
set is the open host model (usually G), every model it links, and every model loaded under it
(links attached inside its links, which show on its sheets). Models linked only inside other
models of the set (e.g. BLDG-H-JFT-A, linked in a TMM model but not in G) aren't copied: step
1 lists them, and step 2 **unloads** every link to them in the copies. Step 2 writes a link
report CSV next to the record (`..._links_report.csv`): copy, link, outcome (unloaded: not in
the copy set / still the original: left out or local / not identified / unloaded as in the
original / relink failed), whether it was loaded in the original, and what to do; and an HTML
version (`..._links_report.html`) that opens in the browser when step 2 finishes, with links
to reload highlighted at the top, so the team doesn't miss it. The team
reviews the report and reloads what the final exports need (Dalton: the final export has to
look like the previous one, links included). Why: following links of links opened extra
models, and those opens crashed Revit (2026-12-08); a fixed set plus a report is predictable
and nothing is copied silently. Step 1 never opens a model.

**D98 · 2026-12-09 · Translation Copy: models left out in step 1 can be copied later.** Adds
to D90/D91. Some models are ready before others. A model unticked in step 1 stays in the
record as *left out*; links to it stay on the original. Step 2 on the same record lists
left-out models (none ticked); ticked ones are copied, and every finished copy that links one
of them goes back through the link pass, so the link moves from the original to the new copy.
One record per host model and target folder, so the batches end up linked to each other.

## Model Audit

**D27 · 2026-11-13 · Model Audit is its own extension and reuses Forma Deploy's lib.**
`ModelAudit.extension/`; `modelaudit/shared.py` adds `FormaDeploy.extension/lib` to the path if
pyRevit hasn't. Why: cloud paths, job files and APS calls stay in one place.

**D28 · 2026-11-13 · Read-only: workshared models open detached and nothing is ever saved.**
Single-user cloud models (can't be detached) open normally. A model already open in Revit is
audited in place and left open. Dialogs are dismissed and warnings deleted during the run.

**D29 · 2026-11-13 · Four ways to pick models: local folder, Forma folder link, Forma Deploy job
file, models linked in the open model.** The folder link needs the APS app (Revit can't list a
Forma folder); the other three don't. Why: the user wanted the same pasted-link step as Deploy.

**D30 · 2026-11-13 · The dashboard is built in Python, one self-contained HTML per run.**
Same inventory CSVs as the Dynamo script (old runs still load), plus Source and cloud IDs in
document_info. FilterRulesText and Fill Pattern grid geometry extend their CSV columns. Build
Dashboard can combine several runs. Records match case-sensitively. The repo keeps only the
empty template, not dashboards with data.

**D36 · 2026-11-16 · Dashboard: optional baseline, Building/Discipline pickers, Export findings.**
- Baseline: defaults to the first template (`.rte`), else none. With none, a setting is
  compared with the most common value among the selected models that have the record; a tie
  means no reference (every model counts as differing). A baseline that lacks a record also
  falls back to the most common value for that record.
- Building and discipline are read from model names, not folders: discipline by
  `naming.discipline_of`; building by comparing names within a project number (the tokens after
  the shared prefix of the NAME part; one distinct name means no buildings).
- Export findings is in the page (JavaScript), not in Python: it reports what's ticked now and
  works for anyone with the HTML. Markdown, because people and Copilot both read it. Sections:
  overview per inventory (in every model: same / differ, in some, in one only; these partition
  the records), across disciplines and across buildings (in every group = at least one model of
  each group; X only; in some; only in models with no group), against the baseline, model labels
  (Building/Discipline), clean-up candidates from names (case/space variant, copy, numbered
  duplicate, placeholder name, imported, in-place family, more than once in one model), details.
  Names are compared within the other key columns (e.g. types of one family).
- "Same settings, different name": checked within each model (not across models), exact match on
  the settings that decide how a record draws, only for inventories where the audit exports
  enough (line styles: colour/weight/pattern; line patterns; text and dimension types; materials;
  view filters: categories + rules; project parameters: shared GUID). Fill patterns were left
  out at the time because their geometry wasn't exported; D54 adds that coverage. Exact, not
  "nearly the same": near matches (e.g. weights 1 and 2) are usually deliberate. Sets of only
  Revit `<...>` names are skipped.
- The repo may hold made-up example data (`examples/`); D30's "no dashboards with data" is about
  real project data.

**D77 · 2026-12-02 · Links and Coordinates: a read-only link and shared-coordinate check across models.**
A button on the Model Audit tab, using the same model picker and detached, never-saved opening
as Standards Audit (D28, D29); Link Health stays as the quick check of the open model. User
worksets stay closed so links don't load (`LINK_CHECK_CLOSE_WORKSETS`). Two levels: **Problem**
(not found, a cloud model linking a local/network file, a C: drive link in a model that isn't on
C:, two copies at the same spot) and **Check** (unloaded, Attachment when the standard is Overlay,
a local link saved in an older Revit, loaded but not placed, not pinned, not on its D44/D51
`Link_...` workset except the host's own discipline, not placed by shared coordinates, and a model
whose true north, internal-origin position or elevation differs from a reference model). The
reference is picked before the run (ARCH suggested). Placement is compared at three points (so
rotation counts) in shared coordinates, internal → shared by `ActiveProjectLocation.GetTotalTransform().Inverse`:
the copy's points in the host against the link's own, from the loaded link or from the linked
model's record in the same run (matched by cloud model GUID or path); otherwise "Not checked".
Tolerances 0.01 ft and 0.01°. Coordinate differences are Checks, not Problems: they're fine when
links are placed by shared coordinates. Nested links are listed, not checked. Output is CSVs and
the pyRevit window, not the dashboard. Why: link and coordinate mistakes are found one model at
a time today, usually late. Coordinate differences replaced by D78.

**D78 · 2026-12-03 · Coordinates that differ from the reference model are Problems.** Replaces
that part of D77. Every model of a project shares one set of shared coordinates (the reference,
usually ARCH), so a different true north, internal-origin position or elevation is a Problem.
Links not placed by shared coordinates stay a Check. Overlay stays the standard link type
("typically"), so Attachment stays a Check.

**D79 · 2026-12-03 · Warnings: read-only, grouped by warning type, across models.** A button on the
Model Audit tab with the same picker and detached opening (user worksets closed,
`WARNINGS_CLOSE_WORKSETS`). Warnings are grouped by their failure definition GUID (Revit's own
type), named and given advice from a short list of common types in `warncheck.KNOWN`, else
Revit's first sentence. CSVs: per type (a count column per model), per model, every warning.
For the open model only: pyRevit Select links per type and a pick-one-type select-and-zoom.
The Revit picker is type-first: choose a warning type, then choose one or more of every instance
in that type from a multi-select list; selection and zoom use only the picked instances.
It also writes and opens a self-contained `warnings.html` report with summary cards,
type/model/every-warning tables, and Model + Warning type filters over the every-warning detail.
No automatic fixes yet: deleting or moving elements needs its own preview and decision.
`runner.read_models` is the shared open/read/close loop for Links and Coordinates and Warnings.

**D80 · 2026-12-03 · View Templates copies picked templates between models by name.** A button
in `Model Setup.tab/Views.panel/`. Source: a template/model file (opened read-only, detached) or
an open model. Templates match by name, ignoring case. Each is compared through a settings
signature (names, never element ids): view type, scale, detail level, display style, discipline,
phase filter, uncontrolled settings, view range offsets, filters (visibility, on/off, overrides),
hidden categories and category overrides. Same settings: nothing to do. Different: Replace or
Leave, the user's choice per run. Different view type: never replaced. Replace = rename the old,
copy the new in under the real name with `ElementTransformUtils.CopyElements`, switch every view
and view type default to it, delete the old, all in one sub-transaction (a failure undoes only
that template). Name clashes on copy keep the model's own types and filters
(UseDestinationTypes); a same-name filter with different rules is reported, not changed. Saving,
syncing, relinquishing and version skipping follow Shared Parameters (D33, D35). Report and log
in Downloads. Why: pulling certain templates from the firm template into projects is done by
hand today with Transfer Project Standards, which is all-or-nothing and silently renames.

**D81 · 2026-12-03 · Family Batch: rules applied to a folder of families.** A button in
`Model Setup.tab/Families.panel/`. Rules (add shared parameters, rename, set formulas, remove,
purge) are built in the button or loaded from a saved `.json`, and applied in that order. Each
change is checked first (`famplan`): already there, name taken, shared parameters can't be
renamed, a parameter used in another's formula isn't removed. Each change runs in its own
sub-transaction. Purge uses `Document.GetUnusedElements` (2024+) or the Performance Adviser purge
rule (2023), repeated up to 5 times. Output: another folder (mirrors subfolders; unchanged
families copied so the folder is complete; must be outside the source) or overwrite in place
after copying each original to a `_backup_family_batch_<stamp>` folder (skipped by the folder
scan). Other-version and open families are skipped. Reuses Upgrade Files' `find_files` and
Shared Parameters' file reading and Properties-group fallbacks. Why: family library changes
(a new shared parameter, a renamed one) are done one family at a time today.

**D82 · 2026-12-03 · Batch Export is on the Model Audit tab (Export panel), step 1: run in Revit.**
Exporting never changes a model, so it reuses Model Audit's picker and read-only detached
opening (`runner.read_models`), with every workset open (`EXPORT_CLOSE_WORKSETS = False`). PDF
uses Revit's own PDF export (2022+), one sheet per call with Combine on so `FileName` names it
exactly, or all sheets combined. DWG: a named export setup or the default, MergedViews on. IFC:
default IFCExportOptions inside a rolled-back transaction. NWC: needs the Navisworks exporter.
File names from a pattern of sheet then Project Information parameters plus {Model}/{Date}
(`exportplan`, pure). Settings are a `.json`, so step 2 (overnight from Task Scheduler via
`pyrevit run` or Revit Batch Processor) can use the same file. Placement was Claude's
call (the tab question was open); move it if another tab fits better. Why: a local, free option
next to Clarity for routine sets.

**D83 · 2026-12-03 · Batch Export step 2: overnight jobs via `pyrevit run` + Windows Task Scheduler.**
The button's "Schedule it" saves a job folder (`%LOCALAPPDATA%\FirmScripts\Batch Export jobs\<name>`,
or `EXPORT_JOBS_FOLDER`): `job.json` (settings + models + Revit version + schedule), a generated
`run_export.py` with the job and lib paths written in, `run_export.bat` (`pyrevit run <launcher>
--revit=<year> --purge`, no model) and `task.xml`, imported with `schtasks /Create /XML` (XML, not
/SD, because schtasks' date format follows the PC's locale). The task runs only while the user is
logged on (InteractiveToken: Revit and the Autodesk sign-in need the desktop), wakes the PC, and does
NOT run late if the PC was off (a Revit starting mid-morning would be worse than a missed run). The
launcher opens the models itself through `exportrunner.run`, so overnight runs behave exactly like
"Export now". Results: the usual report in the output folder, plus `last_run.json`/log in the job
folder; "Scheduled exports" lists, runs now, or removes jobs. Not Revit Batch Processor: one less
install, and pyRevit is already on every PC. Unverified until tested (TESTING.md): `pyrevit run`
without a model. Why: the user asked for a local option next to Clarity for routine overnight sets.

**D84 · 2026-12-03 · Links and Coordinates writes and opens a self-contained HTML report.**
`links_and_coordinates.html` includes the shared-coordinate table, all findings, link placements
and model failures, with filters by model and finding level. CSVs remain available for use outside
the report. This follows the Warnings report pattern (D79) and does not change what the checks flag.

**D85 · 2026-12-04 · Link Health is retired; its cloud worksharing check moved into Links and
Coordinates.** Replaces D77's "Link Health stays as the quick check of the open model". Links and
Coordinates already covered every link check Link Health made, across many models. The one missing
piece, "is this cloud model really workshared" (`revit_utils.cloud_worksharing_problem`), is now a
**Problem** finding (`Cloud worksharing`). It's checked on the open model only: other cloud models
are opened detached, which hides their central model, so they're recorded as *Not checked* and get
no finding. Why: fewer buttons to pick from (Dalton). Cost: one more pick than Link Health's one
click. Deploy still runs the same check after each upload.

**D87 · 2026-12-04 · Links and Coordinates pins unpinned links in the open model and reports
every unpinned link.** Changes D77/D85's "read-only" for one thing: when the open model has link
copies that aren't pinned, it lists them and asks "Pin them now?". Yes pins them in one
transaction (`linkpin.py`); copies owned by another user, or that Revit refuses, are left and the
reason given. The model is not saved or synced: the user does that. Other models are opened
detached and closed without saving, so a pin there would be lost: their unpinned links are listed
as *Not changed*. Every unpinned copy gets a row in `link_pinning.csv`, a Pinning section in the
HTML report and the pyRevit window: Pinned / Not pinned (why) / Not changed (why). Copies pinned
this run show "Yes (this run)" in `links.csv` and no longer get a Not pinned finding. Why: Dalton
asked for it to pin and report. Pinning across a folder of models would need the Model Setup
open-change-sync pattern (D33); not done.

**D92 · 2026-12-07 · Upgrade QA Compare: one audit pass per model set, then compare any two runs.**
Checks that a Revit upgrade changed nothing it shouldn't. Two steps, like Standards Audit and Build
Dashboard (D28-D30): **Audit** opens the picked models (same picker, detached, never saved) and in
one pass writes everything below to an `UpgradeQA_<date>_<time>` run folder; **Compare** picks any
two runs and pairs models by name with the Revit year ignored. One run collects it all (Dalton:
"a single run effort"); no separate Links and Coordinates or Warnings run is needed.
- **All worksets open** (unlike D29): elements on closed worksets don't load and would read as missing.
- **Instances matched by `UniqueId`** (kept through an upgrade), not by name: missing, new, changed.
- **Family instances**, model categories only (loadable and in-place): category, family, type,
  location point or curve ends, rotation, level, host, flipped/mirrored. Summary by category and type.
- **Element counts** for every model category, system families included (walls, floors, pipes...).
- **Dimensions**: type, view, value, text override, reference count, position.
- **Tags** and **text notes**: type, view, tagged element (tags), displayed text, head/position,
  leader, text width.
- **Sheets and viewports**: sheet number and name, views placed, viewport position on the sheet.
- **Schedules**: row count and every cell value.
- **Rooms and areas**: area, perimeter, volume.
- **Links and shared coordinates**: the Links and Coordinates record per model (D77, D85), compared:
  link status, path, attachment, placement; origin, true north, project base and survey points.
  The usual Links and Coordinates findings are also run on the later run.
- **Warnings**: counts by type (D79); new types flagged.
- **Tolerance**: 0.001 ft (about 1/64") for positions, lengths and dimension values; 0.001° for
  rotation and true north. Not zero: Revit stores floating-point values, so zero flags rounding noise.
  (Links and Coordinates keeps 0.01 ft; there a small offset is normal, here nothing should move.)
- **Levels**: *Problem* for missing elements, anything moved, changed dimension values, schedule
  cells, viewports, links or coordinates. *Check* for room/area value changes (Revit's room
  calculation changed to be more accurate, so differences are expected; before, after and the
  difference are listed), new elements, and new warning types.
- **Output**: summary by model/category/type, a CSV of differences only (a model can hold 100k+
  annotations), and an HTML report with Model/Category/Level filters, following D79/D84.
- Skipped: parameter values on every instance (schedules cover what people see) and Dynamo graphs
  (outside Revit).
- Built 2026-12-08 as the **Upgrade QA** button (Model Audit tab, Standards panel; placement
  waits on the tab layout): `upgradeqa`, `upgradereport` (pure), `upgradecollect`,
  `upgraderunner`. Records are JSON, one per model, written as each model is read. The compare
  needs no Revit model open. Each section is read on its own; one that fails is a *Problem*
  (`Not read`) and the rest still count. Unverified in Revit.
- Numbered D89 when written; renumbered D92 on 2026-12-08 because the Titleblocks entry also took
  D89 (neither was committed yet).
- 2026-12-09: rolled out to teams for feedback after three test rounds in Revit. Known limit:
  every linked model must be loaded in both runs; a tag or dimension on an element in a link that
  wasn't loaded the same way is Check (with the link named), not Problem, and the run gets a
  `Links loaded differently` note. Viewports compare the view-to-sheet origin, not the outline.

## Model Setup

**D32 · 2026-11-13 · Shared Parameters: picked by hand from the shared parameter file, kept as a
setup file.** The .txt has no bindings, so categories, instance/type and Properties group are
chosen per set of parameters in Revit. The setup is saved as JSON (categories by built-in name,
e.g. OST_Doors, so any Revit language works) and kept as "last setup" on the PC, so the same
setup runs on other models. In a model: missing parameters are added; one already there (same
GUID) gets any missing categories added, keeping its own categories and group. Skipped and
reported: instance/type differs from the setup (switching deletes its values), or a different
parameter has the name (another GUID or a project parameter). Nothing is ever removed or renamed.
Why: the user's choices; never risk losing data in a model.

**D33 · 2026-11-13 · Model Setup is its own extension; models are changed for real.** Writes,
so unlike Model Audit (D28) models are NOT detached: cloud and workshared models are synced with
central (everything relinquished), others saved. A model already open was changed but left
unsaved (replaced by D35). Models from another Revit version are skipped (opening would upgrade
them). Picking models is Model Audit's (`modelaudit/picker.py`, now used by Standards Audit too), and
`modelsetup/shared.py` puts both other libs on the path. Batch runs offer "Check only" first.

## All tools

**D34 · 2026-11-13 · One version of every tool for all Revit years, 2023 and newer.** No R23/R25
copies. Where the Revit API differs, the code checks what the running Revit has (e.g.
`revit_utils.id_value`: `ElementId.Value` is 2024+, `IntegerValue` before). Why: the firm is on
Revit 2023 now and will move up; copies would need every fix made twice and drift apart.

**D35 · 2026-11-16 · Workshared changes are persisted and relinquished at task end.** Relink
Active and Shared Parameters persist changes even when the changed model was already open;
this sync includes all pending document changes, not just changes made by the tool. Workshared
locals and cloud models sync; a directly opened local central is saved and ownership relinquished.
A newly created local central is saved as central and ownership relinquished (there is no
separate central to sync to). Sync/relinquish failures are reported, never hidden by a local
save. Replaces D33's unsaved open-model exception.

**D37 · 2026-11-16 · SITE is a standard discipline code.** Deploy and Create Models recognize
and generate names ending in `_SITE`; its workset is `SITE` and links to it use `LINK_SITE`.
Even when one-letter naming is selected, SITE stays spelled out because `S` is already STRU.

**D38 · 2026-11-16 · GEN is standard; Fire Protection accepts FP as an alias.** Deploy and
Create Models use `GEN` / `G` for General and retain `FIRE` as the standard Fire Protection
code, accepting `FP` as an alternate full code and `F` as its one-letter code.

**D39 · 2026-11-16 · An MP template can produce a combined or split set.** Create Models asks
whether to create one `_MP` model (representing MECH and PLUM) or separate `_MECH` and `_PLUM`
models from the same template. A combined MP model overlaps with either separate discipline
and cannot be deployed together with one in the same building.

**D40 · 2026-11-16 · Deploy accepts template-style source file suffixes.** A non-standard source
name ending `-YEAR-DISC` (e.g. `MBI Project Template-2023-A.rvt`) is accepted when the final
discipline code is recognized. Older job files match links from these files by exact source path;
new Deploy jobs remove source links and rebuild them by building.

**D41 · 2026-11-16 · ET combines Electrical and Telecom; combined templates can be split.**
ET represents ELECT and TELE. Create Models and Deploy Models ask whether to retain one ET model
or create separate ELECT and TELE models. For MP deployment, the user can choose combined MP,
MECH only, PLUM only, or both separate models. Links to a source split into both outputs can be
ambiguous and are reported rather than guessed.

**D42 · 2026-11-16 · Missing project numbers use `######`; project names may contain spaces.**
Naming validation accepts the literal six-hash placeholder when no project number is available.
Spaces are allowed inside project names; underscores remain the field separator.

**D43 · 2026-11-16 · Linked Model Worksets organizes links in the open workshared model.**
It creates missing `LINK_<DISC>` worksets and moves every `RevitLinkInstance` whose linked
model name identifies a discipline onto that workset. Discipline recognition uses the shared
model naming rules; unrecognized names are reported and left unchanged. Changes are saved or
synced and relinquished per D35. Replaced by D44.

**D44 · 2026-11-16 · Preferred discipline link worksets are standardized across all models.**
The eight worksets are `Link_Architecture`, `Link_Electrical`, `Link_Fire`, `Link_Interiors`,
`Link_Mechanical`, `Link_Plumbing`, `Link_Structural`, and `Link_Telecom`. Create Models adds
all eight except the model's own discipline (MP omits Mechanical and Plumbing; ET omits
Electrical and Telecom). Linked Model Worksets creates missing preferred worksets on the open
workshared model and moves recognized link instances, except links of the host's own
discipline. Link Models assigns links using the same names. `STRUC` is a recognized alias for
`STRU`. The Linked Model Worksets command also recognizes a final one-letter host suffix such
as `_G` when the title doesn't include a year. Other codes without a preferred workset retain
the legacy `LINK_<DISC>` fallback. Changes are saved or synced and relinquished per D35.
Replaced by D51.

**D45 · 2026-11-17 · Parameter Groups uses a saved setup for its parameter list.** Replaced by D46.

**D46 · 2026-11-17 · Parameter Groups discovers the selection list from the open model.**
It lists bound project shared parameters in the current open project (no setup file), then lets
the user select parameters and one destination Properties group per run. It uses the same target
model picker as Shared Parameters. It only rebinds selected parameters already bound in a target,
keeping the existing binding, categories, instance/type, and values. Missing parameters are
reported and left unchanged. Changes are saved or synced and relinquished per D35.

**D47 · 2026-11-18 · Deploy completes missing model links while each cloud model is open.**
It repoints links from the source models, then adds Overlay links to every other deployed model
in the same building that isn't already linked. The user chooses origin-to-origin or shared
coordinates for new links. New links go on the preferred `Link_...` workset, creating missing
worksets; existing links keep their current workset. This removes the need to pre-link all local
models before deployment or run Link Models afterwards. Replaced by D50.

**D48 · 2026-11-18 · Deploy logs are named per run and saved in Downloads.**
Deploy asks for the project name at the start and uses a sanitized project-name prefix plus a
timestamp for a unique log filename. The job file remains beside the source models for Resume Job;
its saved log path lets Resume Job and Link Models append to the same log. Replaced by D49.

**D49 · 2026-11-18 · Deploy job files and logs are both saved in Downloads.**
The project name and timestamp identify a unique pair of files, so multiple deployments from the
same source folder neither overwrite jobs nor block new runs. Resume Job, Relink Active, Link
Models, and Model Audit open job pickers in Downloads by default, while still allowing navigation
to older jobs elsewhere. The job file stores the log path for Resume Job and Link Models.

**D50 · 2026-11-18 · New Deploy jobs remove source links before cloud save and rebuild links
within each building.** Copy each source with Revit links to a temporary file and mark those
references unloaded before opening it; then open detached with worksets closed and delete its
top-level Revit link types before `SaveAsCloudModel`. Add Overlay links between selected cloud
models in the same building. Do not map or repoint original source links. Cross-building links
and links to unticked, missing, or outside-job models are not preserved. The source file is not
modified. Older jobs without this link mode retain their original relink behavior.

**D51 · 2026-11-18 · GEN links use the preferred `Link_General` workset.**
Add `GEN` to the preferred discipline link worksets; new models and Deploy/Link Models/Linked
Model Worksets place General links on `Link_General`, not the legacy fallback `LINK_GEN`. The
preferred set is now nine named worksets, omitting a host's own discipline where applicable.
Replaced by D52.

**D52 · 2026-11-18 · Deploy trims unused standard link worksets from cloud copies.**
During Deploy, remove empty standard `Link_...` worksets not needed for other selected models in
the same building; source models/templates remain unchanged. Create missing link worksets only
for models actually linked by that host. A combined MP link goes on `Link_Mechanical`. Existing
nonstandard or populated link worksets are retained.
Replaced by D56.

**D53 · 2026-11-18 · Model Audit exports all records by selected inventory.**
The dashboard's Export results asks for one inventory, then downloads every record and exported
setting in that inventory for the currently selected models as CSV. Search, Differences only,
and the 250-row display limit do not filter the export. One inventory per file keeps exports
manageable. The findings report's detail section now includes all differing records, not just
the first 300 per inventory.

**D54 · 2026-11-18 · Model Audit collects and compares Fill Pattern grid geometry.**
Fill Patterns export grid count and a stable, sorted signature of each grid's angle (degrees),
origin, offset, shift, solid-line flag and segments (lengths in Revit internal units). The
findings report checks these fields, the solid-fill flag and target when identifying same-settings
patterns with different names. Older runs still load; records without a grid count are not used
for same-settings findings.

**D55 · 2026-11-18 · Model Audit result CSV preserves every source occurrence.**
Export results writes one CSV row per original occurrence, including identical duplicate rows,
and shows both the occurrence number and total count. Export size estimates count those rows.
Export findings includes every differing record in its detail tables without a per-inventory cap.

**D56 · 2026-11-19 · Deploy removes all unused empty Link-prefixed worksets from cloud copies.**
During Deploy, remove unused empty user worksets whose names begin with `Link`, regardless of
case or separator, including legacy names such as `Link-Electrical`. Keep worksets needed for
same-building deployed links, and retain populated worksets and worksets not beginning with `Link`.
Source models and templates remain unchanged. Workset cleanup failures are logged and do not block
link creation.

**D57 · 2026-11-20 · Interior discipline code is INT.** Replaces D26 for the interior
mapping. `INT` is the canonical discipline in firm file names and workset matching. `_I` reads
as `INT`; legacy `INTR` and `INTERIORS` names also read as `INT`. The `Link_Interiors` workset
name remains unchanged because it describes the discipline rather than its file-name code.

## Shared Parameter Manager

**D63 · 2026-11-30 · SP File Editor button lives in `Model Setup.tab/Parameters.panel/` for now.**
Provisional — final tab/extension home is TBD. Placed next to Shared Parameters and Parameter Groups
so users find it in context. If it grows into its own extension, that's a future decision.

**D64 · 2026-11-30 · SP Audit (compare library vs. open model) is a tab inside the SP File Editor window.**
The Model tab is enabled when a Revit document is open and greyed otherwise. It is not a separate button.
The editor is primarily a file tool; the Model tab adds value without requiring a separate workflow.
Full CRUD (create, rename, delete groups and parameters) is in scope — this is a replacement for
Revit's native shared parameter editor. Renaming keeps the GUID, so model bindings survive; changing
a GUID shows an explicit warning. Nothing is written to any Revit model from this window.

**D65 · 2026-11-30 · SP File Editor: a parameter's data type is locked once it's in the file.**
A parameter that was in the file when it was opened keeps its data type; to change the type,
make a new parameter (or give that one a new GUID, which makes it a new parameter to Revit).
New parameters pick a type from the ones in the file plus the standard names; anything else
asks first. Family Type parameters can't be made here (they need a category only Revit's
editor sets). Why: models and families already carry the GUID with its type; the same GUID
with another type in the file breaks loading families and adding the parameter.

**D66 · 2026-11-30 · SP File Editor saves can't damage the file.** A save gives back exactly
what was read, except for what was edited: columns the window doesn't show, unknown columns,
the META row, names' and descriptions' own spaces, and characters inside descriptions are all
kept. A file Revit couldn't load is never written (no name/group/data type, duplicate GUID,
characters Revit refuses in names, two groups with one name, Family Type with no category).
Writing goes to `<file>.saving`, is read back and checked, then replaces the file in one step
(copy and check as a fallback); a failure leaves the file as it was and says so. The first save
of each session copies the file to `_backups\<file>.<date>.bak` next to it; the newest 10 are
kept. Saving over a file that changed on disk since it was opened asks first. Why: the firm's
shared parameter file is used by every project; a damaged file breaks all of them.

**D67 · 2026-12-01 · Project Info writes Project Information to the host and its linked models.**
A button in `Model Setup.tab/Parameters.panel/`, a WPF window like the SP File Editor: one row
per Project Information parameter, one column per model (host first), values read from the
loaded links without opening anything. Parameters match by BuiltInParameter, shared GUID, or
name (project parameters). The user picks values and ticks models; nothing is written until
**Write**. A loaded link is a read-only copy Revit won't let us change, so the ticked links are
unloaded first ("unload for me" in a workshared host, so others aren't affected; plain unload
otherwise), each model is opened (not detached, user worksets closed), re-read, only differing
values set, synced/relinquished or saved per D35, and closed; then the links are loaded again
and the host is changed last. Missing parameters are reported, not added (that's Shared
Parameters' job). Why: one place to keep project name, number, client etc. consistent across
every discipline model without opening each one. Link processing is updated by D73; host
finalization is updated by D70 and D72.

**D68 · 2026-12-02 · Project Info can optionally add missing shared parameters.**
Replaces D67's rule that missing parameters are only reported. The Project Info window has an
off-by-default **Add missing shared parameters** option. For edited shared parameters missing
from ticked models, Project Info binds the shared definition to Project Information (as an
instance, retaining the source parameter's Properties group), then writes the edited value.
It uses Revit's current shared parameter file when it contains the definition and otherwise asks
for the file. Missing built-in and non-shared project parameters remain report-only; incompatible
same-name or type bindings are not replaced. Why: let users bring Project Information into sync
without running the separate Shared Parameters tool first.

**D69 · 2026-12-02 · SP File Editor can recover shared parameters from the active project.**
**From Model** presents an unchecked multi-select list of GUIDs not already in the editor.
Selected parameters retain their names and data types and go in an **Imported from Model** group
because the model does not retain the shared-parameter-file group. Existing GUIDs are never
overwritten; unreadable data types and Family Type definitions without a recoverable category
are reported and skipped. Import reads the model but never changes it. Why: a project may contain
shared parameters whose original shared-parameter file has been lost, and users may only need a
subset.

**D70 · 2026-12-02 · Project Info finalizes the current host after linked model writes.**
After linked models are saved/synced and closed, Project Info restores their loaded state.
After host edits, a workshared current host is synced/relinquished last; when it has no edits
(or was unticked), a final host sync/relinquish still runs. Non-workshared hosts are saved only
when changed. The host sync includes any other pending host changes, per D35. Why: ensure no
work remains borrowed at the end of the run.

**D71 · 2026-12-02 · Project Info relies on restoring local unload status to refresh workshared links.**
Revit documents `RevertLocalUnloadStatus()` as performing a full reload when the link is loaded
in central. Avoid an additional `Reload()` call, which clears the document's Undo history.
Non-workshared links are reloaded with `Load()`.

**D72 · 2026-12-02 · Project Info final host sync stays inside warning suppression.**
The additional no-edit host sync runs within the existing `SuppressWarnings` scope, matching the
normal host-write sync path. A Revit 2025 crash was reported at this final sync; keeping both
paths in the same API/failure-processing context is the narrowest mitigation to test. If it
crashes again, disable the extra no-edit sync and collect the Revit journal/error details before
trying another approach.

**D73 · 2026-12-02 · Project Info unloads only models needing work and skips known matches.**
Use each `RevitLinkType` instance's `UnloadLocally(None)` and `RevertLocalUnloadStatus()`
methods; these are instance methods, not document/list static calls. Models whose displayed
values already match are neither opened nor unloaded. Unknown models and those needing a write
or an optional missing shared-parameter addition are still checked. Why: avoid needless model
opens and refresh only links that are actually being changed.

**D74 · 2026-12-02 · Project Info writes Issue Date and Status through ProjectInfo properties.**
Revit exposes `ProjectInfo.IssueDate` and `ProjectInfo.Status` as writable properties even when
their `Parameter.IsReadOnly` flags are true. Treat these two built-ins as writable and use the
properties inside the existing transaction; other read-only parameters remain blocked.

**D75 · 2026-12-02 · A linked copy's read-only flags don't determine source-model writability.**
For planning only, clear `Parameter.IsReadOnly` on values read from linked documents; Revit
marks the linked copy read-only even when its source model is editable. Re-check the actual
parameter after opening the source model. Compare values before rejecting read-only parameters
so an already-matching value reports as already set without an unnecessary open.

**D76 · 2026-12-02 · Project Info discovers shared and project parameters from the host only.**
Built-in parameters can be discovered across the host and links; shared and non-shared project
parameters appear only when present in the current host. Matching shared GUIDs or project
parameter names in a link still contribute their values to the host parameter's comparison row.

## COBie

**D88 · 2026-12-04 · COBie values: Model Setup fills rule-based data, BIMLink people-entered data;
two Interoperability Tools are not used.** A planned Model Setup button (COBie Data, logic in
`cobieplan`) writes values that follow a rule: OmniClass 13/23 from the SEPS room code or JSN via one
approved crosswalk CSV, and the room each component sits in, read from the architectural link. BIMLink
stays for data people type or review (type data, manufacturer/model, contractor fields). The COBie
Extension (export) and Model Checker (stage gates) stay. The Shared Parameters Tool and Standardized
Data Tool are not used: Model Setup's Shared Parameters and SP File Editor buttons cover parameters, and
the crosswalk covers classification. Why: one codebase that already opens linked models, writes only
what differs and syncs (D33, D35); the DDL owns COBie data, so writing into linked models is expected.

**D96 · 2026-12-09 · COBie: standard COBie in the models, VA COBie made at export; where VA spaces
come from.** Models follow the COBie Extension out of the box (`COBie.Space.Category`,
`COBie.Type.Category`, ...); only VA fields COBie hasn't got are added as parameters. The VA deliverable
is made at export by crosswalking the standard export and combining the VA parameters (so OmniClass 13
stays in Space.Category and the conversion fills `VA_OMNI_13`). The 2023 Extension setup's custom
mappings (`OmniClass`, `Omniclass - Type`) are not adopted. VA spaces: Rooms for room spaces; wall and
roof area schedules for Exterior/Interior Wall Space and Roof; Revit Areas, drawn and named, for Exterior
Parking and Pedestrian Travel. Which rooms families connect to (linked Rooms, Spaces or copies) is still
open (COBie/PLAN.md).

## Repo and workflow

**D14 · 2026-11-10 · Private GitHub repo `daltonwebb89/firm-scripts` as the collaboration space.**
Plan and build at home; test in Revit at work.

**D15 · 2026-11-10 · Project context lives in the repo** (CLAUDE.md, TASKS.md, DECISIONS.md,
TESTING.md), kept short. Why: the work CLI is billed by tokens and has no home-session memory.

**D55 · 2026-11-18 · Link Models can read cloud models directly from an ACC folder.**
The APS folder listing supplies cloud IDs without needing a Forma Deploy job file. The user can
include subfolders; existing links are discovered and skipped as each model opens, so the preview
shows potential links. A standalone log goes to Downloads. Job-file and local-folder sources remain.

## Titleblocks

**D89 · 2026-12-07 · Titleblocks button: reload the standard .rfa, swap picked families' titleblocks
to it.** On Model Setup's Families panel. The standard family's name is its file name. In each model
the .rfa is loaded with options that always reload (an older same-name copy updates in place); the
user picks whether the .rfa's or the model's type parameter values win. Titleblocks of families the
user ticks move to the standard type with the same name (then the same name without a copy number,
then the only type); no match is reported, never guessed. The list of families comes from a
read-only scan of the picked models (complete; only what's ticked is swapped) or from the open model
(numbered copies like `Name 2` found in other models are swapped too, unless unticked). Other
families' titleblocks and sheets with no titleblock are reported, not changed. Replaced families
are deleted only if asked and nothing uses them. One transaction per model; saving and syncing as
D35. Why: people edit the firm titleblock and Revit saves it as `Name1`, `Name 2`...; an explicit
pick avoids swapping a consultant's or client's titleblock by mistake.
Amended 2026-12-07 (first run): when the standard's types are named by role (`Border`, `Cover`),
the user maps each unmatched old type to a standard type before the run; the map comes before
the name match.

**D93 · 2026-12-08 · File-server (FEN) projects use Create Models; Deploy stays Forma-only.**
Some FEN work is file-folder based and needs local central models. Create Models already makes
workshared centrals from the team templates, saves them to any folder (pick the project folder on
the file server) and links them with relative paths; for these projects, stop there and don't run
Deploy. Deploy Models, Resume Job and the job file are not changed. Why: the deploy runner assumes a
cloud model at every step after upload (cloud paths, cloud sync, resume state), so a "save to
folder" branch would touch every phase of a tool that already works at the office. If FEN
also needs existing models renamed into centrals on the file server, that is a separate button
reusing `naming`, `manifest` and `linker`, not a Deploy mode. Replaced by D94 and D95.

**D94 · 2026-12-08 · Deploy to Folder: file-server centrals from existing models, its own button.**
Amends D93. File-server projects need the same process as Deploy Models, from the same source
folder of local models. Deploy to Folder repeats Deploy's steps (pick, outside links, ET/MP split,
names, buildings), then saves each model as a new workshared local central in a picked folder per
building (`<folder>\<new name>.rvt`), instead of `SaveAsCloudModel`. Same preparation as Deploy:
temporary copy with links unloaded, detached with worksets closed, existing links removed. A source
that isn't workshared gets Shared Levels and Grids + its discipline as the default workset (as
Create Models). Then same-building links: Overlay, pinned, relative paths, preferred `Link_`
worksets; each central is saved and ownership relinquished. Existing files are never overwritten;
a C: drive target is warned, paths over 250 characters blocked. Job and log files go to Downloads
named `..._folder_deploy_...`; the job has `"target": "folder"` and is resumed from the same button
(Resume), not from Resume Job. Code: `folderplan` (pure, tested), `folderdeploy`, `folderrunner`;
reuses `manifest`, `naming`, `linkplan`, `linker` and `deploy`'s copy/remove-links helpers.
Deploy Models, Resume Job and runner are unchanged; the only shared edit is an optional `tool`
argument on `log.deployment_paths` (default unchanged). The UI steps 1 to 3 are copied from Deploy
Models; moving them into a shared module is for the catalog review. Not named after a market:
any file-based project uses it.

**D95 · 2026-12-08 · Create Models retired: new projects start from seed `.rvt` models.**
Replaces D21's template step and D93. The firm is moving off Revit project templates (`.rte`) as
the starting point; teams keep seed `.rvt` models instead. Create Models only read `.rte` files, and
everything else it did is covered: Deploy Models (seed models → Forma) and Deploy to Folder (seed
models → file-server centrals) rename, split ET/MP, add Shared Levels and Grids + the discipline
workset to a model that isn't workshared, and link within each building. Seed models are kept
current with Upgrade Files, which already upgrades `.rvt` (and `.rte`, `.rfa`, `.rft`). Removed: the
Create Models button, `creator.create_central`, `linkplan.plan_templates` and its tests. Kept:
`creator.ensure_worksets` (used by `linker`), `naming.discipline_in`, `linkplan.link_workset`.
Its open checks in TESTING.md were never run and are dropped.
Seed models are already named in the firm format (`PN######_..._YEAR_DISC`), so Deploy reads
their disciplines; with D86 a misnamed one is flagged and skipped instead of stopping the whole run.

## Ribbon layout

**D97 · 2026-12-09 · Test period: one tab, three panels (Mockup A); after testing, three
drop-downs inside MBI Tools (Mockup B).** The tools go to testers before any of them join the
firm's internal MBI Tools extension, and no "MBI" naming is used for them. During testing every
button stays visible on one tab, so people find the tools and learn the icons: panels Deploy,
Setup, Review; the most-used tool in each panel is a large button (Deploy Models, Shared
Parameters, Standards Audit), the rest stacked three high with short labels and the full name in
the tooltip. Icons: Tabler outline icons (MIT), colored by panel (Deploy blue, Setup green, Review
violet), with dark-theme versions. When the tools move into MBI Tools, each panel becomes one
drop-down (Deploy, Setup, Review) in a single panel. Button placement for both: `mockups/ribbon`
(built by `mockups/build_mock.py`). Replaces the provisional placements in D63 and D82.
Why: visible buttons get tried and give feedback; drop-downs take the least room in an
existing tab once the tools are settled.
Amended 2026-12-09 (Dalton): the first panel is named **Deploy**, not Forma, because it also holds
Deploy to Folder (file server, D94). Panels: Deploy, Setup, Review.

**D99 · 2026-12-09 · One extension, `FirmToolsBeta.extension`, tab "Firm Tools Beta"; testers get a
shared copy.** The three extensions (Forma Deploy, Model Audit, Model Setup) are merged into one,
with one `lib/` holding the `formadeploy`, `modelaudit` and `modelsetup` packages (names and imports
unchanged). The tab is **Firm Tools Beta** with D97's panels: Deploy, Setup, Review, laid out as
Mockup A (large button + stacks of up to three, Tabler icons by panel, one-line short labels on
stacked buttons). Upgrade Files and Upgrade QA sit in Setup. Testers don't clone the repo: the
extension folder is published to a shared folder with robocopy (README.md "Tester copy") and they
add that folder in pyRevit. The old extension folders are in `_to_delete/` (git-ignored) until
deleted by hand. Replaces the separate-extension layout and `shared.py` path hacks (now a fallback).
Why (Dalton): one folder to add and publish; "Beta" makes the test status plain and keeps the
name clear of MBI Tools; the drop-down move into MBI Tools later (D97) takes one extension whole.

**D100 · 2026-12-10 · About / Update button in the Review panel's slide-out; testers' copy published
by `tools/publish_beta.py`.** Out of the way on purpose (Dalton): it isn't a tool, so it sits in the
slide-out (`>>>>>` in the panel layout), not on the ribbon face, and it stays behind when the tools
move into MBI Tools. The publish script copies the extension to `<shared folder>\FirmToolsBeta.extension`
(new/changed files copied, removed ones deleted; caches, job files, logs, credentials skipped) and
writes `version.json` (date, commit, who, uncommitted changes) last. `startup.py` records the stamp
pyRevit loaded; the button compares it with `version.json` on disk and offers pyRevit's reload. No
`version.json` = development copy (the repo). No automatic update check at startup. Replaces the
robocopy line in D99.
Why: code fixes are picked up on the next click, but new/moved/renamed buttons, icons and tooltips
need a reload, and testers won't know pyRevit's Reload; the stamp also says which copy a tester ran
when they report a bug.
Amended 2026-12-10 (Dalton, after seeing it in Revit): the slide-out under Review was hard to find.
About / Update is a large button in its own **Beta** panel at the far left of the tab instead
(panels: Beta, Deploy, Setup, Review). It is not carried into MBI Tools. Its dialog shows the
warning icon only when there's something to do (newer copy, or unknown which copy is loaded).
Amended 2026-12-10 (path limit): a coworker's copy in a long folder path lost every stacked button,
silently (Windows' 260-character limit; stacks are one folder deeper). The tester copy goes in a
short folder (e.g. `C:\FirmTools` or a short share path); `publish_beta.py` refuses a target that
would pass the limit and warns within 20 characters; About / Update warns when its own copy is too deep.

**D101 · 2026-12-10 · Icons are tiles in the panel's color.** Every button icon is a white Tabler
glyph on a rounded tile filling the square, colored by panel: Deploy blue `#185FA5`, Setup green
`#3B6D11`, Review violet `#534AB7`, Beta slate `#475569`. The same tile is used for `icon.png` and
`icon.dark.png`. Built by `tools/make_tiles.py`. Replaces D97's outline icons (glyphs unchanged).
Why (Dalton): next to MBI Tools' filled tiles the outline icons looked smaller and out of place; tiles
match their size and shape, while keeping the color that separates the panels, and read well on
Revit's light and dark themes.

**D102 · 2026-12-11 · Trial tools go in a second extension, `FirmToolsLab.extension`, tab "Firm Tools
Lab".** A tool still being tried out (first: Model Review, the all-in-one Review button) lives in
its own folder at the repo root with its own `lib/` package, and imports FirmToolsBeta's `lib/`
instead of copying it. It isn't published to testers (`publish_beta.py` copies FirmToolsBeta only).
When it passes its TESTING.md checks it moves into its FirmToolsBeta panel and is deleted from the lab.
Amends D99 (one extension) for development only: testers still get one extension.
Why (Dalton): a separate folder to test the all-in-one review without changing the beta tab
testers use.

**D103 · 2026-12-11 · CATALOG.md: a hand-written guide on top of a generated index.** The top half
(recipes per kind of tool, quick lookup by job, gaps and overlaps) is written by hand. The bottom half
(buttons → modules, every lib module with kind/tested/purpose/used-by, repeated code, every public
function with its first docstring line) is rebuilt from the code by `tools/make_catalog.py`, across
every `*.extension/lib`. `tests/test_catalog.py` fails when the generated half is out of date, so it
can't drift. Module docstrings are the source: keep their first paragraph accurate.
Why (Dalton): a catalog future tools can build from, readable by a person and by Claude.

**D104 · 2026-12-14 · Setup runners share public helpers; Project Info keeps its own loop.**
`modelsetup.runner.version_problem`, `open_target`, `linked_document_problem` (with `LINKED`,
`save_status`, `CHECK_ONLY`, `NO_CHANGES`) are the supported way for a Setup runner to check, open and
report on a model; nothing outside `runner.py` calls its private helpers. The linked-model message
names no tool. Every runner logs a failed `doc.Close`. A shared `change_models` loop is planned for
Shared Parameters, View Templates, Titleblocks, COBie Data and Parameter Groups (CATALOG.md gap 1);
Project Info is left out on purpose (links before host, unloads links, own open, ownership check).
Why (Dalton): the catalog showed the copies had drifted (wrong tool named, silent close failures).

**D105 · 2026-12-14 · View filters are a second job of the View Templates button, not a new button.**
The button first asks: copy view templates, or add view filters to view templates. The filters job
takes picked rule-based filters from a file or open model, copies the missing ones into each target
(CopyElements with the templates' keep-the-model's-own handler: a same-name filter is used as it is
and its rule differences reported, never changed), and adds them to the target's templates picked
by name (or every template that can take filters). Graphics come from one source template the user
picks, or none (visible, on, no overrides); patterns are matched by name and copied in when missing.
A filter already on a template is left (differences reported) unless the user asks to update it.
Same models picker, Check only, sync/save loop and report style as View Templates.
Code: `vfplan` (pure, tested), `viewfilters` (Revit), `vfrunner` (loop copied from `vtrunner`;
add it to the planned `change_models` list of D104). `viewtemplates` gains public `overrides_text`
and `copy_options` for it.
Why (Dalton): make View Templates more robust; often only a few filters are needed in a model's
own templates, and copying or replacing whole templates would overwrite their other settings.
Amended 2026-12-14 (first run): picking template names from the source and the open model found
none in the target (its templates have other names), so nothing was done. New first choice: pick
from each model's own templates as it opens (`vfrunner.run(choose=...)`); ticks are remembered by
name across models and runs (pyRevit config `vf_templates`). By-name and every-template remain.

**D106 · 2026-12-14 · View Templates (both jobs) open a model that's loaded as a link the way Revit's
"Open (and Unload)" does.** When opening a target gives back the loaded link (local files; cloud
models already open as their own document, seen in the 2025 cloud runs), `modelsetup.runner.unload_links_to` unloads every
loaded top-level link to it in the open models (workshared host: for this user only; otherwise
unloaded outright), and `reload_links` loads them again once the model is closed, whatever happened.
Nested links are left; such a model is still skipped with the linked-model message. Other Setup
runners keep skipping linked models until they get the same two calls (TASKS.md).
Why (Dalton, 2026-12-14): on a Revit 2023 local project, F and I were skipped because the open host
A links them; opening them by hand works with Open (and Unload), so the tool should do the same.

