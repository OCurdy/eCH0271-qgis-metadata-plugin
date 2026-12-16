# -*- coding: utf-8 -*-
"""Tabbed metadata dialog and eCH-0271 XML exporter."""

import json
import os
import uuid
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

try:
    from lxml import etree as lxml_etree
except ImportError:
    lxml_etree = None

from qgis.PyQt import uic
from qgis.PyQt.QtCore import Qt, QDateTime, QDate, QSize
from qgis.PyQt.QtGui import QPixmap, QIcon
from qgis.PyQt.QtWidgets import (
    QAction,
    QCheckBox,
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .config.constants import (
    LANGUAGES,
    NAMESPACES,
    TOPIC_CATEGORIES_CODES,
    MAINTENANCE_FREQUENCIES_CODES,
    SUBTOPIC_CATEGORIES_CODES,
    PROGRESS_CODES,
    ASSOCIATION_TYPES_CODES,
    PROTOCOL_CODES,
    SUBTOPIC_BY_TOPIC,
    BASIC_GEODATA_LEVELS,
)
from .config.thesaurus_manager import ThesaurusManager
from .config.ui.keywords_search_widget import KeywordsSearchWidget
from .config.contacts_manager import ContactsManager
from .config.translation_manager import TranslationManager
from .config.layer_metadata_manager import LayerMetadataManager
from .config.api.subtemplates_service import SubtemplatesService
from .config.ui.extents_search_widget import ExtentsSearchWidget
from .config.api.geonetwork_service import GeoNetworkService
from .config.credentials_manager import CredentialsManager
from .config.ui.geonetwork_login_dialog import GeoNetworkLoginDialog
from .config.ui.geonetwork_upload_dialog import GeoNetworkUploadDialog

from qgis.core import QgsMapLayer

FORM_CLASS, _ = uic.loadUiType(
    os.path.join(os.path.dirname(__file__), "eCH_0271_plugin_dialog_base.ui"),
    from_imports=True,
    import_from="eCH_0271_plugin",
)


class eCH0271Dialog(QDialog, FORM_CLASS):

    def __init__(self, translation_manager=None, parent=None, layer=None):
        super(eCH0271Dialog, self).__init__(parent)
        self.setupUi(self)
        self.resize(980, 720)

        # Store translation manager reference
        self.translation_manager = translation_manager

        # Set window title using translation
        if translation_manager:
            self.setWindowTitle(translation_manager.get_ui_string("title"))
        else:
            self.setWindowTitle("Create eCH-0271 Geometadata")

        # Handle layer selection if none provided or multiple layers exist
        if layer is None:
            # Try to get active layer from QGIS project
            # from qgis.core import QgsProject
            # active_layer = QgsProject.instance().activeLayer()

            # Get all layers in project
            from qgis.core import QgsProject

            all_layers = QgsProject.instance().mapLayers().values()
            raster_vector_layers = [l for l in all_layers if hasattr(l, "source")]  # Filter to data layers

            if len(raster_vector_layers) > 1:
                # Multiple layers: show selection dialog
                dialog = QDialog(parent)
                # Use translation if available, else default to English
                select_layer_text = (
                    translation_manager.get_ui_string("select_layer") if translation_manager else "Select layer"
                )
                dialog.setWindowTitle(select_layer_text)
                layout = QVBoxLayout(dialog)

                multiple_layers_text = (
                    translation_manager.get_ui_string("multiple_layers")
                    if translation_manager
                    else "Multiple layers found. Select the layer for metadata:"
                )
                label = QLabel(multiple_layers_text)
                layout.addWidget(label)

                combo = QComboBox()
                for lyr in raster_vector_layers:
                    combo.addItem(lyr.name(), lyr)

                # Set active layer as default if available
                # if active_layer and active_layer in raster_vector_layers:
                # combo.setCurrentText(active_layer.name())

                layout.addWidget(combo)

                btn_layout = QHBoxLayout()
                ok_btn = QPushButton("OK")
                cancel_btn = QPushButton(
                    "Cancel" if not translation_manager else translation_manager.get_ui_string("close_button", "Cancel")
                )
                ok_btn.clicked.connect(dialog.accept)
                cancel_btn.clicked.connect(dialog.reject)
                btn_layout.addStretch()
                btn_layout.addWidget(ok_btn)
                btn_layout.addWidget(cancel_btn)
                layout.addLayout(btn_layout)

                if dialog.exec_() == QDialog.Accepted:
                    layer = combo.currentData()
                else:
                    return  # User cancelled
            elif len(raster_vector_layers) == 1:
                layer = raster_vector_layers[0]
            # else: no layers, layer remains None

        # Initialize layer metadata manager
        self.layer = layer
        self.metadata_manager = LayerMetadataManager(layer)

        # Initialize translation manager (for codelists)
        if translation_manager is None:
            plugin_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.translation_manager = TranslationManager(plugin_dir)
            # Detect QGIS application language and set it
            self.translation_manager.detect_qgis_language()
        else:
            self.translation_manager = translation_manager

        # Initialize geocat services
        self.geonetwork_service = GeoNetworkService()
        self.credentials_manager = CredentialsManager()
        self.geocat_logged_in = False
        self.geocat_username = None

        # Initialize thesaurus manager
        plugin_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.thesaurus_manager = ThesaurusManager(plugin_dir)

        # Initialize contact manager
        self.contact_manager = ContactsManager()

        # Initialize internal metadata tracking (not user-editable)
        # Use intelligent UUID recovery: check QGIS native metadata first, then XML, then generate new
        self.metadata_uuid = self._recover_or_create_uuid()
        self.metadata_creation_date = QDateTime.currentDateTime()  # Set creation date to now
        self.metadata_revision_date = QDateTime.currentDateTime()  # Set revision date to now

        for prefix, uri in NAMESPACES.items():
            ET.register_namespace(prefix, uri)

        self.tabs = QTabWidget()
        self._build_identification_tab()
        self._build_status_tab()
        self._build_access_tab()
        self._build_associated_tab()

        # Translate tab titles
        self.tabs.setTabText(
            0, self.translation_manager.translate_ui("formLabels", "tabIdentification", "Identification")
        )
        self.tabs.setTabText(1, self.translation_manager.translate_ui("formLabels", "tabStatus", "Status and extents"))
        self.tabs.setTabText(2, self.translation_manager.translate_ui("formLabels", "tabAccess", "Access and contact"))
        self.tabs.setTabText(
            3, self.translation_manager.translate_ui("formLabels", "tabAssociated", "Associated and other")
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        # Add layer info if available
        if self.layer:
            layer_info = self.metadata_manager.get_layer_info()
            layer_info_template = self.translation_manager.get_ui_string("layer_info", "Layer: {name} ({type})")
            info_label_text = layer_info_template.format(
                name=layer_info.get("name", "Unknown"), type=layer_info.get("type", "unknown")
            )
            info_label = QLabel(info_label_text)
            layout.addWidget(info_label)

        layout.addWidget(self.tabs)

        # Metadata info section (read-only, discreet) - will be populated after XML load
        self.metadata_uuid_label = QLabel("-")
        self.metadata_uuid_label.setTextInteractionFlags(
            self.metadata_uuid_label.textInteractionFlags() | Qt.TextSelectableByMouse
        )
        self.metadata_uuid_label.setStyleSheet("color: gray; font-size: 10px;")

        self.metadata_creation_date_label = QLabel("-")
        self.metadata_creation_date_label.setTextInteractionFlags(
            self.metadata_creation_date_label.textInteractionFlags() | Qt.TextSelectableByMouse
        )
        self.metadata_creation_date_label.setStyleSheet("color: gray; font-size: 10px;")

        self.metadata_revision_date_label = QLabel("-")
        self.metadata_revision_date_label.setTextInteractionFlags(
            self.metadata_revision_date_label.textInteractionFlags() | Qt.TextSelectableByMouse
        )
        self.metadata_revision_date_label.setStyleSheet("color: gray; font-size: 10px;")

        # Update labels with current values
        self._update_metadata_info_display()

        # Create metadata info layout (horizontal, at left of buttons)
        metadata_info_layout = QHBoxLayout()
        metadata_info_layout.setSpacing(0)
        metadata_info_layout.setContentsMargins(0, 0, 0, 0)
        metadata_info_form = QFormLayout()
        metadata_info_form.setSpacing(4)
        metadata_info_form.setContentsMargins(0, 0, 0, 0)

        uuid_label = QLabel(self.translation_manager.get_ui_string("metadataUUID"))
        uuid_label.setStyleSheet("font-size: 9px;")
        created_label = QLabel(self.translation_manager.get_ui_string("metadataCreatedOn"))
        created_label.setStyleSheet("font-size: 9px;")
        updated_label = QLabel(self.translation_manager.get_ui_string("metadataUpdatedOn"))
        updated_label.setStyleSheet("font-size: 9px;")

        metadata_info_form.addRow(uuid_label, self.metadata_uuid_label)
        metadata_info_form.addRow(created_label, self.metadata_creation_date_label)
        metadata_info_form.addRow(updated_label, self.metadata_revision_date_label)

        metadata_info_layout.addLayout(metadata_info_form)
        metadata_info_layout.addStretch()

        layout.addLayout(metadata_info_layout)

        # Main buttons layout (vertical container for two rows of buttons)
        all_buttons_layout = QVBoxLayout()

        # First row: Standard buttons (save, export, validate, help, close)
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        # Save button if layer is available
        if self.layer:
            save_button = QPushButton(self.translation_manager.get_ui_string("save_button"))
            save_button.clicked.connect(self.save_metadata_to_layer)
            buttons_layout.addWidget(save_button)

        export_button = QPushButton(self.translation_manager.get_ui_string("export_button"))
        export_button.clicked.connect(self.export_metadata)
        buttons_layout.addWidget(export_button)

        validate_button = QPushButton(self.translation_manager.get_ui_string("validate_button"))
        validate_button.clicked.connect(self.validate_xml)
        buttons_layout.addWidget(validate_button)

        help_button = QPushButton(self.translation_manager.get_ui_string("help_button"))
        help_button.clicked.connect(self.open_help)
        buttons_layout.addWidget(help_button)

        close_button = QPushButton(self.translation_manager.get_ui_string("close_button"))
        close_button.clicked.connect(self.reject)
        buttons_layout.addWidget(close_button)

        all_buttons_layout.addLayout(buttons_layout)

        # Second row: GeoCAT buttons (login, push) with logo
        geocat_buttons_layout = QHBoxLayout()
        geocat_buttons_layout.addStretch()

        # Add GeoCAT logo
        plugin_dir = os.path.dirname(os.path.abspath(__file__))
        logo_path = os.path.join(plugin_dir, "resources", "geocat_logo.svg")

        if os.path.exists(logo_path):
            geocat_logo = QLabel()
            geocat_pixmap = QPixmap(logo_path)
            if not geocat_pixmap.isNull():
                scaled_pixmap = geocat_pixmap.scaledToHeight(24, Qt.SmoothTransformation)
                geocat_logo.setPixmap(scaled_pixmap)
                geocat_logo.setToolTip("geocat - Swiss Geospatial Metadata Catalog")
                geocat_buttons_layout.addWidget(geocat_logo)

        self.geocat_login_button = QPushButton(self.translation_manager.get_ui_string("loginGeocat"))
        self.geocat_login_button.clicked.connect(self._on_geocat_login_clicked)
        geocat_buttons_layout.addWidget(self.geocat_login_button)

        self.geocat_push_button = QPushButton(self.translation_manager.get_ui_string("pushToGeocat"))
        self.geocat_push_button.clicked.connect(self._on_geocat_push_clicked)
        self.geocat_push_button.setEnabled(False)  # Disabled until logged in
        geocat_buttons_layout.addWidget(self.geocat_push_button)

        all_buttons_layout.addLayout(geocat_buttons_layout)

        layout.addLayout(all_buttons_layout)

        # Auto-load metadata from layer when dialog opens
        if self.layer:
            # First try to load eCH-0271 metadata XML
            if self.metadata_manager.has_ech0271_metadata():
                self.load_metadata_from_layer()
            else:
                # If no eCH-0271 metadata, auto-load QGIS native metadata
                self._populate_form_from_qgis_metadata()

    def q(self, prefix, name):
        return "{{{}}}{}".format(NAMESPACES[prefix], name)

    def _t(self, key, default=None):
        """Translate a form label using TranslationManager.

        Args:
            key: Translation key (e.g., 'title', 'abstract')
            default: Default value if translation not found

        Returns:
            Translated label or default
        """
        return self.translation_manager.translate_ui("formLabels", key, default or key)

    def _get_language_name(self, lang_code):
        """Get translated language name.

        Args:
            lang_code: QGIS language code (DE, FR, IT, EN, RM)

        Returns:
            Translated language name or code if not found
        """
        return self.translation_manager.get_language_name(lang_code, format_type="qgis")

    def _populate_combobox_with_translations(self, combobox, category, codes):
        """Populate a combobox with translated items.

        Args:
            combobox: QComboBox to populate
            category: Translation category (e.g., 'topicCategories')
            codes: Tuple of codes to translate
        """
        for code in codes:
            translation = self.translation_manager.translate(category, code, code)
            combobox.addItem(translation, code)

    def _populate_subtopic_for_topic(self, topic_code, default_subtopic=None):
        """Filter and populate subtopic combobox based on selected topic.

        Args:
            topic_code: The selected topic category code
            default_subtopic: Optional subtopic code to select after populating (for XML loading).
                             When None, resets to empty/first option (for interactive topic changes).
                             When explicitly None (not provided), uses current UI selection if available.

        Note: This function signature changed - default_subtopic=None now means "reset",
        while previously it meant "use current UI value". To preserve current UI selection,
        pass a special sentinel value or simply don't pass the argument. For now, callers
        pass default_subtopic=None explicitly when they want a reset.
        """
        # Get subtopics for this topic
        subtopics = SUBTOPIC_BY_TOPIC.get(topic_code, [])

        # Block signals during update to prevent cascading events
        self.subtopic_category.blockSignals(True)

        # Clear combobox
        self.subtopic_category.clear()

        # Add filtered subtopics or indicate no subtopics available
        if subtopics:
            for subtopic_code in subtopics:
                translation = self.translation_manager.translate("subtopicCategories", subtopic_code, subtopic_code)
                self.subtopic_category.addItem(translation, subtopic_code)

            # Only add orphaned subtopic if we're loading from XML (default_subtopic is set to a real value)
            if default_subtopic and default_subtopic not in subtopics:
                # Add the orphaned subtopic (preserve metadata when loading from XML)
                translation = self.translation_manager.translate(
                    "subtopicCategories", default_subtopic, default_subtopic
                )
                self.subtopic_category.addItem(translation, default_subtopic)
                # Select it
                index = self.subtopic_category.findData(default_subtopic)
                if index >= 0:
                    self.subtopic_category.setCurrentIndex(index)
                else:
                    self.subtopic_category.setCurrentIndex(0)
            elif default_subtopic and default_subtopic in subtopics:
                # Normal case: subtopic belongs to this topic
                index = self.subtopic_category.findData(default_subtopic)
                if index >= 0:
                    self.subtopic_category.setCurrentIndex(index)
                else:
                    self.subtopic_category.setCurrentIndex(0)
            else:
                # No default_subtopic specified (reset case) - select first option
                self.subtopic_category.setCurrentIndex(0)
        else:
            # No subtopics for this topic - add placeholder
            placeholder_text = self.translation_manager.get_ui_string("noSubtopicsAvailable", "No subtopics available")
            self.subtopic_category.addItem(placeholder_text, "")

            # Only add orphaned subtopic if loading from XML
            if default_subtopic:
                translation = self.translation_manager.translate(
                    "subtopicCategories", default_subtopic, default_subtopic
                )
                self.subtopic_category.addItem(translation, default_subtopic)
                # Select the orphaned subtopic instead of placeholder
                index = self.subtopic_category.findData(default_subtopic)
                if index >= 0:
                    self.subtopic_category.setCurrentIndex(index)
                else:
                    self.subtopic_category.setCurrentIndex(0)
            else:
                self.subtopic_category.setCurrentIndex(0)

        self.subtopic_category.blockSignals(False)

    # ========== Message Dialog Helpers ==========
    def _show_info(self, title_key: str, text_key: str, **kwargs) -> None:
        """Show information dialog with translated messages.

        Args:
            title_key: Translation key for dialog title
            text_key: Translation key for dialog text
            **kwargs: Optional format arguments for text translation
        """
        msg_title = self.translation_manager.get_message(title_key)
        msg_text = self.translation_manager.get_message(text_key, **kwargs)
        QMessageBox.information(self, msg_title, msg_text)

    def _show_warning(self, title_key: str, text_key: str, **kwargs) -> None:
        """Show warning dialog with translated messages.

        Args:
            title_key: Translation key for dialog title
            text_key: Translation key for dialog text
            **kwargs: Optional format arguments for text translation
        """
        msg_title = self.translation_manager.get_message(title_key)
        msg_text = self.translation_manager.get_message(text_key, **kwargs)
        QMessageBox.warning(self, msg_title, msg_text)

    def _show_error(self, title_key: str, text_key: str, **kwargs) -> None:
        """Show error dialog with translated messages.

        Args:
            title_key: Translation key for dialog title
            text_key: Translation key for dialog text
            **kwargs: Optional format arguments for text translation
        """
        msg_title = self.translation_manager.get_message(title_key)
        msg_text = self.translation_manager.get_message(text_key, **kwargs)
        QMessageBox.critical(self, msg_title, msg_text)

    def _show_question(self, title_key: str, text_key: str, **kwargs) -> bool:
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
        reply = QMessageBox.warning(self, msg_title, msg_text, QMessageBox.Yes | QMessageBox.No)
        return reply == QMessageBox.Yes

    def _show_info_with_message(self, title: str, message: str) -> None:
        """Show information dialog with pre-translated title and message.

        Args:
            title: Pre-translated title string
            message: Pre-translated message string
        """
        QMessageBox.information(self, title, message)

    def _show_warning_with_message(self, title: str, message: str) -> None:
        """Show warning dialog with pre-translated title and message.

        Args:
            title: Pre-translated title string
            message: Pre-translated message string
        """
        QMessageBox.warning(self, title, message)

    def _show_error_with_message(self, title: str, message: str) -> None:
        """Show error dialog with pre-translated title and message.

        Args:
            title: Pre-translated title string
            message: Pre-translated message string
        """
        QMessageBox.critical(self, title, message)

    def _on_topic_category_changed(self):
        """Handle topic category selection change and filter subtopics.

        When the user interactively changes topic, reset subtopic to empty (default_subtopic=None)
        rather than preserving the previous subtopic from a different topic category.
        """
        topic_code = self.topic_category.currentData()
        if topic_code:
            # Pass None to reset subtopic when changing topics interactively
            # (This is different from XML loading, which passes the actual subtopic from the file)
            self._populate_subtopic_for_topic(topic_code, default_subtopic=None)

    def _scroll_tab(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        scroll.setWidget(page)
        return scroll, page

    def _add_multilingual_fields(self, layout, label, multiline=False):
        fields = {}
        group = QGroupBox(label)
        group_layout = QVBoxLayout(group)

        # Get current language from translation manager
        current_language = "DE"  # Default
        if self.translation_manager:
            current_language = self.translation_manager.get_language()

        # Reorder languages: put current language first, then others
        languages_ordered = [current_language]
        for lang in LANGUAGES:
            if lang != current_language:
                languages_ordered.append(lang)

        # Grid for multilingual fields
        grid = QGridLayout()
        grid_widgets = []  # Track widgets for toggle

        for row, language in enumerate(languages_ordered):
            lang_label = QLabel(self._get_language_name(language))
            if multiline:
                field = QPlainTextEdit()
                field.setMaximumHeight(75)
            else:
                field = QLineEdit()

            grid.addWidget(lang_label, row, 0)
            grid.addWidget(field, row, 1)
            fields[language] = field

            # Collect widgets for non-first language rows, hide others initially
            if language != languages_ordered[0]:
                grid_widgets.append((lang_label, field))

        # Add grid to group
        group_layout.addLayout(grid)

        # Toggle button placed below the text fields
        toggle_button = QPushButton(self._t("otherLanguages", "Other languages"))
        toggle_button.setMaximumWidth(150)
        toggle_button.setCheckable(True)
        toggle_button.setChecked(False)  # Collapsed by default
        toggle_layout = QHBoxLayout()
        toggle_layout.addStretch()
        toggle_layout.addWidget(toggle_button)
        group_layout.addLayout(toggle_layout)

        # Create container widget for togglable content
        def toggle_languages(checked):
            button_text = self._t("otherLanguages", "Other languages")
            icon = "-" if checked else "+"
            toggle_button.setText(f"{icon} {button_text}")
            for label_widget, field_widget in grid_widgets:
                label_widget.setVisible(checked)
                field_widget.setVisible(checked)

        toggle_button.clicked.connect(toggle_languages)

        # Initially hide non-first languages
        toggle_languages(False)

        layout.addWidget(group)
        return fields

    def _build_identification_tab(self):
        scroll, page = self._scroll_tab()
        layout = QVBoxLayout(page)

        # Get translated labels from TranslationManager
        title_label = self.translation_manager.translate_ui("formLabels", "title", "Title (DE/FR/IT/EN/RM)")
        alternate_title_label = self.translation_manager.translate_ui("formLabels", "alternateTitle", "Alternate title")
        abstract_label = self.translation_manager.translate_ui("formLabels", "abstract", "Abstract")

        self.title_fields = self._add_multilingual_fields(layout, title_label)
        self.alternate_title_fields = self._add_multilingual_fields(layout, alternate_title_label)
        self.abstract_fields = self._add_multilingual_fields(layout, abstract_label, multiline=True)

        form = QFormLayout()
        self.resource_creation_date = QDateTimeEdit()
        self.resource_creation_date.setCalendarPopup(True)
        self.resource_creation_date.setDisplayFormat("yyyy-MM-dd")
        self.resource_creation_date.setDateTime(QDateTime.currentDateTime())

        self.resource_revision_date = QDateTimeEdit()
        self.resource_revision_date.setCalendarPopup(True)
        self.resource_revision_date.setDisplayFormat("yyyy-MM-dd")
        self.resource_revision_date.setDateTime(QDateTime.currentDateTime())

        self.default_resource_locale = QComboBox()
        self.default_resource_locale.addItems(("DE", "FR", "IT", "EN"))
        # Pre-select current QGIS language, fallback to 'DE' if not found
        current_lang = self.translation_manager.get_current_language_code(target_format="qgis")
        index = self.default_resource_locale.findText(current_lang)
        if index >= 0:
            self.default_resource_locale.setCurrentIndex(index)
        else:
            # Fallback to 'DE' if current language not available
            index = self.default_resource_locale.findText("DE")
            if index >= 0:
                self.default_resource_locale.setCurrentIndex(index)

        self.topic_category = QComboBox()
        self._populate_combobox_with_translations(self.topic_category, "topicCategories", TOPIC_CATEGORIES_CODES)
        self.subtopic_category = QComboBox()
        self._populate_combobox_with_translations(
            self.subtopic_category, "subtopicCategories", SUBTOPIC_CATEGORIES_CODES
        )

        # Connect topic category change to update subtopic options and initialize subtopics
        self.topic_category.currentIndexChanged.connect(self._on_topic_category_changed)
        # Initialize subtopic options based on first selected topic
        if self.topic_category.count() > 0:
            topic_code = self.topic_category.itemData(0)
            if topic_code:
                self._populate_subtopic_for_topic(topic_code)

        form.addRow(self._t("resourceCreationDate", "Date of creation"), self.resource_creation_date)
        form.addRow(self._t("resourceRevisionDate", "Date of update"), self.resource_revision_date)
        form.addRow(self._t("resourceLocale", "Resource locale"), self.default_resource_locale)
        form.addRow(self._t("topicCategory", "Topic category"), self.topic_category)
        form.addRow(self._t("subtopicCategory", "Sub topic category"), self.subtopic_category)
        layout.addLayout(form)

        # Keywords management section
        keywords_group = QGroupBox(self._t("keywordsFromThesaurus", "Keywords from Thesaurus"))
        keywords_layout = QVBoxLayout(keywords_group)

        # GeoNetwork search widget with live API suggestions
        self.geocat_search = KeywordsSearchWidget(translation_manager=self.translation_manager)
        self.geocat_search.keyword_selected.connect(self._on_keyword_selected_from_search)
        keywords_layout.addWidget(self.geocat_search)

        # Selected keywords table (shows multilingues)
        self.keywords_table = QTableWidget(0, 7)
        self.keywords_table.setHorizontalHeaderLabels(["keyword", "DE", "FR", "IT", "EN", "RM", "Thesaurus"])
        keywords_layout.addWidget(QLabel(self._t("selectedKeywords", "Selected Keywords:")))
        keywords_layout.addWidget(self.keywords_table)

        # Remove button
        remove_button_layout = QHBoxLayout()
        remove_button = QPushButton(self._t("removeSelected", "Remove Selected"))
        remove_button.clicked.connect(self._remove_selected_keyword_row)
        remove_button_layout.addStretch()
        remove_button_layout.addWidget(remove_button)
        keywords_layout.addLayout(remove_button_layout)

        layout.addWidget(keywords_group)
        layout.addStretch()
        self.tabs.addTab(scroll, self._t("tabIdentification", "Identification"))

        # Store keyword data for later export
        self.selected_keywords = []

    def _on_keyword_selected_from_search(self, concept_name, labels_dict, thesaurus_key, uri=""):
        """Handle keyword selected from thesaurus search widget.

        Args:
            concept_name: Name of the concept
            labels_dict: Dictionary of labels by language
            thesaurus_key: Thesaurus identifier (e.g., 'local.theme.geocat.ch')
            uri: URI of the concept (for linking to thesaurus entries)
        """
        # Add row to table
        row = self.keywords_table.rowCount()
        self.keywords_table.insertRow(row)

        # First column: keyword (concept name)
        cell = QTableWidgetItem(concept_name)
        self.keywords_table.setItem(row, 0, cell)

        # Create cells with multilingual labels (columns 1-5: DE, FR, IT, EN, RM)
        for col, lang in enumerate(["DE", "FR", "IT", "EN", "RM"], start=1):
            label = labels_dict.get(lang.lower()) or labels_dict.get(lang) or ""
            cell = QTableWidgetItem(label)
            self.keywords_table.setItem(row, col, cell)

        # Add thesaurus key in last column (column 6)
        cell = QTableWidgetItem(thesaurus_key)
        self.keywords_table.setItem(row, 6, cell)

        # Store keyword data for export
        self.selected_keywords.append(
            {
                "concept": concept_name,
                "labels": labels_dict,
                "thesaurus_key": thesaurus_key,
                "uri": uri,
                "type": "theme",  # Keywords are always of type 'theme'
            }
        )

    def _remove_selected_keyword_row(self):
        """Remove selected row from keywords table."""
        row = self.keywords_table.currentRow()
        if row >= 0:
            self.keywords_table.removeRow(row)
            if row < len(self.selected_keywords):
                del self.selected_keywords[row]

    # ===== RESOURCE POC SEARCH =====
    def _on_resource_poc_search_changed(self, text):
        """Live search for resource POC contacts."""
        if len(text) >= 2:
            self._search_contacts_api(text, self.resource_poc_results, self.resource_poc_info)

    def _on_resource_poc_selected(self, item):
        """Handle resource POC contact selection."""
        data_str = item.data(Qt.UserRole)
        if data_str:
            data = json.loads(data_str)
            uuid = data.get("uuid", "")
            # Name field should contain the contact person, not the organization
            self.resource_poc_name.setText(data.get("contact_person", "") or data.get("name", ""))
            self.resource_poc_email.setText(data.get("email", ""))
            self.resource_poc_org.setText(data.get("org", ""))
            # Store multilingual translations
            self.resource_poc_multilingual = json.loads(data.get("multilingual", "{}"))
            self.resource_poc_multilingual_org = json.loads(data.get("multilingual_org", "{}"))
            self.resource_poc_contact_person = data.get("contact_person", "")

            # Fetch and store the complete XML from GeoNetwork (like for extents)
            if uuid:
                try:
                    subtemplate_mgr = SubtemplatesService()
                    xml_text = subtemplate_mgr.get_subtemplate_xml(uuid)

                    if xml_text:
                        # Store complete XML for later export
                        self.resource_poc_subtemplate_uuid = uuid
                        self.resource_poc_subtemplate_xml = xml_text
                        print(f"[Resource POC] XML fetched successfully ({len(xml_text)} chars)")
                        print(f"[Resource POC] UUID: {uuid}")
                    else:
                        print(f"[Resource POC] Warning: could not fetch XML for UUID {uuid}")
                        self.resource_poc_subtemplate_uuid = None
                        self.resource_poc_subtemplate_xml = None
                except Exception as e:
                    print(f"[Resource POC] Error fetching XML: {e}")
                    self.resource_poc_subtemplate_uuid = None
                    self.resource_poc_subtemplate_xml = None

            self.resource_poc_results.clear()
            self.resource_poc_search.clear()

    # ===== DATA OWNER SEARCH =====
    def _on_resource_owner_search_changed(self, text):
        """Live search for data owner contacts."""
        if len(text) >= 2:
            self._search_contacts_api(text, self.resource_owner_results, self.resource_owner_info)

    def _on_resource_owner_selected(self, item):
        """Handle data owner contact selection."""
        data_str = item.data(Qt.UserRole)
        if data_str:
            data = json.loads(data_str)
            uuid = data.get("uuid", "")
            # Name field should contain the contact person, not the organization
            self.resource_owner_name.setText(data.get("contact_person", "") or data.get("name", ""))
            self.resource_owner_email.setText(data.get("email", ""))
            self.resource_owner_org.setText(data.get("org", ""))
            # Store multilingual translations
            self.resource_owner_multilingual = json.loads(data.get("multilingual", "{}"))
            self.resource_owner_multilingual_org = json.loads(data.get("multilingual_org", "{}"))
            self.resource_owner_contact_person = data.get("contact_person", "")

            # Fetch and store the complete XML from GeoNetwork (like for extents)
            if uuid:
                try:
                    subtemplate_mgr = SubtemplatesService()
                    xml_text = subtemplate_mgr.get_subtemplate_xml(uuid)

                    if xml_text:
                        # Store complete XML for later export
                        self.resource_owner_subtemplate_uuid = uuid
                        self.resource_owner_subtemplate_xml = xml_text
                        print(f"[Resource Owner] XML fetched successfully ({len(xml_text)} chars)")
                        print(f"[Resource Owner] UUID: {uuid}")
                    else:
                        print(f"[Resource Owner] Warning: could not fetch XML for UUID {uuid}")
                        self.resource_owner_subtemplate_uuid = None
                        self.resource_owner_subtemplate_xml = None
                except Exception as e:
                    print(f"[Resource Owner] Error fetching XML: {e}")
                    self.resource_owner_subtemplate_uuid = None
                    self.resource_owner_subtemplate_xml = None

            self.resource_owner_results.clear()
            self.resource_owner_search.clear()

    # ===== METADATA CONTACT SEARCH =====
    def _on_metadata_contact_search_changed(self, text):
        """Live search for metadata contact."""
        if len(text) >= 2:
            self._search_contacts_api(text, self.metadata_contact_results, self.metadata_contact_info)

    def _on_metadata_contact_selected(self, item):
        """Handle metadata contact selection."""
        data_str = item.data(Qt.UserRole)
        if data_str:
            data = json.loads(data_str)
            uuid = data.get("uuid", "")

            # Name field should contain the contact person, not the organization
            self.metadata_contact_name.setText(data.get("contact_person", "") or data.get("name", ""))
            self.metadata_contact_email.setText(data.get("email", ""))
            self.metadata_contact_org.setText(data.get("org", ""))
            # Store multilingual translations
            self.metadata_contact_multilingual = json.loads(data.get("multilingual", "{}"))
            self.metadata_contact_multilingual_org = json.loads(data.get("multilingual_org", "{}"))
            self.metadata_contact_contact_person = data.get("contact_person", "")

            # Fetch and store the complete XML from GeoNetwork (like for extents)
            if uuid:
                try:
                    subtemplate_mgr = SubtemplatesService()
                    xml_text = subtemplate_mgr.get_subtemplate_xml(uuid)

                    if xml_text:
                        # Store complete XML for later export
                        self.metadata_contact_subtemplate_uuid = uuid
                        self.metadata_contact_subtemplate_xml = xml_text
                        print(f"[Metadata Contact] XML fetched successfully ({len(xml_text)} chars)")
                        print(f"[Metadata Contact] UUID: {uuid}")
                    else:
                        print(f"[Metadata Contact] Warning: could not fetch XML for UUID {uuid}")
                        self.metadata_contact_subtemplate_uuid = None
                        self.metadata_contact_subtemplate_xml = None
                except Exception as e:
                    print(f"[Metadata Contact] Error fetching XML: {e}")
                    self.metadata_contact_subtemplate_uuid = None
                    self.metadata_contact_subtemplate_xml = None

            self.metadata_contact_results.clear()
            self.metadata_contact_search.clear()

    def _search_contacts_api(self, search_term, results_widget, info_label):
        """Search for contacts via Elasticsearch API and populate results widget."""
        try:
            import requests
        except ImportError:
            info_label.setText("⚠ requests library not available - offline mode")
            results_widget.clear()
            return

        results_widget.clear()
        info_label.setText("Searching...")

        # Build Elasticsearch query
        query_body = {
            "query": {
                "bool": {
                    "must": [
                        {"query_string": {"query": f"*{search_term}*", "fields": ["resourceTitleObject.*", "any"]}}
                    ],
                    "filter": [{"term": {"isTemplate": "s"}}, {"term": {"root": "cit:CI_Responsibility"}}],
                }
            },
            "size": 20,
        }

        try:
            url = "https://www.geocat.ch/geonetwork/srv/api/search/records/_search"
            print(f"[Contact API] Posting to: {url}")
            print(f"[Contact API] Search term: {search_term}")
            print(f"[Contact API] Query body: {query_body}")

            response = requests.post(
                url,
                json=query_body,
                timeout=5,
                headers={"Content-Type": "application/json", "Accept": "application/json", "X-XSRF-TOKEN": "null"},
            )
            print(f"[Contact API] Response status: {response.status_code}")
            response.raise_for_status()
            data = response.json()

            # Extract hits
            hits = data.get("hits", {}).get("hits", [])

            if not hits:
                info_label.setText("No matches found")
                return

            # Process hits
            for hit in hits:
                source = hit.get("_source", {})

                # Extract multilingual organization names and contact person from resourceTitleObject
                multilingual_org, contact_person = self._extract_resourceTitleObject(
                    source.get("resourceTitleObject", {})
                )
                org_name = (
                    multilingual_org.get("de") or multilingual_org.get("fr") or list(multilingual_org.values())[0]
                    if multilingual_org
                    else "Unknown"
                )

                # Extract email and UUID
                email = source.get("email", "") or ""
                uuid = hit.get("_id", "")

                # Create display item
                # Show: "Organization Name - Contact Person (email)" if person exists
                display_text = f"{org_name}"
                if contact_person:
                    display_text += f" - {contact_person}"
                if email:
                    display_text += f" ({email})"

                item = QListWidgetItem(display_text)
                # Store data in item (with multilingual organization names, contact person, and UUID)
                item.setData(
                    Qt.UserRole,
                    json.dumps(
                        {
                            "uuid": uuid,  # Include UUID for fetching full XML
                            "name": org_name,
                            "contact_person": contact_person or "",  # Store contact person separately
                            "email": email,
                            "org": org_name,
                            "multilingual": json.dumps(multilingual_org),
                            "multilingual_org": json.dumps(multilingual_org),
                        }
                    ),
                )
                results_widget.addItem(item)

            # Update info
            info_label.setText(f"{len(hits)} result(s)")

        except requests.exceptions.ConnectionError:
            info_label.setText("⚠ No internet connection")
            results_widget.clear()
        except requests.exceptions.Timeout:
            info_label.setText("⚠ Request timeout")
            results_widget.clear()
        except requests.exceptions.HTTPError as e:
            # Capture full error including status code
            error_msg = f"HTTP {e.response.status_code}"
            info_label.setText(f"⚠ {error_msg}")
            results_widget.clear()
            print(f"Contact API HTTP error: {e}")
        except Exception as e:
            # Show full error message
            error_msg = str(e)
            info_label.setText(f"⚠ Error: {error_msg}")
            results_widget.clear()
            print(f"Contact API error: {e}")

    def _extract_resourceTitleObject(self, resource_obj):
        """Extract multilingual organization and contact person names from resourceTitleObject.

        Format: "Organization Name (Contact Person)" or just "Organization Name"
        Returns tuple: (multilingual_org_dict, contact_person_name_or_none)
        """
        multilingual_org = {}
        contact_person = None

        # Map lang keys to 2-letter codes
        lang_map = {
            "langfre": "fr",
            "langger": "de",
            "langita": "it",
            "langeng": "en",
            "langroh": "rm",
            "fre": "fr",
            "ger": "de",
            "ita": "it",
            "eng": "en",
            "roh": "rm",
        }

        for key, lang_code in lang_map.items():
            if key in resource_obj and resource_obj[key]:
                value = resource_obj[key]
                if isinstance(value, list):
                    value = value[0] if value else ""
                # Remove " - Subtemplate" suffix if present
                if isinstance(value, str):
                    value = value.replace(" - Subtemplate", "").strip()

                # Extract contact person (in parentheses) - use English version if available
                if lang_code == "en" and "(" in value and ")" in value:
                    # Extract from first occurrence (all languages should have same person)
                    try:
                        contact_person = value.split("(")[1].split(")")[0].strip()
                    except (IndexError, AttributeError):
                        pass

                # Extract organization part (before parenthesis if present)
                # Format: "Organization Name (Contact Person)" → "Organization Name"
                if "(" in value:
                    value = value.split("(")[0].strip()
                if value:
                    multilingual_org[lang_code] = value

        return multilingual_org, contact_person

    def _on_extent_selected(self, uuid: str, metadata: dict):
        """Handle extent subtemplate selection from search results.

        Auto-populates extent description and coordinates from selected subtemplate.

        Args:
            uuid: UUID of the selected extent subtemplate
            metadata: Metadata dict containing title, changeDate, source, etc.
        """
        try:
            # Create subtemplate manager to fetch full XML
            subtemplate_mgr = SubtemplatesService()

            print(f"[Extent Selection] UUID: {uuid}")

            # Fetch full XML from GeoNetwork
            xml_text = subtemplate_mgr.get_subtemplate_xml(uuid)

            if xml_text:
                # Parse XML to extract multilingual title and coordinates
                root = ET.fromstring(xml_text.encode("utf-8"))
                extent_title = self._extract_multilingual_extent_title(root)
                if not extent_title:
                    extent_title = metadata.get("title", "Untitled")

                # Store for later export
                self.extent_subtemplate_uuid = uuid
                self.extent_subtemplate_xml = xml_text
                self.extent_title = extent_title
                self.extent_change_date = metadata.get("changeDate", "")

                # Update description field with the extent title
                self.extent_description.setText(extent_title)

                # Extract and auto-fill coordinates
                coords = self._extract_extent_coordinates(root)
                if coords:
                    self.west.setValue(coords["west"])
                    self.east.setValue(coords["east"])
                    self.south.setValue(coords["south"])
                    self.north.setValue(coords["north"])
                    print(f"[Extent Selection] Coordinates auto-filled: W={coords['west']}, E={coords['east']}, " 
                          f"S={coords['south']}, N={coords['north']}")

                # Update compact info display
                info_text = f"<b>Extent:</b> {self.extent_title}"
                if self.extent_change_date:
                    info_text += f"<br><b>Modified:</b> {self.extent_change_date}"
                # Only update if changed
                if self.extent_info_label.text() != info_text:
                    self.extent_info_label.setText(info_text)

                # Hide search widget after selection
                self.extent_search_widget.setVisible(True)

                print(f"[Extent Selection] XML fetched successfully ({len(xml_text)} chars)")
            else:
                self._show_warning("extentFetchFailedTitle", "extentFetchFailedMsg", uuid=uuid)

        except Exception as e:
            print(f"[Extent Selection] Error: {e}")
            self._show_error("extentSelectionErrorTitle", "extentSelectionErrorMsg", exc=str(e))

    def _build_status_tab(self):
        scroll, page = self._scroll_tab()
        layout = QVBoxLayout(page)

        # Regular form for editable fields
        form = QFormLayout()

        self.status = QComboBox()
        self._populate_combobox_with_translations(self.status, "progressCodes", PROGRESS_CODES)
        self.maintenance_frequency = QComboBox()
        self._populate_combobox_with_translations(
            self.maintenance_frequency, "maintenanceFrequencies", MAINTENANCE_FREQUENCIES_CODES
        )
        self.reference_system = QLineEdit("EPSG:2056")

        form.addRow(self._t("status", "Status"), self.status)
        form.addRow(self._t("maintenanceFrequency", "Maintenance and update frequency"), self.maintenance_frequency)
        form.addRow(self._t("referenceSystem", "Reference system"), self.reference_system)
        layout.addLayout(form)

        extent_group = QGroupBox(self._t("extent", "Extent"))
        extent_layout = QVBoxLayout(extent_group)

        # Description label
        desc_layout = QHBoxLayout()
        desc_label = QLabel(self._t("extentDescription", "Description"))
        self.extent_description = QLineEdit()
        desc_layout.addWidget(desc_label)
        desc_layout.addWidget(self.extent_description, 1)
        extent_layout.addLayout(desc_layout)

        # Extent search widget (always visible for search)
        self.extent_search_widget = ExtentsSearchWidget(translation_manager=self.translation_manager)
        self.extent_search_widget.extent_selected.connect(self._on_extent_selected)
        self.extent_search_widget.setVisible(True)
        extent_layout.addWidget(self.extent_search_widget)

        # Selected extent info (compact display)
        self.extent_info_label = QLabel("-")
        self.extent_info_label.setStyleSheet("color: gray; font-size: 10px;")
        self.extent_info_label.setWordWrap(True)
        self.extent_info_label.setTextInteractionFlags(
            self.extent_info_label.textInteractionFlags() | Qt.TextSelectableByMouse
        )
        extent_layout.addWidget(self.extent_info_label)

        # Coordinates (form layout)
        coord_layout = QFormLayout()
        self.west = QDoubleSpinBox()
        self.east = QDoubleSpinBox()
        self.south = QDoubleSpinBox()
        self.north = QDoubleSpinBox()
        for spin in (self.west, self.east, self.south, self.north):
            spin.setRange(-180.0, 180.0)
            spin.setDecimals(6)
        self.east.setRange(-180.0, 180.0)
        self.south.setRange(-90.0, 90.0)
        self.north.setRange(-90.0, 90.0)
        self.west.setValue(5.956088)
        self.east.setValue(10.492036)
        self.south.setValue(45.817970)
        self.north.setValue(47.808488)
        coord_layout.addRow(self._t("west", "West"), self.west)
        coord_layout.addRow(self._t("east", "East"), self.east)
        coord_layout.addRow(self._t("south", "South"), self.south)
        coord_layout.addRow(self._t("north", "North"), self.north)
        extent_layout.addLayout(coord_layout)

        # Store subtemplate UUIDs and XML for export
        self.extent_subtemplate_uuid = None
        self.extent_subtemplate_xml = None
        self.extent_title = "-"
        self.extent_change_date = "-"
        self.metadata_contact_subtemplate_uuid = None
        self.metadata_contact_subtemplate_xml = None
        self.resource_poc_subtemplate_uuid = None
        self.resource_poc_subtemplate_xml = None
        self.resource_owner_subtemplate_uuid = None
        self.resource_owner_subtemplate_xml = None

        layout.addWidget(extent_group)

        layout.addStretch()
        self.tabs.addTab(scroll, self._t("tabStatus", "Status and extents"))

    def _build_access_tab(self):
        """Build Access and Contact tab with simplified structure."""
        scroll, page = self._scroll_tab()
        layout = QVBoxLayout(page)

        # Initialize multilingual contact storage
        self.metadata_contact_multilingual = {}
        self.metadata_contact_multilingual_org = {}
        self.metadata_contact_contact_person = ""
        self.resource_poc_multilingual = {}
        self.resource_poc_multilingual_org = {}
        self.resource_poc_contact_person = ""
        self.resource_owner_multilingual = {}
        self.resource_owner_multilingual_org = {}
        self.resource_owner_contact_person = ""

        # ===== METADATA CONTACT (With search) =====
        metadata_group = QGroupBox(self._t("metadataContactLabel", "Metadata Contact"))
        metadata_layout = QVBoxLayout(metadata_group)

        # Metadata contact search bar (auto-search on text change)
        self.metadata_contact_search = QLineEdit()
        self.metadata_contact_search.setPlaceholderText(
            self._t("searchForContacts", "Search for contact (min 2 chars)...")
        )
        self.metadata_contact_search.textChanged.connect(self._on_metadata_contact_search_changed)
        metadata_layout.addWidget(self.metadata_contact_search)

        # Metadata contact results list
        self.metadata_contact_results = QListWidget()
        self.metadata_contact_results.itemClicked.connect(self._on_metadata_contact_selected)
        self.metadata_contact_results.setMaximumHeight(120)
        self.metadata_contact_info = QLabel(self._t("contactNoSearch", "No search"))
        metadata_layout.addWidget(QLabel(self._t("contactResults", "Results:")))
        metadata_layout.addWidget(self.metadata_contact_results)
        metadata_layout.addWidget(self.metadata_contact_info)

        # Metadata contact form (populated from search)
        metadata_form = QFormLayout()
        self.metadata_contact_name = QLineEdit()
        self.metadata_contact_email = QLineEdit()
        self.metadata_contact_org = QLineEdit()

        metadata_form.addRow(self._t("metadataContactName", "Name"), self.metadata_contact_name)
        metadata_form.addRow(self._t("metadataContactEmail", "Email"), self.metadata_contact_email)
        metadata_form.addRow(self._t("organizationLabel", "Organization"), self.metadata_contact_org)

        metadata_layout.addLayout(metadata_form)

        layout.addWidget(metadata_group)

        # ===== DATA CONTACT (Tabbed: POC + Owner) =====
        data_contact_group = QGroupBox(self._t("dataContact", "Data Contact"))
        data_contact_layout = QVBoxLayout(data_contact_group)

        # Create tabs for POC and Owner
        contact_tabs = QTabWidget()

        # POC TAB
        poc_widget = QWidget()
        poc_layout = QVBoxLayout(poc_widget)

        # POC search bar (auto-search on text change)
        self.resource_poc_search = QLineEdit()
        self.resource_poc_search.setPlaceholderText(self._t("searchForContacts", "Search for contact (min 2 chars)..."))
        self.resource_poc_search.textChanged.connect(self._on_resource_poc_search_changed)
        poc_layout.addWidget(self.resource_poc_search)

        # POC results list
        self.resource_poc_results = QListWidget()
        self.resource_poc_results.itemClicked.connect(self._on_resource_poc_selected)
        self.resource_poc_results.setMaximumHeight(120)
        poc_layout.addWidget(QLabel(self._t("contactResults", "Results:")))
        poc_layout.addWidget(self.resource_poc_results)

        # POC info label
        self.resource_poc_info = QLabel("")
        self.resource_poc_info.setStyleSheet("color: gray; font-size: 10px;")
        poc_layout.addWidget(self.resource_poc_info)

        # POC manual entry fields
        poc_form = QFormLayout()
        self.resource_poc_name = QLineEdit()
        self.resource_poc_email = QLineEdit()
        self.resource_poc_org = QLineEdit()
        poc_form.addRow(self._t("name", "Name"), self.resource_poc_name)
        poc_form.addRow(self._t("email", "Email"), self.resource_poc_email)
        poc_form.addRow(self._t("organizationLabel", "Organization"), self.resource_poc_org)
        poc_layout.addLayout(poc_form)

        contact_tabs.addTab(poc_widget, self._t("pointOfContact", "Point of Contact"))

        # OWNER TAB
        owner_widget = QWidget()
        owner_layout = QVBoxLayout(owner_widget)

        # Owner search bar (auto-search on text change)
        self.resource_owner_search = QLineEdit()
        self.resource_owner_search.setPlaceholderText(
            self._t("searchForContacts", "Search for contact (min 2 chars)...")
        )
        self.resource_owner_search.textChanged.connect(self._on_resource_owner_search_changed)
        owner_layout.addWidget(self.resource_owner_search)

        # Owner results list
        self.resource_owner_results = QListWidget()
        self.resource_owner_results.itemClicked.connect(self._on_resource_owner_selected)
        self.resource_owner_results.setMaximumHeight(120)
        owner_layout.addWidget(QLabel(self._t("contactResults", "Results:")))
        owner_layout.addWidget(self.resource_owner_results)

        # Owner info label
        self.resource_owner_info = QLabel("")
        self.resource_owner_info.setStyleSheet("color: gray; font-size: 10px;")
        owner_layout.addWidget(self.resource_owner_info)

        # Owner manual entry fields
        owner_form = QFormLayout()
        self.resource_owner_name = QLineEdit()
        self.resource_owner_email = QLineEdit()
        self.resource_owner_org = QLineEdit()
        owner_form.addRow(self._t("name", "Name"), self.resource_owner_name)
        owner_form.addRow(self._t("email", "Email"), self.resource_owner_email)
        owner_form.addRow(self._t("organizationLabel", "Organization"), self.resource_owner_org)
        owner_layout.addLayout(owner_form)

        contact_tabs.addTab(owner_widget, self._t("ownerOfResource", "Owner of the Resource"))

        data_contact_layout.addWidget(contact_tabs)
        layout.addWidget(data_contact_group)

        # ===== LEGAL CONSTRAINTS =====
        layout.addWidget(QLabel(self._t("legalConstraints", "Legal constraints / other constraints")))
        self.legal_constraint = QComboBox()
        for key, label in self.translation_manager.get_legal_terms_list():
            self.legal_constraint.addItem(label, key)
        layout.addWidget(self.legal_constraint)

        # ===== ONLINE RESOURCES =====
        online_group = QGroupBox(self._t("onlineResources", "Online resources"))
        online_layout = QVBoxLayout(online_group)
        self.online_table = QTableWidget(0, 11)
        self.online_table.setHorizontalHeaderLabels(
            [
                "URL",
                self.translation_manager.get_ui_string("protocol", "Protocol"),
                self.translation_manager.get_ui_string("nameDe", "Name DE"),
                self.translation_manager.get_ui_string("nameFr", "Name FR"),
                self.translation_manager.get_ui_string("nameIt", "Name IT"),
                self.translation_manager.get_ui_string("nameEn", "Name EN"),
                self.translation_manager.get_ui_string("descriptionDe", "Description DE"),
                self.translation_manager.get_ui_string("descriptionFr", "Description FR"),
                self.translation_manager.get_ui_string("descriptionIt", "Description IT"),
                self.translation_manager.get_ui_string("descriptionEn", "Description EN"),
                self._t("function", "Function"),
            ]
        )
        online_layout.addWidget(self.online_table)
        online_buttons = QHBoxLayout()
        add_row = QPushButton(self._t("addRow", "Add"))
        remove_row = QPushButton(self._t("removeRow", "Remove"))
        add_row.clicked.connect(self._add_online_row)
        remove_row.clicked.connect(
            lambda: (
                self.online_table.removeRow(self.online_table.currentRow())
                if self.online_table.currentRow() >= 0
                else None
            )
        )
        online_buttons.addWidget(add_row)
        online_buttons.addWidget(remove_row)
        online_buttons.addStretch()
        online_layout.addLayout(online_buttons)
        layout.addWidget(online_group)
        layout.addStretch()
        self.tabs.addTab(scroll, self._t("tabAccess", "Access and contact"))

        # Initialize with one empty row
        self._add_online_row()

    def _add_online_row(self):
        """Add a new row to the online resources table with protocol combo box."""
        row = self.online_table.rowCount()
        self.online_table.insertRow(row)
        # Columns 0, 2-5 (names), 6-9 (descriptions), 10 (function): QLineEdit
        for col in [0, 2, 3, 4, 5, 6, 7, 8, 9, 10]:
            item = QTableWidgetItem("")
            item.setFlags(item.flags() | Qt.ItemIsEditable)
            self.online_table.setItem(row, col, item)
        # Column 1: Protocol (QComboBox)
        combo = QComboBox()
        for code in PROTOCOL_CODES:
            label = self.translation_manager.translate("protocolTypes", code, code)
            combo.addItem(label, code)
        self.online_table.setCellWidget(row, 1, combo)

    def _add_associated_row(self):
        """Add a new row to the associated table with association type combo box."""
        row = self.associated_table.rowCount()
        self.associated_table.insertRow(row)
        # Columns 0-4: Title fields (QLineEdit)
        for col in range(5):
            item = QTableWidgetItem("")
            item.setFlags(item.flags() | Qt.ItemIsEditable)
            self.associated_table.setItem(row, col, item)
        # Column 5: Association type (QComboBox)
        combo = QComboBox()
        for code in ASSOCIATION_TYPES_CODES:
            label = self.translation_manager.translate("associationTypes", code, code)
            combo.addItem(label, code)
        self.associated_table.setCellWidget(row, 5, combo)

    def _build_associated_tab(self):
        scroll, page = self._scroll_tab()
        layout = QVBoxLayout(page)

        associated_group = QGroupBox(self._t("associatedResources", "Associated resources"))
        associated_layout = QVBoxLayout(associated_group)
        self.associated_table = QTableWidget(0, 6)
        self.associated_table.setHorizontalHeaderLabels(
            [
                self._t("titleDe", "Title DE"),
                self._t("titleFr", "Title FR"),
                self._t("titleIt", "Title IT"),
                self._t("titleEn", "Title EN"),
                self._t("titleRm", "Title RM"),
                self._t("associationType", "Association type"),
            ]
        )
        associated_layout.addWidget(self.associated_table)
        associated_buttons = QHBoxLayout()
        add_row = QPushButton(self._t("addRow", "Add"))
        remove_row = QPushButton(self._t("removeRow", "Remove"))
        add_row.clicked.connect(self._add_associated_row)
        remove_row.clicked.connect(
            lambda: (
                self.associated_table.removeRow(self.associated_table.currentRow())
                if self.associated_table.currentRow() >= 0
                else None
            )
        )
        associated_buttons.addWidget(add_row)
        associated_buttons.addWidget(remove_row)
        associated_buttons.addStretch()
        associated_layout.addLayout(associated_buttons)
        layout.addWidget(associated_group)

        # Initialize with one empty row
        self._add_associated_row()

        basic_group = QGroupBox(self._t("basicGeodata", "Basic geodata"))
        basic_layout = QFormLayout(basic_group)
        self.basic_geodata = QCheckBox(self.translation_manager.get_ui_string("basic_geodata_label"))
        self.basic_geodata_id = QLineEdit()
        self.basic_geodata_level = QComboBox()
        # Populate with translated level names, keeping codes as userData
        self._populate_combobox_with_translations(self.basic_geodata_level, "basicGeodataLevels", BASIC_GEODATA_LEVELS)
        basic_layout.addRow("", self.basic_geodata)
        basic_layout.addRow(self._t("basicGeodataId", "Basic geodata identifier"), self.basic_geodata_id)
        basic_layout.addRow(self._t("basicGeodataLevel", "Legal level"), self.basic_geodata_level)
        layout.addWidget(basic_group)
        layout.addStretch()
        self.tabs.addTab(scroll, self._t("basicGeodata", "Basic geodata"))

    def _text(self, parent, tag_prefix, tag_name, text, lang=None):
        element = ET.SubElement(parent, self.q(tag_prefix, tag_name))
        if text:
            element.text = text
        return element

    def _free_text(self, parent, tag_prefix, tag_name, fields, set_nil_when_empty=False):
        element = ET.SubElement(parent, self.q(tag_prefix, tag_name))
        element.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")

        values = {}
        for language, field in fields.items():
            if hasattr(field, "toPlainText"):
                value = field.toPlainText().strip()
            else:
                value = field.text().strip()
            if value:
                values[language] = value

        if not values:
            if set_nil_when_empty:
                element.set(self.q("gco", "nilReason"), "missing")
            return element

        default_value = values.get("DE") or next(iter(values.values()))
        char_string = ET.SubElement(element, self.q("gco", "CharacterString"))
        char_string.text = default_value
        free_text = ET.SubElement(element, self.q("lan", "PT_FreeText"))
        for language in LANGUAGES:
            value = values.get(language)
            if value:
                text_group = ET.SubElement(free_text, self.q("lan", "textGroup"))
                localised = ET.SubElement(
                    text_group, self.q("lan", "LocalisedCharacterString"), {"locale": "#" + language}
                )
                localised.text = value
        return element

    def _append_locale(self, parent, language, is_resource=False):
        prefix = "mri" if is_resource else "mdb"
        tag = "defaultLocale" if is_resource else "defaultLocale"
        if is_resource:
            return

    def _table_text(self, table, row, column):
        item = table.item(row, column)
        return item.text().strip() if item else ""

    def _table_combo_code(self, table, row, column):
        """Get the code (userData) from a QComboBox cell."""
        widget = table.cellWidget(row, column)
        if isinstance(widget, QComboBox):
            return widget.currentData() or ""
        return ""

    def _copy_element(self, elem):
        """Create a deep copy of an XML element, cleaning GML geometries.

        This function:
        1. Deep copies the element
        2. Removes invalid GML attributes that cause validation errors
        3. Generates missing required gml:id attributes for GML elements
        """
        copy = ET.fromstring(ET.tostring(elem))

        # Clean up GML elements
        gml_ns = "{http://www.opengis.net/gml/3.2}"
        counter = {}

        # Iterate through all elements to fix GML attributes
        for el in copy.iter():
            tag_local = el.tag.split("}")[-1] if "}" in el.tag else el.tag

            # For GML elements that need an id
            if tag_local in ("MultiSurface", "Polygon", "LineString", "Point", "MultiPoint", "MultiLineString"):
                # Add gml:id if missing
                gml_id_key = f"{gml_ns}id"
                if gml_id_key not in el.attrib:
                    # Use a readable format like _ms1, _p1, etc
                    prefix = {
                        "MultiSurface": "ms",
                        "Polygon": "p",
                        "LineString": "ls",
                        "Point": "pt",
                        "MultiPoint": "mpt",
                        "MultiLineString": "mls",
                    }
                    type_prefix = prefix.get(tag_local, "geo")
                    counter[type_prefix] = counter.get(type_prefix, 0) + 1
                    el.set(gml_id_key, f"_{type_prefix}{counter[type_prefix]}")

            # Remove invalid srsName from LinearRing (not allowed by schema)
            if tag_local == "LinearRing":
                # Try multiple possible srsName key formats
                srsName_keys = [
                    f"{gml_ns}srsName",  # Namespaced
                    "srsName",  # Unnamespaced
                ]
                for srsName_key in srsName_keys:
                    if srsName_key in el.attrib:
                        del el.attrib[srsName_key]

        return copy

    def _extract_multilingual_extent_title(self, ex_extent):
        """Extract title from extent description in current QGIS language.

        Extents have a description element with:
        - gco:CharacterString (default language)
        - lan:PT_FreeText with lan:textGroup entries for each locale

        Args:
            ex_extent: EX_Extent XML element

        Returns:
            str: Title in QGIS language, or default if not available
        """
        if ex_extent is None:
            return None

        # Get current QGIS language (map to ISO-639-1 two-letter code)
        qgis_lang = self.translation_manager.current_language.lower()[:2]  # 'de', 'fr', etc.
        lang_map = {"de": "DE", "fr": "FR", "it": "IT", "en": "EN", "rm": "RM"}
        qgis_locale = lang_map.get(qgis_lang, "EN")  # Default to EN

        # Find description element
        desc_elem = ex_extent.find(".//{" + NAMESPACES["gex"] + "}description")
        if desc_elem is None:
            return None

        # Try to get multilingual text
        pt_freetext = desc_elem.find(".//{" + NAMESPACES["lan"] + "}PT_FreeText")
        if pt_freetext is not None:
            # Look for text in QGIS language
            for text_group in pt_freetext.findall(".//{" + NAMESPACES["lan"] + "}textGroup"):
                locale_string = text_group.find(".//{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                if locale_string is not None:
                    locale = locale_string.get("locale", "")
                    # Match locale like "#DE", "#FR", etc.
                    if locale.endswith(qgis_locale):
                        return locale_string.text

        # Fallback to default CharacterString
        char_string = desc_elem.find(".//{" + NAMESPACES["gco"] + "}CharacterString")
        if char_string is not None and char_string.text:
            return char_string.text

        return None

    def _extract_extent_coordinates(self, ex_extent):
        """Extract geographic bounding box coordinates from EX_Extent XML.

        Returns dict with keys: west, east, south, north (or None if not found).

        Args:
            ex_extent: EX_Extent XML element

        Returns:
            dict: {'west': float, 'east': float, 'south': float, 'north': float} or None
        """
        if ex_extent is None:
            return None

        try:
            # Find EX_GeographicBoundingBox element
            bbox_elem = ex_extent.find(".//{" + NAMESPACES["gex"] + "}EX_GeographicBoundingBox")
            if bbox_elem is None:
                return None

            coords = {}
            coord_map = {
                "westBoundLongitude": "west",
                "eastBoundLongitude": "east",
                "southBoundLatitude": "south",
                "northBoundLatitude": "north",
            }

            # Extract each coordinate
            for xml_name, key in coord_map.items():
                coord_elem = bbox_elem.find(".//{" + NAMESPACES["gex"] + "}" + xml_name)
                if coord_elem is not None:
                    decimal_elem = coord_elem.find(".//{" + NAMESPACES["gco"] + "}Decimal")
                    if decimal_elem is not None and decimal_elem.text:
                        try:
                            coords[key] = float(decimal_elem.text)
                        except ValueError:
                            continue

            # Only return if we have all 4 coordinates
            if len(coords) == 4:
                return coords

            return None

        except Exception as e:
            print(f"Error extracting extent coordinates: {e}")
            return None

    def _clean_subtemplate_attributes(self, elem):
        """Remove subtemplate metadata attributes before export.

        These attributes (_subtemplate_uuid, _subtemplate_title, _subtemplate_changeDate) are
        internal metadata used to preserve subtemplate selection state during editing. They must
        be removed before final XML export because they are not valid according to the XSD schema.

        Args:
            elem: Root XML element (or any element in the tree)

        Returns:
            Modified element with subtemplate attributes removed (recursive)
        """
        subtemplate_attrs = ["_subtemplate_uuid", "_subtemplate_title", "_subtemplate_changeDate"]

        # Remove these attributes from all elements in the tree
        for el in elem.iter():
            for attr in subtemplate_attrs:
                if attr in el.attrib:
                    del el.attrib[attr]

        return elem

    def _extract_ci_responsibility_from_subtemplate(self, subtemplate_xml):
        """Extract CI_Responsibility element from subtemplate XML.

        Returns the CI_Responsibility element, or None if not found.
        Handles both cases: when root is CI_Responsibility or when it's nested.
        """
        try:
            subtemplate_root = ET.fromstring(subtemplate_xml.encode("utf-8"))

            # Check if root itself is CI_Responsibility (most common case)
            if "CI_Responsibility" in subtemplate_root.tag:
                return subtemplate_root

            # Otherwise search for it
            ci_resp_elem = subtemplate_root.find(".//{http://www.opengis.net/ont/gml}CI_Responsibility")
            if ci_resp_elem is None:
                # Try without namespace
                ci_resp_elem = subtemplate_root.find(".//CI_Responsibility")

            return ci_resp_elem
        except Exception as e:
            print(f"[Extract CI_Responsibility] Error: {e}")
            return None

    def _set_responsibility_role(self, ci_resp_elem, role: str) -> None:
        """Set the role in a CI_Responsibility element.

        Args:
            ci_resp_elem: XML element containing CI_Responsibility
            role: Role to set (e.g., 'pointOfContact', 'owner')
        """
        try:
            role_elem = ci_resp_elem.find("./{" + NAMESPACES["cit"] + "}role/{" + NAMESPACES["cit"] + "}CI_RoleCode")
            if role_elem is not None:
                role_elem.set("codeListValue", role)
                role_elem.text = role
                print(f"[Set Responsibility Role] Set role to '{role}'")
            else:
                print(f"[Set Responsibility Role] Warning: Could not find CI_RoleCode element")
        except Exception as e:
            print(f"[Set Responsibility Role] Error: {e}")

    def _append_ci_responsibility(self, parent, tag_name, name, email, role, uuidref=None, multilingual_names=None):
        """Append CI_Responsibility element with optional multilingual name support.

        Args:
            parent: Parent XML element
            tag_name: Element tag name (mdb:contact or mri:pointOfContact)
            name: Primary contact name
            email: Contact email
            role: Contact role (pointOfContact, owner, etc.)
            uuidref: Optional reference UUID
            multilingual_names: Optional dict of language->name mappings
        """
        responsibility = ET.SubElement(
            parent, self.q("mdb", "contact") if tag_name == "mdb:contact" else self.q("mri", "pointOfContact")
        )
        if uuidref:
            responsibility.set(self.q("xlink", "show"), "embed")
            responsibility.set(self.q("xlink", "href"), uuidref)
        ci = ET.SubElement(responsibility, self.q("cit", "CI_Responsibility"))
        role_element = ET.SubElement(ci, self.q("cit", "role"))
        role_code = ET.SubElement(role_element, self.q("cit", "CI_RoleCode"))
        role_code.set(
            "codeList", "https://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_RoleCode"
        )
        role_code.set("codeListValue", role)
        role_code.text = role

        party = ET.SubElement(ci, self.q("cit", "party"))
        organisation = ET.SubElement(
            party, self.q("che", "CHE_CI_Organisation"), {self.q("gco", "isoType"): "cit:CI_Organisation"}
        )

        if name or multilingual_names:
            name_element = ET.SubElement(organisation, self.q("cit", "name"))

            # Use multilingual data if available, otherwise use simple text
            if multilingual_names and len(multilingual_names) > 0:
                name_element.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")

                # Set default value
                default_value = (
                    multilingual_names.get("de") or multilingual_names.get("fr") or list(multilingual_names.values())[0]
                    if multilingual_names
                    else name
                )
                ET.SubElement(name_element, self.q("gco", "CharacterString")).text = default_value

                # Add multilingual free text
                free_text = ET.SubElement(name_element, self.q("lan", "PT_FreeText"))
                # Map lowercase language codes to uppercase LANGUAGES format
                lang_to_uppercase = {"de": "DE", "fr": "FR", "it": "IT", "en": "EN", "rm": "RM"}

                for lang, uppercase_lang in lang_to_uppercase.items():
                    if lang in multilingual_names and multilingual_names[lang]:
                        locale_string = ET.SubElement(free_text, self.q("lan", "LocalisedCharacterString"))
                        locale_string.set("locale", f"#{uppercase_lang}")
                        locale_string.text = multilingual_names[lang]
            else:
                # Simple text without multilingual
                ET.SubElement(name_element, self.q("gco", "CharacterString")).text = name

        if email:
            contact_info = ET.SubElement(organisation, self.q("cit", "contactInfo"))
            ci_contact = ET.SubElement(contact_info, self.q("cit", "CI_Contact"))
            address = ET.SubElement(ci_contact, self.q("cit", "address"))
            ci_address = ET.SubElement(address, self.q("cit", "CI_Address"))
            electronic_mail = ET.SubElement(ci_address, self.q("cit", "electronicMailAddress"))
            ET.SubElement(electronic_mail, self.q("gco", "CharacterString")).text = email

        return responsibility

    def _append_manual_extent(self, extent_parent, ex_extent=False):
        """Append manual extent entry with coordinates.

        Args:
            extent_parent: Parent XML element for mri:extent
            ex_extent: If True, create gex:EX_Extent; otherwise use extent_parent directly
        """
        if ex_extent:
            ex_extent_elem = ET.SubElement(extent_parent, self.q("gex", "EX_Extent"))
        else:
            ex_extent_elem = extent_parent

        if self.extent_description.text().strip():
            extent_description = ET.SubElement(ex_extent_elem, self.q("gex", "description"))
            extent_description.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
            ET.SubElement(extent_description, self.q("gco", "CharacterString")).text = (
                self.extent_description.text().strip()
            )

        geographic = ET.SubElement(ex_extent_elem, self.q("gex", "geographicElement"))
        bbox = ET.SubElement(geographic, self.q("gex", "EX_GeographicBoundingBox"))

        for tag, value in (
            ("westBoundLongitude", self.west.value()),
            ("eastBoundLongitude", self.east.value()),
            ("southBoundLatitude", self.south.value()),
            ("northBoundLatitude", self.north.value()),
        ):
            wrapper = ET.SubElement(bbox, self.q("gex", tag))
            ET.SubElement(wrapper, self.q("gco", "Decimal")).text = format(value, ".6f")

    def validate(self):
        if not any(field.text().strip() for field in self.title_fields.values()):
            self._show_warning("requiredFieldTitle", "pleaseEnterTitle")
            return False
        if not any(field.toPlainText().strip() for field in self.abstract_fields.values()):
            self._show_warning("requiredFieldTitle", "pleaseEnterAbstract")
            return False
        if not self.resource_poc_name.text().strip():
            self._show_warning("requiredFieldTitle", "pleaseEnterContact")
            return False
        return True

    def build_xml(self):
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

        root = ET.Element(self.q("che", "CHE_MD_Metadata"), {self.q("gco", "isoType"): "mdb:MD_Metadata"})
        root.set(
            self.q("xsi", "schemaLocation"),
            "http://geocat.ch/che http://share-ech.ch/xmlns/eCH-0271/1.0.0/standards.iso.org/iso/19115/-3/eCH-0271-1-0-0.xsd",
        )

        identifier = ET.SubElement(root, self.q("mdb", "metadataIdentifier"))
        md_identifier = ET.SubElement(identifier, self.q("mcc", "MD_Identifier"))
        code = ET.SubElement(md_identifier, self.q("mcc", "code"))
        ET.SubElement(code, self.q("gco", "CharacterString")).text = self.metadata_uuid

        default_locale = ET.SubElement(root, self.q("mdb", "defaultLocale"))
        default_language = "DE"
        pt_locale = ET.SubElement(default_locale, self.q("lan", "PT_Locale"), {"id": default_language})
        language = ET.SubElement(pt_locale, self.q("lan", "language"))
        language_code = ET.SubElement(language, self.q("lan", "LanguageCode"))
        language_code.set("codeList", "http://www.loc.gov/standards/iso639-2/")
        language_code.set("codeListValue", "ger")
        character_encoding = ET.SubElement(pt_locale, self.q("lan", "characterEncoding"))
        encoding_code = ET.SubElement(character_encoding, self.q("lan", "MD_CharacterSetCode"))
        encoding_code.set(
            "codeList", "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_CharacterSetCode"
        )
        encoding_code.set("codeListValue", "utf8")

        scope = ET.SubElement(root, self.q("mdb", "metadataScope"))
        scope_value = ET.SubElement(scope, self.q("mdb", "MD_MetadataScope"))
        resource_scope = ET.SubElement(scope_value, self.q("mdb", "resourceScope"))
        ET.SubElement(
            resource_scope,
            self.q("mcc", "MD_ScopeCode"),
            {
                "codeList": "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_ScopeCode",
                "codeListValue": "dataset",
            },
        )

        # Add metadata contact - use full subtemplate XML if available
        if self.metadata_contact_subtemplate_uuid and self.metadata_contact_subtemplate_xml:
            # Use complete XML from GeoNetwork subtemplate
            try:
                ci_resp_elem = self._extract_ci_responsibility_from_subtemplate(self.metadata_contact_subtemplate_xml)

                if ci_resp_elem is not None:
                    # Wrap in contact element and add to root
                    contact_elem = ET.SubElement(root, self.q("mdb", "contact"))
                    contact_elem.append(self._copy_element(ci_resp_elem))
                    print(
                        f"[Metadata Contact Export] Using subtemplate XML (UUID: {self.metadata_contact_subtemplate_uuid})"
                    )
                else:
                    print(
                        f"[Metadata Contact Export] Warning: CI_Responsibility not found in subtemplate XML, falling back to form data"
                    )
                    # Fallback to form-based construction
                    if self.metadata_contact_name.text().strip() or self.metadata_contact_email.text().strip():
                        self._append_ci_responsibility(
                            root,
                            "mdb:contact",
                            self.metadata_contact_name.text().strip(),
                            self.metadata_contact_email.text().strip(),
                            "pointOfContact",
                            multilingual_names=self.metadata_contact_multilingual,
                        )
            except Exception as e:
                print(f"[Metadata Contact Export] Error: {e}")
                # Fallback to form-based construction
                if self.metadata_contact_name.text().strip() or self.metadata_contact_email.text().strip():
                    self._append_ci_responsibility(
                        root,
                        "mdb:contact",
                        self.metadata_contact_name.text().strip(),
                        self.metadata_contact_email.text().strip(),
                        "pointOfContact",
                        multilingual_names=self.metadata_contact_multilingual,
                    )
        elif self.metadata_contact_name.text().strip() or self.metadata_contact_email.text().strip():
            # Fallback: construct from form fields if no subtemplate XML
            self._append_ci_responsibility(
                root,
                "mdb:contact",
                self.metadata_contact_name.text().strip(),
                self.metadata_contact_email.text().strip(),
                "pointOfContact",
                multilingual_names=self.metadata_contact_multilingual,
            )

        def append_date_info(date_value, date_type):
            date_info = ET.SubElement(root, self.q("mdb", "dateInfo"))
            ci_date = ET.SubElement(date_info, self.q("cit", "CI_Date"))
            ci_date_value = ET.SubElement(ci_date, self.q("cit", "date"))
            ET.SubElement(ci_date_value, self.q("gco", "DateTime")).text = date_value
            ci_date_type = ET.SubElement(ci_date, self.q("cit", "dateType"))
            type_code = ET.SubElement(ci_date_type, self.q("cit", "CI_DateTypeCode"))
            type_code.set(
                "codeList", "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_DateTypeCode"
            )
            type_code.set("codeListValue", date_type)

        def qdatetime_to_iso_string(dt):
            """Convert QDateTime to ISO format string with Z suffix."""
            if dt.isValid():
                return dt.toString(Qt.ISODate) + "Z"
            else:
                return now

        # Update revision date to current time before export
        self.metadata_revision_date = QDateTime.currentDateTime()
        self._update_metadata_info_display()

        append_date_info(qdatetime_to_iso_string(self.metadata_creation_date), "creation")
        append_date_info(qdatetime_to_iso_string(self.metadata_revision_date), "revision")

        metadata_standard = ET.SubElement(root, self.q("mdb", "metadataStandard"))
        standard_citation = ET.SubElement(metadata_standard, self.q("cit", "CI_Citation"))
        standard_title = ET.SubElement(standard_citation, self.q("cit", "title"))
        standard_title.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
        ET.SubElement(standard_title, self.q("gco", "CharacterString")).text = "eCH-0271"
        # Add PT_FreeText with at least German translation
        free_text = ET.SubElement(standard_title, self.q("lan", "PT_FreeText"))
        text_group = ET.SubElement(free_text, self.q("lan", "textGroup"))
        localised = ET.SubElement(text_group, self.q("lan", "LocalisedCharacterString"), {"locale": "#DE"})
        localised.text = "eCH-0271"

        for language in ("FR", "IT", "EN"):
            locale = ET.SubElement(root, self.q("mdb", "otherLocale"))
            pt_locale = ET.SubElement(locale, self.q("lan", "PT_Locale"), {"id": language})
            language_element = ET.SubElement(pt_locale, self.q("lan", "language"))
            code_map = {"FR": "fre", "IT": "ita", "EN": "eng"}
            language_code = ET.SubElement(language_element, self.q("lan", "LanguageCode"))
            language_code.set("codeList", "http://www.loc.gov/standards/iso639-2/")
            language_code.set("codeListValue", code_map[language])
            encoding_element = ET.SubElement(pt_locale, self.q("lan", "characterEncoding"))
            encoding_code = ET.SubElement(encoding_element, self.q("lan", "MD_CharacterSetCode"))
            encoding_code.set(
                "codeList",
                "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_CharacterSetCode",
            )
            encoding_code.set("codeListValue", "utf8")

        # Add reference system info BEFORE identification info (correct XSD order)
        reference_info = ET.SubElement(root, self.q("mdb", "referenceSystemInfo"))
        reference_system = ET.SubElement(reference_info, self.q("mrs", "MD_ReferenceSystem"))
        identifier = ET.SubElement(reference_system, self.q("mrs", "referenceSystemIdentifier"))
        identifier_md = ET.SubElement(identifier, self.q("mcc", "MD_Identifier"))
        identifier_code = ET.SubElement(identifier_md, self.q("mcc", "code"))
        ET.SubElement(identifier_code, self.q("gco", "CharacterString")).text = (
            self.reference_system.text().strip() or "EPSG:2056"
        )

        identification_info = ET.SubElement(root, self.q("mdb", "identificationInfo"))
        identification = ET.SubElement(
            identification_info,
            self.q("che", "CHE_MD_DataIdentification"),
            {self.q("gco", "isoType"): "mri:MD_DataIdentification"},
        )

        citation = ET.SubElement(identification, self.q("mri", "citation"))
        ci_citation = ET.SubElement(citation, self.q("cit", "CI_Citation"))
        self._free_text(ci_citation, "cit", "title", self.title_fields)

        alternate_values = {}
        for language, field in self.alternate_title_fields.items():
            value = field.text().strip()
            if value:
                alternate_values[language] = value
        if alternate_values:
            temp = {}
            for language in LANGUAGES:
                temp[language] = QLineEdit(alternate_values.get(language, ""))
            self._free_text(ci_citation, "cit", "alternateTitle", temp)

        # Add creation date
        creation_date = ET.SubElement(ci_citation, self.q("cit", "date"))
        ci_creation_date = ET.SubElement(creation_date, self.q("cit", "CI_Date"))
        date_value = ET.SubElement(ci_creation_date, self.q("cit", "date"))
        ET.SubElement(date_value, self.q("gco", "Date")).text = self.resource_creation_date.date().toString(
            "yyyy-MM-dd"
        )
        date_type = ET.SubElement(ci_creation_date, self.q("cit", "dateType"))
        date_type_code = ET.SubElement(date_type, self.q("cit", "CI_DateTypeCode"))
        date_type_code.set(
            "codeList", "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_DateTypeCode"
        )
        date_type_code.set("codeListValue", "creation")

        # Add revision date
        revision_date = ET.SubElement(ci_citation, self.q("cit", "date"))
        ci_revision_date = ET.SubElement(revision_date, self.q("cit", "CI_Date"))
        date_value = ET.SubElement(ci_revision_date, self.q("cit", "date"))
        ET.SubElement(date_value, self.q("gco", "Date")).text = self.resource_revision_date.date().toString(
            "yyyy-MM-dd"
        )
        date_type = ET.SubElement(ci_revision_date, self.q("cit", "dateType"))
        date_type_code = ET.SubElement(date_type, self.q("cit", "CI_DateTypeCode"))
        date_type_code.set(
            "codeList", "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_DateTypeCode"
        )
        date_type_code.set("codeListValue", "revision")

        identifier_element = ET.SubElement(ci_citation, self.q("cit", "identifier"))
        md_identifier = ET.SubElement(identifier_element, self.q("mcc", "MD_Identifier"))
        identifier_code = ET.SubElement(md_identifier, self.q("mcc", "code"))
        # Only add CharacterString if we have an actual ID
        id_text = str(uuid.uuid4())  # Generate a unique ID for this citation
        ET.SubElement(identifier_code, self.q("gco", "CharacterString")).text = id_text

        self._free_text(identification, "mri", "abstract", self.abstract_fields, set_nil_when_empty=True)

        status = ET.SubElement(identification, self.q("mri", "status"))
        status_code = ET.SubElement(status, self.q("mcc", "MD_ProgressCode"))
        status_code.set(
            "codeList", "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_ProgressCode"
        )
        status_code.set("codeListValue", self.status.currentData() or self.status.currentText())

        # Add resource POC - use full subtemplate XML if available
        if self.resource_poc_subtemplate_uuid and self.resource_poc_subtemplate_xml:
            # Use complete XML from GeoNetwork subtemplate
            try:
                ci_resp_elem = self._extract_ci_responsibility_from_subtemplate(self.resource_poc_subtemplate_xml)

                if ci_resp_elem is not None:
                    # Wrap in pointOfContact element and add to identification
                    poc_elem = ET.SubElement(identification, self.q("mri", "pointOfContact"))
                    ci_resp_copy = self._copy_element(ci_resp_elem)
                    # Force the correct role for POC
                    self._set_responsibility_role(ci_resp_copy, "pointOfContact")
                    poc_elem.append(ci_resp_copy)
                    print(f"[Resource POC Export] Using subtemplate XML (UUID: {self.resource_poc_subtemplate_uuid})")
                else:
                    print(
                        f"[Resource POC Export] Warning: CI_Responsibility not found in subtemplate XML, falling back to form data"
                    )
                    # Fallback to form-based construction
                    if self.resource_poc_name.text().strip() or self.resource_poc_email.text().strip():
                        self._append_ci_responsibility(
                            identification,
                            "mri:pointOfContact",
                            self.resource_poc_name.text().strip(),
                            self.resource_poc_email.text().strip(),
                            "pointOfContact",
                            multilingual_names=self.resource_poc_multilingual,
                        )
            except Exception as e:
                print(f"[Resource POC Export] Error: {e}")
                # Fallback to form-based construction
                if self.resource_poc_name.text().strip() or self.resource_poc_email.text().strip():
                    self._append_ci_responsibility(
                        identification,
                        "mri:pointOfContact",
                        self.resource_poc_name.text().strip(),
                        self.resource_poc_email.text().strip(),
                        "pointOfContact",
                        multilingual_names=self.resource_poc_multilingual,
                    )
        elif self.resource_poc_name.text().strip() or self.resource_poc_email.text().strip():
            # Fallback: construct from form fields if no subtemplate XML
            self._append_ci_responsibility(
                identification,
                "mri:pointOfContact",
                self.resource_poc_name.text().strip(),
                self.resource_poc_email.text().strip(),
                "pointOfContact",
                multilingual_names=self.resource_poc_multilingual,
            )

        # Add data owner - use full subtemplate XML if available
        if self.resource_owner_subtemplate_uuid and self.resource_owner_subtemplate_xml:
            # Use complete XML from GeoNetwork subtemplate
            try:
                ci_resp_elem = self._extract_ci_responsibility_from_subtemplate(self.resource_owner_subtemplate_xml)

                if ci_resp_elem is not None:
                    # Wrap in pointOfContact element and add to identification
                    owner_elem = ET.SubElement(identification, self.q("mri", "pointOfContact"))
                    ci_resp_copy = self._copy_element(ci_resp_elem)
                    # Force the correct role for Owner
                    self._set_responsibility_role(ci_resp_copy, "owner")
                    owner_elem.append(ci_resp_copy)
                    print(
                        f"[Resource Owner Export] Using subtemplate XML (UUID: {self.resource_owner_subtemplate_uuid})"
                    )
                else:
                    print(
                        f"[Resource Owner Export] Warning: CI_Responsibility not found in subtemplate XML, falling back to form data"
                    )
                    # Fallback to form-based construction
                    if self.resource_owner_name.text().strip() or self.resource_owner_email.text().strip():
                        self._append_ci_responsibility(
                            identification,
                            "mri:pointOfContact",
                            self.resource_owner_name.text().strip(),
                            self.resource_owner_email.text().strip(),
                            "owner",
                            multilingual_names=self.resource_owner_multilingual,
                        )
            except Exception as e:
                print(f"[Resource Owner Export] Error: {e}")
                # Fallback to form-based construction
                if self.resource_owner_name.text().strip() or self.resource_owner_email.text().strip():
                    self._append_ci_responsibility(
                        identification,
                        "mri:pointOfContact",
                        self.resource_owner_name.text().strip(),
                        self.resource_owner_email.text().strip(),
                        "owner",
                        multilingual_names=self.resource_owner_multilingual,
                    )
        elif self.resource_owner_name.text().strip() or self.resource_owner_email.text().strip():
            # Fallback: construct from form fields if no subtemplate XML
            self._append_ci_responsibility(
                identification,
                "mri:pointOfContact",
                self.resource_owner_name.text().strip(),
                self.resource_owner_email.text().strip(),
                "owner",
                multilingual_names=self.resource_owner_multilingual,
            )

        topic = ET.SubElement(identification, self.q("mri", "topicCategory"))
        ET.SubElement(topic, self.q("mri", "MD_TopicCategoryCode")).text = (
            self.topic_category.currentData() or self.topic_category.currentText()
        )

        # Handle extent - either insert full subtemplate XML or manual coordinates
        extent = ET.SubElement(identification, self.q("mri", "extent"))

        # If a subtemplate extent was selected, try to insert its complete XML
        if self.extent_subtemplate_uuid and self.extent_subtemplate_xml:
            try:
                # Parse subtemplate XML and extract the EX_Extent element
                subtemplate_root = ET.fromstring(self.extent_subtemplate_xml.encode("utf-8"))

                # Find the EX_Extent element in the subtemplate
                ex_extent_elem = None
                for elem in subtemplate_root.iter():
                    # Handle namespace: {namespace}tag
                    tag_local = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
                    if tag_local == "EX_Extent":
                        ex_extent_elem = elem
                        break

                if ex_extent_elem is not None:
                    # Import the subtemplate element directly (deep copy)
                    ex_extent_copy = self._copy_element(ex_extent_elem)
                    # Store subtemplate metadata for later retrieval
                    ex_extent_copy.set("_subtemplate_uuid", self.extent_subtemplate_uuid)
                    if self.extent_title:
                        ex_extent_copy.set("_subtemplate_title", self.extent_title)
                    if self.extent_change_date:
                        ex_extent_copy.set("_subtemplate_changeDate", self.extent_change_date)
                    extent.append(ex_extent_copy)
                    print(f"[Extent Export] Using subtemplate extent XML (UUID: {self.extent_subtemplate_uuid})")
                else:
                    # Fallback to manual entry
                    raise ValueError("EX_Extent element not found in subtemplate")

            except Exception as e:
                print(f"[Extent Export] Error using subtemplate: {e}")
                print(f"[Extent Export] Falling back to manual coordinates")
                # Fallback to manual coordinates
                self._append_manual_extent(extent, ex_extent=True)
        else:
            # Use manual coordinates entry
            self._append_manual_extent(extent, ex_extent=True)

        maintenance = ET.SubElement(identification, self.q("mri", "resourceMaintenance"))
        maintenance_info = ET.SubElement(
            maintenance,
            self.q("che", "CHE_MD_MaintenanceInformation"),
            {self.q("gco", "isoType"): "mmi:MD_MaintenanceInformation"},
        )
        frequency = ET.SubElement(maintenance_info, self.q("mmi", "maintenanceAndUpdateFrequency"))
        frequency_code = ET.SubElement(frequency, self.q("mmi", "MD_MaintenanceFrequencyCode"))
        frequency_code.set(
            "codeList",
            "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_MaintenanceFrequencyCode",
        )
        frequency_code.set(
            "codeListValue", self.maintenance_frequency.currentData() or self.maintenance_frequency.currentText()
        )

        # Export keywords from selected_keywords list with multilingual support
        # Group keywords by thesaurus and type
        keywords_by_thesaurus = {}
        for kw in self.selected_keywords:
            thesaurus = kw.get("thesaurus_key") or kw.get("thesaurus")  # Support both key names
            if thesaurus not in keywords_by_thesaurus:
                keywords_by_thesaurus[thesaurus] = {"type": kw["type"], "keywords": []}
            keywords_by_thesaurus[thesaurus]["keywords"].append(kw["labels"])

        for thesaurus_name, kw_data in keywords_by_thesaurus.items():
            keyword_group = ET.SubElement(identification, self.q("mri", "descriptiveKeywords"))
            md_keywords = ET.SubElement(keyword_group, self.q("mri", "MD_Keywords"))

            # Add all keywords for this thesaurus
            for labels_dict in kw_data["keywords"]:
                keyword_elem = ET.SubElement(md_keywords, self.q("mri", "keyword"))
                keyword_elem.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")

                # Default value (German if available, otherwise first available)
                default_label = labels_dict.get("de") or labels_dict.get("DE") or next(iter(labels_dict.values()))
                ET.SubElement(keyword_elem, self.q("gco", "CharacterString")).text = default_label

                # Add multilingual text with all 5 languages (even if empty)
                free_text = ET.SubElement(keyword_elem, self.q("lan", "PT_FreeText"))
                for lang in LANGUAGES:
                    text_group = ET.SubElement(free_text, self.q("lan", "textGroup"))
                    localised = ET.SubElement(
                        text_group, self.q("lan", "LocalisedCharacterString"), {"locale": "#" + lang}
                    )
                    label = labels_dict.get(lang.lower()) or labels_dict.get(lang)
                    if label:
                        localised.text = label

            # Add keyword type with proper code list reference
            if kw_data["type"]:
                keyword_type_element = ET.SubElement(md_keywords, self.q("mri", "type"))
                keyword_type_code = ET.SubElement(keyword_type_element, self.q("mri", "MD_KeywordTypeCode"))
                keyword_type_code.set(
                    "codeList", "http://standards.iso.org/iso/19115/-3/resources/codeList.xml#MD_KeywordTypeCode"
                )
                keyword_type_code.set("codeListValue", kw_data["type"])

            # Add thesaurus reference with identifier
            if thesaurus_name:
                thesaurus_element = ET.SubElement(md_keywords, self.q("mri", "thesaurusName"))
                thesaurus_citation = ET.SubElement(thesaurus_element, self.q("cit", "CI_Citation"))

                # Thesaurus info
                thesaurus_info = self.thesaurus_manager.get_thesaurus(thesaurus_name)

                # Title
                thesaurus_title = ET.SubElement(thesaurus_citation, self.q("cit", "title"))
                anchor = ET.SubElement(thesaurus_title, self.q("gcx", "Anchor"))
                if thesaurus_info.get("url"):
                    anchor.set(self.q("xlink", "href"), thesaurus_info["url"])
                anchor.text = thesaurus_info.get("title", thesaurus_name)

                # Publication date
                date_elem = ET.SubElement(thesaurus_citation, self.q("cit", "date"))
                ci_date = ET.SubElement(date_elem, self.q("cit", "CI_Date"))
                date_value = ET.SubElement(ci_date, self.q("cit", "date"))
                ET.SubElement(date_value, self.q("gco", "Date")).text = datetime.now().strftime("%Y-%m-%d")
                date_type = ET.SubElement(ci_date, self.q("cit", "dateType"))
                date_code = ET.SubElement(date_type, self.q("cit", "CI_DateTypeCode"))
                date_code.set(
                    "codeList",
                    "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_DateTypeCode",
                )
                date_code.set("codeListValue", "publication")

                # Add thesaurus identifier if available
                thesaurus_id = ET.SubElement(thesaurus_citation, self.q("cit", "identifier"))
                md_identifier = ET.SubElement(thesaurus_id, self.q("mcc", "MD_Identifier"))
                code_elem = ET.SubElement(md_identifier, self.q("mcc", "code"))
                id_anchor = ET.SubElement(code_elem, self.q("gcx", "Anchor"))
                # Use thesaurus name as identifier
                id_anchor.set(self.q("xlink", "href"), f"geonetwork.thesaurus.{thesaurus_name.lower()}")
                id_anchor.text = f"geonetwork.thesaurus.{thesaurus_name.lower()}"

        legal = ET.SubElement(identification, self.q("mri", "resourceConstraints"))
        legal_constraints = ET.SubElement(legal, self.q("mco", "MD_LegalConstraints"))
        term_key = self.legal_constraint.currentData()
        term_label = self.legal_constraint.currentText()
        if term_key:
            other_constraints = ET.SubElement(legal_constraints, self.q("mco", "otherConstraints"))
            other_constraints.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")

            # Create gcx:Anchor with opendata.swiss link
            anchor = ET.SubElement(other_constraints, self.q("gcx", "Anchor"))
            # Map term_key to URL fragment (handle underscore conversion)
            url_fragment = term_key.lower().replace("_", "_")
            anchor.set(self.q("xlink", "href"), f"https://opendata.swiss/en/terms-of-use/#terms_{url_fragment}")
            anchor.text = term_label

            # Get multilingual translations for the legal term
            multilingual_translations = self.translation_manager.get_multilingual_translation("legalTerms", term_key)

            # Create PT_FreeText with multilingual content
            if multilingual_translations:
                pt_freetext = ET.SubElement(other_constraints, self.q("lan", "PT_FreeText"))
                for lang in LANGUAGES:
                    if lang in multilingual_translations:
                        text_group = ET.SubElement(pt_freetext, self.q("lan", "textGroup"))
                        localized_string = ET.SubElement(text_group, self.q("lan", "LocalisedCharacterString"))
                        # Map language code to locale ID (e.g., DE -> #DE)
                        localized_string.set("locale", f"#{lang}")
                        localized_string.text = multilingual_translations[lang]

        for row in range(self.associated_table.rowCount()):
            title_values = [self._table_text(self.associated_table, row, col) for col in range(5)]
            association_type = self._table_combo_code(self.associated_table, row, 5)
            if not any(title_values) and not association_type:
                continue
            associated = ET.SubElement(identification, self.q("mri", "associatedResource"))
            md_associated = ET.SubElement(associated, self.q("mri", "MD_AssociatedResource"))
            if any(title_values):
                # Wrap name in CI_Citation with title element (required by eCH-0271)
                name_element = ET.SubElement(md_associated, self.q("mri", "name"))
                ci_citation = ET.SubElement(name_element, self.q("cit", "CI_Citation"))
                fields = {language: QLineEdit(title_values[index]) for index, language in enumerate(LANGUAGES)}
                self._free_text(ci_citation, "cit", "title", fields)
            association = ET.SubElement(md_associated, self.q("mri", "associationType"))
            association_code = ET.SubElement(association, self.q("mri", "DS_AssociationTypeCode"))
            association_code.set(
                "codeList",
                "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#DS_AssociationTypeCode",
            )
            association_code.set("codeListValue", association_type)

        resource_locale = ET.SubElement(identification, self.q("mri", "defaultLocale"))
        resource_pt_locale = ET.SubElement(resource_locale, self.q("lan", "PT_Locale"))
        resource_language = ET.SubElement(resource_pt_locale, self.q("lan", "language"))
        resource_language_code = ET.SubElement(resource_language, self.q("lan", "LanguageCode"))
        resource_language_code.set("codeList", "http://www.loc.gov/standards/iso639-2/")
        resource_language_code.set(
            "codeListValue",
            {"DE": "ger", "FR": "fre", "IT": "ita", "EN": "eng"}[self.default_resource_locale.currentText()],
        )
        resource_encoding = ET.SubElement(resource_pt_locale, self.q("lan", "characterEncoding"))
        resource_encoding_code = ET.SubElement(resource_encoding, self.q("lan", "MD_CharacterSetCode"))
        resource_encoding_code.set(
            "codeList", "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#MD_CharacterSetCode"
        )
        resource_encoding_code.set("codeListValue", "utf8")

        if self.subtopic_category.currentData():
            subtopic = ET.SubElement(identification, self.q("che", "subTopicCategory"))
            subtopic_code = ET.SubElement(subtopic, self.q("che", "CHE_MD_SubTopicCategoryCode"))
            subtopic_code.set("codeList", "http://geocat.ch/che/codelists/CHE_MD_SubTopicCategoryCode")
            subtopic_code.set(
                "codeListValue", self.subtopic_category.currentData() or self.subtopic_category.currentText()
            )

        if self.basic_geodata.isChecked():
            basic = ET.SubElement(identification, self.q("che", "basicGeodata"))
            ET.SubElement(basic, self.q("gco", "Boolean")).text = "true"
            basic_info = ET.SubElement(identification, self.q("che", "basicGeodataInformation"))
            che_basic_info = ET.SubElement(basic_info, self.q("che", "CHE_MD_BasicGeodataInformation"))
            if self.basic_geodata_id.text().strip():
                geodata_id_value = self.basic_geodata_id.text().strip()
                # Create basicGeodataID with PT_FreeText_PropertyType (like in template)
                temp_fields = {lang: QLineEdit(geodata_id_value) for lang in LANGUAGES}
                geodata_id = ET.SubElement(che_basic_info, self.q("che", "basicGeodataID"))
                # Manually create PT_FreeText structure to avoid _free_text helper
                geodata_id.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
                ET.SubElement(geodata_id, self.q("gco", "CharacterString")).text = geodata_id_value
                free_text = ET.SubElement(geodata_id, self.q("lan", "PT_FreeText"))
                text_group = ET.SubElement(free_text, self.q("lan", "textGroup"))
                localised = ET.SubElement(text_group, self.q("lan", "LocalisedCharacterString"), {"locale": "#DE"})
                localised.text = geodata_id_value
            level = ET.SubElement(che_basic_info, self.q("che", "basicGeodataLegalLevel"))
            level_code = ET.SubElement(level, self.q("che", "CHE_MD_LevelCode"))
            level_code.set("codeList", "http://geocat.ch/che/codelists/CHE_MD_LevelCode")
            level_code.set(
                "codeListValue", self.basic_geodata_level.currentData() or self.basic_geodata_level.currentText()
            )

        distribution = ET.SubElement(root, self.q("mdb", "distributionInfo"))
        md_distribution = ET.SubElement(distribution, self.q("mrd", "MD_Distribution"))
        transfer_options = ET.SubElement(md_distribution, self.q("mrd", "transferOptions"))
        digital_options = ET.SubElement(transfer_options, self.q("mrd", "MD_DigitalTransferOptions"))

        for row in range(self.online_table.rowCount()):
            url = self._table_text(self.online_table, row, 0)
            protocol = self._table_combo_code(self.online_table, row, 1)
            # Read name fields (columns 2-5: DE, FR, IT, EN)
            name_de = self._table_text(self.online_table, row, 2)
            name_fr = self._table_text(self.online_table, row, 3)
            name_it = self._table_text(self.online_table, row, 4)
            name_en = self._table_text(self.online_table, row, 5)
            # Read description fields (columns 6-9: DE, FR, IT, EN)
            description_de = self._table_text(self.online_table, row, 6)
            description_fr = self._table_text(self.online_table, row, 7)
            description_it = self._table_text(self.online_table, row, 8)
            description_en = self._table_text(self.online_table, row, 9)
            function = self._table_text(self.online_table, row, 10)
            if not any(
                (
                    url,
                    protocol,
                    name_de,
                    name_fr,
                    name_it,
                    name_en,
                    description_de,
                    description_fr,
                    description_it,
                    description_en,
                    function,
                )
            ):
                continue
            online = ET.SubElement(digital_options, self.q("mrd", "onLine"))
            ci_online = ET.SubElement(online, self.q("cit", "CI_OnlineResource"))
            linkage = ET.SubElement(ci_online, self.q("cit", "linkage"))
            linkage.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
            ET.SubElement(linkage, self.q("gco", "CharacterString")).text = url
            if protocol:
                protocol_element = ET.SubElement(ci_online, self.q("cit", "protocol"))
                ET.SubElement(protocol_element, self.q("gco", "CharacterString")).text = protocol
            # Write name with multilingual support
            if name_de or name_fr or name_it or name_en:
                name_fields = {
                    "DE": name_de or "",
                    "FR": name_fr or "",
                    "IT": name_it or "",
                    "EN": name_en or "",
                }
                # Remove empty values but keep the structure
                name_fields = {k: v for k, v in name_fields.items() if v}
                if name_fields:
                    name_element = ET.SubElement(ci_online, self.q("cit", "name"))
                    name_element.set(self.q("xsi", "type"), "lan:PT_FreeText_PropertyType")
                    # Use first available value as default
                    default_name = next(iter(name_fields.values()))
                    ET.SubElement(name_element, self.q("gco", "CharacterString")).text = default_name
                    # Add multilingual translations
                    free_text = ET.SubElement(name_element, self.q("lan", "PT_FreeText"))
                    for language in ["DE", "FR", "IT", "EN"]:
                        if language in name_fields and name_fields[language]:
                            text_group = ET.SubElement(free_text, self.q("lan", "textGroup"))
                            localised = ET.SubElement(
                                text_group, self.q("lan", "LocalisedCharacterString"), {"locale": "#" + language}
                            )
                            localised.text = name_fields[language]
            # Write description with multilingual support
            if description_de or description_fr or description_it or description_en:
                desc_fields = {
                    "DE": description_de or "",
                    "FR": description_fr or "",
                    "IT": description_it or "",
                    "EN": description_en or "",
                }
                # Remove empty values but keep the structure
                desc_fields = {k: v for k, v in desc_fields.items() if v}
                if desc_fields:
                    self._free_text(
                        ci_online,
                        "cit",
                        "description",
                        {
                            "DE": QLineEdit(desc_fields.get("DE", "")),
                            "FR": QLineEdit(desc_fields.get("FR", "")),
                            "IT": QLineEdit(desc_fields.get("IT", "")),
                            "EN": QLineEdit(desc_fields.get("EN", "")),
                        },
                    )
            if function:
                function_element = ET.SubElement(ci_online, self.q("cit", "function"))
                function_code = ET.SubElement(function_element, self.q("cit", "CI_OnLineFunctionCode"))
                function_code.set(
                    "codeList",
                    "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml#CI_OnLineFunctionCode",
                )
                function_code.set("codeListValue", function)

        # Clean up subtemplate attributes before returning (they're internal metadata, not for export)
        self._clean_subtemplate_attributes(root)

        ET.indent(root, space="  ")
        return root  # Return Element, not bytes - will be encoded when saving/exporting

    def validate_against_xsd(self, xml_bytes):
        """Validate XML against the local eCH-0271 XSD set when lxml is available."""
        if lxml_etree is None:
            return True, "Validation XSD ignorée: le module lxml n’est pas disponible."

        plugin_dir = os.path.dirname(__file__)
        xsd_candidates = (
            os.path.join(plugin_dir, "eCH-0271-1-0-0", "standards.iso.org", "19115", "-3", "eCH-0271-1-0-0.xsd"),
            os.path.join(plugin_dir, "eCH-0271.xsd"),
        )
        xsd_path = next((path for path in xsd_candidates if os.path.isfile(path)), None)
        if xsd_path is None:
            return True, "Validation XSD ignorée: eCH-0271-1-0-0.xsd est introuvable."

        try:
            xlink_path = os.path.join(plugin_dir, "eCH-0271-1-0-0", "others", "xlink", "xlink.xsd")
            xml_path = os.path.join(plugin_dir, "eCH-0271-1-0-0", "others", "xlink", "xml.xsd")
            iso19136_dir = os.path.join(plugin_dir, "eCH-0271-1-0-0", "others", "ISO19136")

            class LocalResolver(lxml_etree.Resolver):
                def resolve(self, url, public_id, context):
                    # Résoudre les imports W3C xlink localement
                    if url and ("www.w3.org/1999/xlink" in url or url.endswith("/xlink.xsd")):
                        if os.path.isfile(xlink_path):
                            return self.resolve_filename(xlink_path, context)
                    # Résoudre les imports W3C XML localement
                    if url and ("www.w3.org/2001/xml.xsd" in url or url.endswith("/xml.xsd")):
                        if os.path.isfile(xml_path):
                            return self.resolve_filename(xml_path, context)
                    # Résoudre les fichiers GML localement (imports relatifs)
                    if url:
                        # Extraire le nom du fichier de l'URL (ex: "gml.xsd", "dictionary.xsd")
                        filename = os.path.basename(url)
                        gml_path = os.path.join(iso19136_dir, filename)
                        if os.path.isfile(gml_path):
                            return self.resolve_filename(gml_path, context)
                    # Pour les autres ressources, retourner None
                    return None

            parser = lxml_etree.XMLParser(load_dtd=False, no_network=True, resolve_entities=False)
            parser.resolvers.add(LocalResolver())
            schema_doc = lxml_etree.parse(xsd_path, parser)
            schema = lxml_etree.XMLSchema(schema_doc)
        except lxml_etree.XMLSchemaParseError as exc:
            return False, "Impossible de charger eCH-0271-1-0-0.xsd:\n{}".format(exc)
        except lxml_etree.Error as exc:
            return False, "Erreur de chargement du schéma XSD:\n{}".format(exc)

        try:
            document = lxml_etree.fromstring(xml_bytes)
        except lxml_etree.XMLSyntaxError as exc:
            return False, "XML mal formé:\n{}".format(exc)

        if schema.validate(document):
            return True, "XML valide selon eCH-0271-1-0-0.xsd."

        errors = "\n".join(error.message for error in schema.error_log[-10:])
        return False, "Le XML n’est pas valide selon eCH-0271-1-0-0.xsd:\n{}".format(errors)

    def export_metadata(self):
        """Export metadata as eCH-0271 XML to file."""
        if not self.validate():
            return False

        path, _ = QFileDialog.getSaveFileName(self, "Exporter les métadonnées eCH-0271", "", "XML eCH-0271 (*.xml)")
        if not path:
            return False

        if not path.lower().endswith(".xml"):
            path += ".xml"

        try:
            # Build XML
            xml_root = self.build_xml()
            xml_bytes = ET.tostring(xml_root, encoding="utf-8", xml_declaration=True)

            # Validate XSD before export (optional warning)
            valid, validation_msg = self.validate_against_xsd(xml_bytes)
            if not valid:
                msg_text = self.translation_manager.get_message("continueExportAnyway", msg=validation_msg)
                if not self._show_question("xsdValidationFailed", "continueExportAnyway", msg=validation_msg):
                    return False

            # Write to file
            with open(path, "wb") as xml_file:
                xml_file.write(xml_bytes)

            # Verify file was written
            if not os.path.isfile(path):
                self._show_error("exportErrorTitle", "fileNotCreated", path=path)
                return False

            file_size = os.path.getsize(path)
            if file_size == 0:
                self._show_error("exportErrorTitle", "fileIsEmpty", path=path)
                return False

            self._show_info("exportSuccessTitle", "exportedToFile", path=path, size=file_size)
            return True

        except IOError as exc:
            self._show_error("writeErrorTitle", "unableWriteFile", exc=str(exc))
            return False
        except Exception as exc:
            self._show_error("exportErrorTitle", "exportErrorTitle")
            return False

    def validate_xml(self):
        """Valide le XML généré contre le schéma eCH-0271 XSD."""
        if not self.validate():
            return False
        try:
            xml = self.build_xml()
            # Convert Element to bytes for XSD validation
            xml_bytes = ET.tostring(xml, encoding="utf-8", xml_declaration=True)
            valid, validation_message = self.validate_against_xsd(xml_bytes)
            if valid:
                self._show_info("successTitle", "successTitle")
            else:
                self._show_error("validationErrorTitle", "validationErrorTitle")
            return valid
        except Exception as exc:
            self._show_error("validationErrorTitle", "validationErrorTitle")
            return False

    def set_layer(self, layer: QgsMapLayer) -> None:
        """Set a new layer for metadata management.

        Args:
            layer: QGIS layer instance
        """
        self.layer = layer
        self.metadata_manager.set_layer(layer)

    def _recover_or_create_uuid(self) -> str:
        """Recover existing UUID or create a new one using intelligent fallback strategy.

        Priority:
        1. Check QGIS native layer metadata for identifier
        2. Check already-saved eCH-0271 XML for UUID
        3. Create new UUID

        Returns:
            UUID string
        """
        # Priority 1: Try to get from QGIS native metadata
        if self.layer:
            try:
                qgis_meta = self.layer.metadata()
                if qgis_meta and hasattr(qgis_meta, "identifier"):
                    # identifier() returns string identifier if available
                    identifier = qgis_meta.identifier()
                    if identifier and identifier.strip():
                        print(f"[UUID Recovery] Found identifier in QGIS native metadata: {identifier}")
                        return identifier
            except Exception as e:
                print(f"[UUID Recovery] Could not read QGIS native metadata: {e}")

        # Priority 2: Try to get from already-saved eCH-0271 XML
        if self.layer:
            try:
                xml_string = self.metadata_manager.load_metadata_xml()
                if xml_string:
                    root = ET.fromstring(xml_string)
                    # Look for UUID in metadataIdentifier/MD_Identifier/code/CharacterString
                    uuid_elem = root.find(
                        ".//{" + NAMESPACES["mcc"] + "}code/{" + NAMESPACES["gco"] + "}CharacterString"
                    )
                    if uuid_elem is not None and uuid_elem.text and uuid_elem.text.strip():
                        print(f"[UUID Recovery] Found UUID in saved eCH-0271 XML: {uuid_elem.text}")
                        return uuid_elem.text.strip()
            except Exception as e:
                print(f"[UUID Recovery] Could not read from saved XML: {e}")

        # Priority 3: Create new UUID
        new_uuid = str(uuid.uuid4())
        print(f"[UUID Recovery] Creating new UUID: {new_uuid}")
        return new_uuid

    def load_metadata_from_layer(self) -> bool:
        """Load metadata from the QGIS layer into the form.

        Returns:
            True if successful, False otherwise
        """
        if not self.layer:
            self._show_warning("errorTitle", "noLayerAvailable")
            return False

        try:
            # Try to load eCH-0271 metadata XML
            xml_string = self.metadata_manager.load_metadata_xml()

            if xml_string:
                # Parse XML and populate form
                self._populate_form_from_xml(xml_string)
                self._show_info("successTitle", "metadataLoadedFromLayer")
                return True
            else:
                # Fallback to QGIS native metadata
                self._populate_form_from_qgis_metadata()
                self._show_info("successTitle", "noEch0271Metadata")
                return False

        except Exception as e:
            self._show_error("loadErrorTitle", "loadErrorMsg", exc=str(e))
            return False

    def _populate_form_from_xml(self, xml_string: str) -> None:
        """Parse eCH-0271 XML and populate form fields with ALL available data.

        Args:
            xml_string: XML metadata as string
        """
        try:
            root = ET.fromstring(xml_string)

            # Clear existing form data
            self._clear_form()

            # Register namespaces
            for prefix, uri in NAMESPACES.items():
                ET.register_namespace(prefix, uri)

            # Extract identification section
            # Note: The element is {che}CHE_MD_DataIdentification, not {mri}MD_DataIdentification
            identification = root.find(".//{" + NAMESPACES["che"] + "}CHE_MD_DataIdentification")
            if not identification:
                # Fallback to old namespace in case
                identification = root.find(".//{" + NAMESPACES["mri"] + "}MD_DataIdentification")

            if identification:
                # === CITATION SECTION ===
                citation_elem = identification.find(
                    ".//{" + NAMESPACES["mri"] + "}citation/{" + NAMESPACES["cit"] + "}CI_Citation"
                )
                if citation_elem is not None:
                    # Extract multilingual title
                    title_elem = citation_elem.find("./{" + NAMESPACES["cit"] + "}title")
                    if title_elem is not None:
                        self._extract_pt_freetext(title_elem, self.title_fields)

                    # Extract multilingual alternate title
                    alt_title_elem = citation_elem.find("./{" + NAMESPACES["cit"] + "}alternateTitle")
                    if alt_title_elem is not None:
                        self._extract_pt_freetext(alt_title_elem, self.alternate_title_fields)

                    # Extract resource dates (creation and revision)
                    for date_info in citation_elem.findall(".//{" + NAMESPACES["cit"] + "}CI_Date"):
                        date_elem = date_info.find("./{" + NAMESPACES["cit"] + "}date/{" + NAMESPACES["gco"] + "}Date")
                        type_elem = date_info.find(
                            "./{" + NAMESPACES["cit"] + "}dateType/{" + NAMESPACES["cit"] + "}CI_DateTypeCode"
                        )

                        if date_elem is not None and date_elem.text and type_elem is not None:
                            date_type = type_elem.get("codeListValue", "")
                            try:
                                if date_type == "creation":
                                    self.resource_creation_date.setDate(QDate.fromString(date_elem.text, "yyyy-MM-dd"))
                                elif date_type == "revision":
                                    self.resource_revision_date.setDate(QDate.fromString(date_elem.text, "yyyy-MM-dd"))
                            except:
                                pass

                # === ABSTRACT ===
                abstract_elem = identification.find(".//{" + NAMESPACES["mri"] + "}abstract")
                if abstract_elem is not None:
                    self._extract_pt_freetext(abstract_elem, self.abstract_fields)

                # === TOPIC CATEGORY ===
                topic_elem = identification.find(
                    ".//{" + NAMESPACES["mri"] + "}topicCategory/{" + NAMESPACES["mri"] + "}MD_TopicCategoryCode"
                )

                # === SUBTOPIC CATEGORY (eCH-0271 specific) - extract early to pass to populate ===
                # We extract this early so we can pass it to _populate_subtopic_for_topic()
                default_subtopic = None
                subtopic_elem = identification.find(
                    ".//{"
                    + NAMESPACES["che"]
                    + "}subTopicCategory/{"
                    + NAMESPACES["che"]
                    + "}CHE_MD_SubTopicCategoryCode"
                )
                if subtopic_elem is not None and subtopic_elem.get("codeListValue"):
                    default_subtopic = subtopic_elem.get("codeListValue")

                # Now populate the topic and subtopic together
                if topic_elem is not None and topic_elem.text:
                    index = self.topic_category.findData(topic_elem.text)
                    if index >= 0:
                        self.topic_category.setCurrentIndex(index)
                        # Update subtopic options based on selected topic, with default subtopic to select
                        self._populate_subtopic_for_topic(topic_elem.text, default_subtopic)

                # === MAINTENANCE FREQUENCY ===
                # Try both che:CHE_MD_MaintenanceInformation and mmi:MD_MaintenanceInformation
                freq_elem = identification.find(
                    ".//{"
                    + NAMESPACES["mri"]
                    + "}resourceMaintenance/{http://geocat.ch/che}CHE_MD_MaintenanceInformation/{"
                    + NAMESPACES["mmi"]
                    + "}maintenanceAndUpdateFrequency/{"
                    + NAMESPACES["mmi"]
                    + "}MD_MaintenanceFrequencyCode"
                )
                if freq_elem is None:
                    freq_elem = identification.find(
                        ".//{"
                        + NAMESPACES["mri"]
                        + "}resourceMaintenance/{"
                        + NAMESPACES["mmi"]
                        + "}MD_MaintenanceInformation/{"
                        + NAMESPACES["mmi"]
                        + "}maintenanceAndUpdateFrequency/{"
                        + NAMESPACES["mmi"]
                        + "}MD_MaintenanceFrequencyCode"
                    )

                if freq_elem is not None and freq_elem.get("codeListValue"):
                    code = freq_elem.get("codeListValue")
                    index = self.maintenance_frequency.findData(code)
                    if index >= 0:
                        self.maintenance_frequency.setCurrentIndex(index)

                # === STATUS ===
                status_elem = identification.find(
                    ".//{" + NAMESPACES["mri"] + "}status/{" + NAMESPACES["mcc"] + "}MD_ProgressCode"
                )
                if status_elem is not None and status_elem.get("codeListValue"):
                    code = status_elem.get("codeListValue")
                    index = self.status.findData(code)
                    if index >= 0:
                        self.status.setCurrentIndex(index)

            # === METADATA CONTACT ===
            # Extract metadata contact (from root-level contact element)
            contact_elem = root.find(
                ".//{" + NAMESPACES["mdb"] + "}contact/{" + NAMESPACES["cit"] + "}CI_Responsibility"
            )
            if contact_elem is not None:
                self._extract_ci_responsibility_from_xml(contact_elem, "metadata")

            # === RESOURCE POC & OWNER CONTACTS ===
            # Find in pointOfContact and owner roles - need to distinguish by role
            if identification is not None:
                self._extract_contacts_by_role_from_xml(identification, root)

            # === REFERENCE SYSTEM ===
            ref_system_elem = root.find(
                ".//{"
                + NAMESPACES["mrs"]
                + "}MD_ReferenceSystem/{"
                + NAMESPACES["mrs"]
                + "}referenceSystemIdentifier/{"
                + NAMESPACES["mcc"]
                + "}MD_Identifier/{"
                + NAMESPACES["mcc"]
                + "}code/{"
                + NAMESPACES["gco"]
                + "}CharacterString"
            )
            if ref_system_elem is not None and ref_system_elem.text:
                self.reference_system.setText(ref_system_elem.text)

            # === METADATA DATES (creation & revision) ===
            self._extract_metadata_dates_from_xml(root)
            self._update_metadata_info_display()

            # === KEYWORDS ===
            if identification is not None:
                self._extract_keywords_from_xml(identification)

            # === LEGAL CONSTRAINTS ===
            if identification is not None:
                self._extract_legal_constraints_from_xml(identification)

            # === ASSOCIATED RESOURCES ===
            if identification is not None:
                self._extract_associated_resources_from_xml(identification)

            # === EXTENT ===
            self._extract_extent_from_xml(root)

            # === ONLINE RESOURCES ===
            self._extract_online_resources_from_xml(root)

            # === BASIC GEODATA ===
            self._extract_basic_geodata_from_xml(root)

            self._show_info("successTitle", "loadedFromXml")

        except ET.ParseError as e:
            self._show_error("parseErrorTitle", "parseErrorMsg", exc=str(e))

    def _populate_form_from_qgis_metadata(self) -> None:
        """Populate form from QGIS native metadata.

        Extracts:
        - Title and abstract (multilingual when possible)
        - Keywords
        - Contacts (metadata contact, POC, owner)
        - Extent (spatial and temporal)
        - Categories
        - Identifier (UUID)
        """
        try:
            if not self.layer:
                return

            qgis_meta = self.layer.metadata()

            # 1. TITLE - Populate in DE by default
            title = qgis_meta.title()
            if title and title.strip():
                self.title_fields["DE"].setText(title)

            # 2. ABSTRACT - Populate in DE by default
            abstract = qgis_meta.abstract()
            if abstract and abstract.strip():
                self.abstract_fields["DE"].setPlainText(abstract)

            # 3. CONTACTS - Extract from QGIS metadata
            # QgsLayerMetadata.Contact objects have: name(), organization(), position(), emails(), phones()
            contacts = qgis_meta.contacts()
            if contacts and len(contacts) > 0:
                contact_count = 0
                for contact in contacts:
                    # Extract name, email, organization
                    name = ""
                    email = ""
                    org = ""

                    try:
                        if hasattr(contact, "name") and callable(contact.name):
                            name = contact.name() or ""
                    except Exception:
                        pass

                    try:
                        if hasattr(contact, "organization") and callable(contact.organization):
                            org = contact.organization() or ""
                    except Exception:
                        pass

                    try:
                        if hasattr(contact, "emails") and callable(contact.emails):
                            emails_list = contact.emails()
                            if emails_list:
                                email = emails_list[0] if isinstance(emails_list, (list, tuple)) else str(emails_list)
                    except Exception:
                        pass

                    # Populate first two contacts: POC and Owner
                    if contact_count == 0 and name:
                        self.resource_poc_name.setText(name)
                        if email:
                            self.resource_poc_email.setText(email)
                        if org:
                            self.resource_poc_org.setText(org)
                        contact_count += 1
                    elif contact_count == 1 and name:
                        self.resource_owner_name.setText(name)
                        if email:
                            self.resource_owner_email.setText(email)
                        if org:
                            self.resource_owner_org.setText(org)
                        contact_count += 1

                    # Also populate metadata contact if no POC
                    if contact_count == 0 and name:
                        self.metadata_contact_name.setText(name)
                        if email:
                            self.metadata_contact_email.setText(email)
                        if org:
                            self.metadata_contact_org.setText(org)

            # 4. EXTENT - Extract spatial and temporal bounds
            extent = qgis_meta.extent()
            if extent:
                # Try to get extent description if available
                if hasattr(extent, "spatialExtents") and callable(extent.spatialExtents):
                    try:
                        spatial = extent.spatialExtents()
                        if spatial:
                            # spatial is a list of QgsExtentSpatialInformation
                            for spatial_ext in spatial:
                                if hasattr(spatial_ext, "bounds"):
                                    bounds = spatial_ext.bounds
                                    # Could populate bounding box fields if they exist
                                    pass
                    except Exception:
                        pass

                if hasattr(extent, "temporalExtents") and callable(extent.temporalExtents):
                    try:
                        temporal = extent.temporalExtents()
                        if temporal:
                            # temporal is a list of QgsExtentTemporalInformation
                            pass
                    except Exception:
                        pass

            # 5. KEYWORDS - Extract and populate in table
            keywords_list = qgis_meta.keywords()
            if keywords_list:
                # keywords format: list of dicts with 'vocabulary' and 'keywords' keys
                for kw_item in keywords_list:
                    try:
                        if isinstance(kw_item, dict):
                            vocab = kw_item.get("vocabulary", "default")
                            kw_strings = kw_item.get("keywords", [])

                            for kw in kw_strings:
                                if kw and isinstance(kw, str):
                                    # Try to add keyword to table
                                    self._add_keyword_row(kw, vocab)
                        elif isinstance(kw_item, str):
                            # Simple string keyword
                            self._add_keyword_row(kw_item, "default")
                    except Exception:
                        pass

            # 6. TOPIC CATEGORY - Try to populate
            # QgsLayerMetadata doesn't have direct access to ISO topic category
            # but we can check if there are categories in keywords
            try:
                if hasattr(qgis_meta, "categories") and callable(qgis_meta.categories):
                    categories = qgis_meta.categories()
                    if categories:
                        for cat in categories:
                            # Try to find in topic category dropdown
                            index = self.topic_category.findData(cat)
                            if index >= 0:
                                self.topic_category.setCurrentIndex(index)
                                break  # Use first match
            except Exception:
                pass

            # 7. IDENTIFIER - Extract UUID if available
            # Note: QgsLayerMetadata might not have this, but could be in custom properties
            try:
                if hasattr(qgis_meta, "identifier") and callable(qgis_meta.identifier):
                    identifier = qgis_meta.identifier()
                    if identifier:
                        # Store for use in export
                        pass
            except Exception:
                pass

            # 8. EXTENT DESCRIPTION
            # Try to get from layer name or metadata
            extent_desc = ""
            if self.layer:
                # Try to construct from layer info
                extent_desc = f"Layer: {self.layer.name()}"
                if self.layer.crs() and self.layer.crs().isValid():
                    extent_desc += f" (CRS: {self.layer.crs().authid()})"

            if extent_desc:
                self.extent_description.setText(extent_desc)

        except Exception as e:
            print(f"Error populating from QGIS metadata: {e}")

    def _update_metadata_info_display(self) -> None:
        """Update the metadata info display labels with current internal state."""
        self.metadata_uuid_label.setText(self.metadata_uuid if self.metadata_uuid else "-")

        # Format dates for display
        creation_date_str = "-"
        if self.metadata_creation_date and self.metadata_creation_date.isValid():
            creation_date_str = self.metadata_creation_date.toString(Qt.ISODate)
        self.metadata_creation_date_label.setText(creation_date_str)

        revision_date_str = "-"
        if self.metadata_revision_date and self.metadata_revision_date.isValid():
            revision_date_str = self.metadata_revision_date.toString(Qt.ISODate)
        self.metadata_revision_date_label.setText(revision_date_str)

    def _extract_metadata_dates_from_xml(self, root_elem) -> None:
        """Extract metadata UUID, creation and revision dates from XML elements.

        Args:
            root_elem: Root XML element
        """
        try:
            if root_elem is None:
                return

            # Extract metadata UUID (may override the one from _recover_or_create_uuid if XML exists)
            uuid_elem = root_elem.find(
                ".//{"
                + NAMESPACES["mdb"]
                + "}metadataIdentifier/{"
                + NAMESPACES["mcc"]
                + "}MD_Identifier/{"
                + NAMESPACES["mcc"]
                + "}code/{"
                + NAMESPACES["gco"]
                + "}CharacterString"
            )
            if uuid_elem is not None and uuid_elem.text:
                self.metadata_uuid = uuid_elem.text
                print(f"[Metadata Dates] Loaded UUID from XML: {self.metadata_uuid}")

            # Find all dateInfo elements
            creation_found = False
            revision_found = False

            for date_info in root_elem.findall(
                ".//{" + NAMESPACES["mdb"] + "}dateInfo/{" + NAMESPACES["cit"] + "}CI_Date"
            ):
                # Get date value
                date_elem = date_info.find("./{" + NAMESPACES["cit"] + "}date/{" + NAMESPACES["gco"] + "}DateTime")
                if date_elem is None:
                    date_elem = date_info.find("./{" + NAMESPACES["cit"] + "}date/{" + NAMESPACES["gco"] + "}Date")

                date_value = date_elem.text if date_elem is not None else None
                if not date_value:
                    continue

                # Get date type
                type_elem = date_info.find(
                    "./{" + NAMESPACES["cit"] + "}dateType/{" + NAMESPACES["cit"] + "}CI_DateTypeCode"
                )
                date_type = type_elem.get("codeListValue") if type_elem is not None else ""

                # Parse and set appropriate date
                try:
                    # Remove 'Z' suffix if present
                    date_str = date_value.rstrip("Z")
                    dt = QDateTime.fromString(date_str, Qt.ISODate)

                    if date_type == "creation" and not creation_found:
                        self.metadata_creation_date = dt
                        creation_found = True
                        print(f"[Metadata Dates] Loaded creation date from XML: {date_value}")
                    elif date_type == "revision" and not revision_found:
                        self.metadata_revision_date = dt
                        revision_found = True
                        print(f"[Metadata Dates] Loaded revision date from XML: {date_value}")
                except:
                    pass

        except Exception as e:
            print(f"Error extracting metadata dates: {e}")

    def _extract_subtopic_from_xml(self, identification_elem) -> None:
        """Extract subtopic category from eCH-0271 specific element.

        Args:
            identification_elem: MD_DataIdentification element
        """
        try:
            if identification_elem is None:
                return

            subtopic_elem = identification_elem.find(
                ".//{" + NAMESPACES["che"] + "}subTopicCategory/{" + NAMESPACES["che"] + "}CHE_MD_SubTopicCategoryCode"
            )
            if subtopic_elem is not None and subtopic_elem.get("codeListValue"):
                code = subtopic_elem.get("codeListValue")
                index = self.subtopic_category.findData(code)
                if index >= 0:
                    self.subtopic_category.setCurrentIndex(index)

        except Exception as e:
            print(f"Error extracting subtopic category: {e}")

    def _extract_contacts_by_role_from_xml(self, identification_elem, root_elem) -> None:
        """Extract contacts (POC and Owner) by their role attribute.

        Both POC and Owner are stored as pointOfContact elements, differentiated by role:
        - mri:pointOfContact with CI_RoleCode='pointOfContact' -> POC (take first)
        - mri:pointOfContact with CI_RoleCode='owner' -> Owner (take first)

        Args:
            identification_elem: MD_DataIdentification element
            root_elem: Root XML element (for metadata contact)
        """
        try:
            if identification_elem is None:
                return

            poc_found = False
            owner_found = False

            # Find all pointOfContact elements
            for poc_elem in identification_elem.findall(
                ".//{" + NAMESPACES["mri"] + "}pointOfContact/{" + NAMESPACES["cit"] + "}CI_Responsibility"
            ):
                # Get the role
                role_elem = poc_elem.find("./{" + NAMESPACES["cit"] + "}role/{" + NAMESPACES["cit"] + "}CI_RoleCode")
                role = role_elem.get("codeListValue") if role_elem is not None else ""

                # Extract based on role - take first of each type
                if role == "pointOfContact" and not poc_found:
                    self._extract_ci_responsibility_from_xml(poc_elem, "poc")
                    poc_found = True
                    print(f"[Extract Contacts] Found POC (role='pointOfContact')")
                elif role == "owner" and not owner_found:
                    self._extract_ci_responsibility_from_xml(poc_elem, "owner")
                    owner_found = True
                    print(f"[Extract Contacts] Found Owner (role='owner')")

        except Exception as e:
            print(f"Error extracting contacts by role: {e}")

    def _extract_text_from_pt_freetext_or_string(self, element) -> str:
        """Extract text from PT_FreeText or CharacterString element.

        First tries to get CharacterString (fallback value), then PT_FreeText with
        locale preference: DE (German), then first non-empty locale.

        Args:
            element: XML element that may contain PT_FreeText or CharacterString

        Returns:
            Extracted text, or empty string if not found
        """
        if element is None:
            return ""

        # First, try to get from PT_FreeText with language preference
        # Look for PT_FreeText containing LocalisedCharacterString
        free_text = element.find("./{" + NAMESPACES["lan"] + "}PT_FreeText")
        if free_text is not None:
            # Try DE first, then EN, then first non-empty
            for locale_code in ["DE", "EN", "FR", "IT", "RM"]:
                for text_group in free_text.findall("./{" + NAMESPACES["lan"] + "}textGroup"):
                    loc_string = text_group.find("./{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                    if loc_string is not None:
                        locale = loc_string.get("locale", "").lstrip("#")
                        if locale == locale_code and loc_string.text:
                            return loc_string.text

            # If no preferred locale found, take first non-empty
            for text_group in free_text.findall("./{" + NAMESPACES["lan"] + "}textGroup"):
                loc_string = text_group.find("./{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                if loc_string is not None and loc_string.text:
                    return loc_string.text

        # Fallback to CharacterString
        char_string = element.find("./{" + NAMESPACES["gco"] + "}CharacterString")
        if char_string is not None and char_string.text:
            return char_string.text

        return ""

    def _extract_ci_responsibility_from_xml(self, ci_resp_elem, contact_type: str) -> None:
        """Extract CI_Responsibility data from XML element and populate form.

        Extracts multilingual data for organization and individual names.

        Args:
            ci_resp_elem: XML element containing CI_Responsibility
            contact_type: 'metadata', 'poc', or 'owner'
        """
        try:
            # Extract individual name (can be PT_FreeText or simple CharacterString)
            individual_elem = ci_resp_elem.find(
                ".//{"
                + NAMESPACES["cit"]
                + "}individual/{"
                + NAMESPACES["cit"]
                + "}CI_Individual/{"
                + NAMESPACES["cit"]
                + "}name"
            )
            print(f"[Extract CI_Responsibility] {contact_type}: individual_elem found = {individual_elem is not None}")
            individual_name = (
                self._extract_text_from_pt_freetext_or_string(individual_elem) if individual_elem is not None else ""
            )
            print(f"[Extract CI_Responsibility] {contact_type}: individual_name = '{individual_name}'")

            # Extract organization name with multilingual support
            # Can be in che:CHE_CI_Organisation directly under party, or under cit:organisation
            org_name_elem = None

            # First try: organisation element with CHE_CI_Organisation
            org_name_elem = ci_resp_elem.find(
                ".//{"
                + NAMESPACES["cit"]
                + "}organisation/{http://geocat.ch/che}CHE_CI_Organisation/{"
                + NAMESPACES["cit"]
                + "}name"
            )

            # Second try: CHE_CI_Organisation directly under party
            if org_name_elem is None:
                org_name_elem = ci_resp_elem.find(
                    ".//{http://geocat.ch/che}CHE_CI_Organisation/{" + NAMESPACES["cit"] + "}name"
                )

            # Third try: standard CI_Organisation
            if org_name_elem is None:
                org_name_elem = ci_resp_elem.find(
                    ".//{" + NAMESPACES["cit"] + "}CI_Organisation/{" + NAMESPACES["cit"] + "}name"
                )

            org_name = self._extract_text_from_pt_freetext_or_string(org_name_elem) if org_name_elem is not None else ""

            # Extract multilingual organization names from PT_FreeText if available
            multilingual_org = {}
            if org_name_elem is not None:
                free_text = org_name_elem.find("./{" + NAMESPACES["lan"] + "}PT_FreeText")
                if free_text is not None:
                    for text_group in free_text.findall("./{" + NAMESPACES["lan"] + "}textGroup"):
                        loc_string = text_group.find("./{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                        if loc_string is not None and loc_string.text:
                            locale = loc_string.get("locale", "").lstrip("#")
                            if locale:
                                multilingual_org[locale] = loc_string.text

            # Extract email
            email_elem = ci_resp_elem.find(
                ".//{"
                + NAMESPACES["cit"]
                + "}contactInfo/{"
                + NAMESPACES["cit"]
                + "}CI_Contact/{"
                + NAMESPACES["cit"]
                + "}address/{"
                + NAMESPACES["cit"]
                + "}CI_Address/{"
                + NAMESPACES["cit"]
                + "}electronicMailAddress/{"
                + NAMESPACES["gco"]
                + "}CharacterString"
            )
            email = email_elem.text if email_elem is not None else ""

            # Set fields based on contact type
            if contact_type == "metadata":
                print(
                    f"[Extract CI_Responsibility] metadata: Setting fields - name='{individual_name}', org='{org_name}', email='{email}'"
                )
                if individual_name:
                    self.metadata_contact_name.setText(individual_name)
                    print(f"[Extract CI_Responsibility] metadata: Set name field to '{individual_name}'")
                if org_name:
                    self.metadata_contact_org.setText(org_name)
                    print(f"[Extract CI_Responsibility] metadata: Set org field to '{org_name}'")
                if email:
                    self.metadata_contact_email.setText(email)
                    print(f"[Extract CI_Responsibility] metadata: Set email field to '{email}'")
            elif contact_type == "poc":
                print(
                    f"[Extract CI_Responsibility] poc: Setting fields - name='{individual_name}', org='{org_name}', email='{email}'"
                )
                if individual_name:
                    self.resource_poc_name.setText(individual_name)
                if org_name:
                    self.resource_poc_org.setText(org_name)
                if email:
                    self.resource_poc_email.setText(email)
                # Store multilingual data
                if multilingual_org:
                    self.resource_poc_multilingual_org = multilingual_org
            elif contact_type == "owner":
                print(
                    f"[Extract CI_Responsibility] owner: Setting fields - name='{individual_name}', org='{org_name}', email='{email}'"
                )
                if individual_name:
                    self.resource_owner_name.setText(individual_name)
                if org_name:
                    self.resource_owner_org.setText(org_name)
                if email:
                    self.resource_owner_email.setText(email)
                # Store multilingual data
                if multilingual_org:
                    self.resource_owner_multilingual_org = multilingual_org

            # Log extraction
            print(
                f"[Extract CI_Responsibility] {contact_type}: name='{individual_name}', org='{org_name}', email='{email}'"
            )

        except Exception as e:
            print(f"Error extracting CI_Responsibility: {e}")
            import traceback

            traceback.print_exc()

    def _extract_keywords_from_xml(self, identification_elem) -> None:
        """Extract keywords from descriptiveKeywords/MD_Keywords.

        Args:
            identification_elem: MD_DataIdentification element
        """
        try:
            if identification_elem is None:
                return

            # Clear existing keywords
            self.selected_keywords = []
            while self.keywords_table.rowCount() > 0:
                self.keywords_table.removeRow(0)

            # Find all descriptiveKeywords groups
            for kw_group in identification_elem.findall(
                ".//{" + NAMESPACES["mri"] + "}descriptiveKeywords/{" + NAMESPACES["mri"] + "}MD_Keywords"
            ):
                # Extract thesaurus name
                thesaurus_name = ""
                thesaurus_elem = kw_group.find(
                    ".//{"
                    + NAMESPACES["mri"]
                    + "}thesaurusName/{"
                    + NAMESPACES["cit"]
                    + "}CI_Citation/{"
                    + NAMESPACES["cit"]
                    + "}title/{"
                    + NAMESPACES["gcx"]
                    + "}Anchor"
                )
                if thesaurus_elem is not None and thesaurus_elem.text:
                    thesaurus_name = thesaurus_elem.text

                # Extract keyword type
                kw_type = ""
                type_elem = kw_group.find(
                    ".//{" + NAMESPACES["mri"] + "}type/{" + NAMESPACES["mri"] + "}MD_KeywordTypeCode"
                )
                if type_elem is not None and type_elem.get("codeListValue"):
                    kw_type = type_elem.get("codeListValue")

                # Extract all keywords
                for kw_elem in kw_group.findall(".//{" + NAMESPACES["mri"] + "}keyword"):
                    # Get default value from CharacterString
                    default_val = kw_elem.find("./{" + NAMESPACES["gco"] + "}CharacterString")
                    default_text = default_val.text if default_val is not None else ""

                    # Extract multilingual values
                    labels = {}
                    free_text = kw_elem.find(".//{" + NAMESPACES["lan"] + "}PT_FreeText")
                    if free_text is not None:
                        for text_group in free_text.findall(".//{" + NAMESPACES["lan"] + "}textGroup"):
                            localized = text_group.find(".//{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if locale and localized.text:
                                    labels[locale.lower()] = localized.text

                    # Add default language if not present
                    if "de" not in labels and default_text:
                        labels["de"] = default_text

                    # Add to keywords list
                    if labels:
                        kw_data = {
                            "labels": labels,
                            "type": kw_type,
                            "thesaurus": thesaurus_name,
                            "thesaurus_key": thesaurus_name,
                        }
                        self.selected_keywords.append(kw_data)

                        # Add row to table
                        row = self.keywords_table.rowCount()
                        self.keywords_table.insertRow(row)

                        # Add cells for each language
                        for col, lang in enumerate(["de", "fr", "it", "en", "rm"]):
                            text = labels.get(lang, "")
                            cell = QTableWidgetItem(text)
                            self.keywords_table.setItem(row, col, cell)

                        # Add type column
                        type_cell = QTableWidgetItem(kw_type)
                        self.keywords_table.setItem(row, 5, type_cell)

                        # Add thesaurus column
                        thesaurus_cell = QTableWidgetItem(thesaurus_name)
                        self.keywords_table.setItem(row, 6, thesaurus_cell)

        except Exception as e:
            print(f"Error extracting keywords: {e}")

    def _extract_legal_constraints_from_xml(self, identification_elem) -> None:
        """Extract legal constraints from resourceConstraints/MD_LegalConstraints.

        Args:
            identification_elem: MD_DataIdentification element
        """
        try:
            if identification_elem is None:
                return

            # Find legal constraints
            legal_elem = identification_elem.find(
                ".//{" + NAMESPACES["mco"] + "}MD_LegalConstraints/{" + NAMESPACES["mco"] + "}otherConstraints"
            )
            if legal_elem is not None:
                # Try to get the anchor text
                anchor = legal_elem.find(".//{" + NAMESPACES["gcx"] + "}Anchor")
                if anchor is not None and anchor.text:
                    # Find matching index in combo box
                    for i in range(self.legal_constraint.count()):
                        if self.legal_constraint.itemText(i) == anchor.text:
                            self.legal_constraint.setCurrentIndex(i)
                            break

        except Exception as e:
            print(f"Error extracting legal constraints: {e}")

    def _extract_associated_resources_from_xml(self, identification_elem) -> None:
        """Extract associated resources from associatedResource/MD_AssociatedResource.

        Args:
            identification_elem: MD_DataIdentification element
        """
        try:
            if identification_elem is None:
                return

            # Clear existing rows
            while self.associated_table.rowCount() > 0:
                self.associated_table.removeRow(0)

            # Find all associated resources
            for assoc in identification_elem.findall(
                ".//{" + NAMESPACES["mri"] + "}associatedResource/{" + NAMESPACES["mri"] + "}MD_AssociatedResource"
            ):
                # Extract title (multilingual)
                title_values = ["", "", "", "", ""]  # for DE, FR, IT, EN, RM
                name_elem = assoc.find(
                    ".//{"
                    + NAMESPACES["mri"]
                    + "}name/{"
                    + NAMESPACES["cit"]
                    + "}CI_Citation/{"
                    + NAMESPACES["cit"]
                    + "}title"
                )
                if name_elem is not None:
                    # Get default value
                    default_val = name_elem.find("./{" + NAMESPACES["gco"] + "}CharacterString")
                    if default_val is not None and default_val.text:
                        title_values[0] = default_val.text  # DE

                    # Get multilingual values
                    free_text = name_elem.find(".//{" + NAMESPACES["lan"] + "}PT_FreeText")
                    if free_text is not None:
                        lang_map = {"FR": 1, "IT": 2, "EN": 3, "RM": 4}
                        for text_group in free_text.findall(".//{" + NAMESPACES["lan"] + "}textGroup"):
                            localized = text_group.find(".//{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if locale in lang_map and localized.text:
                                    title_values[lang_map[locale]] = localized.text

                # Extract association type
                assoc_type = ""
                type_elem = assoc.find(
                    ".//{" + NAMESPACES["mri"] + "}associationType/{" + NAMESPACES["mri"] + "}DS_AssociationTypeCode"
                )
                if type_elem is not None and type_elem.get("codeListValue"):
                    assoc_type = type_elem.get("codeListValue")

                # Add row
                if any(title_values) or assoc_type:
                    row = self.associated_table.rowCount()
                    self.associated_table.insertRow(row)

                    # Add title columns
                    for col, text in enumerate(title_values):
                        cell = QTableWidgetItem(text)
                        self.associated_table.setItem(row, col, cell)

                    # Add type as combo box
                    combo = QComboBox()
                    # Populate combo with association type codes
                    for code in ASSOCIATION_TYPES_CODES:
                        label = self.translation_manager.translate("associationTypes", code, code)
                        combo.addItem(label, code)
                    self.associated_table.setCellWidget(row, 5, combo)

                    # Set combo value
                    if assoc_type:
                        for i in range(combo.count()):
                            if combo.itemData(i) == assoc_type:
                                combo.setCurrentIndex(i)
                                break

        except Exception as e:
            print(f"Error extracting associated resources: {e}")

    def _extract_online_resources_from_xml(self, root_elem) -> None:
        """Extract online resources from distribution/MD_Distribution/transferOptions/MD_DigitalTransferOptions/onLine.

        Args:
            root_elem: Root XML element
        """
        try:
            if root_elem is None:
                return

            # Clear existing rows
            while self.online_table.rowCount() > 0:
                self.online_table.removeRow(0)

            # Find all online resources
            for online_res in root_elem.findall(
                ".//{" + NAMESPACES["mrd"] + "}onLine/{" + NAMESPACES["cit"] + "}CI_OnlineResource"
            ):
                # Extract URL
                url = ""
                linkage = online_res.find(
                    ".//{" + NAMESPACES["cit"] + "}linkage/{" + NAMESPACES["gco"] + "}CharacterString"
                )
                if linkage is not None and linkage.text:
                    url = linkage.text

                # Extract protocol
                protocol = ""
                proto_elem = online_res.find(
                    ".//{" + NAMESPACES["cit"] + "}protocol/{" + NAMESPACES["gco"] + "}CharacterString"
                )
                if proto_elem is not None and proto_elem.text:
                    protocol = proto_elem.text

                # Extract name (multilingual: DE, FR, IT, EN)
                name_de = ""
                name_fr = ""
                name_it = ""
                name_en = ""
                name_elem = online_res.find(".//{" + NAMESPACES["cit"] + "}name")
                if name_elem is not None:
                    # Get default value (usually DE)
                    default_val = name_elem.find("./{" + NAMESPACES["gco"] + "}CharacterString")
                    if default_val is not None and default_val.text:
                        name_de = default_val.text

                    # Get multilingual values
                    free_text = name_elem.find(".//{" + NAMESPACES["lan"] + "}PT_FreeText")
                    if free_text is not None:
                        for text_group in free_text.findall(".//{" + NAMESPACES["lan"] + "}textGroup"):
                            localized = text_group.find(".//{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if localized.text:
                                    if locale == "DE":
                                        name_de = localized.text
                                    elif locale == "FR":
                                        name_fr = localized.text
                                    elif locale == "IT":
                                        name_it = localized.text
                                    elif locale == "EN":
                                        name_en = localized.text

                # Extract description (multilingual: DE, FR, IT, EN)
                desc_de = ""
                desc_fr = ""
                desc_it = ""
                desc_en = ""
                desc_elem = online_res.find(".//{" + NAMESPACES["cit"] + "}description")
                if desc_elem is not None:
                    # Get default value (usually DE)
                    default_val = desc_elem.find("./{" + NAMESPACES["gco"] + "}CharacterString")
                    if default_val is not None and default_val.text:
                        desc_de = default_val.text

                    # Get multilingual values
                    free_text = desc_elem.find(".//{" + NAMESPACES["lan"] + "}PT_FreeText")
                    if free_text is not None:
                        for text_group in free_text.findall(".//{" + NAMESPACES["lan"] + "}textGroup"):
                            localized = text_group.find(".//{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                            if localized is not None:
                                locale = localized.get("locale", "").lstrip("#").upper()
                                if localized.text:
                                    if locale == "DE":
                                        desc_de = localized.text
                                    elif locale == "FR":
                                        desc_fr = localized.text
                                    elif locale == "IT":
                                        desc_it = localized.text
                                    elif locale == "EN":
                                        desc_en = localized.text

                # Extract function
                function = ""
                func_elem = online_res.find(
                    ".//{" + NAMESPACES["cit"] + "}function/{" + NAMESPACES["cit"] + "}CI_OnLineFunctionCode"
                )
                if func_elem is not None and func_elem.get("codeListValue"):
                    function = func_elem.get("codeListValue")

                # Add row
                if (
                    url
                    or protocol
                    or name_de
                    or name_fr
                    or name_it
                    or name_en
                    or desc_de
                    or desc_fr
                    or desc_it
                    or desc_en
                    or function
                ):
                    row = self.online_table.rowCount()
                    self.online_table.insertRow(row)

                    # Add columns: URL, Protocol, Name DE, Name FR, Name IT, Name EN, Desc DE, Desc FR, Desc IT, Desc EN, Function
                    self.online_table.setItem(row, 0, QTableWidgetItem(url))
                    self.online_table.setItem(row, 1, QTableWidgetItem(protocol))
                    self.online_table.setItem(row, 2, QTableWidgetItem(name_de))
                    self.online_table.setItem(row, 3, QTableWidgetItem(name_fr))
                    self.online_table.setItem(row, 4, QTableWidgetItem(name_it))
                    self.online_table.setItem(row, 5, QTableWidgetItem(name_en))
                    self.online_table.setItem(row, 6, QTableWidgetItem(desc_de))
                    self.online_table.setItem(row, 7, QTableWidgetItem(desc_fr))
                    self.online_table.setItem(row, 8, QTableWidgetItem(desc_it))
                    self.online_table.setItem(row, 9, QTableWidgetItem(desc_en))
                    self.online_table.setItem(row, 10, QTableWidgetItem(function))

        except Exception as e:
            print(f"Error extracting online resources: {e}")

    def _extract_basic_geodata_from_xml(self, root_elem) -> None:
        """Extract basic geodata information.

        Args:
            root_elem: Root XML element
        """
        try:
            if root_elem is None:
                return

            # Find basicGeodata to check if it's true
            basic_geodata_elem = root_elem.find(
                ".//{" + NAMESPACES["che"] + "}basicGeodata/{" + NAMESPACES["gco"] + "}Boolean"
            )
            if basic_geodata_elem is not None and basic_geodata_elem.text == "true":
                self.basic_geodata.setChecked(True)

            # Find basicGeodataID (not basicGeodataIdentifier)
            basic_id_elem = root_elem.find(
                ".//{" + NAMESPACES["che"] + "}basicGeodataID/{" + NAMESPACES["gco"] + "}CharacterString"
            )
            if basic_id_elem is not None and basic_id_elem.text:
                self.basic_geodata_id.setText(basic_id_elem.text)

            # Find basicGeodataLegalLevel
            basic_level_elem = root_elem.find(
                ".//{" + NAMESPACES["che"] + "}basicGeodataLegalLevel/{" + NAMESPACES["che"] + "}CHE_MD_LevelCode"
            )
            if basic_level_elem is not None and basic_level_elem.get("codeListValue"):
                code = basic_level_elem.get("codeListValue")
                index = self.basic_geodata_level.findData(code)
                if index >= 0:
                    self.basic_geodata_level.setCurrentIndex(index)

        except Exception as e:
            print(f"Error extracting basic geodata: {e}")

    def _add_keyword_row(self, keyword: str, vocabulary: str = "default") -> None:
        """Add a keyword row to the keywords table.

        Args:
            keyword: Keyword text
            vocabulary: Vocabulary name
        """
        try:
            row = self.keywords_table.rowCount()
            self.keywords_table.insertRow(row)

            # Set cells (keyword, vocabulary, language, etc.)
            keyword_item = QTableWidgetItem(keyword)
            vocab_item = QTableWidgetItem(vocabulary)
            lang_item = QTableWidgetItem("DE")

            self.keywords_table.setItem(row, 0, keyword_item)  # keyword
            self.keywords_table.setItem(row, 1, vocab_item)  # vocabulary
            self.keywords_table.setItem(row, 2, lang_item)  # language

        except Exception as e:
            print(f"Error adding keyword row: {e}")

    def _extract_extent_from_xml(self, root_elem) -> None:
        """Extract extent information from XML and populate the form.

        Args:
            root_elem: Root XML element
        """
        try:
            if root_elem is None:
                return

            # Find the EX_Extent element
            ex_extent = root_elem.find(".//{" + NAMESPACES["gex"] + "}EX_Extent")
            if ex_extent is None:
                return

            # Try to extract title from extent description (multilingual, in QGIS language)
            extent_title = self._extract_multilingual_extent_title(ex_extent)

            # If we have a title, this was likely a subtemplate extent - display it
            if extent_title:
                self.extent_title = extent_title
                self.extent_subtemplate_uuid = ex_extent.get("uuid", "")  # Store UUID if available

                # Update the compact info display
                info_text = f"<b>Extent:</b> {self.extent_title}"
                if self.extent_info_label.text() != info_text:
                    self.extent_info_label.setText(info_text)

                print(f"[Extent Load] Restored extent from XML: {extent_title}")
            else:
                # For manual extents, extract coordinates
                bbox_elem = ex_extent.find(".//{" + NAMESPACES["gex"] + "}EX_GeographicBoundingBox")
                if bbox_elem is not None:
                    # Extract coordinates
                    for coord_name, spin_box in [
                        ("westBoundLongitude", self.west),
                        ("eastBoundLongitude", self.east),
                        ("southBoundLatitude", self.south),
                        ("northBoundLatitude", self.north),
                    ]:
                        coord_elem = bbox_elem.find(
                            ".//{" + NAMESPACES["gex"] + "}" + coord_name + "/{" + NAMESPACES["gco"] + "}Decimal"
                        )
                        if coord_elem is not None and coord_elem.text:
                            try:
                                spin_box.setValue(float(coord_elem.text))
                            except (ValueError, TypeError):
                                pass

        except Exception as e:
            print(f"Error extracting extent: {e}")

    def _extract_pt_freetext(self, element, fields_dict) -> None:
        """Extract PT_FreeText multilingual content from XML element.

        Args:
            element: XML element containing PT_FreeText
            fields_dict: Dictionary of language -> field widgets
        """
        try:
            # Try to extract from default CharacterString
            char_string = element.find("./{" + NAMESPACES["gco"] + "}CharacterString")
            if char_string is not None and char_string.text:
                # Put in DE (default) if only one value
                (
                    fields_dict["DE"].setText(char_string.text)
                    if hasattr(fields_dict["DE"], "setText")
                    else fields_dict["DE"].setPlainText(char_string.text)
                )

            # Extract multilingual versions from PT_FreeText
            free_text = element.find("./{" + NAMESPACES["lan"] + "}PT_FreeText")
            if free_text is not None:
                for text_group in free_text.findall("./{" + NAMESPACES["lan"] + "}textGroup"):
                    loc_string = text_group.find("./{" + NAMESPACES["lan"] + "}LocalisedCharacterString")
                    if loc_string is not None:
                        locale = loc_string.get("locale", "").lstrip("#")
                        if locale in fields_dict and loc_string.text:
                            field = fields_dict[locale]
                            if hasattr(field, "setText"):
                                field.setText(loc_string.text)
                            elif hasattr(field, "setPlainText"):
                                field.setPlainText(loc_string.text)

        except Exception as e:
            print(f"Error extracting PT_FreeText: {e}")

    def _clear_form(self) -> None:
        """Clear all form fields."""
        # Clear multilingual fields
        for field in self.title_fields.values():
            if hasattr(field, "setText"):
                field.setText("")
            elif hasattr(field, "setPlainText"):
                field.setPlainText("")

        for field in self.abstract_fields.values():
            if hasattr(field, "setPlainText"):
                field.setPlainText("")

        # Reset dropdowns
        self.topic_category.setCurrentIndex(0)
        self.maintenance_frequency.setCurrentIndex(0)

        # Reset extent display
        self.extent_info_label.setText("-")
        self.extent_title = "-"
        self.extent_change_date = "-"
        self.extent_subtemplate_uuid = None
        self.extent_subtemplate_xml = None

    def save_metadata_to_layer(self) -> bool:
        """Save metadata from form to the QGIS layer.

        Returns:
            True if successful
        """
        if not self.layer:
            self._show_warning("errorTitle", "noLayerAvailable")
            return False

        try:
            # Validate form data
            if not self.validate():
                return False

            # Generate eCH-0271 XML
            xml_root = self.build_xml()
            xml_string = ET.tostring(xml_root, encoding="unicode")

            # Save to layer
            if self.metadata_manager.save_metadata_xml(xml_string):
                # Also update QGIS native metadata
                metadata_dict = {
                    "title": {
                        lang: field.text() for lang, field in self.title_fields.items() if hasattr(field, "text")
                    },
                    "abstract": {
                        lang: field.toPlainText()
                        for lang, field in self.abstract_fields.items()
                        if hasattr(field, "toPlainText")
                    },
                }
                self.metadata_manager.update_qgis_metadata(metadata_dict)

                self._show_info("successTitle", "metadataSavedToLayer")
                return True
            else:
                self._show_error("saveErrorTitle", "saveErrorMsg", exc="Unknown error")
                return False

        except Exception as e:
            self._show_error("saveErrorTitle", "saveErrorMsg", exc=str(e))
            return False

    def _on_geocat_login_clicked(self):
        """Handle geocat login button click."""
        dialog = GeoNetworkLoginDialog(self)
        dialog.login_successful.connect(self._on_geocat_login_successful)
        dialog.login_failed.connect(self._on_geocat_login_failed)

        if dialog.exec_() == QDialog.Accepted:
            # Get the authenticated service from dialog
            self.geonetwork_service = dialog.get_geonetwork_service()
            if self.geonetwork_service.is_authenticated():
                self._update_geocat_status(True)

    def _on_geocat_login_successful(self, message: str):
        """Handle successful geocat login."""
        user_info = self.geonetwork_service.get_user_info()
        self.geocat_username = user_info.get("username", "Unknown") if user_info else "Unknown"
        self.geocat_logged_in = True
        self._update_geocat_status(True)

        self._show_info_with_message(self.translation_manager.get_ui_string("geocatConnectionStatus"), message)

    def _on_geocat_login_failed(self, message: str):
        """Handle failed geocat login."""
        self.geocat_logged_in = False
        self._update_geocat_status(False)
        self._show_error_with_message(self.translation_manager.get_ui_string("geocatConnectionStatus"), message)

    def _update_geocat_status(self, logged_in: bool):
        """Update geocat button states based on login status."""
        if logged_in:
            self.geocat_login_button.setText(
                f"{self.translation_manager.get_ui_string('geocatLogout')} ({self.geocat_username})"
            )
            self.geocat_push_button.setEnabled(True)
        else:
            self.geocat_login_button.setText(self.translation_manager.get_ui_string("loginGeocat"))
            self.geocat_push_button.setEnabled(False)

    def _generate_xml_in_memory(self) -> tuple:
        """Generate XML in memory without file dialog.

        Returns:
            Tuple of (xml_bytes: bytes or None, temp_path: str or None)
        """
        if not self.validate():
            return None, None

        try:
            # Build XML
            xml_root = self.build_xml()
            xml_bytes = ET.tostring(xml_root, encoding="utf-8", xml_declaration=True)

            # Validate XSD
            valid, validation_msg = self.validate_against_xsd(xml_bytes)
            if not valid:
                reply = QMessageBox.warning(
                    self,
                    self.translation_manager.get_message("xsdValidationFailed"),
                    validation_msg,
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply != QMessageBox.Yes:
                    return None, None

            # Save to temporary file
            import tempfile

            temp_fd, temp_path = tempfile.mkstemp(suffix=".xml", prefix="ech0271_")
            os.write(temp_fd, xml_bytes)
            os.close(temp_fd)

            return xml_bytes, temp_path

        except Exception as e:
            self._show_error("exportErrorTitle", "exportErrorTitle")
            return None, None

    def _on_geocat_push_clicked(self):
        """Handle push to geocat button click."""
        if not self.geocat_logged_in:
            self._show_warning_with_message(
                self.translation_manager.get_ui_string("geocatConnectionStatus"),
                self.translation_manager.get_ui_string("geocatLoginRequired"),
            )
            return

        # Generate XML in memory
        xml_bytes, temp_path = self._generate_xml_in_memory()
        if not temp_path:
            return

        try:
            # Show upload dialog
            upload_dialog = GeoNetworkUploadDialog(self.geonetwork_service, temp_path, self)
            upload_dialog.upload_successful.connect(
                lambda msg, data: self._on_geocat_upload_successful(msg, data, temp_path)
            )
            upload_dialog.upload_failed.connect(lambda msg: self._on_geocat_upload_failed(msg, temp_path))

            upload_dialog.exec_()

        except Exception as e:
            self._show_error("exportErrorTitle", "exportErrorTitle")
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def _on_geocat_upload_successful(self, message: str, response_data: dict, temp_path: str):
        """Handle successful geocat upload."""
        # Clean up temporary file
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass

    def _on_geocat_upload_failed(self, message: str, temp_path: str):
        """Handle failed geocat upload."""
        # Clean up temporary file
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except Exception:
            pass

    def open_help(self) -> None:
        """Open help in browser - geocat standards and models page."""
        help_url = "https://info.geocat.ch/fr/normes-et-modeles"
        try:
            # Try different methods to open URL
            # Method 1: Try QgsGui.openBrowser (QGIS 3.26+)
            try:
                from qgis.gui import QgsGui

                if hasattr(QgsGui, "openBrowser"):
                    QgsGui.openBrowser(help_url)
                    return
            except (ImportError, AttributeError):
                pass

            # Method 2: Try QDesktopServices
            try:
                from qgis.PyQt.QtCore import QUrl
                from qgis.PyQt.QtGui import QDesktopServices

                QDesktopServices.openUrl(QUrl(help_url))
                return
            except (ImportError, AttributeError):
                pass

            # Method 3: Try webbrowser module
            try:
                import webbrowser

                webbrowser.open(help_url, new=2)
                return
            except Exception:
                pass

            # If all methods fail, show error
            raise RuntimeError("No browser available")

        except Exception as e:
            self._show_warning("helpOpenErrorTitle", "helpOpenErrorMsg", exc=str(e))
