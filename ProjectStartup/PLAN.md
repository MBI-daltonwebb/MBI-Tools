# Project Startup: Plan

## Purpose
When a project is won, set everything up from one page instead of by hand across five systems.
The page lists new projects coming from the ERP and Salesforce, shows what each one still needs
before it can be set up, and deploys each target with a preview first.

## Flow
```
Salesforce (opportunity) ─┐
                          ├─► Landing page (Power Apps) ──► Provisioning API (Azure Functions, Python)
ERP (project, PN) ────────┘      readiness per target          │
                                 preview → confirm             ├─► Teams            (Microsoft Graph)
                                                               ├─► Forma / ACC      (APS Admin + Data Mgmt)
                                                               ├─► Revit models     (Design Automation for Revit)
                                                               ├─► CAD seed files   (APS Data Mgmt upload)
                                                               ├─► ProjectWise      (WSG REST or Bentley cloud API, to confirm)
                                                               ├─► Bentley WorkSet  (with ProjectWise, to confirm)
                                                               └─► On-prem worker ──► File server folder
                                                                                    (and ProjectWise if on-prem)
                                 Deployment record per project (status, IDs, links, errors)
```

## Provisioners
Each target is a provisioner. It declares the fields it needs, which makes readiness something
the system works out. It finds or creates its target and records what it made.

| Target | Needs (draft, to confirm) | Depends on | How |
|---|---|---|---|
| File server folder | PN, name, office | none | Copy the template folder tree (on-prem worker) |
| Teams | PN, name, PM, members | none | Graph: team from a team template, channels |
| Forma / ACC project | PN, name, PM, address, project type | none | **Already built on the ERP side (unused so far).** Reuse it and read the project ID |
| Forma folders | ACC project | ACC project | ERP automation owns these (root D2/D25) |
| Revit models | disciplines, buildings, Revit version, templates | ACC folders | Design Automation for Revit (below) |
| CAD seed files | disciplines, CAD platform, version | ACC folders or PW work area | Copy, rename, upload |
| ProjectWise work area | Civil/Bentley flag, datasource, template | none | To confirm (hosting unknown) |
| Bentley WorkSet | Bentley products, WorkSet template | PW work area | WorkSet from template + seed DGNs |

Status per target: **Blocked** (lists the missing fields) → **Ready** → **Running** → **Done** / **Failed**.
"Ready to start up" for a project = every target that applies to it is Ready or Done.

## Design files: how each platform reaches its environment
- **Revit (ACC):** a real workshared cloud model can only be made by Revit (`SaveAsCloudModel`
  + `EnableCloudWorksharing`). An `.rvt` uploaded through the API is just a file in Docs.
  This goes through **Design Automation for Revit** (PS7). See "Revit via Design Automation" below.
  Until that works, the pyRevit tools (Create Models, Deploy, Link Models) are the manual path.
- **AutoCAD (ACC):** copy the seed `.dwg`/`.dwt`, rename it to the standard, and upload it with the
  Data Management API (storage → signed S3 upload → item). No desktop software needed. Writing project
  data into title blocks comes later (AutoCAD Design Automation).
- **Civil 3D:** in ACC, the same as AutoCAD plus the data-shortcut folders. In ProjectWise, upload
  into the work area with attributes. The Civil 3D managed workspace is set on the work area, not inside the file.
- **Bentley (MicroStation, OpenRoads…):** the project "environment" is mostly the **WorkSet**
  (project `.cfg` + `.dgnws`) rather than the files. Deploy = WorkSet from a template WorkSet (managed
  in ProjectWise if that's how it's set up) + seed DGNs renamed to the standard.

## Revit via Design Automation
Design Automation (APS, also called Revit Automation) runs Revit in Autodesk's cloud with a C# add-in
(an "app bundle"). Python plans the job; the add-in only carries it out (PS8).
The add-in is one core class (job JSON in, `result.json` out) with two thin entry points: Design Automation,
and a desktop Revit button for testing at work with your own ACC sign-in (PS9).

**Step 0 · Plan (Python, Azure Function).** Build the job from ERP/Salesforce data: models (discipline,
building, team template, name), ACC account/project GUIDs, the folder URN per building, Revit version.
Reuse `formadeploy` naming and `linkplan`. Same idea as the Deploy job file (root D10).

**Step 1 · Create (one work item per model, all in parallel).** Open the team template, fill in project info,
set up worksets as Create Models does (root D21), then `SaveAsCloudModel(accountId, projectId, folderUrn, name)`
and `EnableCloudWorksharing()` where needed. Output: `result.json` with the model's cloud GUID.

**Step 2 · Link (one work item per host, in parallel, after every Step 1 has finished).** Open the host cloud model
with link worksets closed (faster). For every other model: `ModelPathUtils.ConvertCloudGUIDsToCloudPath(...)`
→ `RevitLinkType.Create` + `RevitLinkInstance.Create`, Overlay, origin to origin, on its `LINK_<DISC>`
workset (root D19/D21). Then `SynchronizeWithCentral` with everything relinquished. Output: link report.

**Step 3 · Verify (Python, no Revit).** Through the Data Management API, check that each item exists and is a
workshared cloud model (extension type `items:autodesk.bim360:C4RModel`, to confirm). Fail loudly (root D9).

**What it needs**
- The APS app with the Design Automation API enabled. It's paid per processing time (billing to confirm with Autodesk).
- A 3-legged token passed as the `adsk3LeggedToken` work item argument, with the `code:all` scope.
  It comes from a real ACC user with access to the project. Which account, and its licence, to confirm.
- Revit engine versions in Design Automation that match the firm's Revit year. APS lists cloud model
  support for 2022–2024; check the newer versions.
- Team templates the work item can download (an APS storage bucket, or ACC with a token).
- C# build setup: .NET Framework 4.8 for Revit 2024 and earlier, .NET 8 for 2025+, plus the
  `DesignAutomationBridge` package.

**Risks (to prove in the spike)**
- `RevitLinkType.Create` with a cloud path has worked in desktop Revit since 2022. Inside Design Automation it's unconfirmed.
- `RevitLinkType.LoadFrom` on cloud links has reported "internal error"s. New projects don't need it (links are
  created fresh), but moving existing local projects to the cloud this way would.

## Unknowns that shape the build
- What the ERP is and what its ACC project automation does (template? folders? trigger?).
- ProjectWise: on-prem or Bentley-hosted, version, whether the REST gateway (WSG) is installed.
- Bentley: which products and versions, where the WorkSpace lives, which teams use it.
- Which system is the source of truth for each field (ERP or Salesforce).
- Power Platform licensing (the Salesforce connector is premium) and who supports the app.
- Design Automation cost per run and the current list of supported Revit versions.

## Links
- Decisions: [DECISIONS.md](DECISIONS.md) · Tasks: [TASKS.md](TASKS.md)
- Revit tools in use meanwhile: [../FormaDeploy.extension](../FormaDeploy.extension), [../PLAN.md](../PLAN.md)
