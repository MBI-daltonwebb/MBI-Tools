"""Tests for Model Setup's linked-model workset planning."""
import os
import sys
import unittest

_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))
sys.path.insert(0, os.path.join(_root, "FirmToolsBeta.extension", "lib"))

from modelsetup import worksetplan  # noqa: E402


class WorksetPlanTests(unittest.TestCase):
    def test_assigns_workset_from_firm_model_name(self):
        assignments, unknown, same = worksetplan.plan_instances([
            {"id": 1, "label": "PN123456_Project_2025_A.rvt"},
            {"id": 2, "label": "PN123456_Project_2025_MP.rvt"},
            {"id": 3, "label": "PN123456_Project_2025_ET.rvt"},
        ], "MECH")
        self.assertEqual(
            [(a["disc"], a["workset"]) for a in assignments],
            [("ARCH", "Link_Architecture"), ("MP", "Link_Mechanical"), ("ET", "LINK_ET")])
        self.assertEqual(unknown, [])
        self.assertEqual(same, [])

    def test_unrecognized_link_is_reported_not_guessed(self):
        link = {"id": 7, "label": "Consultant Model.rvt"}
        assignments, unknown, same = worksetplan.plan_instances([link], "ARCH")
        self.assertEqual(assignments, [])
        self.assertEqual(unknown, [link])
        self.assertEqual(same, [])

    def test_struc_alias_and_host_workset_exclusion(self):
        assignments, unknown, same = worksetplan.plan_instances([
            {"id": 1, "label": "PN123456_Project_2025_STRUC.rvt"},
            {"id": 2, "label": "PN123456_Project_2025_ARCH.rvt"},
        ], "STRU")
        self.assertEqual([(a["disc"], a["workset"]) for a in assignments],
                         [("ARCH", "Link_Architecture")])
        self.assertEqual([link["id"] for link in same], [1])
        self.assertEqual(unknown, [])
        self.assertEqual(worksetplan.preferred_worksets("STRU"), [
            "Link_Architecture", "Link_Electrical", "Link_Fire", "Link_General",
            "Link_Interiors", "Link_Mechanical", "Link_Plumbing", "Link_Telecom"])

    def test_general_name_is_recognized_as_gen(self):
        for title in ("PN123456_Project_2025_G.rvt", "General Model_G.rvt",
                      "MBI Project Template-2023-G"):
            host_disc = worksetplan.host_discipline(title)
            self.assertEqual(host_disc, "GEN")
        host_disc = worksetplan.host_discipline("General Model_G.rvt")
        assignments, unknown, same = worksetplan.plan_instances([
            {"id": 1, "label": "PN123456_Project_2025_G.rvt"},
            {"id": 2, "label": "PN123456_Project_2025_ARCH.rvt"},
        ], host_disc)
        self.assertEqual([(a["disc"], a["workset"]) for a in assignments],
                         [("ARCH", "Link_Architecture")])
        self.assertEqual(worksetplan.plan_instances([
            {"id": 3, "label": "PN123456_Project_2025_GEN.rvt"},
        ], "ARCH")[0][0]["workset"], "Link_General")
        self.assertEqual([link["id"] for link in same], [1])
        self.assertEqual(unknown, [])

    def test_combined_host_omits_each_component_workset(self):
        names = worksetplan.preferred_worksets("MP")
        self.assertNotIn("Link_Mechanical", names)
        self.assertNotIn("Link_Plumbing", names)
        self.assertIn("Link_General", names)
        self.assertEqual(len(names), 7)

    def test_struc_alias_is_read_from_old_free_form_model_name(self):
        assignments, unknown, same = worksetplan.plan_instances([
            {"id": 9, "label": "Struc.rvt"},
        ], "ARCH")
        self.assertEqual(assignments[0]["disc"], "STRU")
        self.assertEqual(assignments[0]["workset"], "Link_Structural")
        self.assertEqual((unknown, same), ([], []))


if __name__ == "__main__":
    unittest.main()
