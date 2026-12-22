"""Keyword management for eCH-0271 metadata."""

from typing import Dict, List, Optional
import xml.etree.ElementTree as ET

from PyQt5.QtWidgets import QTableWidget, QTableWidgetItem

from .xlink_href_builder import XLinkHrefBuilder


class KeywordManager:
    """Manages keyword selection, extraction, and XML building."""

    def __init__(self, q_func):
        """
        Initialize KeywordManager.

        Args:
            q_func: Qualified name function
        """
        self.q = q_func
        self.selected_keywords: List[Dict] = []

    def add_keyword_from_search(
        self,
        concept_name: str,
        labels_dict: Dict[str, str],
        thesaurus_key: str,
        keywords_table: QTableWidget,
        uri: str = "",
    ) -> None:
        """
        Handle keyword selection from thesaurus search.

        Adds to both table and selected_keywords list.

        Args:
            concept_name: Name of the concept
            labels_dict: Dictionary of labels by language {lang: label}
            thesaurus_key: Thesaurus identifier
            keywords_table: QTableWidget to update
            uri: Optional URI of the concept
        """
        row = keywords_table.rowCount()
        keywords_table.insertRow(row)

        # Column 0: keyword (concept name)
        cell = QTableWidgetItem(concept_name)
        keywords_table.setItem(row, 0, cell)

        # Columns 1-5: multilingual labels (DE, FR, IT, EN, RM)
        for col, lang in enumerate(["DE", "FR", "IT", "EN", "RM"], start=1):
            label = labels_dict.get(lang.lower()) or labels_dict.get(lang) or ""
            cell = QTableWidgetItem(label)
            keywords_table.setItem(row, col, cell)

        # Column 6: thesaurus key
        cell = QTableWidgetItem(thesaurus_key)
        keywords_table.setItem(row, 6, cell)

        # Store keyword data
        self.selected_keywords.append(
            {
                "concept": concept_name,
                "labels": labels_dict,
                "thesaurus_key": thesaurus_key,
                "uri": uri,
                "type": "theme",
            }
        )

    def remove_keyword_row(self, keywords_table: QTableWidget, row: int) -> None:
        """
        Remove keyword row from table and selected_keywords.

        Args:
            keywords_table: QTableWidget to update
            row: Row index to remove
        """
        if 0 <= row < keywords_table.rowCount():
            keywords_table.removeRow(row)
            if row < len(self.selected_keywords):
                del self.selected_keywords[row]

    def extract_keywords_from_xml(self, identification_elem: Optional[ET.Element], namespaces: Dict) -> None:
        """
        Extract keywords from descriptiveKeywords/MD_Keywords in XML.

        Args:
            identification_elem: MD_DataIdentification element
            namespaces: Dict of namespace prefixes
        """
        if identification_elem is None:
            return

        self.selected_keywords = []

        try:
            mri_ns = namespaces['mri']
            cit_ns = namespaces['cit']
            gcx_ns = namespaces['gcx']
            lan_ns = namespaces['lan']
            gco_ns = namespaces['gco']

            # Find all descriptiveKeywords groups
            for kw_group in identification_elem.findall(
                f".//{{{mri_ns}}}descriptiveKeywords/{{{mri_ns}}}MD_Keywords"
            ):
                # Extract thesaurus name
                thesaurus_elem = kw_group.find(
                    f".//{{mri_ns}}thesaurusName/{{{cit_ns}}}CI_Citation/{{{cit_ns}}}title/{{{gcx_ns}}}Anchor"
                )
                thesaurus_name = thesaurus_elem.text if thesaurus_elem is not None else ""

                # Extract keyword type
                type_elem = kw_group.find(
                    f".//{{{mri_ns}}}type/{{{mri_ns}}}MD_KeywordTypeCode"
                )
                kw_type = type_elem.get("codeListValue") if type_elem is not None else ""

                # Extract all keywords
                for kw_elem in kw_group.findall(f".//{{{mri_ns}}}keyword"):
                    # Get default value
                    default_elem = kw_elem.find(f"./{{{gco_ns}}}CharacterString")
                    default_text = default_elem.text if default_elem is not None else ""

                    # Extract multilingual labels
                    labels = {}
                    free_text = kw_elem.find(f".//{{{lan_ns}}}PT_FreeText")
                    if free_text is not None:
                        for text_group in free_text.findall(f".//{{{lan_ns}}}textGroup"):
                            localized = text_group.find(f".//{{{lan_ns}}}LocalisedCharacterString")
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if locale and localized.text:
                                    labels[locale.lower()] = localized.text

                    # Add default language if missing
                    if "de" not in labels and default_text:
                        labels["de"] = default_text

                    # Add to keywords list
                    if labels:
                        kw_data = {
                            "labels": labels,
                            "type": kw_type,
                            "thesaurus": thesaurus_name,
                            "thesaurus_key": thesaurus_name,
                        }
                        self.selected_keywords.append(kw_data)

        except Exception as e:
            print(f"Error extracting keywords from XML: {e}")

    def build_keywords_xml(
        self,
        identification_parent: ET.Element,
        keywords_data: Optional[List[Dict]] = None,
        namespaces: Optional[Dict] = None,
    ) -> None:
        """
        Build descriptiveKeywords XML elements.

        Args:
            identification_parent: Parent element (MD_DataIdentification)
            keywords_data: Optional list of keyword dicts. If None, use self.selected_keywords
            namespaces: Dict of namespace prefixes
        """
        if namespaces is None:
            namespaces = {
                "mri": "http://standards.iso.org/iso/19115/-3/mri/1.0",
                "lan": "http://www.isotc211.org/2005/lan",
                "gco": "http://www.isotc211.org/2005/gco",
                "cit": "http://standards.iso.org/iso/19115/-3/cit/2.0",
                "gcx": "http://www.opengis.net/gcx/1.0",
            }

        keywords_data = keywords_data or self.selected_keywords

        for kw_dict in keywords_data:
            # Create MD_Keywords wrapper
            desc_kw = ET.SubElement(identification_parent, self.q("mri", "descriptiveKeywords"))
            md_keywords = ET.SubElement(desc_kw, self.q("mri", "MD_Keywords"))

            # Add each keyword with multilingual support
            labels = kw_dict.get("labels", {})
            for lang in ["de", "fr", "it", "en", "rm"]:
                if lang in labels:
                    kw_elem = ET.SubElement(md_keywords, self.q("mri", "keyword"))
                    kw_elem.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")

                    # CharacterString (default)
                    char_string = ET.SubElement(kw_elem, self.q("gco", "CharacterString"))
                    char_string.text = labels[lang]

                    # PT_FreeText for multilingual
                    free_text = ET.SubElement(kw_elem, self.q("lan", "PT_FreeText"))
                    for locale, text in labels.items():
                        if locale != lang:
                            text_group = ET.SubElement(free_text, self.q("lan", "textGroup"))
                            localized = ET.SubElement(
                                text_group,
                                self.q("lan", "LocalisedCharacterString"),
                                {"locale": f"#{locale.upper()}"},
                            )
                            localized.text = text

            # Add thesaurus reference
            if kw_dict.get("thesaurus"):
                thesaurus_elem = ET.SubElement(md_keywords, self.q("mri", "thesaurusName"))
                citation = ET.SubElement(thesaurus_elem, self.q("cit", "CI_Citation"))
                title = ET.SubElement(citation, self.q("cit", "title"))
                anchor = ET.SubElement(title, self.q("gcx", "Anchor"))
                # Build proper xlink:href URL for thesaurus reference
                thesaurus_key = kw_dict.get("thesaurus", "")
                href_url = XLinkHrefBuilder.build_keyword_href(thesaurus=thesaurus_key)
                anchor.set(self.q("xlink", "href"), href_url)
                anchor.text = kw_dict.get("thesaurus", "")

            # Add keyword type if present
            if kw_dict.get("type"):
                type_elem = ET.SubElement(md_keywords, self.q("mri", "type"))
                code_elem = ET.SubElement(
                    type_elem,
                    self.q("mri", "MD_KeywordTypeCode"),
                    {
                        "codeList": "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_KeywordTypeCode",
                        "codeListValue": kw_dict.get("type", ""),
                    },
                )

    def clear(self) -> None:
        """Clear all stored keywords."""
        self.selected_keywords = []
