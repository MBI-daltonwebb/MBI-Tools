# -*- coding: utf-8 -*-
"""Tests for Model Audit's pure-Python modules (no Revit needed).

Run from the Firm scripts folder:  python -m unittest discover tests
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FirmToolsBeta.extension", "lib"))

from modelaudit import csvio, dashboard, formafolder, inventories, sources  # noqa: E402


def write(path, text=u""):
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(text)


class CsvTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_round_trip(self):
        path = os.path.join(self.tmp, "a.csv")
        rows = [[u'Say "hi"', u"a,b", u"line1\nline2", 3, None, u"Größe 3/32\""]]
        csvio.write_csv(path, ["A", "B", "C", "D", "E", "F"], rows)
        back = csvio.read_dicts(path)
        self.assertEqual(back, [{"A": u'Say "hi"', "B": u"a,b", "C": u"line1\nline2",
                                 "D": u"3", "E": u"", "F": u"Größe 3/32\""}])

    def test_reads_dynamo_style_file(self):
        # BOM, \n line endings, short rows.
        path = os.path.join(self.tmp, "b.csv")
        with io.open(path, "w", encoding="utf-8-sig", newline="") as f:
            f.write(u"X,Y\n1,2\n3\n\n")
        self.assertEqual(csvio.read_dicts(path), [{"X": u"1", "Y": u"2"}, {"X": u"3", "Y": u""}])

    def test_reads_bom_on_every_row(self):
        # IronPython's utf-8-sig wrote a BOM per write() call before 2026-12-09.
        path = os.path.join(self.tmp, "c.csv")
        with io.open(path, "w", encoding="utf-8", newline="") as f:
            f.write(u"\ufeffX,Y\r\n\ufeffa,1\r\n\ufeffb,2\r\n")
        self.assertEqual(csvio.read_dicts(path), [{"X": u"a", "Y": u"1"}, {"X": u"b", "Y": u"2"}])

    def test_writes_one_bom(self):
        path = os.path.join(self.tmp, "d.csv")
        csvio.write_csv(path, ["X"], [["a"], ["b"]])
        with io.open(path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read().count(u"\ufeff"), 1)

    def test_to_text(self):
        self.assertEqual(csvio.to_text(None), u"")
        self.assertEqual(csvio.to_text(True), u"True")
        self.assertEqual(csvio.to_text(b"abc"), u"abc")


class SourcesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for rel in ["A.rvt", "A.0001.rvt", "T.rte", "notes.txt", "sub/B.rvt",
                    "A_backup/A.0002.rvt", "A_backup/X.rvt", "Revit_temp/Y.rvt"]:
            write(os.path.join(self.tmp, rel))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def names(self, paths):
        return [os.path.relpath(p, self.tmp).replace("\\", "/") for p in paths]

    def test_top_folder_skips_backups(self):
        self.assertEqual(self.names(sources.collect_files(self.tmp)), ["A.rvt", "T.rte"])

    def test_recurse_skips_backup_folders(self):
        self.assertEqual(self.names(sources.collect_files(self.tmp, recurse=True)),
                         ["A.rvt", "sub/B.rvt", "T.rte"])

    def test_extension_switches(self):
        self.assertEqual(self.names(sources.collect_files(self.tmp, include_rvt=False)), ["T.rte"])
        self.assertEqual(sources.collect_files(self.tmp, False, False), [])

    def test_truthy_fixes_dynamo_strings(self):
        for v in ("false", "False", "no", "0", "", None, False):
            self.assertFalse(sources.truthy(v))
        for v in ("true", "yes", "1", True):
            self.assertTrue(sources.truthy(v))

    def test_targets_from_job(self):
        job = {"region": "US", "models": [
            {"new_name": "PN1_X_2025_MECH", "cloud": {"project_guid": "p", "model_guid": "m1"}},
            {"new_name": "PN1_X_2025_ARCH", "cloud": {"project_guid": "p", "model_guid": "m2",
                                                      "region": "EMEA"}},
            {"new_name": "PN1_X_2025_PLUM", "cloud": None},
        ]}
        t = sources.targets_from_job(job)
        self.assertEqual([x["label"] for x in t], ["PN1_X_2025_ARCH", "PN1_X_2025_MECH"])
        self.assertEqual(t[0]["cloud"]["region"], "EMEA")
        self.assertEqual(t[1]["cloud"]["region"], "US")

    def test_dedupe(self):
        a = sources.cloud_target("A", "p", "ABC", "US")
        b = sources.cloud_target("A copy", "p", "abc", "US")
        c = sources.local_target(os.path.join(self.tmp, "A.rvt"))
        self.assertEqual(sources.dedupe([a, b, c, c]), [a, c])


class FormaFolderTests(unittest.TestCase):
    def test_parse_contents(self):
        page = {
            "data": [
                {"type": "folders", "id": "urn:f1", "attributes": {"displayName": "Links"}},
                {"type": "items", "id": "i1", "attributes": {"displayName": "PN1_X_2025_ARCH.rvt"},
                 "relationships": {"tip": {"data": {"id": "v1"}}}},
                {"type": "items", "id": "i2", "attributes": {"displayName": "Plan.pdf"},
                 "relationships": {"tip": {"data": {"id": "v2"}}}},
                {"type": "items", "id": "i3", "attributes": {"displayName": "Uploaded.rvt"},
                 "relationships": {"tip": {"data": {"id": "v3"}}}},
            ],
            "included": [
                {"type": "versions", "id": "v1", "attributes": {"extension": {
                    "type": "versions:autodesk.bim360:C4RModel",
                    "data": {"projectGuid": "pg", "modelGuid": "mg"}}}},
                {"type": "versions", "id": "v2", "attributes": {"extension": {
                    "type": "versions:autodesk.bim360:File", "data": {}}}},
                {"type": "versions", "id": "v3", "attributes": {"extension": {
                    "type": "versions:autodesk.bim360:File", "data": {}}}},
            ],
        }
        folders, models = formafolder.parse_contents(page)
        self.assertEqual(folders, [{"id": "urn:f1", "name": "Links"}])
        self.assertEqual(models, [{"name": "PN1_X_2025_ARCH.rvt", "project_guid": "pg",
                                   "model_guid": "mg"}])

    def test_empty_page(self):
        self.assertEqual(formafolder.parse_contents({}), ([], []))


def make_run(root, name, docs, rows_by_inv, with_source=True):
    """Write a run folder. docs: [(title, source_file, source)]."""
    folder = os.path.join(root, name)
    headers = inventories.DOCUMENT_INFO_HEADERS if with_source else \
        inventories.DOCUMENT_INFO_HEADERS[:7]
    info = []
    for title, src, kind in docs:
        row = [title, src, src, "Autodesk Revit 2025", "2025", "False", "2026-11-13T10:00:00"]
        info.append(row + ([kind, "", ""] if with_source else []))
    csvio.write_csv(os.path.join(folder, inventories.DOCUMENT_INFO_FILE), headers, info)
    for inv in inventories.INVENTORIES:
        csvio.write_csv(os.path.join(folder, inv.filename), inv.headers,
                        rows_by_inv.get(inv.id, []))
    return folder


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def ls(self, title, src, name, color, weight="1"):
        return [title, src, name, color, weight, "", "", ""]

    def test_compares_records_by_key(self):
        run = make_run(self.tmp, "run1", [("T1", r"C:\a\T1.rte", "Local"),
                                          ("T2", r"C:\a\T2.rte", "Local")], {
            "line_styles": [self.ls("T1", r"C:\a\T1.rte", "Thin", "0,0,0"),
                            self.ls("T1", r"C:\a\T1.rte", "Thin", "0,0,0"),
                            self.ls("T2", r"C:\a\T2.rte", "Thin", "255,0,0"),
                            self.ls("T2", r"C:\a\T2.rte", "Only T2", "0,0,0")]})
        data = dashboard.build_data([dashboard.load_run(run)])
        self.assertEqual([m["name"] for m in data["models"]], ["T1", "T2"])
        cat = [c for c in data["categories"] if c["id"] == "line_styles"][0]
        self.assertEqual(cat["totals"], {"T1": 2, "T2": 2})
        self.assertEqual(cat["keyColumns"], ["LineStyleName"])
        self.assertEqual([i["identity"] for i in cat["items"]],
                         ["LineStyleName: Only T2", "LineStyleName: Thin"])
        thin = cat["items"][1]
        self.assertEqual(thin["records"]["T1"][0]["count"], 2)
        self.assertEqual(thin["records"]["T2"][0]["values"]["ColorRGB"], "255,0,0")
        self.assertIn("colorrgb 255,0,0", thin["search"])

    def test_fill_pattern_geometry_is_preserved_and_old_runs_stay_readable(self):
        src = r"C:\a\T1.rte"
        row = ["T1", src, "Hatch", "Drafting", "False", "2",
               "angle_deg=45; segments=[1,-1]"]
        run = make_run(self.tmp, "run1", [("T1", src, "Local")],
                       {"fill_patterns": [row]})
        data = dashboard.build_data([dashboard.load_run(run)])
        category = next(c for c in data["categories"] if c["id"] == "fill_patterns")
        values = category["items"][0]["records"]["T1"][0]["values"]
        self.assertEqual(values["PatternGridCount"], "2")
        self.assertEqual(values["PatternGridGeometry"], "angle_deg=45; segments=[1,-1]")

        csvio.write_csv(os.path.join(run, "fill_patterns.csv"),
                        ["Document", "SourceFile", "FillPatternName", "Target", "IsSolidFill"],
                        [row[:5]])
        old_data = dashboard.build_data([dashboard.load_run(run)])
        old_category = next(c for c in old_data["categories"] if c["id"] == "fill_patterns")
        old_values = old_category["items"][0]["records"]["T1"][0]["values"]
        self.assertEqual(old_values["PatternGridCount"], "")
        self.assertEqual(old_values["PatternGridGeometry"], "")

    def test_names_differing_only_by_case_stay_apart(self):
        run = make_run(self.tmp, "run1", [("T1", "a", "Local"), ("T2", "b", "Local")], {
            "line_styles": [self.ls("T1", "a", "Dash dot", "0,0,0"),
                            self.ls("T2", "b", "Dash Dot", "0,0,0")]})
        cat = [c for c in dashboard.build_data([dashboard.load_run(run)])["categories"]
               if c["id"] == "line_styles"][0]
        self.assertEqual(len(cat["items"]), 2)

    def test_blank_key_is_unidentified_and_sorted_last(self):
        src = r"C:\a\T1.rte"
        dims = [["T1", src, "Linear Dimension Style", "", "0"] + [""] * 10,
                ["T1", src, "Linear Dimension Style", "Arrow", "0"] + [""] * 10]
        run = make_run(self.tmp, "run1", [("T1", src, "Local")], {"dimension_types": dims})
        cat = [c for c in dashboard.build_data([dashboard.load_run(run)])["categories"]
               if c["id"] == "dimension_types"][0]
        self.assertEqual([i["identity"] for i in cat["items"]],
                         ["FamilyName: Linear Dimension Style | TypeName: Arrow",
                          dashboard.UNIDENTIFIED])
        self.assertEqual(cat["items"][1]["key"], {})

    def test_same_title_in_two_runs_stays_apart(self):
        r1 = make_run(self.tmp, "ModelAudit_1", [("M", r"C:\m\M.rvt", "Local")],
                      {"line_styles": [self.ls("M", r"C:\m\M.rvt", "Thin", "0,0,0")]})
        r2 = make_run(self.tmp, "ModelAudit_2", [("M", "Autodesk Docs://P/M.rvt", "Cloud")],
                      {"line_styles": [self.ls("M", "Autodesk Docs://P/M.rvt", "Thin", "1,1,1")]})
        data = dashboard.build_data([dashboard.load_run(r1), dashboard.load_run(r2)])
        self.assertEqual([m["name"] for m in data["models"]], ["M [Local]", "M [Cloud]"])
        cat = [c for c in data["categories"] if c["id"] == "line_styles"][0]
        self.assertEqual(sorted(cat["items"][0]["records"]), ["M [Cloud]", "M [Local]"])

    def test_same_title_same_source_uses_run_name(self):
        r1 = make_run(self.tmp, "run_a", [("M", r"C:\m\M.rvt", "Local")], {})
        r2 = make_run(self.tmp, "run_b", [("M", r"C:\m\M.rvt", "Local")], {})
        data = dashboard.build_data([dashboard.load_run(r1), dashboard.load_run(r2)])
        self.assertEqual([m["name"] for m in data["models"]],
                         ["M [Local] (run_a)", "M [Local] (run_b)"])

    def test_old_dynamo_run_infers_source(self):
        run = make_run(self.tmp, "Dynamo_TemplateSurvey_1",
                       [("A", r"C:\t\A.rte", None), ("A", "Autodesk Docs://P/A.rvt", None)],
                       {}, with_source=False)
        data = dashboard.build_data([dashboard.load_run(run)])
        self.assertEqual([m["source"] for m in data["models"]], ["Local", "Cloud"])

    def test_templates_are_marked(self):
        # The page defaults its baseline to the first template; none means no baseline.
        run = make_run(self.tmp, "run1", [("P", "Autodesk Docs://P/P.rvt", "Cloud"),
                                          ("T", r"C:\t\T.RTE", "Local"),
                                          ("M", r"C:\m\M.rvt", "Local")], {})
        data = dashboard.build_data([dashboard.load_run(run)])
        self.assertEqual([m["template"] for m in data["models"]], [False, True, False])

    def test_find_runs(self):
        make_run(self.tmp, "ModelAudit_2", [], {})
        make_run(self.tmp, "ModelAudit_1", [], {})
        os.makedirs(os.path.join(self.tmp, "other"))
        self.assertEqual([os.path.basename(r) for r in dashboard.find_runs(self.tmp)],
                         ["ModelAudit_1", "ModelAudit_2"])
        one = os.path.join(self.tmp, "ModelAudit_1")
        self.assertEqual(dashboard.find_runs(one), [one])

    def test_render_escapes_script_end(self):
        html = dashboard.render_html({"x": "</script><b>"},
                                     "<script>const DATA = /*AUDIT_DATA*/null;</script>")
        self.assertEqual(html.count("</script>"), 1)
        blob = html[len("<script>const DATA = "):-len(";</script>")]
        self.assertEqual(json.loads(blob), {"x": "</script><b>"})

    def test_to_json_handles_accents_and_odd_characters(self):
        # The IronPython crash was an "é" (0xE9) in a template's names.
        value = {u"Café": [u"Élévation", u"Größe 3/32\"", u"tab\there", u"line\nbreak",
                           u"back\\slash", u"\u0001", u"\u2028", u"\U0001F600", u""],
                 u"n": [0, -3, 2.5, 1e-07, True, False, None], u"empty": {}, u"list": []}
        text = dashboard.to_json(value)
        text.encode("ascii")  # plain ASCII, so the file encoding can't matter
        self.assertEqual(json.loads(text), value)

    def test_dashboard_with_accented_names(self):
        run = make_run(self.tmp, "run1", [(u"Modèle", u"C:\\a\\Modèle.rte", "Local")],
                       {"line_styles": [self.ls(u"Modèle", u"C:\\a\\Modèle.rte",
                                                u"Ligne fine é", "0,0,0")]})
        with io.open(dashboard.write_dashboard([run]), encoding="utf-8") as f:
            html = f.read()
        blob = html.split("const DATA = ", 1)[1].split(";\n", 1)[0]
        data = json.loads(blob)
        self.assertEqual(data["models"][0]["name"], u"Modèle")
        cat = [c for c in data["categories"] if c["id"] == "line_styles"][0]
        self.assertEqual(cat["items"][0]["identity"], u"LineStyleName: Ligne fine é")

    def test_write_dashboard_end_to_end(self):
        run = make_run(self.tmp, "run1", [("T1", r"C:\a\T1.rte", "Local")],
                       {"line_styles": [self.ls("T1", r"C:\a\T1.rte", "Thin", "0,0,0")]})
        path = dashboard.write_dashboard([run])
        self.assertEqual(path, os.path.join(run, inventories.DASHBOARD_FILE))
        with io.open(path, encoding="utf-8") as f:
            html = f.read()
        self.assertNotIn(dashboard.PLACEHOLDER, html)
        self.assertIn('"LineStyleName: Thin"', html)

    def test_no_models_is_an_error(self):
        run = make_run(self.tmp, "run1", [], {})
        with self.assertRaises(dashboard.DashboardError):
            dashboard.build_data([dashboard.load_run(run)])


class InventoryTests(unittest.TestCase):
    def test_keys_are_columns(self):
        for inv in inventories.INVENTORIES:
            for k in inv.keys:
                self.assertIn(k, inv.columns, inv.id)

    def test_manifest_counts_cover_every_inventory(self):
        self.assertEqual(sorted(inventories.MANIFEST_COUNT_IDS),
                         sorted(inventories.BY_ID))
        self.assertEqual(len(inventories.MANIFEST_COUNT_HEADERS),
                         len(inventories.MANIFEST_COUNT_IDS))


class ModelGroupTests(unittest.TestCase):
    def test_buildings_and_disciplines_from_names(self):
        g = dashboard.model_groups([
            "PN123456_RIVERSIDE_A_2025_ARCH", "PN123456_RIVERSIDE_B_2025_MECH",
            "PN123456_RIVERSIDE_NORTH-TOWER_2025_STRU", "PN123456_RIVERSIDE_2025_ARCH",
            "Firm_Template_2025", "Firm Mechanical 2025"])
        self.assertEqual(g["PN123456_RIVERSIDE_A_2025_ARCH"], ("A", "ARCH"))
        self.assertEqual(g["PN123456_RIVERSIDE_B_2025_MECH"], ("B", "MECH"))
        self.assertEqual(g["PN123456_RIVERSIDE_NORTH-TOWER_2025_STRU"], ("NORTH-TOWER", "STRU"))
        self.assertEqual(g["PN123456_RIVERSIDE_2025_ARCH"], ("", "ARCH"))  # site / no building
        self.assertEqual(g["Firm_Template_2025"], ("", ""))
        self.assertEqual(g["Firm Mechanical 2025"], ("", "MECH"))

    def test_one_name_per_project_means_no_buildings(self):
        g = dashboard.model_groups(["PN111111_CITY_HALL_2025_ARCH", "PN111111_CITY_HALL_2025_STRU",
                                    "PN222222_LIBRARY_2025_ARCH"])
        self.assertEqual(g["PN111111_CITY_HALL_2025_ARCH"], ("", "ARCH"))
        self.assertEqual(g["PN111111_CITY_HALL_2025_STRU"], ("", "STRU"))
        self.assertEqual(g["PN222222_LIBRARY_2025_ARCH"], ("", "ARCH"))

    def test_projects_compared_separately(self):
        g = dashboard.model_groups(["PN111111_CAMPUS_A_2025_ARCH", "PN111111_CAMPUS_B_2025_ARCH",
                                    "PN222222_CAMPUS_C_2025_ARCH"])
        self.assertEqual(g["PN111111_CAMPUS_A_2025_ARCH"][0], "A")
        self.assertEqual(g["PN222222_CAMPUS_C_2025_ARCH"][0], "")


if __name__ == "__main__":
    unittest.main()
