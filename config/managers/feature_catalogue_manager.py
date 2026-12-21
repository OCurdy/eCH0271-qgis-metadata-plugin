# coding=utf-8
"""Feature Catalogue Manager for auto-populating feature descriptions from QGIS layer.

This module handles automatic population of MD_FeatureCatalogue sections
in eCH-0271 metadata from QGIS layer attribute definitions.
"""

import logging
from datetime import datetime
from typing import Optional, Dict, List, Tuple
from lxml import etree
from qgis.core import QgsVectorLayer, QgsMapLayer
from ..constants import NAMESPACES

LOGGER = logging.getLogger('FeatureCatalogueManager')


class FeatureCatalogueManager:
    """Manages automatic population of FeatureCatalogue from QGIS layer."""

    def __init__(self):
        """Initialize the manager."""
        self.logger = LOGGER
        # Register namespaces for lxml serialization
        self.register_namespaces()

    def auto_populate_feature_catalogue(
        self,
        xml_root: etree._Element,
        layer: Optional[QgsMapLayer] = None,
        language: str = 'fra'
    ) -> Tuple[bool, str]:
        """
        Auto-populate FeatureCatalogue from QGIS layer attributes.

        Args:
            xml_root: Root element of the metadata XML
            layer: QGIS vector layer (if None, uses active layer)
            language: Language code (default: 'fra')

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Get the layer
            if layer is None:
                from qgis.core import QgsProject
                layer = QgsProject.instance().activeLayer()

            if not layer:
                return False, "No active layer found"

            if not isinstance(layer, QgsVectorLayer):
                return False, "Layer is not a vector layer"

            self.logger.info(f"[Feature Catalogue] Processing layer: {layer.name()}")

            # Extract layer information
            layer_name = layer.name()
            fields = layer.fields()
            field_data = self._extract_field_data(fields)

            if not field_data:
                return False, "Layer has no fields"

            self.logger.info(f"[Feature Catalogue] Found {len(field_data)} fields")

            # Build the FeatureCatalogue XML structure
            fc_element = self._build_feature_catalogue_xml(
                layer_name, field_data, language
            )

            # Replace or update the contentInfo section
            success, msg = self._update_xml_content_info(xml_root, fc_element)

            if success:
                self.logger.info(f"[Feature Catalogue] {msg}")
                return True, msg
            else:
                self.logger.warning(f"[Feature Catalogue] {msg}")
                return False, msg

        except Exception as e:
            error_msg = f"Error auto-populating FeatureCatalogue: {str(e)}"
            self.logger.error(f"[Feature Catalogue] {error_msg}")
            return False, error_msg

    def _extract_field_data(self, fields) -> List[Dict[str, str]]:
        """
        Extract field names and descriptions from QGIS layer fields.

        Priority order for description:
        1. Field alias (user-friendly name set in QGIS layer properties)
        2. Field comment (additional documentation)
        3. Field name (fallback to actual column name)

        Args:
            fields: QgsFields object from layer

        Returns:
            List of dicts with field_name and description
        """
        field_data = []

        for field in fields:
            field_name = field.name()
            
            # Get description: alias is the primary source (user-friendly label)
            # In QGIS metadata, alias is where users store human-readable field descriptions
            alias = field.alias()
            comment = field.comment()
            
            # Priority: alias > comment > field_name
            if alias and alias.strip():
                description = alias.strip()
            elif comment and comment.strip():
                description = comment.strip()
            else:
                description = field_name

            field_data.append({
                'name': field_name,
                'description': description,
                'type': field.typeName()
            })

            self.logger.debug(
                f"[Feature Catalogue] Field: {field_name} | Type: {field.typeName()} | Alias: '{alias}' | Comment: '{comment}' | Description: '{description}'"
            )

        return field_data

    def _build_feature_catalogue_xml(
        self,
        layer_name: str,
        field_data: List[Dict[str, str]],
        language: str
    ) -> etree._Element:
        """
        Build the MD_FeatureCatalogue XML element.

        Args:
            layer_name: Name of the layer
            field_data: List of field information dicts
            language: Language code

        Returns:
            Root XML element of FeatureCatalogue
        """
        # Create MD_FeatureCatalogue element with EMPTY nsmap
        # Empty nsmap tells lxml to inherit namespaces from parent
        # This prevents redundant xmlns declarations
        md_fc = etree.Element(
            f"{{{NAMESPACES['mrc']}}}MD_FeatureCatalogue",
            nsmap={}  # Empty nsmap = inherit from parent
        )

        # Create featureCatalogue wrapper
        feature_cat_wrapper = etree.SubElement(
            md_fc,
            f"{{{NAMESPACES['mrc']}}}featureCatalogue"
        )

        # Create FC_FeatureCatalogue
        fc_feature_cat = etree.SubElement(
            feature_cat_wrapper,
            f"{{{NAMESPACES['gfc']}}}FC_FeatureCatalogue"
        )

        # Add name
        name_elem = etree.SubElement(
            fc_feature_cat,
            f"{{{NAMESPACES['cat']}}}name"
        )
        name_elem.set(f"{{{NAMESPACES['xsi']}}}type", "lan:PT_FreeText_PropertyType")

        # Add CharacterString
        char_string = etree.SubElement(
            name_elem,
            f"{{{NAMESPACES['gco']}}}CharacterString"
        )
        char_string.text = layer_name

        # Add PT_FreeText
        pt_free_text = etree.SubElement(name_elem, f"{{{NAMESPACES['lan']}}}PT_FreeText")
        text_group = etree.SubElement(pt_free_text, f"{{{NAMESPACES['lan']}}}textGroup")
        localized_string = etree.SubElement(
            text_group,
            f"{{{NAMESPACES['lan']}}}LocalisedCharacterString",
            locale=f"#{language.upper()}"
        )
        localized_string.text = layer_name

        # Add other required elements
        scope = etree.SubElement(fc_feature_cat, f"{{{NAMESPACES['cat']}}}scope")
        scope.set(f"{{{NAMESPACES['gco']}}}nilReason", "missing")

        version_num = etree.SubElement(
            fc_feature_cat,
            f"{{{NAMESPACES['cat']}}}versionNumber"
        )
        version_num.set(f"{{{NAMESPACES['gco']}}}nilReason", "missing")

        # Add versionDate with today's date
        version_date = etree.SubElement(
            fc_feature_cat,
            f"{{{NAMESPACES['cat']}}}versionDate"
        )
        date_elem = etree.SubElement(version_date, f"{{{NAMESPACES['gco']}}}Date")
        date_elem.text = datetime.now().strftime("%Y-%m-%d")

        # Add producer
        producer = etree.SubElement(fc_feature_cat, f"{{{NAMESPACES['gfc']}}}producer")
        producer.set(f"{{{NAMESPACES['gco']}}}nilReason", "missing")

        # Add featureType
        feature_type = etree.SubElement(
            fc_feature_cat,
            f"{{{NAMESPACES['gfc']}}}featureType"
        )
        fc_feature_type = etree.SubElement(
            feature_type,
            f"{{{NAMESPACES['gfc']}}}FC_FeatureType"
        )

        # Add typeName
        type_name = etree.SubElement(
            fc_feature_type,
            f"{{{NAMESPACES['gfc']}}}typeName"
        )
        type_name.text = layer_name

        # Add isAbstract
        is_abstract = etree.SubElement(
            fc_feature_type,
            f"{{{NAMESPACES['gfc']}}}isAbstract"
        )
        is_abstract.set(f"{{{NAMESPACES['gco']}}}nilReason", "missing")

        # Add field attributes
        for field in field_data:
            self._add_feature_attribute(
                fc_feature_type,
                field,
                language
            )

        # Add featureCatalogue reference
        fc_ref = etree.SubElement(
            fc_feature_type,
            f"{{{NAMESPACES['gfc']}}}featureCatalogue"
        )
        fc_ref.set(f"{{{NAMESPACES['gco']}}}nilReason", "missing")

        return md_fc

    def _add_feature_attribute(
        self,
        fc_feature_type: etree._Element,
        field: Dict[str, str],
        language: str
    ) -> None:
        """
        Add a single feature attribute to FC_FeatureType.

        Args:
            fc_feature_type: Parent FC_FeatureType element
            field: Field information dict
            language: Language code
        """
        # Create carrierOfCharacteristics wrapper
        carrier = etree.SubElement(
            fc_feature_type,
            f"{{{NAMESPACES['gfc']}}}carrierOfCharacteristics"
        )

        # Create FC_FeatureAttribute
        fc_attr = etree.SubElement(
            carrier,
            f"{{{NAMESPACES['gfc']}}}FC_FeatureAttribute"
        )

        # Add memberName
        member_name = etree.SubElement(
            fc_attr,
            f"{{{NAMESPACES['gfc']}}}memberName"
        )
        member_name.text = field['name']

        # Add definition with PT_FreeText
        definition = etree.SubElement(
            fc_attr,
            f"{{{NAMESPACES['gfc']}}}definition"
        )
        definition.set(f"{{{NAMESPACES['gco']}}}nilReason", "missing")
        definition.set(f"{{{NAMESPACES['xsi']}}}type", "lan:PT_FreeText_PropertyType")

        # Add CharacterString
        char_string = etree.SubElement(
            definition,
            f"{{{NAMESPACES['gco']}}}CharacterString"
        )
        char_string.text = field['description']

        # Add PT_FreeText
        pt_free_text = etree.SubElement(
            definition,
            f"{{{NAMESPACES['lan']}}}PT_FreeText"
        )
        text_group = etree.SubElement(
            pt_free_text,
            f"{{{NAMESPACES['lan']}}}textGroup"
        )
        localized_string = etree.SubElement(
            text_group,
            f"{{{NAMESPACES['lan']}}}LocalisedCharacterString",
            locale=f"#{language.upper()}"
        )
        localized_string.text = field['description']

        # Add cardinality
        cardinality = etree.SubElement(
            fc_attr,
            f"{{{NAMESPACES['gfc']}}}cardinality"
        )
        cardinality.set(f"{{{NAMESPACES['gco']}}}nilReason", "missing")

    def _update_xml_content_info(
        self,
        xml_root: etree._Element,
        fc_element: etree._Element
    ) -> Tuple[bool, str]:
        """
        Replace or update the contentInfo section with new FeatureCatalogue.

        Args:
            xml_root: Root XML element
            fc_element: New MD_FeatureCatalogue element

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Find all mdb:contentInfo elements
            content_info_elements = xml_root.findall(
                f".//{{{NAMESPACES['mdb']}}}contentInfo"
            )

            # Look for existing MD_FeatureCatalogue in any contentInfo
            for content_info in content_info_elements:
                md_fc = content_info.find(
                    f"{{{NAMESPACES['mrc']}}}MD_FeatureCatalogue"
                )
                if md_fc is not None:
                    # Replace the existing MD_FeatureCatalogue
                    content_info.remove(md_fc)
                    content_info.append(fc_element)
                    self.logger.info("[Feature Catalogue] Replaced existing FeatureCatalogue")
                    return True, "FeatureCatalogue updated"

            # No existing MD_FeatureCatalogue found, create new contentInfo section
            # Wrap fc_element in a new contentInfo
            new_content_info = etree.Element(
                f"{{{NAMESPACES['mdb']}}}contentInfo"
            )
            new_content_info.append(fc_element)

            # According to ISO 19115-3 schema, contentInfo must come AFTER identificationInfo
            # but BEFORE distributionInfo. Find the correct insertion point.
            # First try to find identificationInfo (required element)
            id_info = xml_root.find(
                f".//{{{NAMESPACES['mdb']}}}identificationInfo"
            )
            
            if id_info is not None:
                # Insert after identificationInfo
                index = list(xml_root).index(id_info) + 1
                xml_root.insert(index, new_content_info)
                self.logger.info("[Feature Catalogue] Created new contentInfo section after identificationInfo")
            else:
                # Fallback: try to insert before distributionInfo
                dist_info = xml_root.find(
                    f".//{{{NAMESPACES['mdb']}}}distributionInfo"
                )
                if dist_info is not None:
                    index = list(xml_root).index(dist_info)
                    xml_root.insert(index, new_content_info)
                    self.logger.info("[Feature Catalogue] Created new contentInfo section before distributionInfo")
                else:
                    # Last resort: insert at the end
                    xml_root.append(new_content_info)
                    self.logger.info("[Feature Catalogue] Created new contentInfo section at end")

            return True, "FeatureCatalogue created and added"

        except Exception as e:
            error_msg = f"Error updating XML contentInfo: {str(e)}"
            self.logger.error(f"[Feature Catalogue] {error_msg}")
            return False, error_msg

    @staticmethod
    def register_namespaces() -> None:
        """Register all required namespaces with lxml."""
        for prefix, uri in NAMESPACES.items():
            etree.register_namespace(prefix, uri)
