# Example: Model Audit for a four-building project

**Made-up data.** It shows what a multi-building Model Audit dashboard and its findings report
look like. It isn't a real project.

- `ModelAudit_20261116_083000`: the firm template (`Firm_Template_2025.rte`), audited alone.
- The next four runs: buildings A, B, C and D, each with three cloud models
  (`PN123456_RIVERSIDE_<A-D>_2025_ARCH`, `STRU`, `MECH`).
- `dashboard_4_buildings.html`: Build Dashboard on this folder with all five runs ticked.
  Open it in a browser, then try the **Baseline** (including None), **Building** and
  **Discipline** pickers and **Export findings**.
- `findings_vs_template.md`: Export findings with all 13 models, baseline = the template.
- `findings_no_baseline.md`: Export findings with the 12 project models, no baseline.

Building C is the messy one (`Line Style 1`, `A-Dash Dot` vs `A-Dash dot`, and in C/ARCH only
`Copy of A-Floor Plan`, an imported door and an in-place family). Building B has numbered
duplicates (`Diagonal up 2`). A/MECH has `<Hidden>` twice. STRU and MECH share `SM-Hanger`,
which ARCH doesn't have. Building D is nearly clean.
