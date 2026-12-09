# -*- coding: utf-8 -*-
"""Tests for piplan (Project Info across models). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelsetup import piplan as pp  # noqa: E402

GUID = u"5F6B3C1E-0A8D-4B0E-9C1F-111111111111"


def param(kind, ident, name, value, spec=pp.TEXT, readonly=False):
    return {u"key": pp.key_for(kind, ident), u"name": name, u"kind": kind,
            u"spec": spec, u"value": value, u"readonly": readonly}


def model(label, *params):
    return {u"label": label, u"params": dict((p[u"key"], p) for p in params)}


def name_p(value):
    return param(pp.BUILTIN, u"PROJECT_NAME", u"Project Name", value)


def number_p(value):
    return param(pp.BUILTIN, u"PROJECT_NUMBER", u"Project Number", value)


def phase_p(value, spec=pp.TEXT):
    return param(pp.SHARED, GUID, u"Design Phase", value, spec)


class KeyTests(unittest.TestCase):

    def test_shared_key_ignores_case_and_spaces(self):
        self.assertEqual(pp.key_for(pp.SHARED, u" " + GUID + u" "),
                         pp.key_for(pp.SHARED, GUID.lower()))

    def test_kinds_get_different_keys(self):
        self.assertNotEqual(pp.key_for(pp.PROJECT, u"X"), pp.key_for(pp.BUILTIN, u"X"))


class ValueTests(unittest.TestCase):

    def test_yes_no_spellings_match(self):
        self.assertTrue(pp.same(pp.YESNO, u"yes", u"Yes"))
        self.assertTrue(pp.same(pp.YESNO, u"1", u"true"))
        self.assertFalse(pp.same(pp.YESNO, u"Yes", u"No"))

    def test_text_compared_exactly(self):
        self.assertFalse(pp.same(pp.TEXT, u"Acme", u"Acme "))
        self.assertFalse(pp.same(pp.TEXT, u"Acme", u"acme"))

    def test_numbers_ignore_outer_spaces(self):
        self.assertTrue(pp.same(pp.NUMBER, u" 12.5 ", u"12.5"))

    def test_check_value(self):
        self.assertIsNone(pp.check_value(pp.TEXT, u""))
        self.assertIsNone(pp.check_value(pp.YESNO, u"No"))
        self.assertIsNotNone(pp.check_value(pp.YESNO, u"maybe"))
        self.assertIsNone(pp.check_value(pp.INTEGER, u" 42 "))
        self.assertIsNotNone(pp.check_value(pp.INTEGER, u"4.2"))
        self.assertIsNotNone(pp.check_value(pp.NUMBER, u"  "))
        self.assertIsNone(pp.check_value(pp.NUMBER, u"12 m"))
        self.assertIsNotNone(pp.check_value(pp.OTHER, u"x"))

    def test_yesno_int(self):
        self.assertEqual(pp.yesno_int(u"Yes"), 1)
        self.assertEqual(pp.yesno_int(u"false"), 0)


class RowTests(unittest.TestCase):

    def test_same_differs_missing(self):
        models = [model(u"HOST", name_p(u"Clinic"), number_p(u"PN1"), phase_p(u"DD")),
                  model(u"MECH", name_p(u"Clinic"), number_p(u"PN2")),
                  model(u"ELECT", name_p(u"Clinic"), number_p(u"PN1"), phase_p(u"DD"))]
        by_name = dict((r[u"name"], r) for r in pp.rows(models))
        self.assertEqual(by_name[u"Project Name"][u"tone"], pp.TONE_SAME)
        self.assertEqual(by_name[u"Project Number"][u"tone"], pp.TONE_DIFFERS)
        self.assertEqual(by_name[u"Design Phase"][u"status"], u"Missing in 1")
        self.assertEqual(by_name[u"Design Phase"][u"values"], [u"DD", pp.MISSING_MARK, u"DD"])

    def test_unloaded_model_is_unknown_not_missing(self):
        models = [model(u"HOST", name_p(u"A")), {u"label": u"MECH", u"params": None}]
        r = pp.rows(models)[0]
        self.assertEqual(r[u"values"], [u"A", pp.UNKNOWN_MARK])
        self.assertEqual(r[u"tone"], pp.TONE_SAME)

    def test_order_builtins_then_shared_then_project(self):
        proj = param(pp.PROJECT, u"Alpha", u"Alpha", u"x")
        models = [model(u"HOST", proj, phase_p(u"DD"), number_p(u"1"), name_p(u"A"))]
        self.assertEqual([r[u"name"] for r in pp.rows(models)],
                         [u"Project Name", u"Project Number", u"Design Phase", u"Alpha"])

    def test_project_parameters_are_listed_only_from_host(self):
        host_project = param(pp.PROJECT, u"HostOnly", u"Host Only", u"host")
        same_project = param(pp.PROJECT, u"HostOnly", u"Host Only", u"link")
        link_project = param(pp.PROJECT, u"LinkOnly", u"Link Only", u"link")
        models = [
            {u"label": u"HOST", u"host": True,
             u"params": {host_project[u"key"]: host_project}},
            {u"label": u"LINK", u"host": False,
             u"params": {same_project[u"key"]: same_project,
                         link_project[u"key"]: link_project}},
        ]
        rows = dict((r[u"name"], r) for r in pp.rows(models))
        self.assertIn(u"Host Only", rows)
        self.assertEqual(rows[u"Host Only"][u"values"], [u"host", u"link"])
        self.assertNotIn(u"Link Only", rows)

    def test_shared_parameters_are_listed_only_from_host(self):
        host_shared = param(pp.SHARED, GUID, u"Host Shared", u"host")
        same_shared = param(pp.SHARED, GUID, u"Host Shared", u"link")
        link_shared = param(pp.SHARED, GUID + u"-other", u"Link Shared", u"link")
        models = [
            {u"label": u"HOST", u"host": True,
             u"params": {host_shared[u"key"]: host_shared}},
            {u"label": u"LINK", u"host": False,
             u"params": {same_shared[u"key"]: same_shared,
                         link_shared[u"key"]: link_shared}},
        ]
        rows = dict((r[u"name"], r) for r in pp.rows(models))
        self.assertIn(u"Host Shared", rows)
        self.assertEqual(rows[u"Host Shared"][u"values"], [u"host", u"link"])
        self.assertNotIn(u"Link Shared", rows)

    def test_read_only_everywhere_is_hidden(self):
        ro = param(pp.BUILTIN, u"EDITED_BY", u"Edited by", u"me", readonly=True)
        self.assertEqual(pp.rows([model(u"HOST", ro)]), [])

    def test_edit_marks_change(self):
        models = [model(u"HOST", name_p(u"A"))]
        edits = {name_p(u"")[u"key"]: {u"name": u"Project Name", u"kind": pp.BUILTIN,
                                       u"spec": pp.TEXT, u"value": u"B"}}
        r = pp.rows(models, edits)[0]
        self.assertEqual((r[u"tone"], r[u"new"]), (pp.TONE_CHANGE, u"B"))

    def test_filter(self):
        models = [model(u"HOST", name_p(u"Clinic"), number_p(u"PN1")),
                  model(u"MECH", name_p(u"Clinic"), number_p(u"PN2"))]
        all_rows = pp.rows(models)
        self.assertEqual([r[u"name"] for r in pp.filter_rows(all_rows, True)],
                         [u"Project Number"])
        self.assertEqual([r[u"name"] for r in pp.filter_rows(all_rows, search=u"pn2")],
                         [u"Project Number"])
        self.assertEqual(len(pp.filter_rows(all_rows, search=u"clin")), 1)


class PlanTests(unittest.TestCase):

    def edits(self, *pairs):
        out = {}
        for p, value in pairs:
            edit, problem = pp.make_edit(p, value)
            self.assertIsNone(problem)
            out[p[u"key"]] = edit
        return out

    def test_make_edit_rejects_bad_value(self):
        edit, problem = pp.make_edit(phase_p(u"", pp.INTEGER), u"abc")
        self.assertIsNone(edit)
        self.assertIn(u"Design Phase", problem)

    def test_make_edit_normalizes_yes_no(self):
        edit, _ = pp.make_edit(phase_p(u"", pp.YESNO), u"y")
        self.assertEqual(edit[u"value"], u"Yes")

    def test_shared_parameter_setup_adds_only_shared_edits_to_project_information(self):
        edits = {
            pp.key_for(pp.SHARED, GUID): {
                u"name": u"Design Phase", u"kind": pp.SHARED, u"spec": pp.YESNO,
                u"value": u"No", u"group": u"autodesk.parameter.group:identityData-1.0.0",
                u"group_label": u"Identity Data",
            },
            name_p(u"")[u"key"]: {
                u"name": u"Project Name", u"kind": pp.BUILTIN, u"spec": pp.TEXT,
                u"value": u"Clinic",
            },
        }
        setup = pp.shared_parameter_setup(edits)
        self.assertEqual(len(setup[u"parameters"]), 1)
        self.assertEqual(setup[u"parameters"][0], {
            u"guid": GUID.lower(), u"name": u"Design Phase", u"datatype": u"YESNO",
            u"instance": True, u"categories": [u"OST_ProjectInformation"],
            u"group": u"autodesk.parameter.group:identityData-1.0.0",
            u"group_label": u"Identity Data",
        })

    def test_plan_actions(self):
        edits = self.edits((name_p(u""), u"Clinic"), (number_p(u""), u"PN1"),
                           (phase_p(u""), u"CD"))
        target = model(u"MECH", name_p(u"Clinic"), number_p(u"PN2"))[u"params"]
        actions = dict((a[u"name"], a) for a in pp.plan_model(target, edits))
        self.assertEqual(actions[u"Project Name"][u"action"], pp.SAME)
        self.assertEqual(actions[u"Project Number"][u"action"], pp.SET)
        self.assertEqual(actions[u"Project Number"][u"old"], u"PN2")
        self.assertEqual(actions[u"Design Phase"][u"action"], pp.MISSING)
        self.assertEqual(len(pp.to_set(pp.plan_model(target, edits))), 1)

    def test_matching_values_do_not_require_opening_model(self):
        edits = self.edits((name_p(u""), u"Clinic"))
        target = model(u"MECH", name_p(u"Clinic"))[u"params"]
        self.assertFalse(pp.needs_model_open(target, edits))

    def test_changed_or_unknown_model_requires_opening(self):
        edits = self.edits((name_p(u""), u"Clinic"))
        target = model(u"MECH", name_p(u"Old name"))[u"params"]
        self.assertTrue(pp.needs_model_open(target, edits))
        self.assertTrue(pp.needs_model_open(None, edits))

    def test_missing_shared_parameter_requires_open_only_when_add_enabled(self):
        edits = self.edits((phase_p(u""), u"DD"))
        self.assertFalse(pp.needs_model_open({}, edits))
        self.assertTrue(pp.needs_model_open({}, edits, add_missing_shared=True))

    def test_model_spec_decides(self):
        """A project parameter matched by name can be a number in another model."""
        host = param(pp.PROJECT, u"Floors", u"Floors", u"three")
        other = param(pp.PROJECT, u"Floors", u"Floors", u"3", pp.INTEGER)
        edits = self.edits((host, u"four"))
        a = pp.plan_model({other[u"key"]: other}, edits)[0]
        self.assertEqual(a[u"action"], pp.BAD)

    def test_read_only_not_set(self):
        ro = param(pp.BUILTIN, u"PROJECT_NAME", u"Project Name", u"A", readonly=True)
        edits = self.edits((name_p(u""), u"B"))
        self.assertEqual(pp.plan_model({ro[u"key"]: ro}, edits)[0][u"action"], pp.READONLY)

    def test_read_only_parameter_already_matching_is_already_set(self):
        ro = param(pp.BUILTIN, u"PROJECT_NAME", u"Project Name", u"A", readonly=True)
        edits = self.edits((name_p(u""), u"A"))
        self.assertEqual(pp.plan_model({ro[u"key"]: ro}, edits)[0][u"action"], pp.SAME)

    def test_linked_copy_readonly_flag_does_not_block_source_model_write_plan(self):
        ro = param(pp.SHARED, GUID, u"Design Phase", u"DD", readonly=True)
        edits = self.edits((phase_p(u""), u"CD"))
        preview = pp.linked_write_preview({ro[u"key"]: ro})
        self.assertTrue(ro[u"readonly"])
        self.assertFalse(preview[ro[u"key"]][u"readonly"])
        self.assertTrue(pp.needs_model_open(preview, edits))
        self.assertEqual(pp.plan_model(preview, edits)[0][u"action"], pp.SET)

    def test_report_row(self):
        edits = self.edits((name_p(u""), u"Clinic"), (number_p(u""), u"PN1"),
                           (phase_p(u""), u"CD"))
        target = model(u"MECH", name_p(u"Clinic"), number_p(u"PN2"))[u"params"]
        actions = pp.plan_model(target, edits)
        for a in pp.to_set(actions):
            a[u"result"] = u"failed: owned by Pat"
        row = pp.report_row(u"MECH", actions, u"no changes")
        self.assertEqual(row, [u"MECH", u"-", u"Project Name", u"Design Phase",
                               u"Project Number", u"no changes"])

    def test_failed_missing_parameter_is_reported_as_could_not_set(self):
        action = {u"key": pp.key_for(pp.SHARED, GUID), u"name": u"Design Phase",
                  u"action": pp.MISSING, u"result": u"failed: name conflict"}
        self.assertEqual(pp.report_row(u"MECH", [action], u"no changes"),
                         [u"MECH", u"-", u"-", u"-", u"Design Phase", u"no changes"])

    def test_added_parameter_is_reported_as_set_even_when_its_value_already_matches(self):
        action = {u"key": pp.key_for(pp.SHARED, GUID), u"name": u"Design Phase",
                  u"action": pp.SAME, u"old": u"No", u"new": u"No",
                  u"binding_added": True}
        self.assertEqual(pp.report_row(u"MECH", [action], u"saved"),
                         [u"MECH", u"Design Phase", u"-", u"-", u"-", u"saved"])

    def test_summary(self):
        edits = self.edits((number_p(u""), u"PN1"), (phase_p(u""), u"CD"))
        models = [model(u"HOST", number_p(u"PN1"), phase_p(u"DD")),
                  model(u"MECH", number_p(u"PN2")),
                  {u"label": u"PLUM", u"params": None},
                  model(u"SKIPPED", number_p(u"PN9"))]
        lines = pp.summary(models, edits, set([u"HOST", u"MECH", u"PLUM"]))
        self.assertEqual(lines, [u"HOST: 1 to set",
                                 u"MECH: 1 to set, 1 not in model",
                                 u"PLUM: not loaded, checked when it's opened"])

    def test_csv_rows(self):
        models = [model(u"HOST", name_p(u"A")), model(u"MECH", name_p(u"B"))]
        out = pp.csv_rows(pp.rows(models), [u"HOST", u"MECH"])
        self.assertEqual(out[0], [u"Parameter", u"Kind", u"Status", u"New value",
                                  u"HOST", u"MECH"])
        self.assertEqual(out[1], [u"Project Name", pp.BUILTIN, u"Differs", u"", u"A", u"B"])


if __name__ == "__main__":
    unittest.main()
