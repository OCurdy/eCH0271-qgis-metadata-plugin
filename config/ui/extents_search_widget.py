# -*- coding: utf-8 -*-
"""Widget for searching GeoNetwork extents.

Uses SubtemplatesService from config.api for API access.
"""

from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QComboBox, QPushButton
)
from qgis.PyQt.QtCore import Qt, pyqtSignal

from ..api.subtemplates_service import SubtemplatesService


class ExtentsSearchWidget(QWidget):
    """
    Widget for searching GeoNetwork extents (EX_Extent subtemplates).
    
    Features:
    - Query GeoNetwork API for extent subtemplates via SubtemplatesService
    - Display extent details (title, coordinates, organization)
    - Multilingual support
    - Offline error handling
    - UUID-based retrieval for full XML
    """
    
    # Signals
    extent_selected = pyqtSignal(str, dict)  # (uuid, metadata_dict)
    
    def __init__(self, parent=None):
        """
        Initialize the extents search widget.
        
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
        lang_label = QLabel(self._translate('extentLanguage', 'Language:'))
        
        self.lang_selector = QComboBox()
        self.lang_selector.addItems(['fra', 'ger', 'ita', 'eng', 'roh'])
        self.lang_selector.setMaximumWidth(60)
        
        lang_layout.addWidget(lang_label)
        lang_layout.addWidget(self.lang_selector)
        lang_layout.addStretch()
        layout.addLayout(lang_layout)
        
        # Search bar with button (second row)
        search_layout = QHBoxLayout()
        search_label = QLabel(self._translate('extentSearch', 'Search:'))
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(self._translate('extentSearchPlaceholder', 'Type to search extents...'))
        self.search_input.textChanged.connect(self._on_search_changed)
        self.search_input.returnPressed.connect(self._on_search_clicked)
        
        self.search_button = QPushButton(self._translate('extentSearch', 'Search'))
        self.search_button.clicked.connect(self._on_search_clicked)
        self.search_button.setMaximumWidth(80)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input, 1)
        search_layout.addWidget(self.search_button)
        layout.addLayout(search_layout)
        
        # Suggestions list - display extent titles with details
        suggestions_label = QLabel(self._translate('extentAvailable', 'Available Extents:'))
        layout.addWidget(suggestions_label)
        
        self.suggestions = QListWidget()
        self.suggestions.setMaximumHeight(300)
        self.suggestions.itemClicked.connect(self._on_extent_clicked)
        layout.addWidget(self.suggestions)
        
        # Details display area
        self.details_label = QLabel('')
        self.details_label.setStyleSheet('color: gray; font-size: 10px;')
        self.details_label.setWordWrap(True)
        layout.addWidget(self.details_label)
    
    def _translate(self, key, default):
        """Translate UI text. Override in subclass for actual translations."""
        return default
    
    def set_translation_function(self, translate_func):
        """
        Set external translation function.
        
        Args:
            translate_func: Function taking (key, default) and returning translated string
        """
        self._translate = translate_func
    
    def _on_search_changed(self, text: str):
        """Handle search input changes - only show button when text exists."""
        self.search_button.setEnabled(len(text) >= 2)
    
    def _on_search_clicked(self):
        """Handle search button click."""
        search_term = self.search_input.text()
        if len(search_term) >= 2:
            self._perform_search(search_term)
    
    def _get_localized_title(self, result: dict, language: str) -> str:
        """
        Extract the localized title for an extent based on selected language.
        
        GeoNetwork returns resourceTitleObject with language-specific keys:
        - 'default': fallback title
        - 'langfra': French (fra)
        - 'langger': German (ger)
        - 'langita': Italian (ita)
        - 'langeng': English (eng)
        - 'langroh': Romansh (roh)
        
        Args:
            result: Search result dict from service
            language: Selected language code (fra, ger, ita, eng, roh)
            
        Returns:
            Localized title string
        """
        # Map language codes to resourceTitleObject keys
        lang_map = {
            'fra': 'langfre',
            'ger': 'langger',
            'ita': 'langita',
            'eng': 'langeng',
            'roh': 'langroh',
        }
        
        lang_key = lang_map.get(language, 'default')
        
        # Try to get from resourceTitleObject if available (from GeoNetwork API)
        if 'resourceTitleObject' in result:
            title_obj = result['resourceTitleObject']
            if isinstance(title_obj, dict):
                # Try language-specific key first
                if lang_key in title_obj:
                    return title_obj[lang_key]
                # Fallback to default
                if 'default' in title_obj:
                    return title_obj['default']
        
        # Fallback to basic title field
        return result.get('title', 'Untitled')
    
    def _perform_search(self, search_term: str):
        """
        Perform extent search using service.
        
        Args:
            search_term: Search query
        """
        self.suggestions.clear()
        self.details_label.setText('')
        language = self.lang_selector.currentText()
        
        # Search using service (type='extent' for EX_Extent)
        results = self.service.search_subtemplates(
            search_term=search_term,
            subtemplate_type='extent',
            language=language
        )
        
        if not results:
            self.details_label.setText("No results found")
            return
        
        # Populate suggestions list with language-specific titles
        for result in results:
            # Get language-specific title from resourceTitleObject if available
            display_text = self._get_localized_title(result, language)
            item = QListWidgetItem(display_text)
            
            # Store complete result data
            item.setData(Qt.UserRole, result)
            
            self.suggestions.addItem(item)
        
        # Show summary
        self.details_label.setText(f"Found {len(results)} extent(s). Click to view details.")
    
    def _on_extent_clicked(self, item: QListWidgetItem):
        """Handle extent selection and display details."""
        metadata = item.data(Qt.UserRole)
        
        # Build details text with all available information
        details_parts = [
            f"<b>Extent:</b> {metadata['title']}",
        ]
        
        # Add organization if available
        if metadata.get('org'):
            details_parts.append(f"<b>Organization:</b> {metadata['org']}")
        
        # Add email if available
        if metadata.get('email'):
            details_parts.append(f"<b>Contact:</b> {metadata['email']}")
        
        # Add change date if available
        if metadata.get('changeDate'):
            details_parts.append(f"<b>Modified:</b> {metadata['changeDate']}")
        
        # Display details
        self.details_label.setText('<br>'.join(details_parts))
        
        # Emit signal with extent metadata
        self.extent_selected.emit(metadata['uuid'], metadata)
