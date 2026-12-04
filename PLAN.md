# Revit → Forma Cloud Model Deployment — Plan

## Purpose
Bridge the gap between the ERP (Clarity) project setup and Revit: deploy a set
of local Revit models into an existing Forma/ACC folder with new names, then
link the selected cloud models within each building.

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

Discipline codes (the matching key): see `DISCIPLINES` in config.py (ARCH, ELECT, INT, MECH, PLUM, STRU, FIRE, TELE)

Parse rule (project name may contain underscores, so the middle is greedy):
```
^PN(?P<pn>\d{6})_(?P<name>.+)_(?P<year>\d{4})_(?P<disc>ARCH|ELECT|INT|MECH|PLUM|STRU|FIRE|TELE)$
```
- Before parsing, strip junk suffixes: `_Central`, `_detached`, `_backup`, `_<username>`, `.rvt`.
- New name = same template with the new PN / name / year, same discipline.
- No match, or two models with the same discipline key → flag for the DDL; never guess.

## Pipeline
1. **Audit** — read the local folder; get each model's links (`TransmissionData`) and parse the discipline keys.
2. **Manifest (auto)** — old name → key → new name → ACC folder. The DDL reviews only flagged rows.
3. **Resolve folder** — hub (config) + project + folder path → folder URN using the Autodesk (APS) Data Management API.
   Fallback: paste the folder's ACC URL (`folderUrn=` param).
4. **Upload** — for a source with Revit links, make a temporary copy and mark those references
   unloaded before opening it. Open detached with user worksets closed, remove its top-level
   Revit links, then `SaveAsCloudModel(hub, project, folderUrn, newName)`,
   `EnableCloudWorksharing()`, and record cloud GUIDs from `GetCloudModelPath()`. The source is
   never modified.
   Upload ALL models before creating links.
5. **Link in place** — in each cloud host, add Overlay links to every selected model in the
   same building that is not already linked. Cross-building, unticked, and outside-job links
   are not preserved. Sync with central.
6. **Verify** — Links and Coordinates (D85): no remaining local/UNC paths, no "Not Found" links,
   cloud worksharing set up.

## Decisions, tasks and test results
- Decisions: [DECISIONS.md](DECISIONS.md)
- Open work, open questions and the script backlog: [TASKS.md](TASKS.md)
- What's been confirmed in Revit: [TESTING.md](TESTING.md)
