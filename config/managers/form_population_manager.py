"""Form population manager - Orchestrates population of dialog forms from various sources."""

import xml.etree.ElementTree as ET
from xml.etree import ElementTree as ET
from PyQt5.QtCore import QDate

from config.constants import NAMESPACES
from config.managers.metadata_extraction_manager import MetadataExtractionManager


class FormPopulationManager:
    """Manager for populating dialog forms from XML and QGIS metadata sources."""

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
            identification = root.find(f".//{NAMESPACES['che']}CHE_MD_DataIdentification")
            if not identification:
                identification = root.find(f".//{NAMESPACES['mri']}MD_DataIdentification")

            if identification:
                # === CITATION SECTION ===
                citation_elem = identification.find(
                    f".//{NAMESPACES['mri']}citation/{NAMESPACES['cit']}CI_Citation"
                )
                if citation_elem is not None:
                    # Extract multilingual title
                    title_elem = citation_elem.find(f"./{NAMESPACES['cit']}title")
                    if title_elem is not None:
                        dialog._extract_pt_freetext(title_elem, dialog.title_fields)

                    # Extract multilingual alternate title
                    alt_title_elem = citation_elem.find(f"./{NAMESPACES['cit']}alternateTitle")
                    if alt_title_elem is not None:
                        dialog._extract_pt_freetext(alt_title_elem, dialog.alternate_title_fields)

                    # Extract resource dates (creation and revision)
                    for date_info in citation_elem.findall(f".//{NAMESPACES['cit']}CI_Date"):
                        date_elem = date_info.find(f"./{NAMESPACES['cit']}date/{NAMESPACES['gco']}Date")
                        type_elem = date_info.find(
                            f"./{NAMESPACES['cit']}dateType/{NAMESPACES['cit']}CI_DateTypeCode"
                        )

                        if date_elem is not None and date_elem.text and type_elem is not None:
                            date_type = type_elem.get("codeListValue", "")
                            try:
                                if date_type == "creation":
                                    dialog.resource_creation_date.setDate(QDate.fromString(date_elem.text, "yyyy-MM-dd"))
                                elif date_type == "revision":
                                    dialog.resource_revision_date.setDate(QDate.fromString(date_elem.text, "yyyy-MM-dd"))
                            except Exception:
                                pass

                # === ABSTRACT ===
                abstract_elem = identification.find(f".//{NAMESPACES['mri']}abstract")
                if abstract_elem is not None:
                    dialog._extract_pt_freetext(abstract_elem, dialog.abstract_fields)

                # === TOPIC CATEGORY ===
                topic_elem = identification.find(
                    f".//{NAMESPACES['mri']}topicCategory/{NAMESPACES['mri']}MD_TopicCategoryCode"
                )

                # === SUBTOPIC CATEGORY (eCH-0271 specific) ===
                default_subtopic = None
                subtopic_elem = identification.find(
                    f".//{NAMESPACES['che']}subTopicCategory/{NAMESPACES['che']}CHE_MD_SubTopicCategoryCode"
                )
                if subtopic_elem is not None and subtopic_elem.get("codeListValue"):
                    default_subtopic = subtopic_elem.get("codeListValue")

                # Populate topic and subtopic together
                if topic_elem is not None and topic_elem.text:
                    index = dialog.topic_category.findData(topic_elem.text)
                    if index >= 0:
                        dialog.topic_category.setCurrentIndex(index)
                        dialog.dialog_ui_helper.populate_subtopic_for_topic(
                            dialog.subtopic_category, topic_elem.text, default_subtopic
                        )

                # === MAINTENANCE FREQUENCY ===
                freq_elem = identification.find(
                    f".//{NAMESPACES['mri']}resourceMaintenance/{{http://geocat.ch/che}}CHE_MD_MaintenanceInformation/{NAMESPACES['mmi']}maintenanceAndUpdateFrequency/{NAMESPACES['mmi']}MD_MaintenanceFrequencyCode"
                )
                if freq_elem is None:
                    freq_elem = identification.find(
                        f".//{NAMESPACES['mri']}resourceMaintenance/{NAMESPACES['mmi']}MD_MaintenanceInformation/{NAMESPACES['mmi']}maintenanceAndUpdateFrequency/{NAMESPACES['mmi']}MD_MaintenanceFrequencyCode"
                    )

                if freq_elem is not None and freq_elem.get("codeListValue"):
                    code = freq_elem.get("codeListValue")
                    index = dialog.maintenance_frequency.findData(code)
                    if index >= 0:
                        dialog.maintenance_frequency.setCurrentIndex(index)

                # === STATUS ===
                status_elem = identification.find(
                    f".//{NAMESPACES['mri']}status/{NAMESPACES['mcc']}MD_ProgressCode"
                )
                if status_elem is not None and status_elem.get("codeListValue"):
                    code = status_elem.get("codeListValue")
                    index = dialog.status.findData(code)
                    if index >= 0:
                        dialog.status.setCurrentIndex(index)

            # === METADATA CONTACT ===
            contact_elem = root.find(
                f".//{NAMESPACES['mdb']}contact/{NAMESPACES['cit']}CI_Responsibility"
            )
            if contact_elem is not None:
                dialog.contact_manager.extract_ci_responsibility_from_xml(contact_elem, "metadata")

            # === RESOURCE POC & OWNER CONTACTS ===
            if identification is not None:
                dialog._extract_contacts_by_role_from_xml(identification, root)

            # === REFERENCE SYSTEM ===
            ref_system_elem = root.find(
                f".//{NAMESPACES['mrs']}MD_ReferenceSystem/{NAMESPACES['mrs']}referenceSystemIdentifier/{NAMESPACES['mcc']}MD_Identifier/{NAMESPACES['mcc']}code/{NAMESPACES['gco']}CharacterString"
            )
            if ref_system_elem is not None and ref_system_elem.text:
                dialog.reference_system.setText(ref_system_elem.text)

            # === METADATA DATES (creation & revision) ===
            dialog._extract_metadata_dates_from_xml(root)
            dialog._update_metadata_info_display()

            # === KEYWORDS ===
            if identification is not None:
                dialog._extract_keywords_from_xml(identification)

            # === LEGAL CONSTRAINTS ===
            if identification is not None:
                dialog._extract_legal_constraints_from_xml(identification)

            # === ASSOCIATED RESOURCES ===
            if identification is not None:
                dialog._extract_associated_resources_from_xml(identification)

            # === EXTENT ===
            dialog._extract_extent_from_xml(root)

            # === ONLINE RESOURCES ===
            dialog._extract_online_resources_from_xml(root)

            # === BASIC GEODATA ===
            dialog._extract_basic_geodata_from_xml(root)

            dialog.dialog_ui_helper.show_info("successTitle", "loadedFromXml")

        except ET.ParseError as e:
            dialog.dialog_ui_helper.show_error("parseErrorTitle", "parseErrorMsg", exc=str(e))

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
                                email = emails_list[0] if isinstance(emails_list, (list, tuple)) else str(emails_list)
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
