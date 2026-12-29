"""Contact Manager - Centralized contact search, extraction, and XML building.

Provides contact-related functionality:
- Search contacts via GeoNetwork API
- Extract contact information from subtemplates
- Extract CI_Responsibility from XML
- Build CI_Responsibility XML elements
"""

import json
from xml.etree import ElementTree as ET
from typing import Dict, Tuple, Optional, Any

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QListWidgetItem

from ..api.subtemplates_service import SubtemplatesService
from ..constants import NAMESPACES
from .xlink_href_builder import XLinkHrefBuilder


def _ns(prefix: str) -> str:
    """Build namespace-qualified tag prefix for XPath.

    Args:
        prefix: Namespace prefix (e.g., 'che', 'mri')

    Returns:
        Namespace string with braces for XPath (e.g., '{http://geocat.ch/che}')
    """
    return "{" + NAMESPACES[prefix] + "}"


class ContactManager:
    """Manager for contact search and extraction."""

    def __init__(self, translation_manager=None, subtemplates_service=None):
        """
        Initialize contact manager.

        Args:
            translation_manager: Optional TranslationManager for translations
        """
        self.translation_manager = translation_manager
        self.subtemplates_service = subtemplates_service or SubtemplatesService()

    # ========== Contact Search ==========

    def search_contacts_formatted(self, search_term: str) -> Tuple[bool, list, str]:
        """
        Search for contact subtemplates with UI-friendly formatting.

        Args:
            search_term: Search query term

        Returns:
            Tuple of (success: bool, results: list, error_message: str)
        """
        if not search_term.strip():
            return False, [], "Please enter a search term"

        success, formatted_results, error_msg = self.subtemplates_service.search_contacts_formatted(
            search_term=search_term, extract_resource_title_func=self.extract_resource_title_object
        )

        return success, formatted_results, error_msg

    def format_contact_for_listwidget(self, contact_dict: Dict) -> QListWidgetItem:
        """
        Format contact result for display in QListWidget.

        Args:
            contact_dict: Contact dict from search_contacts_formatted

        Returns:
            QListWidgetItem with contact data stored in UserRole
        """
        item = QListWidgetItem(contact_dict["display_text"])
        item.setData(
            Qt.UserRole,
            json.dumps(
                {
                    "uuid": contact_dict["uuid"],
                    "name": contact_dict["org_name"],
                    "contact_person": contact_dict["contact_person"],
                    "email": contact_dict["email"],
                    "org": contact_dict["org_name"],
                    "multilingual": json.dumps(contact_dict["multilingual_org"]),
                    "multilingual_org": json.dumps(contact_dict["multilingual_org"]),
                }
            ),
        )
        return item

    # ========== Resource Title Object Processing ==========

    def extract_resource_title_object(self, resource_obj: Dict) -> Tuple[Dict, Optional[str]]:
        """
        Extract multilingual organization and contact person names from resourceTitleObject.

        Format: "Organization Name (Contact Person)" or just "Organization Name"

        Args:
            resource_obj: resourceTitleObject dict from API

        Returns:
            Tuple of (multilingual_org_dict, contact_person_name_or_none)
        """
        multilingual_org = {}
        contact_person = None

        # Map lang keys to 2-letter codes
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
                # Remove " - Subtemplate" suffix if present
                if isinstance(value, str):
                    value = value.replace(" - Subtemplate", "").strip()

                # Extract contact person (in parentheses) - use English version if available
                if lang_code == "en" and "(" in value and ")" in value:
                    # Extract from first occurrence (all languages should have same person)
                    try:
                        contact_person = value.split("(")[1].split(")")[0].strip()
                    except (IndexError, AttributeError):
                        pass

                # Extract organization part (before parenthesis if present)
                if "(" in value:
                    value = value.split("(")[0].strip()
                if value:
                    multilingual_org[lang_code] = value

        return multilingual_org, contact_person

    # ========== CI_Responsibility Extraction ==========

    def extract_ci_responsibility_from_subtemplate(
        self, subtemplate_xml: str
    ) -> Optional[ET.Element]:
        """
        Extract CI_Responsibility element from subtemplate XML.

        Args:
            subtemplate_xml: XML string of subtemplate

        Returns:
            CI_Responsibility element, or None if not found
        """
        try:
            subtemplate_root = ET.fromstring(subtemplate_xml.encode("utf-8"))

            # Check if root itself is CI_Responsibility (most common case)
            if "CI_Responsibility" in subtemplate_root.tag:
                return subtemplate_root

            # Otherwise search for it
            ci_resp_elem = subtemplate_root.find(f".//{_ns('cit')}CI_Responsibility")
            if ci_resp_elem is None:
                # Try without namespace
                ci_resp_elem = subtemplate_root.find(".//CI_Responsibility")

            return ci_resp_elem
        except Exception as e:
            print(f"[Contact Manager] Error extracting CI_Responsibility: {e}")
            return None

    def extract_ci_responsibility_from_xml(
        self, ci_resp_elem: ET.Element, contact_type: str, _translation_manager=None
    ) -> Dict[str, Any]:
        """
        Extract contact information from CI_Responsibility XML element.

        Args:
            ci_resp_elem: XML element containing CI_Responsibility
            contact_type: Type of contact ('pointOfContact', 'owner', etc.)
            translation_manager: Optional TranslationManager

        Returns:
            Dict with 'name', 'email', 'role', 'multilingual_names'
        """
        contact_data = {
            "name": "",
            "individual_name": "",
            "organisation": "",
            "email": "",
            "role": contact_type,
            "multilingual_names": {},
            "multilingual_organisation": {},
        }

        try:
            # Extract role
            role_elem = ci_resp_elem.find(f".//{_ns('cit')}CI_RoleCode")
            if role_elem is not None:
                contact_data["role"] = role_elem.get("codeListValue", contact_type)

            # Extract organization name
            # Structure: CI_Responsibility → party → CHE_CI_Organisation → name
            org_name_elem = ci_resp_elem.find(
                f"./{_ns('cit')}party/{_ns('che')}CHE_CI_Organisation/{_ns('cit')}name"
            )
            if org_name_elem is None:
                # Fallback: search anywhere (in case of different structure)
                org_name_elem = ci_resp_elem.find(f".//{_ns('cit')}name")

            if org_name_elem is not None:
                # Try to get multilingual names - PT_FreeText might be there instead of CharacterString
                pt_freetext = org_name_elem.find(f"./{_ns('lan')}PT_FreeText")
                if pt_freetext is not None:
                    # Try to extract from PT_FreeText first (multilingual)
                    for text_group in pt_freetext.findall(f"./{_ns('lan')}textGroup"):
                        locale_string = text_group.find(f"./{_ns('lan')}LocalisedCharacterString")
                        if locale_string is not None and locale_string.text:
                            # For now, use first available as default name
                            if not contact_data["organisation"]:
                                contact_data["organisation"] = locale_string.text
                                print(
                                    f"[ContactMgr] Extracted organisation from PT_FreeText: {contact_data['organisation']}"
                                )

                            # Map locale to language code
                            locale = locale_string.get("locale", "")
                            if locale:
                                lang_map = {
                                    "#DE": "de",
                                    "#FR": "fr",
                                    "#IT": "it",
                                    "#EN": "en",
                                    "#RM": "rm",
                                }
                                lang_code = lang_map.get(locale.upper(), locale.lower())
                                contact_data["multilingual_organisation"][
                                    lang_code
                                ] = locale_string.text
                                print(
                                    f"[ContactMgr] Extracted {lang_code} organisation from PT_FreeText: {locale_string.text}"
                                )

                # Also try direct CharacterString (non-multilingual)
                char_string = org_name_elem.find(f"./{_ns('gco')}CharacterString")
                if char_string is not None and char_string.text:
                    contact_data["organisation"] = char_string.text
                    print(
                        f"[ContactMgr] Extracted organisation from CharacterString: {contact_data['organisation']}"
                    )
                elif not contact_data["organisation"]:
                    print(
                        "[ContactMgr] No CharacterString or PT_FreeText found under org_name_elem"
                    )
            else:
                print(
                    "[ContactMgr] Could not find org_name_elem at: party/CHE_CI_Organisation/name"
                )

            # Extract individual name (contact person)
            # Structure: CI_Responsibility → party → CHE_CI_Organisation → individual → CI_Individual → name
            # Also try: CI_Responsibility → party → CI_Individual → name
            individual_name_elem = ci_resp_elem.find(
                f"./{_ns('cit')}party/{_ns('che')}CHE_CI_Organisation/{_ns('cit')}individual/{_ns('cit')}CI_Individual/{_ns('cit')}name"
            )
            if individual_name_elem is None:
                # Try alternate structure (old: direct individualName element)
                individual_name_elem = ci_resp_elem.find(
                    f"./{_ns('cit')}party/{_ns('che')}CHE_CI_Organisation/{_ns('cit')}individualName"
                )
            if individual_name_elem is None:
                # Try alternate structure (CI_Individual directly)
                individual_name_elem = ci_resp_elem.find(
                    f"./{_ns('cit')}party/{_ns('cit')}CI_Individual/{_ns('cit')}name"
                )

            if individual_name_elem is not None:
                # Extract individual name (usually CharacterString, can be PT_FreeText)
                pt_freetext = individual_name_elem.find(f"./{_ns('lan')}PT_FreeText")
                if pt_freetext is not None:
                    # Multilingual individual name
                    for text_group in pt_freetext.findall(f"./{_ns('lan')}textGroup"):
                        locale_string = text_group.find(f"./{_ns('lan')}LocalisedCharacterString")
                        if locale_string is not None and locale_string.text:
                            if not contact_data["individual_name"]:
                                contact_data["individual_name"] = locale_string.text
                                print(
                                    f"[ContactMgr] Extracted individual name from PT_FreeText: {contact_data['individual_name']}"
                                )

                            locale = locale_string.get("locale", "")
                            if locale:
                                lang_map = {
                                    "#DE": "de",
                                    "#FR": "fr",
                                    "#IT": "it",
                                    "#EN": "en",
                                    "#RM": "rm",
                                }
                                lang_code = lang_map.get(locale.upper(), locale.lower())
                                contact_data["multilingual_names"][lang_code] = locale_string.text
                                print(
                                    f"[ContactMgr] Extracted {lang_code} individual name from PT_FreeText: {locale_string.text}"
                                )

                # Also try direct CharacterString
                char_string = individual_name_elem.find(f"./{_ns('gco')}CharacterString")
                if char_string is not None and char_string.text:
                    contact_data["individual_name"] = char_string.text
                    print(
                        f"[ContactMgr] Extracted individual name from CharacterString: {contact_data['individual_name']}"
                    )
                elif not contact_data["individual_name"]:
                    print(
                        "[ContactMgr] No CharacterString or PT_FreeText found for individual name"
                    )
            else:
                print("[ContactMgr] Could not find individual name element")

            # For backward compatibility, if no individual_name but organisation exists, use organisation as name
            if not contact_data["individual_name"] and contact_data["organisation"]:
                contact_data["name"] = contact_data["organisation"]
                contact_data["multilingual_names"] = contact_data[
                    "multilingual_organisation"
                ].copy()
                print(
                    f"[ContactMgr] Using organisation as name (no individual name found): {contact_data['name']}"
                )
            elif contact_data["individual_name"]:
                contact_data["name"] = contact_data["individual_name"]
                print(f"[ContactMgr] Using individual name: {contact_data['name']}")

            # Extract email - search deep since it's nested: party/CHE_CI_Organisation/contactInfo/CI_Contact/address/CI_Address/electronicMailAddress
            email_elem = ci_resp_elem.find(
                f".//{_ns('cit')}electronicMailAddress/{_ns('gco')}CharacterString"
            )
            if email_elem is not None and email_elem.text:
                contact_data["email"] = email_elem.text
                print(f"[ContactMgr] Extracted email: {contact_data['email']}")
            else:
                print(
                    f"[ContactMgr] Could not find email element at: .//{_ns('cit')}electronicMailAddress"
                )

        except Exception as e:
            print(f"[Contact Manager] Error extracting CI_Responsibility data: {e}")
            import traceback

            traceback.print_exc()

        return contact_data

    # ========== CI_Responsibility Building ==========

    def set_responsibility_role(self, ci_resp_elem: ET.Element, role: str) -> None:
        """
        Set the role in a CI_Responsibility element.

        Args:
            ci_resp_elem: XML element containing CI_Responsibility
            role: Role to set (e.g., 'pointOfContact', 'owner')
        """
        try:
            role_elem = ci_resp_elem.find(f"./{_ns('cit')}role/{_ns('cit')}CI_RoleCode")
            if role_elem is not None:
                role_elem.set("codeListValue", role)
                role_elem.text = role
                print(f"[Contact Manager] Set role to '{role}'")
            else:
                print("[Contact Manager] Warning: Could not find CI_RoleCode element")
        except Exception as e:
            print(f"[Contact Manager] Error setting role: {e}")

    def append_ci_responsibility(
        self,
        parent: ET.Element,
        tag_name: str,
        name: str,
        email: str,
        role: str,
        uuidref: Optional[str] = None,
        multilingual_names: Optional[Dict] = None,
        organisation: str = None,
        multilingual_organisation: Optional[Dict] = None,
    ) -> ET.Element:
        """
        Append CI_Responsibility element with optional multilingual name and organisation support.

        Args:
            parent: Parent XML element
            tag_name: Element tag name (mdb:contact or mri:pointOfContact)
            name: Primary individual name (contact person)
            email: Contact email
            role: Contact role (pointOfContact, owner, etc.)
            uuidref: Optional reference UUID
            multilingual_names: Optional dict of language->individual name mappings
            organisation: Optional organisation name
            multilingual_organisation: Optional dict of language->organisation name mappings

        Returns:
            Created responsibility element
        """

        def _q(prefix: str, name: str) -> str:
            """Build qualified name."""
            return "{{{}}}{}".format(NAMESPACES[prefix], name)

        responsibility = ET.SubElement(
            parent,
            _q("mdb", "contact") if tag_name == "mdb:contact" else _q("mri", "pointOfContact"),
        )
        if uuidref:
            responsibility.set(_q("xlink", "show"), "embed")
            # Build proper xlink:href URL for contact subtemplate
            href_url = XLinkHrefBuilder.build_contact_href(
                uuidref, process=f"cit:role/cit:CI_RoleCode/@codeListValue~{role}"
            )
            responsibility.set(_q("xlink", "href"), href_url)

        ci = ET.SubElement(responsibility, _q("cit", "CI_Responsibility"))
        role_element = ET.SubElement(ci, _q("cit", "role"))
        role_code = ET.SubElement(role_element, _q("cit", "CI_RoleCode"))
        role_code.set(
            "codeList",
            "https://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_RoleCode",
        )
        role_code.set("codeListValue", role)
        role_code.text = role

        party = ET.SubElement(ci, _q("cit", "party"))
        org_element = ET.SubElement(
            party, _q("che", "CHE_CI_Organisation"), {_q("gco", "isoType"): "cit:CI_Organisation"}
        )

        # Add organisation name
        if organisation or multilingual_organisation:
            org_name_element = ET.SubElement(org_element, _q("cit", "name"))

            if multilingual_organisation and len(multilingual_organisation) > 0:
                org_name_element.set(_q("xsi", "type"), "lan:PT_FreeText_PropertyType")

                # Set default value
                default_org = (
                    multilingual_organisation.get("de")
                    or multilingual_organisation.get("fr")
                    or (
                        list(multilingual_organisation.values())[0]
                        if multilingual_organisation
                        else organisation
                    )
                )
                ET.SubElement(org_name_element, _q("gco", "CharacterString")).text = default_org

                # Add multilingual free text
                free_text = ET.SubElement(org_name_element, _q("lan", "PT_FreeText"))
                lang_to_uppercase = {"de": "DE", "fr": "FR", "it": "IT", "en": "EN", "rm": "RM"}

                for lang, uppercase_lang in lang_to_uppercase.items():
                    if lang in multilingual_organisation and multilingual_organisation[lang]:
                        locale_string = ET.SubElement(
                            free_text, _q("lan", "LocalisedCharacterString")
                        )
                        locale_string.set("locale", f"#{uppercase_lang}")
                        locale_string.text = multilingual_organisation[lang]
            else:
                # Simple text without multilingual
                ET.SubElement(org_name_element, _q("gco", "CharacterString")).text = organisation

        # Add individual name (contact person)
        if name or multilingual_names:
            individual_name_element = ET.SubElement(org_element, _q("cit", "individualName"))

            # Use multilingual data if available, otherwise use simple text
            if multilingual_names and len(multilingual_names) > 0:
                individual_name_element.set(_q("xsi", "type"), "lan:PT_FreeText_PropertyType")

                # Set default value
                default_value = (
                    multilingual_names.get("de")
                    or multilingual_names.get("fr")
                    or (list(multilingual_names.values())[0] if multilingual_names else name)
                )
                ET.SubElement(individual_name_element, _q("gco", "CharacterString")).text = (
                    default_value
                )

                # Add multilingual free text
                free_text = ET.SubElement(individual_name_element, _q("lan", "PT_FreeText"))
                lang_to_uppercase = {"de": "DE", "fr": "FR", "it": "IT", "en": "EN", "rm": "RM"}

                for lang, uppercase_lang in lang_to_uppercase.items():
                    if lang in multilingual_names and multilingual_names[lang]:
                        locale_string = ET.SubElement(
                            free_text, _q("lan", "LocalisedCharacterString")
                        )
                        locale_string.set("locale", f"#{uppercase_lang}")
                        locale_string.text = multilingual_names[lang]
            else:
                # Simple text without multilingual
                ET.SubElement(individual_name_element, _q("gco", "CharacterString")).text = name

        if email:
            contact_info = ET.SubElement(org_element, _q("cit", "contactInfo"))
            ci_contact = ET.SubElement(contact_info, _q("cit", "CI_Contact"))
            address = ET.SubElement(ci_contact, _q("cit", "address"))
            ci_address = ET.SubElement(address, _q("cit", "CI_Address"))
            electronic_mail = ET.SubElement(ci_address, _q("cit", "electronicMailAddress"))
            ET.SubElement(electronic_mail, _q("gco", "CharacterString")).text = email

        return responsibility
