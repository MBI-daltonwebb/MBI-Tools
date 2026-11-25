# COBie

How the firm deploys COBie on projects, including the VA's condensed requirement.
Status: planning. No code yet.

## Start here
- PLAN.md: the approach, setup steps, VA profile, open issues, references.
- TASKS.md: what's next. Most open items need a check in Revit at work.
- The root CLAUDE.md still applies for naming and repo rules.

## Tools
- Ideate BIMLink: bulk fill by Excel round-trip
- Autodesk Interoperability Tools: COBie Extension (setup + export), Model Checker (validation)
- `ModelSetup.extension` Shared Parameters button: puts the COBie parameter set into every model (to confirm)

## Rules
- One COBie parameter superset in every model. The VA is an export profile, never a second parameter set.
- Map existing native/firm parameters in the COBie Extension; don't duplicate them.
- Anything not yet confirmed in Revit at work is marked "to confirm" in PLAN.md and TASKS.md.
