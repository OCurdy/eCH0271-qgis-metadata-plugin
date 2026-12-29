"""Tests for extent state and manual XML construction."""

import unittest
from xml.etree import ElementTree as ET
from unittest.mock import Mock

try:
    from config.constants import NAMESPACES
    from config.managers.extent_manager import ExtentManager

    HAS_QGIS = True
except ImportError:
    HAS_QGIS = False


@unittest.skipUnless(HAS_QGIS, "QGIS is required")
class TestExtentManager(unittest.TestCase):
    def setUp(self):
        self.manager = ExtentManager(Mock(), Mock(), subtemplates_service=Mock())

    def test_builds_manual_extent_with_coordinates(self):
        root = ET.Element(f"{{{NAMESPACES['mri']}}}extent")
        q = lambda prefix, name: f"{{{NAMESPACES[prefix]}}}{name}"

        self.manager.build_manual_extent_element(
            root,
            "Swiss extent",
            {"west": 5.9, "east": 10.5, "south": 45.8, "north": 47.9},
            q,
            create_ex_extent=True,
        )

        description = root.find(f".//{{{NAMESPACES['gex']}}}description")
        decimals = root.findall(f".//{{{NAMESPACES['gco']}}}Decimal")
        self.assertEqual(
            description.find(f"{{{NAMESPACES['gco']}}}CharacterString").text,
            "Swiss extent",
        )
        self.assertEqual(
            [element.text for element in decimals],
            ["5.900000", "10.500000", "45.800000", "47.900000"],
        )

    def test_clear_resets_selected_subtemplate(self):
        self.manager.uuid = "extent-uuid"
        self.manager.xml_text = "<extent/>"

        self.manager.clear()

        self.assertFalse(self.manager.has_subtemplate())
        self.assertIsNone(self.manager.uuid)
        self.assertIsNone(self.manager.xml_text)


if __name__ == "__main__":
    unittest.main()
