"""GeoNetwork Subtemplates Service - Search and retrieve subtemplates.

Provides access to GeoNetwork API for searching and fetching contact and extent
subtemplates. Uses a single Elasticsearch endpoint filtered by template type.
"""

import json
from typing import Tuple, Callable, Optional, Dict, Any

from .geocat_client import GEOCATClient


class SubtemplatesService:
    """
    Provides access to GeoNetwork subtemplates (contacts and extents).
    
    Both contacts (CI_Responsibility) and extents (EX_Extent) are stored
    as subtemplates in GeoNetwork and accessed via the same API endpoint,
    filtered by root element type.
    
    Features:
    - Search subtemplates by type (contact or extent)
    - Fetch complete XML by UUID
    - Support for multiple languages
    """
    
    GEONETWORK_URL = "https://www.geocat.ch/geonetwork"
    SEARCH_ENDPOINT = "/srv/api/search/records/_search"
    GET_ENDPOINT = "/srv/api/records/{uuid}/formatters/xml"
    
    # Map subtemplate types to GeoNetwork root element types
    SUBTEMPLATE_TYPES = {
        'contact': 'cit:CI_Responsibility',
        'extent': 'gex:EX_Extent',
    }
    
    def __init__(self):
        """Initialize the subtemplates service."""
        self.client = GEOCATClient()
        self.cache = {}  # UUID -> XML cache
    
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
            List of matching subtemplates:
            [
                {
                    'uuid': 'record-uuid',
                    'title': 'Subtemplate title',
                    'email': 'email if available',
                    'org': 'organization if available',
                    'changeDate': 'last modified date'
                },
                ...
            ]
        """
        if not self.client.is_available():
            print("[Subtemplates Service] requests library not available - offline mode")
            return []
        
        try:
            root_type = self.SUBTEMPLATE_TYPES.get(subtemplate_type, 'cit:CI_Responsibility')
            query = self._build_search_query(search_term, root_type, language)
            
            headers = {
                'accept': 'application/json',
                'X-XSRF-TOKEN': 'null',
                'Content-Type': 'application/json'
            }
            
            print(f"[Subtemplates Service] Type: {subtemplate_type} ({root_type})")
            print(f"[Subtemplates Service] Language: {language}")
            
            success, response, error_msg = self.client.post(
                '/srv/api/search/records/_search',
                json=query,
                headers=headers,
                timeout=10
            )
            
            if not success:
                print(f"[Subtemplates Service] Error: {error_msg}")
                return []
            
            data = response.json()
            
            # Extract hits from Elasticsearch response
            hits = data.get('hits', {}).get('hits', [])
            print(f"[Subtemplates Service] Found {len(hits)} results")
            
            results = []
            for hit in hits[:limit]:
                source = hit.get('_source', {})
                
                # Handle email - can be string or list
                email = source.get('email', '')
                if isinstance(email, list):
                    email = email[0] if email else ''
                
                result = {
                    'uuid': hit.get('_id', ''),
                    'title': source.get('resourceTitleObject', {}).get('default', 'Untitled'),
                    'resourceTitleObject': source.get('resourceTitleObject', {}),
                    'email': email,
                    'org': source.get('Org', ''),
                    'changeDate': source.get('changeDate', ''),
                }
                results.append(result)
            
            return results
        
        except Exception as e:
            print(f"[Subtemplates Service] Error: {e}")
            return []
    
    def get_subtemplate_xml(self, uuid: str) -> str:
        """
        Fetch complete subtemplate XML from GeoNetwork.
        
        Args:
            uuid: UUID of the subtemplate record
            
        Returns:
            XML string of the subtemplate or empty string on error
        """
        if not self.client.is_available():
            return ""
        
        # Check cache first
        if uuid in self.cache:
            return self.cache[uuid]
        
        try:
            print(f"[Subtemplates Service] Fetching UUID: {uuid}")
            
            success, response, error_msg = self.client.get(
                f'/srv/api/records/{uuid}/formatters/xml',
                timeout=10
            )
            
            if not success:
                print(f"[Subtemplates Service] Error: {error_msg}")
                return ""
            
            # Cache the result
            xml_content = response.text
            self.cache[uuid] = xml_content
            return xml_content
        
        except Exception as e:
            print(f"[Subtemplates Service] Error: {e}")
            return ""
    
    def _build_search_query(self, search_term: str, root_type: str, language: str) -> dict:
        """
        Build Elasticsearch query for subtemplate search.
        
        Args:
            search_term: Search query
            root_type: Root element type (cit:CI_Responsibility or gex:EX_Extent)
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
    
    def search_contacts_formatted(self, search_term: str, extract_resource_title_func=None) -> Tuple[bool, list, str]:
        """
        Search for contact subtemplates with UI-friendly formatting.
        
        This method is specifically designed for UI integration and returns
        formatted data ready for display in a QListWidget.
        
        Args:
            search_term: Search query term
            extract_resource_title_func: Optional callback to extract multilingual titles
                                        Signature: (resourceTitleObject) -> (multilingual_dict, contact_person)
            
        Returns:
            Tuple of (success: bool, results: list, error_message: str)
            Results format:
            [
                {
                    'uuid': 'contact-uuid',
                    'display_text': 'Organization - Contact Person (email)',
                    'org_name': 'Organization Name',
                    'contact_person': 'Contact Person or empty',
                    'email': 'contact@example.com',
                    'multilingual_org': dict with localized org names
                },
                ...
            ]
        """
        if not search_term.strip():
            return False, [], "Please enter a search term"
        
        if not self.client.is_available():
            return False, [], "Offline mode: requests library not available"
        
        try:
            # Search for contact subtemplates
            raw_results = self.search_subtemplates(
                search_term=search_term,
                subtemplate_type='contact',
                language='fra',
                limit=20
            )
            
            if not raw_results:
                return True, [], ""  # Success but no results
            
            # Format results for UI display
            formatted_results = []
            for result in raw_results:
                resource_title_obj = result.get('resourceTitleObject', {})
                
                # Extract multilingual org names and contact person
                if extract_resource_title_func:
                    multilingual_org, contact_person = extract_resource_title_func(resource_title_obj)
                else:
                    # Fallback: simple extraction
                    multilingual_org = resource_title_obj if isinstance(resource_title_obj, dict) else {}
                    contact_person = ""
                
                # Determine display org name (prioritize localized versions)
                org_name = (
                    multilingual_org.get('de') or 
                    multilingual_org.get('fr') or 
                    (list(multilingual_org.values())[0] if multilingual_org else 'Unknown')
                )
                
                # Build display text
                email = result.get('email', '').strip()
                display_text = org_name
                if contact_person:
                    display_text += f" - {contact_person}"
                if email:
                    display_text += f" ({email})"
                
                formatted_results.append({
                    'uuid': result.get('uuid', ''),
                    'display_text': display_text,
                    'org_name': org_name,
                    'contact_person': contact_person or '',
                    'email': email,
                    'multilingual_org': multilingual_org,
                })
            
            return True, formatted_results, ""
            
        except Exception as e:
            error_msg = f"Error searching contacts: {str(e)}"
            print(f"[Subtemplates Service] {error_msg}")
            return False, [], error_msg
