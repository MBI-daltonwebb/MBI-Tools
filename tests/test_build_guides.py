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

    def test_location_inserted_before_steps(self):
        buttons = {"X": {"tab": "T", "panel": "P", "path": "/nowhere", "extension": "E"}}
        blocks = bg.parse_blocks("# X\n\nIntro\n\n## Steps\n1. Go\n")
        loc = bg.location_block("X", buttons)
        self.assertEqual(loc[0], ("h", (2, "Where it is")))
        self.assertIn("**T** tab > **P** panel", loc[1][1])


if __name__ == "__main__":
    unittest.main()
