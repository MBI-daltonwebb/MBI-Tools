# -*- coding: utf-8 -*-
"""Tests for roomzone (room lookup with extended rooms). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelsetup import roomzone as rz  # noqa: E402


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# Two 10 x 10 rooms side by side, a 0.5 ft wall between them (x 10 to 10.5), 0 to 9 ft high.
A = rz.Zone(u"101", [box(0, 0, 10, 10)], 0.0, 9.0)
B = rz.Zone(u"102", [box(10.5, 0, 20.5, 10)], 0.0, 9.0)
# A room with a 4 x 4 island (shaft) in the middle.
C = rz.Zone(u"201", [box(0, 20, 10, 30), box(3, 23, 7, 27)], 0.0, 9.0)
ZONES = [A, B, C]


class OutlineTests(unittest.TestCase):
    def test_inside_and_outside(self):
        self.assertTrue(rz.in_outline(5, 5, A.loops))
        self.assertFalse(rz.in_outline(11, 5, A.loops))

    def test_island_is_a_hole(self):
        self.assertTrue(rz.in_outline(1, 21, C.loops))
        self.assertFalse(rz.in_outline(5, 25, C.loops))

    def test_distance(self):
        self.assertAlmostEqual(rz.outline_distance(10.2, 5, A.loops), 0.2)


class MatchTests(unittest.TestCase):
    def test_inside(self):
        zone, how, _ = rz.match(ZONES, (5, 5, 4))
        self.assertEqual((zone.info, how), (u"101", rz.INSIDE))

    def test_above_ceiling_needs_top(self):
        self.assertEqual(rz.match(ZONES, (5, 5, 11))[1], rz.NONE)
        zone, how, detail = rz.match(ZONES, (5, 5, 11), top=3)
        self.assertEqual((zone.info, how), (u"101", rz.EXTENDED))
        self.assertIn(u"above", detail)

    def test_below_needs_bottom(self):
        zone, how, detail = rz.match(ZONES, (5, 5, -0.5), bottom=1)
        self.assertEqual((zone.info, how), (u"101", rz.EXTENDED))
        self.assertIn(u"below", detail)

    def test_in_wall_nearest_room(self):
        zone, how, _ = rz.match(ZONES, (10.1, 5, 4), side=1)
        self.assertEqual((zone.info, how), (u"101", rz.EXTENDED))

    def test_wall_centre_is_ambiguous(self):
        zone, how, _ = rz.match(ZONES, (10.25, 5, 4), side=1)
        self.assertEqual((zone, how), (None, rz.AMBIGUOUS))

    def test_two_inch_side_stays_out_of_a_six_inch_wall_centre(self):
        side = 2.0 / 12
        self.assertEqual(rz.match(ZONES, (10.25, 5, 4), side=side)[1], rz.NONE)
        self.assertEqual(rz.match(ZONES, (10.1, 5, 4), side=side)[0].info, u"101")

    def test_too_far(self):
        self.assertEqual(rz.match(ZONES, (15, 15, 4), side=1)[1], rz.NONE)

    def test_side_needs_height_reach(self):
        self.assertEqual(rz.match(ZONES, (10.1, 5, 20), side=1, top=3)[1], rz.NONE)



class StackedTests(unittest.TestCase):
    # A: 0 to 9 ft (ceiling at 9). Upper room's floor line at 12 ft (slab 11 to 12).
    UPPER = rz.Zone(u"301", [box(0, 0, 10, 10)], 12.0, 21.0)

    def m(self, z, top=4):
        return rz.match([A, self.UPPER], (5, 5, z), top=top, bottom=1)

    def test_plenum_belongs_below(self):
        self.assertEqual(self.m(10.5)[0].info, u"101")

    def test_slab_belongs_above(self):
        zone, how, detail = self.m(11.5)
        self.assertEqual((zone.info, how), (u"301", rz.EXTENDED))
        self.assertIn(u"below", detail)

    def test_upper_room_inside(self):
        self.assertEqual(self.m(13)[:2], (self.UPPER, rz.INSIDE))

    def test_top_stops_at_floor_even_if_large(self):
        self.assertEqual(self.m(11.5, top=10)[0].info, u"301")

    def test_limits_without_stack(self):
        self.assertEqual(rz.limits(A, [A], 4, 1), (-1.0, 13.0))

    def test_limits_with_stack(self):
        self.assertEqual(rz.limits(A, [A, self.UPPER], 4, 1), (-1.0, 11.0))
        self.assertEqual(rz.limits(self.UPPER, [A, self.UPPER], 4, 1), (11.0, 25.0))


class FirstMatchTests(unittest.TestCase):
    def test_inside_point_wins(self):
        zone, how, _ = rz.first_match(ZONES, [(10.1, 5, 4), (5, 5, 4)], side=1)
        self.assertEqual((zone.info, how), (u"101", rz.INSIDE))

    def test_extended_before_ambiguous(self):
        zone, how, _ = rz.first_match(ZONES, [(10.25, 5, 4), (10.1, 5, 4)], side=1)
        self.assertEqual(how, rz.EXTENDED)

    def test_nothing(self):
        self.assertEqual(rz.first_match(ZONES, [(50, 50, 4)]), (None, rz.NONE, u""))


if __name__ == "__main__":
    unittest.main()
