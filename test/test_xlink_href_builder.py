"""Tests for GeoCAT xlink references."""

import unittest
from urllib.parse import parse_qs, urlsplit

from .support import import_config_module

XLinkHrefBuilder = import_config_module("config.managers.xlink_href_builder").XLinkHrefBuilder


class TestXLinkHrefBuilder(unittest.TestCase):
    def test_contact_href_contains_required_parameters(self):
        href = XLinkHrefBuilder.build_contact_href(
            "contact-uuid", process="cit:role/cit:CI_RoleCode/@codeListValue~owner"
        )

        query = parse_qs(urlsplit(href).query)
        self.assertTrue(href.startswith("local://srv/api/registries/entries/contact-uuid"))
        self.assertEqual(query["lang"], ["ger,fre,ita,eng,roh"])
        self.assertEqual(query["process"], ["cit:role/cit:CI_RoleCode/@codeListValue~owner"])
        self.assertEqual(query["schema"], ["iso19115-3.2018.che"])

    def test_keyword_href_uses_requested_thesaurus_and_languages(self):
        href = XLinkHrefBuilder.build_keyword_href(
            thesaurus="external.theme.gemet", languages=["ger", "fre"]
        )

        query = parse_qs(urlsplit(href).query)
        self.assertTrue(
            href.startswith(
                "https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/keyword"
            )
        )
        self.assertEqual(query["thesaurus"], ["external.theme.gemet"])
        self.assertEqual(query["lang"], ["ger,fre"])
        self.assertEqual(query["multiple"], ["false"])

    def test_extracts_uuid_from_supported_href_formats(self):
        uuid = "9d0708c0-cd33-4c0d-93e3-25806ff595e0"
        hrefs = (
            XLinkHrefBuilder.build_contact_href(uuid),
            XLinkHrefBuilder.build_contact_href(
                uuid, base_url=XLinkHrefBuilder.REGISTRIES_ENTRIES_URL_PROD
            ),
        )

        for href in hrefs:
            with self.subTest(href=href):
                self.assertEqual(XLinkHrefBuilder.extract_uuid_from_href(href), uuid)


if __name__ == "__main__":
    unittest.main()
