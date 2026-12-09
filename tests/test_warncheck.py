# -*- coding: utf-8 -*-
"""Tests for warncheck (Warnings button). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import sys
import unittest

_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))

from modelaudit import warncheck as wc  # noqa: E402
from modelaudit import warnreport  # noqa: E402

DUP = u"There are identical instances in the same place. This will result in double counting in schedules."
WALLS = u"Highlighted walls overlap. One of them may be ignored when Revit finds room boundaries."
ODD = u"Some brand new warning nobody has seen before. It goes on and on."
G_DUP, G_WALLS, G_ODD = u"AAA", u"BBB", u"CCC"


def w(text, guid, elements=(), additional=()):
    return {"text": text, "guid": guid, "severity": u"Warning",
            "elements": list(elements), "additional": list(additional)}


def model(label, *warnings):
    return {"label": label, "source": label + u".rvt", "warnings": list(warnings)}


class ClassifyTests(unittest.TestCase):
    def test_known(self):
        self.assertEqual(wc.classify(DUP)[0], u"Duplicate instances")
        self.assertEqual(wc.classify(WALLS)[0], u"Walls overlap")
        self.assertEqual(wc.classify(u"Room separation line is slightly off axis and may cause "
                                     u"inaccuracies.")[0], u"Slightly off axis")
        self.assertEqual(wc.classify(u"A wall and a room separation line overlap.")[0],
                         u"Room separation line overlap")
        self.assertEqual(wc.classify(u"Elements have duplicate 'Mark' values.")[0],
                         u"Duplicate values")

    def test_unknown_uses_first_sentence(self):
        short, advice = wc.classify(ODD)
        self.assertEqual(short, u"Some brand new warning nobody has seen before")
        self.assertEqual(advice, u"")
        self.assertTrue(len(wc.classify(u"x" * 100)[0]) <= 60)
        self.assertEqual(wc.classify(u"")[0], u"(no description)")


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.a = model(u"A", w(DUP, G_DUP, [1], [2]), w(DUP, G_DUP, [3], [4]),
                       w(WALLS, G_WALLS, [5, 6]))
        self.b = model(u"B", w(DUP, G_DUP.lower(), [1], [2]), w(ODD, u""))

    def test_groups_across_models(self):
        gs = wc.group([self.a, self.b])
        self.assertEqual([(g["type"], g["count"]) for g in gs],
                         [(u"Duplicate instances", 3), (u"Some brand new warning nobody has "
                                                         u"seen before", 1),
                          (u"Walls overlap", 1)])
        self.assertEqual(gs[0]["models"], {u"A": 2, u"B": 1})
        self.assertEqual(gs[0]["elements"], [1, 2, 3, 4])

    def test_rows(self):
        self.assertEqual(len(wc.warning_rows([self.a, self.b])), 5)
        self.assertTrue(all(len(r) == len(wc.WARNING_HEADERS)
                            for r in wc.warning_rows([self.a])))
        self.assertEqual(wc.warning_rows([self.a])[0][4], u"1")
        rows = wc.model_rows([self.a, self.b])
        self.assertEqual(rows[0][:4], [u"A", 3, 2,
                                       u"Duplicate instances (2); Walls overlap (1)"])
        headers, matrix = wc.type_matrix([self.a, self.b])
        self.assertEqual(headers[-2:], [u"A", u"B"])
        self.assertEqual(matrix[0][3:], [3, 2, 2, 1])
        self.assertTrue(all(len(r) == len(headers) for r in matrix))

    def test_no_warnings(self):
        self.assertEqual(wc.group([model(u"A")]), [])
        self.assertEqual(wc.model_rows([model(u"A")])[0][:4], [u"A", 0, 0, u""])


class ReportTests(unittest.TestCase):
    def test_html_is_escaped_and_contains_every_section(self):
        a = model(u"<A>", w(u"Warning <with> text", u"X", [1]))
        html = warnreport.build_html([a], [(u"<A>", u"<error>", u"")])
        self.assertIn(u"Revit Warnings", html)
        self.assertIn(u"Warnings by type", html)
        self.assertIn(u"Warnings by model", html)
        self.assertIn(u"Every warning", html)
        self.assertIn(u"&lt;A&gt;", html)
        self.assertIn(u"&lt;with&gt;", html)
        self.assertNotIn(u"<A>", html)
        self.assertIn(u'id="model-filter"', html)
        self.assertIn(u'id="type-filter"', html)
        self.assertIn(u'data-model="&lt;A&gt;"', html)
        self.assertIn(u'data-type="', html)
        self.assertIn(u'table-layout:fixed', html)
        self.assertIn(u'warning-detail-wrap', html)


if __name__ == "__main__":
    unittest.main()
