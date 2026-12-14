# -*- coding: utf-8 -*-
"""Widget for searching GeoNetwork keywords.

Uses KeywordsService from config.api for API access.
"""

from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QComboBox
)
from qgis.PyQt.QtCore import Qt, pyqtSignal, QTimer

from ..api.keywords_service import KeywordsService


class KeywordsSearchWidget(QWidget):
    """
    Widget for searching GeoNetwork keywords.
    
    Features:
    - Query GeoNetwork API for keywords via KeywordsService
    - Live search suggestions
    - Multiple thesaurus support
    - Multilingual support
    - Offline error handling
    """
    
    # Signals
    keyword_selected = pyqtSignal(str, dict, str, str)  # (term_name, labels_dict, thesaurus_key, uri)
    
    def __init__(self, parent=None, translation_manager=None):
        """
        Initialize the keywords search widget.
        
        Args:
            parent: Parent widget
            translation_manager: TranslationManager for UI translations and language detection
        """
        super().__init__(parent)
        self.service = KeywordsService()
        self.translation_manager = translation_manager
        
        # Debounce timer to avoid excessive API calls
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self._do_search)
        self.search_timer.setInterval(500)  # 500ms delay after user stops typing
        
        self._init_ui()
    
    def _init_ui(self):
        """Initialize the UI with keyword search."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Thesaurus selector (first row)
        thesaurus_layout = QHBoxLayout()
        thesaurus_label = QLabel(self._t('thesaurus', 'Thesaurus:'))
        
        self.thesaurus_selector = QComboBox()
        
        # Populate thesaurus options from service
        for key, display_name in KeywordsService.THESAURUS_OPTIONS.items():
            self.thesaurus_selector.addItem(display_name, key)
        
        self.thesaurus_selector.setMaximumWidth(300)
        
        thesaurus_layout.addWidget(thesaurus_label)
        thesaurus_layout.addWidget(self.thesaurus_selector)
        thesaurus_layout.addStretch()
        layout.addLayout(thesaurus_layout)
        
        # Search bar with language selector (second row)
        search_layout = QHBoxLayout()
        search_label = QLabel(self._t('search', 'Search:'))
        
        # Language selector with translated language names
        self.lang_selector = QComboBox()
        language_codes = ['fra', 'ger', 'ita', 'eng', 'roh']
        for lang_code in language_codes:
            lang_name = self._get_language_name(lang_code)
            self.lang_selector.addItem(lang_name, lang_code)
        self.lang_selector.setMaximumWidth(100)
        
        # Pre-select current language
        current_lang = self._get_current_language_code()
        index = self.lang_selector.findData(current_lang)
        if index >= 0:
            self.lang_selector.setCurrentIndex(index)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(self._t('placeholder_search', 'Type to search keywords...'))
        self.search_input.textChanged.connect(self._on_text_changed)
        
        search_layout.addWidget(search_label)
        search_layout.addWidget(QLabel(self._t('lang', 'Lang:')))
        search_layout.addWidget(self.lang_selector)
        search_layout.addWidget(self.search_input, 1)
        layout.addLayout(search_layout)
        
        # Suggestions list
        suggestions_label = QLabel(self._t('suggestions', 'Suggestions:'))
        layout.addWidget(suggestions_label)
        
        self.suggestions = QListWidget()
        self.suggestions.setMaximumHeight(200)
        self.suggestions.itemClicked.connect(self._on_keyword_clicked)
        layout.addWidget(self.suggestions)
        
        # Info label
        self.info = QLabel('')
        self.info.setStyleSheet('color: gray; font-size: 11px;')
        layout.addWidget(self.info)
    
    def _t(self, key: str, default: str) -> str:
        """Get translated UI string.
        
        Args:
            key: Translation key
            default: Default value if translation not found
            
        Returns:
            Translated string or default
        """
        if self.translation_manager:
            return self.translation_manager.get_ui_string(key, default)
        return default
    
    def _get_current_language_code(self) -> str:
        """Get current language code in GeoNetwork format (fra, ger, ita, eng, roh).
        
        Returns:
            Language code (fra, ger, ita, eng, roh)
        """
        if not self.translation_manager:
            return 'fra'  # Default to French
        return self.translation_manager.get_current_language_code(target_format='geo')
    
    def _get_language_name(self, lang_code: str) -> str:
        """Get translated language name.
        
        Args:
            lang_code: GeoNetwork language code (fra, ger, ita, eng, roh)
            
        Returns:
            Translated language name or code if not found
        """
        if not self.translation_manager:
            return lang_code
        return self.translation_manager.get_language_name(lang_code, format_type='geo')
    
    def _on_text_changed(self, text: str):
        """
        Handle search input changes with debouncing.
        
        Resets the debounce timer on each keystroke, so the actual search
        only happens 500ms after the user stops typing.
        """
        # Clear previous timer
        self.search_timer.stop()
        
        # Clear suggestions immediately
        self.suggestions.clear()
        
        # Restart timer for debounced search
        self.search_timer.start()
    
    def _do_search(self):
        """Perform the actual search after debounce delay."""
        text = self.search_input.text()
        
        if len(text) < 2:
            self.info.setText(f"Type at least 2 characters ({len(text)}/2)")
            return
        
        # Get selected language and thesaurus
        language = self.lang_selector.currentText()
        thesaurus_key = self.thesaurus_selector.currentData()
        
        # Search using service
        results = self.service.search_keywords(
            search_term=text,
            language=language,
            thesaurus_key=thesaurus_key
        )
        
        if not results:
            self.info.setText("No results found")
            return
        
        self.info.setText(f"Found {len(results)} results")
        
        # Populate suggestions list
        for result in results:
            # Display: "value (thesaurus_key)"
            display_text = f"{result['value']} ({result['thesaurus_key']})"
            item = QListWidgetItem(display_text)
            
            # Store complete result data
            item.setData(Qt.UserRole, {
                'value': result['value'],
                'uri': result['uri'],
                'thesaurus_key': result['thesaurus_key'],
                'labels': result['labels'],
            })
            
            self.suggestions.addItem(item)
    
    def _on_keyword_clicked(self, item: QListWidgetItem):
        """Handle keyword selection."""
        result = item.data(Qt.UserRole)
        
        # Emit signal with keyword data
        self.keyword_selected.emit(
            result['value'],
            result['labels'],
            result['thesaurus_key'],
            result['uri']
        )
        
        self.info.setText(f"Selected: {result['value']}")
