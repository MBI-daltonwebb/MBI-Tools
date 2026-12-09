# -*- coding: utf-8 -*-
"""Tests for translatereport (Translation Copy HTML report). No Revit needed."""
import datetime
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from formadeploy import translateplan as tp  # noqa: E402
from formadeploy import translatereport as tr  # noqa: E402


def g(n):
    return "{0:08d}-0000-0000-0000-000000000000".format(n)


def record():
    gr = {}
    tp.add_model(gr, g(1), g(90), "TMM-G")
    tp.set_links(gr, g(1), [(g(2), g(90), "TMM-A"), (g(3), g(90), "TMM-S")])
    rec = tp.build_record(gr, g(1), tp.copy_set(gr, g(1)), g(91), "urn", "US", "Korean")
    for i, m in enumerate(rec["models"]):
        m["copy"] = {"project_guid": g(91), "model_guid": g(50 + i)}
        m["status"] = tp.DONE
    a = rec["models"][1]
    a["report"] = [
        tp.report_row("TMM-A", "BLDG-H-JFT-A.rvt", tp.UNLOADED_OUTSIDE, True),
        tp.report_row("TMM-A", "OLD-SITE", tp.KEPT_UNLOADED, False),
        tp.report_row("TMM-A", "<script>", tp.NOT_IDENTIFIED, None),
    ]
    rec["models"][2]["report"] = [tp.report_row("TMM-S", "BLDG-H-JFT-A", tp.UNLOADED_OUTSIDE,
                                                False)]
    return rec


class ReportTests(unittest.TestCase):
    def test_outside_grouped_per_model(self):
        out = tr.outside_models(tp.report_rows(record()))
        self.assertEqual(out, [[u"BLDG-H-JFT-A", u"TMM-A, TMM-S", u"Yes, in TMM-A",
                                out[0][3]]])
        self.assertIn(u"Reload it in TMM-A", out[0][3])

    def test_outside_not_loaded_anywhere(self):
        rows = [tp.report_row("TMM-S", "X", tp.UNLOADED_OUTSIDE, False)]
        self.assertEqual(tr.outside_models(rows)[0][2], u"No")
        rows = [tp.report_row("TMM-S", "X", tp.UNLOADED_OUTSIDE, None)]
        self.assertEqual(tr.outside_models(rows)[0][2], u"Not known")

    def test_sections_and_counts(self):
        sec = tr.sections(record())
        self.assertEqual(len(sec["outside"]), 1)
        self.assertEqual([r[1] for r in sec["fix"]], [u"<script>"])
        self.assertEqual([r[1] for r in sec["kept"]], [u"OLD-SITE"])
        self.assertEqual(sec["original"], [])
        c = tr.counts(record())
        self.assertEqual((c["copies"], c["done"], c["outside"], c["reload"], c["fix"]),
                         (3, 3, 1, 1, 1))

    def test_html_escapes_and_sections(self):
        html = tr.build_html(record(), now=datetime.datetime(2026, 12, 8, 9, 30))
        self.assertIn(u"&lt;script&gt;", html)
        self.assertNotIn(u"<td><script>", html)
        self.assertIn(u"Not copied: models outside the copy set", html)
        self.assertIn(u"<details>", html)
        self.assertIn(u'class="act"', html)
        self.assertIn(u"Host model: TMM-G", html)
        self.assertIn(u"Target folder: Korean", html)
        self.assertLess(html.index(u"<h2>Not copied: models"), html.index(u"<h2>Links to fix"))

    def test_empty_report(self):
        rec = record()
        for m in rec["models"]:
            m["report"] = []
        html = tr.build_html(rec)
        self.assertIn(u"None: every linked model is in the copy set.", html)
        self.assertNotIn(u"To do:", html)

    def test_write(self):
        tmp = tempfile.mkdtemp()
        try:
            path = tr.html_path_for(os.path.join(tmp, u"TMM-G_translation_copy_x.json"))
            self.assertTrue(path.endswith(u"_links_report.html"))
            tr.write_html(record(), path)
            self.assertTrue(os.path.getsize(path) > 1000)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
