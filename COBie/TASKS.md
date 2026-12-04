# Tasks: COBie

Tag: `[work]` needs Revit / the office · `[home]` planning/building · `[you]` a decision only you can make.
Move items to Done with the date.

## Now: find out
- [ ] [work] Can the COBie Extension resolve `Component.Space` through linked rooms in our Revit version? Log the result in root TESTING.md
- [ ] [work] Which VA FM Data revision do current VA contracts cite?
- [ ] [work] Can Model Setup bind the COBie Extension's shared parameter file to the right categories as-is?
- [ ] [work] Confirm the parameter names in `cobieplan.DEFAULT_FIELDS` against the COBie Extension's shared parameter file; pick the room-GUID parameter
- [ ] [work] Room lookup: when the runner opens an MEP model, does its arch link load (`GetLinkDocument` not None)? Try point-in-room on piping and ceiling-hosted families. Log in root TESTING.md
- [ ] [work] Model Checker Public Library: is there a COBie checkset to start from?
- [ ] [work] What SEPS data does the VA hand over: does it already carry OmniClass 13 (`VA_OMNI_13`)?

## Next: build
- [ ] [home] COBie Data button (stub only until the room-lookup TESTING.md entry): Revit reader (elements, codes, room from arch link), writer, CSV reports, Check only; update HOWTO.md
- [ ] [you] Who approves Proposed crosswalk rows
- [ ] [work] Fill SEPS room codes and JSNs into `VA COBie Crosswalk Starter.csv` (from the VA SEPS data), set Status
- [ ] [you] How SEPS room codes and JSNs get into the models (BIMLink, SEPS2BIM import, or JSN built into VA equipment families)
- [ ] [home] Responsibility matrix (field × stage × owner) as a BEP appendix
- [ ] [home] Model Setup `.json` for the COBie parameter set
- [ ] [work] BIMLink link templates, one per stage
- [ ] [work] VA export profile (COBie Extension setup + BIMLink template)
- [ ] [work] Model Checker COBie rule set
- [ ] [you] If linked spaces don't resolve: merge step in Power BI or a script?

## Done
- [x] [home] Crosswalk CSV starter: `COBie/classifications/VA COBie Crosswalk Starter.csv` (691 SEPS, 1,902 JSN rows, Code/Status blank) from `tools/make_crosswalk_csv.py`; `cobieplan.starter_rows`, rows with a code but no Status reported (2026-12-04)
- [x] [home] `cobieplan.py`: crosswalk loading and edit/exception planning, 18 unit tests (2026-12-04)
