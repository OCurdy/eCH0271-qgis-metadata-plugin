"""Tests for keyword search and normalization."""

import unittest
from unittest.mock import Mock

from .support import import_config_module

KeywordsService = import_config_module("config.api.keywords_service").KeywordsService


class TestKeywordsService(unittest.TestCase):
    def setUp(self):
        self.service = KeywordsService()

    def test_normalizes_multilingual_labels(self):
        self.assertEqual(
            self.service._normalize_labels(
                {"fra": "Eau", "ger": "Wasser", "ita": "", "custom": "Valeur"}
            ),
            {"fr": "Eau", "de": "Wasser", "custom": "Valeur"},
        )

    def test_search_formats_results_and_caches_them(self):
        response = Mock()
        response.json.return_value = [
            {
                "value": "eau",
                "uri": "https://example.test/eau",
                "thesaurusKey": "local.theme.geocat.ch",
                "values": {"fra": "Eau", "ger": "Wasser"},
            }
        ]
        self.service.client = Mock()
        self.service.client.is_available.return_value = True
        self.service.client.get.return_value = (True, response, "")

        first = self.service.search_keywords("eau", "fra", "local.theme.geocat.ch")
        second = self.service.search_keywords("eau", "fra", "local.theme.geocat.ch")

        self.assertEqual(first, second)
        self.assertEqual(first[0]["labels"], {"fr": "Eau", "de": "Wasser"})
        self.service.client.get.assert_called_once()

    def test_failed_search_returns_empty_list(self):
        self.service.client = Mock()
        self.service.client.is_available.return_value = True
        self.service.client.get.return_value = (False, None, "offline")

        self.assertEqual(self.service.search_keywords("eau"), [])


if __name__ == "__main__":
    unittest.main()
