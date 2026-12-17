# coding=utf-8
"""Tests for FeatureCatalogueManager.

Tests the automatic population of MD_FeatureCatalogue from QGIS layer attributes.
Can run standalone without QGIS installed.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest
from unittest.mock import Mock
from lxml import etree

NAMESPACES = {
    'mdb': 'http://www.isotc211.org/2005/mdb',
    'mrc': 'http://www.isotc211.org/2005/mrc',
    'gfc': 'http://www.isotc211.org/2005/gfc',
    'cit': 'http://www.isotc211.org/2005/cit',
    'gco': 'http://www.isotc211.org/2005/gco',
    'lan': 'http://www.isotc211.org/2005/lan',
    'xsi': 'http://www.w3.org/2001/XMLSchema-instance',
    'cat': 'http://www.isotc211.org/2005/cat',
}


class TestFeatureCatalogueManager(unittest.TestCase):
    """Test FeatureCatalogueManager basic functionality."""

    def setUp(self):
        """Set up test fixtures."""
        # Import here to avoid QGIS dependency at module load
        try:
            from config.managers.feature_catalogue_manager import FeatureCatalogueManager
            self.manager = FeatureCatalogueManager()
        except ImportError:
            self.skipTest("QGIS not available")

    def test_manager_initialization(self):
        """Test that manager initializes correctly."""
        self.assertIsNotNone(self.manager)
        self.assertIsNotNone(self.manager.logger)

    def test_extract_field_data_basic(self):
        """Test extracting field data from QGIS layer."""
        # Create mock fields
        mock_field1 = Mock()
        mock_field1.name.return_value = "ID_PERIM"
        mock_field1.alias.return_value = "Identifiant du périmètre"
        mock_field1.comment.return_value = ""
        mock_field1.typeName.return_value = "String"

        mock_field2 = Mock()
        mock_field2.name.return_value = "NAME"
        mock_field2.alias.return_value = "Nom du périmètre"
        mock_field2.comment.return_value = ""
        mock_field2.typeName.return_value = "String"

        mock_fields = [mock_field1, mock_field2]

        # Test extraction
        field_data = self.manager._extract_field_data(mock_fields)

        self.assertEqual(len(field_data), 2)
        self.assertEqual(field_data[0]['name'], "ID_PERIM")
        self.assertEqual(field_data[0]['description'], "Identifiant du périmètre")
        self.assertEqual(field_data[1]['name'], "NAME")
        self.assertEqual(field_data[1]['description'], "Nom du périmètre")

    def test_extract_field_data_with_comment(self):
        """Test that comment is used when alias is empty."""
        mock_field = Mock()
        mock_field.name.return_value = "FIELD1"
        mock_field.alias.return_value = ""  # Empty alias
        mock_field.comment.return_value = "Description from comment"
        mock_field.typeName.return_value = "String"

        field_data = self.manager._extract_field_data([mock_field])

        self.assertEqual(len(field_data), 1)
        self.assertEqual(field_data[0]['description'], "Description from comment")

    def test_extract_field_data_fallback_to_name(self):
        """Test that field name is used when alias and comment are empty."""
        mock_field = Mock()
        mock_field.name.return_value = "FIELDNAME"
        mock_field.alias.return_value = ""
        mock_field.comment.return_value = ""
        mock_field.typeName.return_value = "String"

        field_data = self.manager._extract_field_data([mock_field])

        self.assertEqual(len(field_data), 1)
        self.assertEqual(field_data[0]['description'], "FIELDNAME")

    def test_build_feature_catalogue_xml_structure(self):
        """Test that FeatureCatalogue XML is built with correct structure."""
        field_data = [
            {'name': 'ID_PERIM', 'description': 'Identifiant', 'type': 'String'},
            {'name': 'NAME', 'description': 'Nom', 'type': 'String'},
        ]

        fc_element = self.manager._build_feature_catalogue_xml(
            'Test_Layer',
            field_data,
            'fra'
        )

        # Check root element
        self.assertEqual(fc_element.tag, f"{{{NAMESPACES['mrc']}}}MD_FeatureCatalogue")

        # Check featureCatalogue wrapper exists
        feature_cat = fc_element.find(
            'mrc:featureCatalogue/gfc:FC_FeatureCatalogue',
            namespaces=NAMESPACES
        )
        self.assertIsNotNone(feature_cat)

        # Check layer name
        name_elem = feature_cat.find('cat:name/gco:CharacterString', namespaces=NAMESPACES)
        self.assertIsNotNone(name_elem)
        self.assertEqual(name_elem.text, 'Test_Layer')

        # Check featureType
        feature_type = feature_cat.find(
            'gfc:featureType/gfc:FC_FeatureType',
            namespaces=NAMESPACES
        )
        self.assertIsNotNone(feature_type)

        # Check typeName
        type_name = feature_type.find('gfc:typeName/gco:CharacterString', namespaces=NAMESPACES)
        self.assertIsNotNone(type_name)
        self.assertEqual(type_name.text, 'Test_Layer')

    def test_build_feature_catalogue_attributes_count(self):
        """Test that all fields are added as attributes."""
        field_data = [
            {'name': 'ID_PERIM', 'description': 'Identifiant', 'type': 'String'},
            {'name': 'NAME', 'description': 'Nom', 'type': 'String'},
            {'name': 'RESPONS', 'description': 'Responsable', 'type': 'String'},
        ]

        fc_element = self.manager._build_feature_catalogue_xml(
            'Test_Layer',
            field_data,
            'fra'
        )

        # Count carrierOfCharacteristics
        carriers = fc_element.findall(
            './/gfc:carrierOfCharacteristics',
            namespaces=NAMESPACES
        )
        self.assertEqual(len(carriers), 3)

    def test_build_feature_catalogue_attribute_names(self):
        """Test that attribute memberNames are correct."""
        field_data = [
            {'name': 'ID_PERIM', 'description': 'Identifiant', 'type': 'String'},
            {'name': 'NAME', 'description': 'Nom', 'type': 'String'},
        ]

        fc_element = self.manager._build_feature_catalogue_xml(
            'Test_Layer',
            field_data,
            'fra'
        )

        # Get memberNames
        member_names = fc_element.findall(
            './/gfc:memberName/gco:CharacterString',
            namespaces=NAMESPACES
        )
        member_texts = [elem.text for elem in member_names]

        self.assertIn('ID_PERIM', member_texts)
        self.assertIn('NAME', member_texts)

    def test_add_feature_attribute_multilingual(self):
        """Test that feature attributes include PT_FreeText."""
        field = {
            'name': 'ID_PERIM',
            'description': 'Identifiant du périmètre',
            'type': 'String'
        }

        # Create parent element
        fc_feature_type = etree.Element(f"{{{NAMESPACES['gfc']}}}FC_FeatureType")

        # Add attribute
        self.manager._add_feature_attribute(fc_feature_type, field, 'fra')

        # Check carrierOfCharacteristics exists
        carrier = fc_feature_type.find(
            'gfc:carrierOfCharacteristics',
            namespaces=NAMESPACES
        )
        self.assertIsNotNone(carrier)

        # Check PT_FreeText exists
        pt_free_text = carrier.find(
            './/lan:PT_FreeText',
            namespaces=NAMESPACES
        )
        self.assertIsNotNone(pt_free_text)

        # Check localized string
        localized = carrier.find(
            './/lan:LocalisedCharacterString',
            namespaces=NAMESPACES
        )
        self.assertIsNotNone(localized)
        self.assertEqual(localized.text, 'Identifiant du périmètre')
        self.assertEqual(localized.get('locale'), '#FRA')

    def test_generated_xml_has_required_elements(self):
        """Test that generated XML has all required elements."""
        field_data = [
            {'name': 'ID_PERIM', 'description': 'Identifiant', 'type': 'String'},
        ]

        fc_element = self.manager._build_feature_catalogue_xml(
            'Test_Layer',
            field_data,
            'fra'
        )

        # Convert to string and check structure
        xml_string = etree.tostring(fc_element, pretty_print=True, encoding='unicode')

        # Check required elements
        self.assertIn('MD_FeatureCatalogue', xml_string)
        self.assertIn('FC_FeatureCatalogue', xml_string)
        self.assertIn('FC_FeatureType', xml_string)
        self.assertIn('FC_FeatureAttribute', xml_string)

    def test_generated_xml_well_formed(self):
        """Test that generated XML is well-formed."""
        field_data = [
            {'name': 'ID_PERIM', 'description': 'Identifiant', 'type': 'String'},
        ]

        fc_element = self.manager._build_feature_catalogue_xml(
            'Test_Layer',
            field_data,
            'fra'
        )

        # Try to serialize - will fail if not well-formed
        try:
            xml_bytes = etree.tostring(fc_element, encoding='utf-8')
            self.assertIsNotNone(xml_bytes)
        except Exception as e:
            self.fail(f"Generated XML is not well-formed: {e}")

    def test_multilingual_text_fields(self):
        """Test that text content is in both CharacterString and PT_FreeText."""
        field_data = [
            {'name': 'ID_PERIM', 'description': 'Identifiant du périmètre', 'type': 'String'},
        ]

        fc_element = self.manager._build_feature_catalogue_xml(
            'Test_Layer',
            field_data,
            'fra'
        )

        # Find both CharacterString and LocalisedCharacterString
        char_string = fc_element.find(
            './/gfc:carrierOfCharacteristics/gfc:FC_FeatureAttribute/gfc:definition/gco:CharacterString',
            namespaces=NAMESPACES
        )
        localized_string = fc_element.find(
            './/gfc:carrierOfCharacteristics/gfc:FC_FeatureAttribute/gfc:definition/lan:PT_FreeText/lan:LocalisedCharacterString',
            namespaces=NAMESPACES
        )

        self.assertIsNotNone(char_string)
        self.assertIsNotNone(localized_string)
        self.assertEqual(char_string.text, 'Identifiant du périmètre')
        self.assertEqual(localized_string.text, 'Identifiant du périmètre')


if __name__ == '__main__':
    unittest.main()
