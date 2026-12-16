# -*- coding: utf-8 -*-
"""Tests for vfplan (View Templates, filters mode). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelsetup import vfplan as vf  # noqa: E402

PICKED = {u"Fire Rated": u"Walls | Fire Rating has a value",
          u"Demo": u"Walls, Doors | Phase Demolished equals Existing"}
RED = u"visible; on; Proj line color 255,0,0"


def tpl(filters=None, can=True, controls=True, view_type=u"FloorPlan"):
    return {"view_type": view_type, "can_filter": can, "controls_filters": controls,
            "filters": filters or {}}


class FilterPlanTests(unittest.TestCase):
    def test_add_same_different(self):
        here = {u"fire rated": PICKED[u"Fire Rated"], u"Demo": u"Walls | other rules"}
        out = vf.filter_plan(PICKED, here)
        self.assertEqual([(a["filter"], a["action"]) for a in out],
                         [(u"Demo", vf.DIFFERENT), (u"Fire Rated", vf.SAME)])
        self.assertEqual(out[1]["target_name"], u"fire rated")
        self.assertIn(u"here: Walls | other rules", vf.filter_note(out[0]))

    def test_not_in_model(self):
        out = vf.filter_plan(PICKED, {})
        self.assertEqual(set(a["action"] for a in out), set([vf.ADD]))


class TemplatesToUseTests(unittest.TestCase):
    def test_all_skips_templates_without_filters(self):
        ts = {u"B": tpl(), u"a": tpl(), u"Sched": tpl(can=False, view_type=u"Schedule")}
        self.assertEqual(vf.templates_to_use(ts, None), ([u"a", u"B"], []))

    def test_named_matches_case_and_reports_missing(self):
        ts = {u"A - Plan": tpl()}
        self.assertEqual(vf.templates_to_use(ts, [u" a - plan", u"Missing"]),
                         ([u"A - Plan"], [u"Missing"]))


class TemplatePlanTests(unittest.TestCase):
    def actions(self, templates, wanted=None, graphics=None, update=False, here_filters=None):
        p = vf.plan(PICKED, here_filters or {}, templates, wanted, graphics or {}, update)
        return p, [(a["template"], a["filter"], a["action"]) for a in p["templates"]]

    def test_assign_to_every_template(self):
        p, got = self.actions({u"T1": tpl(), u"T2": tpl()})
        self.assertEqual(got, [(u"T1", u"Demo", vf.ASSIGN), (u"T1", u"Fire Rated", vf.ASSIGN),
                               (u"T2", u"Demo", vf.ASSIGN), (u"T2", u"Fire Rated", vf.ASSIGN)])
        self.assertEqual(len(vf.filters_to_copy(p)), 2)
        self.assertTrue(vf.has_work(p))

    def test_default_state_without_source_graphics(self):
        p, _ = self.actions({u"T1": tpl()}, graphics={u"Demo": RED})
        states = dict((a["filter"], a["state"]) for a in p["templates"])
        self.assertEqual(states, {u"Demo": RED, u"Fire Rated": vf.DEFAULT_STATE})

    def test_already_same_graphics(self):
        _, got = self.actions({u"T1": tpl({u"demo": RED})}, graphics={u"Demo": RED})
        self.assertIn((u"T1", u"Demo", vf.ALREADY), got)

    def test_different_graphics_left_or_updated(self):
        t = {u"T1": tpl({u"Demo": u"hidden; on"})}
        p, got = self.actions(t, graphics={u"Demo": RED})
        self.assertIn((u"T1", u"Demo", vf.ALREADY), got)
        note = [a["note"] for a in p["templates"] if a["filter"] == u"Demo"][0]
        self.assertIn(u"here: hidden; on", note)
        p, got = self.actions(t, graphics={u"Demo": RED}, update=True)
        self.assertIn((u"T1", u"Demo", vf.UPDATE), got)

    def test_missing_and_cant(self):
        ts = {u"Sched": tpl(can=False, view_type=u"Schedule")}
        p, got = self.actions(ts, wanted=[u"Sched", u"Nope"])
        self.assertEqual(got, [(u"Nope", vf.ALL, vf.NO_TEMPLATE), (u"Sched", vf.ALL, vf.CANT)])
        self.assertFalse(vf.has_work(p))
        self.assertTrue(all(fa.get("unused") for fa in p["filters"]))
        self.assertEqual(vf.filters_to_copy(p), [])

    def test_notes_for_model_filter_and_uncontrolled(self):
        here = {u"Demo": u"Walls | other rules"}
        p, _ = self.actions({u"T1": tpl(controls=False)}, here_filters=here)
        note = [a["note"] for a in p["templates"] if a["filter"] == u"Demo"][0]
        self.assertIn(u"model's own filter", note)
        self.assertIn(u"doesn't control Filters", note)

    def test_report_rows(self):
        p, _ = self.actions({u"T1": tpl()})
        p["filters"][0]["result"] = u"copied"
        rows = vf.report_rows(u"M1", p, u"synced")
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0], [u"M1", u"-", u"Demo", u"Copy into the model", u"copied",
                                   u"", u"synced"])
        self.assertEqual(rows[2][1:4], [u"T1", u"Demo", u"Add to the template"])
        self.assertTrue(all(len(r) == len(vf.REPORT_HEADERS) for r in rows))
        self.assertEqual(vf.counts(p), {vf.ASSIGN: 2})


if __name__ == "__main__":
    unittest.main()
