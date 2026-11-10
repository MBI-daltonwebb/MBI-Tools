# Revit → Forma Cloud Model Deployment — Plan

## Purpose
Bridge the gap between the ERP (Clarity) project setup and Revit: take a set of
local, already-linked Revit models, deploy them as Revit cloud models (worksharing in the cloud) into an
existing Forma/ACC folder with new names, and relink them in place.

## Scope decisions
- **Folders are NOT created here.** ERP automation owns folder structure. These
  tools only *find* existing folders.
- **Operator:** one Digital Delivery Lead (DDL) runs it. Single entry point, with a
  preview before anything is uploaded.
- **Hub ID:** hard-coded in config (value TBD; get it at work).
- **Future:** possible web trigger from Clarity. Keep core logic separate from the UI
  and driven by a job file (JSON) so a trigger could feed it later. Note: uploading to the cloud
  (`SaveAsCloudModel`) needs a running Revit session; whether a headless option
  (Design Automation) can do it must be verified before promising a trigger.

## Naming
Format: `PN{6-digit number}_{PROJECTNAME}_{YEAR}_{DISCIPLINE}`
Example: `PN123456_SANDBOX_2025_ARCH`

Discipline codes (the matching key): `ARCH`, `ELECT`, `INT`, `MECH`, `PLUMB`

Parse rule (project name may contain underscores, so the middle is greedy):
```
^PN(?P<pn>\d{6})_(?P<name>.+)_(?P<year>\d{4})_(?P<disc>ARCH|ELECT|INT|MECH|PLUMB)$
```
- Before parsing, strip junk suffixes: `_Central`, `_detached`, `_backup`, `_<username>`, `.rvt`.
- New name = same template with the new PN / name / year, same discipline.
- No match, or two models with the same discipline key → flag for the DDL; never guess.

## Pipeline
1. **Audit** — read the local folder; get each model's links (`TransmissionData`) and parse the discipline keys.
2. **Manifest (auto)** — old name → key → new name → ACC folder. The DDL reviews only flagged rows.
3. **Resolve folder** — hub (config) + project + folder path → folder URN using the Autodesk (APS) Data Management API.
   Fallback: paste the folder's ACC URL (`folderUrn=` param).
4. **Upload** — open each model detached, `SaveAsCloudModel(hub, project, folderUrn, newName)`,
   `EnableCloudWorksharing()`, record the cloud GUIDs from `GetCloudModelPath()`.
   Upload ALL models before any relinking.
5. **Relink in place** — in each cloud host, for each `RevitLinkType`: parse the key → look up
   the cloud model → `LoadFrom(cloudPath, worksetConfig)`. Keeps placement, overrides,
   and attachment/overlay type. Sync with central.
6. **Verify** — link health report: no remaining local/UNC paths, no "Not Found" links.

## Decided
- Platform: **pyRevit** (`FormaDeploy.extension`).
- `YEAR` = Revit version. New names take the running Revit's version, and older models upgrade on open.
- Region: **US**.
- The old tool's problem: models showed as cloud models with worksets but weren't actually workshared
  in the cloud. Every upload is now checked, fixed where possible, and confirmed with a sync.

- Multi-building: optional building name after the project name
  (`PN123456_SANDBOX_LIBRARY_2025_ARCH`). Buildings go by their actual names, so there's
  no pattern: the Digital Delivery Lead enters the job's building names, and only those
  are recognised in file names. Each building has its own Forma folder. Old names may
  not include the building, so the lead assigns models to buildings (pre-filled from
  names or subfolders). Links match by path first.

## Open questions
- Real hub ID (set `HUB_ID` in config).
- APS app approval (client ID + Custom Integration in ACC admin). Until then, use the paste-link option.
- Whether `SaveAsCloudModel` wants `.rvt` on the name (check on the first SANDBOX run).

## Later scripts (backlog)
Link health report, coordinate drift check, standard worksets, project info filler, grids/levels
copy-monitor, model health dashboard, local cache cleaner, relink after a move/rename, batch NWC/IFC export,
archive back to local.
