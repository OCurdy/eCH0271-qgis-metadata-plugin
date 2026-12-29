"""Form population manager - Orchestrates population of dialog forms from various sources."""

import xml.etree.ElementTree as ET
from PyQt5.QtCore import QDate, QDateTime, Qt
from PyQt5.QtWidgets import QTableWidgetItem, QComboBox

from ..constants import NAMESPACES, ASSOCIATION_TYPES_CODES
from .xlink_href_builder import XLinkHrefBuilder


class FormPopulationManager:
    """Manager for populating dialog forms from XML and QGIS metadata sources."""

    @staticmethod
    def _ns(prefix: str) -> str:
        """Build namespace-qualified tag prefix for XPath.

        Args:
            prefix: Namespace prefix (e.g., 'che', 'mri')

        Returns:
            Namespace string with braces for XPath (e.g., '{http://geocat.ch/che}')
        """
        return "{" + NAMESPACES[prefix] + "}"

    @staticmethod
    def populate_form_from_xml(dialog, xml_string: str) -> None:
        """Parse eCH-0271 XML and populate form fields with ALL available data.

        Args:
            dialog: Dialog instance with form widgets
            xml_string: XML metadata as string
        """
        try:
            root = ET.fromstring(xml_string)

            # Clear existing form data
            dialog._clear_form()

            # Register namespaces
            for prefix, uri in NAMESPACES.items():
                ET.register_namespace(prefix, uri)

            # Extract identification section
            identification = root.find(
                f".//{FormPopulationManager._ns('che')}CHE_MD_DataIdentification"
            )
            if identification is None:
                identification = root.find(
                    f".//{FormPopulationManager._ns('mri')}MD_DataIdentification"
                )

            if identification is not None:
                # === CITATION SECTION ===
                citation_elem = identification.find(
                    f".//{FormPopulationManager._ns('mri')}citation/{FormPopulationManager._ns('cit')}CI_Citation"
                )
                if citation_elem is not None:
                    # Extract multilingual title
                    title_elem = citation_elem.find(f"./{FormPopulationManager._ns('cit')}title")
                    if title_elem is not None:
                        FormPopulationManager.extract_pt_freetext(
                            dialog, title_elem, dialog.title_fields
                        )

                    # Extract multilingual alternate title
                    alt_title_elem = citation_elem.find(
                        f"./{FormPopulationManager._ns('cit')}alternateTitle"
                    )
                    if alt_title_elem is not None:
                        FormPopulationManager.extract_pt_freetext(
                            dialog, alt_title_elem, dialog.alternate_title_fields
                        )

                    # Extract resource dates (creation and revision)
                    for date_info in citation_elem.findall(
                        f".//{FormPopulationManager._ns('cit')}CI_Date"
                    ):
                        date_elem = date_info.find(
                            f"./{FormPopulationManager._ns('cit')}date/{FormPopulationManager._ns('gco')}Date"
                        )
                        type_elem = date_info.find(
                            f"./{FormPopulationManager._ns('cit')}dateType/{FormPopulationManager._ns('cit')}CI_DateTypeCode"
                        )

                        if date_elem is not None and date_elem.text and type_elem is not None:
                            date_type = type_elem.get("codeListValue", "")
                            try:
                                if date_type == "creation":
                                    dialog.resource_creation_date.setDate(
                                        QDate.fromString(date_elem.text, "yyyy-MM-dd")
                                    )
                                elif date_type == "revision":
                                    dialog.resource_revision_date.setDate(
                                        QDate.fromString(date_elem.text, "yyyy-MM-dd")
                                    )
                            except Exception:
                                pass

                # === ABSTRACT ===
                abstract_elem = identification.find(
                    f".//{FormPopulationManager._ns('mri')}abstract"
                )
                if abstract_elem is not None:
                    FormPopulationManager.extract_pt_freetext(
                        dialog, abstract_elem, dialog.abstract_fields
                    )

                # === TOPIC CATEGORY ===
                topic_elem = identification.find(
                    f".//{FormPopulationManager._ns('mri')}topicCategory/{FormPopulationManager._ns('mri')}MD_TopicCategoryCode"
                )

                # === SUBTOPIC CATEGORY (eCH-0271 specific) ===
                default_subtopic = None
                subtopic_elem = identification.find(
                    f".//{FormPopulationManager._ns('che')}subTopicCategory/{FormPopulationManager._ns('che')}CHE_MD_SubTopicCategoryCode"
                )
                if subtopic_elem is not None and subtopic_elem.get("codeListValue"):
                    default_subtopic = subtopic_elem.get("codeListValue")

                # Populate topic and subtopic together
                if topic_elem is not None and topic_elem.text:
                    index = dialog.topic_category.findData(topic_elem.text)
                    if index >= 0:
                        dialog.topic_category.setCurrentIndex(index)
                        dialog.ui_helper.populate_subtopic_for_topic(
                            dialog.subtopic_category, topic_elem.text, default_subtopic
                        )

                # === MAINTENANCE FREQUENCY ===
                freq_elem = identification.find(
                    f".//{FormPopulationManager._ns('mri')}resourceMaintenance/{{http://geocat.ch/che}}CHE_MD_MaintenanceInformation/{FormPopulationManager._ns('mmi')}maintenanceAndUpdateFrequency/{FormPopulationManager._ns('mmi')}MD_MaintenanceFrequencyCode"
                )
                if freq_elem is None:
                    freq_elem = identification.find(
                        f".//{FormPopulationManager._ns('mri')}resourceMaintenance/{FormPopulationManager._ns('mmi')}MD_MaintenanceInformation/{FormPopulationManager._ns('mmi')}maintenanceAndUpdateFrequency/{FormPopulationManager._ns('mmi')}MD_MaintenanceFrequencyCode"
                    )

                if freq_elem is not None and freq_elem.get("codeListValue"):
                    code = freq_elem.get("codeListValue")
                    index = dialog.maintenance_frequency.findData(code)
                    if index >= 0:
                        dialog.maintenance_frequency.setCurrentIndex(index)

                # === STATUS ===
                status_elem = identification.find(
                    f".//{FormPopulationManager._ns('mri')}status/{FormPopulationManager._ns('mcc')}MD_ProgressCode"
                )
                if status_elem is not None and status_elem.get("codeListValue"):
                    code = status_elem.get("codeListValue")
                    index = dialog.status.findData(code)
                    if index >= 0:
                        dialog.status.setCurrentIndex(index)

            # === METADATA CONTACT ===
            contact_wrapper = root.find(f".//{FormPopulationManager._ns('mdb')}contact")
            if contact_wrapper is not None:
                # Extract UUID from xlink:href if present (may be a full URL or just UUID)
                xlink_href = contact_wrapper.get(f"{FormPopulationManager._ns('xlink')}href")

                contact_elem = contact_wrapper.find(
                    f"./{FormPopulationManager._ns('cit')}CI_Responsibility"
                )
                contact_data = None

                # Store UUID for later export
                if xlink_href:
                    # Extract UUID from href (handles both old UUID format and new URL format)
                    uuid = XLinkHrefBuilder.extract_uuid_from_href(xlink_href)
                    if uuid:
                        dialog.metadata_contact_subtemplate_uuid = uuid
                        # Try to fetch and restore the full subtemplate XML from GeoNetwork
                        try:
                            xml_text = dialog.subtemplates_service.get_subtemplate_xml(uuid)
                            if xml_text:
                                dialog.metadata_contact_subtemplate_xml = xml_text
                                # Parse the fetched subtemplate XML and extract from it
                                try:
                                    subtemplate_root = ET.fromstring(xml_text)
                                    contact_data = (
                                        dialog.contact_manager.extract_ci_responsibility_from_xml(
                                            subtemplate_root, "metadata"
                                        )
                                    )
                                except Exception as parse_err:
                                    print(
                                        f"[Populate Form] Warning: Could not parse fetched subtemplate: {parse_err}"
                                    )
                        except Exception as e:
                            print(
                                f"[Populate Form] Warning: Could not fetch metadata contact subtemplate: {e}"
                            )

                # If no subtemplate UUID or fetch failed, try embedded XML
                if not contact_data and contact_elem is not None:
                    contact_data = dialog.contact_manager.extract_ci_responsibility_from_xml(
                        contact_elem, "metadata"
                    )

                # Update metadata contact UI fields (even if only email exists)
                if contact_data:
                    # Determine the best individual name to display based on QGIS language
                    display_name = contact_data.get("individual_name", "") or contact_data.get(
                        "name", ""
                    )
                    if contact_data.get("multilingual_names"):
                        dialog.metadata_contact_multilingual = contact_data["multilingual_names"]
                        # Try to get the name in the current QGIS language
                        qgis_lang = (
                            dialog.translation_manager.get_current_language_code(
                                target_format="iso639-1"
                            )
                            if hasattr(dialog, "translation_manager")
                            else "en"
                        )
                        if qgis_lang in contact_data["multilingual_names"]:
                            display_name = contact_data["multilingual_names"][qgis_lang]
                        elif "fr" in contact_data["multilingual_names"]:
                            # Fallback to French if QGIS language not found
                            display_name = contact_data["multilingual_names"]["fr"]

                    if display_name:
                        dialog.metadata_contact_name.setText(display_name)
                    if contact_data.get("email"):
                        dialog.metadata_contact_email.setText(contact_data.get("email", ""))

                    # Determine the best organisation name to display based on QGIS language
                    display_org = contact_data.get("organisation", "")
                    if contact_data.get("multilingual_organisation"):
                        dialog.metadata_contact_multilingual_org = contact_data[
                            "multilingual_organisation"
                        ]
                        qgis_lang = (
                            dialog.translation_manager.get_current_language_code(
                                target_format="iso639-1"
                            )
                            if hasattr(dialog, "translation_manager")
                            else "en"
                        )
                        if qgis_lang in contact_data["multilingual_organisation"]:
                            display_org = contact_data["multilingual_organisation"][qgis_lang]
                        elif "fr" in contact_data["multilingual_organisation"]:
                            display_org = contact_data["multilingual_organisation"]["fr"]

                    if display_org:
                        dialog.metadata_contact_org.setText(display_org)

            # === RESOURCE POC & OWNER CONTACTS ===
            if identification is not None:
                FormPopulationManager.extract_contacts_by_role_from_xml(
                    dialog, identification, root
                )

            # === REFERENCE SYSTEM ===
            ref_system_elem = root.find(
                f".//{FormPopulationManager._ns('mrs')}MD_ReferenceSystem/{FormPopulationManager._ns('mrs')}referenceSystemIdentifier/{FormPopulationManager._ns('mcc')}MD_Identifier/{FormPopulationManager._ns('mcc')}code/{FormPopulationManager._ns('gco')}CharacterString"
            )
            if ref_system_elem is not None and ref_system_elem.text:
                dialog.reference_system.setText(ref_system_elem.text)

            # === METADATA DATES (creation & revision) ===
            FormPopulationManager.extract_metadata_dates_from_xml(dialog, root)
            dialog._update_metadata_info_display()

            # === KEYWORDS ===
            if identification is not None:
                FormPopulationManager.extract_keywords_from_xml(dialog, identification)

            # === LEGAL CONSTRAINTS ===
            if identification is not None:
                FormPopulationManager.extract_legal_constraints_from_xml(dialog, identification)

            # === ASSOCIATED RESOURCES ===
            if identification is not None:
                FormPopulationManager.extract_associated_resources_from_xml(dialog, identification)

            # === EXTENT ===
            FormPopulationManager.extract_extent_from_xml(dialog, root)

            # === ONLINE RESOURCES ===
            FormPopulationManager.extract_online_resources_from_xml(dialog, root)

            # === BASIC GEODATA ===
            FormPopulationManager.extract_basic_geodata_from_xml(dialog, root)

            dialog.ui_helper.show_info("successTitle", "loadedFromXml")

        except ET.ParseError as e:
            print(f"[Populate Form] XML Parse Error: {e}")
            dialog.ui_helper.show_error("parseErrorTitle", "parseErrorMsg", exc=str(e))

    @staticmethod
    def populate_form_from_qgis_metadata(dialog) -> None:
        """Populate form from QGIS native metadata.

        Extracts:
        - Title and abstract (multilingual when possible)
        - Keywords
        - Contacts (metadata contact, POC, owner)
        - Extent (spatial and temporal)
        - Categories
        - Identifier (UUID)

        Args:
            dialog: Dialog instance with form widgets and layer reference
        """
        try:
            if not dialog.layer:
                return

            qgis_meta = dialog.layer.metadata()

            # 1. TITLE - Populate in DE by default
            title = qgis_meta.title()
            if title and title.strip():
                dialog.title_fields["DE"].setText(title)

            # 2. ABSTRACT - Populate in DE by default
            abstract = qgis_meta.abstract()
            if abstract and abstract.strip():
                dialog.abstract_fields["DE"].setPlainText(abstract)

            # 3. CONTACTS - Extract from QGIS metadata
            contacts = qgis_meta.contacts()
            if contacts and len(contacts) > 0:
                contact_count = 0
                for contact in contacts:
                    name = ""
                    email = ""
                    org = ""

                    try:
                        if hasattr(contact, "name") and callable(contact.name):
                            name = contact.name() or ""
                    except Exception:
                        pass

                    try:
                        if hasattr(contact, "organization") and callable(contact.organization):
                            org = contact.organization() or ""
                    except Exception:
                        pass

                    try:
                        if hasattr(contact, "emails") and callable(contact.emails):
                            emails_list = contact.emails()
                            if emails_list:
                                email = (
                                    emails_list[0]
                                    if isinstance(emails_list, (list, tuple))
                                    else str(emails_list)
                                )
                    except Exception:
                        pass

                    # Populate first two contacts: POC and Owner
                    if contact_count == 0 and name:
                        dialog.resource_poc_name.setText(name)
                        if email:
                            dialog.resource_poc_email.setText(email)
                        if org:
                            dialog.resource_poc_org.setText(org)
                        contact_count += 1
                    elif contact_count == 1 and name:
                        dialog.resource_owner_name.setText(name)
                        if email:
                            dialog.resource_owner_email.setText(email)
                        if org:
                            dialog.resource_owner_org.setText(org)
                        contact_count += 1

                    # Also populate metadata contact if no POC
                    if contact_count == 0 and name:
                        dialog.metadata_contact_name.setText(name)
                        if email:
                            dialog.metadata_contact_email.setText(email)
                        if org:
                            dialog.metadata_contact_org.setText(org)

            # 4. EXTENT - Extract spatial and temporal bounds
            extent = qgis_meta.extent()
            if extent:
                if hasattr(extent, "spatialExtents") and callable(extent.spatialExtents):
                    try:
                        spatial = extent.spatialExtents()
                        if spatial:
                            for spatial_ext in spatial:
                                if hasattr(spatial_ext, "bounds"):
                                    pass
                    except Exception:
                        pass

                if hasattr(extent, "temporalExtents") and callable(extent.temporalExtents):
                    try:
                        temporal = extent.temporalExtents()
                        if temporal:
                            pass
                    except Exception:
                        pass

            # 5. KEYWORDS - Extract and populate in table
            keywords_list = qgis_meta.keywords()
            if keywords_list:
                for kw_item in keywords_list:
                    try:
                        if isinstance(kw_item, dict):
                            vocab = kw_item.get("vocabulary", "default")
                            kw_strings = kw_item.get("keywords", [])

                            for kw in kw_strings:
                                if kw and isinstance(kw, str):
                                    dialog._add_keyword_row(kw, vocab)
                        elif isinstance(kw_item, str):
                            dialog._add_keyword_row(kw_item, "default")
                    except Exception:
                        pass

            # 6. TOPIC CATEGORY - Try to populate
            try:
                if hasattr(qgis_meta, "categories") and callable(qgis_meta.categories):
                    categories = qgis_meta.categories()
                    if categories:
                        for cat in categories:
                            index = dialog.topic_category.findData(cat)
                            if index >= 0:
                                dialog.topic_category.setCurrentIndex(index)
                                break
            except Exception:
                pass

            # 7. IDENTIFIER - Extract UUID if available
            try:
                if hasattr(qgis_meta, "identifier") and callable(qgis_meta.identifier):
                    identifier = qgis_meta.identifier()
                    if identifier:
                        pass
            except Exception:
                pass

            # 8. EXTENT DESCRIPTION
            extent_desc = ""
            if dialog.layer:
                extent_desc = f"Layer: {dialog.layer.name()}"
                if dialog.layer.crs() and dialog.layer.crs().isValid():
                    extent_desc += f" (CRS: {dialog.layer.crs().authid()})"

            if extent_desc:
                dialog.extent_description.setText(extent_desc)

        except Exception as e:
            print(f"Error populating from QGIS metadata: {e}")

    # ===== XML EXTRACTION METHODS =====
    # These static methods extract and populate specific form fields from XML

    @staticmethod
    def extract_metadata_dates_from_xml(dialog, root_elem) -> None:
        """Extract metadata UUID, creation and revision dates from XML elements.

        Args:
            dialog: Dialog instance with metadata_uuid, metadata_creation_date, metadata_revision_date attributes
            root_elem: Root XML element
        """
        try:
            if root_elem is None:
                return

            # Extract metadata UUID (may override the one from _recover_or_create_uuid if XML exists)
            uuid_elem = root_elem.find(
                f".//{FormPopulationManager._ns('mdb')}metadataIdentifier/{FormPopulationManager._ns('mcc')}MD_Identifier/{FormPopulationManager._ns('mcc')}code/{FormPopulationManager._ns('gco')}CharacterString"
            )
            if uuid_elem is not None and uuid_elem.text:
                dialog.metadata_uuid = uuid_elem.text
                print(f"[Metadata Dates] Loaded UUID from XML: {dialog.metadata_uuid}")

            # Find all dateInfo elements
            creation_found = False
            revision_found = False

            for date_info in root_elem.findall(
                f".//{FormPopulationManager._ns('mdb')}dateInfo/{FormPopulationManager._ns('cit')}CI_Date"
            ):
                # Get date value
                date_elem = date_info.find(
                    f"./{FormPopulationManager._ns('cit')}date/{FormPopulationManager._ns('gco')}DateTime"
                )
                if date_elem is None:
                    date_elem = date_info.find(
                        f"./{FormPopulationManager._ns('cit')}date/{FormPopulationManager._ns('gco')}Date"
                    )

                date_value = date_elem.text if date_elem is not None else None
                if not date_value:
                    continue

                # Get date type
                type_elem = date_info.find(
                    f"./{FormPopulationManager._ns('cit')}dateType/{FormPopulationManager._ns('cit')}CI_DateTypeCode"
                )
                date_type = type_elem.get("codeListValue") if type_elem is not None else ""

                # Parse and set appropriate date
                try:
                    # Remove 'Z' suffix if present
                    date_str = date_value.rstrip("Z")
                    dt = QDateTime.fromString(date_str, Qt.ISODate)

                    if date_type == "creation" and not creation_found:
                        dialog.metadata_creation_date = dt
                        creation_found = True
                        print(f"[Metadata Dates] Loaded creation date from XML: {date_value}")
                    elif date_type == "revision" and not revision_found:
                        dialog.metadata_revision_date = dt
                        revision_found = True
                        print(f"[Metadata Dates] Loaded revision date from XML: {date_value}")
                except (TypeError, ValueError):
                    pass

        except Exception as e:
            print(f"Error extracting metadata dates: {e}")

    @staticmethod
    def extract_subtopic_from_xml(dialog, identification_elem) -> None:
        """Extract subtopic category from eCH-0271 specific element.

        Args:
            dialog: Dialog instance with subtopic_category widget
            identification_elem: MD_DataIdentification element
        """
        try:
            if identification_elem is None:
                return

            subtopic_elem = identification_elem.find(
                f".//{FormPopulationManager._ns('che')}subTopicCategory/{FormPopulationManager._ns('che')}CHE_MD_SubTopicCategoryCode"
            )
            if subtopic_elem is not None and subtopic_elem.get("codeListValue"):
                code = subtopic_elem.get("codeListValue")
                index = dialog.subtopic_category.findData(code)
                if index >= 0:
                    dialog.subtopic_category.setCurrentIndex(index)

        except Exception as e:
            print(f"Error extracting subtopic category: {e}")

    @staticmethod
    def extract_contacts_by_role_from_xml(dialog, identification_elem, _root_elem) -> None:
        """Extract contacts (POC and Owner) by their role attribute.

        Both POC and Owner are stored as pointOfContact elements, differentiated by role:
        - mri:pointOfContact with CI_RoleCode='pointOfContact' -> POC (take first)
        - mri:pointOfContact with CI_RoleCode='owner' -> Owner (take first)

        Args:
            dialog: Dialog instance with contact_manager
            identification_elem: MD_DataIdentification element
            root_elem: Root XML element (for metadata contact)
        """
        try:
            if identification_elem is None:
                print("[Extract Contacts] identification_elem is None")
                return

            poc_found = False
            owner_found = False

            # Find all pointOfContact elements (the wrapper, not CI_Responsibility inside)
            poc_wrappers = identification_elem.findall(
                f"./{FormPopulationManager._ns('mri')}pointOfContact"
            )
            print(f"[Extract Contacts] Found {len(poc_wrappers)} pointOfContact wrapper elements")

            for poc_wrapper in poc_wrappers:
                # Extract UUID from xlink:href if present (may be a full URL or just UUID)
                xlink_href = poc_wrapper.get(f"{FormPopulationManager._ns('xlink')}href")
                print(f"[Extract Contacts] pointOfContact xlink:href={xlink_href}")

                # Find CI_Responsibility inside this wrapper
                poc_elem = poc_wrapper.find(
                    f"./{FormPopulationManager._ns('cit')}CI_Responsibility"
                )
                if poc_elem is None:
                    print("[Extract Contacts] No CI_Responsibility found in pointOfContact")
                    continue

                # Get the role from embedded XML
                role_elem = poc_elem.find(
                    f"./{FormPopulationManager._ns('cit')}role/{FormPopulationManager._ns('cit')}CI_RoleCode"
                )
                role = role_elem.get("codeListValue") if role_elem is not None else ""
                print(f"[Extract Contacts] Processing contact with role='{role}'")

                contact_data = None

                # For UUID-based contacts, try to fetch and extract from subtemplate first
                if xlink_href:
                    # Extract UUID from href (handles both old UUID format and new URL format)
                    uuid = XLinkHrefBuilder.extract_uuid_from_href(xlink_href)
                    if uuid:
                        try:
                            xml_text = dialog.subtemplates_service.get_subtemplate_xml(uuid)
                            if xml_text:
                                dialog_attr = None
                                if role == "pointOfContact" and not poc_found:
                                    dialog_attr = "resource_poc_subtemplate_xml"
                                    dialog.resource_poc_subtemplate_uuid = uuid
                                elif role == "owner" and not owner_found:
                                    dialog_attr = "resource_owner_subtemplate_xml"
                                    dialog.resource_owner_subtemplate_uuid = uuid

                                if dialog_attr:
                                    setattr(dialog, dialog_attr, xml_text)
                                    print(
                                        f"[Extract Contacts] Fetched {role} subtemplate XML ({len(xml_text)} chars)"
                                    )
                                    # Parse and extract from subtemplate
                                    try:
                                        subtemplate_root = ET.fromstring(xml_text)
                                        contact_data = dialog.contact_manager.extract_ci_responsibility_from_xml(
                                            subtemplate_root, role
                                        )
                                        print(
                                            f"[Extract Contacts] Extracted {role} data from subtemplate: {contact_data}"
                                        )
                                    except Exception as parse_err:
                                        print(
                                            f"[Extract Contacts] Warning: Could not parse {role} subtemplate: {parse_err}"
                                        )
                        except Exception as fetch_err:
                            print(
                                f"[Extract Contacts] Warning: Could not fetch {role} subtemplate: {fetch_err}"
                            )

                # If no subtemplate data or fetch failed, fall back to embedded XML
                if not contact_data:
                    print(
                        f"[Extract Contacts] No subtemplate UUID/data for {role}, using embedded XML"
                    )
                    contact_data = dialog.contact_manager.extract_ci_responsibility_from_xml(
                        poc_elem, role
                    )
                    print(
                        f"[Extract Contacts] Extracted {role} data from embedded XML: {contact_data}"
                    )

                # Extract based on role - take first of each type
                if role == "pointOfContact" and not poc_found:
                    if contact_data:  # Changed from: if contact_data and contact_data.get('name')
                        # Update resource POC UI fields (even if only email exists)
                        # Determine the best individual name to display based on QGIS language
                        display_name = contact_data.get("individual_name", "") or contact_data.get(
                            "name", ""
                        )
                        if contact_data.get("multilingual_names"):
                            dialog.resource_poc_multilingual = contact_data["multilingual_names"]
                            # Try to get the name in the current QGIS language
                            qgis_lang = (
                                dialog.translation_manager.get_current_language_code(
                                    target_format="iso639-1"
                                )
                                if hasattr(dialog, "translation_manager")
                                else "en"
                            )
                            if qgis_lang in contact_data["multilingual_names"]:
                                display_name = contact_data["multilingual_names"][qgis_lang]
                                print(
                                    f"[Populate] Using {qgis_lang} individual name for POC: {display_name}"
                                )
                            elif "fr" in contact_data["multilingual_names"]:
                                # Fallback to French if QGIS language not found
                                display_name = contact_data["multilingual_names"]["fr"]
                                print(
                                    f"[Populate] Using fallback fr individual name for POC: {display_name}"
                                )

                        if display_name:
                            dialog.resource_poc_name.setText(display_name)
                            print(f"[Populate] Loaded resource POC name: {display_name}")

                        # Determine the best organisation name to display based on QGIS language
                        display_org = contact_data.get("organisation", "")
                        if contact_data.get("multilingual_organisation"):
                            dialog.resource_poc_multilingual_org = contact_data[
                                "multilingual_organisation"
                            ]
                            qgis_lang = (
                                dialog.translation_manager.get_current_language_code(
                                    target_format="iso639-1"
                                )
                                if hasattr(dialog, "translation_manager")
                                else "en"
                            )
                            if qgis_lang in contact_data["multilingual_organisation"]:
                                display_org = contact_data["multilingual_organisation"][qgis_lang]
                                print(
                                    f"[Populate] Using {qgis_lang} organisation for POC: {display_org}"
                                )
                            elif "fr" in contact_data["multilingual_organisation"]:
                                display_org = contact_data["multilingual_organisation"]["fr"]
                                print(
                                    f"[Populate] Using fallback fr organisation for POC: {display_org}"
                                )

                        if display_org:
                            dialog.resource_poc_org.setText(display_org)
                            print(f"[Populate] Loaded resource POC org: {display_org}")

                        if contact_data.get("email"):
                            dialog.resource_poc_email.setText(contact_data.get("email", ""))
                            print(
                                f"[Populate] Loaded resource POC email: {contact_data.get('email', '')}"
                            )
                    poc_found = True
                elif role == "owner" and not owner_found:
                    if contact_data:  # Changed from: if contact_data and contact_data.get('name')
                        # Update resource owner UI fields (even if only email exists)
                        # Determine the best individual name to display based on QGIS language
                        display_name = contact_data.get("individual_name", "") or contact_data.get(
                            "name", ""
                        )
                        if contact_data.get("multilingual_names"):
                            dialog.resource_owner_multilingual = contact_data["multilingual_names"]
                            # Try to get the name in the current QGIS language
                            qgis_lang = (
                                dialog.translation_manager.get_current_language_code(
                                    target_format="iso639-1"
                                )
                                if hasattr(dialog, "translation_manager")
                                else "en"
                            )
                            if qgis_lang in contact_data["multilingual_names"]:
                                display_name = contact_data["multilingual_names"][qgis_lang]
                                print(
                                    f"[Populate] Using {qgis_lang} individual name for owner: {display_name}"
                                )
                            elif "fr" in contact_data["multilingual_names"]:
                                # Fallback to French if QGIS language not found
                                display_name = contact_data["multilingual_names"]["fr"]
                                print(
                                    f"[Populate] Using fallback fr individual name for owner: {display_name}"
                                )

                        if display_name:
                            dialog.resource_owner_name.setText(display_name)
                            print(f"[Populate] Loaded resource owner name: {display_name}")

                        # Determine the best organisation name to display based on QGIS language
                        display_org = contact_data.get("organisation", "")
                        if contact_data.get("multilingual_organisation"):
                            dialog.resource_owner_multilingual_org = contact_data[
                                "multilingual_organisation"
                            ]
                            qgis_lang = (
                                dialog.translation_manager.get_current_language_code(
                                    target_format="iso639-1"
                                )
                                if hasattr(dialog, "translation_manager")
                                else "en"
                            )
                            if qgis_lang in contact_data["multilingual_organisation"]:
                                display_org = contact_data["multilingual_organisation"][qgis_lang]
                                print(
                                    f"[Populate] Using {qgis_lang} organisation for owner: {display_org}"
                                )
                            elif "fr" in contact_data["multilingual_organisation"]:
                                display_org = contact_data["multilingual_organisation"]["fr"]
                                print(
                                    f"[Populate] Using fallback fr organisation for owner: {display_org}"
                                )

                        if display_org:
                            dialog.resource_owner_org.setText(display_org)
                            print(f"[Populate] Loaded resource owner org: {display_org}")

                        if contact_data.get("email"):
                            dialog.resource_owner_email.setText(contact_data.get("email", ""))
                            print(
                                f"[Populate] Loaded resource owner email: {contact_data.get('email', '')}"
                            )
                    owner_found = True

        except Exception as e:
            print(f"Error extracting contacts by role: {e}")
            import traceback

            traceback.print_exc()

    @staticmethod
    def extract_keywords_from_xml(dialog, identification_elem) -> None:
        """Extract keywords from descriptiveKeywords/MD_Keywords.

        Args:
            dialog: Dialog instance with keywords_table and selected_keywords attributes
            identification_elem: MD_DataIdentification element
        """
        try:
            if identification_elem is None:
                return

            # Clear existing keywords
            dialog.selected_keywords = []
            while dialog.keywords_table.rowCount() > 0:
                dialog.keywords_table.removeRow(0)

            # Find all descriptiveKeywords groups
            for kw_group in identification_elem.findall(
                f".//{FormPopulationManager._ns('mri')}descriptiveKeywords/{FormPopulationManager._ns('mri')}MD_Keywords"
            ):
                # Extract thesaurus name
                thesaurus_name = ""
                thesaurus_elem = kw_group.find(
                    f".//{FormPopulationManager._ns('mri')}thesaurusName/{FormPopulationManager._ns('cit')}CI_Citation/{FormPopulationManager._ns('cit')}title/{FormPopulationManager._ns('gcx')}Anchor"
                )
                if thesaurus_elem is not None and thesaurus_elem.text:
                    thesaurus_name = thesaurus_elem.text

                # Extract keyword type
                kw_type = ""
                type_elem = kw_group.find(
                    f".//{FormPopulationManager._ns('mri')}type/{FormPopulationManager._ns('mri')}MD_KeywordTypeCode"
                )
                if type_elem is not None and type_elem.get("codeListValue"):
                    kw_type = type_elem.get("codeListValue")

                # Extract all keywords
                for kw_elem in kw_group.findall(f".//{FormPopulationManager._ns('mri')}keyword"):
                    # Get default value from CharacterString
                    default_val = kw_elem.find(
                        f"./{FormPopulationManager._ns('gco')}CharacterString"
                    )
                    default_text = default_val.text if default_val is not None else ""

                    # Extract multilingual values
                    labels = {}
                    free_text = kw_elem.find(f".//{FormPopulationManager._ns('lan')}PT_FreeText")
                    if free_text is not None:
                        for text_group in free_text.findall(
                            f".//{FormPopulationManager._ns('lan')}textGroup"
                        ):
                            localized = text_group.find(
                                f".//{FormPopulationManager._ns('lan')}LocalisedCharacterString"
                            )
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if locale and localized.text:
                                    labels[locale.lower()] = localized.text

                    # Add default language if not present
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
                        dialog.selected_keywords.append(kw_data)

                        # Add row to table
                        row = dialog.keywords_table.rowCount()
                        dialog.keywords_table.insertRow(row)

                        # Add cells for each language
                        for col, lang in enumerate(["de", "fr", "it", "en", "rm"]):
                            text = labels.get(lang, "")
                            cell = QTableWidgetItem(text)
                            dialog.keywords_table.setItem(row, col, cell)

                        # Add type column
                        type_cell = QTableWidgetItem(kw_type)
                        dialog.keywords_table.setItem(row, 5, type_cell)

                        # Add thesaurus column
                        thesaurus_cell = QTableWidgetItem(thesaurus_name)
                        dialog.keywords_table.setItem(row, 6, thesaurus_cell)

        except Exception as e:
            print(f"Error extracting keywords: {e}")

    @staticmethod
    def extract_legal_constraints_from_xml(dialog, identification_elem) -> None:
        """Extract legal constraints from resourceConstraints/MD_LegalConstraints.

        Args:
            dialog: Dialog instance with legal_constraint widget
            identification_elem: MD_DataIdentification element
        """
        try:
            if identification_elem is None:
                return

            # Find legal constraints
            legal_elem = identification_elem.find(
                f".//{FormPopulationManager._ns('mco')}MD_LegalConstraints/{FormPopulationManager._ns('mco')}otherConstraints"
            )
            if legal_elem is not None:
                # Try to get the anchor text
                anchor = legal_elem.find(f".//{FormPopulationManager._ns('gcx')}Anchor")
                if anchor is not None and anchor.text:
                    # Find matching index in combo box
                    for i in range(dialog.legal_constraint.count()):
                        if dialog.legal_constraint.itemText(i) == anchor.text:
                            dialog.legal_constraint.setCurrentIndex(i)
                            break

        except Exception as e:
            print(f"Error extracting legal constraints: {e}")

    @staticmethod
    def extract_associated_resources_from_xml(dialog, identification_elem) -> None:
        """Extract associated resources from associatedResource/MD_AssociatedResource.

        Args:
            dialog: Dialog instance with associated_table, translation_manager
            identification_elem: MD_DataIdentification element
        """
        try:
            if identification_elem is None:
                return

            # Clear existing rows
            while dialog.associated_table.rowCount() > 0:
                dialog.associated_table.removeRow(0)

            # Find all associated resources
            for assoc in identification_elem.findall(
                f".//{FormPopulationManager._ns('mri')}associatedResource/{FormPopulationManager._ns('mri')}MD_AssociatedResource"
            ):
                # Extract title (multilingual)
                title_values = ["", "", "", "", ""]  # for DE, FR, IT, EN, RM
                name_elem = assoc.find(
                    f".//{FormPopulationManager._ns('mri')}name/{FormPopulationManager._ns('cit')}CI_Citation/{FormPopulationManager._ns('cit')}title"
                )
                if name_elem is not None:
                    # Get default value
                    default_val = name_elem.find(
                        f"./{FormPopulationManager._ns('gco')}CharacterString"
                    )
                    if default_val is not None and default_val.text:
                        title_values[0] = default_val.text  # DE

                    # Get multilingual values
                    free_text = name_elem.find(f".//{FormPopulationManager._ns('lan')}PT_FreeText")
                    if free_text is not None:
                        lang_map = {"FR": 1, "IT": 2, "EN": 3, "RM": 4}
                        for text_group in free_text.findall(
                            f".//{FormPopulationManager._ns('lan')}textGroup"
                        ):
                            localized = text_group.find(
                                f".//{FormPopulationManager._ns('lan')}LocalisedCharacterString"
                            )
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if locale in lang_map and localized.text:
                                    title_values[lang_map[locale]] = localized.text

                # Extract association type
                assoc_type = ""
                type_elem = assoc.find(
                    f".//{FormPopulationManager._ns('mri')}associationType/{FormPopulationManager._ns('mri')}DS_AssociationTypeCode"
                )
                if type_elem is not None and type_elem.get("codeListValue"):
                    assoc_type = type_elem.get("codeListValue")

                # Add row
                if any(title_values) or assoc_type:
                    row = dialog.associated_table.rowCount()
                    dialog.associated_table.insertRow(row)

                    # Add title columns
                    for col, text in enumerate(title_values):
                        cell = QTableWidgetItem(text)
                        dialog.associated_table.setItem(row, col, cell)

                    # Add type as combo box
                    combo = QComboBox()
                    # Populate combo with association type codes
                    for code in ASSOCIATION_TYPES_CODES:
                        label = dialog.translation_manager.translate("associationTypes", code, code)
                        combo.addItem(label, code)
                    dialog.associated_table.setCellWidget(row, 5, combo)

                    # Set combo value
                    if assoc_type:
                        for i in range(combo.count()):
                            if combo.itemData(i) == assoc_type:
                                combo.setCurrentIndex(i)
                                break

        except Exception as e:
            print(f"Error extracting associated resources: {e}")

    @staticmethod
    def extract_online_resources_from_xml(dialog, root_elem) -> None:
        """Extract online resources from distribution/MD_Distribution/transferOptions/MD_DigitalTransferOptions/onLine.

        Args:
            dialog: Dialog instance with online_table widget
            root_elem: Root XML element
        """
        try:
            if root_elem is None:
                return

            # Clear existing rows
            while dialog.online_table.rowCount() > 0:
                dialog.online_table.removeRow(0)

            # Find all online resources
            for online_res in root_elem.findall(
                f".//{FormPopulationManager._ns('mrd')}onLine/{FormPopulationManager._ns('cit')}CI_OnlineResource"
            ):
                # Extract URL
                url = ""
                linkage = online_res.find(
                    f".//{FormPopulationManager._ns('cit')}linkage/{FormPopulationManager._ns('gco')}CharacterString"
                )
                if linkage is not None and linkage.text:
                    url = linkage.text

                # Extract protocol
                protocol = ""
                proto_elem = online_res.find(
                    f".//{FormPopulationManager._ns('cit')}protocol/{FormPopulationManager._ns('gco')}CharacterString"
                )
                if proto_elem is not None and proto_elem.text:
                    protocol = proto_elem.text

                # Extract name (multilingual: DE, FR, IT, EN)
                name_de = ""
                name_fr = ""
                name_it = ""
                name_en = ""
                name_elem = online_res.find(f".//{FormPopulationManager._ns('cit')}name")
                if name_elem is not None:
                    # Get default value (usually DE)
                    default_val = name_elem.find(
                        f"./{FormPopulationManager._ns('gco')}CharacterString"
                    )
                    if default_val is not None and default_val.text:
                        name_de = default_val.text

                    # Get multilingual values
                    free_text = name_elem.find(f".//{FormPopulationManager._ns('lan')}PT_FreeText")
                    if free_text is not None:
                        for text_group in free_text.findall(
                            f".//{FormPopulationManager._ns('lan')}textGroup"
                        ):
                            localized = text_group.find(
                                f".//{FormPopulationManager._ns('lan')}LocalisedCharacterString"
                            )
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if localized.text:
                                    if locale == "DE":
                                        name_de = localized.text
                                    elif locale == "FR":
                                        name_fr = localized.text
                                    elif locale == "IT":
                                        name_it = localized.text
                                    elif locale == "EN":
                                        name_en = localized.text

                # Extract description (multilingual: DE, FR, IT, EN)
                desc_de = ""
                desc_fr = ""
                desc_it = ""
                desc_en = ""
                desc_elem = online_res.find(f".//{FormPopulationManager._ns('cit')}description")
                if desc_elem is not None:
                    # Get default value (usually DE)
                    default_val = desc_elem.find(
                        f"./{FormPopulationManager._ns('gco')}CharacterString"
                    )
                    if default_val is not None and default_val.text:
                        desc_de = default_val.text

                    # Get multilingual values
                    free_text = desc_elem.find(f".//{FormPopulationManager._ns('lan')}PT_FreeText")
                    if free_text is not None:
                        for text_group in free_text.findall(
                            f".//{FormPopulationManager._ns('lan')}textGroup"
                        ):
                            localized = text_group.find(
                                f".//{FormPopulationManager._ns('lan')}LocalisedCharacterString"
                            )
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if localized.text:
                                    if locale == "DE":
                                        desc_de = localized.text
                                    elif locale == "FR":
                                        desc_fr = localized.text
                                    elif locale == "IT":
                                        desc_it = localized.text
                                    elif locale == "EN":
                                        desc_en = localized.text

                # Extract function
                function = ""
                func_elem = online_res.find(
                    f".//{FormPopulationManager._ns('cit')}function/{FormPopulationManager._ns('cit')}CI_OnLineFunctionCode"
                )
                if func_elem is not None and func_elem.get("codeListValue"):
                    function = func_elem.get("codeListValue")

                # Add row
                if (
                    url
                    or protocol
                    or name_de
                    or name_fr
                    or name_it
                    or name_en
                    or desc_de
                    or desc_fr
                    or desc_it
                    or desc_en
                    or function
                ):
                    dialog._add_online_row()
                    row = dialog.online_table.rowCount() - 1

                    # The protocol column contains a QComboBox, created by _add_online_row.
                    dialog.online_table.setItem(row, 0, QTableWidgetItem(url))
                    protocol_combo = dialog.online_table.cellWidget(row, 1)
                    if protocol_combo is not None:
                        protocol_index = protocol_combo.findData(protocol)
                        if protocol_index >= 0:
                            protocol_combo.setCurrentIndex(protocol_index)
                    dialog.online_table.setItem(row, 2, QTableWidgetItem(name_de))
                    dialog.online_table.setItem(row, 3, QTableWidgetItem(name_fr))
                    dialog.online_table.setItem(row, 4, QTableWidgetItem(name_it))
                    dialog.online_table.setItem(row, 5, QTableWidgetItem(name_en))
                    dialog.online_table.setItem(row, 6, QTableWidgetItem(desc_de))
                    dialog.online_table.setItem(row, 7, QTableWidgetItem(desc_fr))
                    dialog.online_table.setItem(row, 8, QTableWidgetItem(desc_it))
                    dialog.online_table.setItem(row, 9, QTableWidgetItem(desc_en))
                    dialog.online_table.setItem(row, 10, QTableWidgetItem(function))

        except Exception as e:
            print(f"Error extracting online resources: {e}")

    @staticmethod
    def extract_basic_geodata_from_xml(dialog, root_elem) -> None:
        """Extract basic geodata information.

        Args:
            dialog: Dialog instance with basic_geodata, basic_geodata_id, basic_geodata_level widgets
            root_elem: Root XML element
        """
        try:
            if root_elem is None:
                return

            # Find basicGeodata to check if it's true
            basic_geodata_elem = root_elem.find(
                f".//{FormPopulationManager._ns('che')}basicGeodata/{FormPopulationManager._ns('gco')}Boolean"
            )
            if basic_geodata_elem is not None and basic_geodata_elem.text == "true":
                dialog.basic_geodata.setChecked(True)

            # Find basicGeodataID (not basicGeodataIdentifier)
            basic_id_elem = root_elem.find(
                f".//{FormPopulationManager._ns('che')}basicGeodataID/{FormPopulationManager._ns('gco')}CharacterString"
            )
            if basic_id_elem is not None and basic_id_elem.text:
                dialog.basic_geodata_id.setText(basic_id_elem.text)

            # Find basicGeodataLegalLevel
            basic_level_elem = root_elem.find(
                f".//{FormPopulationManager._ns('che')}basicGeodataLegalLevel/{FormPopulationManager._ns('che')}CHE_MD_LevelCode"
            )
            if basic_level_elem is not None and basic_level_elem.get("codeListValue"):
                code = basic_level_elem.get("codeListValue")
                index = dialog.basic_geodata_level.findData(code)
                if index >= 0:
                    dialog.basic_geodata_level.setCurrentIndex(index)

        except Exception as e:
            print(f"Error extracting basic geodata: {e}")

    @staticmethod
    def extract_extent_from_xml(dialog, root_elem) -> None:
        """Extract extent information from XML and populate the form.

        Args:
            dialog: Dialog instance with extent widgets
            root_elem: Root XML element
        """
        try:
            if root_elem is None:
                return

            # Find the mri:extent wrapper
            extent_wrapper = root_elem.find(f".//{FormPopulationManager._ns('mri')}extent")
            if extent_wrapper is None:
                return

            # Find the EX_Extent element inside the wrapper
            ex_extent = extent_wrapper.find(f"./{FormPopulationManager._ns('gex')}EX_Extent")
            if ex_extent is None:
                # Try deeper search
                ex_extent = root_elem.find(f".//{FormPopulationManager._ns('gex')}EX_Extent")

            if ex_extent is None:
                return

            extent_elem_to_parse = ex_extent  # Default to embedded XML

            # Try to extract UUID from uuidref attribute on the wrapper (for subtemplate-sourced extents)
            uuidref = extent_wrapper.get("uuidref")
            if uuidref:
                dialog.extent_subtemplate_uuid = uuidref
                print(f"[Extent Load] Stored extent UUID from uuidref: {uuidref}")
                # Try to fetch and restore the full subtemplate XML from GeoNetwork
                try:
                    xml_text = dialog.subtemplates_service.get_subtemplate_xml(uuidref)
                    if xml_text:
                        dialog.extent_subtemplate_xml = xml_text
                        # Parse the fetched subtemplate and extract EX_Extent
                        try:
                            subtemplate_root = ET.fromstring(xml_text)
                            # Find EX_Extent in the subtemplate
                            subtemplate_ex_extent = subtemplate_root.find(
                                f".//{FormPopulationManager._ns('gex')}EX_Extent"
                            )
                            if subtemplate_ex_extent is not None:
                                extent_elem_to_parse = subtemplate_ex_extent
                        except Exception as parse_err:
                            print(
                                f"[Extent Load] Warning: Could not parse extent subtemplate: {parse_err}"
                            )
                except Exception as fetch_err:
                    print(f"[Extent Load] Warning: Could not fetch extent subtemplate: {fetch_err}")

            # Try to extract title from extent description (multilingual, in QGIS language)
            qgis_locale = dialog.translation_manager.get_current_language_code(target_format="qgis")
            extent_title = dialog.xml_helper.extract_extent_title(extent_elem_to_parse, qgis_locale)

            # If we have a title, this was likely a subtemplate extent - display it
            if extent_title:
                dialog.extent_title = extent_title
                dialog.extent_description.setText(extent_title)

                # Update the compact info display
                info_text = f"<b>Extent:</b> {dialog.extent_title}"
                if dialog.extent_info_label.text() != info_text:
                    dialog.extent_info_label.setText(info_text)

                print(f"[Extent Load] Restored extent from XML: {extent_title}")
            else:
                # For manual extents, extract coordinates
                bbox_elem = extent_elem_to_parse.find(
                    f".//{FormPopulationManager._ns('gex')}EX_GeographicBoundingBox"
                )
                if bbox_elem is not None:
                    # Extract coordinates
                    for coord_name, spin_box in [
                        ("westBoundLongitude", dialog.west),
                        ("eastBoundLongitude", dialog.east),
                        ("southBoundLatitude", dialog.south),
                        ("northBoundLatitude", dialog.north),
                    ]:
                        # Coordinate structure: bbox -> gex:COORD_NAME -> gco:Decimal
                        coord_elem = bbox_elem.find(
                            f"./{FormPopulationManager._ns('gex')}{coord_name}/{FormPopulationManager._ns('gco')}Decimal"
                        )
                        if coord_elem is not None and coord_elem.text:
                            try:
                                spin_box.setValue(float(coord_elem.text))
                            except (ValueError, TypeError):
                                pass

        except Exception as e:
            print(f"Error extracting extent: {e}")

    @staticmethod
    def extract_pt_freetext(_dialog, element, fields_dict) -> None:
        """Extract PT_FreeText multilingual content from XML element and populate fields.

        Args:
            dialog: Dialog instance (for compatibility, may not be used)
            element: XML element containing PT_FreeText
            fields_dict: Dictionary of language -> field widgets
        """
        try:
            # Try to extract from default CharacterString
            char_string = element.find(f"./{FormPopulationManager._ns('gco')}CharacterString")
            if char_string is not None and char_string.text:
                # Put in DE (default) if only one value
                if hasattr(fields_dict["DE"], "setText"):
                    fields_dict["DE"].setText(char_string.text)
                else:
                    fields_dict["DE"].setPlainText(char_string.text)

            # Extract multilingual versions from PT_FreeText
            free_text = element.find(f"./{FormPopulationManager._ns('lan')}PT_FreeText")
            if free_text is not None:
                for text_group in free_text.findall(
                    f"./{FormPopulationManager._ns('lan')}textGroup"
                ):
                    loc_string = text_group.find(
                        f"./{FormPopulationManager._ns('lan')}LocalisedCharacterString"
                    )
                    if loc_string is not None:
                        locale = loc_string.get("locale", "").lstrip("#")
                        if locale in fields_dict and loc_string.text:
                            field = fields_dict[locale]
                            if hasattr(field, "setText"):
                                field.setText(loc_string.text)
                            elif hasattr(field, "setPlainText"):
                                field.setPlainText(loc_string.text)

        except Exception as e:
            print(f"Error extracting PT_FreeText: {e}")
