# -*- coding: utf-8 -*-
"""Flag Revit API that differs between Revit years (REVIT-VERSIONS.md).

Scans the pyRevit code for members that were removed or renamed in a Revit
we support. A line that already handles the difference (a fallback, a
getattr check) is marked with a comment `# api-ok: <why>` and is skipped.

    python tools/check_revit_api.py        # list findings, exit 1 if any

Add a rule here whenever REVIT-VERSIONS.md gets a new row we could trip on.
"""
from __future__ import print_function

import io
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCAN = ["FirmToolsBeta.extension", "FirmToolsLab.extension"]
MARK = "api-ok"

# (regex, what changed, what to do)
RULES = [
    (r"\.IntegerValue\b", "ElementId.IntegerValue removed in 2026",
     "use revit_utils.id_value"),
    (r"\bElementId\(\s*int\(", "ElementId(int) removed in 2026",
     "pass Int64 (see cobiedata._element_id)"),
    (r"\b(OMNICLASS|UNIFORMAT)_(CODE|DESCRIPTION)\b",
     "renamed CLASSIFICATION_* / ASSEMBLY_* in 2026", "look up both names (builtin_param)"),
    (r"\b(Omniclass|Uniformat)(Code|Description)\b",
     "ParameterTypeId renamed Classification*/Assembly* in 2026", "look up both names"),
    (r"OmniClass (Number|Title)", "display name is 'Classification Number/Title' in 2026",
     "use the BuiltInParameter, not the name"),
    (r"import[^\n]*\bBuiltInParameterGroup\b", "BuiltInParameterGroup removed in 2025",
     "GroupTypeId, or getattr(DB, 'BuiltInParameterGroup', None)"),
    (r"\bParameterFilterRuleFactory\.Create\w+Rule\([^)]*,\s*(True|False)\s*\)",
     "caseSensitive overloads removed in 2026", "drop the caseSensitive argument"),
    (r"\bViewportPositioning\b", "replaced by Viewport.ViewAnchor in 2026", ""),
    (r"\bSortingParameterId\b", "replaced by GetSortingParameterIdPath() in 2026", ""),
    (r"\.SlabShapeEditor\b", "replaced by GetSlabShapeEditor() in 2026", ""),
    (r"\bNewZone\(", "Document.NewZone removed in 2026", "use GenericZone"),
    (r"\.GetPolyloop\(", "removed in 2026", "use GetPolyloops()"),
    (r"\bIsPDFImportAvailable\b", "removed in 2026 (always true)", ""),
    (r"\bCefSharp\b", "CefSharp no longer ships with Revit 2026", ""),
]
_COMPILED = [(re.compile(p), why, fix) for p, why, fix in RULES]


def check_text(text, path="<text>"):
    """Findings in one file's text: [(path, line_no, line, why, fix)]."""
    out = []
    for no, line in enumerate(text.splitlines(), 1):
        if MARK in line:
            continue
        for rx, why, fix in _COMPILED:
            if rx.search(line):
                out.append((path, no, line.strip(), why, fix))
    return out


def scan(root=ROOT):
    out = []
    for top in SCAN:
        base = os.path.join(root, top)
        for folder, _dirs, files in os.walk(base):
            for name in files:
                if not name.endswith(".py"):
                    continue
                path = os.path.join(folder, name)
                with io.open(path, encoding="utf-8", errors="replace") as f:
                    rel = os.path.relpath(path, root).replace(os.sep, "/")
                    out.extend(check_text(f.read(), rel))
    return out


def main():
    found = scan()
    for path, no, line, why, fix in found:
        print(u"{0}:{1}: {2}{3}\n    {4}".format(
            path, no, why, (u" -> " + fix) if fix else u"", line))
    print(u"{0} finding(s). See REVIT-VERSIONS.md; mark handled lines '# {1}: <why>'.".format(
        len(found), MARK))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
