# COBie Deployment Plan

**Toolset:** Ideate BIMLink · Autodesk Interoperability Tools (COBie Extension, Model Checker) · Model Setup → Shared Parameters (linked-model parameter deployment)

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

## Open issue: linked models

NIBS COBie requires **one COBie file per facility**. Spaces live in the architectural model, but MEP components have to reference those spaces.

- To confirm: can the COBie Extension resolve `Component.Space` through linked rooms in our Revit version?
- If not, add a merge step (Power BI, or a CPython script that combines the per-model exported workbooks).

## Skip

- A separate parameter set just for the VA
- Filling contractor-owned fields during design
- A custom classification scheme beyond what the owner requires

## References

- VA BIM Standards (WBDG): https://www.wbdg.org/va/bim-standards
- NIBS COBie v3 (NBIMS-US v4): https://nibs.org/nbims/v3/cobie/3-1/
- WBDG COBie overview: https://www.wbdg.org/bim/cobie
