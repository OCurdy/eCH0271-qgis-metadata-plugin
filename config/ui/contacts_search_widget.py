# -*- coding: utf-8 -*-
"""Widget for searching GeoNetwork contacts.

Uses SubtemplatesService from config.api for API access.
"""

from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QComboBox, QPushButton
)
from qgis.PyQt.QtCore import Qt, pyqtSignal

from ..api.subtemplates_service import SubtemplatesService


class ContactsSearchWidget(QWidget):
    """
    Widget for searching GeoNetwork contacts (CI_Responsibility subtemplates).
    
    Features:
    - Query GeoNetwork API for contact subtemplates via SubtemplatesService
    - Live search suggestions
    - Multilingual support
    - Offline error handling
    - UUID-based retrieval for full XML
    """
    
    # Signals
    contact_selected = pyqtSignal(str, dict)  # (uuid, metadata_dict)
    
    def __init__(self, parent=None):
        """
        Initialize the contacts search widget.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.service = SubtemplatesService()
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
        self.search_input.setPlaceholderText('Type to search contacts...')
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
        self.suggestions.itemClicked.connect(self._on_contact_clicked)
        layout.addWidget(self.suggestions)
        
        # Info label
        self.info = QLabel('')
        self.info.setStyleSheet('color: gray; font-size: 11px;')
        layout.addWidget(self.info)
    
    def _on_search_changed(self, text: str):
        """Handle search input changes - only show button when text exists."""
        self.search_button.setEnabled(len(text) >= 2)
    
    def _on_search_clicked(self):
        """Handle search button click."""
        search_term = self.search_input.text()
        if len(search_term) >= 2:
            self._perform_search(search_term)
    
    def _perform_search(self, search_term: str):
        """
        Perform contact search using service.
        
        Args:
            search_term: Search query
        """
        self.suggestions.clear()
        language = self.lang_selector.currentText()
        
        # Search using service (type='contact' for CI_Responsibility)
        results = self.service.search_subtemplates(
            search_term=search_term,
            subtemplate_type='contact',
            language=language
        )
        
        if not results:
            self.info.setText("No results found")
            return
        
        self.info.setText(f"Found {len(results)} results")
        
        # Populate suggestions list
        for result in results:
            # Display: "Title\nUUID..."
            display_text = f"{result['title']}\n{result['uuid'][:8]}..."
            item = QListWidgetItem(display_text)
            
            # Store complete result data
            item.setData(Qt.UserRole, result)
            
            self.suggestions.addItem(item)
    
    def _on_contact_clicked(self, item: QListWidgetItem):
        """Handle contact selection."""
        metadata = item.data(Qt.UserRole)
        
        # Emit signal with contact metadata
        self.contact_selected.emit(metadata['uuid'], metadata)
        
        self.info.setText(f"Selected: {metadata['title']}")
