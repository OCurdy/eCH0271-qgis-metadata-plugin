"""Extent management and subtemplate handling for eCH-0271 metadata."""

import xml.etree.ElementTree as ET
from typing import Dict, Optional

from qgis.PyQt.QtWidgets import QDoubleSpinBox, QLineEdit

from ..api.subtemplates_service import SubtemplatesService
from ..constants import NAMESPACES
from ..xml import XMLHelper


def _ns(prefix: str) -> str:
    """Build namespace-qualified tag prefix for XPath.

    Args:
        prefix: Namespace prefix (e.g., 'che', 'mri')

    Returns:
        Namespace string with braces for XPath (e.g., '{http://geocat.ch/che}')
    """
    return "{" + NAMESPACES[prefix] + "}"


class ExtentManager:
    """Manages extent selection, extraction, and XML building."""

    def __init__(self, xml_helper: XMLHelper, translation_manager=None, subtemplates_service=None):
        """
        Initialize ExtentManager.

        Args:
            xml_helper: XMLHelper instance for XML operations
            translation_manager: Optional translation manager for QGIS locale
        """
        self.xml_helper = xml_helper
        self.translation_manager = translation_manager
        self.subtemplate_service = subtemplates_service or SubtemplatesService()

        # Extent state
        self.uuid: Optional[str] = None
        self.xml_text: Optional[str] = None
        self.title: Optional[str] = None
        self.change_date: Optional[str] = None

    def process_extent_selection(
        self,
        uuid: str,
        metadata: Dict,
        description_field: QLineEdit,
        coordinates: Dict[str, QDoubleSpinBox],
    ) -> bool:
        """
        Handle extent subtemplate selection and auto-populate fields.

        Auto-fills:
        - Description with extent title (in QGIS language)
        - West, East, South, North coordinate fields
        - Stores UUID and XML for later export

        Args:
            uuid: UUID of selected extent subtemplate
            metadata: Metadata dict with 'title', 'changeDate', etc.
            description_field: QLineEdit widget for description
            coordinates: Dict of coordinate fields {'west', 'east', 'south', 'north'}

        Returns:
            True if successful, False on error
        """
        try:
            print(f"[Extent Selection] Processing UUID: {uuid}")

            # Fetch full XML from GeoNetwork
            xml_text = self.subtemplate_service.get_subtemplate_xml(uuid)
            if not xml_text:
                print(f"[Extent Selection] Failed to fetch XML for {uuid}")
                return False

            # Parse and extract data
            root = ET.fromstring(xml_text.encode("utf-8"))

            # Get current QGIS language
            qgis_locale = self._get_qgis_locale()

            # Extract title in QGIS language
            title = self.xml_helper.extract_extent_title(root, qgis_locale)
            if not title:
                title = metadata.get("title", "Untitled")

            # Extract coordinates
            coords = self.xml_helper.extract_extent_coordinates(root)

            # Store for export
            self.uuid = uuid
            self.xml_text = xml_text
            self.title = title
            self.change_date = metadata.get("changeDate", "")

            # Update UI fields
            description_field.setText(title)

            if coords:
                coordinates["west"].setValue(coords["west"])
                coordinates["east"].setValue(coords["east"])
                coordinates["south"].setValue(coords["south"])
                coordinates["north"].setValue(coords["north"])
                print(
                    f"[Extent Selection] Coordinates auto-filled: "
                    f"W={coords['west']}, E={coords['east']}, S={coords['south']}, N={coords['north']}"
                )

            print(f"[Extent Selection] XML processed successfully ({len(xml_text)} chars)")
            return True

        except Exception as e:
            print(f"[Extent Selection] Error: {e}")
            return False

    def build_manual_extent_element(
        self,
        extent_parent: ET.Element,
        description: str,
        coordinates: Dict[str, float],
        q_func,
        create_ex_extent: bool = False,
    ) -> ET.Element:
        """
        Build manual extent XML element with coordinates.

        Args:
            extent_parent: Parent element (mri:extent)
            description: Extent description text
            coordinates: Dict with 'west', 'east', 'south', 'north'
            q_func: Qualified name function
            create_ex_extent: If True, create gex:EX_Extent wrapper

        Returns:
            Created element
        """
        if create_ex_extent:
            ex_extent = ET.SubElement(extent_parent, q_func("gex", "EX_Extent"))
        else:
            ex_extent = extent_parent

        # Add description
        if description.strip():
            extent_desc = ET.SubElement(ex_extent, q_func("gex", "description"))
            extent_desc.set(q_func("xsi", "type"), "lan:PT_FreeText_PropertyType")
            ET.SubElement(extent_desc, q_func("gco", "CharacterString")).text = description.strip()

        # Add geographic bounding box
        geographic = ET.SubElement(ex_extent, q_func("gex", "geographicElement"))
        bbox = ET.SubElement(geographic, q_func("gex", "EX_GeographicBoundingBox"))

        # Add each coordinate
        for tag, key in [
            ("westBoundLongitude", "west"),
            ("eastBoundLongitude", "east"),
            ("southBoundLatitude", "south"),
            ("northBoundLatitude", "north"),
        ]:
            if key in coordinates:
                wrapper = ET.SubElement(bbox, q_func("gex", tag))
                decimal_elem = ET.SubElement(wrapper, q_func("gco", "Decimal"))
                decimal_elem.text = format(coordinates[key], ".6f")

        return ex_extent

    def build_subtemplate_extent_element(
        self, extent_parent: ET.Element, _q_func
    ) -> Optional[ET.Element]:
        """
        Build extent element from selected subtemplate XML.

        Extracts EX_Extent from stored subtemplate XML and cleans attributes.

        Args:
            extent_parent: Parent element
            q_func: Qualified name function

        Returns:
            Created element or None if no subtemplate selected
        """
        if not self.xml_text:
            return None

        try:
            root = ET.fromstring(self.xml_text.encode("utf-8"))

            # Find EX_Extent in subtemplate
            ex_extent = root.find(f".//{_ns('gex')}EX_Extent")
            if ex_extent is None:
                return None

            # Deep copy and clean
            ex_extent_copy = self.xml_helper.copy_element(ex_extent)
            self.xml_helper.clean_subtemplate_attributes(ex_extent_copy)

            # Append to parent
            extent_parent.append(ex_extent_copy)
            return ex_extent_copy

        except Exception as e:
            print(f"[Extent Build] Error building subtemplate extent: {e}")
            return None

    def has_subtemplate(self) -> bool:
        """Check if a subtemplate extent is currently selected."""
        return self.uuid is not None and self.xml_text is not None

    def clear(self) -> None:
        """Clear all stored extent data."""
        self.uuid = None
        self.xml_text = None
        self.title = None
        self.change_date = None

    def _get_qgis_locale(self) -> str:
        """
        Get current QGIS language as ISO 639-1 code.

        Returns:
            Language code ('DE', 'FR', 'IT', 'EN', 'RM')
        """
        if not self.translation_manager:
            return "DE"

        qgis_lang = self.translation_manager.current_language.lower()[:2]
        lang_map = {"de": "DE", "fr": "FR", "it": "IT", "en": "EN", "rm": "RM"}
        return lang_map.get(qgis_lang, "EN")
