# -*- coding: utf-8 -*-
"""Widget for searching GeoNetwork contacts.

Uses SubtemplatesService from config.api for API access.
"""

import json
from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QComboBox
)
from qgis.PyQt.QtCore import Qt, pyqtSignal

from ..api.subtemplates_service import SubtemplatesService
from ..managers.metadata_extraction_manager import MetadataExtractionManager


class ContactsSearchWidget(QWidget):
    """
    Widget for searching GeoNetwork contacts (CI_Responsibility subtemplates).
    
    Features:
    - Query GeoNetwork API for contact subtemplates via SubtemplatesService
    - Display contact details (name, email, organization)
    - Multilingual support
    - Offline error handling
    - UUID-based retrieval for full XML
    """
    
    # Signals
    contact_selected = pyqtSignal(str, dict)  # (uuid, metadata_dict)
    
    def __init__(self, parent=None, translation_manager=None):
        """
        Initialize the contacts search widget.
        
        Args:
            parent: Parent widget
            translation_manager: TranslationManager for UI translations and language detection
        """
        super().__init__(parent)
        self.service = SubtemplatesService()
        self.translation_manager = translation_manager
        self._init_ui()
    
    def _init_ui(self):
        """Initialize the UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Search bar (top row)
        search_layout = QHBoxLayout()
        search_label = QLabel(self._t('search', 'Search:'))
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(self._t('placeholder_contact', 'Type to search contact...'))
        self.search_input.textChanged.connect(self._on_search_changed)
        self.search_input.returnPressed.connect(self._on_search_clicked)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)
        
        # Results list (main area)
        results_label = QLabel(self._t('results', 'Results:'))
        layout.addWidget(results_label)
        
        self.results_list = QListWidget()
        self.results_list.itemClicked.connect(self._on_result_selected)
        layout.addWidget(self.results_list)
        
        # Status/info label (bottom)
        self.info_label = QLabel('')
        self.info_label.setStyleSheet('color: gray; font-size: 10px;')
        layout.addWidget(self.info_label)
    
    def _on_search_changed(self, text):
        """Handle search input changes - trigger search."""
        if len(text.strip()) >= 3:
            self.search_contacts(text.strip())
        else:
            self.results_list.clear()
            self.info_label.setText('')
    
    def _on_search_clicked(self):
        """Handle search button or Return key."""
        search_term = self.search_input.text().strip()
        if search_term:
            self.search_contacts(search_term)
    
    def _on_result_selected(self, item):
        """Handle contact selection from results."""
        data = item.data(Qt.UserRole)
        if data:
            metadata = json.loads(data)
            uuid = metadata.get('uuid')
            if uuid:
                self.contact_selected.emit(uuid, metadata)
    
    def search_contacts(self, search_term):
        """
        Search for contacts and populate the results list.
        
        Args:
            search_term: Search query term
        """
        self.results_list.clear()
        self.info_label.setText("Searching...")
        
        success, formatted_results, error_msg = self.service.search_contacts_formatted(
            search_term=search_term,
            extract_resource_title_func=MetadataExtractionManager.extract_resource_title_object
        )
        
        if error_msg:
            self.info_label.setText(f"⚠ {error_msg}")
            return
        
        if not formatted_results:
            self.info_label.setText("No matches found")
            return
        
        # Populate results list
        for result in formatted_results:
            item = QListWidgetItem(result['display_text'])
            # Store data in item
            item.setData(
                Qt.UserRole,
                json.dumps({
                    'uuid': result['uuid'],
                    'name': result['org_name'],
                    'contact_person': result['contact_person'],
                    'email': result['email'],
                    'org': result['org_name'],
                    'multilingual': json.dumps(result['multilingual_org']),
                    'multilingual_org': json.dumps(result['multilingual_org']),
                })
            )
            self.results_list.addItem(item)
        
        # Update info
        self.info_label.setText(f"{len(formatted_results)} result(s)")
    
    def _t(self, key, default):
        """Translate UI string using TranslationManager if available."""
        if self.translation_manager:
            return self.translation_manager.translate(key, default)
        return default
    
    def _get_language_name(self, lang_code):
        """Get human-readable language name."""
        language_names = {
            'fra': 'Français',
            'ger': 'Deutsch',
            'ita': 'Italiano',
            'eng': 'English',
            'roh': 'Rumantsch',
        }
        return language_names.get(lang_code, lang_code)
    
    def _get_current_language_code(self):
        """Get current language code from TranslationManager."""
        if self.translation_manager:
            current_lang = self.translation_manager.get_current_language()
            return current_lang[:3].lower() if current_lang else 'fra'
        return 'fra'
