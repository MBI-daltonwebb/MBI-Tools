# -*- coding: utf-8 -*-
"""Tests for Model Setup's pure-Python modules (no Revit needed).

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelsetup import spfile, spgroup, spplan, spsetup  # noqa: E402

G1 = u"5f6b3c1e-0a8d-4b0e-9c1f-111111111111"
G2 = u"5f6b3c1e-0a8d-4b0e-9c1f-222222222222"
G3 = u"5f6b3c1e-0a8d-4b0e-9c1f-333333333333"

SP_TEXT = u"\r\n".join([
    u"# This is a Revit shared parameter file.",
    u"# Do not edit manually.",
    u"*META\tVERSION\tMINVERSION",
    u"META\t2\t1",
    u"*GROUP\tID\tNAME",
    u"GROUP\t1\tIdentity",
    u"GROUP\t2\tMEP",
    u"*PARAM\tGUID\tNAME\tDATATYPE\tDATACATEGORY\tGROUP\tVISIBLE\tDESCRIPTION\tUSERMODIFIABLE"
    u"\tHIDEWHENNOEDITABLE",
    u"PARAM\t{0}\tRoom_Code\tTEXT\t\t1\t1\tCode from the brief\t1\t0".format(G1),
    u"PARAM\t{{{0}}}\tFlow Größe\tautodesk.spec.aec.hvac:airFlow-2.0.0\t\t2\t0\t\t1\t0".format(
        G2.upper()),
    u"PARAM\tnot-a-guid\tBroken\tTEXT\t\t1\t1\t\t1\t0",
    u"",
])


class SpFileTests(unittest.TestCase):
    def test_parse(self):
        data = spfile.parse(SP_TEXT)
        self.assertEqual(data["groups"], {u"1": u"Identity", u"2": u"MEP"})
        self.assertEqual([p["name"] for p in data["params"]], [u"Room_Code", u"Flow Größe"])
        room, flow = data["params"]
        self.assertEqual(room["guid"], G1)
        self.assertEqual(room["group"], u"Identity")
        self.assertEqual(room["description"], u"Code from the brief")
        self.assertTrue(room["visible"])
        self.assertEqual(flow["guid"], G2)  # braces and capitals removed
        self.assertFalse(flow["visible"])
        self.assertEqual(len(data["problems"]), 1)
        self.assertIn(u"Line 11", data["problems"][0])

    def test_old_file_without_description_columns(self):
        text = u"\n".join([
            u"*GROUP\tID\tNAME", u"GROUP\t3\tOld",
            u"*PARAM\tGUID\tNAME\tDATATYPE\tDATACATEGORY\tGROUP\tVISIBLE",
            u"PARAM\t{0}\tOldOne\tLENGTH\t\t3\t1".format(G3)])
        p = spfile.parse(text)["params"][0]
        self.assertEqual((p["name"], p["group"], p["datatype"], p["description"]),
                         (u"OldOne", u"Old", u"LENGTH", u""))

    def test_duplicates_reported(self):
        text = SP_TEXT + u"PARAM\t{0}\tRoom_Code\tTEXT\t\t1\t1\t\t1\t0\n".format(G3)
        problems = spfile.parse(text)["problems"]
        self.assertTrue(any(u"Room_Code" in p and u"different GUIDs" in p for p in problems))

    def test_encodings(self):
        tmp = tempfile.mkdtemp()
        try:
            for enc, bom in (("utf-16", b""), ("utf-8", b"\xef\xbb\xbf"), ("utf-8", b""),
                             ("utf-16-le", b"")):
                path = os.path.join(tmp, "sp.txt")
                with io.open(path, "wb") as f:
                    f.write(bom + SP_TEXT.encode(enc))
                names = [p["name"] for p in spfile.read(path)["params"]]
                self.assertEqual(names, [u"Room_Code", u"Flow Größe"], enc)
            with io.open(path, "wb") as f:  # ANSI, as Notepad used to save it
                f.write(SP_TEXT.encode("cp1252"))
            self.assertEqual(spfile.read(path)["params"][1]["name"], u"Flow Größe")
        finally:
            shutil.rmtree(tmp)

    def test_datatype_label_and_label(self):
        self.assertEqual(spfile.datatype_label(u"TEXT"), u"TEXT")
        self.assertEqual(spfile.datatype_label(u"autodesk.spec.aec:length-2.0.0"), u"LENGTH")
        self.assertEqual(spfile.datatype_label(u"autodesk.spec:spec.string-2.0.0"), u"STRING")
        for datatype in (u"YESNO", u"Yes/No", u"autodesk.spec:spec.bool-1.0.0",
                         u"autodesk.spec:spec.boolean.yesno-1.0.0"):
            self.assertTrue(spfile.is_yes_no_datatype(datatype), datatype)
        self.assertFalse(spfile.is_yes_no_datatype(u"TEXT"))
        self.assertEqual(spfile.label({"group": u"Identity", "name": u"A", "datatype": u"TEXT"}),
                         u"Identity: A (TEXT)")
        self.assertEqual(spfile.label({"group": u"", "name": u"A", "datatype": u""}), u"A")

    def test_label_shows_hidden_and_description(self):
        room, flow = spfile.parse(SP_TEXT)["params"]
        self.assertEqual(spfile.label(room), u"Identity: Room_Code (TEXT) - Code from the brief")
        self.assertEqual(spfile.label(flow), u"MEP: Flow Größe (AIRFLOW) [hidden]")
        long_desc = u"Word  " * 30 + u"\tend"
        text = spfile.label({"group": u"", "name": u"A", "datatype": u"TEXT",
                             "description": long_desc})
        desc = text.split(u" - ", 1)[1]
        self.assertEqual(len(desc), spfile.LABEL_DESCRIPTION_CHARS)
        self.assertTrue(desc.endswith(u"..."))
        self.assertNotIn(u"  ", desc)

    def test_norm_guid(self):
        self.assertEqual(spfile.norm_guid(u"{%s}" % G1.upper()), G1)
        self.assertEqual(spfile.norm_guid(u"nope"), u"")
        self.assertEqual(spfile.norm_guid(None), u"")


def _p(guid, name):
    return {"guid": guid, "name": name, "datatype": u"TEXT"}


class SetupTests(unittest.TestCase):
    def test_add_sets_and_merge(self):
        s = spsetup.new_setup(u"S:\\sp.txt")
        probs = spsetup.add_set(s, [_p(G1, u"A"), _p(G2, u"B")], True, [u"OST_Doors"],
                                u"grp:id", u"Identity Data", {u"OST_Doors": u"Doors"})
        self.assertEqual(probs, [])
        # A again with more categories: merged, group kept
        probs = spsetup.add_set(s, [_p(G1, u"A")], True, [u"OST_Doors", u"OST_Walls"],
                                u"grp:other", u"Other")
        self.assertEqual(probs, [])
        a = s["parameters"][0]
        self.assertEqual(a["categories"], [u"OST_Doors", u"OST_Walls"])
        self.assertEqual(a["group"], u"grp:id")
        # B as type: refused
        probs = spsetup.add_set(s, [_p(G2, u"B")], False, [u"OST_Rooms"], u"", u"")
        self.assertEqual(len(probs), 1)
        self.assertIn(u"instance", probs[0])
        self.assertEqual(s["parameters"][1]["categories"], [u"OST_Doors"])
        self.assertEqual(spsetup.summary_lines(s)[0], u"A: Instance, Identity Data. Doors, Walls")

    def test_save_load_round_trip(self):
        tmp = tempfile.mkdtemp()
        try:
            s = spsetup.new_setup(u"S:\\Größe\\sp.txt")
            spsetup.add_set(s, [_p(G1, u"Größe")], False, [u"OST_Rooms"], u"", u"Other")
            path = os.path.join(tmp, "setup.json")
            spsetup.save(path, s)
            back = spsetup.load(path)
            self.assertEqual(back["parameters"][0]["name"], u"Größe")
            self.assertFalse(back["parameters"][0]["instance"])
            self.assertEqual(back["shared_parameter_file"], u"S:\\Größe\\sp.txt")
        finally:
            shutil.rmtree(tmp)

    def test_load_rejects_bad_files(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "bad.json")
            for content in (u"not json", json.dumps({"parameters": []}),
                            json.dumps({"parameters": [{"name": u"A", "guid": u"x"}]})):
                with io.open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.assertRaises(ValueError, spsetup.load, path)
        finally:
            shutil.rmtree(tmp)

    def test_load_normalizes_guid(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "s.json")
            with io.open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"parameters": [{"name": u"A", "guid": u"{%s}" % G1.upper(),
                                                    "instance": 1, "categories": [u"OST_Doors"]}]}))
            p = spsetup.load(path)["parameters"][0]
            self.assertEqual((p["guid"], p["instance"], p["group"]), (G1, True, u""))
        finally:
            shutil.rmtree(tmp)

    def test_missing_from_file(self):
        s = spsetup.new_setup(u"")
        spsetup.add_set(s, [_p(G1, u"A"), _p(G3, u"C")], True, [u"OST_Doors"], u"", u"")
        file_params = spfile.parse(SP_TEXT)["params"]
        self.assertEqual([p["name"] for p in spsetup.missing_from_file(s, file_params)], [u"C"])


def _want(guid=G1, name=u"Room_Code", instance=True, cats=(u"OST_Doors", u"OST_Rooms")):
    return {"guid": guid, "name": name, "instance": instance, "categories": list(cats)}


def _have(guid=G1, name=u"Room_Code", bound=True, instance=True, cats=(u"OST_Doors",)):
    return {"guid": guid, "name": name, "bound": bound, "instance": instance,
            "categories": list(cats)}


class PlanTests(unittest.TestCase):
    def test_add_when_missing(self):
        a = spplan.plan_parameter(_want(), [])
        self.assertEqual((a["action"], a["categories"]), (spplan.ADD, [u"OST_Doors", u"OST_Rooms"]))

    def test_add_only_available_categories(self):
        a = spplan.plan_parameter(_want(), [], available={u"OST_Doors"})
        self.assertEqual((a["action"], a["categories"], a["missing_categories"]),
                         (spplan.ADD, [u"OST_Doors"], [u"OST_Rooms"]))
        a = spplan.plan_parameter(_want(), [], available=set())
        self.assertEqual(a["action"], spplan.SKIP)

    def test_add_missing_categories(self):
        a = spplan.plan_parameter(_want(), [_have(cats=(u"OST_Doors", u"OST_Walls"))])
        self.assertEqual((a["action"], a["categories"]), (spplan.ADD_CATEGORIES, [u"OST_Rooms"]))

    def test_already_there(self):
        a = spplan.plan_parameter(_want(), [_have(cats=(u"OST_Rooms", u"OST_Doors"))])
        self.assertEqual(a["action"], spplan.OK)

    def test_instance_type_mismatch_skipped(self):
        a = spplan.plan_parameter(_want(), [_have(instance=False)])
        self.assertEqual(a["action"], spplan.SKIP)
        self.assertIn(u"type parameter", a["note"])

    def test_same_name_other_guid_skipped(self):
        a = spplan.plan_parameter(_want(), [_have(guid=G2, name=u"room_code")])
        self.assertEqual(a["action"], spplan.SKIP)
        self.assertIn(G2, a["note"])
        a = spplan.plan_parameter(_want(), [_have(guid=None)])
        self.assertIn(u"project parameter", a["note"])
        a = spplan.plan_parameter(_want(), [_have(guid=G2, bound=False)])
        self.assertIn(u"only in families", a["note"])

    def test_same_guid_only_in_families_is_added(self):
        a = spplan.plan_parameter(_want(), [_have(bound=False, instance=None, cats=())])
        self.assertEqual(a["action"], spplan.ADD)

    def test_model_counts_and_report(self):
        setup = {"parameters": [_want(), _want(guid=G2, name=u"B")]}
        acts = spplan.plan_model(setup, [_have(cats=(u"OST_Doors", u"OST_Rooms"))],
                                 available={u"OST_Doors", u"OST_Rooms"})
        self.assertEqual(spplan.counts(acts)[spplan.OK], 1)
        self.assertEqual(spplan.counts(acts)[spplan.ADD], 1)
        self.assertTrue(spplan.has_changes(acts))
        self.assertEqual(spplan.describe_action(acts[1]), u"B: add on Doors, Rooms")
        self.assertFalse(spplan.has_changes(acts[:1]))
        a = spplan.plan_parameter(_want(), [], available={u"OST_Doors"})
        self.assertEqual(spplan.describe_action(a, lambda c: c[4:]),
                         u"Room_Code: add on Doors (not in this model: Rooms)")


class ParameterGroupPlanTests(unittest.TestCase):
    def test_move_only_parameters_not_already_in_target_group(self):
        parameters = [_want(), _want(guid=G2, name=u"B"),
                      _want(guid=G3, name=u"C")]
        current = {
            G1: (u"PG_GENERAL", u"General"),
            G2: (u"PG_DATA", u"Identity Data"),
        }
        actions = spgroup.plan(parameters, current, u"PG_DATA", u"Identity Data")
        self.assertEqual([a["action"] for a in actions], ["move", "already", "missing"])

    def test_same_group_label_is_already_there(self):
        actions = spgroup.plan([_want()], {G1: (u"legacy-id", u"Identity Data")},
                               u"new-id", u"Identity Data")
        self.assertEqual(actions[0]["action"], "already")


if __name__ == "__main__":
    unittest.main()
