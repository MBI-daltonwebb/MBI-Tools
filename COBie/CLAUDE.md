# COBie

How the firm deploys COBie on projects, including the VA's condensed requirement.
Status: planning. First code: `cobieplan.py` (pure planning logic) with tests.

## Start here
- PLAN.md: the approach, setup steps, VA profile, open issues, references.
- TASKS.md: what's next. Most open items need a check in Revit.
- The root CLAUDE.md still applies for naming and repo rules.

## Tools
- Ideate BIMLink: bulk fill by Excel round-trip
- Autodesk Interoperability Tools: COBie Extension (setup + export), Model Checker (validation)
- `ModelSetup.extension` Shared Parameters button: puts the COBie parameter set into every model (to confirm)
- `ModelSetup.extension` COBie Data button (built, unverified in Revit): fills classification and room values from the crosswalk. `cobieplan.py` (pure, tested), `cobiedata.py` and `cobierunner.py` (Revit API); settings `COBIE_*` in `modelsetup/config.py`; room lookup off until tested
- Not used: the Interoperability Tools' Shared Parameters Tool and Standardized Data Tool (Model Setup covers both)

## Rules
- One COBie parameter superset in every model. The VA is an export profile, never a second parameter set.
- Map existing native/firm parameters in the COBie Extension; don't duplicate them.
- Anything not yet confirmed in Revit is marked "to confirm" in PLAN.md and TASKS.md.
