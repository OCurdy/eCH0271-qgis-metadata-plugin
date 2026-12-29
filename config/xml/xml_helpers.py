"""XML building and manipulation utilities for eCH-0271 metadata."""

import xml.etree.ElementTree as ET
from typing import Dict, Optional, Tuple
from PyQt5.QtWidgets import QComboBox, QTableWidget


class XMLHelper:
    """Utilities for building and manipulating XML elements with multilingual support."""

    def __init__(self, q_func):
        """
        Initialize XMLHelper.

        Args:
            q_func: Qualified name function (e.g., self.q from dialog)
                   Maps (prefix, tag) -> "{namespace}tag"
        """
        self.q = q_func

    def text(
        self,
        parent,
        tag_prefix: str,
        tag_name: str,
        text: Optional[str],
        _lang: Optional[str] = None,
    ) -> ET.Element:
        """
        Create a simple text element.

        Args:
            parent: Parent XML element
            tag_prefix: Namespace prefix (e.g., "gco")
            tag_name: Element tag name
            text: Text content
            lang: Optional language code

        Returns:
            Created element
        """
        element = ET.SubElement(parent, self.q(tag_prefix, tag_name))
        if text:
            element.text = text
        return element

    def free_text(
        self, parent, tag_prefix: str, tag_name: str, fields: Dict, set_nil_when_empty: bool = False
    ) -> ET.Element:
        """
        Create a multilingual PT_FreeText element.

        Supports:
        - Multiple language versions from QPlainTextEdit or QLineEdit fields
        - Automatic locale mapping via PT_FreeText/LocalisedCharacterString
        - Nil reason when empty

        Args:
            parent: Parent XML element
            tag_prefix: Namespace prefix (e.g., "gmd")
            tag_name: Element tag name
            fields: Dict[language_code, widget] - language -> QTextEdit/QLineEdit
            set_nil_when_empty: If True, set gco:nilReason="missing" when no values

        Returns:
            Created element
        """
        element = ET.SubElement(parent, self.q(tag_prefix, tag_name))
        element.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")

        values = {}
        for language, field in fields.items():
            if hasattr(field, "toPlainText"):
                value = field.toPlainText().strip()
            else:
                value = field.text().strip()
            if value:
                values[language] = value

        if not values:
            if set_nil_when_empty:
                element.set(self.q("gco", "nilReason"), "missing")
            return element

        # Default to German, then first available
        default_value = values.get("DE") or next(iter(values.values()))
        char_string = ET.SubElement(element, self.q("gco", "CharacterString"))
        char_string.text = default_value

        # Add localized versions
        free_text = ET.SubElement(element, self.q("lan", "PT_FreeText"))
        for language in ["DE", "FR", "IT", "EN", "RM"]:
            value = values.get(language)
            if value:
                text_group = ET.SubElement(free_text, self.q("lan", "textGroup"))
                localised = ET.SubElement(
                    text_group,
                    self.q("lan", "LocalisedCharacterString"),
                    {"locale": "#" + language},
                )
                localised.text = value

        return element

    def append_locale(
        self, _parent, _language: str, is_resource: bool = False
    ) -> Optional[ET.Element]:
        """
        Append locale element to parent.

        Args:
            parent: Parent XML element
            language: Language code (e.g., "DE", "FR")
            is_resource: If True, use mri prefix; else use mdb prefix

        Returns:
            Created element or None if skipped
        """
        # This method was mostly empty in original - kept for compatibility
        # Actual implementation depends on schema requirements
        if not is_resource:
            return None

    def table_text(self, table: QTableWidget, row: int, column: int) -> str:
        """
        Extract text from a QTableWidget cell.

        Args:
            table: Source table widget
            row: Row index
            column: Column index

        Returns:
            Cell text, stripped of whitespace
        """
        item = table.item(row, column)
        return item.text().strip() if item else ""

    def table_combo_code(self, table: QTableWidget, row: int, column: int) -> str:
        """
        Extract code/userData from a QComboBox in a table cell.

        Args:
            table: Source table widget
            row: Row index
            column: Column index with QComboBox

        Returns:
            Current data (code) from combobox, empty string if not a combobox
        """
        widget = table.cellWidget(row, column)
        if isinstance(widget, QComboBox):
            return widget.currentData() or ""
        return ""

    def copy_element(self, elem: ET.Element) -> ET.Element:
        """
        Deep copy an XML element, cleaning GML geometries.

        Process:
        1. Deep copy the element
        2. Remove invalid GML attributes (srsName from LinearRing)
        3. Generate missing gml:id attributes for GML elements

        Args:
            elem: Element to copy

        Returns:
            Cleaned copy
        """
        copy = ET.fromstring(ET.tostring(elem))

        gml_ns = "{http://www.opengis.net/gml/3.2}"
        counter = {}

        for el in copy.iter():
            tag_local = el.tag.split("}")[-1] if "}" in el.tag else el.tag

            # Add gml:id to GML geometric elements
            if tag_local in (
                "MultiSurface",
                "Polygon",
                "LineString",
                "Point",
                "MultiPoint",
                "MultiLineString",
            ):
                gml_id_key = f"{gml_ns}id"
                if gml_id_key not in el.attrib:
                    prefix = {
                        "MultiSurface": "ms",
                        "Polygon": "p",
                        "LineString": "ls",
                        "Point": "pt",
                        "MultiPoint": "mpt",
                        "MultiLineString": "mls",
                    }
                    type_prefix = prefix.get(tag_local, "geo")
                    counter[type_prefix] = counter.get(type_prefix, 0) + 1
                    el.set(gml_id_key, f"_{type_prefix}{counter[type_prefix]}")

            # Remove invalid srsName from LinearRing
            if tag_local == "LinearRing":
                srsName_keys = [f"{gml_ns}srsName", "srsName"]
                for srsName_key in srsName_keys:
                    if srsName_key in el.attrib:
                        del el.attrib[srsName_key]

        return copy

    def extract_multilingual_text(
        self, element: Optional[ET.Element], default_lang: str = "DE"
    ) -> str:
        """
        Extract text from a multilingual PT_FreeText element.

        Attempts to extract in order:
        1. Requested language from LocalisedCharacterString
        2. Default language (usually "DE")
        3. First available language
        4. CharacterString fallback

        Args:
            element: PT_FreeText element or None
            default_lang: Preferred language code (default "DE")

        Returns:
            Extracted text, empty string if not found
        """
        if element is None:
            return ""

        lan_ns = "{http://standards.iso.org/iso/19115/-3/lan/1.0}"

        # Try PT_FreeText localized versions first
        for text_group in element.findall(f"{lan_ns}textGroup"):
            localised = text_group.find(f"{lan_ns}LocalisedCharacterString")
            if localised is not None and localised.text:
                locale = localised.get("locale", "").lstrip("#")
                if locale == default_lang:
                    return localised.text

        # Fall back to any localized version
        for text_group in element.findall(f"{lan_ns}textGroup"):
            localised = text_group.find(f"{lan_ns}LocalisedCharacterString")
            if localised is not None and localised.text:
                return localised.text

        # Finally, try CharacterString
        gco_ns = "{http://standards.iso.org/iso/19115/-3/gco/1.0}"
        char_string = element.find(f"{gco_ns}CharacterString")
        if char_string is not None and char_string.text:
            return char_string.text

        return ""

    def remove_attributes(self, element: ET.Element, attributes: Tuple[str, ...]) -> None:
        """
        Remove specified attributes from an element and all descendants.

        Args:
            element: Root element
            attributes: Tuple of attribute names to remove (can be namespaced)
        """
        for el in element.iter():
            for attr in attributes:
                if attr in el.attrib:
                    del el.attrib[attr]

    def find_or_create_element(
        self, parent: ET.Element, tag_prefix: str, tag_name: str
    ) -> ET.Element:
        """
        Find an element or create it if not found.

        Args:
            parent: Parent element
            tag_prefix: Namespace prefix
            tag_name: Element tag name

        Returns:
            Existing or newly created element
        """
        qualified_tag = self.q(tag_prefix, tag_name)
        elem = parent.find(qualified_tag)
        if elem is None:
            elem = ET.SubElement(parent, qualified_tag)
        return elem

    def extract_extent_title(
        self, ex_extent: Optional[ET.Element], qgis_locale: str = "DE"
    ) -> Optional[str]:
        """
        Extract multilingual title from EX_Extent description.

        Attempts to find text in QGIS locale, then falls back to default CharacterString.

        Args:
            ex_extent: EX_Extent XML element
            qgis_locale: QGIS language locale (default "DE")

        Returns:
            Title text or None
        """
        if ex_extent is None:
            return None

        # Find description element (using ISO 19115-3:2018 namespaces)
        lan_ns = "{http://standards.iso.org/iso/19115/-3/lan/1.0}"
        gex_ns = "{http://standards.iso.org/iso/19115/-3/gex/1.0}"
        gco_ns = "{http://standards.iso.org/iso/19115/-3/gco/1.0}"

        desc_elem = ex_extent.find(f".//{gex_ns}description")
        if desc_elem is None:
            return None

        # Try multilingual PT_FreeText first
        pt_freetext = desc_elem.find(f"{lan_ns}PT_FreeText")
        if pt_freetext is not None:
            for text_group in pt_freetext.findall(f"{lan_ns}textGroup"):
                locale_string = text_group.find(f"{lan_ns}LocalisedCharacterString")
                if locale_string is not None:
                    locale = locale_string.get("locale", "")
                    if locale.endswith(qgis_locale):
                        return locale_string.text

        # Fallback to default CharacterString (direct child of desc_elem)
        char_string = desc_elem.find(f"{gco_ns}CharacterString")
        if char_string is not None and char_string.text:
            return char_string.text

        return None

    def extract_extent_coordinates(
        self, ex_extent: Optional[ET.Element]
    ) -> Optional[Dict[str, float]]:
        """
        Extract geographic bounding box coordinates from EX_Extent.

        Args:
            ex_extent: EX_Extent XML element

        Returns:
            Dict with 'west', 'east', 'south', 'north' or None if not found
        """
        if ex_extent is None:
            return None

        try:
            gex_ns = "{http://standards.iso.org/iso/19115/-3/gex/1.0}"
            gco_ns = "{http://standards.iso.org/iso/19115/-3/gco/1.0}"

            # Find EX_GeographicBoundingBox element
            bbox_elem = ex_extent.find(f".//{gex_ns}EX_GeographicBoundingBox")
            if bbox_elem is None:
                return None

            coords = {}
            coord_map = {
                "westBoundLongitude": "west",
                "eastBoundLongitude": "east",
                "southBoundLatitude": "south",
                "northBoundLatitude": "north",
            }

            # Extract each coordinate
            for xml_name, key in coord_map.items():
                coord_elem = bbox_elem.find(f".//{gex_ns}{xml_name}")
                if coord_elem is not None:
                    decimal_elem = coord_elem.find(f"{gco_ns}Decimal")
                    if decimal_elem is not None and decimal_elem.text:
                        try:
                            coords[key] = float(decimal_elem.text)
                        except ValueError:
                            continue

            # Return only if all 4 coordinates found
            if len(coords) == 4:
                return coords

            return None

        except Exception as e:
            print(f"Error extracting extent coordinates: {e}")
            return None

    def clean_subtemplate_attributes(self, elem: ET.Element) -> ET.Element:
        """
        Remove internal subtemplate metadata attributes before export.

        Attributes to remove:
        - _subtemplate_uuid: Unique identifier
        - _subtemplate_title: User-visible title
        - _subtemplate_changeDate: Last modification date

        These are internal editing metadata and must be removed for schema compliance.

        Args:
            elem: Root XML element (or any element in tree)

        Returns:
            Modified element with subtemplate attributes removed
        """
        subtemplate_attrs = ["_subtemplate_uuid", "_subtemplate_title", "_subtemplate_changeDate"]

        for el in elem.iter():
            for attr in subtemplate_attrs:
                if attr in el.attrib:
                    del el.attrib[attr]

        return elem
