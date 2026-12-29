"""Tests for thesaurus metadata."""

import unittest

from .support import ROOT, import_config_module

ThesaurusManager = import_config_module("config.managers.thesaurus_manager").ThesaurusManager


class TestThesaurusManager(unittest.TestCase):
    def setUp(self):
        self.manager = ThesaurusManager(str(ROOT))

    def test_lists_known_thesauri(self):
        self.assertIn("local.theme.geocat.ch", self.manager.get_thesauri_list())
        self.assertIn("external.theme.gemet", self.manager.get_thesauri_list())

    def test_returns_known_thesaurus_metadata(self):
        metadata = self.manager.get_thesaurus("local.theme.geocat.ch")

        self.assertEqual(metadata["title"], "geocat.ch")
        self.assertTrue(metadata["url"])
        self.assertTrue(metadata["identifier"])

    def test_unknown_thesaurus_has_stable_fallback(self):
        metadata = self.manager.get_thesaurus("unknown")

        self.assertEqual(metadata["title"], "unknown")
        self.assertEqual(metadata["type"], "unknown")


if __name__ == "__main__":
    unittest.main()
