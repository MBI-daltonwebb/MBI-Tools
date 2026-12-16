# -*- coding: utf-8 -*-
"""Tests for the pure-Python modules (no Revit needed).

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import datetime
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from formadeploy import aps, config, linkplan, manifest, naming, upgrade  # noqa: E402
from formadeploy.log import deployment_paths  # noqa: E402


class DeploymentPathsTests(unittest.TestCase):
    def test_project_name_is_sanitized_and_job_and_log_share_timestamp(self):
        stamp = datetime.datetime(2026, 11, 18, 8, 20, 27, 693)
        job_path, log_path = deployment_paths(r"C:\Downloads", "San Diego: East", stamp)
        self.assertEqual(os.path.basename(job_path),
                         "San_Diego_East_forma_deploy_20261118_082027_000693_job.json")
        self.assertEqual(os.path.basename(log_path),
                         "San_Diego_East_forma_deploy_20261118_082027_000693_log.txt")

    def test_existing_job_or_log_names_get_a_shared_suffix(self):
        stamp = datetime.datetime(2026, 11, 18, 8, 20, 27, 693)
        with tempfile.TemporaryDirectory() as folder:
            job_path, _ = deployment_paths(folder, "San Diego", stamp)
            with open(job_path, "w"):
                pass
            job_path, log_path = deployment_paths(folder, "San Diego", stamp)
            self.assertEqual(os.path.basename(job_path),
                             "San_Diego_forma_deploy_20261118_082027_000693_2_job.json")
            self.assertEqual(os.path.basename(log_path),
                             "San_Diego_forma_deploy_20261118_082027_000693_2_log.txt")

    def test_existing_log_name_also_gets_a_shared_suffix(self):
        stamp = datetime.datetime(2026, 11, 18, 8, 20, 27, 693)
        with tempfile.TemporaryDirectory() as folder:
            _, log_path = deployment_paths(folder, "San Diego", stamp)
            with open(log_path, "w"):
                pass
            job_path, log_path = deployment_paths(folder, "San Diego", stamp)
            self.assertTrue(os.path.basename(job_path).endswith("_2_job.json"))
            self.assertTrue(os.path.basename(log_path).endswith("_2_log.txt"))

    def test_blank_project_name_is_rejected(self):
        with self.assertRaises(ValueError):
            deployment_paths(r"C:\Downloads", "   ")


class NamingTests(unittest.TestCase):
    def test_parses_standard_name(self):
        p = naming.parse(r"C:\Proj\PN123456_SANDBOX_2025_ARCH.rvt")
        self.assertEqual((p.pn, p.name, p.year, p.disc, p.junk),
                         ("123456", "SANDBOX", "2025", "ARCH", []))

    def test_mp_is_combined_mech_and_plum_discipline(self):
        parsed = naming.parse("PN123456_SANDBOX_2025_MP.rvt")
        self.assertEqual(parsed.disc, "MP")
        self.assertEqual(naming.build_name("123456", "SANDBOX", "2025", "MP", letter=True),
                         "PN123456_SANDBOX_2025_MP")

    def test_et_is_combined_elect_and_tele_discipline(self):
        parsed = naming.parse("PN123456_SANDBOX_2025_ET.rvt")
        self.assertEqual(parsed.disc, "ET")
        self.assertEqual(naming.discipline_suffix("MBI Project Template-2023-ET.rvt"), "ET")
        self.assertEqual(naming.build_name("123456", "SANDBOX", "2025", "ET", letter=True),
                         "PN123456_SANDBOX_2025_ET")

    def test_all_disciplines(self):
        for d in config.DISCIPLINES:
            self.assertEqual(naming.parse("PN123456_SANDBOX_2025_" + d).disc, d)

    def test_one_letter_codes(self):
        for letter, disc in (("A", "ARCH"), ("E", "ELECT"), ("I", "INT"), ("M", "MECH"),
                             ("P", "PLUM"), ("S", "STRU"), ("F", "FIRE"), ("T", "TELE"),
                             ("G", "GEN")):
            p = naming.parse("PN123456_SANDBOX_2024_{0}.rvt".format(letter))
            self.assertEqual(p.disc, disc)
        # The letter after the full code is junk, not a second discipline.
        p = naming.parse("PN123456_SANDBOX_2024_ARCH_M.rvt")
        self.assertEqual((p.disc, p.junk), ("ARCH", ["M"]))

    def test_one_letter_building_allowed(self):
        self.assertIsNone(naming.validate_building("A"))
        p = naming.parse("PN123456_SANDBOX_A_2025_MECH", ["A"])
        self.assertEqual((p.bldg, p.disc), ("A", "MECH"))
        self.assertEqual(naming.build_name("123456", "SANDBOX", "2025", "MECH", "A"),
                         "PN123456_SANDBOX_A_2025_MECH")

    def test_build_name_with_letter(self):
        self.assertEqual(naming.build_name("123456", "SANDBOX", "2025", "MECH", letter=True),
                         "PN123456_SANDBOX_2025_M")
        self.assertEqual(naming.build_name("123456", "SANDBOX", "2025", "FIRE", "GYM", letter=True),
                         "PN123456_SANDBOX_GYM_2025_F")
        self.assertEqual(naming.parse("PN123456_SANDBOX_2025_M").code, "M")
        self.assertEqual(naming.build_name("123456", "SANDBOX", "2025", "SITE", letter=True),
                         "PN123456_SANDBOX_2025_SITE")
        self.assertEqual(naming.build_name("123456", "SANDBOX", "2025", "GEN", letter=True),
                         "PN123456_SANDBOX_2025_G")

    def test_site_discipline_names(self):
        parsed = naming.parse("PN123456_SANDBOX_2025_SITE.rvt")
        self.assertEqual(parsed.disc, "SITE")
        self.assertEqual(naming.discipline_in("Firm Site Model 2025.rte"), "SITE")

    def test_template_discipline_suffixes(self):
        examples = (("MBI Project Template-2023-A.rvt", "ARCH"),
                    ("MBI Project Template-2023-MP.rvt", "MP"),
                    ("MBI Project Template-2024-G.rvt", "GEN"),
                    ("West - MBI Project Template (Imperial)-2023-ET.rvt", "ET"))
        for filename, discipline in examples:
            self.assertEqual(naming.discipline_suffix(filename), discipline)
            self.assertEqual(naming.discipline_in(filename), discipline)
        self.assertIsNone(naming.discipline_suffix("Office Template Rev A.rte"))
        self.assertTrue(naming.uses_letters([examples[i][0] for i in (0, 1, 2)]))

    def test_uses_letters(self):
        letters = [naming.parse("PN123456_X_2024_A"), naming.parse("PN123456_X_2024_M")]
        self.assertTrue(naming.uses_letters(letters + [naming.parse("PN123456_X_2024_ELECT")]))
        self.assertFalse(naming.uses_letters([naming.parse("PN123456_X_2024_ARCH"), None]))
        self.assertFalse(naming.uses_letters([]))

    def test_build_models_with_letters(self):
        audited = [{"path": "C:\\s\\PN000001_OLD_2024_A.rvt", "version": "2024",
                    "workshared": True, "links": ["C:\\s\\PN000001_OLD_2024_M.rvt"]},
                   {"path": "C:\\s\\PN000001_OLD_2024_M.rvt", "version": "2024",
                    "workshared": True, "links": []}]
        models, blocking, _ = manifest.build_models(audited, "123456", "NEW", "2025", letters=True)
        self.assertEqual(blocking, [])
        self.assertEqual([m["new_name"] for m in models],
                         ["PN123456_NEW_2025_A", "PN123456_NEW_2025_M"])
        self.assertEqual(models[0]["links"][0]["key"], "MECH")

    def test_template_names_ignore_letters(self):
        self.assertIsNone(naming.discipline_in("Office Template Rev A.rte"))

    def test_interior_codes_read_as_int(self):
        self.assertEqual(naming.parse("PN123456_SANDBOX_2024_INT").disc, "INT")
        self.assertEqual(naming.parse("PN123456_SANDBOX_2024_INTR").disc, "INT")

    def test_name_with_underscores_and_discipline_word(self):
        p = naming.parse("PN123456_MECH_PLANT_ROOM_2024_ELECT.rvt")
        self.assertEqual((p.name, p.year, p.disc), ("MECH_PLANT_ROOM", "2024", "ELECT"))

    def test_junk_suffix_ignored(self):
        p = naming.parse("PN123456_SANDBOX_2025_ARCH_Central_jsmith.rvt")
        self.assertEqual(p.disc, "ARCH")
        self.assertEqual(p.junk, ["Central", "jsmith"])

    def test_alias_and_case(self):
        self.assertEqual(naming.parse("pn123456_Sandbox_2025_elec").disc, "ELECT")
        self.assertEqual(naming.parse("PN123456_SANDBOX_2025_FP").disc, "FIRE")

    def test_cloud_path(self):
        p = naming.parse("Autodesk Docs://Proj/PN123456_SANDBOX_2025_PLUMB.rvt")
        self.assertEqual(p.disc, "PLUM")  # old PLUMB code reads as PLUM

    def test_rejects_bad_names(self):
        for bad in ("SANDBOX_ARCH.rvt", "PN12345_SANDBOX_2025_ARCH", "PN123456_SANDBOX_ARCH",
                    "PN123456_SANDBOX_2025_STRUCT", "PN123456_2025_ARCH"):
            self.assertIsNone(naming.parse(bad), bad)

    def test_backup_detection(self):
        self.assertTrue(naming.is_backup_file("PN123456_SANDBOX_2025_ARCH.0003.rvt"))
        self.assertFalse(naming.is_backup_file("PN123456_SANDBOX_2025_ARCH.rvt"))

    def test_build_name(self):
        self.assertEqual(naming.build_name("654321", "NEWJOB", "2025", "MECH"),
                         "PN654321_NEWJOB_2025_MECH")
        name = naming.build_name("######", "San Diego", "2025", "ARCH")
        self.assertEqual(name, "PN######_San Diego_2025_ARCH")
        parsed = naming.parse(name)
        self.assertEqual((parsed.pn, parsed.name), ("######", "San Diego"))

    def test_build_name_validation(self):
        self.assertFalse(naming.validate_parts("######", "SANDBOX", "2025"))
        self.assertFalse(naming.validate_parts("123456", "San Diego", "2025"))
        self.assertTrue(naming.validate_parts("#####", "SANDBOX", "2025"))
        self.assertTrue(naming.validate_parts("123456", " San Diego ", "2025"))
        with self.assertRaises(naming.InvalidNameError):
            naming.build_name("12345", "NEWJOB", "2025", "MECH")
        with self.assertRaises(naming.InvalidNameError):
            naming.build_name("123456", "NEW?JOB", "2025", "MECH")
        with self.assertRaises(naming.InvalidNameError):
            naming.build_name("123456", "NEWJOB", "2025", "STRUCT")

    def test_clean_pn(self):
        self.assertEqual(naming.clean_pn(" pn123456 "), "123456")
        self.assertEqual(naming.clean_pn("PN######"), "######")


def _audit(name, links=(), version="2025"):
    return {"path": "C:\\src\\" + name + ".rvt", "version": version, "workshared": True,
            "links": ["C:\\src\\" + l + ".rvt" for l in links]}


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.audited = [
            _audit("PN000001_TEMPLATE_2024_ARCH", ["PN000001_TEMPLATE_2024_MECH",
                                                  "PN999999_OTHERJOB_2024_ARCH"], "2024"),
            _audit("PN000001_TEMPLATE_2024_MECH", ["PN000001_TEMPLATE_2024_ARCH"], "2024"),
        ]

    def test_builds_new_names_and_links(self):
        models, blocking, warnings = manifest.build_models(
            self.audited, "123456", "SANDBOX", "2025", app_version="2025")
        self.assertEqual(blocking, [])
        self.assertEqual([m["new_name"] for m in models],
                         ["PN123456_SANDBOX_2025_ARCH", "PN123456_SANDBOX_2025_MECH"])
        self.assertEqual(models[0]["links"][0]["key"], "MECH")
        # Another project's ARCH must not be matched to ours.
        self.assertIsNone(models[0]["links"][1]["key"])
        self.assertTrue(any("upgraded from Revit 2024 to 2025" in w for w in warnings))
        self.assertTrue(any("OTHERJOB" in w for w in warnings))

    def test_build_models_can_discard_source_link_mapping(self):
        models, blocking, warnings = manifest.build_models(
            self.audited, "123456", "SANDBOX", "2025", remove_existing_links=True)
        self.assertEqual(blocking, [])
        self.assertTrue(all(not model["links"] for model in models))
        self.assertEqual([model["source_link_count"] for model in models], [2, 1])
        self.assertFalse(any("left as is" in warning for warning in warnings))

    def test_builds_from_template_style_filenames(self):
        audited = [
            {"path": r"C:\src\MBI Project Template-2023-A.rvt", "version": "2023",
             "workshared": True,
             "links": [r"C:\src\MBI Project Template-2023-MP.rvt"]},
            {"path": r"C:\src\MBI Project Template-2023-MP.rvt", "version": "2023",
             "workshared": True, "links": []},
            {"path": r"C:\src\MBI Project Template-2024-G.rvt", "version": "2024",
             "workshared": True, "links": []},
            {"path": r"C:\src\West - MBI Project Template (Imperial)-2023-ET.rvt",
             "version": "2023", "workshared": True, "links": []},
        ]
        models, blocking, warnings = manifest.build_models(
            audited, "123456", "SANDBOX", "2025", letters=True)
        self.assertEqual(blocking, [])
        self.assertEqual([m["new_name"] for m in models],
                         ["PN123456_SANDBOX_2025_A", "PN123456_SANDBOX_2025_MP",
                          "PN123456_SANDBOX_2025_G", "PN123456_SANDBOX_2025_ET"])
        self.assertEqual([m["disc"] for m in models], ["ARCH", "MP", "GEN", "ET"])
        self.assertEqual(models[0]["links"][0]["key"], "MP")
        self.assertEqual(sum("non-standard source name" in w for w in warnings), 4)

    def test_split_template_deployment_choices(self):
        choices = [
            ("MBI Project Template-2023-ET.rvt", ["ET"], ["ET"]),
            ("MBI Project Template-2023-ET.rvt", ["ELECT", "TELE"], ["ELECT", "TELE"]),
            ("MBI Project Template-2023-MP.rvt", ["MP"], ["MP"]),
            ("MBI Project Template-2023-MP.rvt", ["MECH"], ["MECH"]),
            ("MBI Project Template-2023-MP.rvt", ["PLUM"], ["PLUM"]),
            ("MBI Project Template-2023-MP.rvt", ["MECH", "PLUM"], ["MECH", "PLUM"]),
        ]
        for filename, requested, expected in choices:
            audited = [{"path": "C:\\src\\" + filename, "version": "2023",
                        "workshared": True, "links": [], "deploy_discs": requested}]
            models, blocking, _ = manifest.build_models(
                audited, "123456", "SANDBOX", "2025", letters=True)
            self.assertEqual(blocking, [], requested)
            self.assertEqual([model["disc"] for model in models], expected, requested)
            self.assertEqual([model["new_name"] for model in models],
                             ["PN123456_SANDBOX_2025_{0}".format(
                                 naming.discipline_letter(disc) if len(disc) > 1 and
                                 disc in ("ELECT", "TELE", "MECH", "PLUM") else disc)
                              for disc in expected], requested)

    def test_split_source_link_is_reported_as_ambiguous(self):
        audited = [
            {"path": r"C:\src\MBI Project Template-2023-ET.rvt", "version": "2023",
             "workshared": True, "links": [r"C:\src\MBI Project Template-2023-MP.rvt"],
             "deploy_discs": ["ET"]},
            {"path": r"C:\src\MBI Project Template-2023-MP.rvt", "version": "2023",
             "workshared": True, "links": [], "deploy_discs": ["MECH", "PLUM"]},
        ]
        models, blocking, warnings = manifest.build_models(
            audited, "123456", "SANDBOX", "2025")
        self.assertEqual(blocking, [])
        self.assertIsNone(models[0]["links"][0]["key"])
        self.assertTrue(any("links to this source may be ambiguous" in warning
                            for warning in warnings))

    def test_combined_et_overlaps_elect_or_tele(self):
        audited = [_audit("PN000001_TEMPLATE_2024_ET"),
                   _audit("PN000001_TEMPLATE_2024_ELECT")]
        _, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025")
        self.assertTrue(any("Overlapping models for ELECT" in message for message in blocking))

    def test_newer_version_blocks(self):
        audited = [_audit("PN000001_TEMPLATE_2026_ARCH", version="2026")]
        _, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025", "2025")
        self.assertTrue(any("Revit 2026" in b for b in blocking))

    def test_duplicate_discipline_blocks(self):
        audited = [_audit("PN000001_TEMPLATE_2025_ARCH"), _audit("PN000001_TEMPLATE_2025_ARCH_old")]
        _, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025", "2025")
        self.assertTrue(any("More than one ARCH" in b for b in blocking))

    def test_unparseable_blocks_only_that_model(self):
        audited = self.audited + [_audit("Random_Model", ["PN000001_TEMPLATE_2024_ARCH"])]
        models, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025")
        self.assertEqual(blocking, [])
        self.assertEqual([m["status"] for m in models],
                         [manifest.PENDING, manifest.PENDING, manifest.BLOCKED])
        bad = models[2]
        self.assertIsNone(bad["key"])
        self.assertIsNone(bad["new_name"])
        self.assertEqual(bad["old_name"], "Random_Model")
        self.assertIn("known discipline", bad["error"])
        self.assertEqual(bad["links"], [])
        self.assertEqual(manifest.active_models(models), models[:2])

    def test_picked_discipline_unblocks_unparseable_name(self):
        audited = [_audit("PN000001_TEMPLATE_2024_ARCH"), _audit("Random_Model")]
        audited[1]["picked_disc"] = "STRU"
        models, blocking, warnings = manifest.build_models(audited, "123456", "SANDBOX", "2025")
        self.assertEqual(blocking, [])
        self.assertEqual([m["new_name"] for m in models],
                         ["PN123456_SANDBOX_2025_ARCH", "PN123456_SANDBOX_2025_STRU"])
        self.assertTrue(any("Random_Model.rvt: non-standard" in w for w in warnings))

    def test_unknown_picked_discipline_blocks_that_model(self):
        audited = [_audit("PN000001_TEMPLATE_2024_ARCH"), _audit("Random_Model")]
        audited[1]["picked_disc"] = "NOPE"
        models, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025")
        self.assertEqual(blocking, [])
        self.assertEqual(models[1]["status"], manifest.BLOCKED)
        self.assertIn("NOPE", models[1]["error"])

    def test_invalid_split_choice_blocks_that_model(self):
        audited = [_audit("PN000001_TEMPLATE_2024_ARCH"), _audit("PN000001_TEMPLATE_2024_MP")]
        for bad in ([], ["ELECT"], ["MECH", "MECH"], "MECH"):
            audited[1]["deploy_discs"] = bad
            models, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025")
            self.assertEqual(blocking, [], bad)
            self.assertEqual([m["status"] for m in models],
                             [manifest.PENDING, manifest.BLOCKED], bad)

    def test_blocked_model_still_stops_run_if_newer_revit(self):
        audited = [_audit("PN000001_TEMPLATE_2024_ARCH"), _audit("Random_Model", version="2026")]
        _, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025", "2025")
        self.assertTrue(any("Revit 2026" in b for b in blocking))

    def test_blocked_models_are_left_out_of_links_and_matching(self):
        audited = [_audit("PN000001_TEMPLATE_2024_ARCH"), _audit("PN000001_TEMPLATE_2024_MECH"),
                   _audit("Random_Model")]
        models, _, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025",
                                             remove_existing_links=True)
        plan = linkplan.deployment_missing_links(models, {})
        self.assertEqual(plan, {"ARCH": ["MECH"], "MECH": ["ARCH"]})
        self.assertEqual(linkplan.deployment_link_worksets(models, models[0]),
                         [linkplan.link_workset("MECH")])
        self.assertIsNone(manifest.match_link(models, r"C:\src\Random_Model.rvt"))
        job = {"models": models}
        self.assertEqual(manifest.blocked_models(job), [models[2]])
        rows = manifest.summary_rows(job)
        self.assertEqual(rows[2][:4], ["Random_Model", "-", "-", manifest.BLOCKED])
        self.assertEqual(manifest.label(models[2]), "Random_Model")

    def test_discipline_choices_and_needs_discipline(self):
        self.assertTrue(manifest.needs_discipline(r"C:\src\Random_Model.rvt"))
        self.assertFalse(manifest.needs_discipline(r"C:\src\PN000001_X_2024_ARCH.rvt"))
        self.assertFalse(manifest.needs_discipline(r"C:\src\MBI Project Template-2023-A.rvt"))
        choices = manifest.discipline_choices(r"C:\src\Clinic Mechanical model.rvt")
        self.assertEqual(choices[0], "MECH")
        self.assertEqual(sorted(choices), sorted(config.DISCIPLINES))
        self.assertEqual(manifest.discipline_choices(r"C:\src\Random.rvt"),
                         list(config.DISCIPLINES))

    def test_match_link_old_and_new_pn(self):
        models, _, _ = manifest.build_models(self.audited, "123456", "SANDBOX", "2025", "2025")
        self.assertEqual(manifest.match_link(models, "PN000001_TEMPLATE_2024_MECH.rvt")["key"], "MECH")
        self.assertEqual(manifest.match_link(models, "PN123456_SANDBOX_2025_MECH.rvt")["key"], "MECH")
        self.assertIsNone(manifest.match_link(models, "PN555555_X_2025_MECH.rvt"))

    def test_combined_mp_matches_mech_or_plum_links(self):
        audited = [_audit("PN000001_TEMPLATE_2024_MP"),
                   _audit("PN000001_TEMPLATE_2024_ARCH", links=[
                       "PN000001_TEMPLATE_2024_MECH",
                       "PN000001_TEMPLATE_2024_PLUM"])]
        models, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025")
        self.assertEqual(blocking, [])
        self.assertEqual([link["key"] for link in models[1]["links"]], ["MP", "MP"])

    def test_combined_et_matches_elect_or_tele_links(self):
        audited = [_audit("PN000001_TEMPLATE_2024_ET"),
                   _audit("PN000001_TEMPLATE_2024_ARCH", links=[
                       "PN000001_TEMPLATE_2024_ELECT",
                       "PN000001_TEMPLATE_2024_TELE"])]
        models, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025")
        self.assertEqual(blocking, [])
        self.assertEqual([link["key"] for link in models[1]["links"]], ["ET", "ET"])

    def test_combined_mp_overlaps_separate_discipline(self):
        audited = [_audit("PN000001_TEMPLATE_2024_MP"),
                   _audit("PN000001_TEMPLATE_2024_MECH")]
        _, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025")
        self.assertTrue(any("Overlapping models for MECH" in b for b in blocking))

    def test_save_and_load_roundtrip(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "job.json")
            # Accented label: IronPython's json crashed on these with ensure_ascii=True.
            job = manifest.new_job(tmp, {"": manifest.folder_entry("pid", "urn:x", u"Élévations")},
                                   "123456", "SANDBOX", "2025", hub_id="b.hub")
            self.assertEqual(job["link_mode"], manifest.LINK_MODE_REBUILD_SAME_BUILDING)
            job["models"], _, _ = manifest.build_models(self.audited, "123456", "SANDBOX", "2025")
            manifest.save(job, path)
            manifest.save(job, path)  # overwrite works
            self.assertEqual(manifest.load(path), job)
        finally:
            shutil.rmtree(tmp)


class BlockedRetryTests(unittest.TestCase):
    """D86: Resume Job re-checks a blocked model."""

    def _job(self, letters=False):
        audited = []
        for bldg in ("BLDA", "BLDB"):
            for disc in ("ARCH", "MECH"):
                a = _audit("PN000001_TEMPLATE_{0}_2025_{1}".format(bldg, disc))
                a["bldg"] = bldg
                audited.append(a)
        bad = _audit("Structure model")
        bad["bldg"] = "BLDA"
        audited.append(bad)
        job = manifest.new_job(r"C:\src", {
            "BLDA": manifest.folder_entry("pid", "urn:a", "A"),
            "BLDB": manifest.folder_entry("pid", "urn:b", "B")},
            "123456", "SANDBOX", "2025", hub_id="b.hub", letters=letters)
        job["models"], blocking, _ = manifest.build_models(
            audited, "123456", "SANDBOX", "2025", buildings=["BLDA", "BLDB"], letters=letters,
            remove_existing_links=True)
        self.assertEqual(blocking, [])
        for m in manifest.active_models(job["models"]):
            m["status"] = manifest.RELINKED
            m["cloud"] = {"model_guid": m["key"]}
        return job

    def test_renamed_file_clears_block_and_reopens_same_building_peers(self):
        job = self._job()
        blocked = manifest.blocked_models(job)[0]
        renamed = _audit("PN000001_TEMPLATE_BLDA_2025_STRU")
        problem, _ = manifest.retry_blocked(job, blocked, renamed, app_version="2025")
        self.assertIsNone(problem)
        self.assertEqual(manifest.blocked_models(job), [])
        new = job["models"][4]
        self.assertEqual(new["key"], "BLDA/STRU")
        self.assertEqual(new["new_name"], "PN123456_SANDBOX_BLDA_2025_STRU")
        self.assertEqual(new["status"], manifest.PENDING)
        self.assertEqual(new["source_path"], renamed["path"])
        by_key = dict((m["key"], m) for m in job["models"])
        # Same building: links to the new model must be added, so they run again.
        for key in ("BLDA/ARCH", "BLDA/MECH"):
            self.assertEqual(by_key[key]["status"], manifest.UPLOADED)
            self.assertIn("PN123456_SANDBOX_BLDA_2025_STRU", by_key[key]["error"])
        for key in ("BLDB/ARCH", "BLDB/MECH"):
            self.assertEqual(by_key[key]["status"], manifest.RELINKED)
        plan = linkplan.deployment_missing_links(job["models"], {
            "BLDA/ARCH": ["BLDA/MECH"], "BLDA/MECH": ["BLDA/ARCH"],
            "BLDB/ARCH": ["BLDB/MECH"], "BLDB/MECH": ["BLDB/ARCH"]})
        self.assertEqual(plan, {"BLDA/ARCH": ["BLDA/STRU"], "BLDA/MECH": ["BLDA/STRU"],
                                "BLDA/STRU": ["BLDA/ARCH", "BLDA/MECH"]})

    def test_picked_discipline_clears_block(self):
        job = self._job()
        blocked = manifest.blocked_models(job)[0]
        audited = dict(_audit("Structure model"), picked_disc="STRU")
        problem, warnings = manifest.retry_blocked(job, blocked, audited)
        self.assertIsNone(problem)
        self.assertEqual(job["models"][4]["key"], "BLDA/STRU")
        self.assertTrue(any("non-standard" in w for w in warnings))

    def test_still_bad_name_stays_blocked_with_new_path(self):
        job = self._job()
        blocked = manifest.blocked_models(job)[0]
        problem, _ = manifest.retry_blocked(job, blocked, _audit("Still no discipline"))
        self.assertIn("known discipline", problem)
        self.assertEqual(blocked["status"], manifest.BLOCKED)
        self.assertEqual(blocked["old_name"], "Still no discipline")
        self.assertEqual(blocked["error"], problem)
        self.assertEqual(len(job["models"]), 5)
        self.assertTrue(all(m["status"] == manifest.RELINKED
                            for m in manifest.active_models(job["models"])))

    def test_discipline_already_in_building_stays_blocked(self):
        job = self._job()
        blocked = manifest.blocked_models(job)[0]
        problem, _ = manifest.retry_blocked(job, blocked, _audit("PN000001_TEMPLATE_2025_ARCH"))
        self.assertIn("already has a BLDA/ARCH model", problem)
        self.assertEqual(blocked["status"], manifest.BLOCKED)
        problem, _ = manifest.retry_blocked(job, blocked, _audit("PN000001_TEMPLATE_2025_MP"))
        self.assertIn("overlaps MECH", problem)

    def test_newer_revit_stays_blocked(self):
        job = self._job()
        blocked = manifest.blocked_models(job)[0]
        problem, _ = manifest.retry_blocked(
            job, blocked, _audit("PN000001_TEMPLATE_2026_STRU", version="2026"), "2025")
        self.assertIn("Revit 2026", problem)

    def test_letters_are_kept(self):
        job = self._job(letters=True)
        blocked = manifest.blocked_models(job)[0]
        manifest.retry_blocked(job, blocked, _audit("PN000001_TEMPLATE_2025_STRU"))
        self.assertEqual(job["models"][4]["new_name"], "PN123456_SANDBOX_BLDA_2025_S")
        # Older jobs didn't store it: read it from the planned names.
        del job["letters"]
        self.assertTrue(manifest.job_letters(job))

    def test_blocked_job_roundtrip(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "job.json")
            job = self._job()
            manifest.save(job, path)
            loaded = manifest.load(path)
            self.assertEqual(loaded, job)
            self.assertEqual(len(manifest.blocked_models(loaded)), 1)
            self.assertEqual(manifest.missing_folders(loaded), [])
        finally:
            shutil.rmtree(tmp)


class BuildingTests(unittest.TestCase):
    def test_parse_with_known_building(self):
        p = naming.parse("PN123456_SANDBOX_LIBRARY_2025_ARCH.rvt", ["Library", "GYM"])
        self.assertEqual((p.name, p.bldg, p.disc, p.key),
                         ("SANDBOX", "LIBRARY", "ARCH", "LIBRARY/ARCH"))

    def test_unknown_word_stays_in_name(self):
        # Without the job's building list, LIBRARY is just part of the project name.
        p = naming.parse("PN123456_SANDBOX_LIBRARY_2025_ARCH.rvt")
        self.assertEqual((p.name, p.bldg), ("SANDBOX_LIBRARY", ""))
        p = naming.parse("PN123456_SANDBOX_PHASE2_2025_ARCH", ["LIBRARY"])
        self.assertEqual((p.name, p.bldg), ("SANDBOX_PHASE2", ""))

    def test_parse_without_building(self):
        p = naming.parse("PN123456_SANDBOX_2025_ARCH.rvt", ["LIBRARY"])
        self.assertEqual((p.bldg, p.key), ("", "ARCH"))

    def test_hyphenated_building(self):
        p = naming.parse("PN123456_SANDBOX_NORTH-TOWER_2025_MECH", ["NORTH-TOWER"])
        self.assertEqual(p.bldg, "NORTH-TOWER")

    def test_clean_building(self):
        self.assertEqual(naming.clean_building(" North Tower "), "NORTH-TOWER")

    def test_validate_building(self):
        for ok in ("LIBRARY", "GYM", "NORTH-TOWER", "B1"):
            self.assertIsNone(naming.validate_building(ok), ok)
        for bad in ("NORTH_TOWER", "LIB/RARY", "ARCH", "2025", "-X", "A" * 21):
            self.assertIsNotNone(naming.validate_building(bad), bad)

    def test_build_name_with_building(self):
        self.assertEqual(naming.build_name("123456", "SANDBOX", "2025", "ARCH", "north tower"),
                         "PN123456_SANDBOX_NORTH-TOWER_2025_ARCH")
        with self.assertRaises(naming.InvalidNameError):
            naming.build_name("123456", "SANDBOX", "2025", "ARCH", "NORTH_TOWER")

    def test_name_ending_in_building_rejected(self):
        self.assertTrue(naming.validate_parts("123456", "SANDBOX_GYM", "2025", ["GYM"]))
        self.assertFalse(naming.validate_parts("123456", "SANDBOX_GYM", "2025", ["LIBRARY"]))

    def _two_buildings(self):
        # Old names have NO building; models sit in per-building subfolders
        # with identical file names. Only the path tells them apart.
        a = "C:\\src\\BLDA\\PN000001_TEMPLATE_2024_ARCH.rvt"
        b = "C:\\src\\BLDB\\PN000001_TEMPLATE_2024_ARCH.rvt"
        return [
            {"path": a, "version": "2025", "workshared": True, "links": [b], "bldg": "BLDA"},
            {"path": b, "version": "2025", "workshared": True, "links": [a], "bldg": "BLDB"},
        ]

    def test_same_discipline_different_buildings_ok(self):
        models, blocking, _ = manifest.build_models(self._two_buildings(), "123456", "SANDBOX", "2025")
        self.assertEqual(blocking, [])
        self.assertEqual([m["new_name"] for m in models],
                         ["PN123456_SANDBOX_BLDA_2025_ARCH", "PN123456_SANDBOX_BLDB_2025_ARCH"])
        self.assertEqual(models[0]["links"][0]["key"], "BLDB/ARCH")
        self.assertEqual(models[1]["links"][0]["key"], "BLDA/ARCH")

    def test_ambiguous_name_match_returns_none(self):
        models, _, _ = manifest.build_models(self._two_buildings(), "123456", "SANDBOX", "2025")
        # Same old name, no path match: can't tell which building, so don't guess.
        self.assertIsNone(manifest.match_link(models, "D:\\elsewhere\\PN000001_TEMPLATE_2024_ARCH.rvt"))
        # New names carry the building, so they're unambiguous.
        self.assertEqual(manifest.match_link(models, "PN123456_SANDBOX_BLDB_2025_ARCH.rvt")["bldg"], "BLDB")

    def _one_set_two_buildings(self):
        # One folder of models, each deployed to both buildings (the building
        # picker can tick the same model for several buildings).
        arch = "C:\\src\\PN000001_TEMPLATE_2024_ARCH.rvt"
        mech = "C:\\src\\PN000001_TEMPLATE_2024_MECH.rvt"
        out = []
        for bldg in ("LIBRARY", "GYM"):
            out.append({"path": arch, "version": "2025", "workshared": True, "links": [mech],
                        "bldg": bldg})
            out.append({"path": mech, "version": "2025", "workshared": True, "links": [arch],
                        "bldg": bldg})
        return out

    def test_same_model_in_two_buildings(self):
        models, blocking, _ = manifest.build_models(self._one_set_two_buildings(),
                                                    "123456", "SANDBOX", "2025")
        self.assertEqual(blocking, [])
        self.assertEqual([m["key"] for m in models],
                         ["LIBRARY/ARCH", "LIBRARY/MECH", "GYM/ARCH", "GYM/MECH"])
        # Each copy links the model in its own building.
        self.assertEqual([m["links"][0]["key"] for m in models],
                         ["LIBRARY/MECH", "LIBRARY/ARCH", "GYM/MECH", "GYM/ARCH"])

    def test_shared_path_without_host_is_no_match(self):
        models, _, _ = manifest.build_models(self._one_set_two_buildings(),
                                             "123456", "SANDBOX", "2025")
        self.assertIsNone(manifest.match_link(models, "C:\\src\\PN000001_TEMPLATE_2024_MECH.rvt"))
        gym_arch = models[2]
        self.assertEqual(manifest.match_link(models, "D:\\x\\PN000001_TEMPLATE_2024_MECH.rvt",
                                             host=gym_arch)["key"], "GYM/MECH")

    def test_duplicate_within_building_blocks(self):
        audited = self._two_buildings()
        audited[1]["bldg"] = "BLDA"
        _, blocking, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025")
        self.assertTrue(any("More than one BLDA/ARCH" in b for b in blocking))

    def test_building_read_from_old_name_when_not_assigned(self):
        audited = [_audit("PN000001_TEMPLATE_LIBRARY_2024_ARCH")]
        models, _, _ = manifest.build_models(audited, "123456", "SANDBOX", "2025",
                                             buildings=["LIBRARY"])
        self.assertEqual(models[0]["new_name"], "PN123456_SANDBOX_LIBRARY_2025_ARCH")
        self.assertEqual(models[0]["old_bldg"], "LIBRARY")

    def test_folders(self):
        job = manifest.new_job("C:\\src", {"BLDA": manifest.folder_entry("p", "urn:a", "A")},
                               "123456", "SANDBOX", "2025")
        job["models"], _, _ = manifest.build_models(self._two_buildings(), "123456", "SANDBOX", "2025")
        self.assertEqual(manifest.missing_folders(job), ["BLDB"])
        self.assertEqual(manifest.folder_for(job, job["models"][0])["folder_urn"], "urn:a")
        with self.assertRaises(KeyError):
            manifest.folder_for(job, job["models"][1])

    def test_v1_job_migrates(self):
        import json
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "job.json")
            v1 = {"version": 1, "project_id": "p", "folder_urn": "urn:x", "folder_label": "L",
                  "models": [{"key": "ARCH", "status": "pending"}]}
            with open(path, "w") as f:
                json.dump(v1, f)
            job = manifest.load(path)
            self.assertEqual(job["folders"][""]["folder_urn"], "urn:x")
            self.assertEqual(job["models"][0]["disc"], "ARCH")
            self.assertNotIn("link_mode", job)
        finally:
            shutil.rmtree(tmp)


class OutsideLinkTests(unittest.TestCase):
    def setUp(self):
        self.audited = [
            {"path": r"C:\Jobs\A\PN123456_SANDBOX_2024_ARCH.rvt", "links": [
                r"C:\Jobs\A\PN123456_SANDBOX_2024_MECH.rvt",          # in the folder
                r"D:\Consultants\PN123456_SANDBOX_2024_ELECT.rvt",    # outside, exists
                r"D:\Gone\PN123456_SANDBOX_2024_PLUMB.rvt",           # outside, missing
                r"\\old\share\PN123456_SANDBOX_2024_MECH.rvt",        # stale path to our MECH
                r"\\old\share\PN123456_SANDBOX_2023_MECH_Central.rvt",  # stale, other year/suffix
                "Autodesk Docs://P/PN123456_SANDBOX_2025_INT.rvt",    # cloud
            ]},
            {"path": r"C:\Jobs\A\PN123456_SANDBOX_2024_MECH.rvt", "links": [
                r"d:\consultants\PN123456_SANDBOX_2024_ELECT.rvt",    # same link, other case
            ]},
        ]
        self.exists = lambda p: "Gone" not in p

    def test_found_and_missing(self):
        found, missing = manifest.outside_links(self.audited, exists=self.exists)
        self.assertEqual(found, [r"D:\Consultants\PN123456_SANDBOX_2024_ELECT.rvt"])
        self.assertEqual(missing, [r"D:\Gone\PN123456_SANDBOX_2024_PLUMB.rvt"])

    def test_added_model_is_no_longer_outside(self):
        self.audited.append({"path": r"D:\Consultants\PN123456_SANDBOX_2024_ELECT.rvt", "links": []})
        found, _ = manifest.outside_links(self.audited, exists=self.exists)
        self.assertEqual(found, [])

    def test_unticked_models_are_not_offered(self):
        # MECH was in the folder but unticked: drop it from the audit, pass it as skip.
        audited = [self.audited[0]]
        found, _ = manifest.outside_links(audited, exists=self.exists,
                                          skip=[r"C:\Jobs\A\PN123456_SANDBOX_2024_MECH.rvt"])
        self.assertEqual(found, [r"D:\Consultants\PN123456_SANDBOX_2024_ELECT.rvt"])

    def test_other_building_same_discipline_is_offered(self):
        audited = [{"path": r"C:\Jobs\B\LIB\PN123456_SANDBOX_LIB_2024_ARCH.rvt",
                    "links": [r"E:\Gym\PN123456_SANDBOX_GYM_2024_ARCH.rvt"]}]
        found, _ = manifest.outside_links(audited, exists=lambda p: True)
        self.assertEqual(found, [r"E:\Gym\PN123456_SANDBOX_GYM_2024_ARCH.rvt"])

    def test_combined_mp_identity_does_not_offer_mech_or_plum_as_outside(self):
        audited = [{"path": r"C:\Jobs\PN123456_SANDBOX_2024_MP.rvt",
                    "links": [r"D:\Gone\PN123456_SANDBOX_2024_MECH.rvt",
                              r"D:\Gone\PN123456_SANDBOX_2024_PLUM.rvt"]}]
        found, missing = manifest.outside_links(audited, exists=lambda p: True)
        self.assertEqual(found, [])
        self.assertEqual(missing, [])


class LinkPlanTests(unittest.TestCase):
    def setUp(self):
        self.models = [
            {"id": "a", "label": "PN1_X_2025_ARCH", "path": r"C:\J\PN1_X_2025_ARCH.rvt",
             "cloud": {"model_guid": "AAA"}},
            {"id": "m", "label": "PN1_X_2025_MECH", "path": r"C:\J\PN1_X_2025_MECH.rvt",
             "cloud": {"model_guid": "MMM"}},
            {"id": "e", "label": "PN1_X_2025_ELECT", "path": r"C:\J\sub\PN1_X_2025_ELECT.rvt"},
        ]

    def test_every_other_model(self):
        plan = linkplan.missing_links(self.models, {})
        self.assertEqual(plan, {"a": ["m", "e"], "m": ["a", "e"], "e": ["a", "m"]})

    def test_acc_folder_entries_become_cloud_link_models(self):
        models = linkplan.models_from_acc_folder([
            {"name": "PN1_X_2025_ARCH.rvt", "folder": "Building A",
             "project_guid": "Project", "model_guid": "ARCH", "region": "EMEA"},
            {"name": "Consultant Model.rvt", "project_guid": "Project",
             "model_guid": "MECH", "region": "US"},
        ])
        self.assertEqual(models, [
            {"id": "arch", "label": "Building A/PN1_X_2025_ARCH.rvt",
             "cloud": {"region": "EMEA", "project_guid": "Project", "model_guid": "ARCH"},
             "disc": "ARCH"},
            {"id": "mech", "label": "Consultant Model.rvt",
             "cloud": {"region": "US", "project_guid": "Project", "model_guid": "MECH"},
             "disc": None},
        ])

    def test_existing_links_skipped_and_full_hosts_left_out(self):
        plan = linkplan.missing_links(self.models, {"a": {"m", "e"}, "m": {"a"}})
        self.assertEqual(plan, {"m": ["e"], "e": ["a", "m"]})

    def test_deployment_links_only_missing_models_in_same_building(self):
        models = [
            {"key": "A/ARCH", "bldg": "A", "links": [{"key": "A/MECH"}]},
            {"key": "A/MECH", "bldg": "A", "links": [{"key": "A/ARCH"}]},
            {"key": "B/ARCH", "bldg": "B", "links": []},
            {"key": "B/MECH", "bldg": "B", "links": []},
        ]
        self.assertEqual(linkplan.deployment_missing_links(models),
                         {"B/ARCH": ["B/MECH"], "B/MECH": ["B/ARCH"]})

    def test_rebuild_mode_ignores_source_links_and_plans_every_same_building_link(self):
        models = [
            {"key": "A/ARCH", "bldg": "A", "links": [{"key": "A/MECH"}]},
            {"key": "A/MECH", "bldg": "A", "links": [{"key": "A/ARCH"}]},
            {"key": "B/ARCH", "bldg": "B", "links": []},
        ]
        self.assertEqual(linkplan.deployment_missing_links(models, {}),
                         {"A/ARCH": ["A/MECH"], "A/MECH": ["A/ARCH"]})

    def test_deployment_plan_accepts_links_discovered_in_cloud_model(self):
        models = [
            {"key": "ARCH", "bldg": "", "links": []},
            {"key": "MECH", "bldg": "", "links": []},
        ]
        self.assertEqual(linkplan.deployment_missing_links(models, {"ARCH": ["MECH"]}),
                         {"MECH": ["ARCH"]})

    def test_deployment_link_worksets_follow_included_same_building_models(self):
        models = [
            {"key": "A/ARCH", "bldg": "A", "disc": "ARCH"},
            {"key": "A/MP", "bldg": "A", "disc": "MP"},
            {"key": "A/GEN", "bldg": "A", "disc": "GEN"},
            {"key": "B/MECH", "bldg": "B", "disc": "MECH"},
        ]
        self.assertEqual(linkplan.deployment_link_worksets(models, models[0]),
                         ["Link_General", "Link_Mechanical"])

    def test_link_workset_name_recognizes_legacy_prefixes(self):
        self.assertTrue(linkplan.is_link_workset_name("Link-Electrical"))
        self.assertTrue(linkplan.is_link_workset_name("link Legacy"))
        self.assertFalse(linkplan.is_link_workset_name("Shared Levels and Grids"))
        self.assertFalse(linkplan.is_link_workset_name("Consultant Links"))

    def test_match_by_path_then_unique_name(self):
        self.assertEqual(linkplan.match_model(self.models, r"c:\j\PN1_X_2025_MECH.rvt"), "m")
        self.assertEqual(linkplan.match_model(self.models, r"\\old\share\PN1_X_2025_ELECT.rvt"), "e")
        self.assertIsNone(linkplan.match_model(self.models, r"C:\J\Other.rvt"))

    def test_same_file_name_twice_is_no_match(self):
        self.models.append({"id": "e2", "label": "PN1_X_2025_ELECT",
                            "path": r"C:\J\other\PN1_X_2025_ELECT.rvt"})
        self.assertIsNone(linkplan.match_model(self.models, r"\\old\share\PN1_X_2025_ELECT.rvt"))

    def test_match_guid(self):
        self.assertEqual(linkplan.match_guid(self.models, "mmm"), "m")
        self.assertIsNone(linkplan.match_guid(self.models, "zzz"))

    def test_preview_rows(self):
        rows = linkplan.preview_rows(self.models, {"e": ["a"]}, {"e": ["m"]})
        self.assertEqual(rows[2], ["PN1_X_2025_ELECT", "PN1_X_2025_ARCH", "PN1_X_2025_MECH"])
        self.assertEqual(rows[0], ["PN1_X_2025_ARCH", "-", "-"])


class DisciplineTests(unittest.TestCase):
    def test_discipline_in_free_form_names(self):
        self.assertEqual(naming.discipline_in(r"C:\T\Firm Mechanical Template 2025.rte"), "MECH")
        self.assertEqual(naming.discipline_in("ARCH-Template_v3.rte"), "ARCH")
        self.assertEqual(naming.discipline_in("Fire Protection.rte"), "FIRE")
        self.assertEqual(naming.discipline_in("Struc.rvt"), "STRU")
        self.assertIsNone(naming.discipline_in("Default.rte"))

    def test_link_workset_names(self):
        self.assertEqual(linkplan.link_workset("STRU"), "Link_Structural")
        self.assertEqual(linkplan.link_workset("MP"), "Link_Mechanical")
        self.assertEqual(linkplan.link_workset("GEN"), "Link_General")


class ApsTests(unittest.TestCase):
    GUID = "2fd5a1b2-1111-2222-3333-444455556666"

    def test_parse_acc_url(self):
        url = ("https://acc.autodesk.com/docs/files/projects/" + self.GUID +
               "?folderUrn=urn%3Aadsk.wipprod%3Afs.folder%3Aco.AbC-123_x&viewModel=detail&moduleId=folders")
        self.assertEqual(aps.parse_acc_url(url),
                         (self.GUID, "urn:adsk.wipprod:fs.folder:co.AbC-123_x"))

    def test_parse_acc_url_emea_and_b_prefix(self):
        url = ("https://acc.autodesk.com/docs/files/projects/b." + self.GUID +
               "?folderUrn=urn:adsk.wipemea:fs.folder:co.Zz9")
        self.assertEqual(aps.parse_acc_url(url)[1], "urn:adsk.wipemea:fs.folder:co.Zz9")

    def test_parse_acc_url_rejects_junk(self):
        with self.assertRaises(aps.ApsError):
            aps.parse_acc_url("https://example.com/nothing")

    def test_ids(self):
        self.assertEqual(aps.with_b(self.GUID), "b." + self.GUID)
        self.assertEqual(aps.without_b("b." + self.GUID), self.GUID)
        self.assertEqual(aps.clean_project_id("https://acc.autodesk.com/x/projects/" + self.GUID), self.GUID)

    def test_split_path_and_find_child(self):
        self.assertEqual(aps.split_path("Project Files\\01 WIP/ Revit /"),
                         ["Project Files", "01 WIP", "Revit"])
        items = [{"id": "a", "attributes": {"displayName": "Project Files"}},
                 {"id": "b", "attributes": {"name": "Plans"}}]
        self.assertEqual(aps.find_child(items, "project files")["id"], "a")
        self.assertEqual(aps.find_child(items, "Plans")["id"], "b")
        self.assertIsNone(aps.find_child(items, "Missing"))


if __name__ == "__main__":
    unittest.main()


class UpgradeTests(unittest.TestCase):
    def test_new_file_name(self):
        n = upgrade.new_file_name
        self.assertEqual(n("Firm Mechanical 2025.rte", "2026", "2025"), "Firm Mechanical 2026.rte")
        self.assertEqual(n("PN123456_X_2024_ARCH.rvt", "2026", "2024"), "PN123456_X_2026_ARCH.rvt")
        self.assertEqual(n("Valve 2024.rfa", "2026", "2024"), "Valve 2026.rfa")
        self.assertEqual(n("Door 2024.rft", "2026", "2024"), "Door 2026.rft")
        self.assertEqual(n("Default.rte", "2026", "2024"), "Default.rte")
        # version unknown or not in the name: the last older year is replaced
        self.assertEqual(n("Std 2019 issue R2023.rte", "2026"), "Std 2019 issue R2026.rte")
        self.assertEqual(n("Arch_2023.rte", "2026", "2024"), "Arch_2026.rte")
        # newer or longer numbers are left alone
        self.assertEqual(n("Arch 2027.rte", "2026"), "Arch 2027.rte")
        self.assertEqual(n("Job 120245.rvt", "2026"), "Job 120245.rvt")

    def test_plan(self):
        files = [r"C:\T\Arch 2024.rte", r"C:\T\Sub\Mech 2024.rvt",
                 r"C:\T\Families\Valve 2024.rfa", r"C:\T\Family Templates\Door 2024.rft",
                 r"C:\T\New 2026.rte",
                 r"C:\T\Future.rte", r"C:\T\Bad.rte", r"C:\T\Has.rte"]
        infos = {files[0]: {"version": "2024"},
                 files[1]: {"version": "2024", "workshared": True},
                 files[2]: {"version": "2024"}, files[3]: {"version": "2024"},
                 files[4]: {"version": "2026"}, files[5]: {"version": "2027"},
                 files[6]: {"error": "corrupt"}, files[7]: {"version": "2023"}}
        items = upgrade.plan(files, r"C:\T", r"C:\Out", "2026", infos,
                             exists=lambda p: p.endswith("Has.rte"))
        acts = [(i["action"], i["path"]) for i in items]
        self.assertEqual(acts[0], ("upgrade", r"C:\Out\Arch 2026.rte"))
        self.assertEqual(acts[1], ("upgrade", os.path.join(r"C:\Out", "Sub", "Mech 2026.rvt")))
        self.assertIn("central", items[1]["note"])
        self.assertEqual(acts[2], ("upgrade", os.path.join(r"C:\Out", "Families",
                                                           "Valve 2026.rfa")))
        self.assertEqual(acts[3], ("upgrade", os.path.join(r"C:\Out", "Family Templates",
                                                           "Door 2026.rft")))
        self.assertEqual([a for a, _ in acts[4:]], ["skip"] * 4)

    def test_plan_never_replaces_original_or_duplicates(self):
        files = [r"C:\T\Plain.rte", r"C:\T\A 2024.rte", r"C:\T\A 2025.rte"]
        infos = {f: {"version": "2024"} for f in files}
        infos[files[2]] = {"version": "2025"}
        items = upgrade.plan(files, r"C:\T", r"C:\T", "2026", infos, exists=lambda p: False)
        self.assertEqual([i["action"] for i in items], ["skip", "upgrade", "skip"])

    def test_plan_preserves_subfolder_structure_relative_to_src_root(self):
        source = r"C:\T\_MBI\Annotations\Arrow 2024.rfa"
        items = upgrade.plan([source], r"C:\T", r"C:\Out", "2026",
                             {source: {"version": "2024"}}, exists=lambda p: False,
                             preserve_subfolders=False)
        self.assertEqual(items[0]["path"], r"C:\Out\_MBI\Annotations\Arrow 2026.rfa")

    def test_plan_preserves_batch_path_from_separate_structure_root(self):
        source_root = r"C:\T\_MBI\Annotations\Architectural"
        source = os.path.join(source_root, "Door 2024.rfa")
        items = upgrade.plan([source], source_root, r"C:\Out", "2026",
                             {source: {"version": "2024"}}, exists=lambda p: False,
                             structure_root=r"C:\T")
        self.assertEqual(items[0]["path"], os.path.join(
            r"C:\Out", "_MBI", "Annotations", "Architectural", "Door 2026.rfa"))

    def test_output_folders_includes_batch_path_and_empty_descendants(self):
        source_root = tempfile.mkdtemp()
        out_root = tempfile.mkdtemp()
        try:
            batch = os.path.join(source_root, "_MBI", "Annotations", "Architectural")
            empty = os.path.join(batch, "Empty", "Nested")
            os.makedirs(empty)
            folders = upgrade.create_output_folders(batch, source_root, out_root, subfolders=True)
            expected = [
                os.path.join(out_root, "_MBI", "Annotations", "Architectural"),
                os.path.join(out_root, "_MBI", "Annotations", "Architectural", "Empty"),
                os.path.join(out_root, "_MBI", "Annotations", "Architectural", "Empty",
                             "Nested")]
            self.assertEqual(folders, expected)
            self.assertTrue(all(os.path.isdir(folder) for folder in expected))
        finally:
            shutil.rmtree(source_root)
            shutil.rmtree(out_root)

    def test_structure_root_must_contain_batch_folder(self):
        self.assertFalse(upgrade.is_within(r"C:\T\_MBI", r"C:\Other"))

    def test_find_files(self):
        d = tempfile.mkdtemp()
        try:
            for rel in ("a.rte", "a.0001.rte", "m.rvt", "x.rfa", "d.rft", "d.0001.rft",
                        os.path.join("s", "deep", "b.rte"),
                        os.path.join("_MBI", "Annotations", "c.rfa"),
                        os.path.join(".hidden", "hidden.rfa"),
                        os.path.join("Backup", "d.rte")):
                path = os.path.join(d, rel)
                if not os.path.isdir(os.path.dirname(path)):
                    os.makedirs(os.path.dirname(path))
                open(path, "w").close()
            names = [os.path.basename(p) for p in upgrade.find_files(d)]
            self.assertEqual(sorted(names), ["a.rte", "b.rte", "c.rfa", "d.rft",
                                             "m.rvt", "x.rfa"])
            self.assertEqual([os.path.basename(p) for p in upgrade.find_files(d, (".rte",), False)],
                             ["a.rte"])
        finally:
            shutil.rmtree(d)
