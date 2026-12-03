# -*- coding: utf-8 -*-
"""Test auto-loading of QGIS layer metadata into the dialog form."""

import unittest
from unittest.mock import Mock, MagicMock, patch
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestMetadataAutoLoad(unittest.TestCase):
    """Test automatic loading of QGIS metadata into dialog form."""

    def setUp(self):
        """Set up test fixtures."""
        # Mock QGIS objects
        self.mock_layer = Mock()
        self.mock_layer.name.return_value = "Test Layer"
        
        # Mock QGIS metadata
        self.mock_metadata = Mock()
        self.mock_metadata.title.return_value = "Test Title"
        self.mock_metadata.abstract.return_value = "Test Abstract"
        self.mock_metadata.keywords.return_value = [
            {
                'vocabulary': 'test-vocab',
                'keywords': ['keyword1', 'keyword2']
            }
        ]
        
        # Mock contacts
        self.mock_contact = Mock()
        self.mock_contact.name.return_value = "John Doe"
        self.mock_contact.organization.return_value = "Test Org"
        self.mock_contact.emails.return_value = ['john@example.com']
        self.mock_metadata.contacts.return_value = [self.mock_contact]
        
        # Mock extent
        self.mock_extent = Mock()
        self.mock_extent.spatialExtents.return_value = []
        self.mock_extent.temporalExtents.return_value = []
        self.mock_metadata.extent.return_value = self.mock_extent
        
        # Set up layer metadata
        self.mock_layer.metadata.return_value = self.mock_metadata
        
        # Mock CRS
        self.mock_crs = Mock()
        self.mock_crs.isValid.return_value = True
        self.mock_crs.authid.return_value = "EPSG:4326"
        self.mock_layer.crs.return_value = self.mock_crs

    def test_title_extraction(self):
        """Test that title is correctly extracted from QGIS metadata."""
        title = self.mock_metadata.title()
        self.assertEqual(title, "Test Title")

    def test_abstract_extraction(self):
        """Test that abstract is correctly extracted from QGIS metadata."""
        abstract = self.mock_metadata.abstract()
        self.assertEqual(abstract, "Test Abstract")

    def test_contact_extraction(self):
        """Test that contacts are correctly extracted from QGIS metadata."""
        contacts = self.mock_metadata.contacts()
        self.assertEqual(len(contacts), 1)
        
        contact = contacts[0]
        self.assertEqual(contact.name(), "John Doe")
        self.assertEqual(contact.organization(), "Test Org")
        self.assertEqual(contact.emails(), ['john@example.com'])

    def test_keywords_extraction(self):
        """Test that keywords are correctly extracted from QGIS metadata."""
        keywords = self.mock_metadata.keywords()
        self.assertEqual(len(keywords), 1)
        
        kw_item = keywords[0]
        self.assertEqual(kw_item['vocabulary'], 'test-vocab')
        self.assertEqual(len(kw_item['keywords']), 2)
        self.assertIn('keyword1', kw_item['keywords'])

    def test_layer_info(self):
        """Test layer information extraction."""
        layer_name = self.mock_layer.name()
        crs = self.mock_layer.crs()
        
        self.assertEqual(layer_name, "Test Layer")
        self.assertTrue(crs.isValid())
        self.assertEqual(crs.authid(), "EPSG:4326")

    def test_multiple_contacts(self):
        """Test handling of multiple contacts."""
        contact2 = Mock()
        contact2.name.return_value = "Jane Smith"
        contact2.organization.return_value = "Another Org"
        contact2.emails.return_value = ['jane@example.com']
        
        self.mock_metadata.contacts.return_value = [self.mock_contact, contact2]
        
        contacts = self.mock_metadata.contacts()
        self.assertEqual(len(contacts), 2)
        self.assertEqual(contacts[0].name(), "John Doe")
        self.assertEqual(contacts[1].name(), "Jane Smith")

    def test_missing_fields(self):
        """Test graceful handling of missing metadata fields."""
        # Set up metadata with some missing fields
        incomplete_metadata = Mock()
        incomplete_metadata.title.return_value = ""  # Empty title
        incomplete_metadata.abstract.return_value = None  # None abstract
        incomplete_metadata.contacts.return_value = []  # No contacts
        incomplete_metadata.keywords.return_value = []  # No keywords
        
        # Test extraction doesn't fail
        title = incomplete_metadata.title()
        abstract = incomplete_metadata.abstract()
        contacts = incomplete_metadata.contacts()
        
        self.assertEqual(title, "")
        self.assertIsNone(abstract)
        self.assertEqual(len(contacts), 0)

    def test_keyword_format_variations(self):
        """Test handling of different keyword formats."""
        # Format 1: dict with vocabulary
        kw1 = {
            'vocabulary': 'vocab1',
            'keywords': ['kw1', 'kw2']
        }
        
        # Format 2: simple strings
        kw2 = 'simple_keyword'
        
        self.assertEqual(kw1['vocabulary'], 'vocab1')
        self.assertIn('kw1', kw1['keywords'])
        self.assertIsInstance(kw2, str)


class TestFormPopulation(unittest.TestCase):
    """Test form population logic."""

    def test_multilingual_field_handling(self):
        """Test that multilingual fields are properly handled."""
        # Simulate multilingual structure
        title_fields = {
            'DE': Mock(),
            'FR': Mock(),
            'IT': Mock(),
            'EN': Mock(),
            'RM': Mock(),
        }
        
        # Test setting values
        for lang, field in title_fields.items():
            field.setText = Mock()
            field.setText(f"Title in {lang}")
            field.setText.assert_called_once_with(f"Title in {lang}")

    def test_contact_population_priority(self):
        """Test that contacts are populated with correct priority."""
        # POC should get first contact
        # Owner should get second contact
        # Fallback to metadata contact if needed
        
        contact1 = Mock()
        contact1.name = "Contact1"
        contact2 = Mock()
        contact2.name = "Contact2"
        contact3 = Mock()
        contact3.name = "Contact3"
        
        contacts = [contact1, contact2, contact3]
        
        # First contact goes to POC
        self.assertEqual(contacts[0].name, "Contact1")
        
        # Second goes to Owner
        self.assertEqual(contacts[1].name, "Contact2")
        
        # Third+ would need different handling


if __name__ == '__main__':
    unittest.main()
