"""Tests for multilingual translation loading."""

import unittest

from .support import ROOT, import_config_module

TranslationManager = import_config_module("config.managers.translation_manager").TranslationManager


class TestTranslationManager(unittest.TestCase):
    def setUp(self):
        self.manager = TranslationManager(str(ROOT))

    def test_loads_every_supported_language(self):
        self.assertTrue({"DE", "FR", "IT", "EN", "RM"}.issubset(self.manager.translations))

    def test_switches_language_and_translates_known_code(self):
        self.manager.set_language("FR")

        self.assertEqual(self.manager.get_language(), "FR")
        self.assertNotEqual(self.manager.translate("maintenanceFrequencies", "daily"), "daily")

    def test_unknown_language_falls_back_to_english(self):
        self.manager.set_language("XX")

        self.assertEqual(self.manager.get_language(), "EN")

    def test_converts_language_formats(self):
        self.manager.set_language("FR")

        self.assertEqual(self.manager.get_current_language_code("geo"), "fra")
        self.assertEqual(self.manager.get_current_language_code("iso639-1"), "fr")


if __name__ == "__main__":
    unittest.main()
