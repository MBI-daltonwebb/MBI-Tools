# -*- coding: utf-8 -*-
"""Tests for exportjob (Batch Export overnight jobs). No Revit needed.

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import datetime
import os
import shutil
import sys
import tempfile
import unittest
import xml.dom.minidom

_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))

from modelaudit import exportjob as ej  # noqa: E402
from modelaudit import exportplan as ep  # noqa: E402

LOCAL = {"kind": "local", "label": "A.rvt", "path": u"C:\\M\\A.rvt"}
CLOUD = {"kind": "cloud", "label": "B", "cloud": {"region": "US", "project_guid": "p",
                                                    "model_guid": "m"}}


def job(**kw):
    s = ep.new_settings()
    s["out_folder"] = u"C:\\Out"
    j = ej.new_job(u"Permit set", s, [LOCAL, CLOUD], 2023, ej.new_schedule())
    j.update(kw)
    return j


class JobTests(unittest.TestCase):
    def test_validate(self):
        self.assertEqual(ej.validate(job()), [])
        self.assertEqual(job()["revit"], u"2023")
        self.assertTrue(ej.validate(job(targets=[])))
        self.assertTrue(ej.validate(job(targets=[{"kind": "local", "label": "x", "path": ""}])))
        self.assertTrue(ej.validate(job(revit=u"")))
        self.assertTrue(ej.validate(job(schedule=ej.new_schedule(time=u"25:00"))))
        self.assertTrue(ej.validate(job(schedule=ej.new_schedule(ej.WEEKLY))))
        self.assertEqual(ej.validate(job(schedule=ej.new_schedule(ej.WEEKLY, day=u"Friday"))), [])

    def test_name_is_a_folder_name(self):
        self.assertEqual(ej.new_job(u"Permit: set/1", {}, [], 2023, {})["name"],
                         u"Permit- set-1")

    def test_parse_time(self):
        self.assertEqual(ej.parse_time(u"22:00"), (22, 0))
        self.assertEqual(ej.parse_time(u" 2:30 "), (2, 30))
        self.assertEqual(ej.parse_time(u"7"), (7, 0))
        for bad in (u"", u"24:00", u"10:60", u"10pm", None):
            self.assertIsNone(ej.parse_time(bad))

    def test_save_load(self):
        tmp = tempfile.mkdtemp()
        try:
            p = os.path.join(tmp, ej.JOB_FILE)
            j = job(name=u"Für Permit")
            ej.save(p, j)
            self.assertEqual(ej.load(p), j)
        finally:
            shutil.rmtree(tmp)

    def test_jobs_root(self):
        self.assertEqual(ej.jobs_root({"LOCALAPPDATA": u"C:\\L"}),
                         os.path.join(u"C:\\L", u"FirmScripts", ej.JOBS_FOLDER_NAME))
        self.assertEqual(ej.jobs_root({"LOCALAPPDATA": u"C:\\L"}, u"D:\\Jobs"), u"D:\\Jobs")


class WhenTests(unittest.TestCase):
    NOW = datetime.datetime(2026, 12, 3, 17, 15)  # a Thursday

    def test_once_and_daily(self):
        self.assertEqual(ej.next_start(ej.new_schedule(time=u"22:00"), self.NOW),
                         datetime.datetime(2026, 12, 3, 22, 0))
        self.assertEqual(ej.next_start(ej.new_schedule(ej.DAILY, u"02:30"), self.NOW),
                         datetime.datetime(2026, 12, 4, 2, 30))

    def test_weekly(self):
        self.assertEqual(ej.next_start(ej.new_schedule(ej.WEEKLY, u"22:00", u"Friday"), self.NOW),
                         datetime.datetime(2026, 12, 4, 22, 0))
        self.assertEqual(ej.next_start(ej.new_schedule(ej.WEEKLY, u"22:00", u"Thursday"),
                                       self.NOW), datetime.datetime(2026, 12, 3, 22, 0))
        self.assertEqual(ej.next_start(ej.new_schedule(ej.WEEKLY, u"09:00", u"Thursday"),
                                       self.NOW), datetime.datetime(2026, 12, 10, 9, 0))

    def test_task_xml(self):
        for sched, tag in ((ej.new_schedule(), u"TimeTrigger"),
                           (ej.new_schedule(ej.DAILY), u"ScheduleByDay"),
                           (ej.new_schedule(ej.WEEKLY, day=u"Monday"), u"Monday")):
            text = ej.task_xml(job(schedule=sched), u"C:\\Jobs\\A & B\\run_export.bat", self.NOW,
                               u"FIRM\\dw")
            body = text.split(u"?>", 1)[1]
            dom = xml.dom.minidom.parseString(body.encode("utf-8"))  # well-formed
            self.assertEqual(dom.getElementsByTagName("Command")[0].firstChild.data,
                             u"C:\\Jobs\\A & B\\run_export.bat")
            self.assertIn(tag, text)
            self.assertIn(u"<UserId>FIRM\\dw</UserId>", text)
            self.assertIn(u"<LogonType>InteractiveToken</LogonType>", text)
        self.assertIn(u"2026-12-03T22:00:00", ej.task_xml(job(), u"x", self.NOW))


class FilesTests(unittest.TestCase):
    def test_launcher_compiles_and_has_paths(self):
        text = ej.launcher_text(u"C:\\Jobs\\Für\\job.json", [u"C:\\Ext\\lib", u"D:\\F lib"])
        compile(text, "run_export.py", "exec")
        self.assertIn(u"exportjobrun.run_job(JOB, __revit__)", text)
        ns = {}
        exec(compile(text.split(u"try:")[0], "x", "exec"), ns)  # JOB and sys.path lines
        self.assertEqual(ns["JOB"], u"C:\\Jobs\\Für\\job.json")
        self.assertIn(u"D:\\F lib", sys.path)
        sys.path.remove(u"D:\\F lib")
        sys.path.remove(u"C:\\Ext\\lib")

    def test_batch(self):
        b = ej.batch_text(u"C:\\pyRevit\\bin\\pyrevit.exe", u"C:\\J\\run_export.py", u"2023",
                          u"C:\\J\\last_run_cli.txt")
        self.assertIn(u'"C:\\pyRevit\\bin\\pyrevit.exe" run "C:\\J\\run_export.py" --revit=2023 '
                      u'--purge > "C:\\J\\last_run_cli.txt" 2>&1', b)
        self.assertIn(u'"pyrevit" run', ej.batch_text(u"", u"l", u"2023", u"c"))

    def test_find_cli(self):
        env = {"PATH": u"C:\\Windows;\"C:\\Tools\"", "APPDATA": u"C:\\AD"}
        c = ej.cli_candidates(env, u"C:\\pyRevit-Master")
        self.assertEqual(c[0], os.path.join(u"C:\\pyRevit-Master", u"bin", u"pyrevit.exe"))
        self.assertIn(os.path.join(u"C:\\Tools", u"pyrevit.exe"), c)
        self.assertIn(os.path.join(u"C:\\AD", u"pyRevit-Master", u"bin", u"pyrevit.exe"), c)
        want = os.path.join(u"C:\\Tools", u"pyrevit.exe")
        self.assertEqual(ej.find_cli(c, lambda p: p == want), want)
        self.assertEqual(ej.find_cli(c, lambda p: False), u"")


class SchedulerTextTests(unittest.TestCase):
    def test_quote_args(self):
        self.assertEqual(ej.quote_args(ej.create_args(ej.task_name(u"A"), u"C:\\J\\task.xml")),
                         u'/Create /TN "Firm Scripts - Batch Export - A" /XML C:\\J\\task.xml /F')

    def test_parse_query(self):
        out = u'\r\n"\\Firm Scripts - Batch Export - A","12/3/2026 10:00:00 PM","Ready"\r\n'
        self.assertEqual(ej.parse_query_csv(out), (u"12/3/2026 10:00:00 PM", u"Ready"))
        self.assertEqual(ej.parse_query_csv(u""), (u"", u""))

    def test_status_line(self):
        self.assertEqual(ej.status_line(None), u"not run yet")
        s = ej.new_status(u"2026-12-03 22:00")
        self.assertIn(u"didn't finish", ej.status_line(s))
        s.update(finished=u"x", exported=12, problems=1)
        self.assertEqual(ej.status_line(s), u"2026-12-03 22:00: 12 file(s) exported, 1 problem(s)")
        s["error"] = u"boom"
        self.assertIn(u"failed: boom", ej.status_line(s))


if __name__ == "__main__":
    unittest.main()
