# -*- coding: utf-8 -*-
"""Dialog UI Helpers - Centralized UI utilities and translation management.

Provides common dialog functionality:
- Translation utilities
- Message dialogs (info, warning, error, question)
- Combobox population with translations
- Topic/subtopic filtering
"""

from qgis.PyQt.QtWidgets import QMessageBox, QComboBox

from config.constants import SUBTOPIC_BY_TOPIC


class DialogUIHelper:
    """Helper class for dialog UI operations and translations."""
    
    def __init__(self, translation_manager, parent_dialog=None):
        """
        Initialize dialog helper.
        
        Args:
            translation_manager: TranslationManager instance for translations
            parent_dialog: Parent dialog (for message boxes and combobox references)
        """
        self.translation_manager = translation_manager
        self.parent_dialog = parent_dialog
    
    # ========== Translation Methods ==========
    
    def translate(self, key: str, default=None) -> str:
        """Translate a form label using TranslationManager.

        Args:
            key: Translation key (e.g., 'title', 'abstract')
            default: Default value if translation not found

        Returns:
            Translated label or default
        """
        return self.translation_manager.translate_ui("formLabels", key, default or key)
    
    def get_language_name(self, lang_code: str) -> str:
        """Get translated language name.

        Args:
            lang_code: QGIS language code (DE, FR, IT, EN, RM)

        Returns:
            Translated language name or code if not found
        """
        return self.translation_manager.get_language_name(lang_code, format_type="qgis")
    
    def populate_combobox_with_translations(self, combobox: QComboBox, 
                                            category: str, codes: tuple) -> None:
        """Populate a combobox with translated items.

        Args:
            combobox: QComboBox to populate
            category: Translation category (e.g., 'topicCategories')
            codes: Tuple of codes to translate
        """
        for code in codes:
            translation = self.translation_manager.translate(category, code, code)
            combobox.addItem(translation, code)
    
    def populate_subtopic_for_topic(self, subtopic_combobox: QComboBox, 
                                    topic_code: str, 
                                    default_subtopic: str = None) -> None:
        """Filter and populate subtopic combobox based on selected topic.

        Args:
            subtopic_combobox: QComboBox for subtopics
            topic_code: The selected topic category code
            default_subtopic: Optional subtopic code to select after populating (for XML loading).
                             When None, resets to empty/first option (for interactive topic changes).
        """
        # Get subtopics for this topic
        subtopics = SUBTOPIC_BY_TOPIC.get(topic_code, [])
        
        # Block signals during update to prevent cascading events
        subtopic_combobox.blockSignals(True)
        
        # Clear combobox
        subtopic_combobox.clear()
        
        # Add filtered subtopics or indicate no subtopics available
        if subtopics:
            for subtopic_code in subtopics:
                translation = self.translation_manager.translate("subtopicCategories", subtopic_code, subtopic_code)
                subtopic_combobox.addItem(translation, subtopic_code)
            
            # Only add orphaned subtopic if loading from XML
            if default_subtopic and default_subtopic not in subtopics:
                # Add the orphaned subtopic (preserve metadata when loading from XML)
                translation = self.translation_manager.translate(
                    "subtopicCategories", default_subtopic, default_subtopic
                )
                subtopic_combobox.addItem(translation, default_subtopic)
                # Select it
                index = subtopic_combobox.findData(default_subtopic)
                if index >= 0:
                    subtopic_combobox.setCurrentIndex(index)
                else:
                    subtopic_combobox.setCurrentIndex(0)
            elif default_subtopic and default_subtopic in subtopics:
                # Normal case: subtopic belongs to this topic
                index = subtopic_combobox.findData(default_subtopic)
                if index >= 0:
                    subtopic_combobox.setCurrentIndex(index)
                else:
                    subtopic_combobox.setCurrentIndex(0)
            else:
                # No default_subtopic specified (reset case) - select first option
                subtopic_combobox.setCurrentIndex(0)
        else:
            # No subtopics for this topic - add placeholder
            placeholder_text = self.translation_manager.get_ui_string("noSubtopicsAvailable", "No subtopics available")
            subtopic_combobox.addItem(placeholder_text, "")
            
            # Only add orphaned subtopic if loading from XML
            if default_subtopic:
                translation = self.translation_manager.translate(
                    "subtopicCategories", default_subtopic, default_subtopic
                )
                subtopic_combobox.addItem(translation, default_subtopic)
                # Select the orphaned subtopic instead of placeholder
                index = subtopic_combobox.findData(default_subtopic)
                if index >= 0:
                    subtopic_combobox.setCurrentIndex(index)
                else:
                    subtopic_combobox.setCurrentIndex(0)
            else:
                subtopic_combobox.setCurrentIndex(0)
        
        subtopic_combobox.blockSignals(False)
    
    # ========== Message Dialog Methods ==========
    
    def show_info(self, title_key: str, text_key: str, **kwargs) -> None:
        """Show information dialog with translated messages.

        Args:
            title_key: Translation key for dialog title
            text_key: Translation key for dialog text
            **kwargs: Optional format arguments for text translation
        """
        msg_title = self.translation_manager.get_message(title_key)
        msg_text = self.translation_manager.get_message(text_key, **kwargs)
        QMessageBox.information(self.parent_dialog, msg_title, msg_text)
    
    def show_warning(self, title_key: str, text_key: str, **kwargs) -> None:
        """Show warning dialog with translated messages.

        Args:
            title_key: Translation key for dialog title
            text_key: Translation key for dialog text
            **kwargs: Optional format arguments for text translation
        """
        msg_title = self.translation_manager.get_message(title_key)
        msg_text = self.translation_manager.get_message(text_key, **kwargs)
        QMessageBox.warning(self.parent_dialog, msg_title, msg_text)
    
    def show_error(self, title_key: str, text_key: str, **kwargs) -> None:
        """Show error dialog with translated messages.

        Args:
            title_key: Translation key for dialog title
            text_key: Translation key for dialog text
            **kwargs: Optional format arguments for text translation
        """
        msg_title = self.translation_manager.get_message(title_key)
        msg_text = self.translation_manager.get_message(text_key, **kwargs)
        QMessageBox.critical(self.parent_dialog, msg_title, msg_text)
    
    def show_question(self, title_key: str, text_key: str, **kwargs) -> bool:
        """Show yes/no question dialog with translated messages.

        Args:
            title_key: Translation key for dialog title
            text_key: Translation key for dialog text
            **kwargs: Optional format arguments for text translation

        Returns:
            True if user clicked Yes, False if user clicked No
        """
        msg_title = self.translation_manager.get_message(title_key)
        msg_text = self.translation_manager.get_message(text_key, **kwargs)
        reply = QMessageBox.warning(self.parent_dialog, msg_title, msg_text, 
                                    QMessageBox.Yes | QMessageBox.No)
        return reply == QMessageBox.Yes
    
    def show_info_with_message(self, title: str, message: str) -> None:
        """Show information dialog with pre-translated title and message.

        Args:
            title: Pre-translated title string
            message: Pre-translated message string
        """
        QMessageBox.information(self.parent_dialog, title, message)
    
    def show_warning_with_message(self, title: str, message: str) -> None:
        """Show warning dialog with pre-translated title and message.

        Args:
            title: Pre-translated title string
            message: Pre-translated message string
        """
        QMessageBox.warning(self.parent_dialog, title, message)
    
    def show_error_with_message(self, title: str, message: str) -> None:
        """Show error dialog with pre-translated title and message.

        Args:
            title: Pre-translated title string
            message: Pre-translated message string
        """
        QMessageBox.critical(self.parent_dialog, title, message)
