"""Translation manager for loading localized UI translations from JSON files."""

import json
import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional

LOGGER = logging.getLogger("TranslationManager")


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
        self.current_language = 'EN'  # Default to English, will be overridden by QGIS locale
        self._load_all_translations()
    
    def _load_all_translations(self) -> None:
        """Load all available translation files."""
        for lang in ('DE', 'EN', 'FR', 'IT', 'RM'):
            filepath = self.i18n_dir / f'ui_{lang}.json'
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
            language: Language code (DE, EN, FR, IT, RM)
        """
        if language in self.translations:
            self.current_language = language
        else:
            # Fallback to English if language not available
            self.current_language = 'EN'
    
    def detect_qgis_language(self) -> str:
        """Detect QGIS application language and set it.
        
        Returns:
            Detected language code (DE, EN, FR, IT, RM)
        """
        lang_map = {'DE': 'DE', 'FR': 'FR', 'IT': 'IT', 'EN': 'EN', 'RM': 'RM'}
        locale_candidates = []

        try:
            from qgis.core import QgsApplication, QgsSettings
            from qgis.PyQt.QtCore import QLocale

            settings_locale = QgsSettings().value('locale/userLocale', '', type=str)
            if settings_locale:
                locale_candidates.append(settings_locale)

            app = QgsApplication.instance()
            if app is not None and hasattr(app, 'locale'):
                app_locale = app.locale()
                if hasattr(app_locale, 'name'):
                    locale_candidates.append(app_locale.name())
                elif isinstance(app_locale, str):
                    locale_candidates.append(app_locale)

            locale_candidates.append(QLocale().name())
        except Exception as exc:
            LOGGER.warning("Could not read QGIS locale candidates: %s", exc)

        for locale_value in locale_candidates:
            if not locale_value:
                continue
            lang_code = str(locale_value)[:2].upper()
            detected_lang = lang_map.get(lang_code)
            if detected_lang:
                self.set_language(detected_lang)
                return detected_lang

        self.current_language = 'EN'
        return 'EN'
    
    def get_language(self) -> str:
        """Get the current language.
        
        Returns:
            Current language code
        """
        return self.current_language
    
    def translate(self, category: str, code: str, default: Optional[str] = None) -> str:
        """Translate a code from a category.
        
        Args:
            category: Category name (e.g., 'topicCategories', 'maintenanceFrequencies', 'ui')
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
        
        # Fallback to English if translation not found
        if self.current_language != 'EN':
            en_translations = self.translations.get('EN', {})
            en_category = en_translations.get(category, {})
            result = en_category.get(code)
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
            category: Category name (e.g., 'formLabels', 'ui')
            code: Code to translate
            default: Default value if translation not found
        
        Returns:
            Translated text or default if not found
        """
        return self.translate(category, code, default or code)
    
    def get_ui_string(self, key: str, default: Optional[str] = None) -> str:
        """Get a translated UI string.
        
        Args:
            key: UI string key (e.g., 'save_button', 'export_button')
            default: Default value if translation not found
        
        Returns:
            Translated UI string or default if not found
        """
        return self.translate('ui', key, default or key)
    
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
    
    def get_language_name(self, lang_code: str, format_type: str = 'geo') -> str:
        """Get translated language name.
        
        Maps between QGIS format (DE, FR, IT, EN, RM) and GeoNetwork format (fra, ger, ita, eng, roh).
        
        Args:
            lang_code: Language code in either format:
                - QGIS format: DE, FR, IT, EN, RM
                - GeoNetwork format: fra, ger, ita, eng, roh
            format_type: Input format ('qgis' or 'geo', default 'geo')
        
        Returns:
            Translated language name
        """
        # Map language codes to translation keys
        qgis_to_key = {
            'DE': 'lang_ger',
            'FR': 'lang_fra',
            'IT': 'lang_ita',
            'EN': 'lang_eng',
            'RM': 'lang_roh',
        }
        
        geo_to_key = {
            'fra': 'lang_fra',
            'ger': 'lang_ger',
            'ita': 'lang_ita',
            'eng': 'lang_eng',
            'roh': 'lang_roh',
        }
        
        # Select the appropriate mapping based on format_type
        lang_map = qgis_to_key if format_type == 'qgis' else geo_to_key
        
        key = lang_map.get(lang_code)
        if key:
            # Try to find in formLabels first, then in ui section
            result = self.translate('formLabels', key, None)
            if result:
                return result
            result = self.translate('ui', key, None)
            if result:
                return result
            # Fallback to language code
            return lang_code
        return lang_code
    
    def get_current_language_code(self, target_format: str = 'geo') -> str:
        """Get current language code in specified format.
        
        Converts from QGIS internal format to various target formats.
        
        Args:
            target_format: Output format ('geo', 'qgis', 'iso639-1', default 'geo')
                - 'geo': GeoNetwork format (fra, ger, ita, eng, roh)
                - 'qgis': QGIS format in uppercase (DE, FR, IT, EN, RM)
                - 'iso639-1': ISO 639-1 format in lowercase (de, fr, it, en, rm)
        
        Returns:
            Language code in target format
        """
        current = self.get_language()
        
        if target_format == 'geo':
            # Convert QGIS format (DE, FR, IT, EN, RM) to GeoNetwork format (fra, ger, ita, eng, roh)
            lang_map = {
                'DE': 'ger',
                'FR': 'fra',
                'IT': 'ita',
                'EN': 'eng',
                'RM': 'roh',
            }
            return lang_map.get(current, 'fra')  # Default to French
        elif target_format == 'iso639-1':
            # Convert QGIS format to ISO 639-1 lowercase
            lang_map = {
                'DE': 'de',
                'FR': 'fr',
                'IT': 'it',
                'EN': 'en',
                'RM': 'rm',
            }
            return lang_map.get(current, 'fr')  # Default to French
        else:
            # Return QGIS format as-is (uppercase)
            return current
    
    def get_legal_terms_list(self) -> list:
        """Get list of legal terms with their translated labels.
        
        Returns:
            List of tuples (code, translated_label) from legalTerms section
        """
        translations = self.translations.get(self.current_language, {})
        legal_terms = translations.get('legalTerms', {})
        
        # Return as list of tuples, preserving order: empty string first, then others
        result = []
        if '' in legal_terms:
            result.append(('', legal_terms['']))
        
        # Add other terms in a consistent order
        for key in ['OPEN', 'ASK', 'BY', 'BY_ASK', 'BY-SA', 'ZERO']:
            if key in legal_terms:
                result.append((key, legal_terms[key]))
        
        # Add any remaining terms
        for key, value in legal_terms.items():
            if key not in ('', 'OPEN', 'ASK', 'BY', 'BY_ASK', 'BY-SA', 'ZERO'):
                result.append((key, value))
        
        return result
    
    def get_keyword_label_in_current_language(self, labels_dict: dict, fallback: str = '') -> str:
        """Get keyword label in current language from multilingual labels dictionary.
        
        Keyword labels from GeoNetwork API come as multilingual dictionaries like:
        {'fr': 'forêt', 'de': 'Wald', 'it': 'foresta', 'en': 'forest'}
        
        This method returns the label in the current QGIS language, with fallbacks.
        
        Args:
            labels_dict: Dictionary of language code -> label (e.g., from KeywordsService)
            fallback: Fallback value if no matching language found
        
        Returns:
            Label in current language, or fallback value
        """
        if not labels_dict:
            return fallback
        
        # Map QGIS language format (DE, FR, IT, EN, RM) to keywords dict format (de, fr, it, en, rm)
        current_lang_qgis = self.get_language()  # e.g., 'FR'
        current_lang_lower = current_lang_qgis.lower()  # e.g., 'fr'
        
        # Try current language first
        if current_lang_lower in labels_dict:
            return labels_dict[current_lang_lower]
        
        # Fallback to English
        if 'en' in labels_dict:
            return labels_dict['en']
        
        # Fallback to French
        if 'fr' in labels_dict:
            return labels_dict['fr']
        
        # Fallback to German
        if 'de' in labels_dict:
            return labels_dict['de']
        
        # Return first available label
        for label in labels_dict.values():
            if label:
                return label
        
        return fallback

