# -*- coding: utf-8 -*-
"""Tests for reviewall (Model Review, lab extension). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import datetime
import os
import shutil
import sys
import tempfile
import unittest

_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(_root, "FirmToolsLab.extension", "lib"))

from modelaudit import linkcheck  # noqa: E402
from reviewall import plan, summary  # noqa: E402

ALL = [plan.STANDARDS, plan.LINKS, plan.WARNINGS]


def model(label, opened=True, standards=10, errors=None, error=u""):
    m = summary.new_model(label)
    m.update({"opened": opened, "standards": standards, "check_errors": errors or {},
              "error": error})
    return m


def finding(label, level):
    return {"level": level, "model": label, "link": u"X", "check": u"c", "message": u"m"}


def warn(label, guids):
    return {"label": label, "source": u"",
            "warnings": [{"text": u"t" + g, "guid": g, "severity": u"Warning",
                          "elements": [], "additional": []} for g in guids]}


class PlanTests(unittest.TestCase):
    def test_check_ids_keep_run_order(self):
        labels = [l for _, l in plan.CHECKS]
        self.assertEqual(plan.check_ids([labels[2], labels[0]]),
                         [plan.STANDARDS, plan.WARNINGS])
        self.assertEqual(plan.check_ids([]), [])

    def test_close_worksets_only_if_every_check_closes(self):
        s = {plan.STANDARDS: True, plan.LINKS: True, plan.WARNINGS: False}
        self.assertTrue(plan.close_worksets([plan.STANDARDS, plan.LINKS], s))
        self.assertFalse(plan.close_worksets(ALL, s))
        self.assertIsInstance(plan.close_worksets(ALL), bool)  # from config.py

    def test_report_paths_only_written(self):
        paths = plan.report_paths(ALL, {plan.STANDARDS: True, plan.LINKS: False,
                                        plan.WARNINGS: True})
        self.assertEqual(paths, {plan.STANDARDS: "Standards/dashboard.html",
                                 plan.WARNINGS: "Warnings/warnings.html"})


class SummaryTests(unittest.TestCase):
    def test_rows_count_per_model(self):
        models = [model(u"A"), model(u"B", standards=4)]
        findings = [finding(u"A", linkcheck.PROBLEM), finding(u"A", linkcheck.CHECK),
                    finding(u"A", linkcheck.CHECK), finding(u"B", linkcheck.PROBLEM)]
        warns = [warn(u"A", ["g1", "g1", "g2"]), warn(u"B", [])]
        rows = summary.model_rows(models, ALL, findings, warns)
        self.assertEqual(rows[0], [u"A", u"Yes", 10, 1, 2, 3, 2, u""])
        self.assertEqual(rows[1], [u"B", u"Yes", 4, 1, 0, 0, 0, u""])

    def test_not_chosen_and_failed_checks(self):
        m = model(u"A", errors={plan.WARNINGS: u"boom"})
        row = summary.model_rows([m], [plan.STANDARDS, plan.WARNINGS])[0]
        self.assertEqual(row[3:5], [summary.NOT_RUN, summary.NOT_RUN])
        self.assertEqual(row[5:7], [summary.FAILED, summary.FAILED])
        self.assertEqual(row[7], u"Warnings: boom")

    def test_model_that_did_not_open(self):
        row = summary.model_rows([model(u"A", opened=False, error=u"locked")], ALL)[0]
        self.assertEqual(row[1], u"No")
        self.assertIn(u"locked", row[7])

    def test_totals(self):
        models = [model(u"A"), model(u"B", opened=False)]
        tot = summary.totals(models, [plan.STANDARDS, plan.WARNINGS],
                             [finding(u"A", linkcheck.PROBLEM)], [warn(u"A", ["g"])])
        self.assertEqual((tot["models"], tot["opened"], tot["failed"]), (2, 1, 1))
        self.assertIsNone(tot["link_problems"])  # Links not chosen
        self.assertEqual(tot["warnings"], 1)

    def test_write_html_and_csv(self):
        folder = tempfile.mkdtemp()
        try:
            models = [model(u"PN123456_<Test>_2023_ARCH")]
            path, rows, tot = summary.write(
                folder, models, ALL, [], [warn(models[0]["label"], ["g"])],
                {plan.WARNINGS: "Warnings/warnings.html"},
                now=datetime.datetime(2026, 12, 11, 9, 0))
            with open(path, "rb") as f:
                html = f.read().decode("utf-8")
            self.assertIn(u"&lt;Test&gt;", html)
            self.assertNotIn(u"<Test>", html)
            self.assertIn(u'href="Warnings/warnings.html"', html)
            self.assertIn(u"No report", html)  # Standards and Links: no report path
            self.assertTrue(os.path.isfile(os.path.join(folder, plan.SUMMARY_CSV)))
        finally:
            shutil.rmtree(folder)


if __name__ == "__main__":
    unittest.main()
