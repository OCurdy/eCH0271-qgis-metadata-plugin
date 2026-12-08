# -*- coding: utf-8 -*-
"""Widget for searching GeoNetwork extents via geocat APIs."""

import json
from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QComboBox, QPushButton
)
from qgis.PyQt.QtCore import Qt, pyqtSignal

try:
    import requests
except ImportError:
    requests = None


class ExtentSearchWidget(QWidget):
    """
    Widget for searching GeoNetwork EX_Extent subtemplates.
    
    Features:
    - Query GeoNetwork API for spatial/temporal extents
    - Live search suggestions
    - Multilingual support
    - Offline error handling
    - UUID-based retrieval for full XML
    """
    
    # Signals
    extent_selected = pyqtSignal(str, dict)  # (uuid, metadata_dict)
    
    def __init__(self, parent=None):
        """
        Initialize the extent search widget.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.geonetwork_url = "https://www.geocat.ch/geonetwork/srv/api/search/records/_search"
        self._init_ui()
    
    def _init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Language selector (top row)
        lang_layout = QHBoxLayout()
        lang_label = QLabel('Language:')
        
        self.lang_selector = QComboBox()
        self.lang_selector.addItems(['fra', 'ger', 'ita', 'eng', 'roh'])
        self.lang_selector.setMaximumWidth(60)
        
        lang_layout.addWidget(lang_label)
        lang_layout.addWidget(self.lang_selector)
        lang_layout.addStretch()
        layout.addLayout(lang_layout)
        
        # Search bar with button (second row)
        search_layout = QHBoxLayout()
        search_label = QLabel('Search:')
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText('Type to search extents...')
        self.search_input.textChanged.connect(self._on_search_changed)
        self.search_input.returnPressed.connect(self._on_search_clicked)
        
        self.search_button = QPushButton('Search')
        self.search_button.clicked.connect(self._on_search_clicked)
        self.search_button.setMaximumWidth(80)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input, 1)
        search_layout.addWidget(self.search_button)
        layout.addLayout(search_layout)
        
        # Suggestions list
        suggestions_label = QLabel('Suggestions:')
        layout.addWidget(suggestions_label)
        
        self.suggestions = QListWidget()
        self.suggestions.setMaximumHeight(200)
        self.suggestions.itemClicked.connect(self._on_extent_clicked)
        layout.addWidget(self.suggestions)
        
        # Info label
        self.info = QLabel('')
        self.info.setStyleSheet('color: gray; font-size: 11px;')
        layout.addWidget(self.info)
    
    def _search_geonetwork(self, search_term: str, language: str) -> list:
        """
        Search GeoNetwork API for extent subtemplates.
        
        Args:
            search_term: Search query
            language: Language code (fra, ger, ita, eng, roh)
        
        Returns:
            List of matching extents or empty list on error
        """
        if not requests:
            self.info.setText('requests library not available - offline mode')
            return []
        
        try:
            # Build Elasticsearch query for extents
            query = {
                "query": {
                    "function_score": {
                        "boost": "5",
                        "functions": [
                            {
                                "filter": {
                                    "match": {
                                        "resourceType": "series"
                                    }
                                },
                                "weight": 1.5
                            },
                            {
                                "filter": {
                                    "exists": {
                                        "field": "parentUuid"
                                    }
                                },
                                "weight": 0.3
                            },
                            {
                                "filter": {
                                    "match": {
                                        "cl_status.key": "obsolete"
                                    }
                                },
                                "weight": 0.2
                            },
                            {
                                "filter": {
                                    "match": {
                                        "cl_status.key": "superseded"
                                    }
                                },
                                "weight": 0.3
                            },
                            {
                                "gauss": {
                                    "changeDate": {
                                        "decay": 0.5,
                                        "offset": "90d",
                                        "scale": "365d"
                                    }
                                }
                            }
                        ],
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
                                            "root": ["gex:EX_Extent"]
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
                        "score_mode": "multiply"
                    }
                },
                "size": 20
            }
            
            print(f"[Extent API] URL: {self.geonetwork_url}")
            print(f"[Extent API] Search term: {search_term}")
            print(f"[Extent API] Language: {language}")
            
            headers = {
                'accept': 'application/json',
                'X-XSRF-TOKEN': 'null',
                'Content-Type': 'application/json'
            }
            
            response = requests.post(self.geonetwork_url, json=query, headers=headers, timeout=10, verify=False)
            print(f"[Extent API] Status: {response.status_code}")
            response.raise_for_status()
            
            data = response.json()
            hits = data.get('hits', {}).get('hits', [])
            
            print(f"[Extent API] Found {len(hits)} results")
            
            return hits
        
        except requests.exceptions.ConnectionError:
            self.info.setText('⚠ No internet connection - offline mode')
            print(f"[Extent API] Connection error")
            return []
        except requests.exceptions.Timeout:
            self.info.setText('⚠ Request timeout - check internet connection')
            print(f"[Extent API] Timeout")
            return []
        except Exception as e:
            print(f"[Extent API] Error: {e}")
            self.info.setText(f'⚠ Error: {str(e)[:60]}')
            return []
    
    def _on_search_changed(self, text: str):
        """Handle search input changes (live search)."""
        self.suggestions.clear()
        self.info.setText('')
        
        if not text.strip() or len(text.strip()) < 2:
            self.info.setText('Type at least 2 characters to search')
            return
        
        # Auto-search after 2+ chars
        self._perform_search(text.strip())
    
    def _on_search_clicked(self):
        """Handle search button click."""
        text = self.search_input.text().strip()
        if len(text) >= 2:
            self._perform_search(text)
        else:
            self.info.setText('Type at least 2 characters')
    
    def _perform_search(self, search_term: str):
        """Perform the actual search."""
        self.suggestions.clear()
        language = self.lang_selector.currentText()
        
        self.info.setText('Searching...')
        results = self._search_geonetwork(search_term, language)
        
        # Display results
        for hit in results:
            source = hit.get('_source', {})
            uuid = hit.get('_id', '')
            title = source.get('resourceTitleObject', {}).get('default', 'Untitled')
            
            # Create display text with UUID (for easy reference)
            item_text = f"{title}"
            
            item = QListWidgetItem(item_text)
            # Store result data as JSON
            item.setData(1001, json.dumps({
                'uuid': uuid,
                'title': title,
                'email': source.get('email', ''),
                'org': source.get('Org', ''),
                'changeDate': source.get('changeDate', ''),
                'source': source
            }))
            self.suggestions.addItem(item)
        
        # Update info label
        if len(results) == 0:
            self.info.setText('No matches found')
        else:
            self.info.setText(f'Found {len(results)} result(s) - click to select')
    
    def _on_extent_clicked(self, item: QListWidgetItem):
        """Handle extent selection."""
        data_str = item.data(1001)
        if data_str:
            data = json.loads(data_str)
            self.extent_selected.emit(data.get('uuid', ''), data)
            print(f"[Extent Widget] Selected: {data.get('title', '')} (UUID: {data.get('uuid', '')})")
