# Decisions: Project Startup

Settled choices, so they aren't argued again. To change one, add a new entry that replaces it
("Replaces PS3") and mark the old one "Replaced by PS9". Newest at the bottom.
Numbered PS1… so they don't clash with the root D1… list.

**PS1 · 2026-11-10 · Landing page in Power Apps; provisioning logic in Python Azure Functions in this repo.**
An on-prem worker handles anything the cloud can't reach (file server, and ProjectWise if it's on-prem).
Why: fits Teams/M365. The logic stays as tested code in git rather than in flows.

**PS2 · 2026-11-10 · One provisioner per target; readiness is computed, never ticked by hand.**
Each provisioner declares the fields it needs. The page shows Blocked (with what's missing), Ready,
Running, Done or Failed. Every provisioner is find-or-create, and each project has one deployment record.
Why: the same reasons as the job file (root D10). Safe to rerun, and you can always see what was made.

**PS3 · 2026-11-10 · Preview, then one person confirms, before anything is created.**
Same rule as root D3. Who that person is is still open (TASKS).

**PS4 · 2026-11-10 · Don't rebuild what the ERP already creates.** The ERP side can already create
ACC projects (not in use yet). The portal reuses that and reads the project ID. Root D2/D25 still apply
to ACC folders. Why: one owner per thing; nothing gets created twice.

**PS5 · 2026-11-10 · Revit goes unattended through Design Automation for Revit.** Replaced by PS7. The pyRevit tools
stay as the manual path until a spike proves it (template → worksets → `SaveAsCloudModel` →
`EnableCloudWorksharing` into a sandbox folder). Why: the goal is automation. APS documents cloud model
saves in Design Automation since Revit 2022. Root D21 still applies: templates are a starting point and are never deployed as-is.

**PS6 · 2026-11-10 · Lives in this repo as `ProjectStartup/`.** It reuses the naming and discipline
code from FormaDeploy. It can move to its own repo if IT takes it over.

**PS7 · 2026-11-10 · Design Automation is THE route for Revit: creating the models and linking them.** Replaces PS5.
New projects: template → workshared cloud model → links between models, all in Design Automation (PLAN steps 0–3).
The pyRevit tools are for setting up models by hand in the meantime, not the long-term path. If the spike shows
linking can't run in Design Automation, record that here and decide again; don't quietly fall back.
Why: the team wants project setup automated, with no Revit desktop in the loop.

**PS8 · 2026-11-10 · Python plans; the C# add-in only does what the job says.** Naming, link plan, folder lookup
and verification live in Python (reusing `formadeploy`). The Design Automation add-in takes a JSON job,
does exactly that, and returns `result.json`. Why: the logic stays unit-testable without Revit, and there's one
set of naming rules for pyRevit and the cloud.

**PS9 · 2026-11-10 · Test the Revit steps in desktop Revit before Design Automation.** Two stages:
(1) The SANDBOX run of Deploy → Link Models (cloud) is the first check (Create Models was dropped in root D95), because the pyRevit tools
make the same API calls (`SaveAsCloudModel`, `EnableCloudWorksharing`, `ConvertCloudGUIDsToCloudPath`,
`RevitLinkType.Create`). (2) The C# add-in is one core class (job JSON in, `result.json` out) with two thin
entry points: Design Automation, and a desktop Revit button that runs with the user's own ACC sign-in.
Why: proves the Revit API part at work before the APS app and token exist. Only the token, engine version,
headless behaviour and cost need Design Automation itself.
