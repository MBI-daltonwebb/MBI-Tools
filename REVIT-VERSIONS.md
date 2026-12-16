# Revit version crosswalk

How the tools stay one codebase across Revit years (D34). Not two copies of the plugins: when a
new Revit changes the API, the change is listed here, the code checks what the running Revit has,
and the result is logged in TESTING.md. Add a section for each new Revit year (2027 next).

Sources: Autodesk "What's New in the Revit 2026 API" (SDK / RevitAPI.chm; mirrored at
rvtdocs.com/2026/whats-new). Checked against the repo 2026-12-16.

## How to handle a difference
1. Prefer the API that exists in every supported year (2023+). Most of the time there is one.
2. Otherwise feature-test, don't version-test: `getattr(DB, "Name", None)`, `hasattr(obj, "Member")`,
   or try the new member and fall back on `AttributeError`. Put the switch in one helper
   (like `revit_utils.id_value`), never inline in a button.
3. Version numbers (`app.VersionNumber`) are for naming and reporting (D6), not for picking API.
4. Look up built-in parameters by `BuiltInParameter` / `ParameterTypeId`, not by display name:
   display names change between years (see OmniClass below).
5. A new row here gets an "Open checks" item in TESTING.md until a Revit test confirms it.
6. If the new row is something code could trip on, add a rule to `tools/check_revit_api.py`.
   The unit tests then fail on any use of it; a line that already handles the difference
   (a fallback, a getattr check) gets a `# api-ok: <why>` comment.

## Revit 2025 → 2026

Both run .NET 8, so pyRevit and the loading side are unchanged. (2027 moves to .NET 10.)

### Changes that touch our code or data

| Area | Revit 2025 | Revit 2026 | Our code | Status |
|---|---|---|---|---|
| ElementId number | `.Value` (2024+), `.IntegerValue` deprecated | `.IntegerValue` **removed** | `revit_utils.id_value`, `modelaudit/collect._id_value` try `.Value` first | Handled |
| ElementId from a number | `ElementId(int)` deprecated, `ElementId(Int64)` | `ElementId(int)` **removed** | `cobiedata._element_id` passes `Int64`; `linkpin`, `warncollect`, `projinfo` pass a Python int (resolves to the Int64 overload) | Expected fine, unverified |
| OmniClass / Uniformat built-ins | `OMNICLASS_CODE`, `OMNICLASS_DESCRIPTION`, `UNIFORMAT_CODE`, `UNIFORMAT_DESCRIPTION` | renamed `CLASSIFICATION_CODE`, `CLASSIFICATION_DESCRIPTION`, `ASSEMBLY_CODE`, `ASSEMBLY_DESCRIPTION` (same for `ParameterTypeId`) | Not used in code | Use a helper if ever needed (below) |
| OmniClass display names | "OmniClass Number", "OmniClass Title" | "Classification Number", "Classification Title" | No code lookup by these names. **Data risk:** COBie setup files, BIMLink mappings, schedules, Model Audit CSVs comparing a 2025 and a 2026 model | Check COBie/BIMLink configs before 2026 |
| Structural length display name | "Length" (`INSTANCE_LENGTH_PARAM`, beams/columns) | "System Length" | Not used | n/a |
| View filter rules | `ParameterFilterRuleFactory.Create…Rule(id, value, caseSensitive)` deprecated | overloads with `caseSensitive` **removed** | No call to `ParameterFilterRuleFactory` anywhere in the repo (View filters job copies existing filters) | Not affected; don't add the 3-arg form |
| `FilterNumericRuleEvaluator.Evaluate(Int32, Int32)` | deprecated | removed (Int64 only) | Not used | n/a |
| CefSharp | shipped with Revit | **removed** from the install | No CefSharp; HTML reports open in the browser | Not affected |
| Add-in context | one shared load context | manifest `UseRevitContext` / `ContextName` added for isolation | pyRevit's concern | Confirm pyRevit build supports 2026 |
| Document events | `DocumentClosing/Closed` raised even if opening is cancelled | not raised when `DocumentOpening` is cancelled | `startup.py` doesn't hook these | n/a |

### Other 2026 removals and renames (not used today)
Listed so a new tool doesn't reach for the old name.
- Viewport: `Viewport.ViewportPositioning` → `Viewport.ViewAnchor`, new `ViewPosition` class.
- Browser organization: `FolderItemInfo.ElementId` → `GetGroupingParameterIdPath()`;
  `BrowserOrganization.SortingParameterId` → `GetSortingParameterIdPath()`.
- Geometry: `Curve.Intersect(Curve[, IntersectionResultArray])` → `Curve.Intersect(Curve, CurveIntersectionResultOption)`.
- Slabs/roofs: `Floor.SlabShapeEditor`, `RoofBase.SlabShapeEditor` → `GetSlabShapeEditor()`.
- Zones: `Document.NewZone()`, `Zone.*` → `GenericZone`.
- Electrical: `WireSize`, `WireMaterialType`, `InsulationType`, `TemperatureRatingType` → `ConductorSize`,
  `ConductorMaterial`, `InsulationMaterial`, `TemperatureRating`; `ElectricalSystem.WireType` → `CableType`.
- Rebar: "hook" members → "termination" members throughout (`RebarHookOrientation` → `RebarTerminationOrientation`, etc.).
- gbXML: `GBXMLExportOptions(massZoneIds, massIds)`, `IsConceptual`, `GetMassIds()`, `GetMassZoneIds()` removed.
- Energy: `EnergyAnalysisSurface/Opening.GetPolyloop()` → `GetPolyloops()`.
- `OptionalFunctionalityUtils.IsPDFImportAvailable()` removed (always true).
- Viewer: `VIEWER_REFERENCE_LABEL_TEXT` is now the type's "Default Reference Label"; per-instance value is `VIEWER_REFERENCE_LABEL`.

### Outside the API
- Model Checker: Autodesk dropped its API from 2026 on (API stays in 9.2 for up to 2025). The Model
  Checker Combiner reads exports, not the API, so it only matters if Model Checker exports change.

### Helper pattern for a renamed built-in
```python
def builtin_param(*names):
    """First BuiltInParameter this Revit has, e.g. ("CLASSIFICATION_CODE", "OMNICLASS_CODE")."""
    from Autodesk.Revit.DB import BuiltInParameter
    for name in names:
        bip = getattr(BuiltInParameter, name, None)
        if bip is not None:
            return bip
    return None
```
Put it in `formadeploy/revit_utils.py` next to `id_value` when the first tool needs it.

## Revit 2023 → 2025 (already handled, for reference)
| Area | Old | New | Our code |
|---|---|---|---|
| ElementId number | `.IntegerValue` | `.Value` (2024+) | `revit_utils.id_value` |
| Parameter groups | `BuiltInParameterGroup` | removed in 2025; `GroupTypeId` (ForgeTypeId, 2022+) | `modelsetup/params.py` tries ForgeTypeId first |
| Unused elements | n/a | `Document.GetUnusedElements` (2024+) | `famedit.py` checks `hasattr` |
| Runtime | .NET Framework 4.8 | .NET 8 (2025) | pyRevit handles it |
