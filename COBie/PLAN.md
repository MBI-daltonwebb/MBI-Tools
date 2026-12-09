# COBie Deployment Plan

**Toolset:** Ideate BIMLink · Autodesk Interoperability Tools (COBie Extension, Model Checker) · Model Setup → Shared Parameters (linked-model parameter deployment) and COBie Data (built, unverified in Revit: classification + room values)

**Who fills what:** values that follow a rule (OmniClass from a SEPS code or JSN, the room an element sits in) come from the COBie Data button. Values people type or review (type data, manufacturer/model, contractor fields, project-specific notes) go through BIMLink. Not used: the Interoperability Tools' Shared Parameters Tool and Standardized Data Tool; Model Setup covers both.

## Core approach

Deploy **one superset of COBie parameters into every model at kickoff**. Stage the *filling in and checking* of data across the project timeline, not the parameters themselves. Treat the VA requirement as a **filtered export profile** on top of that superset, not a separate parameter set.

## Setup

1. **One master parameter set**
   - Use the COBie Extension's own shared parameters so export mapping works with no extra setup.
   - Where a native or firm parameter already exists (Mark, Room Number, Manufacturer, Model), **map it** in the Extension instead of duplicating it. Duplicate parameters drift apart and are the most common cause of COBie QC failures.

2. **Deploy once with Model Setup**
   - Add the COBie shared parameter file to a Model Setup `.json` and push it at model creation to every discipline model, bound to the correct categories.
   - Having the parameters present from day one costs almost nothing. Adding them mid-project is where things break.

3. **Responsibility matrix in the BEP** (this is where the efficiency comes from)
   - **Design team:** Facility, Floor, Space, Zone, Type, System, Component names and locations
   - **Contractor:** Manufacturer, Model, Serial number, Warranty, Installation date
   - Don't spend design hours chasing construction-phase data the design team doesn't own.

4. **Fill data with BIMLink, export with the Extension**
   - One BIMLink link template per stage
   - Type data done as a bulk Excel round-trip, once per type
   - COBie Extension for Facility/Floor/Zone/System setup and the export itself

5. **VA as a profile**
   - The VA condensed set appears to be the *VA FM Data (Data requirements for Facility Management)* spreadsheet on WBDG (to confirm against the contract).
   - Build it as **one export setup + one BIMLink template** covering only the required fields.
   - Confirm which revision the contract cites (the WBDG copy is dated 2016-11-10).

6. **Check at every stage gate**
   - Run Model Checker COBie rule sets before each submittal, not just at closeout.
   - Start from a checkset in the Model Checker Public Library (Setup → Public Library) if one covers COBie (to confirm in Revit); add VA checks with the Configurator. No VA-specific checkset is known.
   - Model Checker Automation (an XML run file) can run checksets across models in batch.

## COBie Data button (Model Setup; built, unverified in Revit)

Fills rule-based values across the job's models, the same way Project Info writes to linked models (open, change only what differs, sync and relinquish, Check only first).

1. **Crosswalk CSV** (one for the firm; also feeds the ACC classification import; starting files in `COBie/classifications/`): `Source` (SEPS/JSN), `Code`, `OmniClass`, `OmniClass Name`, `VA Scope`, `Status`. Only `Approved` rows are used. `Proposed` rows (from a person or the in-house agent) wait for review. A code approved two different ways is left out and reported.
2. **Rooms:** SEPS room code → OmniClass 13 → `COBie.Space.Category` as `Code: Name`.
3. **Components:** room found in the architectural link → `COBie.Component.Space` (room number) and the room GUID; JSN → OmniClass 23 → `COBie.Type.Category`, written once per type. Instances of one type with different JSNs are reported, not guessed.
4. **Never overwrites:** a different value already there is reported and kept (an overwrite option exists for a deliberate rerun).
5. **Outputs:** an edits CSV (element, instance/type, parameter, old, new) and an exceptions CSV (no code, unmatched code, no room, type conflict, kept value, parameter missing). The exceptions CSV is what the agent reviews to propose new crosswalk rows.
6. **VA scope:** each classified element is flagged in or out of the VA FM Data v1.0 scope, for the VA export profile.

Parameter names are defaults in `cobieplan.DEFAULT_FIELDS` and are to confirm against the COBie Extension's shared parameter file. The room-GUID parameter name is a placeholder.

Room lookup (to confirm in Revit): when the runner opens an MEP model, rooms in the model and its loaded links become zones (boundary loops + height range) and each element is matched with the rooms extended the way dRofus does it: up into the plenum (`COBIE_ROOM_EXTEND_TOP_FT`, 4 ft), down below the floor line (`_BOTTOM_FT`, 1 ft) and out past the boundary into walls (`_SIDE_FT`, 2 in: under half of a 6 in wall, so rooms on either side never overlap). Floors stop the up/down growth where rooms are stacked: the lower room grows up only to just under the upper room's floor line, the upper room grows down only to the lower room's top (plenum belongs below, slab above). Inside a real room wins; then the closest extended room; an element equally close to two rooms (wall centre) gets none and is listed. Matches that needed an extension are written and also listed in the exceptions CSV to check. Logic in `roomzone.py` (pure, 14 tests); Revit side in `cobiedata.RoomFinder`. Revit can read rooms across links, but the elements still have to reach the room's volume: that's what the extensions are for.

## Full sequence

**Once for the firm**
1. SP File Editor: the COBie Extension's shared parameter file, plus VA fields with no COBie column (e.g. room GUID).
2. Model Setup `.json` for the COBie superset (categories, instance/type, group).
3. Crosswalk CSV (SEPS -> OC13, JSN -> OC23), Approved rows, started from `COBie/classifications/`.
4. COBie Extension setup: field-to-parameter mapping, VA export profile.
5. Model Checker checkset: COBie + VA checks.

**Each project**
1. Forma Deploy: create and link the models.
2. Shared Parameters button with the COBie `.json` on every model (Check only first). COBie Data never creates parameters; a missing one is reported.
3. SEPS data into the model: room codes on Rooms, JSN on equipment. **Open:** which tool (BIMLink, SEPS2BIM import, or JSN already in the VA equipment families).
4. COBie Data button: Check only, review the edits and exceptions CSVs, then run for real (writes and syncs).
5. Exceptions loop: the in-house agent proposes crosswalk rows for unmatched codes, a person approves, rerun step 4.
6. BIMLink: people-entered and reviewed fields at each stage.
7. Model Checker at each stage gate.
8. COBie Extension export per model; merge if needed; VA profile; transform to the Appendix 3 PFD/PRC workbook.

Later option: COBie Data runs the saved setup `.json` first in the same pass, if two buttons gets tedious.

Built 2026-12-08: `cobiedata` (read, room lookup, write), `cobierunner`, the button on the Parameters panel; settings in `modelsetup/config.py` (`COBIE_*`). The room lookup is off (`COBIE_ROOM_LOOKUP = False`) until a TESTING.md entry confirms links load and rooms are found; until then only OmniClass categories are filled. Code parameters (`COBIE_ROOM_CODE_PARAM = "Room Code"`, `COBIE_JSN_PARAM = "JSN"`) are to confirm.

### VA field mapping finding (2026-12-08): OmniClass 13 is an Attribute, not Space.Category

VA FM Data v1.0, sheet 2.2: Space.Category is **OmniClass Table 14** (Maximo `VA_OMNI_14`, form), and the Table 13 functional use is a COBie **Attribute** with Maximo ID `VA_OMNI_13`. Sheet 3.2: Type.Category is OmniClass 23 (`VA_OMNI_23`), as planned.

- `cobieplan.DEFAULT_FIELDS["room_category"]` is `COBie.Space.Category`. That suits standard COBie (Table 13 there), but for the VA the OmniClass 13 value belongs in the parameter exported as the `VA_OMNI_13` Attribute, and Space.Category needs a Table 14 value.
- Settled by D96: OmniClass 13 goes in standard `COBie.Space.Category`; the VA conversion at export fills the `VA_OMNI_13` attribute from it. Still open: And where does OmniClass 14 come from (no source yet)?

## Past COBie Extension setup: `2023 Cobie Setup.xml` (found 2026-12-08)

Reference only: its custom mappings aren't adopted (D96).

An earlier firm setup file for the COBie Extension (Revit 2023, dated 2025-03-18). Not kept in the repo (it holds a person's contact details). What it shows:

- **Location (Room or Space):** each category is set to Room or Space; MEP equipment mostly Room, but Lighting Fixtures/Devices, Walls, Floors and Furniture are set to Space. Rooms, Spaces and families are found by bounding box. The Extension only finds a Room or Space that is in the same model, so MEP models without Spaces get no Component.Space.
- **`COBie.Component.Space` is mapped to a parameter of the same name.** That is the parameter the COBie Data button writes the room number to, so the room lookup through the arch link fills exactly what this setup exports. To confirm in Revit: does the Extension's own update overwrite or blank that parameter when it finds no Room or Space?
- **Space.Category** reads the Room parameter `OmniClass`; **Type.Category** reads `Omniclass - Type`. Neither is `COBie.Space.Category` / `COBie.Type.Category`, the current `cobieplan.DEFAULT_FIELDS`.
- **VA fields already exist as parameters**, named "<attribute group> <attribute>": on Rooms `Functional Use OmniClass_Functional_Use` (the VA `VA_OMNI_13` attribute), `SEPS Dept Department`, `Criticality Criticality`, `Security Level Security Level`, the `Med Gas +`, `Red Power +`, `Environment +` groups; on components `Basic object + Bar Code ID` (mapped to Component.BarCode), `Installation + Installed Date` (InstallationDate), `Warranty Warranty Start`, `Service life Service life`.
- No room-code or JSN parameter appears in it.
- Also: `IDType` Mapped, `SystemCategory` OmniClass 21, components not listed in systems.

## Standard COBie first, VA at export (D96)

Models carry standard COBie as the COBie Extension sets it up out of the box (`COBie.Space.Category`, `COBie.Type.Category`, ...). Only VA fields that COBie hasn't got are added as extra parameters (the Maximo-ID attributes). The VA COBie / Appendix 3 deliverable is made at export by crosswalking the standard COBie export and combining the VA parameters. The 2023 setup's custom mappings (`OmniClass`, `Omniclass - Type`) are not adopted.

## Where each kind of VA space comes from (D96)

- Rooms (most of Table 13): architectural Rooms, classified by the COBie Data button from the SEPS room code.
- Exterior Wall Space, Interior Wall Space (13-15 11 00, 13-15 13 00) and Roof (13-69 11 00): wall and roof area schedules. The team doesn't draw Rooms or Areas for these.
- Exterior Parking (13-21 11 00) and Pedestrian Travel Spaces (13-69 25 00): Revit Areas, drawn and named.
- Open: how the schedule- and Area-based spaces join the export (rows added in the VA conversion, or Areas exported as spaces?).

## Open for discussion: which rooms the families are connected to

Writing to a family means working in the model the family is in (MEP, FP, ...), and many of those models have neither Rooms nor Spaces. Options:

1. **Read the architectural Rooms through the link (what the button does).** Nothing is copied or created; the room number and GUID come straight from the arch model, so they always match the Space records the arch model exports. Needs the arch model linked (and loaded) in each discipline model. Models with no arch link get "no room" for every element.
2. **MEP Spaces placed from the linked Rooms.** The Extension's Space setting then works, but every Space has to be kept matched to its Room (number, name, boundary) in every MEP model; Spaces drift from Rooms.
3. **Copy/monitor the Rooms into each model.** Duplicate Rooms to keep in sync; same drift risk, and duplicate Space records if exported.

**Component.Space must match Space.Name exactly.** COBie checks that each Component row's Space value is a Space.Name on the Space sheet (several spaces: comma-separated). The button writes the room *number*; the 2023 setup exported Space.Name from the Room *Name*, and its Space naming settings can also build names like Level_Name_Number_GUID. Pick one Space.Name convention for the arch export (room number is the usual COBie choice: unique, stable) and have the button write the same thing. Per-model exports only resolve once combined into one facility file (Open issue: linked models).

Proposal: option 1, with Spaces used only where a model already keeps them for engineering and their numbers match the arch Rooms. To decide together.

## Responsibility matrix (`COBie/VA FM responsibility matrix.csv`)

All 168 fields of VA FM Data v1.0 (sheets 2.2 Space, 3.2 Asset): COBie tab and column, Maximo ID, who provides it per the VA (AE / GC / VA), plus a proposed stage and how it's filled. Source for the BEP appendix (Word, firm template).

- Provided by (VA): AE 111, GC 22, VA 13, shared 21, not stated 1.
- Proposed filling: BIMLink design template 124, contractor 24, owner supplies 12, COBie Extension setup 3, COBie Data button 3 (OmniClass 13, OmniClass 23, component room), Revit room 1, open 1 (OmniClass 14).
- Which fields apply to which classes comes from sheets 2.1 and 3.1 (the "+" groups); the matrix is per field.
- Stage and "filled with" are proposals to review, not decisions.

## Classification files (`COBie/classifications/`)

- `OmniClass Table 13 Spaces - ACC Import.xlsx`, `OmniClass Table 23 Products - ACC Import.xlsx`: full OmniClass 2012 tables in the ACC Forma classification import layout (one sheet, code in its level's column, name last).
- `VA COBie Table 13 Spaces - ACC Import.xlsx`, `VA COBie Table 23 Products - ACC Import.xlsx`: only the codes in the VA FM Data v1.0 scope (a scoped code brings its whole subtree; parents kept so the tree is valid).
- `OmniClass to VA COBie Crosswalk.xlsx`: every code with its COBie `Code: Name` string, whether it's in the VA scope, and which VA scope row it inherits its attribute groups from. Notes sheet has the source and rules.
- `VA COBie Crosswalk Starter.csv`: the crosswalk CSV to fill. One row per VA-scoped OmniClass 13 (Source SEPS) and 23 (Source JSN) class, no hierarchy-only parents; Code and Status blank. Fill the code, copy a row when several codes share a class, set Status. Made by `python tools/make_crosswalk_csv.py` (won't overwrite an existing file). A row with a code but no Status is reported and not used.
- Source: a public OmniClass 2012 dataset (Graphisoft ARCHICAD classification), not CSI's file. Replace with CSI's file if the firm has the license, then re-check the VA subset.

## Open issue: linked models

NIBS COBie requires **one COBie file per facility**. Spaces live in the architectural model, but MEP components have to reference those spaces.

- To confirm: can the COBie Extension resolve `Component.Space` through linked rooms in our Revit version?
- The COBie Data button sidesteps this by writing the room into a parameter the Extension maps.
- If per-model exports still need combining, add a merge step (Power BI, or a CPython script that combines the per-model exported workbooks).

## Skip

- A separate parameter set just for the VA
- Filling contractor-owned fields during design
- A custom classification scheme beyond what the owner requires

## References

- VA BIM Standards (WBDG): https://www.wbdg.org/va/bim-standards
- NIBS COBie v3 (NBIMS-US v4): https://nibs.org/nbims/v3/cobie/3-1/
- WBDG COBie overview: https://www.wbdg.org/bim/cobie
