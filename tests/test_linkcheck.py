# -*- coding: utf-8 -*-
"""Tests for linkcheck (Links & Coordinates). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import sys
import unittest

_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))

from modelaudit import linkcheck as lc  # noqa: E402

ARCH = u"PN123456_Clinic_2023_ARCH"
MECH = u"PN123456_Clinic_2023_MECH"
STRU = u"PN123456_Clinic_2023_STRU"
GUID_A = u"AAAAAAAA-0000-0000-0000-000000000001"
GUID_M = u"AAAAAAAA-0000-0000-0000-000000000002"


def shifted(dx=0.0, dy=0.0, dz=0.0):
    return [[x + dx, y + dy, z + dz] for x, y, z in lc.SAMPLE_POINTS]


def model(label, guid=None, origin=(0.0, 0.0, 0.0), angle=0.0, links=(), kind="cloud",
          path=u"", workshared=True):
    o = list(origin)
    return {"label": label, "source": label, "kind": kind,
            "key": lc.model_key(kind, guid, path), "path": path, "workshared": workshared,
            "site": u"Internal", "origin": o, "angle": angle, "pbp": o, "survey": [0, 0, 0],
            "samples": shifted(*o), "links": list(links)}


def link(name, guid=None, instances=None, status="Loaded", where=lc.CLOUD, path=u"",
         attachment=u"Overlay", nested=False, file_exists=None, file_version=None):
    kind = "cloud" if where == lc.CLOUD else "local"
    return {"name": name, "path": path or name, "where": where,
            "key": lc.model_key(kind, guid, path), "status": status, "attachment": attachment,
            "nested": nested, "file_exists": file_exists, "file_version": file_version,
            "instances": [] if instances is None else instances}


def inst(iid, samples=None, pinned=True, workset=u"Link_Mechanical", link_samples=None):
    return {"id": iid, "pinned": pinned, "workset": workset,
            "samples": shifted() if samples is None else samples,
            "link_samples": link_samples}


def checks(findings):
    return sorted((f["model"], f["link"], f["check"]) for f in findings)


class HelperTests(unittest.TestCase):
    def test_keys_match_between_model_and_link(self):
        self.assertEqual(lc.model_key("cloud", GUID_A.lower()), lc.model_key("cloud", GUID_A))
        self.assertEqual(lc.model_key("local", path=u"P:\\Job\\A.rvt"),
                         lc.model_key("local", path=u"p:/job/a.rvt"))
        self.assertEqual(lc.model_key("cloud"), u"")

    def test_where(self):
        self.assertEqual(lc.where(u"\\\\server\\a.rvt", False), lc.NETWORK)
        self.assertEqual(lc.where(u"P:\\a.rvt", False), lc.LOCAL)
        self.assertEqual(lc.where(u"anything", True), lc.CLOUD)
        self.assertEqual(lc.where(u"", False), u"")

    def test_angle_diff_wraps(self):
        self.assertAlmostEqual(lc.angle_diff(359.5, 0.5), 1.0)
        self.assertAlmostEqual(lc.angle_diff(-10, 10), 20.0)

    def test_expected_workset(self):
        self.assertEqual(lc.expected_workset(MECH, ARCH), u"Link_Mechanical")
        self.assertEqual(lc.expected_workset(u"PN123456_Clinic_2023_MP", ARCH),
                         u"Link_Mechanical")
        # The host's own discipline is left alone (D44), MP covers MECH.
        self.assertIsNone(lc.expected_workset(MECH, u"PN123456_Clinic_2023_MP"))
        self.assertIsNone(lc.expected_workset(u"Survey model", ARCH))

    def test_default_reference_prefers_arch(self):
        self.assertEqual(lc.default_reference([model(MECH), model(ARCH)]), ARCH)
        self.assertEqual(lc.default_reference([model(MECH), model(STRU)]), MECH)
        self.assertIsNone(lc.default_reference([]))


class LinkCheckTests(unittest.TestCase):
    def test_clean_model_has_no_findings(self):
        host = model(ARCH, GUID_A, links=[link(MECH, GUID_M, [inst(1)])])
        mech = model(MECH, GUID_M)
        self.assertEqual(lc.check_all([host, mech], ARCH, 2023), [])

    def test_broken_unloaded_and_missing(self):
        host = model(ARCH, GUID_A, links=[
            link(u"Gone", status="NotFound", instances=[inst(1)]),
            link(MECH, GUID_M, status="Unloaded", instances=[inst(2)]),
            link(STRU, where=lc.LOCAL, path=u"P:\\x\\S.rvt", status="InClosedWorkset",
                 file_exists=False, instances=[inst(3, workset=u"Link_Structural")],
                 ), ], kind="local", path=u"P:\\x\\A.rvt")
        found = lc.check_all([host], ARCH)
        self.assertEqual(checks(found), [(ARCH, u"Gone", u"Not found"),
                                         (ARCH, MECH, u"Unloaded"),
                                         (ARCH, STRU, u"Not found")])
        self.assertEqual(found[0]["level"], lc.PROBLEM)

    def test_cloud_worksharing(self):
        bad = model(ARCH, GUID_A)
        bad["cloud_worksharing"] = u"worksharing isn't enabled"
        found = lc.check_all([bad], ARCH)
        self.assertEqual(checks(found), [(ARCH, u"", u"Cloud worksharing")])
        self.assertEqual(found[0]["level"], lc.PROBLEM)
        self.assertIn(u"worksharing isn't enabled", found[0]["message"])
        for state in (lc.WS_OK, lc.WS_NOT_CHECKED, None):
            ok = model(ARCH, GUID_A)
            ok["cloud_worksharing"] = state
            self.assertEqual(lc.check_all([ok], ARCH), [])

    def test_cloud_model_with_local_link(self):
        host = model(ARCH, GUID_A, links=[
            link(MECH, where=lc.NETWORK, path=u"\\\\srv\\M.rvt", instances=[inst(1)])])
        found = lc.check_all([host], ARCH)
        self.assertEqual(checks(found), [(ARCH, MECH, u"Path")])
        self.assertEqual(found[0]["level"], lc.PROBLEM)

    def test_c_drive_link_in_network_model(self):
        host = model(ARCH, kind="local", path=u"\\\\srv\\job\\A.rvt", links=[
            link(MECH, where=lc.LOCAL, path=u"C:\\Users\\me\\M.rvt", instances=[inst(1)])])
        self.assertEqual(checks(lc.check_all([host], ARCH)), [(ARCH, MECH, u"Path")])
        # Both on C: (someone's own test set) isn't flagged.
        host["path"] = u"C:\\Users\\me\\A.rvt"
        self.assertEqual(lc.check_all([host], ARCH), [])

    def test_attachment_version_pinned_workset(self):
        host = model(ARCH, GUID_A, links=[
            link(MECH, attachment=u"Attachment", file_version=u"2022",
                 instances=[inst(1, pinned=False, workset=u"Workset1")])])
        found = lc.check_all([host], ARCH, running_year=u"2023")
        self.assertEqual(checks(found), [(ARCH, MECH, u"Attachment"), (ARCH, MECH, u"Not pinned"),
                                         (ARCH, MECH, u"Version"), (ARCH, MECH, u"Workset")])
        self.assertTrue(all(f["level"] == lc.CHECK for f in found))

    def test_workset_not_checked_when_not_workshared(self):
        host = model(ARCH, GUID_A, workshared=False,
                     links=[link(MECH, instances=[inst(1, workset=u"")])])
        self.assertEqual(lc.check_all([host], ARCH), [])

    def test_no_copies_and_duplicates(self):
        host = model(ARCH, GUID_A, links=[
            link(MECH, GUID_M, instances=[]),
            link(STRU, instances=[inst(1, workset=u"Link_Structural"),
                                  inst(2, workset=u"Link_Structural"),
                                  inst(3, samples=shifted(500), workset=u"Link_Structural")])])
        found = lc.check_all([host], ARCH)
        self.assertEqual(checks(found), [(ARCH, MECH, u"No copies"), (ARCH, STRU, u"Duplicate")])
        dup = [f for f in found if f["check"] == u"Duplicate"][0]
        self.assertIn(u"2 copies", dup["message"])
        self.assertEqual(dup["id"], 2)

    def test_nested_links_are_skipped(self):
        host = model(ARCH, GUID_A, links=[link(MECH, status="NotFound", nested=True)])
        self.assertEqual(lc.check_all([host], ARCH), [])

    def test_placement_from_the_links_own_record(self):
        # MECH's internal origin sits 10 ft east of ARCH's in shared coordinates; the copy
        # in ARCH was placed origin-to-origin, so it's 10 ft off.
        host = model(ARCH, GUID_A, links=[link(MECH, GUID_M, [inst(1)])])
        mech = model(MECH, GUID_M, origin=(10.0, 0.0, 0.0))
        found = [f for f in lc.check_all([host, mech], ARCH) if f["check"] == u"Placement"]
        self.assertEqual(len(found), 1)
        self.assertIn(u"off by 10.00 ft", found[0]["message"])
        # Placed by shared coordinates: the copy's points land where MECH's shared ones are.
        host["links"][0]["instances"][0]["samples"] = shifted(10.0)
        self.assertEqual([f for f in lc.check_all([host, mech], ARCH)
                          if f["check"] == u"Placement"], [])

    def test_placement_from_a_loaded_link(self):
        host = model(ARCH, GUID_A, links=[
            link(MECH, GUID_M, [inst(1, link_samples=shifted(0, 0, 4.0))])])
        found = [f for f in lc.check_all([host], ARCH) if f["check"] == u"Placement"]
        self.assertEqual(len(found), 1)
        self.assertIn(u"4.00 ft", found[0]["message"])

    def test_placement_not_checked_without_link_data(self):
        host = model(ARCH, GUID_A, links=[link(MECH, GUID_M, [inst(1)])])
        self.assertEqual(lc.check_all([host], ARCH), [])
        rows = lc.link_rows([host])
        self.assertTrue(rows[0][12].startswith(u"Not checked"))


class CoordinateTests(unittest.TestCase):
    def test_matching_models(self):
        ms = [model(ARCH, origin=(1000, 2000, 50), angle=12.5),
              model(MECH, origin=(1000, 2000, 50), angle=12.5)]
        self.assertEqual(lc.check_coordinates(ms, ARCH), [])

    def test_angle_origin_and_elevation_differ(self):
        ms = [model(ARCH, origin=(1000, 2000, 50), angle=12.5),
              model(MECH, origin=(1000, 2003, 52), angle=10.0)]
        found = lc.check_coordinates(ms, ARCH)
        self.assertEqual(checks(found), [(MECH, u"", u"Elevation"), (MECH, u"", u"Origin"),
                                         (MECH, u"", u"True north")])
        self.assertTrue(all(f["level"] == lc.PROBLEM for f in found))

    def test_coordinate_problems_sort_first(self):
        host = model(MECH, origin=(1000, 2003, 50), angle=12.5,
                     links=[link(STRU, instances=[inst(1, pinned=False,
                                                      workset=u"Link_Structural")])])
        found = lc.check_all([model(ARCH, origin=(1000, 2000, 50), angle=12.5), host], ARCH)
        self.assertEqual([(f["level"], f["check"]) for f in found],
                         [(lc.PROBLEM, u"Origin"), (lc.CHECK, u"Not pinned")])

    def test_never_set_hint(self):
        ms = [model(ARCH, origin=(1000, 2000, 50), angle=12.5), model(STRU)]
        found = lc.check_coordinates(ms, ARCH)
        self.assertIn(u"never set", found[0]["message"])
        self.assertEqual(sum(1 for f in found if u"never set" in f["message"]), 1)

    def test_unknown_reference(self):
        self.assertEqual(lc.check_coordinates([model(ARCH)], u"nope"), [])


class RowTests(unittest.TestCase):
    def test_rows_line_up_with_headers(self):
        host = model(ARCH, GUID_A, links=[link(MECH, GUID_M, [inst(1), inst(2, shifted(9))]),
                                          link(STRU, instances=[])])
        mech = model(MECH, GUID_M)
        links = lc.link_rows([host, mech])
        self.assertEqual(len(links), 3)
        self.assertTrue(all(len(r) == len(lc.LINK_HEADERS) for r in links))
        self.assertEqual(links[0][12], u"Shared coordinates")
        self.assertEqual(links[1][12], u"Off by 9.00 ft")
        coords = lc.coordinate_rows([host, mech], ARCH)
        self.assertTrue(all(len(r) == len(lc.COORD_HEADERS) for r in coords))
        self.assertEqual(coords[0][1], u"Yes")
        found = lc.check_all([host, mech], ARCH)
        self.assertTrue(all(len(r) == len(lc.FINDING_HEADERS) for r in lc.finding_rows(found)))
        self.assertEqual(lc.summary(found), (0, len(found)))


class PinTests(unittest.TestCase):
    def _models(self):
        host = model(ARCH, GUID_A, links=[link(MECH, GUID_M, [inst(1, pinned=False), inst(2)]),
                                          link(STRU, instances=[inst(3, pinned=False)])])
        other = model(MECH, GUID_M, links=[link(ARCH, GUID_A, [inst(7, pinned=False)])])
        return host, other

    def test_unpinned(self):
        host, _ = self._models()
        self.assertEqual(lc.unpinned(host), [(MECH, 1), (STRU, 3)])

    def test_only_the_open_model_is_pinned(self):
        host, other = self._models()
        res = lc.pin_results([host, other], ARCH, {1: None, 3: u"Owned by bob"})
        got = [(r["model"], r["id"], r["result"]) for r in res]
        self.assertEqual(got, [(ARCH, 1, lc.PINNED_NOW), (ARCH, 3, lc.PIN_FAILED),
                               (MECH, 7, lc.PIN_SKIPPED)])
        self.assertEqual(res[1]["reason"], u"Owned by bob")
        self.assertEqual(res[2]["reason"], lc.WHY_READ_ONLY)
        self.assertEqual(lc.pin_summary(res), (1, 1, 1))
        self.assertTrue(all(len(r) == len(lc.PIN_HEADERS) for r in lc.pin_rows(res)))

    def test_declined_and_not_tried(self):
        host, _ = self._models()
        res = lc.pin_results([host], ARCH, declined=True)
        self.assertEqual([r["reason"] for r in res], [lc.WHY_DECLINED] * 2)
        res = lc.pin_results([host], ARCH, {1: None})
        self.assertEqual(res[1]["result"], lc.PIN_FAILED)
        self.assertEqual(res[1]["reason"], u"Not tried")

    def test_pinned_copies_drop_out_of_findings(self):
        host, other = self._models()
        res = lc.pin_results([host, other], ARCH, {1: None, 3: u"Owned by bob"})
        lc.apply_pins([host, other], res)
        pins = [(f["model"], f["id"]) for f in lc.check_all([host, other], ARCH)
                if f["check"] == u"Not pinned"]
        self.assertEqual(sorted(pins), [(ARCH, 3), (MECH, 7)])
        pinned_col = [r[9] for r in lc.link_rows([host]) if r[8] == u"1"]
        self.assertEqual(pinned_col, [u"Yes (this run)"])


if __name__ == "__main__":
    unittest.main()
