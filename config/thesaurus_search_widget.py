# -*- coding: utf-8 -*-
"""Widget for searching thesaurus terms with live suggestions using GeoNetwork API."""

from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QScrollArea, QFrame, QComboBox
)
from qgis.PyQt.QtCore import Qt, pyqtSignal, QThread
from qgis.PyQt.QtGui import QFont
import json
try:
    import requests
except ImportError:
    requests = None


class ThesaurusSearchWidget(QWidget):
    """
    Search widget for thesaurus terms using GeoNetwork API.
    
    Features:
    - Query GeoNetwork API for keywords
    - Live search suggestions
    - Multilingual support
    - Language selector for search
    """
    
    # Signal emitted when a term is selected: (term_name, labels_dict, thesaurus_name)
    term_selected = pyqtSignal(str, dict, str)
    
    # Mapping from GeoNetwork language codes to plugin language codes
    LANGUAGE_MAP = {
        'fra': 'fr',      # French (GeoNetwork uses 3-letter codes)
        'ger': 'de',      # German -> DE (plugin uses DE)
        'ita': 'it',      # Italian
        'eng': 'en',      # English
        'roh': 'rm',      # Romansh
    }
    
    def __init__(self, thesaurus_manager, parent=None):
        """
        Initialize the search widget.
        
        Args:
            thesaurus_manager: ThesaurusManager instance (kept for compatibility)
            parent: Parent widget
        """
        super().__init__(parent)
        self.thesaurus_manager = thesaurus_manager
        self.geonetwork_url = "https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/search"
        self._init_ui()
    
    def _init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Search bar with language selector
        search_layout = QHBoxLayout()
        search_label = QLabel('Search Keywords:')
        
        # Language selector
        self.lang_selector = QComboBox()
        self.lang_selector.addItems(['fra', 'ger', 'ita', 'eng', 'roh'])
        self.lang_selector.setMaximumWidth(60)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText('Type to search keywords in GeoNetwork...')
        self.search_input.textChanged.connect(self._on_search_changed)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(QLabel('Lang:'))
        search_layout.addWidget(self.lang_selector)
        search_layout.addWidget(self.search_input, 1)
        layout.addLayout(search_layout)
        
        # Suggestions list
        suggestions_label = QLabel('Suggestions:')
        layout.addWidget(suggestions_label)
        
        self.suggestions_list = QListWidget()
        self.suggestions_list.setMaximumHeight(200)
        self.suggestions_list.itemClicked.connect(self._on_suggestion_clicked)
        layout.addWidget(self.suggestions_list)
        
        # Info label
        self.info_label = QLabel('')
        self.info_label.setStyleSheet('color: gray; font-size: 11px;')
        layout.addWidget(self.info_label)
    
    def _normalize_labels(self, values_dict):
        """
        Normalize language codes from GeoNetwork format to plugin format.
        
        Args:
            values_dict: Dict with GeoNetwork language codes (fra, ger, ita, eng, roh)
            
        Returns:
            Dict with plugin language codes (fr, de, it, en, rm)
        """
        normalized = {}
        for api_lang, value in values_dict.items():
            plugin_lang = self.LANGUAGE_MAP.get(api_lang, api_lang)
            if value:  # Only add non-empty values
                normalized[plugin_lang] = value
        return normalized
    
    def _search_geonetwork(self, search_term, language):
        """
        Search GeoNetwork API for keywords.
        
        Args:
            search_term: Search query
            language: Language code (fra, ger, ita, eng, roh)
        
        Returns:
            List of matching keywords or empty list on error
        """
        if not requests:
            self.info_label.setText('requests module not available')
            return []
        
        try:
            params = {
                'q': search_term,
                'lang': language,
                'rows': 100,
                'type': 'CONTAINS',
                'sort': 'DESC'
            }
            
            response = requests.get(self.geonetwork_url, params=params, timeout=5)
            response.raise_for_status()
            
            results = response.json()
            if not isinstance(results, list):
                return []
            
            return results
        
        except Exception as e:
            print(f"Error querying GeoNetwork API: {e}")
            self.info_label.setText(f'Error: {str(e)[:50]}')
            return []
    
    def _on_search_changed(self, text):
        """Handle search input changes."""
        self.suggestions_list.clear()
        self.info_label.setText('')
        
        if not text.strip() or len(text.strip()) < 2:
            self.info_label.setText('Type at least 2 characters to search')
            return
        
        # Get selected language
        language = self.lang_selector.currentText()
        
        # Search GeoNetwork API
        self.info_label.setText('Searching...')
        results = self._search_geonetwork(text.strip(), language)
        
        # Display results
        for result in results[:20]:
            # Extract multilingual values
            values = result.get('values', {})
            definitions = result.get('definitions', {})
            value = result.get('value', '')
            uri = result.get('uri', '')
            
            if not value:
                continue
            
            # Normalize language codes from API format to plugin format
            normalized_values = self._normalize_labels(values)
            
            # Create display text with language and value
            lang_code = language[:2].upper()
            item_text = f"{value} ({lang_code})"
            
            item = QListWidgetItem(item_text)
            # Store result data
            item.setData(1001, {
                'value': value,
                'values': normalized_values,
                'definitions': definitions,
                'uri': uri,
                'thesaurus': 'external.none.allThesaurus'
            })
            self.suggestions_list.addItem(item)
        
        # Update info label
        if len(results) == 0:
            self.info_label.setText('No matches found')
        elif len(results) > 20:
            self.info_label.setText(f'Showing 20 of {len(results)} results')
        else:
            self.info_label.setText(f'{len(results)} result(s)')
    
    def _on_suggestion_clicked(self, item):
        """Handle suggestion selection."""
        data = item.data(1001)
        if data:
            value = data.get('value', '')
            # Create labels dict with available translations
            labels_dict = data.get('values', {value: value})
            thesaurus = data.get('thesaurus', 'external.none.allThesaurus')
            
            # Emit signal with selected term
            self.term_selected.emit(
                value,
                labels_dict,
                thesaurus
            )
            # Clear search
            self.search_input.clear()
            self.suggestions_list.clear()
            self.info_label.setText('✓ Keyword added')
