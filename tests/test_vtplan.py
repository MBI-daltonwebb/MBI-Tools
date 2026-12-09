# -*- coding: utf-8 -*-
"""Tests for vtplan (View Templates). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelsetup import vtplan as vp  # noqa: E402


def sig(**extra):
    s = {u"View type": u"FloorPlan", u"Scale": u"96", u"Detail level": u"Medium",
         u"Filter: Fire Rated": u"visible; on; Proj line color 255,0,0"}
    for k, v in extra.items():
        k = k.replace(u"_", u" ")
        if v is None:
            s.pop(k, None)
        else:
            s[k] = v
    return s


FILTERS = {u"Fire Rated": u"Walls | Fire Rating has a value"}


class DifferencesTests(unittest.TestCase):
    def test_none(self):
        self.assertEqual(vp.differences(sig(), sig()), [])

    def test_changed_added_removed(self):
        here = sig(Scale=u"48", Detail_level=None)
        here[u"Hidden: Furniture"] = u"hidden"
        self.assertEqual(vp.differences(sig(), here), [
            u"Detail level: here (default), source Medium",
            u"Hidden: Furniture: here hidden, source (default)",
            u"Scale: here 48, source 96"])
        self.assertEqual(vp.differences(sig(), here, limit=1),
                         [u"Detail level: here (default), source Medium", u"... and 2 more"])


class PlanTests(unittest.TestCase):
    def test_actions(self):
        selected = {u"A Plan": sig(), u"B Plan": sig(), u"C Plan": sig(),
                    u"D Section": sig(View_type=u"Section")}
        target = {u"b plan": sig(), u"C Plan": sig(Scale=u"48"), u"D Section": sig()}
        acts = vp.plan(selected, target, FILTERS, FILTERS, replace=True)
        self.assertEqual([(a["name"], a["action"]) for a in acts],
                         [(u"A Plan", vp.COPY), (u"B Plan", vp.SAME), (u"C Plan", vp.REPLACE),
                          (u"D Section", vp.OTHER_TYPE)])
        self.assertEqual(acts[1]["target_name"], u"b plan")  # matched ignoring case
        self.assertEqual(acts[2]["differences"], [u"Scale: here 48, source 96"])
        self.assertEqual(acts[3]["differences"],
                         [u"View type: here FloorPlan, source Section"])

    def test_keep_when_not_replacing(self):
        acts = vp.plan({u"C": sig()}, {u"C": sig(Scale=u"48")}, {}, {}, replace=False)
        self.assertEqual(acts[0]["action"], vp.KEEP)

    def test_filter_conflicts(self):
        here = {u"fire rated": u"Walls | Fire Rating equals 1 HR"}
        acts = vp.plan({u"A": sig()}, {}, FILTERS, here, replace=True)
        self.assertEqual(acts[0]["filter_conflicts"], [u"Fire Rated"])
        acts = vp.plan({u"A": sig()}, {}, FILTERS, FILTERS, replace=True)
        self.assertEqual(acts[0]["filter_conflicts"], [])
        # Nothing to copy, nothing to warn about.
        acts = vp.plan({u"A": sig()}, {u"A": sig()}, FILTERS, here, replace=True)
        self.assertEqual(acts[0]["filter_conflicts"], [])

    def test_report(self):
        acts = vp.plan({u"A": sig(), u"C": sig()}, {u"C": sig(Scale=u"48")}, {}, {}, True)
        acts[0]["result"] = u"copied"
        rows = vp.report_rows(u"Model", acts)
        self.assertTrue(all(len(r) == len(vp.REPORT_HEADERS) for r in rows))
        self.assertEqual(rows[0][3], u"copied")
        self.assertEqual(rows[1][4], u"Scale: here 48, source 96")
        self.assertEqual(vp.counts(acts), {vp.COPY: 1, vp.REPLACE: 1})


if __name__ == "__main__":
    unittest.main()
