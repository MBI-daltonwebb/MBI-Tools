# Firm scripts

Revit/BIM automation for the firm, built as pyRevit extensions. Developed at home,
tested at work in Revit.

## Start here
- TASKS.md: what's next. Tick items off and add new ones as you go.
- DECISIONS.md: settled choices. Don't change them silently; add a new entry that replaces the old one.
- CATALOG.md: what already exists to reuse, recipes for new tools, known gaps. Read before a new button.
  Its bottom half is generated: run `python tools/make_catalog.py` after adding or changing a lib module.
- REVIT-VERSIONS.md: API differences between Revit years and how the code handles each (D34).
  Add a row when a new Revit changes something we use. `tools/check_revit_api.py` (run by the
  unit tests) flags removed/renamed API in the code; mark handled lines `# api-ok: <why>`.
- TESTING.md: results from work, newest first. Read the latest entry before changing code.
  When logging a result, also tick (or annotate) the matching "Open checks" items in the same edit.
  A tool's status comes from its dated entries; unticked open checks don't mean it was never run.

## Layout
- `FirmToolsBeta.extension/` — the one pyRevit extension (D99): tab **Firm Tools Beta**, panels
  Deploy / Setup / Review (D97), plus a **Beta** panel at the far left with About / Update (D100). One `lib/` holding three packages; pyRevit puts `lib/` on the path,
  so they import each other directly (`shared.py` in modelaudit/modelsetup is only a fallback).
  Testers get a copy published to a shared folder by `tools/publish_beta.py` (README.md "Tester copy"), not the repo.
  - `Firm Tools Beta.tab/<Panel>.panel/` — the large button directly in the panel, the rest in
    `<Panel>N.stack/` folders (max three each). Order in each `bundle.yaml` `layout:`. Stacked buttons
    use a one-line `__title__` (short label); large buttons two lines. Icons: white Tabler glyph on a
    tile colored by panel (Deploy blue, Setup green, Review violet, Beta slate), from `tools/make_tiles.py` (D101).
    `script.py.py` is UI only; logic lives in lib. Keep the `script.py.py` name: pyRevit at work
    does not pick up `script.py` (D18).
  - `lib/firmtools/` — extension-wide, pure (unit-tested): `version` (stamp, loaded vs published) and
    `publish` (copy/delete plan) for the About / Update button, `startup.py` and `tools/publish_beta.py` (D100).
  - `lib/formadeploy/` — Deploy: local linked models to Forma as workshared cloud models, rename,
    relink. Design in PLAN.md. `config naming manifest aps log` are pure Python (unit-tested);
    `linkplan upgrade translateplan translatereport folderplan` are pure too; `ui` wraps pyRevit checklists (ticked boxes only); `revit_utils audit creator deploy relink linker report runner upgrader translator folderdeploy folderrunner` use the Revit API.
    Deploy to Folder (D94) = Deploy Models with local centrals instead of Forma.
  - `lib/modelaudit/` — Review: read-only standards audit of local or Forma models → CSVs →
    comparison dashboard. Replaces the Dynamo `reference/dynamo/File review.dyn`. Docs in `docs/model-audit-*.md`.
    `inventories csvio dashboard sources formafolder linkcheck warncheck exportplan exportjob upgradeqa upgradereport` are pure (unit-tested);
    `collect opener runner ui picker linkcollect linkpin linkrunner warncollect warnrunner exporter exportrunner exportjobrun exportschedule upgradecollect upgraderunner`
    use Revit/pyRevit. `picker` (which models: open, folder, Forma, job file, linked) is shared with Setup.
  - `lib/modelsetup/` — Setup: put standards into models (writes and syncs). Shared Parameters:
    shared param file → setup `.json` → open model / folder / Forma models.
    `spfile spsetup spplan config piplan vtplan famplan cobieplan roomzone tbplan` are pure (unit-tested); `params runner
    projinfo pirunner viewtemplates vtrunner famedit famrunner titleblocks tbrunner cobiedata cobierunner` use the Revit API. Project Info button: Project Information across linked models. COBie Data button: OmniClass and room values from the COBie crosswalk (see `COBie/`).
- `FirmToolsLab.extension/` — trial tools not yet for testers (D102), tab **Firm Tools Lab**; imports
  FirmToolsBeta's `lib/`. Now: Model Review (`lib/reviewall/`), the all-in-one Review button. See its README.md.
- `HOWTO.md` — user guide for every button, by panel; update it when a button's steps change.
- `guides/` — detailed walkthrough per button (`<slug>/guide.md`, `shots.md`, `img/`), built to Word
  (firm template) and OneNote HTML by `tools/build_guides.py` (CPython 3 + python-docx). Plan in
  GUIDES.PLAN.md. Word/OneNote are published copies: edit the repo, then rebuild.
- `tests/` — `python -m unittest discover tests` (no Revit needed).
- `ProjectStartup/` — planning: landing page (Power Apps) + Azure Functions provisioners that set up
  file server, Teams, Forma/ACC, ProjectWise and design template files from ERP + Salesforce.
  Has its own CLAUDE.md, PLAN.md, TASKS.md, DECISIONS.md (PS1…).
- `COBie/` — planning: COBie deployment (BIMLink, COBie Extension, Model Setup), incl. the VA profile.
  Has its own CLAUDE.md, PLAN.md, TASKS.md.

## Rules
- pyRevit code (`*.extension/`) must run in IronPython 2.7 AND CPython 3: no f-strings, use `.format()`,
  `io.open(..., encoding="utf-8")`, import .NET (`clr`) inside functions in pure modules.
- One codebase for every Revit version, Revit 2023 and newer (the firm is on 2023; D34). No per-version
  copies. Check the running Revit for API that changed: `revit_utils.id_value` for ElementId
  (`.Value` is 2024+), no top-level import of `BuiltInParameterGroup` (removed in 2025).
- Keep the Revit API out of pure modules so they stay testable.
- Every `forms.CommandSwitchWindow.show` gets a `title=` (`"Firm Tools"` unless the button has its own):
  without one, pyRevit 7 under IronPython (Revit 2023) logs "Missing WPF resource key
  'pyRevit.DefaultWindowTitle'" in the output window.
- New tool = a new button in the panel it belongs to (Deploy / Setup / Review) of `FirmToolsBeta.extension`;
  its code in the matching `lib/` package. Add it to HOWTO.md, `tools/make_tiles.py` (icon) and the panel `layout:`.
- Never commit `.rvt` files, `_forma_deploy_job.json`, logs, or APS credentials.
- Names: `PN######_NAME[_BUILDING]_YEAR_DISC`; YEAR = Revit version; DISC in
  ARCH/ELECT/INT/MECH/PLUM/STRU/FIRE/TELE (list in config.py); buildings are free-form names entered per job.
- Things that can only be confirmed in Revit are marked unverified in TESTING.md;
  don't claim they work until a test entry says so.
