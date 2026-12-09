"""Make the COBie crosswalk CSV starter from the crosswalk workbook.

One row per OmniClass 13/23 class in the VA FM Data scope (no hierarchy-only
parents), Source SEPS (Table 13) or JSN (Table 23), Code and Status blank.
Fill in the SEPS room code or JSN, copy a row when several codes share a class,
set Status to Approved. Rows without Approved are not used by COBie Data.

Run from the repo root (needs openpyxl):
  python tools/make_crosswalk_csv.py
  python tools/make_crosswalk_csv.py "COBie/classifications/VA COBie Crosswalk Starter.csv"

Won't overwrite an existing CSV (it may already have codes filled in).
"""
import os
import sys

from openpyxl import load_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(ROOT, "FirmToolsBeta.extension", "lib"))

from modelaudit import csvio  # noqa: E402
from modelsetup import cobieplan  # noqa: E402

FOLDER = os.path.join(ROOT, "COBie", "classifications")
WORKBOOK = os.path.join(FOLDER, "OmniClass to VA COBie Crosswalk.xlsx")
SHEETS = ["T13 Spaces Crosswalk", "T23 Products Crosswalk"]


def entries(path):
    wb = load_workbook(path, read_only=True)
    for name in SHEETS:
        rows = wb[name].iter_rows(values_only=True)
        head = list(next(rows))
        code, title, req = head.index("Code"), head.index("Name"), head.index("VA requirement")
        for r in rows:
            yield r[code], r[title], r[req]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FOLDER, "VA COBie Crosswalk Starter.csv")
    if os.path.exists(out):
        sys.exit("{0} already exists; not overwritten.".format(out))
    rows = cobieplan.starter_rows(entries(WORKBOOK))
    heads = cobieplan.CROSSWALK_HEADERS
    csvio.write_csv(out, heads, [[r[h] for h in heads] for r in rows])
    seps = sum(1 for r in rows if r["Source"] == cobieplan.SEPS)
    print("{0}: {1} SEPS rows, {2} JSN rows".format(out, seps, len(rows) - seps))


if __name__ == "__main__":
    main()
