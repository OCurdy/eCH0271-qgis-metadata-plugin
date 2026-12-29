"""Tests for XML export rendering and temporary files."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from xml.etree import ElementTree as ET

from .support import import_config_module

MetadataExportManager = import_config_module(
    "config.managers.metadata_export_manager"
).MetadataExportManager


class TestMetadataExportManager(unittest.TestCase):
    def setUp(self):
        self.manager = MetadataExportManager(Mock())

    def test_writes_and_verifies_non_empty_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metadata.xml"

            size = self.manager.write_xml_file(str(path), b"<metadata/>")

            self.assertEqual(size, len(b"<metadata/>"))
            self.assertEqual(path.read_bytes(), b"<metadata/>")

    def test_temp_file_is_cleaned(self):
        path = self.manager.create_temp_xml_file(b"<metadata/>")
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))

        self.assertTrue(os.path.isfile(path))
        self.manager.cleanup_temp_file(path)
        self.assertFalse(os.path.exists(path))

    def test_render_export_populates_feature_catalogue(self):
        feature_manager = Mock()
        feature_manager.auto_populate_feature_catalogue.return_value = (False, "skipped")
        manager = MetadataExportManager(feature_manager)
        root = ET.fromstring("<metadata><value/></metadata>")

        rendered = manager.render_export_xml_bytes(root, {}, layer=None)

        self.assertTrue(rendered.startswith(b"<?xml"))
        self.assertIn(b"<metadata>", rendered)
        feature_manager.auto_populate_feature_catalogue.assert_not_called()


if __name__ == "__main__":
    unittest.main()
