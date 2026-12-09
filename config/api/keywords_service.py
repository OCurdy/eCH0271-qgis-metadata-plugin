# -*- coding: utf-8 -*-
"""GeoNetwork Keywords Service - Search and retrieve keywords.

Provides access to GeoNetwork API for searching keywords in various thesaurus.
"""

try:
    import requests
except ImportError:
    requests = None


class KeywordsService:
    """
    Provides keyword search functionality from GeoNetwork API.
    
    Features:
    - Query GeoNetwork API for keywords
    - Support for multiple thesaurus
    - Multilingual support with pLang parameter
    - Offline error handling
    """
    
    # Language mapping from API codes to plugin format
    LANGUAGE_MAP = {
        'fra': 'fr',      # GeoNetwork 3-letter → Plugin 2-letter
        'ger': 'de',
        'ita': 'it',
        'eng': 'en',
        'roh': 'rm',
    }
    
    # All available languages for multilingual queries (3-letter codes for API)
    ALL_LANGUAGES_API = ['eng', 'fra', 'ger', 'ita', 'roh']
    
    # Thesaurus options
    THESAURUS_OPTIONS = {
        'external.none.allThesaurus': 'All Thesaurus',
        'local.theme.geocat.ch': 'geocat.ch',
        'external.theme.gemet': 'GEMET',
        'external.theme.httpinspireeceuropaeutheme-theme': 'INSPIRE Theme',
    }
    
    def __init__(self):
        """Initialize the keywords service."""
        self.geonetwork_url = "https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/search"
        self.cache = {}  # Simple dict cache for search results
    
    def search_keywords(self, search_term: str, language: str = 'fra', 
                       thesaurus_key: str = 'external.none.allThesaurus',
                       limit: int = 100) -> list:
        """
        Search GeoNetwork API for keywords with multilingual labels.
        
        Uses the pLang parameter to fetch all language variants in a single request.
        Results are cached locally to avoid duplicate API calls.
        
        Args:
            search_term: Search query
            language: Primary language code (fra, ger, ita, eng, roh) for sorting results
            thesaurus_key: Thesaurus identifier
            limit: Maximum number of results
        
        Returns:
            List of matching keywords:
            [
                {
                    'value': 'keyword value',
                    'uri': 'http://...',
                    'thesaurus_key': 'thesaurus identifier',
                    'labels': {'fr': 'valeur', 'de': 'Wert', 'it': 'valore', ...}
                },
                ...
            ]
        """
        if not requests:
            print("[Keywords Service] requests library not available - offline mode")
            return []
        
        # Create cache key: "thesaurus:search_term:language"
        cache_key = f"{thesaurus_key}:{search_term}:{language}"
        
        # Check cache first
        if cache_key in self.cache:
            print(f"[Keywords Service] Cache hit: {cache_key}")
            return self.cache[cache_key]
        
        try:
            # Build pLang parameter with all available languages
            plang_value = ','.join(self.ALL_LANGUAGES_API)
            
            # Match the Swagger API spec with pLang for multilingual results
            params = {
                'q': search_term,
                'lang': language,
                'pLang': plang_value,  # Request all language versions
                'thesaurus': thesaurus_key,
                'rows': limit,
                'type': 'CONTAINS',
                'sort': 'DESC'
            }
            
            print(f"[Keywords Service] URL: {self.geonetwork_url}")
            print(f"[Keywords Service] Thesaurus: {thesaurus_key}")
            print(f"[Keywords Service] Primary Language: {language}")
            print(f"[Keywords Service] All Languages (pLang): {plang_value}")
            print(f"[Keywords Service] Search: {search_term}")
            
            response = requests.get(
                self.geonetwork_url,
                params=params,
                headers={
                    'accept': 'application/json',
                    'X-XSRF-TOKEN': 'null'
                },
                timeout=10,
                verify=False
            )
            
            print(f"[Keywords Service] Status: {response.status_code}")
            response.raise_for_status()
            
            results = response.json()
            # API returns dict indexed by number, convert to list
            if isinstance(results, dict):
                results = list(results.values())
            
            print(f"[Keywords Service] Found {len(results)} results")
            
            # Format results
            formatted = []
            for item in results[:limit]:
                formatted_item = {
                    'value': item.get('value', ''),
                    'uri': item.get('uri', ''),
                    'thesaurus_key': item.get('thesaurusKey', thesaurus_key),
                    'labels': self._normalize_labels(item.get('values', {})),
                }
                formatted.append(formatted_item)
            
            # Store in cache before returning
            self.cache[cache_key] = formatted
            return formatted
        
        except Exception as e:
            print(f"[Keywords Service] Error: {e}")
            return []
    
    def _normalize_labels(self, values_dict: dict) -> dict:
        """
        Normalize language codes from API format to plugin format.
        
        Args:
            values_dict: Dict with API language codes (fra, ger, ita, eng, roh)
            
        Returns:
            Dict with plugin language codes (fr, de, it, en, rm)
        """
        normalized = {}
        for api_lang, value in values_dict.items():
            # Support both 3-letter and 2-letter codes
            plugin_lang = self.LANGUAGE_MAP.get(api_lang, api_lang)
            if value:  # Only add non-empty values
                normalized[plugin_lang] = value
        return normalized
    
    @staticmethod
    def get_thesaurus_options() -> dict:
        """
        Get available thesaurus options.
        
        Returns:
            Dict mapping thesaurus keys to display names
        """
        return KeywordsService.THESAURUS_OPTIONS
