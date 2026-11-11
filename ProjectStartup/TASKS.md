# Tasks: Project Startup

Tag: `[work]` needs the office / IT / admins · `[home]` planning/building · `[you]` a decision only you can make.
Move items to Done with the date. Big decisions go in DECISIONS.md.

## Now: find out (blocks the design)
- [ ] [work] ERP: which system is it, and what does its ACC project automation do? (ACC template used,
      folders created, what triggers it, can the portal call it or read its output?)
- [ ] [work] ACC: does the project template the ERP uses carry folders and seed files? (If it carries
      seed files, CAD setup may only need renaming.)
- [ ] [work] ProjectWise admin: on-prem or Bentley-hosted? Version? Is WSG (REST) installed? Managed
      workspaces in use? Which teams put Civil 3D in ProjectWise?
- [ ] [work] Bentley users: which products and versions, where the WorkSpace/WorkSets live, managed in ProjectWise or not
- [ ] [work] IT: Power Platform licences (premium connectors), Azure subscription, Key Vault, who supports the app
- [ ] [work] IT/ACC admin: APS app approval (also on the root TASKS list); add Design Automation to the request

## Now: Design Automation for Revit (PS7)
- [ ] [work] First check (PS9): root SANDBOX run of Create Models → Deploy → Link Models (cloud).
      If cloud links are created, the Design Automation linking step is very likely to work; log it in root TESTING.md
- [ ] [work] APS app: Design Automation API enabled + billing (who pays, how it's charged)
- [ ] [work] Pick the ACC account the 3-legged token comes from (service user?) and confirm its licence and project access
- [ ] [work] Which Revit year(s) the firm is on; check those engines are offered in Design Automation
- [ ] [work] Where the team templates live, and whether they're `.rvt` or `.rte`
- [ ] [home] Set up the C# build (Visual Studio / .NET SDK, `DesignAutomationBridge`); home has .NET runtimes 6/8/10 but no SDK yet: install the .NET 8 SDK
- [ ] [home] Build the add-in as one core class + two entry points (Design Automation, desktop button) (PS9)
- [ ] [work] Run the add-in's desktop button on SANDBOX (needs the add-in installed in the user Revit add-ins folder; check IT allows it)
- [ ] [home] Spike 1 (Design Automation): one template → workshared cloud model in a SANDBOX folder (Step 1); record run time and cost
- [ ] [home] Spike 2: two cloud models link to each other in Design Automation (Step 2), Overlay, on LINK_ worksets
- [ ] [home] Spike 3: Python checks the results with the Data Management API (Step 3)
- [ ] [home] Log the spike results in a new ProjectStartup/TESTING.md

## Next
- [ ] [home] Draft the readiness fields per provisioner as data (one file), then review with PMs/IT
- [ ] [you] Who presses Deploy on the page: DDL, PM, or a project setup coordinator?
- [ ] [you] For each field (disciplines, buildings, team, address), which is the source of truth: ERP or Salesforce?
- [ ] [you] CAD/Bentley file names: does `PN######_NAME[_BUILDING]_YEAR_DISC` apply, and what is YEAR for DWG/DGN?
- [ ] [home] First provisioner to build: CAD seed files → ACC (Data Management upload; reuse `formadeploy/aps.py` auth)
- [ ] [home] Teams provisioner (Graph, team template)
- [ ] [home] File server provisioner + on-prem worker

## Backlog
- ProjectWise work area provisioner (after hosting is known)
- Bentley WorkSet provisioner
- Stamp PN/name into title blocks (Revit project info, AutoCAD Design Automation)
- Status back to the ERP/Salesforce (links to the Team, ACC project and work area)
- Closeout: archive and lock down all targets
- Moving existing local linked projects to the cloud in Design Automation (needs `LoadFrom` on cloud links, which has reported errors)

## Done
- 2026-11-10 · Plan, decisions PS1–PS6, task list
- 2026-11-10 · Design Automation chosen for Revit (PS7, PS8); pipeline in PLAN.md
- 2026-11-10 · Desktop-first testing of the Revit steps (PS9)
