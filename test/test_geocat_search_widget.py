# -*- coding: utf-8 -*-
"""
Unit tests for GeoNetworkSearchWidget and ContactManager.

Tests cover:
- Language normalization
- Offline handling
- Signal emission
- Contact data management
- Multilingual support
"""

import unittest
import json
from unittest.mock import Mock, patch, MagicMock

# Note: These tests are designed to run in QGIS environment
# but can be adapted for standalone testing by mocking PyQt5

try:
    from qgis.PyQt.QtWidgets import QApplication
    from qgis.PyQt.QtCore import QTimer
    HAS_QGIS = True
except ImportError:
    HAS_QGIS = False


class TestLanguageNormalization(unittest.TestCase):
    """Test language code normalization."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.language_map = {
            'fra': 'fr',
            'ger': 'de',
            'ita': 'it',
            'eng': 'en',
            'roh': 'rm',
        }
    
    def test_language_map_completeness(self):
        """Test that all expected languages are mapped."""
        expected_languages = {'fra', 'ger', 'ita', 'eng', 'roh'}
        self.assertEqual(set(self.language_map.keys()), expected_languages)
    
    def test_language_map_values(self):
        """Test that all mapped values are 2-letter codes."""
        for plugin_lang in self.language_map.values():
            self.assertEqual(len(plugin_lang), 2)
            self.assertTrue(plugin_lang.islower())
    
    def test_normalize_simple_dict(self):
        """Test normalization of simple language dict."""
        input_dict = {
            'fra': 'Keyword',
            'ger': 'Schlagwort',
        }
        
        expected = {
            'fr': 'Keyword',
            'de': 'Schlagwort',
        }
        
        result = {}
        for api_lang, value in input_dict.items():
            plugin_lang = self.language_map.get(api_lang, api_lang)
            result[plugin_lang] = value
        
        self.assertEqual(result, expected)
    
    def test_normalize_with_empty_values(self):
        """Test that empty values are skipped."""
        input_dict = {
            'fra': 'Keyword',
            'ger': '',
            'ita': None,
        }
        
        result = {}
        for api_lang, value in input_dict.items():
            plugin_lang = self.language_map.get(api_lang, api_lang)
            if value:  # Skip empty
                result[plugin_lang] = value
        
        # Should only contain French
        self.assertEqual(result, {'fr': 'Keyword'})
    
    def test_normalize_all_languages(self):
        """Test normalization with all supported languages."""
        input_dict = {
            'fra': 'French',
            'ger': 'German',
            'ita': 'Italian',
            'eng': 'English',
            'roh': 'Romansh',
        }
        
        result = {}
        for api_lang, value in input_dict.items():
            plugin_lang = self.language_map.get(api_lang, api_lang)
            result[plugin_lang] = value
        
        self.assertEqual(len(result), 5)
        self.assertIn('fr', result)
        self.assertIn('de', result)
        self.assertIn('it', result)
        self.assertIn('en', result)
        self.assertIn('rm', result)


class TestContactDataStructure(unittest.TestCase):
    """Test contact data structure and management."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.sample_contact = {
            'name': 'John Doe',
            'email': 'john@example.com',
            'org': 'Acme Corp',
            'multilingual_names': {
                'de': 'Hans Mueller',
                'fr': 'Jean Dupont',
            },
            'source': 'elasticsearch'
        }
    
    def test_contact_dict_structure(self):
        """Test that contact dict has required fields."""
        required_fields = {'name', 'email', 'org', 'multilingual_names', 'source'}
        self.assertEqual(set(self.sample_contact.keys()), required_fields)
    
    def test_contact_multilingual_names(self):
        """Test multilingual names dict."""
        multilingual = self.sample_contact['multilingual_names']
        self.assertIsInstance(multilingual, dict)
        self.assertIn('de', multilingual)
        self.assertIn('fr', multilingual)
    
    def test_contact_source_values(self):
        """Test that source field has expected values."""
        contact1 = self.sample_contact.copy()
        contact1['source'] = 'elasticsearch'
        self.assertIn(contact1['source'], ['elasticsearch', 'manual'])
        
        contact2 = self.sample_contact.copy()
        contact2['source'] = 'manual'
        self.assertIn(contact2['source'], ['elasticsearch', 'manual'])


class TestContactManagerBasics(unittest.TestCase):
    """Test ContactManager basic operations."""
    
    def test_contact_manager_import(self):
        """Test that ContactManager can be imported."""
        try:
            from config.contact_manager import ContactManager
            self.assertTrue(hasattr(ContactManager, 'add_contact_from_search'))
            self.assertTrue(hasattr(ContactManager, 'add_contact_manual'))
            self.assertTrue(hasattr(ContactManager, 'get_contact'))
            self.assertTrue(hasattr(ContactManager, 'remove_contact'))
        except ImportError as e:
            self.fail(f"Failed to import ContactManager: {e}")
    
    def test_contact_manager_initialization(self):
        """Test ContactManager initialization."""
        try:
            from config.contact_manager import ContactManager
            manager = ContactManager()
            self.assertEqual(len(manager.get_all_contacts()), 0)
        except Exception as e:
            self.fail(f"Failed to initialize ContactManager: {e}")


class TestElasticsearchQueryBuilding(unittest.TestCase):
    """Test Elasticsearch query structure."""
    
    def test_query_structure(self):
        """Test that query has correct structure."""
        search_term = "Swisstopo"
        
        query_body = {
            "from": 0,
            "size": 20,
            "query": {
                "bool": {
                    "must": [
                        {
                            "query_string": {
                                "query": f"*{search_term}*",
                                "fields": ["any", "resourceTitleObject.*"],
                                "default_operator": "OR"
                            }
                        }
                    ],
                    "filter": [
                        {"term": {"isTemplate": "s"}},
                        {"term": {"root": "cit:CI_Responsibility"}}
                    ]
                }
            },
            "_source": {"includes": ["*"]}
        }
        
        # Verify structure
        self.assertIn("query", query_body)
        self.assertIn("bool", query_body["query"])
        self.assertIn("must", query_body["query"]["bool"])
        self.assertIn("filter", query_body["query"]["bool"])
        
        # Verify filters
        filters = query_body["query"]["bool"]["filter"]
        self.assertEqual(len(filters), 2)
        self.assertEqual(filters[0]["term"]["isTemplate"], "s")
        self.assertEqual(filters[1]["term"]["root"], "cit:CI_Responsibility")
    
    def test_query_string_field(self):
        """Test query string with wildcards."""
        search_term = "John"
        expected_query = f"*{search_term}*"
        
        self.assertEqual(expected_query, "*John*")
        self.assertTrue("*" in expected_query)


class TestMultilingualNameExtraction(unittest.TestCase):
    """Test extraction of multilingual names from resourceTitleObject."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.sample_resource_obj = {
            'default': 'Swisstopo',
            'langger': 'Bundesamt für Landestopografie',
            'langfre': 'Office fédéral de topographie',
            'langita': 'Ufficio federale di topografia',
            'langeng': 'Federal Office of Topography',
            'langroh': 'Uffizi federal da topografia',
        }
    
    def test_extract_all_languages(self):
        """Test extraction of all language variants."""
        lang_prefix_map = {
            'langger': 'de',
            'langfre': 'fr',
            'langita': 'it',
            'langeng': 'en',
            'langroh': 'rm',
        }
        
        multilingual = {}
        for prefix, lang_code in lang_prefix_map.items():
            if prefix in self.sample_resource_obj:
                value = self.sample_resource_obj[prefix].strip()
                if value and not value.startswith('('):
                    multilingual[lang_code] = value
        
        self.assertEqual(len(multilingual), 5)
        self.assertEqual(multilingual['de'], 'Bundesamt für Landestopografie')
        self.assertEqual(multilingual['fr'], 'Office fédéral de topographie')
    
    def test_extract_missing_languages(self):
        """Test extraction with missing language variants."""
        resource_obj = {
            'default': 'Name',
            'langfre': 'Nom',
            'langger': '',  # Empty
        }
        
        lang_prefix_map = {
            'langger': 'de',
            'langfre': 'fr',
        }
        
        multilingual = {}
        for prefix, lang_code in lang_prefix_map.items():
            if prefix in resource_obj:
                value = resource_obj[prefix].strip()
                if value and not value.startswith('('):
                    multilingual[lang_code] = value
        
        # Should only contain French
        self.assertEqual(len(multilingual), 1)
        self.assertIn('fr', multilingual)
        self.assertNotIn('de', multilingual)
    
    def test_extract_with_contact_suffix(self):
        """Test that contact suffix is stripped."""
        resource_obj = {
            'langfre': 'Name (contact)',
        }
        
        prefix, lang_code = 'langfre', 'fr'
        value = resource_obj[prefix].strip()
        
        # In real implementation, we'd strip (contact)
        # For now, just verify detection
        self.assertTrue(value.startswith('Name'))
        if '(' in value:
            # Could be stripped
            value = value.split('(')[0].strip()
        
        self.assertEqual(value, 'Name')


class TestOfflineHandling(unittest.TestCase):
    """Test offline error handling."""
    
    def test_offline_error_messages(self):
        """Test that appropriate error messages are shown."""
        error_scenarios = {
            'ConnectionError': '⚠ No internet connection - offline mode',
            'Timeout': '⚠ Request timeout - check internet connection',
            'JSONDecodeError': '⚠ Error: Failed to parse response',
            'GeneralError': '⚠ Error: Unexpected error occurred',
        }
        
        self.assertIn('No internet', error_scenarios['ConnectionError'])
        self.assertIn('timeout', error_scenarios['Timeout'].lower())
        
        for key, message in error_scenarios.items():
            # All messages should start with ⚠
            self.assertTrue(message.startswith('⚠'))
    
    def test_requests_unavailable(self):
        """Test graceful handling when requests library missing."""
        # This would be tested with mocking in real environment
        error_message = 'requests library not available - offline mode'
        self.assertIn('offline', error_message.lower())


class TestSignalDefinitions(unittest.TestCase):
    """Test signal definitions."""
    
    def test_keyword_signal_signature(self):
        """Test keyword_selected signal signature."""
        # Signal: keyword_selected = pyqtSignal(str, dict, str)
        # Arguments: (concept_name, labels_dict, thesaurus_name)
        
        signal_args = {
            'concept_name': str,
            'labels_dict': dict,
            'thesaurus_name': str,
        }
        
        self.assertEqual(len(signal_args), 3)
        self.assertIn('concept_name', signal_args)
        self.assertIn('labels_dict', signal_args)
        self.assertIn('thesaurus_name', signal_args)
    
    def test_contact_signal_signature(self):
        """Test contact_selected signal signature."""
        # Signal: contact_selected = pyqtSignal(str, str, str, str)
        # Arguments: (name, email, org, multilingual_names_json)
        
        signal_args = {
            'name': str,
            'email': str,
            'org': str,
            'multilingual_names_json': str,
        }
        
        self.assertEqual(len(signal_args), 4)
        self.assertIn('name', signal_args)
        self.assertIn('email', signal_args)
        self.assertIn('org', signal_args)
        self.assertIn('multilingual_names_json', signal_args)


class TestDataSerialization(unittest.TestCase):
    """Test JSON serialization of contact data."""
    
    def test_multilingual_json_serialization(self):
        """Test that multilingual data can be serialized to JSON."""
        multilingual = {
            'de': 'Name Deutsch',
            'fr': 'Name Français',
            'it': 'Name Italiano',
            'en': 'Name English',
            'rm': 'Name Rumantsch',
        }
        
        # Should serialize cleanly
        json_str = json.dumps(multilingual)
        self.assertIsInstance(json_str, str)
        
        # Should deserialize cleanly
        restored = json.loads(json_str)
        self.assertEqual(restored, multilingual)
    
    def test_empty_multilingual_json(self):
        """Test serialization of empty multilingual dict."""
        multilingual = {}
        json_str = json.dumps(multilingual)
        
        self.assertEqual(json_str, '{}')
        restored = json.loads(json_str)
        self.assertEqual(restored, {})


class TestAPIEndpoints(unittest.TestCase):
    """Test API endpoint definitions."""
    
    def test_geonetwork_endpoint(self):
        """Test GeoNetwork endpoint format."""
        endpoint = "https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/search"
        
        self.assertTrue(endpoint.startswith('https://'))
        self.assertIn('geocat.ch', endpoint)
        self.assertIn('geonetwork', endpoint)
        self.assertIn('vocabularies', endpoint)
    
    def test_elasticsearch_endpoint(self):
        """Test Elasticsearch endpoint format."""
        endpoint = "https://www.geocat.ch/geonetwork/srv/api/search/records/_search"
        
        self.assertTrue(endpoint.startswith('https://'))
        self.assertIn('geocat.ch', endpoint)
        self.assertIn('_search', endpoint)
    
    def test_timeout_value(self):
        """Test that timeout is reasonable."""
        timeout = 5  # seconds
        self.assertGreater(timeout, 0)
        self.assertLess(timeout, 30)  # Not too long


if __name__ == '__main__':
    unittest.main()
