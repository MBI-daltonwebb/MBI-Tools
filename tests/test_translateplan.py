# -*- coding: utf-8 -*-
"""Tests for translateplan (Translation Copy). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from formadeploy import translateplan as tp  # noqa: E402

P1 = "11111111-1111-1111-1111-111111111111"
P2 = "22222222-2222-2222-2222-222222222222"


def g(n):
    return "{0:08d}-0000-0000-0000-000000000000".format(n)


def graph():
    """G links ARCH and MECH; ARCH links STRU (overlay, not loaded in G); MECH links ARCH."""
    gr = {}
    tp.add_model(gr, g(1), P1, "PN123456_SD_2023_GEN.rvt")
    tp.set_links(gr, g(1), [(g(2), P1, "PN123456_SD_2023_ARCH.rvt"),
                            (g(3), P1, "PN123456_SD_2023_MECH")])
    tp.set_links(gr, g(3), [(g(2), P1, "PN123456_SD_2023_ARCH")])
    tp.set_links(gr, g(2), [(g(4), P1, "PN123456_SD_2023_STRU")])
    return gr


class GraphTests(unittest.TestCase):
    def test_names_lose_rvt(self):
        self.assertEqual(tp.clean_name(" A.RVT "), "A")

    def test_reachable_follows_links_of_links_once(self):
        gr = graph()
        self.assertEqual(tp.reachable(gr, g(1)), [g(1), g(2), g(4), g(3)])

    def test_unscanned_lists_models_whose_links_were_not_read(self):
        self.assertEqual(tp.unscanned(graph(), g(1)), [g(4)])

    def test_link_to_itself_ignored(self):
        gr = {}
        tp.add_model(gr, g(1), P1, "A")
        tp.set_links(gr, g(1), [(g(1), P1, "A")])
        self.assertEqual(gr[g(1)]["links"], [])

    def test_guid_braces_and_case(self):
        gr = {}
        tp.add_model(gr, "{" + g(9).upper() + "}", P1, "A")
        self.assertIn(g(9), gr)

    def test_linked_into(self):
        parents = tp.linked_into(graph(), g(1))
        self.assertEqual(sorted(parents[g(2)]),
                         ["PN123456_SD_2023_GEN", "PN123456_SD_2023_MECH"])
        self.assertEqual(parents[g(1)], [])


class NameAndResourceTests(unittest.TestCase):
    def test_links_known_by_name_resolve_to_models_found_elsewhere(self):
        gr = {}
        tp.add_model(gr, g(1), P1, "GEN")
        tp.set_links(gr, g(1), [(g(2), P1, "ARCH.rvt"), (g(4), P1, "STRU")])
        tp.set_links(gr, g(2), [], by_name=["STRU.rvt", "CIVIL.rvt", "gen"])
        self.assertEqual(tp.resolve_names(gr, g(1)), 2)
        self.assertEqual(gr[g(2)]["links"], [g(4), g(1)])
        self.assertEqual(gr[g(2)]["unresolved"], ["CIVIL"])
        _, notes, _, _ = tp.review(gr, g(1))
        self.assertTrue(any("CIVIL" in n and "couldn't be identified" in n for n in notes))

    def test_guids_from_info(self):
        info = {"LinkedModelModelId": g(7).upper(), "LinkedModelProjectId": "{" + P1 + "}",
                "LinkedModelRegion": "US"}
        self.assertEqual(tp.guids_from_info(info), (g(7), P1))
        self.assertIsNone(tp.guids_from_info({"LinkedModelModelId": g(7)}))
        self.assertIsNone(tp.guids_from_info({"Path": "x"}))

    def test_key_for_name(self):
        gr = graph()
        rec = tp.build_record(gr, g(1), tp.reachable(gr, g(1)), P2, "urn", "US")
        self.assertEqual(tp.key_for_name(rec, "pn123456_sd_2023_arch.RVT"), g(2))
        self.assertIsNone(tp.key_for_name(rec, "nope"))


class ReviewTests(unittest.TestCase):
    def test_set_is_host_its_links_and_loaded_models(self):
        gr = graph()
        self.assertEqual(tp.copy_set(gr, g(1)), [g(1), g(2), g(3)])
        self.assertEqual(tp.outside(gr, g(1)), [g(4)])  # STRU: only inside ARCH, not loaded
        gr[g(4)]["loaded"] = True  # attached inside ARCH, so loaded in the host's session
        self.assertEqual(tp.copy_set(gr, g(1)), [g(1), g(2), g(4), g(3)])
        self.assertEqual(tp.outside(gr, g(1)), [])

    def test_rows_and_outside(self):
        rows, notes, blocking, out = tp.review(graph(), g(1))
        self.assertEqual([r[0] for r in rows], ["PN123456_SD_2023_GEN", "PN123456_SD_2023_ARCH",
                                                "PN123456_SD_2023_MECH"])
        self.assertEqual(rows[0][1], "(open model)")
        self.assertEqual(out, [["PN123456_SD_2023_STRU", "PN123456_SD_2023_ARCH"]])
        self.assertEqual(blocking, [])

    def test_same_name_twice_blocks_only_inside_the_set(self):
        gr = graph()
        tp.set_links(gr, g(4), [(g(5), P2, "PN123456_SD_2023_ARCH")])
        self.assertEqual(tp.review(gr, g(1))[2], [])  # the clash is outside the set
        tp.set_links(gr, g(1), [(g(2), P1, "A"), (g(3), P1, "M"), (g(5), P2, "x")])
        _, notes, blocking, _ = tp.review(gr, g(1))
        self.assertEqual(len(blocking), 1)
        self.assertIn("PN123456_SD_2023_ARCH", blocking[0])
        self.assertTrue(any("another ACC project" in n for n in notes))

    def test_local_link_and_problem_noted(self):
        gr = graph()
        tp.set_links(gr, g(3), [], local_links=[r"S:\old\civil.rvt"], problems=["bad link"])
        rows, notes, _, _ = tp.review(gr, g(1))
        self.assertTrue(any("civil.rvt" in n and "original file" in n for n in notes))
        self.assertTrue(any("bad link" in n for n in notes))

    def test_left_out_notes(self):
        notes = tp.left_out_notes(graph(), g(1), [g(1), g(3)])
        self.assertEqual(len(notes), 2)  # G -> ARCH and MECH -> ARCH
        self.assertTrue(all("ORIGINAL PN123456_SD_2023_ARCH" in n for n in notes))


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def record(self, ticked=None):
        gr = graph()
        ticked = ticked or tp.copy_set(gr, g(1))
        return tp.build_record(gr, g(1), ticked, "b." + P2.upper(), "urn:adsk.wipprod:fs.folder:co.x",
                               "US")

    def test_build(self):
        rec = self.record()
        self.assertEqual(rec["target"]["project_id"], "b." + P2)  # model_key keeps the b.
        self.assertEqual([m["status"] for m in rec["models"]], [tp.PENDING] * 3)
        self.assertEqual(len(tp.to_copy(rec)), 3)

    def test_host_must_be_ticked(self):
        with self.assertRaises(ValueError):
            self.record(ticked=[g(2)])

    def test_left_out_never_copied(self):
        rec = self.record(ticked=[g(1), g(3)])
        self.assertEqual([m["key"] for m in tp.to_copy(rec)], [g(1), g(3)])

    def test_copied_or_failed_after_copy_not_copied_again(self):
        rec = self.record()
        rec["models"][0]["copy"] = {"project_guid": P2, "model_guid": g(11)}
        rec["models"][0]["status"] = tp.FAILED
        self.assertNotIn(g(1), [m["key"] for m in tp.to_copy(rec)])
        self.assertEqual([m["key"] for m in tp.to_relink(rec)], [g(1)])
        self.assertEqual(tp.copy_for(rec, g(1).upper())["model_guid"], g(11))
        self.assertIsNone(tp.copy_for(rec, g(2)))

    def test_report(self):
        rec = self.record()
        m = rec["models"][1]
        m["unloaded_links"] = ["PN123456_SD_2023_STRU"]
        self.assertFalse(tp.loaded_in_original(m, "pn123456_sd_2023_stru.rvt"))
        self.assertTrue(tp.loaded_in_original(m, "other.rvt"))
        self.assertIsNone(tp.loaded_in_original(rec["models"][0], "x"))
        m["report"] = [tp.report_row(m["name"], "PN123456_SD_2023_STRU.rvt",
                                     tp.UNLOADED_OUTSIDE, False)]
        rec["models"][0]["report"] = [tp.report_row(u"G, \"x\"", u"JOSÉ", tp.NOT_IDENTIFIED,
                                                    None)]
        path = tp.report_path_for(os.path.join(self.tmp, "r.json"))
        self.assertTrue(path.endswith("r_links_report.csv"))
        self.assertEqual(tp.write_report(rec, path), 2)
        import io
        with io.open(path, encoding="utf-8-sig") as f:
            text = f.read()
        self.assertTrue(text.startswith("Copy,Link,Outcome"))
        self.assertIn(u'"G, ""x"""', text)
        self.assertIn("PN123456_SD_2023_STRU,Unloaded: not in the copy set,No,", text)
        self.assertIn("Not known", text)

    def test_status_of(self):
        rec = self.record(ticked=[g(1)])
        self.assertEqual(tp.status_of(rec, g(2)), tp.LEFT_OUT)
        self.assertEqual(tp.status_of(rec, g(1)), tp.PENDING)
        self.assertIsNone(tp.status_of(rec, g(99)))

    def test_is_copy_guid_and_relink_again(self):
        rec = self.record()
        rec["models"][0]["copy"] = {"project_guid": P2, "model_guid": g(11)}
        rec["models"][0]["status"] = tp.DONE
        self.assertTrue(tp.is_copy_guid(rec, g(11).upper()))
        self.assertFalse(tp.is_copy_guid(rec, g(1)))
        self.assertEqual(tp.relink_again(rec), 1)
        self.assertEqual([m["key"] for m in tp.to_relink(rec)], [g(1)])

    def test_include_left_out_later(self):
        # First batch: G and MECH copied and done; ARCH left out. G and MECH both link ARCH.
        rec = self.record(ticked=[g(1), g(3)])
        for m in rec["models"]:
            if m["status"] == tp.PENDING:
                m["status"] = tp.DONE
                m["copy"] = {"project_guid": P2, "model_guid": g(int(m["key"][:8]) + 20)}
        self.assertEqual([m["name"] for m in tp.left_out(rec)], ["PN123456_SD_2023_ARCH"])
        added, rechecked = tp.include_left_out(rec, [g(2).upper()])
        self.assertEqual(added, ["PN123456_SD_2023_ARCH"])
        self.assertEqual(sorted(rechecked), ["PN123456_SD_2023_GEN", "PN123456_SD_2023_MECH"])
        self.assertEqual([m["key"] for m in tp.to_copy(rec)], [g(2)])
        self.assertEqual(sorted(m["key"] for m in tp.to_relink(rec)), [g(1), g(3)])
        self.assertEqual(tp.left_out(rec), [])
        self.assertEqual(tp.include_left_out(rec, [g(2)]), ([], []))

    def test_finished(self):
        rec = self.record(ticked=[g(1)])
        self.assertFalse(tp.is_finished(rec))
        rec["models"][0]["status"] = tp.DONE
        self.assertTrue(tp.is_finished(rec))

    def test_save_load_round_trip_with_accents(self):
        rec = self.record()
        rec["models"][0]["name"] = u"PN123456_SAN_JOSÉ_2023_GEN"
        path = tp.record_path(self.tmp, u"PN123456_SAN_JOSÉ_2023_GEN")
        tp.save(rec, path)
        self.assertEqual(tp.load(path), rec)
        self.assertTrue(tp.log_path_for(path).endswith("_log.txt"))

    def test_record_path_unique(self):
        p1 = tp.record_path(self.tmp, "a/b")
        open(p1, "w").close()
        p2 = tp.record_path(self.tmp, "a/b")
        self.assertNotEqual(p1, p2)
        self.assertNotIn("/b", os.path.basename(p1))

    def test_load_rejects_other_json(self):
        path = os.path.join(self.tmp, "x.json")
        with open(path, "w") as f:
            f.write('{"version": 3}')
        with self.assertRaises(ValueError):
            tp.load(path)


if __name__ == "__main__":
    unittest.main()
