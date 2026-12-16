# Firm Tools Lab

Trial tools that aren't ready for testers (D102). Tab **Firm Tools Lab**. Not published:
`tools/publish_beta.py` only copies `FirmToolsBeta.extension`. The lab's code imports
FirmToolsBeta's `lib/` (pyRevit puts every loaded extension's lib on the path;
`reviewall/__init__.py` adds it otherwise). Same rules as CLAUDE.md: IronPython 2.7 and
CPython 3, `script.py.py`, Revit API out of pure modules.

When a lab tool passes its checks in TESTING.md, move it into its panel in
FirmToolsBeta (button folder, `lib/` package, HOWTO.md, `tools/make_tiles.py`, `layout:`)
and delete it here.

## Model Review (Review panel)
All-in-one review: Standards Audit, Links and Coordinates and Warnings in one pass.

1. Tick the checks (all three by default).
2. Pick the models, same choices as the Review buttons: open model, local folder,
   Forma folder, job file, linked models.
3. Links only, more than one model: pick the model whose coordinates are the reference.
4. Pick the results folder.

Each model is opened **once** (workshared models detached, user worksets closed unless a
chosen check is set to open them in `modelaudit/config.py`), read by every chosen check,
and closed without saving. Nothing is pinned or changed; use Links and Coordinates on the
open model to pin.

Results: `ModelReview_<date>_<time>\`
- `review.html` + `review_summary.csv`: one row per model (standards items, link problems
  and checks, warnings and warning types, anything that failed) with links to each report
- `Standards\`: the Standards Audit CSVs and `dashboard.html` (Build Dashboard can use it)
- `Links\`: `links_and_coordinates.html` and its CSVs
- `Warnings\`: `warnings.html` and its CSVs
- `review_log.txt`

Code: `lib/reviewall/` — `plan` and `summary` are pure (tests in `tests/test_reviewall.py`);
`runner` uses the Revit API and calls the modelaudit collectors and writers.
