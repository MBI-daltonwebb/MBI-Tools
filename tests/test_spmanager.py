# -*- coding: utf-8 -*-
"""Tests for spwrite and spcompare. No Revit needed.

Run from the firm-scripts folder:  python -m unittest discover tests
"""
import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ModelSetup.extension", "lib"))

from modelsetup import spfile, spwrite, spcompare  # noqa: E402

G1 = u"aaaaaaaa-0000-0000-0000-111111111111"
G2 = u"bbbbbbbb-0000-0000-0000-222222222222"
G3 = u"cccccccc-0000-0000-0000-333333333333"


def _make_data(params=None, groups=None):
    return {
        u"groups": groups or {u"1": u"Identity", u"2": u"MEP"},
        u"params": params or [
            {u"guid": G1, u"name": u"Room_Code", u"datatype": u"TEXT",
             u"group": u"Identity", u"description": u"Code from brief", u"visible": True},
            {u"guid": G2, u"name": u"Flow Size",
             u"datatype": u"autodesk.spec.aec.hvac:airFlow-2.0.0",
             u"group": u"MEP", u"description": u"", u"visible": False},
        ],
    }


class SpWriteTests(unittest.TestCase):

    def _roundtrip(self, data):
        text = spwrite.serialize(data)
        return spfile.parse(text)

    def test_roundtrip_names(self):
        data = _make_data()
        back = self._roundtrip(data)
        self.assertEqual([p[u"name"] for p in back[u"params"]],
                         [p[u"name"] for p in data[u"params"]])

    def test_roundtrip_guids(self):
        data = _make_data()
        back = self._roundtrip(data)
        self.assertEqual([p[u"guid"] for p in back[u"params"]],
                         [p[u"guid"] for p in data[u"params"]])

    def test_roundtrip_groups(self):
        data = _make_data()
        back = self._roundtrip(data)
        self.assertEqual(back[u"params"][0][u"group"], u"Identity")
        self.assertEqual(back[u"params"][1][u"group"], u"MEP")

    def test_roundtrip_visible(self):
        data = _make_data()
        back = self._roundtrip(data)
        self.assertTrue(back[u"params"][0][u"visible"])
        self.assertFalse(back[u"params"][1][u"visible"])

    def test_roundtrip_description(self):
        data = _make_data()
        back = self._roundtrip(data)
        self.assertEqual(back[u"params"][0][u"description"], u"Code from brief")
        self.assertEqual(back[u"params"][1][u"description"], u"")

    def test_roundtrip_datatype(self):
        data = _make_data()
        back = self._roundtrip(data)
        self.assertEqual(back[u"params"][0][u"datatype"], u"TEXT")
        self.assertEqual(back[u"params"][1][u"datatype"],
                         u"autodesk.spec.aec.hvac:airFlow-2.0.0")

    def test_no_problems_on_valid_data(self):
        data = _make_data()
        back = self._roundtrip(data)
        self.assertEqual(back[u"problems"], [])

    def test_new_group_assigned_id(self):
        data = {
            u"groups": {u"1": u"Identity"},
            u"params": [
                {u"guid": G1, u"name": u"Room_Code", u"datatype": u"TEXT",
                 u"group": u"Identity", u"description": u"", u"visible": True},
                {u"guid": G2, u"name": u"New One", u"datatype": u"TEXT",
                 u"group": u"NewGroup", u"description": u"", u"visible": True},
            ],
        }
        back = self._roundtrip(data)
        self.assertEqual(back[u"params"][1][u"group"], u"NewGroup")

    def test_guid_uppercase_in_output(self):
        data = _make_data()
        text = spwrite.serialize(data)
        # GUIDs in PARAM rows should appear in uppercase with braces
        self.assertIn(u"{" + G1.upper() + u"}", text)

    def test_utf16_bom(self):
        import io, tempfile, os
        data = _make_data()
        with tempfile.NamedTemporaryFile(suffix=u".txt", delete=False) as f:
            tmp = f.name
        try:
            spwrite.write(tmp, data)
            with io.open(tmp, u"rb") as f:
                raw = f.read(2)
            self.assertEqual(raw, b"\xff\xfe")  # UTF-16 LE BOM
        finally:
            os.unlink(tmp)

    def test_unicode_name_roundtrip(self):
        data = {
            u"groups": {u"1": u"MEP"},
            u"params": [{u"guid": G3, u"name": u"Flow Gr\xf6\xdfe",
                         u"datatype": u"TEXT", u"group": u"MEP",
                         u"description": u"", u"visible": True}],
        }
        back = self._roundtrip(data)
        self.assertEqual(back[u"params"][0][u"name"], u"Flow Gr\xf6\xdfe")


class SpCompareTests(unittest.TestCase):

    def _p(self, guid, name, group=u"Identity", datatype=u"TEXT",
           description=u"", visible=True):
        return {u"guid": guid, u"name": name, u"group": group,
                u"datatype": datatype, u"description": description,
                u"visible": visible}

    def _data(self, params):
        return {u"groups": {u"1": u"Identity"}, u"params": params}

    def test_identical_files_no_diff(self):
        d = self._data([self._p(G1, u"Alpha")])
        result = spcompare.compare(d, d)
        self.assertEqual(result[u"added"], [])
        self.assertEqual(result[u"removed"], [])
        self.assertEqual(result[u"changed"], [])
        self.assertEqual(result[u"name_only"], [])

    def test_added_param(self):
        a = self._data([self._p(G1, u"Alpha")])
        b = self._data([self._p(G1, u"Alpha"), self._p(G2, u"Beta")])
        result = spcompare.compare(a, b)
        self.assertEqual(len(result[u"added"]), 1)
        self.assertEqual(result[u"added"][0][u"name"], u"Beta")

    def test_removed_param(self):
        a = self._data([self._p(G1, u"Alpha"), self._p(G2, u"Beta")])
        b = self._data([self._p(G1, u"Alpha")])
        result = spcompare.compare(a, b)
        self.assertEqual(len(result[u"removed"]), 1)
        self.assertEqual(result[u"removed"][0][u"name"], u"Beta")

    def test_changed_name(self):
        a = self._data([self._p(G1, u"OldName")])
        b = self._data([self._p(G1, u"NewName")])
        result = spcompare.compare(a, b)
        self.assertEqual(len(result[u"changed"]), 1)
        c = result[u"changed"][0]
        self.assertEqual(c[u"field"], u"name")
        self.assertEqual(c[u"old"], u"OldName")
        self.assertEqual(c[u"new"], u"NewName")

    def test_changed_datatype(self):
        a = self._data([self._p(G1, u"Alpha", datatype=u"TEXT")])
        b = self._data([self._p(G1, u"Alpha", datatype=u"INTEGER")])
        result = spcompare.compare(a, b)
        self.assertTrue(any(c[u"field"] == u"datatype" for c in result[u"changed"]))

    def test_changed_visible(self):
        a = self._data([self._p(G1, u"Alpha", visible=True)])
        b = self._data([self._p(G1, u"Alpha", visible=False)])
        result = spcompare.compare(a, b)
        self.assertTrue(any(c[u"field"] == u"visible" for c in result[u"changed"]))

    def test_name_only_match(self):
        a = self._data([self._p(G1, u"Alpha")])
        b = self._data([self._p(G2, u"Alpha")])  # same name, different GUID
        result = spcompare.compare(a, b)
        self.assertEqual(len(result[u"name_only"]), 1)
        self.assertEqual(result[u"added"], [])
        self.assertEqual(result[u"removed"], [])

    def test_summary_no_diff(self):
        d = self._data([self._p(G1, u"Alpha")])
        result = spcompare.compare(d, d)
        self.assertEqual(spcompare.summary(result), u"No differences")

    def test_summary_with_diffs(self):
        a = self._data([self._p(G1, u"Alpha")])
        b = self._data([self._p(G1, u"Alpha"), self._p(G2, u"Beta")])
        result = spcompare.compare(a, b)
        s = spcompare.summary(result)
        self.assertIn(u"added", s)


if __name__ == u"__main__":
    unittest.main()
