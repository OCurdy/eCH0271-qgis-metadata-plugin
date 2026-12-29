"""Metadata Extraction Manager - Centralized XML extraction logic.

Provides extraction utilities for metadata XML:
- Extract resource titles from API responses
- Extract text from multilingual PT_FreeText elements
- Extract metadata dates, contacts, keywords from XML
- Extract extents, resources, constraints from metadata
"""

from xml.etree import ElementTree as ET
from typing import Dict, Optional, Tuple

from ..constants import NAMESPACES


def _ns(prefix: str) -> str:
    """Build namespace-qualified tag prefix for XPath.

    Args:
        prefix: Namespace prefix (e.g., 'che', 'mri')

    Returns:
        Namespace string with braces for XPath (e.g., '{http://geocat.ch/che}')
    """
    return "{" + NAMESPACES[prefix] + "}"


class MetadataExtractionManager:
    """Manager for extracting metadata information from XML and API responses."""

    @staticmethod
    def extract_resource_title_object(resource_obj: Dict) -> Tuple[Dict[str, str], Optional[str]]:
        """Extract multilingual organization and contact person names from resourceTitleObject.

        Format: "Organization Name (Contact Person)" or just "Organization Name"

        Args:
            resource_obj: Resource object from GeoNetwork API response

        Returns:
            Tuple of (multilingual_org_dict, contact_person_name_or_none)
            where multilingual_org_dict maps language codes to organization names
        """
        multilingual_org = {}
        contact_person = None

        lang_map = {
            "langfre": "fr",
            "langger": "de",
            "langita": "it",
            "langeng": "en",
            "langroh": "rm",
            "fre": "fr",
            "ger": "de",
            "ita": "it",
            "eng": "en",
            "roh": "rm",
        }

        for key, lang_code in lang_map.items():
            if key in resource_obj and resource_obj[key]:
                value = resource_obj[key]
                if isinstance(value, list):
                    value = value[0] if value else ""
                if isinstance(value, str):
                    value = value.replace(" - Subtemplate", "").strip()

                # Extract contact person (in parentheses)
                if lang_code == "en" and "(" in value and ")" in value:
                    try:
                        contact_person = value.split("(")[1].split(")")[0].strip()
                    except (IndexError, AttributeError):
                        pass

                # Extract organization (before parenthesis)
                if "(" in value:
                    value = value.split("(")[0].strip()
                if value:
                    multilingual_org[lang_code] = value

        return multilingual_org, contact_person

    @staticmethod
    def extract_text_from_pt_freetext_or_string(element: Optional[ET.Element]) -> str:
        """Extract text from PT_FreeText or CharacterString element.

        Attempts extraction in order:
        1. PT_FreeText with language preference (DE, EN, FR, IT, RM)
        2. First available PT_FreeText locale
        3. CharacterString fallback

        Args:
            element: XML element that may contain PT_FreeText or CharacterString

        Returns:
            Extracted text, or empty string if not found
        """
        if element is None:
            return ""

        free_text = element.find(f".//{_ns('lan')}PT_FreeText")
        if free_text is not None:
            # Try preferred locales first
            for locale_code in ["DE", "EN", "FR", "IT", "RM"]:
                for text_group in free_text.findall(f".//{_ns('lan')}textGroup"):
                    loc_string = text_group.find(f".//{_ns('lan')}LocalisedCharacterString")
                    if loc_string is not None:
                        locale = loc_string.get("locale", "").lstrip("#")
                        if locale == locale_code and loc_string.text:
                            return loc_string.text

            # Fallback to first available
            for text_group in free_text.findall(f".//{_ns('lan')}textGroup"):
                loc_string = text_group.find(f".//{_ns('lan')}LocalisedCharacterString")
                if loc_string is not None and loc_string.text:
                    return loc_string.text

        # Fallback to CharacterString
        char_string = element.find(f".//{_ns('gco')}CharacterString")
        if char_string is not None and char_string.text:
            return char_string.text

        return ""

    @staticmethod
    def extract_metadata_dates_from_xml(
        root_elem: Optional[ET.Element],
    ) -> Tuple[Optional[str], Optional[str]]:
        """Extract creation and revision dates from metadata root element.

        Args:
            root_elem: Root metadata element (CHE_MD_Metadata)

        Returns:
            Tuple of (creation_date, revision_date) as ISO strings or None
        """
        creation_date = None
        revision_date = None

        if root_elem is None:
            return creation_date, revision_date

        try:
            # Extract creation date
            date_created = root_elem.find(
                f".//{_ns('mdb')}dateInfo/{_ns('cit')}CI_Date/{_ns('cit')}date/{_ns('gco')}DateTime"
            )
            if date_created is not None and date_created.text:
                creation_date = date_created.text

            # Extract revision date
            for date_elem in root_elem.findall(f".//{_ns('mdb')}dateInfo/{_ns('cit')}CI_Date"):
                date_type = date_elem.find(f".//{_ns('cit')}dateType/{_ns('cit')}CI_DateTypeCode")
                if date_type is not None and date_type.get("codeListValue") == "revision":
                    date_value = date_elem.find(f".//{_ns('cit')}date/{_ns('gco')}DateTime")
                    if date_value is not None and date_value.text:
                        revision_date = date_value.text
                        break
        except Exception as e:
            print(f"[Extract Metadata Dates] Error: {e}")

        return creation_date, revision_date

    @staticmethod
    def extract_subtopic_from_xml(identification_elem: Optional[ET.Element]) -> Optional[str]:
        """Extract subtopic category code from identification element.

        Args:
            identification_elem: MD_DataIdentification element

        Returns:
            Subtopic code or None if not found
        """
        if identification_elem is None:
            return None

        try:
            topic_elem = identification_elem.find(
                f".//{_ns('mri')}topicCategory/{_ns('mri')}MD_TopicCategoryCode"
            )
            if topic_elem is not None and topic_elem.text:
                return topic_elem.text
        except Exception as e:
            print(f"[Extract Subtopic] Error: {e}")

        return None

    @staticmethod
    def extract_keywords_from_xml(identification_elem: Optional[ET.Element]) -> list:
        """Extract keyword groups from identification element.

        Each group contains: keywords (list), thesaurus_name, thesaurus_anchor

        Args:
            identification_elem: MD_DataIdentification element

        Returns:
            List of keyword group dicts
        """
        keyword_groups = []

        if identification_elem is None:
            return keyword_groups

        try:
            for kw_group in identification_elem.findall(
                f".//{_ns('mri')}descriptiveKeywords/{_ns('mri')}MD_Keywords"
            ):
                thesaurus_name = ""
                thesaurus_anchor = ""

                # Extract thesaurus name and anchor
                thesaurus_elem = kw_group.find(
                    f".//{_ns('mri')}thesaurusName/{_ns('cit')}CI_Citation/{_ns('cit')}title/{_ns('gcx')}Anchor"
                )
                if thesaurus_elem is not None:
                    thesaurus_name = thesaurus_elem.text or ""
                    thesaurus_anchor = thesaurus_elem.get(f"{_ns('xlink')}href", "")

                # Extract keywords
                keywords = []
                for kw_elem in kw_group.findall(f".//{_ns('mri')}keyword"):
                    kw_text = ""
                    char_string = kw_elem.find(f".//{_ns('gco')}CharacterString")
                    if char_string is not None and char_string.text:
                        kw_text = char_string.text
                    if kw_text:
                        keywords.append(kw_text)

                if keywords:
                    keyword_groups.append(
                        {
                            "keywords": keywords,
                            "thesaurus_name": thesaurus_name,
                            "thesaurus_anchor": thesaurus_anchor,
                        }
                    )
        except Exception as e:
            print(f"[Extract Keywords] Error: {e}")

        return keyword_groups

    @staticmethod
    def extract_legal_constraints_from_xml(identification_elem: Optional[ET.Element]) -> list:
        """Extract legal constraints (conditions) from identification element.

        Args:
            identification_elem: MD_DataIdentification element

        Returns:
            List of condition strings
        """
        conditions = []

        if identification_elem is None:
            return conditions

        try:
            for constraint in identification_elem.findall(
                f".//{_ns('mri')}resourceConstraints/{_ns('mco')}MD_LegalConstraints/{_ns('mco')}otherConstraints"
            ):
                char_string = constraint.find(f".//{_ns('gco')}CharacterString")
                if char_string is not None and char_string.text:
                    conditions.append(char_string.text)
        except Exception as e:
            print(f"[Extract Legal Constraints] Error: {e}")

        return conditions

    @staticmethod
    def extract_online_resources_from_xml(root_elem: Optional[ET.Element]) -> list:
        """Extract online resources from distribution info element.

        Args:
            root_elem: Root metadata element

        Returns:
            List of resource dicts with url, protocol, name, description
        """
        resources = []

        if root_elem is None:
            return resources

        try:
            for online in root_elem.findall(
                f".//{_ns('mrd')}distributionInfo/{_ns('mrd')}MD_Distribution/{_ns('mrd')}transferOptions/{_ns('mrd')}MD_DigitalTransferOptions/{_ns('mrd')}onLine/{_ns('cit')}CI_OnlineResource"
            ):
                url = ""
                protocol = ""
                name = ""
                description = ""

                url_elem = online.find(f".//{_ns('cit')}linkage/{_ns('gco')}CharacterString")
                if url_elem is not None:
                    url = url_elem.text or ""

                protocol_elem = online.find(f".//{_ns('cit')}protocol/{_ns('gco')}CharacterString")
                if protocol_elem is not None:
                    protocol = protocol_elem.text or ""

                name_elem = online.find(f".//{_ns('cit')}name/{_ns('gco')}CharacterString")
                if name_elem is not None:
                    name = name_elem.text or ""

                desc_elem = online.find(f".//{_ns('cit')}description/{_ns('gco')}CharacterString")
                if desc_elem is not None:
                    description = desc_elem.text or ""

                if url:
                    resources.append(
                        {
                            "url": url,
                            "protocol": protocol,
                            "name": name,
                            "description": description,
                        }
                    )
        except Exception as e:
            print(f"[Extract Online Resources] Error: {e}")

        return resources

    @staticmethod
    def extract_associated_resources_from_xml(identification_elem: Optional[ET.Element]) -> list:
        """Extract associated resources from identification element.

        Args:
            identification_elem: MD_DataIdentification element

        Returns:
            List of associated resource dicts
        """
        associated = []

        if identification_elem is None:
            return associated

        try:
            for assoc in identification_elem.findall(
                f".//{_ns('mri')}associatedResource/{_ns('mri')}MD_AssociatedResource"
            ):
                reference = ""
                ref_type = ""

                name_elem = assoc.find(f".//{_ns('mcc')}code/{_ns('gco')}CharacterString")
                if name_elem is not None:
                    reference = name_elem.text or ""

                type_elem = assoc.find(
                    f".//{_ns('mri')}associationType/{_ns('mri')}DS_AssociationTypeCode"
                )
                if type_elem is not None:
                    ref_type = type_elem.get("codeListValue", "")

                if reference:
                    associated.append(
                        {
                            "reference": reference,
                            "type": ref_type,
                        }
                    )
        except Exception as e:
            print(f"[Extract Associated Resources] Error: {e}")

        return associated

    @staticmethod
    def extract_basic_geodata_from_xml(root_elem: Optional[ET.Element]) -> Optional[str]:
        """Extract basic geodata level from metadata element.

        Args:
            root_elem: Root metadata element

        Returns:
            Basic geodata level code or None
        """
        if root_elem is None:
            return None

        try:
            basic_geodata = root_elem.find(
                f".//{_ns('che')}basicGeodataLevel/{_ns('che')}basicGeodataLevelCode"
            )
            if basic_geodata is not None:
                return basic_geodata.get("codeListValue")
        except Exception as e:
            print(f"[Extract Basic Geodata] Error: {e}")

        return None

    @staticmethod
    def extract_extent_from_xml(root_elem: Optional[ET.Element]) -> Optional[ET.Element]:
        """Extract extent element from metadata root.

        Args:
            root_elem: Root metadata element

        Returns:
            EX_Extent element or None
        """
        if root_elem is None:
            return None

        try:
            return root_elem.find(f".//{_ns('gex')}EX_Extent")
        except Exception as e:
            print(f"[Extract Extent] Error: {e}")

        return None

    @staticmethod
    def extract_pt_freetext(element: Optional[ET.Element]) -> Dict[str, str]:
        """Extract multilingual text from PT_FreeText element.

        Args:
            element: Parent element containing PT_FreeText

        Returns:
            Dict mapping language codes to text values
        """
        result = {}

        if element is None:
            return result

        try:
            # Try to get CharacterString (default)
            char_string = element.find(f".//{_ns('gco')}CharacterString")
            if char_string is not None and char_string.text:
                result["default"] = char_string.text

            # Extract PT_FreeText localized versions
            free_text = element.find(f".//{_ns('lan')}PT_FreeText")
            if free_text is not None:
                for text_group in free_text.findall(f".//{_ns('lan')}textGroup"):
                    loc_string = text_group.find(f".//{_ns('lan')}LocalisedCharacterString")
                    if loc_string is not None and loc_string.text:
                        locale = loc_string.get("locale", "").lstrip("#")
                        if locale:
                            result[locale.lower()] = loc_string.text
        except Exception as e:
            print(f"[Extract PT_FreeText] Error: {e}")

        return result
