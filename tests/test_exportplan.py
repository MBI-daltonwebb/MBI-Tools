# -*- coding: utf-8 -*-
"""Tests for exportplan (Batch Export). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import os
import shutil
import sys
import tempfile
import unittest

_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))

from modelaudit import exportplan as ep  # noqa: E402


def settings(**kw):
    s = ep.new_settings()
    s["out_folder"] = u"C:\\Out"
    s.update(kw)
    return s


class SettingsTests(unittest.TestCase):
    def test_validate(self):
        self.assertEqual(ep.validate(settings()), [])
        self.assertTrue(ep.validate(settings(formats=[])))
        self.assertTrue(ep.validate(settings(formats=[u"JPG"])))
        self.assertTrue(ep.validate(settings(pattern=u"Sheets")))
        self.assertEqual(ep.validate(settings(formats=[ep.IFC], pattern=u"")), [])
        self.assertTrue(ep.validate(settings(out_folder=u"")))

    def test_save_load(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, u"e.json")
            s = settings(formats=[ep.PDF, ep.DWG], sheet_set=u"Für Permit")
            ep.save(path, s)
            self.assertEqual(ep.load(path), s)
        finally:
            shutil.rmtree(tmp)

    def test_summary(self):
        lines = ep.summary_lines(settings(formats=[ep.PDF, ep.DWG], combine_pdf=True))
        self.assertIn(u"PDF: one combined file per model", lines)
        self.assertIn(u"DWG setup: Revit's default", lines)
        self.assertIn(u"PDF setup: Revit's default", lines)
        lines = ep.summary_lines(settings(formats=[ep.PDF], pdf_setup=u"Firm 30x42"))
        self.assertIn(u"PDF setup: Firm 30x42", lines)
        self.assertNotIn(u"PDF: one combined file per model", lines)


class NameTests(unittest.TestCase):
    def test_tokens(self):
        self.assertEqual(ep.tokens(u"{Sheet Number} - {Sheet Name} {Sheet Number} {Date}"),
                         [u"Sheet Number", u"Sheet Name", u"Date"])

    def test_clean(self):
        self.assertEqual(ep.clean_filename(u'A1.01 - Plan: "North"/East?.'),
                         u"A1.01 - Plan- -North--East-")
        self.assertEqual(ep.clean_filename(u"   "), u"unnamed")
        self.assertEqual(len(ep.clean_filename(u"x" * 400)), ep.MAX_NAME)

    def test_fill(self):
        name, missing = ep.fill(u"{Project Number}_{sheet number} {Revision}",
                                {u"Project Number": u"123456", u"Sheet Number": u"A101",
                                 u"Revision": u""})
        self.assertEqual(name, u"123456_A101")
        self.assertEqual(missing, [u"Revision"])

    def test_unique(self):
        self.assertEqual(ep.unique([u"A", u"a", u"B", u"A", u"A (2)"]),
                         [u"A", u"a (2)", u"B", u"A (3)", u"A (2) (2)"])

    def test_sheet_names(self):
        sheets = [{"id": 1, "label": u"A101", "values": {u"Sheet Number": u"A101",
                                                          u"Sheet Name": u"Plan"}},
                  {"id": 2, "label": u"A102", "values": {u"Sheet Number": u"A101",
                                                          u"Sheet Name": u"Plan"}}]
        out = ep.sheet_names(settings(pattern=u"{Model} {Sheet Number} - {Sheet Name}"),
                             sheets, {u"Model": u"Clinic"})
        self.assertEqual([o["name"] for o in out],
                         [u"Clinic A101 - Plan", u"Clinic A101 - Plan (2)"])

    def test_model_file_name(self):
        self.assertEqual(ep.model_file_name(u"Sub\\PN1_X_2023_ARCH.rvt"), u"PN1_X_2023_ARCH")
        self.assertEqual(ep.model_file_name(u"Clinic", u" - Permit"), u"Clinic - Permit")


if __name__ == "__main__":
    unittest.main()
