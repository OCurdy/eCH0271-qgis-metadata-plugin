# -*- coding: utf-8 -*-
"""Thesaurus management for keywords - simplified metadata only (no RDF parsing)."""

from typing import Dict, List, Optional

# Static thesaurus metadata - indexed by thesaurus key (as used in the API)
# Previously loaded from RDF files, now simplified to just metadata needed for export
THESAURUS_METADATA: Dict[str, Dict[str, str]] = {
    'local.theme.geocat.ch': {
        'title': 'geocat.ch',
        'url': 'http://www.geocat.ch/concept',
        'type': 'theme',
        'identifier': 'geonetwork.thesaurus.local.theme.geocat.ch'
    },
    'external.theme.gemet': {
        'title': 'GEMET - Themes',
        'url': 'http://www.eionet.europa.eu/gemet/about',
        'type': 'theme',
        'identifier': 'geonetwork.thesaurus.external.theme.gemet'
    },
    'external.theme.httpinspireeceuropaeutheme-theme': {
        'title': 'INSPIRE Theme',
        'url': 'http://www.opengis.net/ont/inspire/theme',
        'type': 'theme',
        'identifier': 'geonetwork.thesaurus.external.theme.inspire'
    },
    'external.none.allThesaurus': {
        'title': 'All Thesaurus',
        'url': 'http://www.geocat.ch/geonetwork',
        'type': 'all',
        'identifier': 'geonetwork.thesaurus.all'
    }
}


class ThesaurusManager:
    """Manages thesaurus metadata for export (no RDF parsing).
    
    Previously this class parsed RDF files to extract keywords.
    Now it only provides static metadata for thesaurus entries (title, URL, identifier).
    
    Keywords come from the GeoNetwork API (KeywordsService), not from local files.
    """

    def __init__(self, plugin_dir: str = None):
        """Initialize thesaurus manager.
        
        Args:
            plugin_dir: Path to plugin root directory (kept for backward compatibility,
                       but no longer used for RDF parsing)
        """
        self.plugin_dir = plugin_dir
        self.thesauri: Dict[str, Dict] = {}
        self._initialize_thesauri()

    def _initialize_thesauri(self) -> None:
        """Initialize thesaurus metadata from constants."""
        for key, metadata in THESAURUS_METADATA.items():
            self.thesauri[key] = metadata

    def get_thesauri_list(self) -> List[str]:
        """Get list of available thesaurus keys."""
        return list(self.thesauri.keys())

    def get_thesaurus(self, name: str) -> Dict[str, str]:
        """Get thesaurus metadata by key.
        
        Args:
            name: Thesaurus identifier (key from THESAURUS_METADATA)
        
        Returns:
            Dictionary with 'title', 'url', 'type', 'identifier' keys.
            Returns a default entry if name not found.
        """
        if name in self.thesauri:
            return self.thesauri[name]
        
        # Fallback for unknown thesaurus
        return {
            'title': name,
            'url': '',
            'type': 'unknown',
            'identifier': f'geonetwork.thesaurus.{name.lower()}'
        }

    def get_thesaurus_title(self, name: str) -> str:
        """Get thesaurus display title."""
        return self.get_thesaurus(name).get('title', name)

    def get_thesaurus_url(self, name: str) -> str:
        """Get thesaurus URL."""
        return self.get_thesaurus(name).get('url', '')

    def get_thesaurus_identifier(self, name: str) -> str:
        """Get thesaurus identifier for XML export."""
        return self.get_thesaurus(name).get('identifier', f'geonetwork.thesaurus.{name.lower()}')

    def get_available_thesauri(self) -> Dict[str, str]:
        """Get all available thesaurus entries.
        
        Returns:
            Dictionary mapping thesaurus keys to titles.
        """
        return {key: data['title'] for key, data in self.thesauri.items()}
