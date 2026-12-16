# -*- coding: utf-8 -*-
"""CATALOG.md must match the code. If this fails: python tools/make_catalog.py"""
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import make_catalog as mc  # noqa: E402


class CatalogTests(unittest.TestCase):
    def test_every_module_is_listed(self):
        with io.open(mc.CATALOG, encoding="utf-8") as f:
            text = f.read()
        missing = [m for m in mc.lib_modules() if "| `{0}` |".format(m) not in text]
        self.assertEqual(missing, [], "Not in CATALOG.md; run python tools/make_catalog.py")

    def test_generated_part_is_current(self):
        with io.open(mc.CATALOG, encoding="utf-8") as f:
            _, current = mc.split_catalog(f.read())
        self.assertTrue(current.replace("\r\n", "\n") == mc.build(),
                        "CATALOG.md is out of date; run python tools/make_catalog.py")

    def test_hand_written_part_is_kept(self):
        head, generated = mc.split_catalog("# Catalog\n\nmy notes\n\n" + mc.BEGIN + "\nold\n")
        self.assertEqual(head, "# Catalog\n\nmy notes\n\n")
        self.assertTrue(generated.startswith(mc.BEGIN))


if __name__ == "__main__":
    unittest.main()
