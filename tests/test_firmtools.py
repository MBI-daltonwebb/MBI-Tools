# -*- coding: utf-8 -*-
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from firmtools import publish, version  # noqa: E402


class VersionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "FirmToolsBeta.extension")
        os.makedirs(os.path.join(self.root, "lib", "firmtools"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _write(self, data):
        with io.open(os.path.join(self.root, version.VERSION_FILE), "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, type(u"")) else json.dumps(data))

    def test_extension_root(self):
        here = os.path.join(self.root, "lib", "firmtools", "version.py")
        self.assertEqual(version.extension_root(here), self.root)
        self.assertIsNone(version.extension_root(self.tmp))

    def test_read_missing_bad_and_good(self):
        self.assertIsNone(version.read(self.root))
        self._write(u"{not json")
        self.assertIsNone(version.read(self.root))
        self._write({"published": "2026-12-10 12:30", "commit": "a26ea8d"})
        self.assertEqual(version.stamp(version.read(self.root)), "2026-12-10 12:30 (a26ea8d)")

    def test_stamp(self):
        self.assertEqual(version.stamp(None), "")
        self.assertEqual(version.stamp({"published": "2026-12-10 12:30"}), "2026-12-10 12:30")

    def test_status(self):
        info = {"published": "2026-12-10 12:30", "commit": "abc"}
        self.assertEqual(version.status("", None)[0], version.DEV)
        self.assertEqual(version.status(None, info)[0], version.UNKNOWN)
        self.assertEqual(version.status("2026-12-10 12:30 (abc)", info)[0], version.CURRENT)
        code, msg = version.status("2026-12-09 08:00 (old)", info)
        self.assertEqual(code, version.UPDATE)
        self.assertIn("2026-12-09 08:00 (old)", msg)
        self.assertIn("2026-12-10 12:30 (abc)", msg)

    def test_details(self):
        self.assertEqual(version.details(None), [])
        lines = version.details({"published_by": "dalton.webb", "uncommitted": True})
        self.assertEqual(len(lines), 2)


class PublishTests(unittest.TestCase):
    def test_included(self):
        self.assertTrue(publish.included("Firm Tools Beta.tab/Review.panel/About.pushbutton/script.py.py"))
        self.assertTrue(publish.included("lib\\formadeploy\\config.py"))
        self.assertFalse(publish.included("lib/formadeploy/__pycache__/config.cpython-310.pyc"))
        self.assertFalse(publish.included("lib/x.pyc"))
        self.assertFalse(publish.included("version.json"))
        self.assertFalse(publish.included("PN123_forma_deploy_20261210_job.json"))
        self.assertFalse(publish.included("aps_credentials.json"))
        self.assertFalse(publish.included("Thumbs.db"))

    def test_plan(self):
        src = {"a.py": (10, 100.0), "b.py": (10, 200.0), "c.py": (5, 100.0), "d.py": (7, 100.0),
               "lib/__pycache__/a.pyc": (3, 100.0)}
        dst = {"a.py": (10, 100.0),          # same
               "b.py": (10, 100.0),          # source newer
               "c.py": (6, 100.0),           # size differs
               "old.py": (1, 1.0),           # gone from source
               "version.json": (50, 1.0)}    # written by the script, kept
        copies, deletes = publish.plan(src, dst)
        self.assertEqual(copies, ["b.py", "c.py", "d.py"])
        self.assertEqual(deletes, ["old.py"])

    def test_plan_mtime_slack(self):
        copies, _ = publish.plan({"a.py": (10, 101.5)}, {"a.py": (10, 100.0)})
        self.assertEqual(copies, [])

    def test_plan_deletes_skipped_files_in_target(self):
        _, deletes = publish.plan({"a.py": (1, 1.0), "a.pyc": (1, 1.0)}, {"a.pyc": (1, 1.0)})
        self.assertEqual(deletes, ["a.pyc"])

    def test_longest_path_and_problem(self):
        rels = ["Firm Tools Beta.tab/Setup.panel/Setup2.stack/Linked Model Worksets.pushbutton/icon.dark.png",
                "lib/a.py", "lib/__pycache__/" + "x" * 300 + ".pyc"]
        length, full = publish.longest_path("C:\\FirmTools\\FirmToolsBeta.extension", rels)
        self.assertTrue(full.endswith("icon.dark.png"))
        self.assertIn("\\Setup2.stack\\", full)
        self.assertIsNone(publish.path_problem("C:\\FirmTools\\FirmToolsBeta.extension", rels))
        deep = "C:\\Users\\" + "x" * 200 + "\\FirmToolsBeta.extension"
        self.assertIn("too long", publish.path_problem(deep, rels))
        near = "C:\\" + "y" * (publish.MAX_PATH - 10 - len(rels[0]) - 4)
        msg = publish.path_problem(near, rels)
        self.assertIn("close to the limit", msg)

    def test_version_info(self):
        info = publish.version_info("2026-12-10 12:30", "abc", "dalton", False)
        self.assertEqual(version.stamp(info), "2026-12-10 12:30 (abc)")
        self.assertFalse(info["uncommitted"])


if __name__ == "__main__":
    unittest.main()
