"""Tests for subtemplate search and XML retrieval."""

import unittest
from unittest.mock import Mock

from .support import import_config_module

SubtemplatesService = import_config_module("config.api.subtemplates_service").SubtemplatesService


class TestSubtemplatesService(unittest.TestCase):
    def setUp(self):
        self.service = SubtemplatesService()

    def test_builds_contact_query(self):
        query = self.service._build_search_query("Federal", "cit:CI_Responsibility", "fra")

        must = query["query"]["bool"]["must"]
        self.assertIn({"terms": {"isTemplate": ["s"]}}, must)
        self.assertIn({"terms": {"root": ["cit:CI_Responsibility"]}}, must)
        self.assertEqual(must[-1]["query_string"]["query"], "*Federal*")

    def test_search_formats_hits(self):
        response = Mock()
        response.json.return_value = {
            "hits": {
                "hits": [
                    {
                        "_id": "contact-1",
                        "_source": {
                            "resourceTitleObject": {
                                "default": "Office",
                                "langfre": "Office FR",
                            },
                            "email": ["info@example.test"],
                            "Org": "Federal office",
                        },
                    }
                ]
            }
        }
        self.service.client = Mock()
        self.service.client.is_available.return_value = True
        self.service.client.post.return_value = (True, response, "")

        results = self.service.search_subtemplates("Office")

        self.assertEqual(results[0]["uuid"], "contact-1")
        self.assertEqual(results[0]["email"], "info@example.test")

    def test_get_xml_uses_cache(self):
        response = Mock(text="<record/>")
        self.service.client = Mock()
        self.service.client.is_available.return_value = True
        self.service.client.get.return_value = (True, response, "")

        self.assertEqual(self.service.get_subtemplate_xml("uuid-1"), "<record/>")
        self.assertEqual(self.service.get_subtemplate_xml("uuid-1"), "<record/>")
        self.service.client.get.assert_called_once()


if __name__ == "__main__":
    unittest.main()
