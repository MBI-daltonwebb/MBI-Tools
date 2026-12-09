# -*- coding: utf-8 -*-
"""Tests for spwrite and spcompare. No Revit needed.

Run from the firm-scripts folder:  python -m unittest discover tests
"""
import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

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

    def test_guid_written_like_revit(self):
        data = _make_data()
        data[u"params"][0][u"guid"] = u"{" + G1.upper() + u"}"
        text = spwrite.serialize(data)
        # Revit writes GUIDs lowercase without braces
        self.assertIn(u"PARAM\t" + G1 + u"\t", text)
        self.assertNotIn(u"{", text)

    def test_layout_like_revit(self):
        text = spwrite.serialize(_make_data())
        self.assertNotIn(u"\r\n\r\n", text)  # no blank lines
        self.assertTrue(text.endswith(u"\r\n"))
        self.assertNotIn(u"\n", text.replace(u"\r\n", u""))

    def test_untracked_columns_kept(self):
        src = u"\r\n".join([
            u"*GROUP\tID\tNAME", u"GROUP\t1\tIdentity",
            u"*PARAM\tGUID\tNAME\tDATATYPE\tDATACATEGORY\tGROUP\tVISIBLE\tDESCRIPTION"
            u"\tUSERMODIFIABLE\tHIDEWHENNOEDITABLE",
            u"PARAM\t{0}\tLocked\tTEXT\t\t1\t1\tset by script\t0\t1".format(G1),
            u"PARAM\t{0}\tDoor_Hardware\tFAMILYTYPE\t-2000023\t1\t1\t\t1\t0".format(G2),
            u""])
        out = spwrite.serialize(spfile.parse(src))
        self.assertIn(u"PARAM\t{0}\tLocked\tTEXT\t\t1\t1\tset by script\t0\t1".format(G1), out)
        self.assertIn(u"PARAM\t{0}\tDoor_Hardware\tFAMILYTYPE\t-2000023\t1\t1\t\t1\t0".format(G2),
                      out)

    def test_old_file_gets_revit_defaults(self):
        src = u"\n".join([
            u"*GROUP\tID\tNAME", u"GROUP\t1\tOld",
            u"*PARAM\tGUID\tNAME\tDATATYPE\tDATACATEGORY\tGROUP\tVISIBLE",
            u"PARAM\t{0}\tOldOne\tLENGTH\t\t1\t1".format(G1)])
        p = spfile.parse(src)[u"params"][0]
        self.assertEqual((p[u"datacategory"], p[u"usermodifiable"], p[u"hidewhennoeditable"]),
                         (u"", u"1", u"0"))

    def test_tabs_and_line_breaks_cleaned(self):
        data = _make_data()
        data[u"params"][0][u"description"] = u"two\r\nlines\tand a tab"
        data[u"params"][0][u"name"] = u" Room\tCode "
        back = self._roundtrip(data)
        self.assertEqual(back[u"problems"], [])
        self.assertEqual(back[u"params"][0][u"description"], u"two lines and a tab")
        self.assertEqual(back[u"params"][0][u"name"], u" Room Code ")  # spaces kept
        self.assertEqual(len(back[u"params"]), 2)

    def test_bad_data_not_written(self):
        data = _make_data()
        data[u"params"][0][u"group"] = u""
        data[u"params"][1][u"guid"] = G1
        data[u"params"].append({u"guid": u"nope", u"name": u"", u"datatype": u"",
                                u"group": u"MEP"})
        found = spwrite.problems(data)
        self.assertTrue(any(u"isn't in a group" in p for p in found))
        self.assertTrue(any(u"same GUID" in p for p in found))
        self.assertTrue(any(u"has no name" in p for p in found))
        self.assertTrue(any(u"GUID isn't valid" in p for p in found))
        self.assertTrue(any(u"no data type" in p for p in found))
        with self.assertRaises(spwrite.SharedParameterFileError):
            spwrite.serialize(data)

    def test_refused_save_leaves_file_alone(self):
        import io, tempfile, shutil
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, u"sp.txt")
            spwrite.write(path, _make_data())
            with io.open(path, u"rb") as f:
                before = f.read()
            bad = _make_data()
            bad[u"params"][0][u"group"] = u""
            with self.assertRaises(spwrite.SharedParameterFileError):
                spwrite.write(path, bad, backup=True)
            with io.open(path, u"rb") as f:
                self.assertEqual(f.read(), before)
            self.assertEqual(spwrite.list_backups(path), [])
            self.assertFalse(os.path.exists(path + u".saving"))
        finally:
            shutil.rmtree(tmp)

    def test_backup_keeps_the_old_file(self):
        import io, tempfile, shutil, datetime
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, u"sp.txt")
            self.assertIsNone(spwrite.write(path, _make_data(), backup=True))  # new file
            with io.open(path, u"rb") as f:
                before = f.read()
            changed = _make_data()
            changed[u"params"][0][u"name"] = u"Renamed"
            when = datetime.datetime(2026, 11, 30, 17, 15, 0)
            saved = spwrite.write(path, changed, backup=True, now=when)
            self.assertEqual(saved, os.path.join(tmp, u"_backups",
                                                 u"sp.txt.2026-11-30_171500.bak"))
            with io.open(saved, u"rb") as f:
                self.assertEqual(f.read(), before)
            self.assertEqual(spfile.read(path)[u"params"][0][u"name"], u"Renamed")
            self.assertEqual(spwrite.latest_backup(path), saved)
            self.assertFalse(os.path.exists(path + u".saving"))  # temp copy cleaned up
        finally:
            shutil.rmtree(tmp)

    def test_skipped_lines_reported(self):
        src = u"\n".join([
            u"*GROUP\tID\tNAME", u"GROUP\t1\tG",
            u"*PARAM\tGUID\tNAME\tDATATYPE\tDATACATEGORY\tGROUP\tVISIBLE",
            u"PARAM\tnot-a-guid\tBroken\tTEXT\t\t1\t1",
            u"PARAM\t{0}\tGood\tTEXT\t\t1\t1".format(G1)])
        self.assertEqual(spfile.parse(src)[u"skipped_lines"], [4])

    def test_group_ids_kept_and_new_group_numbered(self):
        data = _make_data(groups={u"7": u"Identity", u"2": u"MEP"})
        data[u"params"].append({u"guid": G3, u"name": u"X", u"datatype": u"TEXT",
                                u"group": u"New", u"visible": True})
        text = spwrite.serialize(data)
        self.assertIn(u"GROUP\t2\tMEP\r\nGROUP\t7\tIdentity\r\nGROUP\t1\tNew", text)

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


H10 = (u"*PARAM\tGUID\tNAME\tDATATYPE\tDATACATEGORY\tGROUP\tVISIBLE\tDESCRIPTION"
       u"\tUSERMODIFIABLE\tHIDEWHENNOEDITABLE\tHIDEWHENNOVALUE")


def _file(lines, header=H10, groups=(u"GROUP\t1\tA",)):
    return u"\r\n".join([u"*META\tVERSION\tMINVERSION", u"META\t2\t1", u"*GROUP\tID\tNAME"] +
                        list(groups) + [header] + list(lines)) + u"\r\n"


def _params_rows(text):
    return [l for l in text.split(u"\r\n") if l.startswith(u"PARAM")]


class SaveFidelityTests(unittest.TestCase):
    """Saving with no edits must give back what was read (second review)."""

    def test_unicode_separators_stay_inside_the_row(self):
        for ch in (u" ", u" ", u"\x85", u"\x0c", u"\x0b", u"\x1c"):
            row = u"PARAM\t{0}\tLocked\tTEXT\t\t1\t1\tfirst{1}second\t0\t1\t0".format(G1, ch)
            data = spfile.parse(_file([row]))
            self.assertEqual(data[u"params"][0][u"usermodifiable"], u"0", repr(ch))
            self.assertEqual(data[u"params"][0][u"description"], u"first{0}second".format(ch))
            self.assertEqual(_params_rows(spwrite.serialize(data)), [row], repr(ch))

    def test_save_without_edits_is_identical(self):
        rows = [u"PARAM\t{0}\tLocked \tTEXT\t\t1\t0\t desc \t0\t1\t0".format(G1),
                u"PARAM\t{0}\tDoor_Hardware\tFAMILYTYPE\t-2000023\t1\t1\t\t1\t0\t0".format(G2)]
        src = _file(rows)
        self.assertEqual(spwrite.serialize(spfile.parse(src)).split(u"\r\n")[2:],
                         src.split(u"\r\n"))

    def test_meta_kept(self):
        src = _file([u"PARAM\t{0}\tP\tTEXT\t\t1\t1\t\t1\t0".format(G1)]).replace(
            u"META\t2\t1", u"META\t3\t2")
        self.assertIn(u"\r\nMETA\t3\t2\r\n", spwrite.serialize(spfile.parse(src)))

    def test_extra_columns_kept(self):
        src = _file([u"PARAM\t{0}\tP\tTEXT\t\t1\t1\t\t1\t0\t0\tkeep me".format(G1)],
                    header=H10 + u"\tFUTURE")
        data = spfile.parse(src)
        self.assertEqual(data[u"extra_columns"], [u"FUTURE"])
        self.assertTrue(any(u"FUTURE" in p for p in data[u"problems"]))
        out = spwrite.serialize(data)
        self.assertIn(H10 + u"\tFUTURE\r\n", out)
        self.assertEqual(_params_rows(out),
                         [u"PARAM\t{0}\tP\tTEXT\t\t1\t1\t\t1\t0\t0\tkeep me".format(G1)])
        # a parameter added in the editor gets an empty cell for the extra column
        data[u"params"].append({u"guid": G2, u"name": u"New", u"datatype": u"TEXT",
                                u"group": u"A", u"visible": True})
        self.assertTrue(_params_rows(spwrite.serialize(data))[1].endswith(u"\t1\t0\t0\t"))

    def test_unknown_group_id_reported_not_invented(self):
        data = spfile.parse(_file([u"PARAM\t{0}\tP\tTEXT\t\t7\t1\t\t1\t0".format(G1)]))
        self.assertEqual(data[u"params"][0][u"group"], u"")
        self.assertTrue(any(u"group ID 7" in p for p in data[u"problems"]))
        self.assertEqual(sorted(data[u"groups"].values()), [u"A"])  # no group "7"
        with self.assertRaises(spwrite.SharedParameterFileError):
            spwrite.serialize(data)

    def test_groups_with_one_name_stay_apart(self):
        src = _file([u"PARAM\t{0}\tP1\tTEXT\t\t1\t1\t\t1\t0".format(G1),
                     u"PARAM\t{0}\tP2\tTEXT\t\t2\t1\t\t1\t0".format(G2)],
                    groups=(u"GROUP\t1\tA", u"GROUP\t2\tA"))
        data = spfile.parse(src)
        self.assertEqual(data[u"groups"], {u"1": u"A", u"2": u"A (ID 2)"})
        self.assertTrue(any(u"same name" in p for p in data[u"problems"]))
        rows = _params_rows(spwrite.serialize(data))
        self.assertTrue(rows[0].split(u"\t")[5] == u"1" and rows[1].split(u"\t")[5] == u"2")

    def test_cr_only_line_breaks_read(self):
        src = _file([u"PARAM\t{0}\tP1\tTEXT\t\t1\t1\t\t0\t1".format(G1),
                     u"PARAM\t{0}\tP2\tTEXT\t\t1\t1\t\t1\t0".format(G2)])
        data = spfile.parse(src.replace(u"\r\n", u"\r"))
        self.assertEqual([p[u"name"] for p in data[u"params"]], [u"P1", u"P2"])
        self.assertEqual(data[u"params"][0][u"usermodifiable"], u"0")
        self.assertEqual(data[u"unread_rows"], 0)

    def test_unix_line_breaks_read(self):
        src = _file([u"PARAM\t{0}\tP1\tTEXT\t\t1\t1\t\t1\t0".format(G1)])
        self.assertEqual(len(spfile.parse(src.replace(u"\r\n", u"\n"))[u"params"]), 1)

    def test_row_hidden_after_a_stray_cr_is_reported(self):
        src = _file([u"PARAM\t{0}\tP1\tTEXT\t\t1\t1\tdesc\rPARAM\t{1}\tP2\tTEXT\t\t1\t1\t\t1\t0"
                     .format(G1, G2)])
        data = spfile.parse(src)
        self.assertEqual(len(data[u"params"]), 1)
        self.assertEqual(data[u"unread_rows"], 1)
        self.assertTrue(any(u"couldn't be told apart" in p for p in data[u"problems"]))

    def test_every_row_accounted_for_in_a_normal_file(self):
        src = _file([u"PARAM\t{0}\tP1\tTEXT\t\t1\t1\t\t1\t0".format(G1),
                     u"PARAM\tnot-a-guid\tBad\tTEXT\t\t1\t1\t\t1\t0"])
        data = spfile.parse(src)
        self.assertEqual((len(data[u"params"]), data[u"skipped_lines"], data[u"unread_rows"]),
                         (1, [7], 0))

    def test_blank_group_name_gets_one_you_can_rename(self):
        src = _file([u"PARAM\t{0}\tP1\tTEXT\t\t2\t1\t\t1\t0".format(G1)],
                    groups=(u"GROUP\t1\tA", u"GROUP\t2\t"))
        data = spfile.parse(src)
        self.assertEqual(data[u"groups"][u"2"], u"(no name, ID 2)")
        self.assertEqual(data[u"params"][0][u"group"], u"(no name, ID 2)")
        self.assertTrue(any(u"has no name" in p for p in data[u"problems"]))
        self.assertEqual(spwrite.problems(data), [])
        self.assertIsNone(spwrite.rename_group(data, u"(no name, ID 2)", u"Identity"))
        self.assertIn(u"GROUP\t2\tIdentity", spwrite.serialize(data))

    def test_names_revit_refuses_are_blocked(self):
        self.assertEqual(spwrite.bad_name_chars(u"A[1]:B[2]"), [u"[", u"]"])
        self.assertEqual(spwrite.bad_name_chars(u"Room Code (m²)"), [])
        data = _make_data()
        data[u"params"][0][u"name"] = u"Room|Code"
        self.assertTrue(any(u"doesn't allow |" in p for p in spwrite.problems(data)))

    def test_two_groups_one_name_blocked_on_save(self):
        data = _make_data(groups={u"1": u"Identity", u"2": u"identity"})
        self.assertTrue(any(u"Two groups" in p for p in spwrite.problems(data)))

    def test_family_type_needs_category(self):
        data = _make_data()
        data[u"params"][0][u"datatype"] = u"FAMILYTYPE"
        self.assertTrue(any(u"Family Type" in p for p in spwrite.problems(data)))
        data[u"params"][0][u"datacategory"] = u"-2000023"
        self.assertFalse(any(u"Family Type" in p for p in spwrite.problems(data)))

    def test_datatype_known(self):
        self.assertTrue(spfile.datatype_known(u"LENGTH"))
        self.assertTrue(spfile.datatype_known(u"autodesk.spec.aec:length-2.0.0"))
        self.assertTrue(spfile.datatype_known(u"ODD", file_types=[u"ODD"]))
        self.assertFalse(spfile.datatype_known(u"LENGHT"))
        self.assertFalse(spfile.datatype_known(u""))


class RenameGroupTests(unittest.TestCase):

    def test_rename_keeps_id_and_moves_parameters(self):
        data = _make_data(groups={u"7": u"Identity", u"2": u"MEP"})
        self.assertIsNone(spwrite.rename_group(data, u"Identity", u" Identity Data\t"))
        self.assertEqual(data[u"groups"], {u"7": u"Identity Data", u"2": u"MEP"})
        self.assertEqual([p[u"group"] for p in data[u"params"]], [u"Identity Data", u"MEP"])
        out = spwrite.serialize(data)
        self.assertIn(u"GROUP\t7\tIdentity Data", out)
        self.assertEqual(_params_rows(out)[0].split(u"\t")[5], u"7")  # same ID in the row

    def test_rename_refused_cases_change_nothing(self):
        data = _make_data()
        before = repr(data)
        self.assertIn(u"already exists", spwrite.rename_group(data, u"Identity", u"mep"))
        self.assertIn(u"blank", spwrite.rename_group(data, u"Identity", u"  "))
        self.assertIn(u"no group", spwrite.rename_group(data, u"Nope", u"X"))
        self.assertEqual(repr(data), before)

    def test_capitals_only_rename_allowed(self):
        data = _make_data()
        self.assertIsNone(spwrite.rename_group(data, u"Identity", u"IDENTITY"))
        self.assertEqual(data[u"params"][0][u"group"], u"IDENTITY")

    def test_compare_shows_rename_as_group_change(self):
        a = _make_data()
        b = _make_data()
        spwrite.rename_group(b, u"Identity", u"Identity Data")
        changed = spcompare.compare(a, b)[u"changed"]
        self.assertEqual([(c[u"field"], c[u"old"], c[u"new"]) for c in changed],
                         [(u"group", u"Identity", u"Identity Data")])


class SafeWriteTests(unittest.TestCase):

    def setUp(self):
        import tempfile
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, u"sp.txt")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp)

    def _bytes(self, path):
        import io
        with io.open(path, u"rb") as f:
            return f.read()

    def test_failed_replace_falls_back_to_checked_copy(self):
        spwrite.write(self.path, _make_data())
        changed = _make_data()
        changed[u"params"][0][u"name"] = u"Renamed"
        real = spwrite._replace

        def refuse(src, dst):
            raise OSError("network folder refused")
        spwrite._replace = refuse
        try:
            spwrite.write(self.path, changed)
        finally:
            spwrite._replace = real
        self.assertEqual(spfile.read(self.path)[u"params"][0][u"name"], u"Renamed")
        self.assertFalse(os.path.exists(self.path + u".saving"))

    def test_total_failure_says_where_the_good_copy_is(self):
        import datetime
        spwrite.write(self.path, _make_data())
        before = self._bytes(self.path)
        changed = _make_data()
        changed[u"params"][0][u"name"] = u"Renamed"
        real_replace, real_copy = spwrite._replace, spwrite.shutil.copyfile
        calls = []

        def refuse(src, dst):
            raise OSError("refused")

        def copy_once(src, dst):  # the backup copy works, the fallback copy doesn't
            calls.append(dst)
            if len(calls) > 1:
                raise IOError("disk full")
            real_copy(src, dst)
        spwrite._replace, spwrite.shutil.copyfile = refuse, copy_once
        try:
            with self.assertRaises(spwrite.SaveError) as ctx:
                spwrite.write(self.path, changed, backup=True,
                              now=datetime.datetime(2026, 1, 2, 3, 4, 5))
        finally:
            spwrite._replace, spwrite.shutil.copyfile = real_replace, real_copy
        msg = u"{0}".format(ctx.exception)
        self.assertIn(u"The file wasn't changed.", msg)
        self.assertIn(self.path + u".saving", msg)
        self.assertIn(u"_backups", msg)
        self.assertEqual(spfile.read(self.path + u".saving")[u"params"][0][u"name"],
                         u"Renamed")
        self.assertEqual(self._bytes(self.path), before)  # copy failed before writing

    def test_check_catches_a_bad_write(self):
        spwrite.write(self.path, _make_data())
        text = spwrite.serialize(_make_data())
        raw = b"\xff\xfe" + text.encode("utf-16-le")
        with self.assertRaises(spwrite.SaveError):
            spwrite._check(raw[:-10], text, self.path)

    def test_only_ten_backups_kept(self):
        import datetime
        spwrite.write(self.path, _make_data())
        for i in range(13):
            spwrite.make_backup(self.path, now=datetime.datetime(2026, 1, 1, 0, 0, i))
        found = spwrite.list_backups(self.path)
        self.assertEqual(len(found), spwrite.KEEP_BACKUPS)
        self.assertTrue(found[0].endswith(u"2026-01-01_000012.bak"))  # newest first
        self.assertTrue(found[-1].endswith(u"2026-01-01_000003.bak"))

    def test_two_backups_in_one_second(self):
        import datetime
        spwrite.write(self.path, _make_data())
        when = datetime.datetime(2026, 1, 1, 0, 0, 0)
        a = spwrite.make_backup(self.path, now=when)
        b = spwrite.make_backup(self.path, now=when)
        self.assertNotEqual(a, b)
        self.assertTrue(os.path.isfile(a) and os.path.isfile(b))
        self.assertEqual(spwrite.list_backups(self.path), [b, a])  # newest first

    def test_backups_of_other_files_left_alone(self):
        import datetime, io
        spwrite.write(self.path, _make_data())
        other = os.path.join(self.tmp, u"sp.txt.old")
        spwrite.write(other, _make_data())
        spwrite.make_backup(other, now=datetime.datetime(2026, 1, 1))
        self.assertEqual(spwrite.list_backups(self.path), [])

    def test_file_hash_sees_changes(self):
        spwrite.write(self.path, _make_data())
        h = spwrite.file_hash(self.path)
        self.assertEqual(spwrite.file_hash(self.path), h)
        changed = _make_data()
        changed[u"params"][0][u"name"] = u"Renamed"
        spwrite.write(self.path, changed)
        self.assertNotEqual(spwrite.file_hash(self.path), h)
        self.assertIsNone(spwrite.file_hash(os.path.join(self.tmp, u"none.txt")))


class SpCompareAllColumnsTests(unittest.TestCase):

    def test_hidden_columns_and_extra_compared(self):
        a = spfile.parse(_file([u"PARAM\t{0}\tP\tTEXT\t\t1\t1\t\t0\t1\t0\tx".format(G1)],
                               header=H10 + u"\tFUTURE"))
        b = spfile.parse(_file([u"PARAM\t{0}\tP\tTEXT\t\t1\t1\t\t1\t0\t0\ty".format(G1)],
                               header=H10 + u"\tFUTURE"))
        fields = sorted(c[u"field"] for c in spcompare.compare(a, b)[u"changed"])
        self.assertEqual(fields, [u"extra:FUTURE", u"hidewhennoeditable", u"usermodifiable"])

    def test_missing_columns_equal_revit_defaults(self):
        old = {u"guid": G1, u"name": u"P", u"group": u"A", u"datatype": u"TEXT",
               u"description": u"", u"visible": True}
        new = dict(old, usermodifiable=u"1", hidewhennoeditable=u"0", datacategory=u"")
        result = spcompare.compare({u"params": [old]}, {u"params": [new]})
        self.assertEqual(result[u"changed"], [])

    def test_duplicate_guids_reported(self):
        p1 = {u"guid": G1, u"name": u"P1", u"group": u"A", u"datatype": u"TEXT"}
        p2 = dict(p1, name=u"P2")
        result = spcompare.compare({u"params": [p1, p2]}, {u"params": [p1]})
        self.assertEqual([(d[u"side"], d[u"name"]) for d in result[u"duplicates"]],
                         [(u"A", u"P2")])
        self.assertIn(u"duplicate GUID", spcompare.summary(result))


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
