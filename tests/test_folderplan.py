# -*- coding: utf-8 -*-
"""Tests for Deploy to Folder planning (formadeploy.folderplan). No Revit needed."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from formadeploy import folderplan, manifest  # noqa: E402
from formadeploy.log import deployment_paths  # noqa: E402

SRC = r"C:\Src"
FS = r"\\fs01\Projects\123456\Revit"


def audited(*names):
    return [{"path": SRC + "\\" + n, "version": "2023", "workshared": True, "links": []}
            for n in names]


def models(*names, **kw):
    ms, blocking, _ = manifest.build_models(audited(*names), "123456", "Library", "2023",
                                            app_version="2023", remove_existing_links=True, **kw)
    assert not blocking, blocking
    return ms


class JobTests(unittest.TestCase):
    def test_new_job_is_marked_folder_and_has_no_hub(self):
        job = folderplan.new_job(SRC, {"": folderplan.folder_entry(FS)}, "123456", "Library",
                                 "2023")
        self.assertTrue(folderplan.is_folder_job(job))
        self.assertNotIn("hub_id", job)
        self.assertEqual(job["version"], manifest.JOB_VERSION)
        self.assertFalse(folderplan.is_folder_job(manifest.new_job(SRC, {}, "1", "a", "2023")))

    def test_job_file_names_say_folder_deploy(self):
        job_path, log_path = deployment_paths(r"C:\Downloads", "Library",
                                              datetime.datetime(2026, 12, 8, 15, 0, 0, 1),
                                              tool="folder_deploy")
        self.assertIn("Library_folder_deploy_20261208_150000", job_path)
        self.assertTrue(log_path.endswith("_log.txt"))


class PlanPathsTests(unittest.TestCase):
    def test_central_paths_use_new_names_in_target_folder(self):
        ms = models("PN111111_OLD_2023_ARCH.rvt", "PN111111_OLD_2023_STRU.rvt")
        blocking, warnings = folderplan.plan_paths(ms, {"": folderplan.folder_entry(FS)},
                                                   exists=lambda p: False)
        self.assertEqual(blocking, [])
        self.assertEqual(warnings, [])
        self.assertEqual(sorted(m["central_path"] for m in ms),
                         [FS + r"\PN123456_Library_2023_ARCH.rvt",
                          FS + r"\PN123456_Library_2023_STRU.rvt"])

    def test_existing_file_blocks_unless_it_is_this_models_saved_central(self):
        ms = models("PN111111_OLD_2023_ARCH.rvt")
        target = FS + r"\PN123456_Library_2023_ARCH.rvt"
        blocking, _ = folderplan.plan_paths(ms, {"": folderplan.folder_entry(FS)},
                                            exists=lambda p: True)
        self.assertEqual(len(blocking), 1)
        self.assertIn("never overwritten", blocking[0])
        ms[0]["central"] = target
        blocking, _ = folderplan.plan_paths(ms, {"": folderplan.folder_entry(FS)},
                                            exists=lambda p: True)
        self.assertEqual(blocking, [])

    def test_target_inside_source_folder_with_same_name_blocks(self):
        ms = models("PN123456_Library_2023_ARCH.rvt")
        blocking, _ = folderplan.plan_paths(ms, {"": folderplan.folder_entry(SRC)},
                                            exists=lambda p: False)
        self.assertEqual(len(blocking), 1)
        self.assertIn("source models", blocking[0])

    def test_missing_building_folder_blocks(self):
        a = audited("PN111111_OLD_2023_ARCH.rvt")
        a[0]["bldg"] = "GYM"
        ms, _, _ = manifest.build_models(a, "123456", "Library", "2023", buildings=["GYM"],
                                         remove_existing_links=True)
        blocking, _ = folderplan.plan_paths(ms, {"": folderplan.folder_entry(FS)})
        self.assertIn("no target folder", blocking[0])

    def test_two_buildings_sharing_one_folder_get_different_paths(self):
        a = audited("PN111111_OLD_2023_ARCH.rvt") * 2
        a = [dict(a[0], bldg="GYM"), dict(a[1], bldg="LIBRARY")]
        ms, blocking, _ = manifest.build_models(a, "123456", "Library", "2023",
                                                buildings=["GYM", "LIBRARY"],
                                                remove_existing_links=True)
        self.assertEqual(blocking, [])
        folders = {"GYM": folderplan.folder_entry(FS), "LIBRARY": folderplan.folder_entry(FS)}
        blocking, _ = folderplan.plan_paths(ms, folders, exists=lambda p: False)
        self.assertEqual(blocking, [])
        self.assertEqual(len(set(m["central_path"] for m in ms)), 2)

    def test_long_path_blocks(self):
        ms = models("PN111111_OLD_2023_ARCH.rvt")
        deep = FS + "\\" + "x" * 240
        blocking, _ = folderplan.plan_paths(ms, {"": folderplan.folder_entry(deep)},
                                            exists=lambda p: False)
        self.assertIn("characters", blocking[0])

    def test_c_drive_target_warns(self):
        ms = models("PN111111_OLD_2023_ARCH.rvt")
        _, warnings = folderplan.plan_paths(ms, {"": folderplan.folder_entry(r"C:\Temp")},
                                            exists=lambda p: False)
        self.assertEqual(len(warnings), 1)
        self.assertIn("C: drive", warnings[0])


class LinksTests(unittest.TestCase):
    def setUp(self):
        self.ms = models("PN111111_OLD_2023_ARCH.rvt", "PN111111_OLD_2023_STRU.rvt",
                         "PN111111_OLD_2023_MECH.rvt")
        folderplan.plan_paths(self.ms, {"": folderplan.folder_entry(FS)}, exists=lambda p: False)
        self.by = dict((m["disc"], m) for m in self.ms)

    def test_saved_peers_are_targets_unsaved_are_waiting(self):
        self.by["ARCH"]["central"] = self.by["ARCH"]["central_path"]
        self.by["STRU"]["central"] = self.by["STRU"]["central_path"]
        targets, waiting = folderplan.links_to_add(self.ms, self.by["ARCH"], [])
        self.assertEqual([t["id"] for t in targets], ["STRU"])
        self.assertEqual(targets[0]["path"], FS + r"\PN123456_Library_2023_STRU.rvt")
        self.assertEqual(targets[0]["disc"], "STRU")
        self.assertEqual(waiting, ["PN123456_Library_2023_MECH"])

    def test_already_linked_peers_are_skipped(self):
        for m in self.ms:
            m["central"] = m["central_path"]
        targets, waiting = folderplan.links_to_add(self.ms, self.by["ARCH"], ["STRU", "MECH"])
        self.assertEqual((targets, waiting), ([], []))

    def test_summary_shows_central_path(self):
        job = {"models": self.ms}
        rows = folderplan.summary_rows(job)
        self.assertTrue(rows[0][2].startswith(FS))


if __name__ == "__main__":
    unittest.main()
