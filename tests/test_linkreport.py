"""Tests for the Links and Coordinates HTML report. No Revit needed."""
import datetime
import os
import shutil
import sys
import tempfile
import unittest

_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))

from modelaudit import linkcheck, linkreport  # noqa: E402


class LinkReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.mkdtemp()
        self.record = {
            "label": u'ARCH <script>alert("x")</script>',
            "source": u"model.rvt",
            "kind": "local",
            "key": "path:model.rvt",
            "path": u"P:\\model.rvt",
            "workshared": True,
            "site": u"Internal",
            "origin": [1.0, 2.0, 3.0],
            "angle": 0.0,
            "pbp": [1.0, 2.0, 3.0],
            "survey": [0.0, 0.0, 0.0],
            "samples": [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [0.0, 100.0, 0.0]],
            "links": [{
                "name": u"MECH & STRU",
                "path": u"P:\\consultant.rvt",
                "where": linkcheck.LOCAL,
                "key": u"",
                "status": u"Loaded",
                "attachment": u"Attachment",
                "nested": False,
                "file_exists": True,
                "file_version": u"2022",
                "instances": [{
                    "id": 42,
                    "pinned": False,
                    "workset": u"Workset1",
                    "samples": [[10.0, 0.0, 0.0], [110.0, 0.0, 0.0], [10.0, 100.0, 0.0]],
                    "link_samples": [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0],
                                     [0.0, 100.0, 0.0]],
                }],
            }],
        }
        self.reference = self.record["label"]
        self.findings = linkcheck.check_all([self.record], self.reference, running_year=2023)
        self.failures = [(u"Failed model", u"Read <failed>", u"traceback")]

    def tearDown(self):
        shutil.rmtree(self.temp)

    def test_build_html_includes_report_sections_and_escapes_data(self):
        html = linkreport.build_html(
            [self.record], self.findings, self.reference, self.failures,
            now=datetime.datetime(2026, 12, 3, 10, 0))

        self.assertIn("<title>Revit Links and Coordinates Report</title>", html)
        self.assertIn("Shared coordinates", html)
        self.assertIn("Findings", html)
        self.assertIn("Links and placements", html)
        self.assertIn("Model failures", html)
        self.assertIn("MECH &amp; STRU", html)
        self.assertIn("Off by 10.00 ft", html)
        self.assertIn(">42</td>", html)
        self.assertIn("OriginEW", html)
        self.assertIn("data-level=\"Check\"", html)
        self.assertIn("data-model=\"ARCH &lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;\"", html)
        self.assertNotIn("<script>alert", html)
        self.assertIn("Read &lt;failed&gt;", html)
        self.assertIn("2026-12-03 10:00", html)

    def test_build_html_handles_all_models_failing(self):
        html = linkreport.build_html([], [], None, self.failures)

        self.assertIn("0 model(s) read", html)
        self.assertIn("No model coordinates.", html)
        self.assertIn("No link or coordinate findings.", html)
        self.assertIn("No links were found.", html)
        self.assertIn("Failed model", html)

    def test_pinning_section(self):
        html = linkreport.build_html([self.record], self.findings, self.reference, [])
        self.assertIn("Every placed link copy was already pinned.", html)
        pins = linkcheck.pin_results([self.record], self.reference, {42: u"Owned by <bob>"})
        html = linkreport.build_html([self.record], self.findings, self.reference, [],
                                     pins=pins)
        self.assertIn("Pinning", html)
        self.assertIn("Owned by &lt;bob&gt;", html)
        self.assertIn('id="pin-detail"', html)

    def test_write_report_creates_html(self):
        path = linkreport.write_report(self.temp, [self.record], self.findings,
                                       self.reference, self.failures)

        self.assertTrue(os.path.isfile(path))
        with open(path, "r", encoding="utf-8") as report:
            self.assertIn("<!doctype html>", report.read())


if __name__ == "__main__":
    unittest.main()
