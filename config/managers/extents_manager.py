# -*- coding: utf-8 -*-
"""Extent management for eCH-0271 metadata."""

import json
from typing import Dict, List, Optional


class ExtentsManager:
    """
    Manages extent (EX_Extent) data for metadata.
    
    Handles extraction, storage, and XML generation of spatial and temporal
    extent information from Elasticsearch search results.
    """
    
    def __init__(self):
        """Initialize extents manager."""
        self.extents: List[Dict] = []
    
    def add_extent_from_search(self, uuid: str, title: str, email: str = '',
                              org: str = '', change_date: str = '') -> None:
        """
        Add an extent from Elasticsearch search result.
        
        Args:
            uuid: Extent UUID from GeoNetwork
            title: Extent title
            email: Associated email if available
            org: Associated organization if available
            change_date: Last change date
        """
        extent = {
            'uuid': uuid,
            'title': title,
            'email': email,
            'org': org,
            'changeDate': change_date,
            'xml_content': None,  # Will be populated when fetched
            'source': 'elasticsearch'
        }
        self.extents.append(extent)
    
    def add_extent_manual(self, title: str, uuid: str = '') -> None:
        """
        Add an extent manually.
        
        Args:
            title: Extent title
            uuid: Extent UUID if known
        """
        extent = {
            'uuid': uuid,
            'title': title,
            'email': '',
            'org': '',
            'changeDate': '',
            'xml_content': None,
            'source': 'manual'
        }
        self.extents.append(extent)
    
    def set_extent_xml(self, index: int, xml_content: str) -> bool:
        """
        Set the full XML content for an extent.
        
        Args:
            index: Extent index
            xml_content: Full XML content from GeoNetwork
            
        Returns:
            True if set successfully, False if index out of range
        """
        if 0 <= index < len(self.extents):
            self.extents[index]['xml_content'] = xml_content
            return True
        return False
    
    def get_extent(self, index: int) -> Optional[Dict]:
        """
        Get extent at given index.
        
        Args:
            index: Extent index
            
        Returns:
            Extent dict or None
        """
        if 0 <= index < len(self.extents):
            return self.extents[index]
        return None
    
    def remove_extent(self, index: int) -> bool:
        """
        Remove extent at given index.
        
        Args:
            index: Extent index
            
        Returns:
            True if removed, False if index out of range
        """
        if 0 <= index < len(self.extents):
            self.extents.pop(index)
            return True
        return False
    
    def get_all_extents(self) -> List[Dict]:
        """Get all extents."""
        return self.extents.copy()
    
    def clear_extents(self) -> None:
        """Clear all extents."""
        self.extents.clear()
    
    def export_to_dict(self) -> Dict:
        """
        Export extents to dictionary.
        
        Returns:
            Dict with extents data
        """
        return {
            'extents': [
                {
                    'uuid': e['uuid'],
                    'title': e['title'],
                    'xml_content': e['xml_content']
                }
                for e in self.extents
            ]
        }
    
    def import_from_dict(self, data: Dict) -> None:
        """
        Import extents from dictionary.
        
        Args:
            data: Dict with extents data
        """
        self.extents.clear()
        for extent_data in data.get('extents', []):
            self.extents.append({
                'uuid': extent_data.get('uuid', ''),
                'title': extent_data.get('title', ''),
                'email': '',
                'org': '',
                'changeDate': '',
                'xml_content': extent_data.get('xml_content'),
                'source': 'imported'
            })
    
    def to_xml_dict(self, extent_index: int) -> Optional[Dict]:
        """
        Convert extent to XML-ready dict.
        
        Args:
            extent_index: Extent index
            
        Returns:
            Dict formatted for XML generation or None
        """
        extent = self.get_extent(extent_index)
        if not extent:
            return None
        
        return {
            'uuid': extent['uuid'],
            'title': extent['title'],
            'xml_content': extent['xml_content'],
            'source': extent['source']
        }
