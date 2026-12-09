# Tasks: COBie

Tag: `[work]` needs Revit / the office · `[home]` planning/building · `[you]` a decision only you can make.
Move items to Done with the date.

## Now: find out
- [ ] [work] Can the COBie Extension resolve `Component.Space` through linked rooms in our Revit version? Log the result in root TESTING.md
- [ ] [work] Which VA FM Data revision do current VA contracts cite?
- [ ] [work] Can Model Setup bind the COBie Extension's shared parameter file to the right categories as-is?
- [ ] [work] Confirm the parameter names in `cobieplan.DEFAULT_FIELDS` against the COBie Extension's shared parameter file; pick the room-GUID parameter
- [ ] [work] Room lookup: when the runner opens an MEP model, does its arch link load (`GetLinkDocument` not None)? Do room boundaries (`GetBoundarySegments`) come back from the link document? Try the extended-room match on equipment, ceiling-hosted families and wall-mounted devices. Log in root TESTING.md
- [ ] [work] Model Checker Public Library: is there a COBie checkset to start from?
- [ ] [work] What SEPS data does the VA hand over: does it already carry OmniClass 13 (`VA_OMNI_13`)?

## Next: build
- [ ] [work] COBie Data, first run: Check only on one ARCH and one MECH model with a few Approved crosswalk rows; review the edits and exceptions CSVs (open checks in root TESTING.md)
- [ ] [work] Confirm `COBIE_ROOM_CODE_PARAM` ("Room Code") and `COBIE_JSN_PARAM` ("JSN") against the VA SEPS data and equipment families; pick `COBIE_ROOM_GUID_SOURCE_PARAM`
- [ ] [work] After the room-lookup TESTING.md entry: set `COBIE_ROOM_LOOKUP = True`, tune `COBIE_ROOM_EXTEND_TOP_FT` / `_BOTTOM_FT` / `_SIDE_FT` against the exceptions CSV (room found only by extending it)
- [ ] [you] OmniClass 14 (VA Space.Category): where does it come from?
- [ ] [you] Space.Name convention for the arch export (room number proposed); the button's Component.Space value must match it exactly
- [ ] [work] Export one ARCH + one MECH model with the COBie Extension after COBie Data: does each Component row show the Space value, and does it match a Space.Name once combined?
- [ ] [you] Which rooms families connect to: linked arch Rooms (proposed), MEP Spaces, or copied Rooms? (PLAN.md, Open for discussion)
- [ ] [you] How the wall/roof schedule spaces and the named Revit Areas (parking, pedestrian) join the VA export
- [ ] [home] Wall and roof area schedules for 13-15 11 00 / 13-15 13 00 / 13-69 11 00 (fields, how they feed the VA conversion)
- [ ] [work] Area scheme and naming for Exterior Parking and Pedestrian Travel Areas
- [ ] [work] With the 2023 setup loaded: does the Extension's update overwrite or blank `COBie.Component.Space` on elements with no Room or Space?
- [ ] [you] Review the proposed Stage and Filled with columns in `VA FM responsibility matrix.csv`
- [ ] [home] BEP appendix in the firm's Word template from the reviewed matrix
- [ ] [you] Who approves Proposed crosswalk rows
- [ ] [work] Fill SEPS room codes and JSNs into `VA COBie Crosswalk Starter.csv` (from the VA SEPS data), set Status
- [ ] [you] How SEPS room codes and JSNs get into the models (BIMLink, SEPS2BIM import, or JSN built into VA equipment families)
- [ ] [home] Model Setup `.json` for the COBie parameter set
- [ ] [work] BIMLink link templates, one per stage
- [ ] [work] VA export profile (COBie Extension setup + BIMLink template)
- [ ] [work] Model Checker COBie rule set
- [ ] [you] If linked spaces don't resolve: merge step in Power BI or a script?

## Done
- [x] [home] Crosswalk CSV starter: `COBie/classifications/VA COBie Crosswalk Starter.csv` (691 SEPS, 1,902 JSN rows, Code/Status blank) from `tools/make_crosswalk_csv.py`; `cobieplan.starter_rows`, rows with a code but no Status reported (2026-12-04)
- [x] [home] `cobieplan.py`: crosswalk loading and edit/exception planning, 18 unit tests (2026-12-04)
- [x] [home] Responsibility matrix: `COBie/VA FM responsibility matrix.csv`, 168 VA FM Data v1.0 fields with COBie tab/column, Maximo ID, VA owner, proposed stage and filling (2026-12-08)
- [x] [home] COBie Data button: `cobiedata`, `cobierunner`, button on the Parameters panel, edits/exceptions CSVs to Downloads, Check only, keep/replace existing values; room lookup built but off until tested; 27 cobieplan tests (2026-12-08)
- [x] [you] OmniClass 13 for the VA and the 2023 setup's mappings: standard COBie in the models, VA at export (D96) (2026-12-09)
- [x] [home] Room lookup: 2 in side extension, floors stop up/down growth for stacked rooms; 20 roomzone tests (2026-12-09)
