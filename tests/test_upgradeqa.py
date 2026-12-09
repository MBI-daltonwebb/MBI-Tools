# -*- coding: utf-8 -*-
"""Tests for upgradeqa (Upgrade QA Compare, D92). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import copy
import io
import os
import shutil
import sys
import tempfile
import unittest

_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))

from modelaudit import linkcheck  # noqa: E402
from modelaudit import upgradeqa as uq  # noqa: E402

A23 = u"PN123456_Clinic_2023_ARCH"
A26 = u"PN123456_Clinic_2026_ARCH"


def door(uid=u"u1", point=(10.0, 5.0, 0.0), **kw):
    el = {"uid": uid, "id": 101, "category": u"Doors", "family": u"Single Flush",
          "type": u"36x84", "level": u"Level 1", "host": u"w1", "facing_flipped": False,
          "hand_flipped": False, "mirrored": False, "point": list(point), "curve": None,
          "rotation": 0.0}
    el.update(kw)
    return el


def links_record(label, origin=(0.0, 0.0, 0.0), links=()):
    o = list(origin)
    return {"label": label, "source": label, "kind": "cloud",
            "key": linkcheck.model_key("cloud", u"g-" + label), "path": u"",
            "workshared": True, "site": u"Internal", "origin": o, "angle": 0.0, "pbp": o,
            "survey": [0.0, 0.0, 0.0],
            "samples": [[x + o[0], y + o[1], z + o[2]] for x, y, z in linkcheck.SAMPLE_POINTS],
            "links": list(links), "cloud_worksharing": linkcheck.WS_OK}


def model(label, **kw):
    r = {"format": 1, "label": label, "source": label, "revit": label[-9:-5],
         "worksets_closed": False, "counts": {u"Doors": 1, u"Walls": 4},
         "families": [door()], "dimensions": [], "tags": [], "texts": [], "sheets": [],
         "schedules": [], "spaces": [], "links": links_record(label), "warnings": []}
    r.update(kw)
    return r


def checks(result, area=None):
    return sorted((f["area"], f["check"]) for f in result["findings"]
                  if area is None or f["area"] == area)


class PairingTests(unittest.TestCase):
    def test_year_is_ignored(self):
        self.assertEqual(uq.model_key(A23), uq.model_key(A26))
        self.assertEqual(uq.model_key(u"Office_2023.rvt"), uq.model_key(u"office_2026"))
        self.assertNotEqual(uq.model_key(A23), uq.model_key(u"PN123456_Clinic_2023_MECH"))

    def test_pairs_and_leftovers(self):
        before = [model(A23), model(u"PN1_X_2023_MECH")]
        after = [model(A26), model(u"PN1_Y_2026_MECH")]
        pairs, only_b, only_a = uq.pair_models(before, after)
        self.assertEqual([(b["label"], a["label"]) for b, a in pairs], [(A23, A26)])
        self.assertEqual([r["label"] for r in only_b], [u"PN1_X_2023_MECH"])
        self.assertEqual([r["label"] for r in only_a], [u"PN1_Y_2026_MECH"])

    def test_duplicate_names_are_not_paired(self):
        pairs, only_b, only_a = uq.pair_models([model(A23)], [model(A26), model(A23)])
        self.assertEqual(pairs, [])
        self.assertEqual(len(only_a), 2)


class CompareTests(unittest.TestCase):
    def test_identical_runs_have_no_findings(self):
        result = uq.compare_runs([model(A23)], [model(A26)])
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["pairs"], [(A23, A26)])

    def test_tiny_float_noise_is_ignored(self):
        after = model(A26, families=[door(point=(10.0004, 5.0, 0.0), rotation=0.0005)])
        self.assertEqual(uq.compare_runs([model(A23)], [after])["findings"], [])

    def test_moved_changed_missing_new(self):
        before = model(A23, families=[door(), door(u"u2"), door(u"u3")])
        after = model(A26, families=[door(point=(10.1, 5.0, 0.0)),
                                     door(u"u2", type=u"36x80"), door(u"u4")])
        result = uq.compare_runs([before], [after])
        self.assertEqual(checks(result, u"Family instances"),
                         [(u"Family instances", u"Changed: type"),
                          (u"Family instances", u"Missing"),
                          (u"Family instances", u"Moved"),
                          (u"Family instances", u"New")])
        moved = [f for f in result["findings"] if f["check"] == u"Moved"][0]
        self.assertEqual(moved["level"], uq.PROBLEM)
        self.assertIn(u"0.1 ft", moved["message"])
        new = [f for f in result["findings"] if f["check"] == u"New"][0]
        self.assertEqual(new["level"], uq.CHECK)

    def test_rotation_counts_as_moved(self):
        after = model(A26, families=[door(rotation=90.0)])
        self.assertEqual(checks(uq.compare_runs([model(A23)], [after])),
                         [(u"Family instances", u"Moved")])

    def test_missing_values_dont_crash(self):
        # An element with no rotation/width in one run (None) against a value in the other.
        before = model(A23, families=[door(rotation=None)])
        after = model(A26, families=[door(rotation=0.0)])
        self.assertEqual(checks(uq.compare_runs([before], [after])),
                         [(u"Family instances", u"Moved")])
        self.assertEqual(uq.compare_runs([before], [model(A26, families=[
            door(rotation=None)])])["findings"], [])

    def test_summary_by_category_and_type(self):
        before = model(A23, families=[door(), door(u"u2")])
        after = model(A26, families=[door(point=(11.0, 5.0, 0.0))])
        rows = uq.compare_runs([before], [after])["summary"]
        self.assertEqual(rows, [[A26, u"Family instances", u"Doors", u"36x84", 2, 1, 1, 0, 1, 0]])

    def test_dimension_value_uses_the_same_tolerance(self):
        dim = {"uid": u"d1", "id": 5, "type": u"Linear", "view": u"L1", "refs": 2,
               "overrides": [u""], "values": [12.0], "position": [1.0, 1.0, 0.0]}
        noisy = dict(dim, values=[12.0005])
        changed = dict(dim, values=[12.01])
        self.assertEqual(uq.compare_runs([model(A23, dimensions=[dim])],
                                         [model(A26, dimensions=[noisy])])["findings"], [])
        self.assertEqual(checks(uq.compare_runs([model(A23, dimensions=[dim])],
                                                [model(A26, dimensions=[changed])])),
                         [(u"Dimensions", u"Changed: values")])

    def test_counts(self):
        after = model(A26, counts={u"Doors": 1, u"Walls": 3, u"Floors": 1})
        result = uq.compare_runs([model(A23)], [after])
        levels = dict((f["category"], f["level"]) for f in result["findings"])
        self.assertEqual(levels, {u"Walls": uq.PROBLEM, u"Floors": uq.CHECK})
        self.assertIn([A26, u"Walls", 4, 3, -1], result["counts"])

    def test_rooms_are_check_only(self):
        room = {"uid": u"r1", "id": 9, "category": u"Rooms", "number": u"101",
                "name": u"Office", "area": 120.0, "perimeter": 44.0, "volume": 1080.0}
        result = uq.compare_runs([model(A23, spaces=[room])],
                                 [model(A26, spaces=[dict(room, area=120.4)])])
        self.assertEqual([(f["level"], f["check"]) for f in result["findings"]],
                         [(uq.CHECK, u"Changed: area")])
        self.assertIn(u"by 0.4", result["findings"][0]["message"])

    def test_sheets_viewports_schedules(self):
        sheet = {"uid": u"s1", "number": u"A101", "name": u"Plan",
                 "viewports": [{"uid": u"v1", "view": u"L1", "center": [1.0, 1.0, 0.0]}]}
        moved = copy.deepcopy(sheet)
        moved["viewports"][0]["center"] = [1.05, 1.0, 0.0]  # old runs: center only
        sched = {"uid": u"k1", "name": u"Doors", "rows": [u"101\tA", u"102\tB"]}
        result = uq.compare_runs(
            [model(A23, sheets=[sheet], schedules=[sched])],
            [model(A26, sheets=[moved], schedules=[dict(sched, rows=[u"101\tA", u"102\tC"])])])
        self.assertEqual(checks(result), [(u"Schedules", u"Changed: values"),
                                          (u"Viewports", u"Moved")])
        sched_f = [f for f in result["findings"] if f["area"] == u"Schedules"][0]
        self.assertIn(u"row 2", sched_f["message"])
        self.assertEqual(sched_f["after"], u"102\tC")

    def test_viewport_origin_wins_over_outline_center(self):
        vp = {"uid": u"v1", "view": u"L1", "origin": [0.5, 0.5, 0.0], "center": [1.0, 1.0, 0.0]}
        sheet = {"uid": u"s1", "number": u"A101", "name": u"Plan", "viewports": [vp]}
        extents = copy.deepcopy(sheet)
        extents["viewports"][0]["center"] = [1.3, 1.0, 0.0]   # view regenerated, not moved
        self.assertEqual(uq.compare_runs([model(A23, sheets=[sheet])],
                                         [model(A26, sheets=[extents])])["findings"], [])
        moved = copy.deepcopy(sheet)
        moved["viewports"][0]["origin"] = [0.6, 0.5, 0.0]
        found = uq.compare_runs([model(A23, sheets=[sheet])],
                                [model(A26, sheets=[moved])])["findings"]
        self.assertEqual([(f["level"], f["check"]) for f in found], [(uq.PROBLEM, u"Moved")])

    def test_links_and_coordinates(self):
        before = model(A23, links=links_record(A23, links=[
            {"name": u"PN123456_Clinic_2023_MECH", "path": u"", "where": linkcheck.CLOUD,
             "status": u"Loaded", "attachment": u"Overlay", "nested": False,
             "instances": [{"id": 7, "samples": [[0, 0, 0], [100, 0, 0], [0, 100, 0]]}]}]))
        after = model(A26, links=links_record(A26, origin=(0.0, 0.0, 1.0), links=[
            {"name": u"PN123456_Clinic_2026_MECH", "path": u"", "where": linkcheck.CLOUD,
             "status": u"NotFound", "attachment": u"Overlay", "nested": False,
             "instances": [{"id": 7, "samples": [[0, 0, 0], [100, 0, 0], [0, 100, 0]]}]}]))
        result = uq.compare_runs([before], [after])
        got = checks(result)
        self.assertIn((u"Coordinates", u"Moved"), got)
        self.assertIn((u"Links", u"Changed: status"), got)
        self.assertNotIn((u"Links", u"Missing"), got)  # names pair without the year
        # The usual Links and Coordinates findings run on the later run too.
        self.assertIn(u"Links and Coordinates (later run)", [f["area"] for f in
                                                             result["findings"]])

    def test_links_loaded_differently(self):
        # Same model twice; the ELECT link was unloaded in the first run. A keynote tag on an
        # element in that link reads as moved: Check, not Problem, and the run says why.
        def arch(label, status, where, head):
            elect = {"name": u"PN123456_SANDBOX_2025_ELECT.rvt", "path": u"", "where": where,
                     "status": status, "attachment": u"Overlay", "nested": False,
                     "instances": [{"id": 602084, "samples": [[0, 0, 0], [100, 0, 0],
                                                              [0, 100, 0]]}]}
            tag = {"uid": u"t1", "id": 2252397, "category": u"Keynote Tags",
                   "type": u"Keynote Number - Boxed", "view": u"RCP", "tagged": [u"li"],
                   "text": u"11 19", "leader": True, "head": head,
                   "link_refs": [u"PN123456_SANDBOX_2025_ELECT.rvt"]}
            return model(label, tags=[tag], links=links_record(label, links=[elect]))
        result = uq.compare_runs(
            [arch(A23, u"Unloaded", u"", [88.79, -35.81, 0.0])],
            [arch(A23, u"Loaded", linkcheck.CLOUD, [343.15, 27.79, 47.86])])
        got = sorted((f["level"], f["area"], f["check"]) for f in result["findings"]
                     if f["area"] != u"Links and Coordinates (later run)")
        self.assertEqual(got, [(uq.CHECK, u"Links", u"Changed: status"),
                               (uq.CHECK, u"Run", u"Links loaded differently"),
                               (uq.CHECK, u"Tags", u"Moved")])
        moved = [f for f in result["findings"] if f["check"] == u"Moved"][0]
        self.assertIn(u"ELECT", moved["message"])

    def test_older_runs_find_the_link_from_the_tagged_id(self):
        # No link_refs recorded: the tagged UniqueId ends in the link instance's id (hex).
        elect = lambda status: {"name": u"ELECT.rvt", "path": u"", "where": u"",
                                "status": status, "attachment": u"Overlay", "nested": False,
                                "instances": [{"id": 602084, "samples": None}]}
        tag = {"uid": u"t1", "id": 1, "category": u"Keynote Tags", "type": u"K", "view": u"V",
               "tagged": [u"777355d4-98e5-4379-b86f-203fe3f84988-00092fe4"], "text": u"",
               "leader": True, "head": [0.0, 0.0, 0.0]}
        result = uq.compare_runs(
            [model(A23, tags=[tag], links=links_record(A23, links=[elect(u"Unloaded")]))],
            [model(A26, tags=[dict(tag, head=[9.0, 0.0, 0.0])],
                   links=links_record(A26, links=[elect(u"Loaded")]))])
        moved = [f for f in result["findings"] if f["check"] == u"Moved"]
        self.assertEqual([f["level"] for f in moved], [uq.CHECK])

    def test_tag_on_a_steadily_loaded_link_is_still_a_problem(self):
        tag = {"uid": u"t1", "id": 1, "category": u"Keynote Tags", "type": u"K", "view": u"V",
               "tagged": [], "text": u"", "leader": False, "head": [0.0, 0.0, 0.0],
               "link_refs": [u"Some_Link.rvt"]}
        result = uq.compare_runs([model(A23, tags=[tag])],
                                 [model(A26, tags=[dict(tag, head=[5.0, 0.0, 0.0])])])
        self.assertEqual([(f["level"], f["check"]) for f in result["findings"]],
                         [(uq.PROBLEM, u"Moved")])

    def test_new_warning_type_is_check(self):
        w = {"guid": u"g1", "text": u"There are identical instances in the same place."}
        result = uq.compare_runs([model(A23)], [model(A26, warnings=[w])])
        self.assertEqual([(f["level"], f["check"]) for f in result["findings"]],
                         [(uq.CHECK, u"New type")])

    def test_closed_worksets_are_flagged(self):
        result = uq.compare_runs([model(A23)], [model(A26, worksets_closed=True)])
        self.assertEqual(checks(result), [(u"Run", u"Worksets closed")])

    def test_sections_not_read_are_flagged(self):
        result = uq.compare_runs([model(A23, errors={u"schedules": u"boom"})], [model(A26)])
        self.assertEqual(checks(result), [(u"Run", u"Not read")])
        self.assertIn(u"earlier", result["findings"][0]["message"])

    def test_problems_sort_first_and_rows_line_up(self):
        after = model(A26, counts={u"Doors": 2, u"Walls": 3})
        result = uq.compare_runs([model(A23)], [after])
        self.assertEqual(result["findings"][0]["level"], uq.PROBLEM)
        for row in uq.finding_rows(result["findings"]):
            self.assertEqual(len(row), len(uq.FINDING_HEADERS))
        for row in result["summary"]:
            self.assertEqual(len(row), len(uq.SUMMARY_HEADERS))


class RunFolderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_save_and_load(self):
        run = os.path.join(self.tmp, u"UpgradeQA_20261208_090000")
        os.makedirs(run)
        rec = model(A23)
        name = uq.save_record(run, rec)
        self.assertEqual(name, A23 + u".json")
        self.assertEqual(uq.save_record(run, rec), A23 + u"_2.json")
        uq.save_run(run, [{"label": A23, "file": name, "revit": u"2023"}],
                    [(u"Bad", u"boom", u"tb")])
        self.assertEqual(uq.find_runs(self.tmp), [run])
        self.assertEqual(uq.find_runs(run), [run])
        info, records = uq.load_run(run)
        self.assertEqual(records, [rec])
        self.assertEqual(info["failures"], [{"label": u"Bad", "error": u"boom"}])

    def test_long_ids_and_non_ascii_text(self):
        # Revit gives ids as IronPython long; json.dumps there fails on them and on text
        # like a section sign. A subclass named long stands in for it here.
        long_ = type("long", (int,), {})
        run = os.path.join(self.tmp, u"run")
        os.makedirs(run)
        text = {"uid": u"t1", "id": long_(1571597), "type": u"3/32\" Arial",
                "view": u"Level 1", "text": u"\u00a7 4.2 \u2013 caf\u00e9", "width": 0.5,
                "position": [1.0, 2.0, 0.0]}
        rec = model(A23, texts=[text])
        name = uq.save_record(run, rec)
        uq.save_run(run, [{"label": A23, "file": name, "revit": u"2025"}], [])
        loaded = uq.load_run(run)[1][0]
        self.assertEqual(loaded["texts"][0]["id"], 1571597)
        self.assertEqual(loaded["texts"][0]["text"], u"\u00a7 4.2 \u2013 caf\u00e9")
        with io.open(os.path.join(run, name), encoding="utf-8") as f:
            f.read().encode("ascii")  # written as plain ASCII, so any codec reads it

    def test_safe_name(self):
        self.assertEqual(uq.safe_name(u'a/b:c*?"<>|'), u"a_b_c______")


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, name, records):
        run = os.path.join(self.tmp, name)
        os.makedirs(run)
        uq.save_run(run, [{"label": r["label"], "file": uq.save_record(run, r),
                           "revit": r["revit"]} for r in records], [])
        return run

    def test_compare_folders_end_to_end(self):
        from modelaudit import upgradereport as ur
        before = self._run(u"UpgradeQA_20261201_080000", [model(A23)])
        after = self._run(u"UpgradeQA_20261208_080000",
                          [model(A26, families=[door(point=(12.0, 5.0, 0.0), text=u"<b>")])])
        folder, html, result = ur.compare_folders(before, after, self.tmp)
        self.assertTrue(os.path.basename(folder).startswith(uq.COMPARE_PREFIX))
        for name in (ur.FINDINGS_FILE, ur.SUMMARY_FILE, ur.COUNTS_FILE, ur.HTML_FILE):
            self.assertTrue(os.path.isfile(os.path.join(folder, name)), name)
        with io.open(html, encoding="utf-8") as f:
            page = f.read()
        self.assertIn(u"UpgradeQA_20261201_080000", page)
        self.assertIn(u"Moved 2 ft", page)
        self.assertEqual(uq.summary_counts(result["findings"]), (1, 0))

    def test_empty_comparison_page(self):
        from modelaudit import upgradereport as ur
        result = uq.compare_runs([model(A23)], [model(A26)])
        page = ur.build_html(result, u"a", u"b")
        self.assertIn(u"Nothing changed between the two runs.", page)

if __name__ == "__main__":
    unittest.main()
