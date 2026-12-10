# -*- coding: utf-8 -*-
"""Translation manager for loading localized codelists from JSON files."""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional


class TranslationManager:
    """Manages loading and providing localized translations from JSON files."""
    
    def __init__(self, plugin_dir: str):
        """Initialize the translation manager.
        
        Args:
            plugin_dir: Root directory of the plugin
        """
        self.plugin_dir = plugin_dir
        self.i18n_dir = Path(plugin_dir) / 'i18n'
        self.translations: Dict[str, Dict[str, Any]] = {}
        self.current_language = 'DE'  # Default language
        self._load_all_translations()
    
    def _load_all_translations(self) -> None:
        """Load all available translation files."""
        for lang in ('DE', 'FR', 'IT', 'EN', 'RM'):
            filepath = self.i18n_dir / f'codelists_{lang}.json'
            if filepath.exists():
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        self.translations[lang] = json.load(f)
                except (json.JSONDecodeError, IOError) as e:
                    print(f"Warning: Failed to load translations for {lang}: {e}")
                    self.translations[lang] = {}
    
    def set_language(self, language: str) -> None:
        """Set the current language for translations.
        
        Args:
            language: Language code (DE, FR, IT, EN, RM)
        """
        if language in self.translations:
            self.current_language = language
        else:
            # Fallback to German if language not available
            self.current_language = 'DE'
    
    def get_language(self) -> str:
        """Get the current language.
        
        Returns:
            Current language code
        """
        return self.current_language
    
    def translate(self, category: str, code: str, default: Optional[str] = None) -> str:
        """Translate a code from a category.
        
        Args:
            category: Category name (e.g., 'topicCategories', 'maintenanceFrequencies')
            code: Code to translate
            default: Default value if translation not found
        
        Returns:
            Translated text or code/default if not found
        """
        translations = self.translations.get(self.current_language, {})
        category_data = translations.get(category, {})
        
        # Try to get the translation
        result = category_data.get(code)
        if result:
            return result
        
        # Fallback to default language (German) if translation not found
        if self.current_language != 'DE':
            de_translations = self.translations.get('DE', {})
            de_category = de_translations.get(category, {})
            result = de_category.get(code)
            if result:
                return result
        
        # Return default or the code itself
        return default or code
    
    def get_category_items(self, category: str, codes: tuple) -> Dict[str, str]:
        """Get translated items for a category.
        
        Args:
            category: Category name (e.g., 'topicCategories', 'maintenanceFrequencies')
            codes: Tuple of codes to translate
        
        Returns:
            Dictionary mapping codes to translated text
        """
        result = {}
        for code in codes:
            translation = self.translate(category, code, code)
            result[code] = translation
        return result
    
    def get_translated_items_list(self, category: str, codes: tuple) -> list:
        """Get list of translated items for a category.
        
        Args:
            category: Category name
            codes: Tuple of codes to translate
        
        Returns:
            List of tuples: (code, translated_text)
        """
        return [(code, self.translate(category, code, code)) for code in codes]
    
    def get_code_from_translation(self, category: str, translation: str) -> Optional[str]:
        """Get code from translated text (reverse lookup).
        
        Args:
            category: Category name
            translation: Translated text
        
        Returns:
            Code if found, None otherwise
        """
        translations = self.translations.get(self.current_language, {})
        category_data = translations.get(category, {})
        
        for code, trans_text in category_data.items():
            if trans_text == translation:
                return code
        
        return None
    
    def get_all_categories(self) -> list:
        """Get list of available categories.
        
        Returns:
            List of category names
        """
        lang_translations = self.translations.get(self.current_language, {})
        return list(lang_translations.keys())
    
    def get_multilingual_translation(self, category: str, code: str) -> Dict[str, str]:
        """Get translations for a code in all available languages.
        
        Args:
            category: Category name (e.g., 'legalTerms', 'topicCategories')
            code: Code to translate
        
        Returns:
            Dictionary mapping language codes (DE, FR, IT, EN, RM) to translated text
        """
        result = {}
        for lang in ('DE', 'FR', 'IT', 'EN', 'RM'):
            lang_trans = self.translations.get(lang, {})
            category_data = lang_trans.get(category, {})
            translation = category_data.get(code)
            if translation:
                result[lang] = translation
        return result
    
    def translate_ui(self, category: str, code: str, default: Optional[str] = None) -> str:
        """Translate a UI label (alias for translate method, using current language).
        
        Args:
            category: Category name (e.g., 'formLabels')
            code: Code to translate
            default: Default value if translation not found
        
        Returns:
            Translated text or default if not found
        """
        return self.translate(category, code, default or code)
    
    def get_message(self, message_key: str, default: Optional[str] = None, **kwargs) -> str:
        """Get a translated message.
        
        Args:
            message_key: Message key (e.g., 'requiredFieldTitle', 'pleaseEnterTitle')
            default: Default value if message not found
            **kwargs: Format arguments for the message (e.g., path=..., exc=...)
        
        Returns:
            Translated message, optionally formatted with kwargs
        """
        message = self.translate('messages', message_key, default or message_key)
        
        # Format message with kwargs if provided
        if kwargs:
            try:
                message = message.format(**kwargs)
            except KeyError:
                # If formatting fails, return unformatted message
                pass
        
        return message
    
    def detect_qgis_language(self) -> str:
        """Detect QGIS application language and set it in translation manager.
        
        Returns:
            Language code (DE, FR, IT, EN, RM) or 'DE' as fallback
        """
        try:
            from qgis.core import QgsApplication
            qgis_locale = QgsApplication.instance().locale()
            # Map QGIS locale to our language codes
            lang_map = {
                'de': 'DE',
                'fr': 'FR',
                'it': 'IT',
                'en': 'EN',
                'rm': 'RM',
            }
            lang_code = lang_map.get(qgis_locale.language().lower(), 'DE')
            self.set_language(lang_code)
            return lang_code
        except Exception:
            # Fallback to German if detection fails
            self.set_language('DE')
            return 'DE'
