# -*- coding: utf-8 -*-
"""Revit API differences between years are flagged (tools/check_revit_api.py, REVIT-VERSIONS.md)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import check_revit_api as chk  # noqa: E402


class CheckRevitApiTests(unittest.TestCase):
    def test_flags_removed_and_renamed(self):
        text = u"\n".join([
            u"n = eid.IntegerValue",
            u"e = ElementId(int(x))",
            u"p = el.get_Parameter(BuiltInParameter.OMNICLASS_CODE)",
            u"p = el.LookupParameter('OmniClass Number')",
            u"from Autodesk.Revit.DB import BuiltInParameterGroup",
            u"r = ParameterFilterRuleFactory.CreateEqualsRule(pid, 'A', False)",
        ])
        self.assertEqual(len(chk.check_text(text)), 6)

    def test_marked_and_safe_lines_pass(self):
        text = u"\n".join([
            u"return element_id.IntegerValue  # api-ok: fallback",
            u"n = revit_utils.id_value(eid)",
            u"e = ElementId(Int64(int(x)))",
            u"bipg = getattr(DB, 'BuiltInParameterGroup', None)",
            u"r = ParameterFilterRuleFactory.CreateEqualsRule(pid, 'A')",
        ])
        self.assertEqual(chk.check_text(text), [])

    def test_repo_has_no_unflagged_findings(self):
        found = chk.scan()
        self.assertEqual(found, [], "\n".join(
            u"{0}:{1}: {3}".format(*f) for f in found) + "\nSee REVIT-VERSIONS.md")


if __name__ == "__main__":
    unittest.main()
