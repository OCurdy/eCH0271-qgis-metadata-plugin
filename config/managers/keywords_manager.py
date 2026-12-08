# -*- coding: utf-8 -*-
"""Keywords management for eCH-0271 metadata."""

import json
from typing import Dict, List, Optional


class KeywordsManager:
    """
    Manages keyword data for metadata.
    
    Handles extraction, storage, and XML generation of keywords
    from GeoNetwork vocabularies/thesaurus.
    """
    
    def __init__(self):
        """Initialize keywords manager."""
        self.keywords: List[Dict] = []
    
    def add_keyword(self, value: str, uri: str, thesaurus_key: str, 
                   labels: Dict[str, str]) -> None:
        """
        Add a keyword from search results.
        
        Args:
            value: Keyword value (default language)
            uri: Keyword URI from thesaurus
            thesaurus_key: Thesaurus identifier
            labels: Multilingual labels dict {lang_code: label_value}
        """
        keyword = {
            'value': value,
            'uri': uri,
            'thesaurus_key': thesaurus_key,
            'labels': labels or {},
            'source': 'thesaurus'
        }
        self.keywords.append(keyword)
    
    def add_keyword_manual(self, value: str, thesaurus_key: str = '') -> None:
        """
        Add a keyword manually.
        
        Args:
            value: Keyword value
            thesaurus_key: Thesaurus identifier (optional)
        """
        keyword = {
            'value': value,
            'uri': '',
            'thesaurus_key': thesaurus_key,
            'labels': {},
            'source': 'manual'
        }
        self.keywords.append(keyword)
    
    def get_keyword(self, index: int) -> Optional[Dict]:
        """
        Get keyword at given index.
        
        Args:
            index: Keyword index
            
        Returns:
            Keyword dict or None
        """
        if 0 <= index < len(self.keywords):
            return self.keywords[index]
        return None
    
    def remove_keyword(self, index: int) -> bool:
        """
        Remove keyword at given index.
        
        Args:
            index: Keyword index
            
        Returns:
            True if removed, False if index out of range
        """
        if 0 <= index < len(self.keywords):
            self.keywords.pop(index)
            return True
        return False
    
    def get_all_keywords(self) -> List[Dict]:
        """Get all keywords."""
        return self.keywords.copy()
    
    def clear_keywords(self) -> None:
        """Clear all keywords."""
        self.keywords.clear()
    
    def get_label_for_language(self, keyword_index: int, language: str) -> Optional[str]:
        """
        Get translated label for a keyword in specific language.
        
        Args:
            keyword_index: Keyword index
            language: Language code (fr, de, it, en, rm)
            
        Returns:
            Translated label or None
        """
        keyword = self.get_keyword(keyword_index)
        if not keyword:
            return None
        
        # Try exact language match
        if language in keyword['labels']:
            return keyword['labels'][language]
        
        # Fallback to default value
        return keyword.get('value')
    
    def export_to_dict(self) -> Dict:
        """
        Export keywords to dictionary.
        
        Returns:
            Dict with keywords data
        """
        return {
            'keywords': [
                {
                    'value': k['value'],
                    'uri': k['uri'],
                    'thesaurus_key': k['thesaurus_key'],
                    'labels': k['labels'],
                    'source': k['source']
                }
                for k in self.keywords
            ]
        }
    
    def import_from_dict(self, data: Dict) -> None:
        """
        Import keywords from dictionary.
        
        Args:
            data: Dict with keywords data
        """
        self.keywords.clear()
        for keyword_data in data.get('keywords', []):
            self.keywords.append({
                'value': keyword_data.get('value', ''),
                'uri': keyword_data.get('uri', ''),
                'thesaurus_key': keyword_data.get('thesaurus_key', ''),
                'labels': keyword_data.get('labels', {}),
                'source': keyword_data.get('source', 'imported')
            })
    
    def to_xml_dict(self, keyword_index: int) -> Optional[Dict]:
        """
        Convert keyword to XML-ready dict.
        
        Args:
            keyword_index: Keyword index
            
        Returns:
            Dict formatted for XML generation or None
        """
        keyword = self.get_keyword(keyword_index)
        if not keyword:
            return None
        
        return {
            'value': keyword['value'],
            'uri': keyword['uri'],
            'thesaurus_key': keyword['thesaurus_key'],
            'labels': keyword['labels']
        }
