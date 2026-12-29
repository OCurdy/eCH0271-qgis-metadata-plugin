"""Tests for eCH-0271 XSD validation."""

import unittest
from pathlib import Path

from .support import ROOT, import_config_module

validate = import_config_module("config.xml.xsd_validator").validate_xml_against_ech0271_xsd


class TestXsdValidator(unittest.TestCase):
    def test_malformed_xml_is_rejected(self):
        valid, message = validate(b"<metadata>", str(ROOT))

        self.assertFalse(valid)
        self.assertIn("XML mal formé", message)

    def test_missing_schema_is_skipped_explicitly(self):
        with self.subTest("empty plugin directory"):
            import tempfile

            with tempfile.TemporaryDirectory() as directory:
                valid, message = validate(b"<metadata/>", directory)

        self.assertTrue(valid)
        self.assertIn("introuvable", message)

    def test_local_schema_can_be_loaded_for_validation(self):
        valid, message = validate(
            b'<?xml version="1.0"?><metadata/>',
            str(ROOT),
        )

        self.assertFalse(valid)
        self.assertIn("eCH-0271-1-0-0.xsd", message)


if __name__ == "__main__":
    unittest.main()
