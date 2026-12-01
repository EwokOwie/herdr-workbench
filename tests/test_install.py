import tempfile
import unittest
from pathlib import Path

from install import merge_bindings, same_mod


class KeyBindingsTests(unittest.TestCase):
    def setUp(self):
        self.additions = {
            "layout:workbench": {"ctrl-alt-g": "mod.open:gitview-sidebar"},
            "mod:example": {"up": "example.up"},
        }

    def test_merge_preserves_user_bindings_and_can_be_repeated(self):
        current = {"global": {"ctrl-shift-p": "app.palette"}, "mod:example": {"down": "example.down"}}
        result = merge_bindings(current, self.additions)
        self.assertEqual(result["global"], current["global"])
        self.assertEqual(result["mod:example"]["down"], "example.down")
        self.assertEqual(result["layout:workbench"], self.additions["layout:workbench"])
        self.assertEqual(merge_bindings(result, self.additions), result)
        self.assertNotIn("layout:workbench", current)

    def test_rejects_bindings_that_would_hide_existing_actions(self):
        for section in ("global", "terminal", "layout:workbench"):
            with self.subTest(section=section), self.assertRaisesRegex(ValueError, section):
                merge_bindings({section: {"ctrl-alt-g": "custom.action"}}, self.additions)

    def test_rejects_overwriting_a_mod_shortcut(self):
        with self.assertRaisesRegex(ValueError, "mod:example"):
            merge_bindings({"mod:example": {"up": "custom.action"}}, self.additions)


class ModComparisonTests(unittest.TestCase):
    def test_accepts_generated_files_but_detects_modified_source(self):
        with tempfile.TemporaryDirectory() as temp:
            source, target = (Path(temp) / name for name in ("staged", "installed"))
            for directory in (source, target):
                directory.mkdir()
                (directory / "main.js").write_text("source")
            (target / "gpui-kit.d.ts").write_text("generated")
            self.assertTrue(same_mod(source, target))
            (target / "main.js").write_text("user edit")
            self.assertFalse(same_mod(source, target))
