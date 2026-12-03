# -*- coding: utf-8 -*-
"""Widget for searching GeoNetwork keywords via geocat APIs."""

from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QComboBox
)
from qgis.PyQt.QtCore import Qt, pyqtSignal

try:
    import requests
except ImportError:
    requests = None


class GeoNetworkSearchWidget(QWidget):
    """
    Widget for searching GeoNetwork keywords.
    
    Features:
    - Query GeoNetwork API for keywords
    - Live search suggestions
    - Multilingual support
    - Offline error handling
    """
    
    # Signals
    keyword_selected = pyqtSignal(str, dict, str)  # (term_name, labels_dict, thesaurus_name)
    
    # Language mapping from API codes to plugin format
    LANGUAGE_MAP = {
        'fra': 'fr',      # GeoNetwork 3-letter → Plugin 2-letter
        'ger': 'de',
        'ita': 'it',
        'eng': 'en',
        'roh': 'rm',
    }
    
    def __init__(self, thesaurus_manager=None, parent=None):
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
        """Initialize the UI with keyword search only."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Keyword search only (no tabs)
        self.keyword_widget = self._create_keyword_tab()
        layout.addWidget(self.keyword_widget)
    
    def _create_keyword_tab(self):
        """Create the keyword search tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Search bar with language selector
        search_layout = QHBoxLayout()
        search_label = QLabel('Search Keywords:')
        
        # Language selector for keywords
        self.keyword_lang_selector = QComboBox()
        self.keyword_lang_selector.addItems(['fra', 'ger', 'ita', 'eng', 'roh'])
        self.keyword_lang_selector.setMaximumWidth(60)
        
        self.keyword_search_input = QLineEdit()
        self.keyword_search_input.setPlaceholderText('Type to search keywords in GeoNetwork...')
        self.keyword_search_input.textChanged.connect(self._on_keyword_search_changed)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(QLabel('Lang:'))
        search_layout.addWidget(self.keyword_lang_selector)
        search_layout.addWidget(self.keyword_search_input, 1)
        layout.addLayout(search_layout)
        
        # Suggestions list
        suggestions_label = QLabel('Suggestions:')
        layout.addWidget(suggestions_label)
        
        self.keyword_suggestions = QListWidget()
        self.keyword_suggestions.setMaximumHeight(200)
        self.keyword_suggestions.itemClicked.connect(self._on_keyword_clicked)
        layout.addWidget(self.keyword_suggestions)
        
        # Info label
        self.keyword_info = QLabel('')
        self.keyword_info.setStyleSheet('color: gray; font-size: 11px;')
        layout.addWidget(self.keyword_info)
        
        return widget
    
    def _normalize_labels(self, values_dict):
        """
        Normalize language codes from API format to plugin format.
        
        Args:
            values_dict: Dict with API language codes (fra, ger, ita, eng, roh)
            
        Returns:
            Dict with plugin language codes (fr, de, it, en, rm)
        """
        normalized = {}
        for api_lang, value in values_dict.items():
            plugin_lang = self.LANGUAGE_MAP.get(api_lang, api_lang)
            if value:  # Only add non-empty values
                normalized[plugin_lang] = value
        return normalized
    
    def _extract_resourceTitleObject(self, resource_obj):
        """
        Extract multilingual titles from resourceTitleObject.
        
        Args:
            resource_obj: Dict with lang-prefixed keys (langger, langfre, etc.)
            
        Returns:
            Dict with normalized language codes and values
        """
        multilingual = {}
        
        # Map Elasticsearch language prefixes to our codes
        lang_prefix_map = {
            'langger': 'de',
            'langfre': 'fr',
            'langita': 'it',
            'langeng': 'en',
            'langroh': 'rm',
        }
        
        for prefix, lang_code in lang_prefix_map.items():
            if prefix in resource_obj and resource_obj[prefix]:
                # Remove the contact suffix if present
                value = resource_obj[prefix].strip()
                if value and not value.startswith('('):
                    multilingual[lang_code] = value
        
        return multilingual
    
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
            self.keyword_info.setText('requests library not available - offline mode')
            return []
        
        try:
            # Try without 'type' parameter first - it may not be needed
            params = {
                'q': search_term,
                'lang': language,
                'rows': 100,
                'sort': 'DESC'
            }
            
            print(f"[Keyword API] URL: {self.geonetwork_url}")
            print(f"[Keyword API] Params: {params}")
            
            response = requests.get(self.geonetwork_url, params=params, timeout=5, verify=False)
            print(f"[Keyword API] Status: {response.status_code}")
            response.raise_for_status()
            
            results = response.json()
            print(f"[Keyword API] Response type: {type(results)}")
            if isinstance(results, dict):
                print(f"[Keyword API] Response keys: {list(results.keys())}")
            
            # API returns a dict with 'results' key containing the list
            if isinstance(results, dict):
                results = results.get('results', [])
            
            if not isinstance(results, list):
                # Try treating it as a single result
                results = [results] if results else []
            
            print(f"[Keyword API] Number of results: {len(results)}")
            if results:
                print(f"[Keyword API] First result: {results[0]}")
            
            return results
        
        except requests.exceptions.ConnectionError:
            self.keyword_info.setText('⚠ No internet connection - offline mode')
            print(f"[Keyword API] Connection error")
            return []
        except requests.exceptions.Timeout:
            self.keyword_info.setText('⚠ Request timeout - check internet connection')
            print(f"[Keyword API] Timeout")
            return []
        except Exception as e:
            print(f"[Keyword API] Error querying GeoNetwork API: {e}")
            self.keyword_info.setText(f'⚠ Error: {str(e)[:60]}')
            return []
    
    def _on_keyword_search_changed(self, text):
        """Handle keyword search input changes."""
        self.keyword_suggestions.clear()
        self.keyword_info.setText('')
        
        if not text.strip() or len(text.strip()) < 2:
            self.keyword_info.setText('Type at least 2 characters to search')
            return
        
        # Get selected language
        language = self.keyword_lang_selector.currentText()
        
        # Search GeoNetwork API
        self.keyword_info.setText('Searching...')
        results = self._search_geonetwork(text.strip(), language)
        
        # Display results
        for result in results[:20]:
            if isinstance(result, dict):
                # Try different field names that might contain the keyword value
                value = result.get('value') or result.get('label') or result.get('name')
                values = result.get('values', {})
                definitions = result.get('definitions', {})
                uri = result.get('uri', '')
            else:
                # If result is a string, use it directly
                value = str(result) if result else ''
                values = {}
                definitions = {}
                uri = ''
            
            if not value:
                continue
            
            # Normalize language codes
            normalized_values = self._normalize_labels(values) if values else {}
            
            # Create display text
            lang_code = language[:2].upper()
            item_text = f"{value} ({lang_code})"
            
            item = QListWidgetItem(item_text)
            # Store result data as JSON (setData only supports primitives)
            import json
            item.setData(1001, json.dumps({
                'value': value,
                'values': normalized_values,
                'definitions': definitions,
                'uri': uri,
                'thesaurus': 'external.none.allThesaurus'
            }))
            self.keyword_suggestions.addItem(item)
        
        # Update info label
        if len(results) == 0:
            self.keyword_info.setText('No matches found')
        elif len(results) > 20:
            self.keyword_info.setText(f'Showing 20 of {len(results)} results')
        else:
            self.keyword_info.setText(f'{len(results)} result(s)')
    
    def _on_keyword_clicked(self, item):
        """Handle keyword selection."""
        import json
        data_str = item.data(1001)
        if data_str:
            try:
                data = json.loads(data_str)
                value = data.get('value', '')
                labels_dict = data.get('values', {value: value})
                thesaurus = data.get('thesaurus', 'external.none.allThesaurus')
                
                # Emit keyword signal
                self.keyword_selected.emit(value, labels_dict, thesaurus)
                
                # Clear search
                self.keyword_search_input.clear()
                self.keyword_suggestions.clear()
                self.keyword_info.setText('✓ Keyword added')
            except (json.JSONDecodeError, TypeError) as e:
                print(f"Error parsing keyword data: {e}")
