# COBie Deployment Plan

**Toolset:** Ideate BIMLink · Autodesk Interoperability Tools (COBie Extension, Model Checker) · Model Setup → Shared Parameters (linked-model parameter deployment) and COBie Data (planned: classification + room values)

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
   - Start from a checkset in the Model Checker Public Library (Setup → Public Library) if one covers COBie (to confirm at work); add VA checks with the Configurator. No VA-specific checkset is known.
   - Model Checker Automation (an XML run file) can run checksets across models in batch.

## COBie Data button (planned, Model Setup)

Fills rule-based values across the job's models, the same way Project Info writes to linked models (open, change only what differs, sync and relinquish, Check only first).

1. **Crosswalk CSV** (one for the firm; also feeds the ACC classification import; starting files in `COBie/classifications/`): `Source` (SEPS/JSN), `Code`, `OmniClass`, `OmniClass Name`, `VA Scope`, `Status`. Only `Approved` rows are used. `Proposed` rows (from a person or the in-house agent) wait for review. A code approved two different ways is left out and reported.
2. **Rooms:** SEPS room code → OmniClass 13 → `COBie.Space.Category` as `Code: Name`.
3. **Components:** room found in the architectural link → `COBie.Component.Space` (room number) and the room GUID; JSN → OmniClass 23 → `COBie.Type.Category`, written once per type. Instances of one type with different JSNs are reported, not guessed.
4. **Never overwrites:** a different value already there is reported and kept (an overwrite option exists for a deliberate rerun).
5. **Outputs:** an edits CSV (element, instance/type, parameter, old, new) and an exceptions CSV (no code, unmatched code, no room, type conflict, kept value, parameter missing). The exceptions CSV is what the agent reviews to propose new crosswalk rows.
6. **VA scope:** each classified element is flagged in or out of the VA FM Data v1.0 scope, for the VA export profile.

Parameter names are defaults in `cobieplan.DEFAULT_FIELDS` and are to confirm against the COBie Extension's shared parameter file. The room-GUID parameter name is a placeholder.

Room lookup (to confirm in Revit): when the runner opens an MEP model, read its architectural link's document and transform and find the room at each element's point. Fallbacks for elements in ceilings, walls or plenums (bounding-box center, a point offset down) to decide after testing.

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
