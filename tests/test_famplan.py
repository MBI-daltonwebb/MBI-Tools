# -*- coding: utf-8 -*-
"""Tests for famplan (Family Batch). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelsetup import famplan as fp  # noqa: E402

GUID = u"5f6b3c1e-0a8d-4b0e-9c1f-111111111111"


def param(name, guid=u"", instance=False, formula=u""):
    return {"name": name, "guid": guid, "instance": instance, "formula": formula}


PARAMS = [param(u"Width"), param(u"Depth"), param(u"Area", formula=u"Width * Depth"),
          param(u"Manufacturer", guid=u"aaaa"), param(u"Old Note")]


def rules(**kw):
    r = fp.new_rules(u"C:\\sp.txt")
    r.update(kw)
    return r


def summary(actions):
    return [(a["kind"], a["name"], a["do"], a["note"]) for a in actions]


class RuleTests(unittest.TestCase):
    def test_parse_pairs(self):
        pairs, problems = fp.parse_pairs(u"Old Note => Note; Width=>W\nbad; => x")
        self.assertEqual(pairs, [(u"Old Note", u"Note"), (u"Width", u"W")])
        self.assertEqual(len(problems), 2)

    def test_parse_pairs_keeps_equals_in_formulas(self):
        pairs, _ = fp.parse_pairs(u"Flag => if(Width = 2', 1, 0)")
        self.assertEqual(pairs, [(u"Flag", u"if(Width = 2', 1, 0)")])

    def test_parse_names(self):
        self.assertEqual(fp.parse_names(u"A; B\n\nC ;"), [u"A", u"B", u"C"])

    def test_validate(self):
        self.assertEqual(fp.validate(rules(purge=True)), [])
        self.assertTrue(fp.validate(rules()))  # changes nothing
        self.assertTrue(fp.validate(rules(add=[{"guid": GUID, "name": u"X"}], sp_file=u"")))
        self.assertTrue(fp.validate(rules(rename=[{"from": u"A", "to": u"C"},
                                                  {"from": u"B", "to": u"c"}])))

    def test_save_load(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, u"r.json")
            r = rules(remove=[u"Größe"], purge=True)
            fp.save(path, r)
            self.assertEqual(fp.load(path), r)
        finally:
            shutil.rmtree(tmp)

    def test_summary(self):
        lines = fp.summary_lines(rules(add=[{"guid": GUID, "name": u"X", "instance": True}],
                                       purge=True))
        self.assertEqual(lines[0], u"Add shared parameter X (instance, group Other)")
        self.assertEqual(len(lines), 2)


class PlanTests(unittest.TestCase):
    def test_add(self):
        r = rules(add=[{"guid": GUID, "name": u"Room Code"},
                       {"guid": u"AAAA", "name": u"Manufacturer"},
                       {"guid": u"bbbb", "name": u"width"}])
        self.assertEqual(summary(fp.plan(r, PARAMS)), [
            (fp.ADD, u"Room Code", True, u""),
            (fp.ADD, u"Manufacturer", False, u"already there"),
            (fp.ADD, u"width", False, u"a different parameter already has this name")])

    def test_rename(self):
        r = rules(rename=[{"from": u"Old Note", "to": u"Note"},
                          {"from": u"Missing", "to": u"X"},
                          {"from": u"Manufacturer", "to": u"Maker"},
                          {"from": u"Width", "to": u"Depth"}])
        self.assertEqual([a["note"] for a in fp.plan(r, PARAMS)],
                         [u"", u"not in this family",
                          u"shared parameters keep their name (it comes from the file)",
                          u"the new name is taken"])

    def test_formula(self):
        r = rules(formulas=[{"name": u"Area", "formula": u"Width  *  Depth"},
                            {"name": u"Depth", "formula": u"Width / 2"},
                            {"name": u"Nope", "formula": u"1"}])
        self.assertEqual([(a["do"], a["note"]) for a in fp.plan(r, PARAMS)],
                         [(False, u"already set"), (True, u""), (False, u"not in this family")])

    def test_formula_on_renamed_parameter(self):
        r = rules(rename=[{"from": u"Old Note", "to": u"Note"}],
                  formulas=[{"name": u"Note", "formula": u"\"x\""}])
        self.assertTrue(all(a["do"] for a in fp.plan(r, PARAMS)))

    def test_remove(self):
        r = rules(remove=[u"Old Note", u"Width", u"Missing"])
        self.assertEqual([(a["do"], a["note"]) for a in fp.plan(r, PARAMS)],
                         [(True, u""), (False, u"used in the formula of Area"),
                          (False, u"not in this family")])

    def test_purge_and_changes(self):
        acts = fp.plan(rules(purge=True), PARAMS)
        self.assertEqual(summary(acts), [(fp.PURGE, u"", True, u"")])
        self.assertTrue(fp.has_changes(acts))
        self.assertFalse(fp.has_changes(fp.plan(rules(remove=[u"Missing"]), PARAMS)))


class PathTests(unittest.TestCase):
    def test_mirrored_path(self):
        self.assertEqual(fp.mirrored_path(u"C:\\Lib\\Doors\\D1.rfa", u"C:\\Lib", u"D:\\Out"),
                         u"D:\\Out\\Doors\\D1.rfa")
        self.assertEqual(fp.mirrored_path(u"E:\\Other\\D1.rfa", u"C:\\Lib", u"D:\\Out"),
                         u"D:\\Out\\D1.rfa")

    def test_report_rows(self):
        acts = fp.plan(rules(remove=[u"Old Note", u"Missing"]), PARAMS)
        acts[0]["result"] = u"removed"
        rows = fp.report_rows(u"D1.rfa", acts, u"saved")
        self.assertEqual([r[4] for r in rows], [u"removed", u"not in this family"])
        self.assertTrue(all(len(r) == len(fp.REPORT_HEADERS) for r in rows))
        self.assertEqual(fp.report_rows(u"D1.rfa", [], u"")[0][4], u"nothing to do")


class ValueTests(unittest.TestCase):
    def test_yes_no_and_int(self):
        self.assertEqual(fp.yes_no(u" Yes "), 1)
        self.assertEqual(fp.yes_no(u"false"), 0)
        self.assertIsNone(fp.yes_no(u"maybe"))
        self.assertEqual(fp.int_value(u"no"), 0)
        self.assertEqual(fp.int_value(u"12"), 12)
        self.assertEqual(fp.int_value(u"3.0"), 3)
        self.assertRaises(ValueError, fp.int_value, u"2.5")
        self.assertRaises(ValueError, fp.int_value, u"abc")

    def test_set_value_on_existing(self):
        r = rules(values=[{"name": u"width", "value": u"600 mm"}])
        acts = fp.plan(r, PARAMS)
        self.assertEqual(summary(acts), [(fp.VALUE, u"width", True, u"")])
        self.assertEqual(acts[0]["value"], u"600 mm")

    def test_value_skipped_when_missing_or_formula(self):
        r = rules(values=[{"name": u"Nope", "value": u"1"}, {"name": u"Area", "value": u"5"},
                          {"name": u"Depth", "value": u"2"}],
                  formulas=[{"name": u"Depth", "formula": u"Width / 2"}])
        notes = dict((a["name"], (a["do"], a["note"])) for a in fp.plan(r, PARAMS)
                     if a["kind"] == fp.VALUE)
        self.assertEqual(notes[u"Nope"], (False, u"not in this family"))
        self.assertFalse(notes[u"Area"][0])
        self.assertIn(u"formula", notes[u"Area"][1])
        self.assertFalse(notes[u"Depth"][0])

    def test_value_on_renamed_parameter(self):
        r = rules(rename=[{"from": u"Old Note", "to": u"Note"}],
                  values=[{"name": u"Note", "value": u"hello"}])
        acts = fp.plan(r, PARAMS)
        self.assertEqual([a["kind"] for a in acts], [fp.RENAME, fp.VALUE])
        self.assertTrue(acts[1]["do"])

    def test_add_then_write(self):
        r = rules(add=[{"guid": GUID, "name": u"Fire Rating", "instance": False,
                        "group_id": u"", "group_label": u"", "value": u"1 HR"}])
        acts = fp.plan(r, PARAMS)
        self.assertEqual(summary(acts), [(fp.ADD, u"Fire Rating", True, u""),
                                         (fp.VALUE, u"Fire Rating", True, u"")])
        self.assertIn(u"Value of Fire Rating: 1 HR", fp.summary_lines(r))

    def test_add_already_there_still_writes(self):
        r = rules(add=[{"guid": u"AAAA", "name": u"Manufacturer", "value": u"Acme"}])
        acts = fp.plan(r, PARAMS)
        self.assertEqual([(a["kind"], a["do"]) for a in acts],
                         [(fp.ADD, False), (fp.VALUE, True)])

    def test_add_name_clash_does_not_write(self):
        r = rules(add=[{"guid": GUID, "name": u"Width", "value": u"3"}])
        acts = fp.plan(r, PARAMS)
        self.assertEqual([(a["kind"], a["do"]) for a in acts],
                         [(fp.ADD, False), (fp.VALUE, False)])
        self.assertEqual(acts[1]["note"], u"the parameter wasn't added")

    def test_add_without_value_has_no_value_action(self):
        r = rules(add=[{"guid": GUID, "name": u"Fire Rating", "value": u"  "}])
        self.assertEqual([a["kind"] for a in fp.plan(r, PARAMS)], [fp.ADD])

    def test_validate_values(self):
        self.assertEqual(fp.validate(rules(values=[{"name": u"Width", "value": u"1"}])), [])
        self.assertTrue(fp.validate(rules(values=[{"name": u"", "value": u"1"}])))
        self.assertTrue(fp.validate(rules(values=[{"name": u"Width", "value": u"1"},
                                                  {"name": u"width", "value": u"2"}])))

    def test_old_rules_file_loads(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, u"r.json")
            with open(path, "w") as f:
                f.write('{"version": 1, "sp_file": "", "remove": ["Old Note"]}')
            r = fp.load(path)
            self.assertEqual(r["values"], [])
            self.assertEqual(fp.validate(r), [])
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
