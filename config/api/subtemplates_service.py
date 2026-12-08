# -*- coding: utf-8 -*-
"""GeoNetwork Subtemplates Service - Search and retrieve subtemplates.

Provides access to GeoNetwork API for searching and fetching contact and extent
subtemplates. Uses a single Elasticsearch endpoint filtered by template type.
"""

try:
    import requests
except ImportError:
    requests = None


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
        if not requests:
            print("[Subtemplates Service] requests library not available - offline mode")
            return []
        
        try:
            root_type = self.SUBTEMPLATE_TYPES.get(subtemplate_type, 'cit:CI_Responsibility')
            query = self._build_search_query(search_term, root_type, language)
            
            url = self.GEONETWORK_URL + self.SEARCH_ENDPOINT
            headers = {
                'accept': 'application/json',
                'X-XSRF-TOKEN': 'null',
                'Content-Type': 'application/json'
            }
            
            print(f"[Subtemplates Service] URL: {url}")
            print(f"[Subtemplates Service] Type: {subtemplate_type} ({root_type})")
            print(f"[Subtemplates Service] Language: {language}")
            
            response = requests.post(url, json=query, headers=headers, timeout=10, verify=False)
            print(f"[Subtemplates Service] Status: {response.status_code}")
            
            response.raise_for_status()
            data = response.json()
            
            # Extract hits from Elasticsearch response
            hits = data.get('hits', {}).get('hits', [])
            print(f"[Subtemplates Service] Found {len(hits)} results")
            
            results = []
            for hit in hits[:limit]:
                source = hit.get('_source', {})
                result = {
                    'uuid': hit.get('_id', ''),
                    'title': source.get('resourceTitleObject', {}).get('default', 'Untitled'),
                    'resourceTitleObject': source.get('resourceTitleObject', {}),  # Include full localized titles
                    'email': source.get('email', ''),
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
        if not requests:
            return ""
        
        # Check cache first
        if uuid in self.cache:
            return self.cache[uuid]
        
        try:
            url = self.GEONETWORK_URL + self.GET_ENDPOINT.format(uuid=uuid)
            
            print(f"[Subtemplates Service] Fetching UUID: {uuid}")
            print(f"[Subtemplates Service] URL: {url}")
            
            response = requests.get(url, timeout=10, verify=False)
            print(f"[Subtemplates Service] Status: {response.status_code}")
            
            response.raise_for_status()
            
            # Cache the result
            self.cache[uuid] = response.text
            return response.text
        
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
