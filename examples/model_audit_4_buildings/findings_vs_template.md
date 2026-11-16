# Model Audit findings

- **Generated:** 2026-11-16 10:00, from the dashboard built 2026-11-16 10:18 (runs: ModelAudit_20261116_083000, ModelAudit_20261116_090000, ModelAudit_20261116_093000, ModelAudit_20261116_100000, ModelAudit_20261116_103000)
- **Models:** 13 of the 13 in the dashboard. Listed in section 5.
- **Baseline:** Firm_Template_2025. Each setting is compared with the baseline's.

## How to read this

- **Inventory**: one of the audit's CSV files (Line Styles, View Templates, Families...).
- **Record**: one line style, view template, family, etc. Records are matched across models by their identifying fields (listed per inventory in section 7), exactly, including capitals.
- **In every model / In some models / In one model only**: how many of this report's models have the record. The three add up to Records.
- **Settings differ**: a model that has the record has a different value for one of its settings (line weight, font, scale...) than the baseline's value.
- **In every discipline**: at least one model of each discipline has it. **ARCH only**: no other discipline's models have it. **In some disciplines**: more than one, but not all. Buildings work the same way. Models with no discipline (or building) in their name, such as templates, aren't counted in those sections.
- **Model labels**: Building/Discipline (e.g. C/MECH), and "Baseline"; full names in section 5.
- **Clean-up candidates** come from the names alone. Check each one in the model before deleting, renaming or merging anything.

## 1. Overview by inventory

| Inventory | Records | In every model: same settings | In every model: settings differ | In some models | In one model only |
|---|---|---|---|---|---|
| Dimension Types | 7 | 1 | 2 | 4 | 0 |
| Families | 17 | 1 | 2 | 12 | 2 |
| Family Types | 19 | 12 | 0 | 7 | 0 |
| Fill Patterns | 11 | 3 | 0 | 8 | 0 |
| Line Patterns | 9 | 0 | 4 | 5 | 0 |
| Line Styles | 25 | 4 | 5 | 16 | 0 |
| Materials | 13 | 2 | 4 | 7 | 0 |
| Object Styles | 31 | 5 | 8 | 18 | 0 |
| Project Parameters | 8 | 3 | 2 | 3 | 0 |
| Schedules | 8 | 2 | 1 | 5 | 0 |
| Text Note Types | 6 | 0 | 3 | 3 | 0 |
| View Filters | 9 | 1 | 3 | 5 | 0 |
| View Templates | 16 | 2 | 4 | 9 | 1 |
| **All inventories** | 179 | 36 | 38 | 102 | 3 |

## 2. Across disciplines

Disciplines, with their number of models: ARCH (4), MECH (4), STRU (4). Not counted here (no discipline in the name): Firm_Template_2025.

| Inventory | In every discipline | ...settings differ | In some disciplines | ARCH only | MECH only | STRU only | Not in any discipline's models |
|---|---|---|---|---|---|---|---|
| Dimension Types | 7 | 3 | 0 | 0 | 0 | 0 | 0 |
| Families | 12 | 4 | 1 | 3 | 0 | 1 | 0 |
| Family Types | 19 | 0 | 0 | 0 | 0 | 0 | 0 |
| Fill Patterns | 11 | 0 | 0 | 0 | 0 | 0 | 0 |
| Line Patterns | 9 | 6 | 0 | 0 | 0 | 0 | 0 |
| Line Styles | 22 | 9 | 1 | 1 | 1 | 0 | 0 |
| Materials | 13 | 6 | 0 | 0 | 0 | 0 | 0 |
| Object Styles | 31 | 13 | 0 | 0 | 0 | 0 | 0 |
| Project Parameters | 8 | 5 | 0 | 0 | 0 | 0 | 0 |
| Schedules | 8 | 5 | 0 | 0 | 0 | 0 | 0 |
| Text Note Types | 6 | 5 | 0 | 0 | 0 | 0 | 0 |
| View Filters | 8 | 5 | 0 | 0 | 1 | 0 | 0 |
| View Templates | 13 | 8 | 0 | 2 | 0 | 1 | 0 |

## 3. Across buildings

Buildings, with their number of models: A (3), B (3), C (3), D (3). Not counted here (no building in the name): Firm_Template_2025.

| Inventory | In every building | ...settings differ | In some buildings | A only | B only | C only | D only | Not in any building's models |
|---|---|---|---|---|---|---|---|---|
| Dimension Types | 7 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| Families | 15 | 4 | 0 | 0 | 0 | 2 | 0 | 0 |
| Family Types | 19 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Fill Patterns | 10 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| Line Patterns | 9 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| Line Styles | 23 | 9 | 0 | 0 | 0 | 2 | 0 | 0 |
| Materials | 12 | 6 | 0 | 0 | 1 | 0 | 0 | 0 |
| Object Styles | 31 | 13 | 0 | 0 | 0 | 0 | 0 | 0 |
| Project Parameters | 8 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Schedules | 8 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Text Note Types | 5 | 5 | 0 | 0 | 0 | 1 | 0 | 0 |
| View Filters | 9 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| View Templates | 15 | 8 | 0 | 0 | 0 | 1 | 0 | 0 |

## 4. Against the baseline

**Missing in model**: the baseline has it and at least one other model doesn't. **Not in baseline**: some models have it, the baseline doesn't.

| Inventory | Matches baseline | Differs from baseline | Missing in model | Not in baseline |
|---|---|---|---|---|
| Dimension Types | 1 | 2 | 4 | 0 |
| Families | 1 | 2 | 9 | 5 |
| Family Types | 12 | 0 | 7 | 0 |
| Fill Patterns | 3 | 0 | 7 | 1 |
| Line Patterns | 0 | 4 | 5 | 0 |
| Line Styles | 4 | 5 | 11 | 5 |
| Materials | 2 | 4 | 6 | 1 |
| Object Styles | 5 | 8 | 18 | 0 |
| Project Parameters | 3 | 2 | 3 | 0 |
| Schedules | 2 | 1 | 5 | 0 |
| Text Note Types | 0 | 3 | 2 | 1 |
| View Filters | 1 | 3 | 4 | 1 |
| View Templates | 2 | 4 | 7 | 3 |

## 5. Models in this report

| Label | Model | Building | Discipline | Local/Cloud | Run |
|---|---|---|---|---|---|
| Baseline | Firm_Template_2025 |  |  | Local | ModelAudit_20261116_083000 |
| A/ARCH | PN123456_RIVERSIDE_A_2025_ARCH | A | ARCH | Cloud | ModelAudit_20261116_090000 |
| A/STRU | PN123456_RIVERSIDE_A_2025_STRU | A | STRU | Cloud | ModelAudit_20261116_090000 |
| A/MECH | PN123456_RIVERSIDE_A_2025_MECH | A | MECH | Cloud | ModelAudit_20261116_090000 |
| B/ARCH | PN123456_RIVERSIDE_B_2025_ARCH | B | ARCH | Cloud | ModelAudit_20261116_093000 |
| B/STRU | PN123456_RIVERSIDE_B_2025_STRU | B | STRU | Cloud | ModelAudit_20261116_093000 |
| B/MECH | PN123456_RIVERSIDE_B_2025_MECH | B | MECH | Cloud | ModelAudit_20261116_093000 |
| C/ARCH | PN123456_RIVERSIDE_C_2025_ARCH | C | ARCH | Cloud | ModelAudit_20261116_100000 |
| C/STRU | PN123456_RIVERSIDE_C_2025_STRU | C | STRU | Cloud | ModelAudit_20261116_100000 |
| C/MECH | PN123456_RIVERSIDE_C_2025_MECH | C | MECH | Cloud | ModelAudit_20261116_100000 |
| D/ARCH | PN123456_RIVERSIDE_D_2025_ARCH | D | ARCH | Cloud | ModelAudit_20261116_103000 |
| D/STRU | PN123456_RIVERSIDE_D_2025_STRU | D | STRU | Cloud | ModelAudit_20261116_103000 |
| D/MECH | PN123456_RIVERSIDE_D_2025_MECH | D | MECH | Cloud | ModelAudit_20261116_103000 |

## 6. Clean-up candidates (from names)

- **Same settings, different name**: in one model, records of the same kind that draw the same (every compared setting equal). Line styles: colour, weight, pattern. Line patterns: segments. Text and dimension types, materials: every exported setting. View filters: categories and rules. Project parameters: the same shared parameter GUID. Not checked: fill patterns, view templates, object styles, families, schedules (the audit doesn't export enough of their settings to tell).
- **Same name, different capitals or spaces**: another record differs only in capitals or spaces (e.g. "A-Dash Dot" and "A-Dash dot"). The spelling in fewer models is listed.
- **Copy**: "Copy of ..." or "... Copy".
- **Numbered duplicate**: the name is another record's name plus a number (e.g. "Diagonal up 2").
- **Default or placeholder name**: a name Revit makes up, e.g. "Line Style 1", "New Material".
- **Imported**: "Imported", ".dwg" or "ACAD" in the name.
- **In-place family**: a family modelled in place.
- **More than once in one model**: the same record appears twice or more in one model.

| Check | Inventory | Record | Notes | In models |
|---|---|---|---|---|
| Same settings, different name | Dimension Types | Linear - 3/32" Arial = Linear - 3/32" Arial (Center) [Linear Dimension Style] | All have StyleType Linear, Text Font Arial, Text Size 3/32", Tick Mark Diagonal 3/32", Witness Line Gap to Element 1/16", Witness Line Extension 3/32", Dimension Line Extension 0", Centerline Symbol None, Alternate Units None, Units Format Feet and fractional inches, Rounding 1/8". | 9/13, not in A/ARCH, B/STRU, C/ARCH, C/STRU |
| Same settings, different name | Line Patterns | Demolished = Overhead | All have Segments Dash 1/8"; Space 1/16". | 2/13: A/ARCH, C/STRU |
| Same settings, different name | Line Patterns | Center = Overhead | All have Segments Dash 1/8"; Space 1/16". | 1/13: B/STRU |
| Same settings, different name | Line Patterns | Hidden = Overhead | All have Segments Dash 1/8"; Space 1/16". | 1/13: B/MECH |
| Same settings, different name | Line Patterns | Dash dot = Dash dot dot = Long dash | All have Segments Dash 1/8"; Space 1/16". | 1/13: C/ARCH |
| Same settings, different name | Line Patterns | Center = Demolished = Overhead | All have Segments Dash 1/8"; Space 1/16". | 1/13: C/MECH |
| Same settings, different name | Line Styles | <Medium Lines> = A-Detail-Medium | All have ColorRGB 0,0,0, ProjectionWeight 3, ProjectionPattern Solid. <...> names are Revit's own; keep those. | 11/13, not in C/ARCH, C/MECH |
| Same settings, different name | Line Styles | <Room Separation> = <Thin Lines> = A-Detail-Fine | All have ColorRGB 0,0,0, ProjectionWeight 1, ProjectionPattern Solid. <...> names are Revit's own; keep those. | 8/13, not in B/STRU, B/MECH, C/ARCH, C/STRU, C/MECH |
| Same settings, different name | Line Styles | <Centerline> = S-Grid = SM-Hanger | All have ColorRGB 0,0,0, ProjectionWeight 1, ProjectionPattern Center. <...> names are Revit's own; keep those. | 7/13, not in Baseline, A/ARCH, B/ARCH, C/ARCH, C/MECH, D/ARCH |
| Same settings, different name | Line Styles | <Centerline> = S-Grid | All have ColorRGB 0,0,0, ProjectionWeight 1, ProjectionPattern Center. <...> names are Revit's own; keep those. | 5/13: Baseline, A/ARCH, B/ARCH, C/ARCH, D/ARCH |
| Same settings, different name | Line Styles | <Room Separation> = <Thin Lines> = Line Style 1 | All have ColorRGB 0,0,0, ProjectionWeight 1, ProjectionPattern Solid. <...> names are Revit's own; keep those. | 1/13: C/ARCH |
| Same settings, different name | Line Styles | A-Dash dot = A-Dash Dot | All have ColorRGB 0,0,0, ProjectionWeight 2, ProjectionPattern Dash dot. | 1/13: C/ARCH |
| Same settings, different name | Line Styles | <Thin Lines> = Line Style 1 | All have ColorRGB 0,0,0, ProjectionWeight 1, ProjectionPattern Solid. <...> names are Revit's own; keep those. | 1/13: C/STRU |
| Same settings, different name | Line Styles | <Room Separation> = A-Detail-Fine = Line Style 1 | All have ColorRGB 0,0,0, ProjectionWeight 1, ProjectionPattern Solid. <...> names are Revit's own; keep those. | 1/13: C/MECH |
| Same settings, different name | Line Styles | A-Dash dot = A-Dashed | All have ColorRGB 0,0,0, ProjectionWeight 2, ProjectionPattern Dash. | 1/13: C/MECH |
| Same settings, different name | Materials | Concrete - Cast-in-Place = Concrete - Precast | All have MaterialClass Concrete, SurfaceForegroundPattern (blank), SurfaceForegroundColorRGB (blank), CutForegroundPattern Concrete, CutForegroundColorRGB 128,128,128, Transparency 0. | 8/13, not in B/ARCH, B/STRU, B/MECH, C/STRU, C/MECH |
| Same settings, different name | Materials | Concrete - Cast-in-Place = Concrete - Cast-in-Place 2 = Concrete - Precast | All have MaterialClass Concrete, SurfaceForegroundPattern (blank), SurfaceForegroundColorRGB (blank), CutForegroundPattern Concrete, CutForegroundColorRGB 128,128,128, Transparency 0. | 2/13: B/STRU, B/MECH |
| Same settings, different name | Materials | Concrete - Cast-in-Place = Concrete - Cast-in-Place 2 | All have MaterialClass Concrete, SurfaceForegroundPattern (blank), SurfaceForegroundColorRGB (blank), CutForegroundPattern Concrete, CutForegroundColorRGB 128,128,128, Transparency 0. | 1/13: B/ARCH |
| Same settings, different name | Text Note Types | 3/32" Arial = 3/32" Arial 1 [Text] | All have Text Font Arial, Text Size 3/32", Width Factor 1, Background Transparent, Bold No, Italic No, Underline No, Leader Arrowhead Arrow Filled 15 Degree, Show Border No. | 2/13: C/ARCH, C/MECH |
| Same name, different capitals or spaces | Line Styles | A-Dash Dot | Looks like A-Dash dot | 3/13: C/ARCH, C/STRU, C/MECH |
| Copy | View Templates | Copy of A-Floor Plan | Looks like A-Floor Plan | 1/13: C/ARCH |
| Numbered duplicate | Fill Patterns | Diagonal up 2 [Drafting] | Looks like Diagonal up | 3/13: B/ARCH, B/STRU, B/MECH |
| Numbered duplicate | Materials | Concrete - Cast-in-Place 2 | Looks like Concrete - Cast-in-Place | 3/13: B/ARCH, B/STRU, B/MECH |
| Numbered duplicate | Text Note Types | 3/32" Arial 1 [Text] | Looks like 3/32" Arial | 3/13: C/ARCH, C/STRU, C/MECH |
| Default or placeholder name | Line Styles | Line Style 1 |  | 3/13: C/ARCH, C/STRU, C/MECH |
| Imported | Families | Door-Single-Flush (Imported) [Doors] |  | 1/13: C/ARCH |
| In-place family | Families | Model In Place 1 [Generic Models] |  | 1/13: C/ARCH |
| More than once in one model | Line Styles | <Hidden> |  | 1/13: A/MECH |

## 7. Details by inventory

Records that aren't the same everywhere as the baseline. "In models" says which models have the record; "Settings that differ" gives each value and the models that have it.

### Dimension Types

Matched by FamilyName + TypeName. 6 of 7 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Diameter Dimension Style / Diameter - 3/32" Arial | Differs from baseline | all 13 | Text Size: 3/32" (11 models) vs 1/8" (B/MECH, C/ARCH); Units Format: Feet and fractional inches (12 models) vs Feet and decimal inches (A/STRU) |
| Linear Dimension Style / Linear - 1/8" Arial | Differs from baseline | all 13 | Units Format: Feet and fractional inches (11 models) vs Feet and decimal inches (B/MECH, D/MECH) |
| Linear Dimension Style / Linear - 3/32" Arial | Missing in model | 10/13, not in A/ARCH, B/STRU, C/STRU |  |
| Linear Dimension Style / Linear - 3/32" Arial (Center) | Missing in model | 11/13, not in C/ARCH, C/STRU |  |
| Radial Dimension Style / Radial - 3/32" Arial | Missing in model | 11/13, not in B/MECH, C/ARCH | Text Font: Arial (10 models) vs Calibri (C/STRU) |
| Spot Elevations / Target (Project) | Missing in model | 11/13, not in B/MECH, C/MECH |  |

### Families

Matched by FamilyName + Category. 16 of 17 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Casework-Base-Cabinet / Casework | Not in baseline | 4/13: A/ARCH, B/ARCH, C/ARCH, D/ARCH |  |
| Column-Concrete-Rect / Structural Columns | Missing in model | 12/13, not in C/ARCH | TypeCount: 2 (11 models) vs 5 (C/MECH) |
| Diffuser-Supply-Square / Air Terminals | Missing in model | 11/13, not in C/STRU, C/MECH |  |
| Door-Double-Flush / Doors | Missing in model | 12/13, not in C/STRU |  |
| Door-Single-Flush (Imported) / Doors | Not in baseline | 1/13: C/ARCH |  |
| Furniture-Desk / Furniture | Differs from baseline | all 13 | TypeCount: 1 (11 models) vs 7 (C/STRU, D/MECH) |
| Hanger-Rod / Generic Models | Not in baseline | 8/13, not in Baseline, A/ARCH, B/ARCH, C/ARCH, D/ARCH |  |
| Joist-K Series / Structural Framing | Not in baseline | 4/13: A/STRU, B/STRU, C/STRU, D/STRU |  |
| Light-Troffer-2x4 / Lighting Fixtures | Missing in model | 12/13, not in B/MECH |  |
| Model In Place 1 / Generic Models | Not in baseline | 1/13: C/ARCH |  |
| Section Head-Firm / Section Marks | Missing in model | 12/13, not in C/MECH |  |
| Tag-Door / Door Tags | Differs from baseline | all 13 | TypeCount: 1 (12 models) vs 5 (C/STRU) |
| Tag-Room / Room Tags | Missing in model | 11/13, not in B/STRU, C/MECH |  |
| Titleblock-Firm-30x42 / Title Blocks | Missing in model | 12/13, not in C/ARCH |  |
| W-Wide Flange / Structural Framing | Missing in model | 12/13, not in A/ARCH | TypeCount: 3 (11 models) vs 7 (B/MECH) |
| Window-Fixed / Windows | Missing in model | 10/13, not in A/MECH, C/ARCH, C/STRU |  |

### Family Types

Matched by FamilyName + TypeName + Category. 7 of 19 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Diffuser-Supply-Square / 24" x 24" / Air Terminals | Missing in model | 12/13, not in B/STRU |  |
| Door-Single-Flush / 34" x 84" / Doors | Missing in model | 12/13, not in C/STRU |  |
| Furniture-Desk / 60" x 30" / Furniture | Missing in model | 11/13, not in A/MECH, C/MECH |  |
| Section Head-Firm / Filled / Section Marks | Missing in model | 11/13, not in C/ARCH, C/MECH |  |
| Tag-Door / Standard / Door Tags | Missing in model | 12/13, not in B/ARCH |  |
| Tag-Room / Name and Number / Room Tags | Missing in model | 11/13, not in C/ARCH, C/STRU |  |
| Window-Fixed / 48" x 48" / Windows | Missing in model | 12/13, not in D/STRU |  |

### Fill Patterns

Matched by FillPatternName + Target. 8 of 11 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| <Solid fill> / Drafting | Missing in model | 11/13, not in C/ARCH, D/STRU |  |
| Block 8x16 / Model | Missing in model | 11/13, not in A/STRU, B/MECH |  |
| Brick / Model | Missing in model | 12/13, not in C/MECH |  |
| Diagonal up 2 / Drafting | Not in baseline | 3/13: B/ARCH, B/STRU, B/MECH |  |
| Diagonal up / Drafting | Missing in model | 11/13, not in A/STRU, C/STRU |  |
| Earth / Drafting | Missing in model | 12/13, not in A/STRU |  |
| Insulation - Batt / Drafting | Missing in model | 12/13, not in B/MECH |  |
| Tile 12x12 / Model | Missing in model | 12/13, not in C/STRU |  |

### Line Patterns

Matched by LinePatternName. 9 of 9 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Center | Differs from baseline | all 13 | Segments: Dash 1/4"; Space 1/16"; Dash 1/16"; Space 1/16" (11 models) vs Dash 1/8"; Space 1/16" (B/STRU, C/MECH) |
| Dash | Missing in model | 11/13, not in B/ARCH, C/STRU |  |
| Dash dot | Differs from baseline | all 13 | Segments: Dash 3/16"; Space 1/16"; Dot; Space 1/16" (12 models) vs Dash 1/8"; Space 1/16" (C/ARCH) |
| Dash dot dot | Missing in model | 12/13, not in B/ARCH | Segments: Dash 3/16"; Space 1/16"; Dot; Space 1/16"; Dot; Space 1/16" (11 models) vs Dash 1/8"; Space 1/16" (C/ARCH) |
| Demolished | Differs from baseline | all 13 | Segments: Dash 1/32"; Space 1/32" (10 models) vs Dash 1/8"; Space 1/16" (A/ARCH, C/STRU, C/MECH) |
| Dot | Missing in model | 12/13, not in C/STRU |  |
| Hidden | Differs from baseline | all 13 | Segments: Dash 1/16"; Space 1/32" (12 models) vs Dash 1/8"; Space 1/16" (B/MECH) |
| Long dash | Missing in model | 12/13, not in C/STRU | Segments: Dash 1/2"; Space 1/8" (11 models) vs Dash 1/8"; Space 1/16" (C/ARCH) |
| Overhead | Missing in model | 12/13, not in C/ARCH |  |

### Line Styles

Matched by LineStyleName. 21 of 25 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| <Centerline> | Missing in model | 12/13, not in C/MECH |  |
| <Demolished> | Missing in model | 11/13, not in A/ARCH, C/STRU | ColorRGB: 0,0,0 (9 models) vs 64,64,64 (A/STRU, C/MECH); ProjectionPattern: Demolished (10 models) vs Dash (D/MECH) |
| <Overhead> | Missing in model | 12/13, not in B/ARCH | ProjectionPattern: Overhead (11 models) vs Dash (B/STRU); CutWeight: 1 (11 models) vs 6 (C/MECH) |
| <Room Separation> | Differs from baseline | all 13 | ColorRGB: 0,0,0 (12 models) vs 64,64,64 (C/STRU); ProjectionWeight: 1 (12 models) vs 4 (B/STRU) |
| <Sketch> | Differs from baseline | all 13 | CutWeight: 3 (12 models) vs 6 (B/ARCH) |
| <Thin Lines> | Missing in model | 11/13, not in B/STRU, C/MECH |  |
| <Wide Lines> | Missing in model | 12/13, not in C/STRU |  |
| A-Casework | Not in baseline | 4/13: A/ARCH, B/ARCH, C/ARCH, D/ARCH |  |
| A-Dash Dot | Not in baseline | 3/13: C/ARCH, C/STRU, C/MECH |  |
| A-Dash dot | Differs from baseline | all 13 | ColorRGB: 0,0,0 (12 models) vs 255,0,0 (C/STRU); ProjectionWeight: 2 (12 models) vs 6 (A/MECH); ProjectionPattern: Dash dot (12 models) vs Dash (C/MECH) |
| A-Dashed | Missing in model | 12/13, not in A/ARCH | CutWeight: 2 (11 models) vs 6 (B/ARCH) |
| A-Detail-Fine | Missing in model | 10/13, not in B/MECH, C/ARCH, C/STRU |  |
| A-Detail-Medium | Missing in model | 11/13, not in C/ARCH, C/MECH |  |
| A-Hatch | Missing in model | 12/13, not in C/MECH | ProjectionWeight: 1 (11 models) vs 2 (C/STRU); CutWeight: 1 (11 models) vs 6 (B/STRU) |
| A-Property Line | Missing in model | 12/13, not in C/MECH |  |
| G-Match Line | Missing in model | 11/13, not in B/MECH, C/STRU |  |
| Line Style 1 | Not in baseline | 3/13: C/ARCH, C/STRU, C/MECH |  |
| M-Duct Insulation | Not in baseline | 4/13: A/MECH, B/MECH, C/MECH, D/MECH |  |
| M-Duct-Hidden | Differs from baseline | all 13 | ColorRGB: 0,0,255 (12 models) vs 64,64,64 (C/MECH) |
| S-Grid | Differs from baseline | all 13 | ColorRGB: 0,0,0 (12 models) vs 255,0,0 (C/MECH); CutWeight: 1 (12 models) vs 6 (C/ARCH) |
| SM-Hanger | Not in baseline | 8/13, not in Baseline, A/ARCH, B/ARCH, C/ARCH, D/ARCH |  |

### Materials

Matched by MaterialName. 11 of 13 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Concrete - Cast-in-Place | Missing in model | 12/13, not in C/MECH | SurfaceForegroundPattern: (blank) (11 models) vs Diagonal up (C/STRU) |
| Concrete - Cast-in-Place 2 | Not in baseline | 3/13: B/ARCH, B/STRU, B/MECH |  |
| Concrete - Precast | Differs from baseline | all 13 | SurfaceForegroundPattern: (blank) (12 models) vs Diagonal up (B/ARCH) |
| Default Wall | Differs from baseline | all 13 | SurfaceForegroundPattern: (blank) (12 models) vs Diagonal up (A/MECH) |
| Glass - Clear | Missing in model | 11/13, not in A/STRU, C/STRU |  |
| Gypsum Wall Board | Differs from baseline | all 13 | SurfaceForegroundPattern: (blank) (12 models) vs Diagonal up (B/ARCH); Transparency: 0 (12 models) vs 50 (C/MECH) |
| Insulation - Batt | Missing in model | 12/13, not in C/ARCH |  |
| Masonry - Brick | Differs from baseline | all 13 | Transparency: 0 (12 models) vs 50 (C/STRU) |
| Paint - White | Missing in model | 12/13, not in B/STRU |  |
| Steel - ASTM A992 | Missing in model | 12/13, not in B/STRU |  |
| Tile - Ceramic | Missing in model | 12/13, not in C/STRU | SurfaceForegroundPattern: Tile 12x12 (11 models) vs Diagonal up (B/MECH) |

### Object Styles

Matched by ParentPath + CategoryName. 26 of 31 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Annotation / Dimensions | Differs from baseline | all 13 | ColorRGB: 0,0,0 (12 models) vs 255,0,0 (D/MECH) |
| Annotation / Door Tags | Missing in model | 12/13, not in C/STRU | CutWeight: (blank) (10 models) vs 3 (B/STRU) vs 6 (C/MECH) |
| Annotation / Levels | Differs from baseline | all 13 | CutWeight: (blank) (12 models) vs 3 (A/STRU) |
| Annotation / Matchline | Differs from baseline | all 13 | ProjectionWeight: 1 (12 models) vs 4 (C/ARCH) |
| Annotation / Room Tags | Missing in model | 12/13, not in D/MECH |  |
| Annotation / Section Boxes | Differs from baseline | all 13 | ProjectionPattern: Solid (12 models) vs Dash (C/STRU) |
| Annotation / Text Notes | Differs from baseline | all 13 | Material: (blank) (12 models) vs By Category (C/ARCH) |
| Model / Ceilings | Missing in model | 12/13, not in C/MECH |  |
| Model / Doors | Missing in model | 12/13, not in B/MECH | ProjectionPattern: Solid (11 models) vs Hidden (C/STRU); Material: Door - Frame (11 models) vs By Category (B/ARCH) |
| Model / Ducts | Missing in model | 12/13, not in B/ARCH |  |
| Model / Electrical Equipment | Missing in model | 12/13, not in B/STRU |  |
| Model / Floors | Missing in model | 12/13, not in C/STRU |  |
| Model / Furniture | Missing in model | 12/13, not in C/MECH |  |
| Model / Mechanical Equipment | Missing in model | 11/13, not in B/MECH, C/MECH |  |
| Model / Pipes | Missing in model | 11/13, not in B/STRU, C/MECH | CutWeight: 1 (10 models) vs 6 (A/STRU) |
| Model / Roofs | Missing in model | 11/13, not in B/STRU, C/MECH |  |
| Model / Stairs | Differs from baseline | all 13 | ColorRGB: 0,0,0 (12 models) vs 255,0,0 (C/ARCH) |
| Model / Structural Columns | Missing in model | 12/13, not in C/MECH |  |
| Model / Structural Framing | Differs from baseline | all 13 | ColorRGB: 0,0,0 (12 models) vs 64,64,64 (A/ARCH) |
| Model / Walls | Differs from baseline | all 13 | ProjectionPattern: Solid (12 models) vs Hidden (C/STRU) |
| Model / Windows | Missing in model | 12/13, not in C/ARCH |  |
| Model/Doors / Frame/Mullion | Missing in model | 12/13, not in B/STRU |  |
| Model/Doors / Plan Swing | Missing in model | 12/13, not in C/STRU |  |
| Model/Stairs / <Above> Cut Marks | Missing in model | 12/13, not in A/ARCH | ColorRGB: 0,0,0 (11 models) vs 255,0,0 (C/STRU) |
| Model/Walls / Common Edges | Missing in model | 12/13, not in C/STRU |  |
| Model/Windows / Sill/Head | Missing in model | 12/13, not in B/MECH | ProjectionWeight: 1 (11 models) vs 4 (C/MECH) |

### Project Parameters

Matched by ParameterName. 5 of 8 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Building Code | Missing in model | 12/13, not in C/ARCH | Categories: Project Information (11 models) vs Walls (C/STRU) |
| Fire Rating | Missing in model | 12/13, not in A/MECH | Categories: Walls; Doors (11 models) vs Walls (B/ARCH) |
| Issue Date | Missing in model | 12/13, not in C/ARCH | Categories: Sheets (11 models) vs Walls (B/STRU) |
| Room Finish Floor | Differs from baseline | all 13 | Visible: True (12 models) vs False (C/STRU) |
| View Category | Differs from baseline | all 13 | Visible: True (12 models) vs False (B/STRU) |

### Schedules

Matched by ScheduleName + Category. 6 of 8 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Door Schedule / Doors | Missing in model | 11/13, not in C/ARCH, C/MECH | FieldCount: 9 (10 models) vs 11 (C/STRU) |
| Mechanical Equipment Schedule / Mechanical Equipment | Missing in model | 12/13, not in C/STRU | FieldCount: 8 (11 models) vs 11 (A/ARCH) |
| Room Finish Schedule / Rooms | Missing in model | 11/13, not in B/MECH, C/MECH | FieldCount: 8 (10 models) vs 11 (C/ARCH) |
| Sheet Index / Sheets | Missing in model | 12/13, not in B/STRU |  |
| Wall Types / Walls | Differs from baseline | all 13 | FieldCount: 5 (12 models) vs 11 (C/STRU) |
| Window Schedule / Windows | Missing in model | 12/13, not in C/STRU | FieldCount: 7 (11 models) vs 11 (B/STRU) |

### Text Note Types

Matched by FamilyName + TypeName. 6 of 6 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Text / 1/4" Arial Title | Differs from baseline | all 13 | Text Font: Arial (12 models) vs Calibri (C/MECH); Background: Transparent (12 models) vs Opaque (B/MECH) |
| Text / 1/8" Arial | Missing in model | 12/13, not in A/ARCH | Text Size: 1/8" (11 models) vs 7/64" (C/MECH) |
| Text / 3/16" Arial Bold | Differs from baseline | all 13 | Background: Transparent (12 models) vs Opaque (A/ARCH) |
| Text / 3/32" Arial | Missing in model | 12/13, not in A/STRU | Text Font: Arial (11 models) vs Calibri (C/STRU); Background: Transparent (11 models) vs Opaque (B/STRU) |
| Text / 3/32" Arial 1 | Not in baseline | 3/13: C/ARCH, C/STRU, C/MECH |  |
| Text / 3/32" Arial Opaque | Differs from baseline | all 13 | Text Size: 3/32" (12 models) vs 7/64" (C/MECH) |

### View Filters

Matched by FilterName. 8 of 9 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| Demolition | Differs from baseline | all 13 | Categories: Walls; Doors; Windows (11 models) vs Walls (B/STRU, B/MECH) |
| Domestic Cold Water | Differs from baseline | all 13 | Categories: Pipes; Pipe Fittings (12 models) vs Walls (D/ARCH) |
| Exhaust Air | Not in baseline | 4/13: A/MECH, B/MECH, C/MECH, D/MECH |  |
| Existing | Missing in model | 12/13, not in C/ARCH | Categories: Walls; Doors; Windows (10 models) vs Walls (B/ARCH, D/STRU) |
| Fire Rated Walls | Missing in model | 11/13, not in B/STRU, C/ARCH |  |
| New Construction | Missing in model | 12/13, not in C/MECH |  |
| Return Air | Missing in model | 12/13, not in B/MECH | Categories: Ducts; Duct Fittings (11 models) vs Walls (C/STRU) |
| Supply Air | Differs from baseline | all 13 | Categories: Ducts; Duct Fittings (12 models) vs Walls (C/STRU) |

### View Templates

Matched by ViewTemplateName. 14 of 16 records to look at.

| Record | Status | In models | Settings that differ |
|---|---|---|---|
| A-3D Coordination | Missing in model | 11/13, not in B/STRU, C/MECH |  |
| A-Elevation | Missing in model | 11/13, not in B/STRU, C/STRU |  |
| A-Finish Plan | Not in baseline | 4/13: A/ARCH, B/ARCH, C/ARCH, D/ARCH |  |
| A-Floor Plan | Missing in model | 12/13, not in A/ARCH | AssignedFilters: Fire Rated Walls; New Construction (11 models) vs (blank) (C/STRU) |
| A-Floor Plan - Enlarged | Missing in model | 12/13, not in C/STRU | DetailLevel: Fine (11 models) vs Coarse (C/MECH); AssignedFilters: New Construction (11 models) vs (blank) (C/ARCH) |
| A-Section | Differs from baseline | all 13 | DetailLevel: Medium (12 models) vs Fine (C/ARCH) |
| A-Wall Section | Differs from baseline | all 13 | Scale: 24 (12 models) vs 48 (D/MECH); DetailLevel: Fine (12 models) vs Coarse (C/STRU) |
| Copy of A-Floor Plan | Not in baseline | 1/13: C/ARCH |  |
| E-Lighting Plan | Missing in model | 11/13, not in C/ARCH, D/MECH | Scale: 96 (10 models) vs 128 (A/ARCH) |
| E-Power Plan | Missing in model | 12/13, not in C/STRU | DetailLevel: Medium (11 models) vs Fine (C/ARCH) |
| M-HVAC Plan | Missing in model | 12/13, not in C/STRU |  |
| S-Foundation Plan | Differs from baseline | all 13 | DetailLevel: Medium (12 models) vs Coarse (C/ARCH) |
| S-Framing Plan | Differs from baseline | all 13 | Scale: 96 (12 models) vs 128 (C/ARCH) |
| S-Roof Framing Plan | Not in baseline | 4/13: A/STRU, B/STRU, C/STRU, D/STRU |  |
