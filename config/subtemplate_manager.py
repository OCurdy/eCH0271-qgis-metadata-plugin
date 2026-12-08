# -*- coding: utf-8 -*-
"""Subtemplate management for eCH-0271 metadata.

Handles retrieval and insertion of complete XML subtemplates from GeoNetwork.
Supports CI_Responsibility (contacts) and EX_Extent (spatial/temporal extents).
"""

import json
from typing import Dict, Optional, Tuple
from xml.etree import ElementTree as ET

try:
    import requests
except ImportError:
    requests = None


class SubtemplateManager:
    """
    Manages subtemplates from GeoNetwork.
    
    Retrieves complete XML from GeoNetwork subtemplates by UUID and inserts
    them into the final metadata XML.
    """
    
    GEONETWORK_URL = "https://www.geocat.ch/geonetwork"
    
    # API endpoints
    SEARCH_ENDPOINT = "/srv/api/search/records/_search"
    GET_ENDPOINT = "/srv/api/records/{uuid}/formatters/xml"
    
    # Subtemplate types
    SUBTEMPLATE_TYPES = {
        'contact': 'cit:CI_Responsibility',
        'extent': 'gex:EX_Extent',
    }
    
    def __init__(self):
        """Initialize subtemplate manager."""
        self.cache: Dict[str, str] = {}  # UUID -> XML cache
    
    def search_subtemplates(self, search_term: str, subtemplate_type: str = 'contact',
                           language: str = 'fra', limit: int = 20) -> list:
        """
        Search for subtemplates in GeoNetwork.
        
        Args:
            search_term: Search query term
            subtemplate_type: Type of subtemplate ('contact' or 'extent')
            language: Search language (fra, ger, ita, eng, roh)
            limit: Maximum number of results
            
        Returns:
            List of matching subtemplates with uuid, title, and other metadata
        """
        if not requests:
            return []
        
        try:
            root = self.SUBTEMPLATE_TYPES.get(subtemplate_type, 'cit:CI_Responsibility')
            
            # Build Elasticsearch query
            query = self._build_search_query(search_term, root, language)
            
            url = self.GEONETWORK_URL + self.SEARCH_ENDPOINT
            headers = {
                'accept': 'application/json',
                'X-XSRF-TOKEN': 'null',
                'Content-Type': 'application/json'
            }
            
            print(f"[Subtemplate Search] URL: {url}")
            print(f"[Subtemplate Search] Type: {subtemplate_type} ({root})")
            print(f"[Subtemplate Search] Query: {json.dumps(query)[:200]}...")
            
            response = requests.post(url, json=query, headers=headers, timeout=10, verify=False)
            print(f"[Subtemplate Search] Status: {response.status_code}")
            
            response.raise_for_status()
            data = response.json()
            
            # Extract hits from Elasticsearch response
            hits = data.get('hits', {}).get('hits', [])
            print(f"[Subtemplate Search] Found {len(hits)} results")
            
            results = []
            for hit in hits[:limit]:
                source = hit.get('_source', {})
                result = {
                    'uuid': hit.get('_id', ''),
                    'title': source.get('resourceTitleObject', {}).get('default', 'Untitled'),
                    'email': source.get('email', ''),
                    'org': source.get('Org', ''),
                    'changeDate': source.get('changeDate', ''),
                    '_source': source,  # Keep full source for debugging
                }
                results.append(result)
            
            return results
        
        except Exception as e:
            print(f"[Subtemplate Search] Error: {e}")
            return []
    
    def get_subtemplate_xml(self, uuid: str) -> Optional[str]:
        """
        Fetch complete subtemplate XML from GeoNetwork.
        
        Args:
            uuid: UUID of the subtemplate record
            
        Returns:
            XML string of the subtemplate or None on error
        """
        if not requests:
            return None
        
        # Check cache first
        if uuid in self.cache:
            return self.cache[uuid]
        
        try:
            url = self.GEONETWORK_URL + self.GET_ENDPOINT.format(uuid=uuid)
            
            print(f"[Subtemplate Fetch] UUID: {uuid}")
            print(f"[Subtemplate Fetch] URL: {url}")
            
            response = requests.get(url, timeout=10, verify=False)
            print(f"[Subtemplate Fetch] Status: {response.status_code}")
            
            response.raise_for_status()
            
            # Cache the result
            self.cache[uuid] = response.text
            
            return response.text
        
        except Exception as e:
            print(f"[Subtemplate Fetch] Error: {e}")
            return None
    
    def extract_subtemplate_element(self, xml_string: str, root_tag: str) -> Optional[ET.Element]:
        """
        Extract the root element from subtemplate XML.
        
        Args:
            xml_string: Complete subtemplate XML
            root_tag: Expected root tag (e.g., 'cit:CI_Responsibility')
            
        Returns:
            XML Element or None if not found
        """
        try:
            # Parse with namespace preservation
            root = ET.fromstring(xml_string.encode('utf-8'))
            
            # Find the target element (usually the first child is the wrapper)
            # Try direct child first
            for child in root:
                # Remove namespace for comparison
                tag = child.tag
                if ':' in tag:
                    local_tag = tag.split('}')[-1]  # Get local name after namespace
                else:
                    local_tag = tag
                
                if local_tag in root_tag or root_tag in local_tag:
                    return child
            
            # Fallback: try to find in descendants
            for elem in root.iter():
                tag = elem.tag
                if ':' in tag:
                    local_tag = tag.split('}')[-1]
                else:
                    local_tag = tag
                
                if local_tag in root_tag or root_tag in local_tag:
                    return elem
            
            print(f"[Subtemplate Extract] Element {root_tag} not found in XML")
            return None
        
        except Exception as e:
            print(f"[Subtemplate Extract] Error parsing XML: {e}")
            return None
    
    def _build_search_query(self, search_term: str, root_type: str, language: str) -> dict:
        """
        Build Elasticsearch query for subtemplate search.
        
        Args:
            search_term: Search query
            root_type: Root element type (e.g., 'cit:CI_Responsibility')
            language: Search language
            
        Returns:
            Elasticsearch query dict
        """
        # Map language codes
        lang_map = {
            'fra': 'fre',
            'ger': 'ger',
            'ita': 'ita',
            'eng': 'eng',
            'roh': 'roh',
        }
        iso_lang = lang_map.get(language, 'fre')
        
        return {
            "query": {
                "bool": {
                    "must": [
                        {
                            "terms": {
                                "isTemplate": ["s"]
                            }
                        },
                        {
                            "terms": {
                                "root": [root_type]
                            }
                        },
                        {
                            "query_string": {
                                "query": f"*{search_term}*",
                                "fields": ["resourceTitleObject.*", "any"]
                            }
                        }
                    ]
                }
            },
            "size": 100
        }
    
    def clear_cache(self):
        """Clear the XML cache."""
        self.cache.clear()
    
    def cache_size(self) -> int:
        """Get the current cache size (number of cached subtemplates)."""
        return len(self.cache)
