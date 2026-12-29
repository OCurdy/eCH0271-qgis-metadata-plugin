"""Tabbed metadata dialog and eCH-0271 XML exporter."""

import json
import logging
import os
from xml.etree import ElementTree as ET

from qgis.PyQt import uic
from qgis.PyQt.QtCore import Qt, QDateTime
from qgis.PyQt.QtGui import QPixmap
from qgis.PyQt.QtWidgets import (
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
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsProject,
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
    BASIC_GEODATA_LEVELS,
)
from .config.managers import (
    ThesaurusManager,
    ContactManager,
    TranslationManager,
    LayerMetadataManager,
    CredentialsManager,
    ExtentManager,
    KeywordManager,
    TopicCategoryManager,
    FormPopulationManager,
    FeatureCatalogueManager,
    MetadataExportManager,
    GeocatWorkflowManager,
    FormStateManager,
)
from .config.ui.dialog_helpers import DialogUIHelper
from .config.xml import MetadataXmlBuilder, XMLHelper, validate_xml_against_ech0271_xsd
from .config.ui.keywords_search_widget import KeywordsSearchWidget
from .config.api.subtemplates_service import SubtemplatesService
from .config.ui.extents_search_widget import ExtentsSearchWidget
from .config.api.geonetwork_service import GeoNetworkService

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

        # Initialize logger
        self.logger = logging.getLogger("eCH0271Dialog")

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
            all_layers = QgsProject.instance().mapLayers().values()
            raster_vector_layers = [
                l for l in all_layers if hasattr(l, "source")
            ]  # Filter to data layers

            if len(raster_vector_layers) > 1:
                # Multiple layers: show selection dialog
                dialog = QDialog(parent)
                # Use translation if available, else default to English
                select_layer_text = (
                    translation_manager.get_ui_string("select_layer")
                    if translation_manager
                    else "Select layer"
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
                    "Cancel"
                    if not translation_manager
                    else translation_manager.get_ui_string("close_button", "Cancel")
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
            # Fallback: create and configure if not provided
            plugin_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.translation_manager = TranslationManager(plugin_dir)
            self.translation_manager.detect_qgis_language()
        else:
            # Use the provided translation manager (already configured by plugin)
            self.translation_manager = translation_manager

        # Initialize geocat services
        self.geonetwork_service = GeoNetworkService()
        self.subtemplates_service = SubtemplatesService()
        self.credentials_manager = CredentialsManager()
        self.geocat_logged_in = False
        self.geocat_username = None

        # Initialize thesaurus manager
        plugin_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.thesaurus_manager = ThesaurusManager(plugin_dir)

        # Initialize contact manager
        self.contact_manager = ContactManager(
            translation_manager=self.translation_manager,
            subtemplates_service=self.subtemplates_service,
        )

        # Initialize domain-specific managers (Phase 1-5 refactoring)
        self.ui_helper = DialogUIHelper(self.translation_manager, self)
        self.xml_helper = XMLHelper(self.q)
        self.extent_manager = ExtentManager(
            self.xml_helper,
            self.translation_manager,
            subtemplates_service=self.subtemplates_service,
        )
        self.keyword_manager = KeywordManager(self.q)
        self.topic_category_manager = TopicCategoryManager(self.translation_manager)
        self.feature_catalogue_manager = FeatureCatalogueManager()
        self.metadata_export_manager = MetadataExportManager(
            feature_catalogue_manager=self.feature_catalogue_manager,
            translation_manager=self.translation_manager,
            logger=self.logger,
        )
        self.geocat_workflow_manager = GeocatWorkflowManager()
        self.form_state_manager = FormStateManager()
        self.metadata_xml_builder = MetadataXmlBuilder()

        # Initialize internal metadata tracking (not user-editable)
        # Use intelligent UUID recovery: check QGIS native metadata first, then XML, then generate new
        self.metadata_uuid = self.metadata_manager.recover_or_create_uuid()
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
            0, self.translation_manager.translate_ui("formLabels", "tabDescription", "Description")
        )
        self.tabs.setTabText(
            1, self.translation_manager.translate_ui("formLabels", "tabExtent", "Extent")
        )
        self.tabs.setTabText(
            2,
            self.translation_manager.translate_ui(
                "formLabels", "tabAccess", "Access and resources"
            ),
        )
        self.tabs.setTabText(
            3, self.translation_manager.translate_ui("formLabels", "tabUse", "Information for use")
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        # Add layer info if available
        if self.layer:
            layer_info = self.metadata_manager.get_layer_info()
            layer_info_template = self.translation_manager.get_ui_string(
                "layer_info", "Layer: {name} ({type})"
            )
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

        self.geocat_login_button = QPushButton(
            self.translation_manager.get_ui_string("loginGeocat")
        )
        self.geocat_login_button.clicked.connect(self._on_geocat_login_clicked)
        geocat_buttons_layout.addWidget(self.geocat_login_button)

        self.geocat_push_button = QPushButton(
            self.translation_manager.get_ui_string("pushToGeocat")
        )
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
                FormPopulationManager.populate_form_from_qgis_metadata(self)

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

    def _req_label(self, key, default=None):
        """Return a bold QLabel for a required form field."""
        lbl = QLabel(self._t(key, default))
        font = lbl.font()
        font.setBold(True)
        lbl.setFont(font)
        return lbl

    def _on_topic_category_changed(self):
        """Handle topic category selection change and filter subtopics.

        When the user interactively changes topic, reset subtopic to empty (default_subtopic=None)
        rather than preserving the previous subtopic from a different topic category.
        """
        topic_code = self.topic_category.currentData()
        if topic_code:
            # Pass None to reset subtopic when changing topics interactively
            # (This is different from XML loading, which passes the actual subtopic from the file)
            self.ui_helper.populate_subtopic_for_topic(
                self.subtopic_category, topic_code, default_subtopic=None
            )

    def _scroll_tab(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        scroll.setWidget(page)
        return scroll, page

    def _add_multilingual_fields(self, layout, label, multiline=False, required=False):
        fields = {}
        group = QGroupBox(label)
        if required:
            group.setStyleSheet(
                "QGroupBox { font-weight: bold; } QGroupBox * { font-weight: normal; }"
            )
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
            lang_label = QLabel(self.ui_helper.get_language_name(language))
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
        title_label = self.translation_manager.translate_ui(
            "formLabels", "title", "Title (DE/FR/IT/EN/RM)"
        )
        alternate_title_label = self.translation_manager.translate_ui(
            "formLabels", "alternateTitle", "Alternate title"
        )
        abstract_label = self.translation_manager.translate_ui("formLabels", "abstract", "Abstract")

        self.title_fields = self._add_multilingual_fields(layout, title_label, required=True)
        self.alternate_title_fields = self._add_multilingual_fields(layout, alternate_title_label)
        self.abstract_fields = self._add_multilingual_fields(
            layout, abstract_label, multiline=True, required=True
        )

        form = QFormLayout()
        self.resource_creation_date = QDateTimeEdit()
        self.resource_creation_date.setCalendarPopup(True)
        self.resource_creation_date.setDisplayFormat("yyyy-MM-dd")
        self.resource_creation_date.setDateTime(QDateTime.currentDateTime())

        self.resource_revision_date = QDateTimeEdit()
        self.resource_revision_date.setCalendarPopup(True)
        self.resource_revision_date.setDisplayFormat("yyyy-MM-dd")
        self.resource_revision_date.setDateTime(QDateTime.currentDateTime())

        self.status = QComboBox()
        self.ui_helper.populate_combobox_with_translations(
            self.status, "progressCodes", PROGRESS_CODES
        )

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
        self.ui_helper.populate_combobox_with_translations(
            self.topic_category, "topicCategories", TOPIC_CATEGORIES_CODES
        )
        self.subtopic_category = QComboBox()
        self.ui_helper.populate_combobox_with_translations(
            self.subtopic_category, "subtopicCategories", SUBTOPIC_CATEGORIES_CODES
        )

        # Connect topic category change to update subtopic options and initialize subtopics
        self.topic_category.currentIndexChanged.connect(self._on_topic_category_changed)
        # Initialize subtopic options based on first selected topic
        if self.topic_category.count() > 0:
            topic_code = self.topic_category.itemData(0)
            if topic_code:
                self.ui_helper.populate_subtopic_for_topic(self.subtopic_category, topic_code)

        form.addRow(
            self._req_label("resourceCreationDate", "Date of creation"), self.resource_creation_date
        )
        form.addRow(self._t("resourceRevisionDate", "Date of update"), self.resource_revision_date)
        form.addRow(self._t("status", "Status"), self.status)
        form.addRow(
            self._req_label("resourceLocale", "Resource locale"), self.default_resource_locale
        )
        form.addRow(self._req_label("topicCategory", "Topic category"), self.topic_category)
        form.addRow(self._t("subtopicCategory", "Sub topic category"), self.subtopic_category)
        layout.addLayout(form)

        # Keywords management section
        keywords_group = QGroupBox(self._t("keywordsFromThesaurus", "Keywords from Thesaurus"))
        keywords_group.setStyleSheet(
            "QGroupBox { font-weight: bold; } QGroupBox * { font-weight: normal; }"
        )
        keywords_layout = QVBoxLayout(keywords_group)

        # GeoNetwork search widget with live API suggestions
        self.geocat_search = KeywordsSearchWidget(translation_manager=self.translation_manager)
        self.geocat_search.keyword_selected.connect(self._on_keyword_selected_from_search)
        keywords_layout.addWidget(self.geocat_search)

        # Selected keywords table (shows multilingues)
        self.keywords_table = QTableWidget(0, 7)
        self.keywords_table.setHorizontalHeaderLabels(
            ["keyword", "DE", "FR", "IT", "EN", "RM", "Thesaurus"]
        )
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
        self.tabs.addTab(scroll, self._t("tabDescription", "Description"))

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
                    subtemplate_mgr = self.subtemplates_service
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
                    subtemplate_mgr = self.subtemplates_service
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
            self._search_contacts_api(
                text, self.metadata_contact_results, self.metadata_contact_info
            )

    def _on_metadata_contact_selected(self, item):
        """Handle metadata contact selection."""
        data_str = item.data(Qt.UserRole)
        if data_str:
            data = json.loads(data_str)
            uuid = data.get("uuid", "")

            # Fetch and store the complete XML from GeoNetwork
            contact_data = None
            if uuid:
                try:
                    subtemplate_mgr = self.subtemplates_service
                    xml_text = subtemplate_mgr.get_subtemplate_xml(uuid)

                    if xml_text:
                        # Store complete XML for later export
                        self.metadata_contact_subtemplate_uuid = uuid
                        self.metadata_contact_subtemplate_xml = xml_text
                        print(
                            f"[Metadata Contact] XML fetched successfully ({len(xml_text)} chars)"
                        )
                        print(f"[Metadata Contact] UUID: {uuid}")

                        # Extract contact data from the full XML
                        try:
                            subtemplate_root = ET.fromstring(xml_text)
                            contact_data = self.contact_manager.extract_ci_responsibility_from_xml(
                                subtemplate_root, "metadata"
                            )
                            print(
                                f"[Metadata Contact] Extracted contact data from XML: name={contact_data.get('individual_name', '')}, org={contact_data.get('organisation', '')}"
                            )
                        except Exception as parse_err:
                            print(f"[Metadata Contact] Warning: Could not parse XML: {parse_err}")
                    else:
                        print(f"[Metadata Contact] Warning: could not fetch XML for UUID {uuid}")
                        self.metadata_contact_subtemplate_uuid = None
                        self.metadata_contact_subtemplate_xml = None
                except Exception as e:
                    print(f"[Metadata Contact] Error fetching XML: {e}")
                    self.metadata_contact_subtemplate_uuid = None
                    self.metadata_contact_subtemplate_xml = None

            # Display contact data with language preference
            if contact_data:
                # Determine the best individual name to display based on QGIS language
                display_name = contact_data.get("individual_name", "") or contact_data.get(
                    "name", ""
                )
                if contact_data.get("multilingual_names"):
                    self.metadata_contact_multilingual = contact_data["multilingual_names"]
                    # Try to get the name in the current QGIS language
                    qgis_lang = (
                        self.translation_manager.get_current_language_code(target_format="iso639-1")
                        if hasattr(self, "translation_manager")
                        else "en"
                    )
                    if qgis_lang in contact_data["multilingual_names"]:
                        display_name = contact_data["multilingual_names"][qgis_lang]
                        print(
                            f"[Metadata Contact] Using {qgis_lang} individual name: {display_name}"
                        )
                    elif "fr" in contact_data["multilingual_names"]:
                        # Fallback to French if QGIS language not found
                        display_name = contact_data["multilingual_names"]["fr"]
                        print(
                            f"[Metadata Contact] Using fallback fr individual name: {display_name}"
                        )

                self.metadata_contact_name.setText(display_name)
                self.metadata_contact_email.setText(contact_data.get("email", ""))

                # Determine the best organisation name to display based on QGIS language
                display_org = contact_data.get("organisation", "")
                if contact_data.get("multilingual_organisation"):
                    self.metadata_contact_multilingual_org = contact_data[
                        "multilingual_organisation"
                    ]
                    qgis_lang = (
                        self.translation_manager.get_current_language_code(target_format="iso639-1")
                        if hasattr(self, "translation_manager")
                        else "en"
                    )
                    if qgis_lang in contact_data["multilingual_organisation"]:
                        display_org = contact_data["multilingual_organisation"][qgis_lang]
                        print(f"[Metadata Contact] Using {qgis_lang} organisation: {display_org}")
                    elif "fr" in contact_data["multilingual_organisation"]:
                        display_org = contact_data["multilingual_organisation"]["fr"]
                        print(f"[Metadata Contact] Using fallback fr organisation: {display_org}")

                self.metadata_contact_org.setText(display_org)
            else:
                # Fallback to old method if XML extraction didn't work
                self.metadata_contact_name.setText(
                    data.get("contact_person", "") or data.get("name", "")
                )
                self.metadata_contact_email.setText(data.get("email", ""))
                self.metadata_contact_org.setText(data.get("org", ""))
                # Store multilingual translations from search results
                self.metadata_contact_multilingual = json.loads(data.get("multilingual", "{}"))
                self.metadata_contact_multilingual_org = json.loads(
                    data.get("multilingual_org", "{}")
                )

            self.metadata_contact_results.clear()
            self.metadata_contact_search.clear()

    def _search_contacts_api(self, search_term, results_widget, info_label):
        """Search for contacts via centralized SubtemplatesService."""
        results_widget.clear()
        info_label.setText("Searching...")

        _, formatted_results, error_msg = self.contact_manager.search_contacts_formatted(
            search_term
        )

        if error_msg:
            info_label.setText(f"⚠ {error_msg}")
            return

        if not formatted_results:
            info_label.setText("No matches found")
            return

        # Populate results widget
        for result in formatted_results:
            results_widget.addItem(self.contact_manager.format_contact_for_listwidget(result))

        # Update info
        info_label.setText(f"{len(formatted_results)} result(s)")

    def _on_extent_selected(self, uuid: str, metadata: dict):
        """Handle extent subtemplate selection from search results.

        Auto-populates extent description and coordinates from selected subtemplate.

        Args:
            uuid: UUID of the selected extent subtemplate
            metadata: Metadata dict containing title, changeDate, source, etc.
        """
        try:
            success = self.extent_manager.process_extent_selection(
                uuid=uuid,
                metadata=metadata,
                description_field=self.extent_description,
                coordinates={
                    "west": self.west,
                    "east": self.east,
                    "south": self.south,
                    "north": self.north,
                },
            )
            if not success:
                self.ui_helper.show_warning(
                    "extentFetchFailedTitle", "extentFetchFailedMsg", uuid=uuid
                )
                return

            self.extent_subtemplate_uuid = self.extent_manager.uuid
            self.extent_subtemplate_xml = self.extent_manager.xml_text
            self.extent_title = self.extent_manager.title
            self.extent_change_date = self.extent_manager.change_date

            info_text = f"<b>Extent:</b> {self.extent_title}"
            if self.extent_change_date:
                info_text += f"<br><b>Modified:</b> {self.extent_change_date}"
            if self.extent_info_label.text() != info_text:
                self.extent_info_label.setText(info_text)

            self.extent_search_widget.setVisible(True)

        except Exception as e:
            print(f"[Extent Selection] Error: {e}")
            self.ui_helper.show_error(
                "extentSelectionErrorTitle", "extentSelectionErrorMsg", exc=str(e)
            )

    def _build_status_tab(self):
        scroll, page = self._scroll_tab()
        layout = QVBoxLayout(page)

        # Regular form for editable fields
        form = QFormLayout()

        layer_crs = "EPSG:2056"
        if self.layer and self.layer.crs() and self.layer.crs().isValid():
            layer_crs = self.layer.crs().authid() or layer_crs
        self.reference_system = QLineEdit(layer_crs)

        form.addRow(self._req_label("referenceSystem", "Reference system"), self.reference_system)
        layout.addLayout(form)

        extent_group = QGroupBox(self._t("extent", "Extent"))
        extent_group.setStyleSheet(
            "QGroupBox { font-weight: bold; } QGroupBox * { font-weight: normal; }"
        )
        extent_layout = QVBoxLayout(extent_group)

        # Description label
        desc_layout = QHBoxLayout()
        desc_label = QLabel(self._t("extentDescription", "Description"))
        self.extent_description = QLineEdit()
        desc_layout.addWidget(desc_label)
        desc_layout.addWidget(self.extent_description, 1)
        extent_layout.addLayout(desc_layout)

        # Extent search widget (always visible for search)
        self.extent_search_widget = ExtentsSearchWidget(
            translation_manager=self.translation_manager,
            subtemplates_service=self.subtemplates_service,
        )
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
        if self.layer:
            extent = self.layer.extent()
            if not extent.isNull():
                source_crs = self.layer.crs()
                target_crs = QgsCoordinateReferenceSystem("EPSG:4326")
                if source_crs and source_crs.isValid():
                    transformed = QgsCoordinateTransform(
                        source_crs,
                        target_crs,
                        QgsProject.instance(),
                    )
                    extent = transformed.transformBoundingBox(extent)
                self.west.setValue(extent.xMinimum())
                self.east.setValue(extent.xMaximum())
                self.south.setValue(extent.yMinimum())
                self.north.setValue(extent.yMaximum())
        else:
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
        self.tabs.addTab(scroll, self._t("tabExtent", "Extent"))

    def _build_access_tab(self):
        """Build the access and resources tab."""
        scroll, page = self._scroll_tab()
        layout = QVBoxLayout(page)

        # Initialize multilingual data-contact storage
        self.resource_poc_multilingual = {}
        self.resource_poc_multilingual_org = {}
        self.resource_poc_contact_person = ""
        self.resource_owner_multilingual = {}
        self.resource_owner_multilingual_org = {}
        self.resource_owner_contact_person = ""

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

        # ===== UPDATE FREQUENCY =====
        self.maintenance_frequency = QComboBox()
        self.ui_helper.populate_combobox_with_translations(
            self.maintenance_frequency, "maintenanceFrequencies", MAINTENANCE_FREQUENCIES_CODES
        )
        update_form = QFormLayout()
        update_form.addRow(
            self._req_label("maintenanceFrequency", "Maintenance and update frequency"),
            self.maintenance_frequency,
        )
        layout.addLayout(update_form)

        # ===== BASIC GEODATA =====
        basic_group = QGroupBox(self._t("basicGeodata", "Basic geodata"))
        basic_layout = QFormLayout(basic_group)
        self.basic_geodata = QCheckBox(
            self.translation_manager.get_ui_string("basic_geodata_label")
        )
        self.basic_geodata_id = QLineEdit()
        self.basic_geodata_level = QComboBox()
        self.ui_helper.populate_combobox_with_translations(
            self.basic_geodata_level,
            "basicGeodataLevels",
            BASIC_GEODATA_LEVELS,
        )
        basic_layout.addRow("", self.basic_geodata)
        basic_layout.addRow(
            self._t("basicGeodataId", "Basic geodata identifier"), self.basic_geodata_id
        )
        basic_layout.addRow(self._t("basicGeodataLevel", "Legal level"), self.basic_geodata_level)
        layout.addWidget(basic_group)

        # ===== DATA CONTACT (POC + OWNER) =====
        data_contact_group = QGroupBox(self._t("dataContact", "Data Contact"))
        data_contact_group.setStyleSheet(
            "QGroupBox { font-weight: bold; } QGroupBox * { font-weight: normal; }"
        )
        data_contact_layout = QVBoxLayout(data_contact_group)
        contact_tabs = QTabWidget()

        poc_widget = QWidget()
        poc_layout = QVBoxLayout(poc_widget)
        self.resource_poc_search = QLineEdit()
        self.resource_poc_search.setPlaceholderText(
            self._t("searchForContacts", "Search for contact (min 2 chars)...")
        )
        self.resource_poc_search.textChanged.connect(self._on_resource_poc_search_changed)
        poc_layout.addWidget(self.resource_poc_search)
        self.resource_poc_results = QListWidget()
        self.resource_poc_results.itemClicked.connect(self._on_resource_poc_selected)
        self.resource_poc_results.setMaximumHeight(120)
        poc_layout.addWidget(QLabel(self._t("contactResults", "Results:")))
        poc_layout.addWidget(self.resource_poc_results)
        self.resource_poc_info = QLabel("")
        self.resource_poc_info.setStyleSheet("color: gray; font-size: 10px;")
        poc_layout.addWidget(self.resource_poc_info)
        poc_form = QFormLayout()
        self.resource_poc_name = QLineEdit()
        self.resource_poc_email = QLineEdit()
        self.resource_poc_org = QLineEdit()
        poc_form.addRow(self._t("name", "Name"), self.resource_poc_name)
        poc_form.addRow(self._t("email", "Email"), self.resource_poc_email)
        poc_form.addRow(self._t("organizationLabel", "Organization"), self.resource_poc_org)
        poc_layout.addLayout(poc_form)
        contact_tabs.addTab(poc_widget, self._t("pointOfContact", "Point of Contact"))

        owner_widget = QWidget()
        owner_layout = QVBoxLayout(owner_widget)
        self.resource_owner_search = QLineEdit()
        self.resource_owner_search.setPlaceholderText(
            self._t("searchForContacts", "Search for contact (min 2 chars)...")
        )
        self.resource_owner_search.textChanged.connect(self._on_resource_owner_search_changed)
        owner_layout.addWidget(self.resource_owner_search)
        self.resource_owner_results = QListWidget()
        self.resource_owner_results.itemClicked.connect(self._on_resource_owner_selected)
        self.resource_owner_results.setMaximumHeight(120)
        owner_layout.addWidget(QLabel(self._t("contactResults", "Results:")))
        owner_layout.addWidget(self.resource_owner_results)
        self.resource_owner_info = QLabel("")
        self.resource_owner_info.setStyleSheet("color: gray; font-size: 10px;")
        owner_layout.addWidget(self.resource_owner_info)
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
        layout.addStretch()
        self.tabs.addTab(scroll, self._t("tabAccess", "Access and resources"))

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
        combo.addItem("", "")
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
        combo.addItem("", "")
        for code in ASSOCIATION_TYPES_CODES:
            label = self.translation_manager.translate("associationTypes", code, code)
            combo.addItem(label, code)
        self.associated_table.setCellWidget(row, 5, combo)

    def _build_associated_tab(self):
        scroll, page = self._scroll_tab()
        layout = QVBoxLayout(page)

        self.metadata_contact_multilingual = {}
        self.metadata_contact_multilingual_org = {}
        self.metadata_contact_contact_person = ""

        # ===== LEGAL CONSTRAINTS =====
        legal_group = QGroupBox(self._t("legalConstraints", "Legal constraints"))
        legal_group.setStyleSheet(
            "QGroupBox { font-weight: bold; } QGroupBox * { font-weight: normal; }"
        )
        legal_layout = QVBoxLayout(legal_group)
        self.legal_constraint = QComboBox()
        for key, label in self.translation_manager.get_legal_terms_list():
            self.legal_constraint.addItem(label, key)
        legal_layout.addWidget(self.legal_constraint)
        layout.addWidget(legal_group)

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

        # ===== METADATA CONTACT =====
        metadata_group = QGroupBox(self._t("metadataContactLabel", "Metadata contact"))
        metadata_group.setStyleSheet(
            "QGroupBox { font-weight: bold; } QGroupBox * { font-weight: normal; }"
        )
        metadata_layout = QVBoxLayout(metadata_group)
        self.metadata_contact_search = QLineEdit()
        self.metadata_contact_search.setPlaceholderText(
            self._t("searchForContacts", "Search for contact (min 2 chars)...")
        )
        self.metadata_contact_search.textChanged.connect(self._on_metadata_contact_search_changed)
        metadata_layout.addWidget(self.metadata_contact_search)
        self.metadata_contact_results = QListWidget()
        self.metadata_contact_results.itemClicked.connect(self._on_metadata_contact_selected)
        self.metadata_contact_results.setMaximumHeight(120)
        self.metadata_contact_info = QLabel(self._t("contactNoSearch", "No search"))
        metadata_layout.addWidget(QLabel(self._t("contactResults", "Results:")))
        metadata_layout.addWidget(self.metadata_contact_results)
        metadata_layout.addWidget(self.metadata_contact_info)
        metadata_form = QFormLayout()
        self.metadata_contact_name = QLineEdit()
        self.metadata_contact_email = QLineEdit()
        self.metadata_contact_org = QLineEdit()
        metadata_form.addRow(self._t("metadataContactName", "Name"), self.metadata_contact_name)
        metadata_form.addRow(self._t("metadataContactEmail", "Email"), self.metadata_contact_email)
        metadata_form.addRow(
            self._t("organizationLabel", "Organization"), self.metadata_contact_org
        )
        metadata_layout.addLayout(metadata_form)
        layout.addWidget(metadata_group)

        layout.addStretch()
        self.tabs.addTab(scroll, self._t("tabUse", "Information for use"))

    def validate(self):
        missing_fields = []

        if not any(field.text().strip() for field in self.title_fields.values()):
            missing_fields.append(self._t("title", "Title"))
        if not any(field.toPlainText().strip() for field in self.abstract_fields.values()):
            missing_fields.append(self._t("abstract", "Abstract"))

        has_keyword = any(
            self.xml_helper.table_text(self.keywords_table, row, 0)
            for row in range(self.keywords_table.rowCount())
        )
        if not has_keyword:
            missing_fields.append(self._t("keyword", "Keyword"))

        if not self.resource_creation_date.dateTime().isValid():
            missing_fields.append(self._t("resourceCreationDate", "Date of creation"))
        if not self.maintenance_frequency.currentData():
            missing_fields.append(
                self._t("maintenanceFrequency", "Maintenance and update frequency")
            )

        has_extent = (
            bool(self.extent_subtemplate_uuid)
            or bool(self.extent_description.text().strip())
            or all(
                spin.value() is not None for spin in (self.west, self.east, self.south, self.north)
            )
        )
        if not has_extent:
            missing_fields.append(self._t("extent", "Extent"))

        if not self.legal_constraint.currentData():
            missing_fields.append(self._t("legalConstraints", "Legal constraints"))
        if not self.default_resource_locale.currentText().strip():
            missing_fields.append(self._t("resourceLocale", "Default resource locale"))
        if not self.resource_poc_name.text().strip():
            missing_fields.append(self._t("pointOfContact", "Resource point of contact"))

        if missing_fields:
            fields_text = "\n".join(f"- {field}" for field in missing_fields)
            self.ui_helper.show_warning(
                "requiredFieldTitle",
                "pleaseCompleteMandatoryFields",
                fields=fields_text,
            )
            return False

        return True

    def build_xml(self):
        """Build eCH-0271 XML through the dedicated builder manager."""
        return self.metadata_xml_builder.build_xml(self)

    def validate_against_xsd(self, xml_bytes):
        """Validate XML against the local eCH-0271 XSD set when lxml is available."""
        plugin_dir = os.path.dirname(__file__)
        return validate_xml_against_ech0271_xsd(xml_bytes, plugin_dir)

    def export_metadata(self):
        """Export metadata as eCH-0271 XML to file."""
        if not self.validate():
            return False

        path, _ = QFileDialog.getSaveFileName(
            self, "Exporter les métadonnées eCH-0271", "", "XML eCH-0271 (*.xml)"
        )
        if not path:
            return False

        if not path.lower().endswith(".xml"):
            path += ".xml"

        try:
            xml_root = self.build_xml()
            xml_bytes = self.metadata_export_manager.render_export_xml_bytes(
                xml_root=xml_root,
                namespaces=NAMESPACES,
                layer=self.layer,
            )

            # Validate XSD before export (optional warning)
            valid, validation_msg = self.validate_against_xsd(xml_bytes)
            if not valid:
                if not self.ui_helper.show_question(
                    "xsdValidationFailed", "continueExportAnyway", msg=validation_msg
                ):
                    return False

            try:
                file_size = self.metadata_export_manager.write_xml_file(path, xml_bytes)
            except FileNotFoundError:
                self.ui_helper.show_error("exportErrorTitle", "fileNotCreated", path=path)
                return False
            except ValueError:
                self.ui_helper.show_error("exportErrorTitle", "fileIsEmpty", path=path)
                return False

            self.ui_helper.show_info(
                "exportSuccessTitle", "exportedToFile", path=path, size=file_size
            )
            return True

        except IOError as exc:
            self.ui_helper.show_error("writeErrorTitle", "unableWriteFile", exc=str(exc))
            return False
        except Exception as exc:
            self.ui_helper.show_error("exportErrorTitle", "exportErrorMsg", exc=str(exc))
            self.logger.error("[Export Error] Unexpected error during export: %s", exc)
            return False

    def validate_xml(self):
        """Valide le XML généré contre le schéma eCH-0271 XSD."""
        if not self.validate():
            return False
        try:
            xml = self.build_xml()
            # Convert Element to bytes for XSD validation
            xml_bytes = ET.tostring(xml, encoding="utf-8", xml_declaration=True)
            valid, _ = self.validate_against_xsd(xml_bytes)
            if valid:
                self.ui_helper.show_info("successTitle", "successTitle")
            else:
                self.ui_helper.show_error("validationErrorTitle", "validationErrorTitle")
            return valid
        except Exception:
            self.ui_helper.show_error("validationErrorTitle", "validationErrorTitle")
            return False

    def set_layer(self, layer: QgsMapLayer) -> None:
        """Set a new layer for metadata management.

        Args:
            layer: QGIS layer instance
        """
        self.layer = layer
        self.metadata_manager.set_layer(layer)

    def load_metadata_from_layer(self) -> bool:
        """Load metadata from the QGIS layer into the form.

        Returns:
            True if successful, False otherwise
        """
        if not self.layer:
            self.ui_helper.show_warning("errorTitle", "noLayerAvailable")
            return False

        try:
            # Try to load eCH-0271 metadata XML
            xml_string = self.metadata_manager.load_metadata_xml()

            if xml_string:
                xml_string = self.metadata_export_manager.preprocess_loaded_xml_for_form(
                    xml_string=xml_string,
                    layer=self.layer,
                )
                FormPopulationManager.populate_form_from_xml(self, xml_string)
                self.ui_helper.show_info("successTitle", "metadataLoadedFromLayer")
                return True
            else:
                # Fallback to QGIS native metadata
                FormPopulationManager.populate_form_from_qgis_metadata(self)
                self.ui_helper.show_info("successTitle", "noEch0271Metadata")
                return False

        except Exception as e:
            self.ui_helper.show_error("loadErrorTitle", "loadErrorMsg", exc=str(e))
            return False

    def _update_metadata_info_display(self) -> None:
        """Update the metadata info display labels with current internal state."""
        self.form_state_manager.update_metadata_info_display(self)

    def _add_keyword_row(self, keyword: str, vocabulary: str = "default") -> None:
        """Add a keyword row to the keywords table.

        Args:
            keyword: Keyword text
            vocabulary: Vocabulary name
        """
        try:
            self.form_state_manager.add_keyword_row(self, keyword, vocabulary)
        except Exception as e:
            print(f"Error adding keyword row: {e}")

    def _clear_form(self) -> None:
        """Clear all form fields."""
        self.form_state_manager.clear_form(self)

    def save_metadata_to_layer(self) -> bool:
        """Save metadata from form to the QGIS layer.

        Returns:
            True if successful
        """
        if not self.layer:
            self.ui_helper.show_warning("errorTitle", "noLayerAvailable")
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
                        lang: field.text()
                        for lang, field in self.title_fields.items()
                        if hasattr(field, "text")
                    },
                    "abstract": {
                        lang: field.toPlainText()
                        for lang, field in self.abstract_fields.items()
                        if hasattr(field, "toPlainText")
                    },
                }
                self.metadata_manager.update_qgis_metadata(metadata_dict)

                self.ui_helper.show_info("successTitle", "metadataSavedToLayer")
                return True
            else:
                self.ui_helper.show_error("saveErrorTitle", "saveErrorMsg", exc="Unknown error")
                return False

        except Exception as e:
            self.ui_helper.show_error("saveErrorTitle", "saveErrorMsg", exc=str(e))
            return False

    def _on_geocat_login_clicked(self):
        """Handle geocat login button click."""
        self.geocat_workflow_manager.handle_login_clicked(self)

    def _on_geocat_login_successful(self, message: str, authenticated_service=None):
        """Handle successful geocat login."""
        self.geocat_workflow_manager.handle_login_successful(self, message, authenticated_service)

    def _on_geocat_login_failed(self, message: str):
        """Handle failed geocat login."""
        self.geocat_workflow_manager.handle_login_failed(self, message)

    def _update_geocat_status(self, logged_in: bool):
        """Update geocat button states based on login status."""
        self.geocat_workflow_manager.update_geocat_status(self, logged_in)

    def _generate_xml_in_memory(self) -> tuple:
        """Generate XML in memory without file dialog.

        Returns:
            Tuple of (xml_bytes: bytes or None, temp_path: str or None)
        """
        return self.geocat_workflow_manager.generate_xml_in_memory(self)

    def _on_geocat_push_clicked(self):
        """Handle push to geocat button click."""
        self.geocat_workflow_manager.handle_push_clicked(self)

    def _on_geocat_upload_successful(self, message: str, response_data: dict, temp_path: str):
        """Handle successful geocat upload."""
        self.geocat_workflow_manager.handle_upload_successful(
            self, message, response_data, temp_path
        )

    def _on_geocat_upload_failed(self, message: str, temp_path: str):
        """Handle failed geocat upload."""
        self.geocat_workflow_manager.handle_upload_failed(self, message, temp_path)

    def open_help(self) -> None:
        """Open help in browser - geocat standards and models page."""
        self.geocat_workflow_manager.open_help(self)
