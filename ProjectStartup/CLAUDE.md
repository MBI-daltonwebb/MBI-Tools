# Project Startup

A landing page plus provisioners that take a new project from the ERP and Salesforce and set up
everything it needs: file server folder, Teams, Forma/ACC, ProjectWise (where it applies), and
the design template files (Revit, AutoCAD/Civil 3D, Bentley) in their environments.
Status: planning. No code yet.

## Start here
- PLAN.md: design, provisioners, readiness rules, how each design platform is deployed.
- TASKS.md: what's next. Most open items are questions for IT / admins at work.
- DECISIONS.md: settled choices, numbered PS1, PS2… (the root DECISIONS.md uses D1…).
- The root CLAUDE.md still applies for naming and repo rules.

## Layout (planned, none of it exists yet)
- `functions/`: Azure Functions (Python 3), one provisioner per target, plus readiness checks.
- `worker/`: on-prem worker for things the cloud can't reach (file server, on-prem ProjectWise).
- `revit_automation/`: C# app bundle for Design Automation for Revit (pyRevit can't run there).
- `powerapp/`: exported Power Apps solution (the landing page).
- `tests/`: unit tests with no live services (`python -m unittest discover ProjectStartup/tests`).

## Rules
- Python here is CPython 3 only (not pyRevit). If it reuses `FirmToolsBeta.extension/lib/formadeploy`
  modules (naming, discipline codes), those modules keep their IronPython rules. Don't copy them.
- Every provisioner is find-or-create: running it twice never duplicates anything.
- Every provisioner has a preview (dry run) and writes its result to the project's deployment record.
- Readiness is computed from data, never ticked by hand (PS2).
- Secrets (APS, Graph, Salesforce, ProjectWise) live in Azure Key Vault. Never commit them or `local.settings.json`.
- Anything not yet confirmed at work is marked "to confirm" in PLAN.md and TASKS.md.
