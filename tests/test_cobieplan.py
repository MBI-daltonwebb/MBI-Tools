# -*- coding: utf-8 -*-
"""Tests for cobieplan (COBie / VA data). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelsetup import cobieplan as cp  # noqa: E402

F = cp.DEFAULT_FIELDS


def row(source, code, oc, name=u"", va=u"Yes", status=u"Approved"):
    return {u"Source": source, u"Code": code, u"OmniClass": oc, u"OmniClass Name": name,
            u"VA Scope": va, u"Status": status}


TABLE, _ = cp.crosswalk_from_rows([
    row(u"SEPS", u"USCL1", u"13-51 17 25", u"Soiled Utility Room, Healthcare"),
    row(u"SEPS", u"OFA01", u"13-55 11 00", u"Office Spaces", va=u"No"),
    row(u"JSN", u"M7850", u"23-25 35 13 11", u"Nursing Station Telecommunications Equipment"),
])


def room(eid, code, cat=u""):
    return {"id": eid, "kind": cp.ROOM, "code": code, "values": {F["room_category"]: cat}}


def comp(eid, tid, code, rm=None, **vals):
    values = {F["type_category"]: u"", F["component_space"]: u"", F["room_guid"]: u""}
    values.update(vals)
    return {"id": eid, "kind": cp.COMPONENT, "type_id": tid, "code": code,
            "room": rm, "values": values}


RM = {"guid": u"abc-1", "number": u"101", "name": u"Soiled Utility"}


class CrosswalkTests(unittest.TestCase):
    def test_case_and_spaces(self):
        t, probs = cp.crosswalk_from_rows([row(u"seps", u" uscl1 ", u"13-51 17 25")])
        self.assertIn((cp.SEPS, u"USCL1"), t)
        self.assertEqual(probs, [])

    def test_proposed_not_used(self):
        t, probs = cp.crosswalk_from_rows([row(u"JSN", u"X1", u"23-11 00 00", status=u"Proposed")])
        self.assertEqual(t, {})
        self.assertEqual(probs, [u"1 proposed row(s) waiting for review were not used"])

    def test_conflict_left_out(self):
        t, probs = cp.crosswalk_from_rows([
            row(u"JSN", u"X1", u"23-11 00 00"), row(u"JSN", u"X1", u"23-13 00 00"),
            row(u"JSN", u"X1", u"23-11 00 00")])
        self.assertNotIn((cp.JSN, u"X1"), t)
        self.assertEqual(len(probs), 1)

    def test_wrong_table(self):
        t, probs = cp.crosswalk_from_rows([row(u"SEPS", u"A", u"23-11 00 00")])
        self.assertEqual(t, {})
        self.assertIn(u"should map to a 13 code", probs[0])

    def test_bad_source_and_blank(self):
        _, probs = cp.crosswalk_from_rows([row(u"UMDNS", u"A", u"23-11 00 00"),
                                           row(u"JSN", u"", u"23-11 00 00")])
        self.assertEqual(len(probs), 2)


class RoomTests(unittest.TestCase):
    def test_sets_category(self):
        p = cp.plan([room(u"1", u"uscl1")], TABLE)
        self.assertEqual(p.edits, [(u"1", cp.INSTANCE, F["room_category"], u"",
                                    u"13-51 17 25: Soiled Utility Room, Healthcare")])
        self.assertEqual(p.va, {u"1"})

    def test_already_right(self):
        p = cp.plan([room(u"1", u"USCL1", u"13-51 17 25: Soiled Utility Room, Healthcare")], TABLE)
        self.assertEqual((p.edits, p.exceptions), ([], []))

    def test_different_value_kept(self):
        p = cp.plan([room(u"1", u"USCL1", u"13-55 11 00: Office Spaces")], TABLE)
        self.assertEqual(p.edits, [])
        self.assertEqual(p.exceptions[0][1], cp.KEPT)

    def test_overwrite(self):
        p = cp.plan([room(u"1", u"USCL1", u"old")], TABLE, overwrite=True)
        self.assertEqual(p.edits[0][3:], (u"old", u"13-51 17 25: Soiled Utility Room, Healthcare"))

    def test_no_code_and_unmatched(self):
        p = cp.plan([room(u"1", u""), room(u"2", u"ZZZ9")], TABLE)
        self.assertEqual([e[1] for e in p.exceptions], [cp.NO_CODE, cp.UNMATCHED])

    def test_not_va(self):
        p = cp.plan([room(u"1", u"OFA01")], TABLE)
        self.assertEqual(p.va, set())
        self.assertEqual(len(p.edits), 1)

    def test_missing_parameter(self):
        el = room(u"1", u"USCL1")
        el["values"] = {}
        p = cp.plan([el], TABLE)
        self.assertEqual(p.exceptions, [(u"1", cp.NO_PARAM, F["room_category"])])


class ComponentTests(unittest.TestCase):
    def test_room_and_type(self):
        p = cp.plan([comp(u"10", u"T1", u"M7850", RM), comp(u"11", u"T1", u"m7850", RM)], TABLE)
        on_type = [e for e in p.edits if e[1] == cp.TYPE]
        self.assertEqual(len(on_type), 1)  # once per type, not per instance
        self.assertEqual(on_type[0][0], u"T1")
        self.assertEqual(len([e for e in p.edits if e[1] == cp.INSTANCE]), 4)
        self.assertEqual(p.exceptions, [])

    def test_no_room_still_classified(self):
        p = cp.plan([comp(u"10", u"T1", u"M7850")], TABLE)
        self.assertEqual(p.exceptions, [(u"10", cp.NO_ROOM, u"")])
        self.assertEqual([e[1] for e in p.edits], [cp.TYPE])

    def test_type_conflict(self):
        t, _ = cp.crosswalk_from_rows([row(u"JSN", u"A1", u"23-11 00 00"),
                                       row(u"JSN", u"B2", u"23-13 00 00")])
        p = cp.plan([comp(u"10", u"T1", u"A1", RM), comp(u"11", u"T1", u"B2", RM)], t)
        self.assertEqual([e for e in p.edits if e[1] == cp.TYPE], [])
        self.assertEqual(p.exceptions[0][:2], (u"T1", cp.TYPE_CONFLICT))

    def test_unmatched_jsn(self):
        p = cp.plan([comp(u"10", u"T1", u"Q0000", RM)], TABLE)
        self.assertEqual(p.exceptions, [(u"T1", cp.UNMATCHED, u"JSN Q0000")])

    def test_custom_fields(self):
        p = cp.plan([comp(u"10", u"T1", u"M7850", RM, Space=u"")], TABLE,
                    fields={"component_space": u"Space"})
        self.assertIn((u"10", cp.INSTANCE, u"Space", u"", u"101"), p.edits)

    def test_counts(self):
        p = cp.plan([comp(u"10", u"T1", u"M7850"), room(u"1", u"ZZZ9")], TABLE)
        c = p.counts()
        self.assertEqual((c[cp.NO_ROOM], c[cp.UNMATCHED]), (1, 1))


class StarterTests(unittest.TestCase):
    ENTRIES = [
        (u"13-51 00 00", u"Healthcare Spaces", u"Hierarchy parent only"),
        (u"13-51 17 25", u"Soiled Utility Room, Healthcare", u"Required (inherits parent scope)"),
        (u"13-11 00 00", u"Space Planning Types", u"Not in VA scope"),
        (u"23-25 35 13 11", u"Nursing Station Telecommunications Equipment", u"Required (scoped)"),
    ]

    def test_scoped_rows_only(self):
        rows = cp.starter_rows(self.ENTRIES)
        self.assertEqual([(r[u"Source"], r[u"OmniClass"]) for r in rows],
                         [(cp.SEPS, u"13-51 17 25"), (cp.JSN, u"23-25 35 13 11")])
        self.assertEqual(rows[0], {u"Source": u"SEPS", u"Code": u"", u"OmniClass": u"13-51 17 25",
                                   u"OmniClass Name": u"Soiled Utility Room, Healthcare",
                                   u"VA Scope": u"Yes", u"Status": u""})

    def test_starter_loads_clean(self):
        t, probs = cp.crosswalk_from_rows(cp.starter_rows(self.ENTRIES))
        self.assertEqual((t, probs), ({}, []))

    def test_filled_code_without_status_reported(self):
        rows = cp.starter_rows(self.ENTRIES)
        rows[0][u"Code"] = u"USCL1"
        t, probs = cp.crosswalk_from_rows(rows)
        self.assertEqual(t, {})
        self.assertEqual(probs, [u"1 row(s) with a code but no Status were not used"])


class RoomLookupOffTests(unittest.TestCase):
    def test_no_room_not_reported_when_lookup_off(self):
        el = comp(u"10", u"T1", u"M7850")
        el["room_lookup"] = False
        p = cp.plan([el], TABLE)
        self.assertEqual(p.exceptions, [])
        self.assertEqual([e[1] for e in p.edits], [cp.TYPE])

    def test_room_ignored_when_lookup_off(self):
        el = comp(u"10", u"T1", u"M7850", RM)
        el["room_lookup"] = False
        p = cp.plan([el], TABLE)
        self.assertEqual([e for e in p.edits if e[1] == cp.INSTANCE], [])


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.plan = cp.plan([room(u"1", u"USCL1"), comp(u"10", u"T1", u"M7850", RM),
                             room(u"2", u"ZZZ9")], TABLE)

    def test_check_only_counts_planned(self):
        row = cp.summary_row(u"ARCH", self.plan, {}, u"check only", True)
        self.assertEqual(row, [u"ARCH", 1, 1, 1, 4, 1, u"check only"])

    def test_written_counts_only_written(self):
        results = {(u"1", F["room_category"]): cp.WRITTEN,
                   (u"T1", F["type_category"]): cp.OWNED}
        row = cp.summary_row(u"ARCH", self.plan, results, u"synced", False)
        self.assertEqual(row[1:5], [1, 0, 0, 1])

    def test_edit_rows(self):
        rows = cp.edit_report_rows(u"M", self.plan, {}, True)
        self.assertEqual(rows[0][0], u"M")
        self.assertEqual(rows[0][-1], cp.WOULD_WRITE)
        self.assertEqual(len(rows[0]), len(cp.EDIT_REPORT_HEADERS))
        rows = cp.edit_report_rows(u"M", self.plan, {}, False)
        self.assertEqual(rows[0][-1], u"not tried")

    def test_exception_rows(self):
        rows = cp.exception_report_rows(u"M", self.plan)
        self.assertEqual(rows, [[u"M", u"2", cp.UNMATCHED, u"SEPS ZZZ9"]])
        self.assertEqual(len(rows[0]), len(cp.EXCEPTION_REPORT_HEADERS))


class RoomMatchTests(unittest.TestCase):
    def test_extended_writes_and_flags(self):
        el = comp(u"10", u"T1", u"M7850", RM)
        el["room_match"], el["room_detail"] = u"extended", u"1.50 ft above the room"
        p = cp.plan([el], TABLE)
        self.assertIn((u"10", cp.INSTANCE, F["component_space"], u"", u"101"), p.edits)
        self.assertEqual(p.exceptions, [(u"10", cp.ROOM_EXTENDED, u"101: 1.50 ft above the room")])

    def test_inside_not_flagged(self):
        el = comp(u"10", u"T1", u"M7850", RM)
        el["room_match"] = u"inside"
        self.assertEqual(cp.plan([el], TABLE).exceptions, [])

    def test_ambiguous(self):
        el = comp(u"10", u"T1", u"M7850")
        el["room_match"], el["room_detail"] = u"ambiguous", u"0.25 ft from two rooms"
        p = cp.plan([el], TABLE)
        self.assertEqual(p.exceptions, [(u"10", cp.ROOM_AMBIGUOUS, u"0.25 ft from two rooms")])


if __name__ == "__main__":
    unittest.main()
