# -*- coding: utf-8 -*-
"""Tests for importing model shared parameters into editor data."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "FirmToolsBeta.extension", "lib"))

from modelsetup import spfile, spmerge, spwrite  # noqa: E402

G1 = u"aaaaaaaa-0000-0000-0000-111111111111"
G2 = u"bbbbbbbb-0000-0000-0000-222222222222"
G3 = u"cccccccc-0000-0000-0000-333333333333"


class SpMergeTests(unittest.TestCase):

    def test_imports_new_guids_without_changing_original_data(self):
        data = {
            u"groups": {u"3": u"Existing"},
            u"params": [{u"guid": G1, u"name": u"Existing", u"datatype": u"TEXT",
                         u"group": u"Existing"}],
            u"meta": {u"header": [u"VERSION"], u"values": [u"2"]},
        }
        merged, added, existing, skipped = spmerge.merge_model_params(data, [{
            u"guid": G2, u"name": u"Recovered", u"datatype": u"TEXT",
        }])

        self.assertEqual(len(added), 1)
        self.assertEqual(existing, [])
        self.assertEqual(skipped, [])
        self.assertEqual(merged[u"params"][-1][u"guid"], G2)
        self.assertEqual(merged[u"params"][-1][u"group"], spmerge.MODEL_GROUP)
        self.assertEqual(merged[u"groups"][u"4"], spmerge.MODEL_GROUP)
        self.assertEqual(data[u"params"], [{u"guid": G1, u"name": u"Existing",
                                            u"datatype": u"TEXT",
                                            u"group": u"Existing"}])
        self.assertEqual(merged[u"meta"], data[u"meta"])
        saved = spfile.parse(spwrite.serialize(merged))
        recovered = saved[u"params"][-1]
        self.assertEqual(recovered[u"guid"], G2)
        self.assertEqual(recovered[u"name"], u"Recovered")
        self.assertEqual(recovered[u"datatype"], u"TEXT")
        self.assertEqual(recovered[u"group"], spmerge.MODEL_GROUP)

    def test_converts_supported_revit_spec_ids_to_file_datatypes(self):
        types = [
            u"autodesk.spec:spec.string-2.0.0",
            u"autodesk.spec:spec.bool-1.0.0",
            u"autodesk.spec.aec:area-2.0.0",
            u"autodesk.spec.aec:length-2.0.1",
            u"autodesk.spec.measurable:currency-2.0.0",
        ]
        source = [{
            u"guid": u"00000000-0000-0000-0000-{0:012d}".format(i),
            u"name": u"Imported {0}".format(i),
            u"datatype": datatype,
        } for i, datatype in enumerate(types, 1)]
        merged, added, _, skipped = spmerge.merge_model_params(
            {u"groups": {}, u"params": []}, source)

        self.assertEqual(skipped, [])
        self.assertEqual([p[u"datatype"] for p in added],
                         [u"TEXT", u"YESNO", u"AREA", u"LENGTH", u"CURRENCY"])
        saved = spfile.parse(spwrite.serialize(merged))
        self.assertEqual([p[u"datatype"] for p in saved[u"params"]],
                         [u"TEXT", u"YESNO", u"AREA", u"LENGTH", u"CURRENCY"])

    def test_skips_unknown_spec_ids_instead_of_writing_them(self):
        _, added, _, skipped = spmerge.merge_model_params(
            {u"groups": {}, u"params": []},
            [{u"guid": G1, u"name": u"Unknown",
              u"datatype": u"autodesk.spec.unknown:unknown-1.0.0"}])
        self.assertEqual(added, [])
        self.assertIn(u"unsupported shared parameter file data type", skipped[0][1])

    def test_converts_integer_and_mep_spec_ids_to_older_file_names(self):
        # The types Revit 2025 reported for PN123456_Cobie-testing_2025_A (2026-12-10).
        types = [
            (u"autodesk.spec:spec.int64-2.0.0", u"INTEGER"),
            (u"autodesk.spec:spec.double-2.0.0", u"NUMBER"),
            (u"autodesk.spec.aec.piping:pipeSize-2.0.0", u"PIPE_SIZE"),
            (u"autodesk.spec.aec.electrical:potential-2.0.0", u"ELECTRICAL_POTENTIAL"),
            (u"autodesk.spec.aec:numberOfPoles-2.0.0", u"NOOFPOLES"),
            (u"autodesk.spec.aec.electrical:frequency-2.0.0", u"ELECTRICAL_FREQUENCY"),
            (u"autodesk.spec.aec.electrical:power-2.0.0", u"ELECTRICAL_POWER"),
            (u"autodesk.spec.aec.electrical:current-2.0.0", u"ELECTRICAL_CURRENT"),
            (u"autodesk.spec.aec.electrical:loadClassification-1.0.0", u"LOADCLASSIFICATION"),
            (u"autodesk.spec.aec.electrical:apparentPower-2.0.0", u"ELECTRICAL_APPARENT_POWER"),
            (u"autodesk.spec.aec.hvac:factor-2.0.0", u"HVAC_FACTOR"),
            (u"autodesk.spec.aec.hvac:airFlow-2.0.0", u"HVAC_AIR_FLOW"),
        ]
        source = [{u"guid": u"00000000-0000-0000-0000-{0:012d}".format(i),
                   u"name": u"P{0}".format(i), u"datatype": spec}
                  for i, (spec, _) in enumerate(types, 1)]
        merged, added, _, skipped = spmerge.merge_model_params(
            {u"groups": {}, u"params": []}, source)
        self.assertEqual(skipped, [])
        self.assertEqual([p[u"datatype"] for p in added], [tok for _, tok in types])
        saved = spfile.parse(spwrite.serialize(merged))
        self.assertEqual([p[u"datatype"] for p in saved[u"params"]], [tok for _, tok in types])

    def test_unverified_discipline_name_is_skipped_unless_the_file_uses_it(self):
        source = [{u"guid": G2, u"name": u"Made up",
                   u"datatype": u"autodesk.spec.aec.hvac:madeUpThing-2.0.0"}]
        _, added, _, skipped = spmerge.merge_model_params(
            {u"groups": {}, u"params": []}, source)
        self.assertEqual(added, [])
        self.assertEqual(len(skipped), 1)
        data = {u"groups": {u"1": u"G"},
                u"params": [{u"guid": G1, u"name": u"Has it", u"datatype": u"HVAC_MADE_UP_THING",
                             u"group": u"G"}]}
        _, added, _, skipped = spmerge.merge_model_params(data, source)
        self.assertEqual([p[u"datatype"] for p in added], [u"HVAC_MADE_UP_THING"])

    def test_existing_guid_is_not_overwritten_and_reimport_is_idempotent(self):
        data = {
            u"groups": {u"1": spmerge.MODEL_GROUP},
            u"params": [{u"guid": G1, u"name": u"Original", u"datatype": u"TEXT",
                         u"group": spmerge.MODEL_GROUP}],
        }
        source = [{u"guid": G1, u"name": u"Changed", u"datatype": u"NUMBER"},
                  {u"guid": G2, u"name": u"New", u"datatype": u"TEXT"}]

        merged, added, existing, skipped = spmerge.merge_model_params(data, source)
        repeated, added_again, existing_again, skipped_again = \
            spmerge.merge_model_params(merged, source)

        self.assertEqual([p[u"name"] for p in added], [u"New"])
        self.assertEqual(existing, [u"Changed"])
        self.assertEqual([p[u"name"] for p in added_again], [])
        self.assertEqual(set(existing_again), set([u"Changed", u"New"]))
        self.assertEqual(skipped + skipped_again, [])
        self.assertEqual(len(repeated[u"params"]), 2)
        self.assertEqual(repeated[u"params"][0][u"name"], u"Original")

    def test_skips_incomplete_and_family_type_definitions(self):
        _, added, _, skipped = spmerge.merge_model_params(
            {u"groups": {}, u"params": []},
            [{u"guid": G1, u"name": u"No Type"},
             {u"guid": G2, u"name": u"Family", u"datatype": u"FAMILYTYPE"},
             {u"guid": G3, u"name": u"Okay", u"datatype": u"TEXT"}])

        self.assertEqual([p[u"name"] for p in added], [u"Okay"])
        self.assertEqual(len(skipped), 2)
        self.assertIn(u"data type", skipped[0][1])
        self.assertIn(u"Family Type", skipped[1][1])


if __name__ == "__main__":
    unittest.main()
