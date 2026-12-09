# -*- coding: utf-8 -*-
"""Tests for tbplan (Titleblocks). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelsetup import tbplan as tp  # noqa: E402

STD = u"Titleblock-Firm-30x42"


def tb(i, sheet, family, type_=u"30x42", owner=u""):
    return {"id": i, "sheet": sheet, "family": family, "type": type_, "owner": owner}


class NameTests(unittest.TestCase):
    def test_standard_name(self):
        self.assertEqual(tp.standard_name(u"C:\\Std\\Titleblock-Firm-30x42.rfa"), STD)
        self.assertEqual(tp.standard_name(u"/x/y/TB.RFA"), u"TB")

    def test_numbered_copies(self):
        for name in (STD + u"1", STD + u" 2", STD + u"-3", STD + u"_4", STD + u" (2)",
                     STD.upper() + u"12"):
            self.assertTrue(tp.is_numbered_copy(name, STD), name)

    def test_not_copies(self):
        for name in (STD, STD + u" Old", u"Other TB 2", STD + u"1234", u"Titleblock-Firm-30x4"):
            self.assertFalse(tp.is_numbered_copy(name, STD), name)


class ChecklistTests(unittest.TestCase):
    def test_copies_first_and_ticked_standard_left_out(self):
        found = {STD: {"models": 3, "sheets": 40}, u"PBK TB": {"models": 1, "sheets": 5},
                 STD + u"2": {"models": 2, "sheets": 7}, u"Arch D": {"models": 1, "sheets": 1}}
        rows = tp.checklist(found, STD)
        self.assertEqual([r[1] for r in rows], [STD + u"2", u"Arch D", u"PBK TB"])
        self.assertEqual([r[2] for r in rows], [True, False, False])
        self.assertIn(u"7 sheet(s) in 2 model(s)", rows[0][0])


class PickTypeTests(unittest.TestCase):
    def test_same_name(self):
        self.assertEqual(tp.pick_type(u"30X42", [u"24x36", u"30x42"]), u"30x42")

    def test_copy_number_on_type(self):
        self.assertEqual(tp.pick_type(u"30x42 2", [u"24x36", u"30x42"]), u"30x42")

    def test_only_type(self):
        self.assertEqual(tp.pick_type(u"E1 30x42 Horizontal", [u"30x42"]), u"30x42")

    def test_nothing_fits(self):
        self.assertIsNone(tp.pick_type(u"36x48", [u"24x36", u"30x42"]))


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.tbs = [tb(1, u"A101", STD), tb(2, u"A102", STD + u"1"),
                    tb(3, u"A103", u"PBK TB", u"30x42"), tb(4, u"A104", u"Old TB", u"36x48"),
                    tb(5, u"A105", u"Old TB", owner=u"jsmith"), tb(6, u"A106", u"Other")]
        self.sheets = [{"label": s, "count": 1} for s in
                       (u"A101", u"A102", u"A103", u"A104", u"A105", u"A106")]
        self.sheets.append({"label": u"A000", "count": 0})

    def actions(self, **kw):
        acts = tp.plan(STD, [u"24x36", u"30x42"], self.tbs, self.sheets,
                       [u"PBK TB", u"old tb"], **kw)
        return dict((a["sheet"], a) for a in acts)

    def test_actions(self):
        a = self.actions()
        self.assertEqual(a[u"A101"]["action"], tp.STANDARD)
        self.assertEqual(a[u"A102"]["action"], tp.SWAP)          # numbered copy, automatic
        self.assertEqual(a[u"A102"]["after"], STD + u" : 30x42")
        self.assertEqual(a[u"A103"]["action"], tp.SWAP)          # picked
        self.assertEqual(a[u"A104"]["action"], tp.NO_TYPE)
        self.assertIn(u"24x36, 30x42", a[u"A104"]["note"])
        self.assertEqual(a[u"A105"]["action"], tp.CHECKED_OUT)
        self.assertIn(u"jsmith", a[u"A105"]["note"])
        self.assertEqual(a[u"A106"]["action"], tp.NOT_PICKED)
        self.assertEqual(a[u"A000"]["action"], tp.NO_TITLEBLOCK)

    def test_copies_off(self):
        self.assertEqual(self.actions(auto_copies=False)[u"A102"]["action"], tp.NOT_PICKED)

    def test_unticked_copy_excluded(self):
        acts = tp.plan(STD, [u"30x42"], self.tbs, self.sheets, [], exclude=[STD.lower() + u"1"])
        self.assertEqual(dict((a["sheet"], a["action"]) for a in acts)[u"A102"], tp.NOT_PICKED)

    def test_two_on_one_sheet_noted(self):
        self.tbs.append(tb(7, u"A103", STD))
        self.sheets[2]["count"] = 2
        acts = tp.plan(STD, [u"30x42"], self.tbs, self.sheets, [u"PBK TB"])
        notes = [a["note"] for a in acts if a["sheet"] == u"A103"]
        self.assertEqual(notes, [u"2 titleblocks on this sheet"] * 2)


class TypeMapTests(unittest.TestCase):
    """The standard's types are named by role (Border, Cover), not sheet size."""
    TYPES = [u"Border", u"Cover"]

    def test_unmatched_lists_only_picked_pairs_without_a_match(self):
        found = {(u"22X34 Proposal TBLK", u"MBI"): 14, (u"PBK", u"Border"): 2,
                 (u"Other", u"X"): 1, (STD, u"Border"): 9}
        self.assertEqual(tp.unmatched(found, STD, self.TYPES, [u"22x34 proposal tblk", u"PBK"]),
                         [(u"22X34 Proposal TBLK", u"MBI")])

    def test_map_used_before_automatic_match(self):
        tbs = [tb(1, u"A1.1", u"22X34 Proposal TBLK", u"MBI"),
               tb(2, u"A0.0", u"PBK", u"Border")]
        sheets = [{"label": u"A1.1", "count": 1}, {"label": u"A0.0", "count": 1}]
        m = {tp.type_key(u"22x34 Proposal TBLK", u"mbi"): u"Border",
             tp.type_key(u"PBK", u"Border"): u"Cover"}
        acts = dict((a["sheet"], a) for a in
                    tp.plan(STD, self.TYPES, tbs, sheets, [u"22X34 Proposal TBLK", u"PBK"],
                            type_map=m))
        self.assertEqual(acts[u"A1.1"]["after"], STD + u" : Border")
        self.assertEqual(acts[u"A0.0"]["after"], STD + u" : Cover")

    def test_left_unmapped_stays_no_matching_type(self):
        acts = tp.plan(STD, self.TYPES, [tb(1, u"A1", u"Old", u"MBI")],
                       [{"label": u"A1", "count": 1}], [u"Old"], type_map={})
        self.assertEqual(acts[0]["action"], tp.NO_TYPE)


class DeleteTests(unittest.TestCase):
    def test_only_fully_swapped_families(self):
        acts = [{"before": u"PBK TB : 30x42", "action": tp.SWAP, "result": u"done"},
                {"before": u"Old TB : 30x42", "action": tp.SWAP, "result": u"done"},
                {"before": u"Old TB : 36x48", "action": tp.NO_TYPE},
                {"before": u"Bad : 30x42", "action": tp.SWAP, "result": u"failed: x"},
                {"before": u"", "action": tp.NO_TITLEBLOCK}]
        self.assertEqual(tp.families_to_delete([u"PBK TB", u"Old TB", u"Bad", u"Unused", STD],
                                               acts, STD), [u"PBK TB", u"Unused"])


class AffectedTests(unittest.TestCase):
    def acts(self):
        tbs = [tb(1, u"A1", STD), tb(2, u"A2", STD + u"2"), tb(3, u"A3", u"Other")]
        sheets = [{"label": s, "count": 1} for s in (u"A1", u"A2", u"A3")]
        return tp.plan(STD, [u"30x42"], tbs, sheets, [])

    def test_family_updated_marks_standard_sheets(self):
        acts = tp.mark_family_update(self.acts(), tp.FAMILY_UPDATED)
        self.assertEqual([a["action"] for a in acts], [tp.UPDATED, tp.SWAP, tp.NOT_PICKED])

    def test_family_added_or_same_leaves_them(self):
        for res in (tp.FAMILY_ADDED, tp.FAMILY_SAME, tp.FAMILY_SAME + u"; deleted unused: X"):
            acts = tp.mark_family_update(self.acts(), res)
            self.assertEqual(acts[0]["action"], tp.STANDARD, res)

    def test_check_only_wording(self):
        acts = tp.mark_family_update(self.acts(), tp.FAMILY_WOULD_UPDATE, check_only=True)
        self.assertEqual(acts[0]["action"], tp.WOULD_UPDATE)
        self.assertEqual(acts[1]["result"], tp.WOULD_MOVE)

    def test_changed_by_model(self):
        a = tp.mark_family_update(self.acts(), tp.FAMILY_UPDATED)
        a[1]["result"] = u"done"
        b = tp.mark_family_update(self.acts(), tp.FAMILY_SAME)
        b[1]["result"] = u"failed: x"
        rows = tp.report_rows(u"M1", a, u"synced", tp.FAMILY_UPDATED) + \
            tp.report_rows(u"M2", b, u"synced", tp.FAMILY_SAME)
        self.assertEqual(tp.changed_by_model(rows), [(u"M1", 1, 1)])
        self.assertEqual([r[1] for r in rows if tp.is_moved(r)], [u"A2"])


class ReportTests(unittest.TestCase):
    def test_rows(self):
        acts = tp.plan(STD, [u"30x42"], [tb(1, u"A101", u"X")], [{"label": u"A101", "count": 1}],
                       [u"X"])
        acts[0]["result"] = u"done"
        rows = tp.report_rows(u"M1", acts, u"synced", u"reloaded")
        self.assertEqual(len(rows[0]), len(tp.REPORT_HEADERS))
        self.assertEqual(rows[0][3], u"load or update")
        self.assertEqual(rows[1], [u"M1", u"A101", u"X : 30x42", tp.SWAP, STD + u" : 30x42",
                                   u"done", u"", u"synced"])
        self.assertEqual(tp.summary(acts), {tp.SWAP: 1})


if __name__ == "__main__":
    unittest.main()
