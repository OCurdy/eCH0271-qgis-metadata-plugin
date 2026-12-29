"""Builder for eCH-0271 XML metadata."""

import uuid
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

from qgis.PyQt.QtCore import Qt, QDateTime
from qgis.PyQt.QtWidgets import QLineEdit

from ..constants import LANGUAGES
from ..managers.xlink_href_builder import XLinkHrefBuilder


class MetadataXmlBuilder:
    """Build eCH-0271 XML from dialog state.

    The dialog argument is an intermediate migration boundary. A subsequent
    refactor can replace it with a UI-independent metadata snapshot.
    """

    @staticmethod
    def _append_manual_extent(dialog, extent_parent):
        return dialog.extent_manager.build_manual_extent_element(
            extent_parent=extent_parent,
            description=dialog.extent_description.text(),
            coordinates={
                "west": dialog.west.value(),
                "east": dialog.east.value(),
                "south": dialog.south.value(),
                "north": dialog.north.value(),
            },
            q_func=dialog.q,
            create_ex_extent=True,
        )

    def build_xml(self, dialog):
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

        root = ET.Element(
            dialog.q("che", "CHE_MD_Metadata"), {dialog.q("gco", "isoType"): "mdb:MD_Metadata"}
        )
        root.set(
            dialog.q("xsi", "schemaLocation"),
            "http://geocat.ch/che http://share-ech.ch/xmlns/eCH-0271/1.0.0/standards.iso.org/iso/19115/-3/eCH-0271-1-0-0.xsd",
        )

        identifier = ET.SubElement(root, dialog.q("mdb", "metadataIdentifier"))
        md_identifier = ET.SubElement(identifier, dialog.q("mcc", "MD_Identifier"))
        code = ET.SubElement(md_identifier, dialog.q("mcc", "code"))
        ET.SubElement(code, dialog.q("gco", "CharacterString")).text = dialog.metadata_uuid

        default_locale = ET.SubElement(root, dialog.q("mdb", "defaultLocale"))
        default_language = "DE"
        pt_locale = ET.SubElement(
            default_locale, dialog.q("lan", "PT_Locale"), {"id": default_language}
        )
        language = ET.SubElement(pt_locale, dialog.q("lan", "language"))
        language_code = ET.SubElement(language, dialog.q("lan", "LanguageCode"))
        language_code.set("codeList", "http://www.loc.gov/standards/iso639-2/")
        language_code.set("codeListValue", "ger")
        character_encoding = ET.SubElement(pt_locale, dialog.q("lan", "characterEncoding"))
        encoding_code = ET.SubElement(character_encoding, dialog.q("lan", "MD_CharacterSetCode"))
        encoding_code.set(
            "codeList",
            "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_CharacterSetCode",
        )
        encoding_code.set("codeListValue", "utf8")

        scope = ET.SubElement(root, dialog.q("mdb", "metadataScope"))
        scope_value = ET.SubElement(scope, dialog.q("mdb", "MD_MetadataScope"))
        resource_scope = ET.SubElement(scope_value, dialog.q("mdb", "resourceScope"))
        ET.SubElement(
            resource_scope,
            dialog.q("mcc", "MD_ScopeCode"),
            {
                "codeList": "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_ScopeCode",
                "codeListValue": "dataset",
            },
        )

        # Add metadata contact - use full subtemplate XML if available
        if dialog.metadata_contact_subtemplate_uuid and dialog.metadata_contact_subtemplate_xml:
            # Use complete XML from GeoNetwork subtemplate
            try:
                ci_resp_elem = dialog.contact_manager.extract_ci_responsibility_from_subtemplate(
                    dialog.metadata_contact_subtemplate_xml
                )

                if ci_resp_elem is not None:
                    # Wrap in contact element and add to root
                    contact_elem = ET.SubElement(root, dialog.q("mdb", "contact"))
                    # Add UUID reference with proper xlink:href URL
                    if dialog.metadata_contact_subtemplate_uuid:
                        contact_elem.set(dialog.q("xlink", "show"), "embed")
                        href_url = XLinkHrefBuilder.build_contact_href(
                            dialog.metadata_contact_subtemplate_uuid,
                            process="cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact",
                        )
                        contact_elem.set(dialog.q("xlink", "href"), href_url)
                    contact_elem.append(dialog.xml_helper.copy_element(ci_resp_elem))
                    print(
                        f"[Metadata Contact Export] Using subtemplate XML (UUID: {dialog.metadata_contact_subtemplate_uuid})"
                    )
                else:
                    print(
                        "[Metadata Contact Export] Warning: CI_Responsibility not found in subtemplate XML, falling back to form data"
                    )
                    # Fallback to form-based construction
                    if (
                        dialog.metadata_contact_name.text().strip()
                        or dialog.metadata_contact_email.text().strip()
                    ):
                        dialog.contact_manager.append_ci_responsibility(
                            root,
                            "mdb:contact",
                            dialog.metadata_contact_name.text().strip(),
                            dialog.metadata_contact_email.text().strip(),
                            "pointOfContact",
                            multilingual_names=dialog.metadata_contact_multilingual,
                            organisation=dialog.metadata_contact_org.text().strip(),
                            multilingual_organisation=dialog.metadata_contact_multilingual_org,
                        )
            except Exception as e:
                print(f"[Metadata Contact Export] Error: {e}")
                # Fallback to form-based construction
                if (
                    dialog.metadata_contact_name.text().strip()
                    or dialog.metadata_contact_email.text().strip()
                ):
                    dialog.contact_manager.append_ci_responsibility(
                        root,
                        "mdb:contact",
                        dialog.metadata_contact_name.text().strip(),
                        dialog.metadata_contact_email.text().strip(),
                        "pointOfContact",
                        multilingual_names=dialog.metadata_contact_multilingual,
                        organisation=dialog.metadata_contact_org.text().strip(),
                        multilingual_organisation=dialog.metadata_contact_multilingual_org,
                    )
        elif (
            dialog.metadata_contact_name.text().strip()
            or dialog.metadata_contact_email.text().strip()
        ):
            # Fallback: construct from form fields if no subtemplate XML
            dialog.contact_manager.append_ci_responsibility(
                root,
                "mdb:contact",
                dialog.metadata_contact_name.text().strip(),
                dialog.metadata_contact_email.text().strip(),
                "pointOfContact",
                uuidref=dialog.metadata_contact_subtemplate_uuid,
                multilingual_names=dialog.metadata_contact_multilingual,
                organisation=dialog.metadata_contact_org.text().strip(),
                multilingual_organisation=dialog.metadata_contact_multilingual_org,
            )

        def append_date_info(date_value, date_type):
            date_info = ET.SubElement(root, dialog.q("mdb", "dateInfo"))
            ci_date = ET.SubElement(date_info, dialog.q("cit", "CI_Date"))
            ci_date_value = ET.SubElement(ci_date, dialog.q("cit", "date"))
            ET.SubElement(ci_date_value, dialog.q("gco", "DateTime")).text = date_value
            ci_date_type = ET.SubElement(ci_date, dialog.q("cit", "dateType"))
            type_code = ET.SubElement(ci_date_type, dialog.q("cit", "CI_DateTypeCode"))
            type_code.set(
                "codeList",
                "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_DateTypeCode",
            )
            type_code.set("codeListValue", date_type)

        def qdatetime_to_iso_string(dt):
            """Convert QDateTime to ISO format string with Z suffix."""
            if dt.isValid():
                return dt.toString(Qt.ISODate) + "Z"
            else:
                return now

        # Update revision date to current time before export
        dialog.metadata_revision_date = QDateTime.currentDateTime()
        dialog.form_state_manager.update_metadata_info_display(dialog)

        append_date_info(qdatetime_to_iso_string(dialog.metadata_creation_date), "creation")
        append_date_info(qdatetime_to_iso_string(dialog.metadata_revision_date), "revision")

        metadata_standard = ET.SubElement(root, dialog.q("mdb", "metadataStandard"))
        standard_citation = ET.SubElement(metadata_standard, dialog.q("cit", "CI_Citation"))
        standard_title = ET.SubElement(standard_citation, dialog.q("cit", "title"))
        standard_title.set(dialog.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
        ET.SubElement(standard_title, dialog.q("gco", "CharacterString")).text = "eCH-0271"
        # Add PT_FreeText with at least German translation
        free_text = ET.SubElement(standard_title, dialog.q("lan", "PT_FreeText"))
        text_group = ET.SubElement(free_text, dialog.q("lan", "textGroup"))
        localised = ET.SubElement(
            text_group, dialog.q("lan", "LocalisedCharacterString"), {"locale": "#DE"}
        )
        localised.text = "eCH-0271"

        for language in ("FR", "IT", "EN"):
            locale = ET.SubElement(root, dialog.q("mdb", "otherLocale"))
            pt_locale = ET.SubElement(locale, dialog.q("lan", "PT_Locale"), {"id": language})
            language_element = ET.SubElement(pt_locale, dialog.q("lan", "language"))
            code_map = {"FR": "fre", "IT": "ita", "EN": "eng"}
            language_code = ET.SubElement(language_element, dialog.q("lan", "LanguageCode"))
            language_code.set("codeList", "http://www.loc.gov/standards/iso639-2/")
            language_code.set("codeListValue", code_map[language])
            encoding_element = ET.SubElement(pt_locale, dialog.q("lan", "characterEncoding"))
            encoding_code = ET.SubElement(encoding_element, dialog.q("lan", "MD_CharacterSetCode"))
            encoding_code.set(
                "codeList",
                "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_CharacterSetCode",
            )
            encoding_code.set("codeListValue", "utf8")

        # Add reference system info BEFORE identification info (correct XSD order)
        reference_info = ET.SubElement(root, dialog.q("mdb", "referenceSystemInfo"))
        reference_system = ET.SubElement(reference_info, dialog.q("mrs", "MD_ReferenceSystem"))
        identifier = ET.SubElement(reference_system, dialog.q("mrs", "referenceSystemIdentifier"))
        identifier_md = ET.SubElement(identifier, dialog.q("mcc", "MD_Identifier"))
        identifier_code = ET.SubElement(identifier_md, dialog.q("mcc", "code"))
        ET.SubElement(identifier_code, dialog.q("gco", "CharacterString")).text = (
            dialog.reference_system.text().strip() or "EPSG:2056"
        )

        identification_info = ET.SubElement(root, dialog.q("mdb", "identificationInfo"))
        identification = ET.SubElement(
            identification_info,
            dialog.q("che", "CHE_MD_DataIdentification"),
            {dialog.q("gco", "isoType"): "mri:MD_DataIdentification"},
        )

        citation = ET.SubElement(identification, dialog.q("mri", "citation"))
        ci_citation = ET.SubElement(citation, dialog.q("cit", "CI_Citation"))
        dialog.xml_helper.free_text(ci_citation, "cit", "title", dialog.title_fields)

        alternate_values = {}
        for language, field in dialog.alternate_title_fields.items():
            value = field.text().strip()
            if value:
                alternate_values[language] = value
        if alternate_values:
            temp = {}
            for language in LANGUAGES:
                temp[language] = QLineEdit(alternate_values.get(language, ""))
            dialog.xml_helper.free_text(ci_citation, "cit", "alternateTitle", temp)

        # Add creation date
        creation_date = ET.SubElement(ci_citation, dialog.q("cit", "date"))
        ci_creation_date = ET.SubElement(creation_date, dialog.q("cit", "CI_Date"))
        date_value = ET.SubElement(ci_creation_date, dialog.q("cit", "date"))
        ET.SubElement(date_value, dialog.q("gco", "Date")).text = (
            dialog.resource_creation_date.date().toString("yyyy-MM-dd")
        )
        date_type = ET.SubElement(ci_creation_date, dialog.q("cit", "dateType"))
        date_type_code = ET.SubElement(date_type, dialog.q("cit", "CI_DateTypeCode"))
        date_type_code.set(
            "codeList",
            "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_DateTypeCode",
        )
        date_type_code.set("codeListValue", "creation")

        # Add revision date
        revision_date = ET.SubElement(ci_citation, dialog.q("cit", "date"))
        ci_revision_date = ET.SubElement(revision_date, dialog.q("cit", "CI_Date"))
        date_value = ET.SubElement(ci_revision_date, dialog.q("cit", "date"))
        ET.SubElement(date_value, dialog.q("gco", "Date")).text = (
            dialog.resource_revision_date.date().toString("yyyy-MM-dd")
        )
        date_type = ET.SubElement(ci_revision_date, dialog.q("cit", "dateType"))
        date_type_code = ET.SubElement(date_type, dialog.q("cit", "CI_DateTypeCode"))
        date_type_code.set(
            "codeList",
            "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_DateTypeCode",
        )
        date_type_code.set("codeListValue", "revision")

        identifier_element = ET.SubElement(ci_citation, dialog.q("cit", "identifier"))
        md_identifier = ET.SubElement(identifier_element, dialog.q("mcc", "MD_Identifier"))
        identifier_code = ET.SubElement(md_identifier, dialog.q("mcc", "code"))
        # Only add CharacterString if we have an actual ID
        id_text = str(uuid.uuid4())  # Generate a unique ID for this citation
        ET.SubElement(identifier_code, dialog.q("gco", "CharacterString")).text = id_text

        dialog.xml_helper.free_text(
            identification, "mri", "abstract", dialog.abstract_fields, set_nil_when_empty=True
        )

        status = ET.SubElement(identification, dialog.q("mri", "status"))
        status_code = ET.SubElement(status, dialog.q("mcc", "MD_ProgressCode"))
        status_code.set(
            "codeList",
            "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_ProgressCode",
        )
        status_code.set("codeListValue", dialog.status.currentData() or dialog.status.currentText())

        # Add resource POC - use full subtemplate XML if available
        if dialog.resource_poc_subtemplate_uuid and dialog.resource_poc_subtemplate_xml:
            # Use complete XML from GeoNetwork subtemplate
            try:
                ci_resp_elem = dialog.contact_manager.extract_ci_responsibility_from_subtemplate(
                    dialog.resource_poc_subtemplate_xml
                )

                if ci_resp_elem is not None:
                    # Wrap in pointOfContact element and add to identification
                    poc_elem = ET.SubElement(identification, dialog.q("mri", "pointOfContact"))
                    # Add UUID reference with proper xlink:href URL
                    if dialog.resource_poc_subtemplate_uuid:
                        poc_elem.set(dialog.q("xlink", "show"), "embed")
                        href_url = XLinkHrefBuilder.build_contact_href(
                            dialog.resource_poc_subtemplate_uuid,
                            process="cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact",
                        )
                        poc_elem.set(dialog.q("xlink", "href"), href_url)
                    ci_resp_copy = dialog.xml_helper.copy_element(ci_resp_elem)
                    # Force the correct role for POC
                    dialog.contact_manager.set_responsibility_role(ci_resp_copy, "pointOfContact")
                    poc_elem.append(ci_resp_copy)
                    print(
                        f"[Resource POC Export] Using subtemplate XML (UUID: {dialog.resource_poc_subtemplate_uuid})"
                    )
                else:
                    print(
                        "[Resource POC Export] Warning: CI_Responsibility not found in subtemplate XML, falling back to form data"
                    )
                    # Fallback to form-based construction
                    if (
                        dialog.resource_poc_name.text().strip()
                        or dialog.resource_poc_email.text().strip()
                    ):
                        dialog.contact_manager.append_ci_responsibility(
                            identification,
                            "mri:pointOfContact",
                            dialog.resource_poc_name.text().strip(),
                            dialog.resource_poc_email.text().strip(),
                            "pointOfContact",
                            uuidref=dialog.resource_poc_subtemplate_uuid,
                            multilingual_names=dialog.resource_poc_multilingual,
                            organisation=dialog.resource_poc_org.text().strip(),
                            multilingual_organisation=dialog.resource_poc_multilingual_org,
                        )
            except Exception as e:
                print(f"[Resource POC Export] Error: {e}")
                # Fallback to form-based construction
                if (
                    dialog.resource_poc_name.text().strip()
                    or dialog.resource_poc_email.text().strip()
                ):
                    dialog.contact_manager.append_ci_responsibility(
                        identification,
                        "mri:pointOfContact",
                        dialog.resource_poc_name.text().strip(),
                        dialog.resource_poc_email.text().strip(),
                        "pointOfContact",
                        uuidref=dialog.resource_poc_subtemplate_uuid,
                        multilingual_names=dialog.resource_poc_multilingual,
                        organisation=dialog.resource_poc_org.text().strip(),
                        multilingual_organisation=dialog.resource_poc_multilingual_org,
                    )
        elif dialog.resource_poc_name.text().strip() or dialog.resource_poc_email.text().strip():
            # Fallback: construct from form fields if no subtemplate XML
            dialog.contact_manager.append_ci_responsibility(
                identification,
                "mri:pointOfContact",
                dialog.resource_poc_name.text().strip(),
                dialog.resource_poc_email.text().strip(),
                "pointOfContact",
                uuidref=dialog.resource_poc_subtemplate_uuid,
                multilingual_names=dialog.resource_poc_multilingual,
                organisation=dialog.resource_poc_org.text().strip(),
                multilingual_organisation=dialog.resource_poc_multilingual_org,
            )

        # Add data owner - use full subtemplate XML if available
        if dialog.resource_owner_subtemplate_uuid and dialog.resource_owner_subtemplate_xml:
            # Use complete XML from GeoNetwork subtemplate
            try:
                ci_resp_elem = dialog.contact_manager.extract_ci_responsibility_from_subtemplate(
                    dialog.resource_owner_subtemplate_xml
                )

                if ci_resp_elem is not None:
                    # Wrap in pointOfContact element and add to identification
                    owner_elem = ET.SubElement(identification, dialog.q("mri", "pointOfContact"))
                    # Add UUID reference with proper xlink:href URL
                    if dialog.resource_owner_subtemplate_uuid:
                        owner_elem.set(dialog.q("xlink", "show"), "embed")
                        href_url = XLinkHrefBuilder.build_contact_href(
                            dialog.resource_owner_subtemplate_uuid,
                            process="cit:role/cit:CI_RoleCode/@codeListValue~owner",
                        )
                        owner_elem.set(dialog.q("xlink", "href"), href_url)
                    ci_resp_copy = dialog.xml_helper.copy_element(ci_resp_elem)
                    # Force the correct role for Owner
                    dialog.contact_manager.set_responsibility_role(ci_resp_copy, "owner")
                    owner_elem.append(ci_resp_copy)
                    print(
                        f"[Resource Owner Export] Using subtemplate XML (UUID: {dialog.resource_owner_subtemplate_uuid})"
                    )
                else:
                    print(
                        "[Resource Owner Export] Warning: CI_Responsibility not found in subtemplate XML, falling back to form data"
                    )
                    # Fallback to form-based construction
                    if (
                        dialog.resource_owner_name.text().strip()
                        or dialog.resource_owner_email.text().strip()
                    ):
                        dialog.contact_manager.append_ci_responsibility(
                            identification,
                            "mri:pointOfContact",
                            dialog.resource_owner_name.text().strip(),
                            dialog.resource_owner_email.text().strip(),
                            "owner",
                            uuidref=dialog.resource_owner_subtemplate_uuid,
                            multilingual_names=dialog.resource_owner_multilingual,
                            organisation=dialog.resource_owner_org.text().strip(),
                            multilingual_organisation=dialog.resource_owner_multilingual_org,
                        )
            except Exception as e:
                print(f"[Resource Owner Export] Error: {e}")
                # Fallback to form-based construction
                if (
                    dialog.resource_owner_name.text().strip()
                    or dialog.resource_owner_email.text().strip()
                ):
                    dialog.contact_manager.append_ci_responsibility(
                        identification,
                        "mri:pointOfContact",
                        dialog.resource_owner_name.text().strip(),
                        dialog.resource_owner_email.text().strip(),
                        "owner",
                        uuidref=dialog.resource_owner_subtemplate_uuid,
                        multilingual_names=dialog.resource_owner_multilingual,
                        organisation=dialog.resource_owner_org.text().strip(),
                        multilingual_organisation=dialog.resource_owner_multilingual_org,
                    )
        elif (
            dialog.resource_owner_name.text().strip() or dialog.resource_owner_email.text().strip()
        ):
            # Fallback: construct from form fields if no subtemplate XML
            dialog.contact_manager.append_ci_responsibility(
                identification,
                "mri:pointOfContact",
                dialog.resource_owner_name.text().strip(),
                dialog.resource_owner_email.text().strip(),
                "owner",
                uuidref=dialog.resource_owner_subtemplate_uuid,
                multilingual_names=dialog.resource_owner_multilingual,
                organisation=dialog.resource_owner_org.text().strip(),
                multilingual_organisation=dialog.resource_owner_multilingual_org,
            )

        topic = ET.SubElement(identification, dialog.q("mri", "topicCategory"))
        ET.SubElement(topic, dialog.q("mri", "MD_TopicCategoryCode")).text = (
            dialog.topic_category.currentData() or dialog.topic_category.currentText()
        )

        # Handle extent - either insert full subtemplate XML or manual coordinates
        extent = ET.SubElement(identification, dialog.q("mri", "extent"))

        # If a subtemplate extent was selected, try to insert its complete XML
        if dialog.extent_subtemplate_uuid and dialog.extent_subtemplate_xml:
            try:
                # Parse subtemplate XML and extract the EX_Extent element
                subtemplate_root = ET.fromstring(dialog.extent_subtemplate_xml.encode("utf-8"))

                # Find the EX_Extent element in the subtemplate
                ex_extent_elem = None
                for elem in subtemplate_root.iter():
                    # Handle namespace: {namespace}tag
                    tag_local = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
                    if tag_local == "EX_Extent":
                        ex_extent_elem = elem
                        break

                if ex_extent_elem is not None:
                    # Import the subtemplate element directly (deep copy)
                    ex_extent_copy = dialog.xml_helper.copy_element(ex_extent_elem)

                    # Clean xlink:href and other subtemplate attributes from the copied element
                    # (these should not be part of an embedded element)
                    xlink_ns = "{http://www.w3.org/1999/xlink}"
                    for el in ex_extent_copy.iter():
                        # Remove xlink:href attributes
                        if f"{xlink_ns}href" in el.attrib:
                            del el.attrib[f"{xlink_ns}href"]
                        # Remove xlink:show attributes
                        if f"{xlink_ns}show" in el.attrib:
                            del el.attrib[f"{xlink_ns}show"]
                        # Also remove uuidref if present
                        if "uuidref" in el.attrib:
                            del el.attrib["uuidref"]

                    extent.append(ex_extent_copy)
                    # Store subtemplate UUID reference as uuidref on the wrapper (mri:extent)
                    extent.set(dialog.q("xlink", "show"), "embed")
                    extent.set("uuidref", dialog.extent_subtemplate_uuid)
                    print(
                        f"[Extent Export] Using subtemplate extent XML (UUID: {dialog.extent_subtemplate_uuid})"
                    )
                else:
                    # Fallback to manual entry
                    raise ValueError("EX_Extent element not found in subtemplate")

            except Exception as e:
                print(f"[Extent Export] Error using subtemplate: {e}")
                print("[Extent Export] Falling back to manual coordinates")
                # Fallback to manual coordinates
                self._append_manual_extent(dialog, extent)
        else:
            # Use manual coordinates entry
            self._append_manual_extent(dialog, extent)

        maintenance = ET.SubElement(identification, dialog.q("mri", "resourceMaintenance"))
        maintenance_info = ET.SubElement(
            maintenance,
            dialog.q("che", "CHE_MD_MaintenanceInformation"),
            {dialog.q("gco", "isoType"): "mmi:MD_MaintenanceInformation"},
        )
        frequency = ET.SubElement(
            maintenance_info, dialog.q("mmi", "maintenanceAndUpdateFrequency")
        )
        frequency_code = ET.SubElement(frequency, dialog.q("mmi", "MD_MaintenanceFrequencyCode"))
        frequency_code.set(
            "codeList",
            "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_MaintenanceFrequencyCode",
        )
        frequency_code.set(
            "codeListValue",
            dialog.maintenance_frequency.currentData()
            or dialog.maintenance_frequency.currentText(),
        )

        # Export keywords from selected_keywords list with multilingual support
        # Group keywords by thesaurus and type
        keywords_by_thesaurus = {}
        for kw in dialog.selected_keywords:
            thesaurus = kw.get("thesaurus_key") or kw.get("thesaurus")  # Support both key names
            if thesaurus not in keywords_by_thesaurus:
                keywords_by_thesaurus[thesaurus] = {"type": kw["type"], "keywords": []}
            keywords_by_thesaurus[thesaurus]["keywords"].append(kw["labels"])

        for thesaurus_name, kw_data in keywords_by_thesaurus.items():
            keyword_group = ET.SubElement(identification, dialog.q("mri", "descriptiveKeywords"))
            md_keywords = ET.SubElement(keyword_group, dialog.q("mri", "MD_Keywords"))

            # Add all keywords for this thesaurus
            for labels_dict in kw_data["keywords"]:
                keyword_elem = ET.SubElement(md_keywords, dialog.q("mri", "keyword"))
                keyword_elem.set(dialog.q("xsi", "type"), "lan:PT_FreeText_PropertyType")

                # Default value (German if available, otherwise first available)
                default_label = (
                    labels_dict.get("de")
                    or labels_dict.get("DE")
                    or next(iter(labels_dict.values()))
                )
                ET.SubElement(keyword_elem, dialog.q("gco", "CharacterString")).text = default_label

                # Add multilingual text with all 5 languages (even if empty)
                free_text = ET.SubElement(keyword_elem, dialog.q("lan", "PT_FreeText"))
                for lang in LANGUAGES:
                    text_group = ET.SubElement(free_text, dialog.q("lan", "textGroup"))
                    localised = ET.SubElement(
                        text_group,
                        dialog.q("lan", "LocalisedCharacterString"),
                        {"locale": "#" + lang},
                    )
                    label = labels_dict.get(lang.lower()) or labels_dict.get(lang)
                    if label:
                        localised.text = label

            # Add keyword type with proper code list reference
            if kw_data["type"]:
                keyword_type_element = ET.SubElement(md_keywords, dialog.q("mri", "type"))
                keyword_type_code = ET.SubElement(
                    keyword_type_element, dialog.q("mri", "MD_KeywordTypeCode")
                )
                keyword_type_code.set(
                    "codeList",
                    "http://standards.iso.org/iso/19115/-3/resources/codeList.xml#MD_KeywordTypeCode",
                )
                keyword_type_code.set("codeListValue", kw_data["type"])

            # Add thesaurus reference with identifier
            if thesaurus_name:
                thesaurus_element = ET.SubElement(md_keywords, dialog.q("mri", "thesaurusName"))
                thesaurus_citation = ET.SubElement(
                    thesaurus_element, dialog.q("cit", "CI_Citation")
                )

                # Thesaurus info
                thesaurus_info = dialog.thesaurus_manager.get_thesaurus(thesaurus_name)

                # Title
                thesaurus_title = ET.SubElement(thesaurus_citation, dialog.q("cit", "title"))
                anchor = ET.SubElement(thesaurus_title, dialog.q("gcx", "Anchor"))
                if thesaurus_info.get("url"):
                    anchor.set(dialog.q("xlink", "href"), thesaurus_info["url"])
                anchor.text = thesaurus_info.get("title", thesaurus_name)

                # Publication date
                date_elem = ET.SubElement(thesaurus_citation, dialog.q("cit", "date"))
                ci_date = ET.SubElement(date_elem, dialog.q("cit", "CI_Date"))
                date_value = ET.SubElement(ci_date, dialog.q("cit", "date"))
                ET.SubElement(date_value, dialog.q("gco", "Date")).text = datetime.now().strftime(
                    "%Y-%m-%d"
                )
                date_type = ET.SubElement(ci_date, dialog.q("cit", "dateType"))
                date_code = ET.SubElement(date_type, dialog.q("cit", "CI_DateTypeCode"))
                date_code.set(
                    "codeList",
                    "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_DateTypeCode",
                )
                date_code.set("codeListValue", "publication")

                # Add thesaurus identifier if available
                thesaurus_id = ET.SubElement(thesaurus_citation, dialog.q("cit", "identifier"))
                md_identifier = ET.SubElement(thesaurus_id, dialog.q("mcc", "MD_Identifier"))
                code_elem = ET.SubElement(md_identifier, dialog.q("mcc", "code"))
                id_anchor = ET.SubElement(code_elem, dialog.q("gcx", "Anchor"))
                # Use thesaurus name as identifier
                id_anchor.set(
                    dialog.q("xlink", "href"), f"geonetwork.thesaurus.{thesaurus_name.lower()}"
                )
                id_anchor.text = f"geonetwork.thesaurus.{thesaurus_name.lower()}"

        legal = ET.SubElement(identification, dialog.q("mri", "resourceConstraints"))
        legal_constraints = ET.SubElement(legal, dialog.q("mco", "MD_LegalConstraints"))
        term_key = dialog.legal_constraint.currentData()
        term_label = dialog.legal_constraint.currentText()
        if term_key:
            other_constraints = ET.SubElement(
                legal_constraints, dialog.q("mco", "otherConstraints")
            )
            other_constraints.set(dialog.q("xsi", "type"), "lan:PT_FreeText_PropertyType")

            # Create gcx:Anchor with opendata.swiss link
            anchor = ET.SubElement(other_constraints, dialog.q("gcx", "Anchor"))
            # Map term_key to URL fragment (handle underscore conversion)
            url_fragment = term_key.lower().replace("_", "_")
            anchor.set(
                dialog.q("xlink", "href"),
                f"https://opendata.swiss/en/terms-of-use/#terms_{url_fragment}",
            )
            anchor.text = term_label

            # Get multilingual translations for the legal term
            multilingual_translations = dialog.translation_manager.get_multilingual_translation(
                "legalTerms", term_key
            )

            # Create PT_FreeText with multilingual content
            if multilingual_translations:
                pt_freetext = ET.SubElement(other_constraints, dialog.q("lan", "PT_FreeText"))
                for lang in LANGUAGES:
                    if lang in multilingual_translations:
                        text_group = ET.SubElement(pt_freetext, dialog.q("lan", "textGroup"))
                        localized_string = ET.SubElement(
                            text_group, dialog.q("lan", "LocalisedCharacterString")
                        )
                        # Map language code to locale ID (e.g., DE -> #DE)
                        localized_string.set("locale", f"#{lang}")
                        localized_string.text = multilingual_translations[lang]

        for row in range(dialog.associated_table.rowCount()):
            title_values = [
                dialog.xml_helper.table_text(dialog.associated_table, row, col) for col in range(5)
            ]
            association_type = dialog.xml_helper.table_combo_code(dialog.associated_table, row, 5)
            if not any(title_values) and not association_type:
                continue
            if not association_type:
                dialog.logger.debug(
                    "[Associated Resource] Skipping row %s: missing association type", row
                )
                continue
            associated = ET.SubElement(identification, dialog.q("mri", "associatedResource"))
            md_associated = ET.SubElement(associated, dialog.q("mri", "MD_AssociatedResource"))
            if any(title_values):
                # Wrap name in CI_Citation with title element (required by eCH-0271)
                name_element = ET.SubElement(md_associated, dialog.q("mri", "name"))
                ci_citation = ET.SubElement(name_element, dialog.q("cit", "CI_Citation"))
                fields = {
                    language: QLineEdit(title_values[index])
                    for index, language in enumerate(LANGUAGES)
                }
                dialog.xml_helper.free_text(ci_citation, "cit", "title", fields)
            association = ET.SubElement(md_associated, dialog.q("mri", "associationType"))
            association_code = ET.SubElement(association, dialog.q("mri", "DS_AssociationTypeCode"))
            association_code.set(
                "codeList",
                "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#DS_AssociationTypeCode",
            )
            association_code.set("codeListValue", association_type)

        resource_locale = ET.SubElement(identification, dialog.q("mri", "defaultLocale"))
        resource_pt_locale = ET.SubElement(resource_locale, dialog.q("lan", "PT_Locale"))
        resource_language = ET.SubElement(resource_pt_locale, dialog.q("lan", "language"))
        resource_language_code = ET.SubElement(resource_language, dialog.q("lan", "LanguageCode"))
        resource_language_code.set("codeList", "http://www.loc.gov/standards/iso639-2/")
        resource_language_code.set(
            "codeListValue",
            {"DE": "ger", "FR": "fre", "IT": "ita", "EN": "eng"}[
                dialog.default_resource_locale.currentText()
            ],
        )
        resource_encoding = ET.SubElement(resource_pt_locale, dialog.q("lan", "characterEncoding"))
        resource_encoding_code = ET.SubElement(
            resource_encoding, dialog.q("lan", "MD_CharacterSetCode")
        )
        resource_encoding_code.set(
            "codeList",
            "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_CharacterSetCode",
        )
        resource_encoding_code.set("codeListValue", "utf8")

        if dialog.subtopic_category.currentData():
            subtopic = ET.SubElement(identification, dialog.q("che", "subTopicCategory"))
            subtopic_code = ET.SubElement(subtopic, dialog.q("che", "CHE_MD_SubTopicCategoryCode"))
            subtopic_code.set(
                "codeList", "http://geocat.ch/che/codelists/CHE_MD_SubTopicCategoryCode"
            )
            subtopic_code.set(
                "codeListValue",
                dialog.subtopic_category.currentData() or dialog.subtopic_category.currentText(),
            )

        if dialog.basic_geodata.isChecked():
            basic = ET.SubElement(identification, dialog.q("che", "basicGeodata"))
            ET.SubElement(basic, dialog.q("gco", "Boolean")).text = "true"
            basic_info = ET.SubElement(identification, dialog.q("che", "basicGeodataInformation"))
            che_basic_info = ET.SubElement(
                basic_info, dialog.q("che", "CHE_MD_BasicGeodataInformation")
            )
            if dialog.basic_geodata_id.text().strip():
                geodata_id_value = dialog.basic_geodata_id.text().strip()
                # Create basicGeodataID with PT_FreeText_PropertyType (like in template)
                geodata_id = ET.SubElement(che_basic_info, dialog.q("che", "basicGeodataID"))
                # Manually create PT_FreeText structure to avoid _free_text helper
                geodata_id.set(dialog.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
                ET.SubElement(geodata_id, dialog.q("gco", "CharacterString")).text = (
                    geodata_id_value
                )
                free_text = ET.SubElement(geodata_id, dialog.q("lan", "PT_FreeText"))
                text_group = ET.SubElement(free_text, dialog.q("lan", "textGroup"))
                localised = ET.SubElement(
                    text_group, dialog.q("lan", "LocalisedCharacterString"), {"locale": "#DE"}
                )
                localised.text = geodata_id_value
            level = ET.SubElement(che_basic_info, dialog.q("che", "basicGeodataLegalLevel"))
            level_code = ET.SubElement(level, dialog.q("che", "CHE_MD_LevelCode"))
            level_code.set("codeList", "http://geocat.ch/che/codelists/CHE_MD_LevelCode")
            level_code.set(
                "codeListValue",
                dialog.basic_geodata_level.currentData()
                or dialog.basic_geodata_level.currentText(),
            )

        distribution = ET.SubElement(root, dialog.q("mdb", "distributionInfo"))
        md_distribution = ET.SubElement(distribution, dialog.q("mrd", "MD_Distribution"))
        transfer_options = ET.SubElement(md_distribution, dialog.q("mrd", "transferOptions"))
        digital_options = ET.SubElement(
            transfer_options, dialog.q("mrd", "MD_DigitalTransferOptions")
        )

        for row in range(dialog.online_table.rowCount()):
            url = dialog.xml_helper.table_text(dialog.online_table, row, 0)
            protocol = dialog.xml_helper.table_combo_code(dialog.online_table, row, 1)
            # Read name fields (columns 2-5: DE, FR, IT, EN)
            name_de = dialog.xml_helper.table_text(dialog.online_table, row, 2)
            name_fr = dialog.xml_helper.table_text(dialog.online_table, row, 3)
            name_it = dialog.xml_helper.table_text(dialog.online_table, row, 4)
            name_en = dialog.xml_helper.table_text(dialog.online_table, row, 5)
            # Read description fields (columns 6-9: DE, FR, IT, EN)
            description_de = dialog.xml_helper.table_text(dialog.online_table, row, 6)
            description_fr = dialog.xml_helper.table_text(dialog.online_table, row, 7)
            description_it = dialog.xml_helper.table_text(dialog.online_table, row, 8)
            description_en = dialog.xml_helper.table_text(dialog.online_table, row, 9)
            function = dialog.xml_helper.table_text(dialog.online_table, row, 10)
            if not any(
                (
                    url,
                    protocol,
                    name_de,
                    name_fr,
                    name_it,
                    name_en,
                    description_de,
                    description_fr,
                    description_it,
                    description_en,
                    function,
                )
            ):
                continue
            online = ET.SubElement(digital_options, dialog.q("mrd", "onLine"))
            ci_online = ET.SubElement(online, dialog.q("cit", "CI_OnlineResource"))
            linkage = ET.SubElement(ci_online, dialog.q("cit", "linkage"))
            linkage.set(dialog.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
            ET.SubElement(linkage, dialog.q("gco", "CharacterString")).text = url
            if protocol:
                protocol_element = ET.SubElement(ci_online, dialog.q("cit", "protocol"))
                ET.SubElement(protocol_element, dialog.q("gco", "CharacterString")).text = protocol
            # Write name with multilingual support
            if name_de or name_fr or name_it or name_en:
                name_fields = {
                    "DE": name_de or "",
                    "FR": name_fr or "",
                    "IT": name_it or "",
                    "EN": name_en or "",
                }
                # Remove empty values but keep the structure
                name_fields = {k: v for k, v in name_fields.items() if v}
                if name_fields:
                    name_element = ET.SubElement(ci_online, dialog.q("cit", "name"))
                    name_element.set(dialog.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
                    # Use first available value as default
                    default_name = next(iter(name_fields.values()))
                    ET.SubElement(name_element, dialog.q("gco", "CharacterString")).text = (
                        default_name
                    )
                    # Add multilingual translations
                    free_text = ET.SubElement(name_element, dialog.q("lan", "PT_FreeText"))
                    for language in ["DE", "FR", "IT", "EN"]:
                        if language in name_fields and name_fields[language]:
                            text_group = ET.SubElement(free_text, dialog.q("lan", "textGroup"))
                            localised = ET.SubElement(
                                text_group,
                                dialog.q("lan", "LocalisedCharacterString"),
                                {"locale": "#" + language},
                            )
                            localised.text = name_fields[language]
            # Write description with multilingual support
            if description_de or description_fr or description_it or description_en:
                desc_fields = {
                    "DE": description_de or "",
                    "FR": description_fr or "",
                    "IT": description_it or "",
                    "EN": description_en or "",
                }
                # Remove empty values but keep the structure
                desc_fields = {k: v for k, v in desc_fields.items() if v}
                if desc_fields:
                    dialog.xml_helper.free_text(
                        ci_online,
                        "cit",
                        "description",
                        {
                            "DE": QLineEdit(desc_fields.get("DE", "")),
                            "FR": QLineEdit(desc_fields.get("FR", "")),
                            "IT": QLineEdit(desc_fields.get("IT", "")),
                            "EN": QLineEdit(desc_fields.get("EN", "")),
                        },
                    )
            if function:
                function_element = ET.SubElement(ci_online, dialog.q("cit", "function"))
                function_code = ET.SubElement(
                    function_element, dialog.q("cit", "CI_OnLineFunctionCode")
                )
                function_code.set(
                    "codeList",
                    "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_OnLineFunctionCode",
                )
                function_code.set("codeListValue", function)

        # Clean up subtemplate attributes before returning (they're internal metadata, not for export)
        dialog.xml_helper.clean_subtemplate_attributes(root)

        ET.indent(root, space="  ")
        return root  # Return Element, not bytes - will be encoded when saving/exporting
