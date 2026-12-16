# -*- coding: utf-8 -*-
"""Tests for tools/build_guides.py (pure parts; no Word needed)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import build_guides as bg  # noqa: E402


class BuildGuidesTests(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(bg.slugify("Links and Coordinates"), "links-and-coordinates")
        self.assertEqual(bg.slugify("SP File Editor"), "sp-file-editor")

    def test_front_matter(self):
        meta, body = bg.split_front_matter("---\nbutton: Deploy Models\nstatus: Draft\n---\n# Hi")
        self.assertEqual(meta["button"], "Deploy Models")
        self.assertEqual(body.strip(), "# Hi")
        self.assertEqual(bg.split_front_matter("# Hi")[0], {})

    def test_blocks(self):
        body = ("# T\n\nIntro **bold** line\ncontinues\n\n## Steps\n1. One\n   more\n2. Two\n"
                "- a\n- b\n> Warning: careful\n![Cap](img/x.png)\n|A|B|\n|---|---|\n|1|2|\n"
                "<!-- hidden\nstill hidden -->\n")
        kinds = [k for k, _ in bg.parse_blocks(body)]
        self.assertEqual(kinds, ["h", "p", "h", "ol", "ul", "callout", "img", "table"])
        blocks = dict((k, d) for k, d in bg.parse_blocks(body))
        self.assertEqual(blocks["ol"], ["One more", "Two"])
        self.assertEqual(blocks["callout"], ("warning", "careful"))
        self.assertEqual(blocks["table"], [["A", "B"], ["1", "2"]])
        self.assertEqual(blocks["p"], "Intro **bold** line continues")

    def test_screenshot_under_a_step(self):
        kinds = [k for k, _ in bg.parse_blocks("1. Click it.\n   ![Window](img/01.png)\n2. Next\n")]
        self.assertEqual(kinds, ["ol", "img", "ol"])

    def test_empty_table_row_kept(self):
        rows = dict(bg.parse_blocks("|A|B|\n|---|---|\n| | |\n"))["table"]
        self.assertEqual(rows, [["A", "B"], ["", ""]])

    def test_inline_runs(self):
        self.assertEqual(bg.inline_runs("a **b** `c`"),
                         [("a ", False, False), ("b", True, False), (" ", False, False), ("c", False, True)])

    def test_every_button_found_with_tab_and_panel(self):
        buttons = bg.find_buttons()
        self.assertIn("Deploy Models", buttons)
        for name, b in buttons.items():
            self.assertTrue(b["tab"] and b["panel"], name)

    def test_location_goes_under_scope(self):
        buttons = {"X": {"tab": "T", "panel": "P", "path": "/nowhere", "extension": "E"}}
        loc = bg.location_block("X", buttons)
        self.assertIn("**T** tab > **P** panel > **X**", loc[0][1])
        self.assertEqual(loc[1][0], "img")

    def test_split_cell(self):
        self.assertEqual(bg.split_cell("Do it.<br>- one<br/>- two<br>(Insert image here: A)"),
                         [("p", "Do it."), ("bullet", "one"), ("bullet", "two"),
                          ("p", "(Insert image here: A)")])
        self.assertEqual(bg.split_cell(""), [("p", "")])

    def test_steps_and_revisions(self):
        blocks = bg.parse_blocks("## Procedure Steps\n\n| No. | Activity | Who | What | Docs |\n|---|---|---|---|---|\n"
                                 "| 1 | Open it | Model author | Click it | |\n\n## Revision History\n\n"
                                 "| No. | Description | Revised by | Date |\n|---|---|---|---|\n| 1 | First | DW | 2026-12-10 |\n")
        table = [d for k, d in blocks if k == "table"][0]
        self.assertEqual(bg.steps_table(table), [("1", "Open it", "Model author", "Click it", "")])
        self.assertEqual(bg.revisions(blocks), [["1", "First", "DW", "2026-12-10"]])

if __name__ == "__main__":
    unittest.main()
