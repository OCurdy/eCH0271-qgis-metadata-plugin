# -*- coding: utf-8 -*-
"""GeoNetwork Upload Dialog - Upload metadata to geocat."""

import os
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QProgressBar, QTextEdit, QComboBox,
    QMessageBox
)
from qgis.PyQt.QtCore import Qt, pyqtSignal, QTimer

from ..api.geonetwork_service import GeoNetworkService
from ..managers.translation_manager import TranslationManager


class GeoNetworkUploadDialog(QDialog):
    """
    Dialog for uploading metadata to GeoNetwork/geocat.
    
    Features:
    - Progress feedback
    - UUID processing mode selection
    - Upload confirmation
    - Results display
    """
    
    # Signals
    upload_successful = pyqtSignal(str, dict)  # (message, response_data)
    upload_failed = pyqtSignal(str)             # Emits error message
    
    def __init__(self, geonetwork_service: GeoNetworkService, 
                 xml_file_path: str, parent=None):
        """Initialize the GeoNetwork upload dialog.
        
        Args:
            geonetwork_service: Authenticated GeoNetworkService instance
            xml_file_path: Path to XML file to upload
            parent: Parent widget
        """
        super().__init__(parent)
        self.geonetwork_service = geonetwork_service
        self.xml_file_path = xml_file_path
        
        # Initialize translator with plugin directory
        plugin_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.translator = TranslationManager(plugin_dir)
        
        self.setWindowTitle(self.translator.get_ui_string('uploadTitle'))
        self.setModal(True)
        self.setMinimumWidth(500)
        self.setMinimumHeight(300)
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the dialog UI."""
        layout = QVBoxLayout()
        
        # File info
        file_label = QLabel(f"{self.translator.get_ui_string('file')}: {self.xml_file_path.split('/')[-1]}")
        file_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(file_label)
        
        # UUID Processing mode
        uuid_layout = QHBoxLayout()
        uuid_label = QLabel(self.translator.get_ui_string('uuidProcessing'))
        self.uuid_mode_combo = QComboBox()
        self.uuid_mode_combo.addItems(['OVERWRITE', 'GENERATEUUID'])
        self.uuid_mode_combo.setToolTip(
            f"{self.translator.get_ui_string('uuidOverwrite')}: {self.translator.get_ui_string('uuidOverwrite')}\n"
            f"{self.translator.get_ui_string('uuidGenerateNew')}: {self.translator.get_ui_string('uuidGenerateNew')}"
        )
        uuid_layout.addWidget(uuid_label)
        uuid_layout.addWidget(self.uuid_mode_combo)
        uuid_layout.addStretch()
        layout.addLayout(uuid_layout)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(0)  # Indeterminate progress
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Status text
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setMaximumHeight(150)
        self.status_text.setVisible(False)
        layout.addWidget(self.status_text)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.upload_button = QPushButton(self.translator.get_ui_string('uploadToGeocat'))
        self.upload_button.clicked.connect(self._on_upload_clicked)
        button_layout.addWidget(self.upload_button)
        
        self.close_button = QPushButton(self.translator.get_ui_string('closeButton'))
        self.close_button.clicked.connect(self.accept)
        button_layout.addWidget(self.close_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def _on_upload_clicked(self):
        """Handle upload button click."""
        self.upload_button.setEnabled(False)
        self.uuid_mode_combo.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.status_text.setVisible(True)
        self.status_text.setText(f"{self.translator.get_ui_string('uploading')}\n")
        
        # Perform upload asynchronously
        QTimer.singleShot(0, self._perform_upload)
    
    def _perform_upload(self):
        """Perform the actual upload."""
        try:
            uuid_mode = self.uuid_mode_combo.currentText()
            
            mode_text = self.translator.get_ui_string('uploadingWithMode').format(mode=uuid_mode)
            self._append_status(f"{mode_text}\n")
            self._append_status(f"{self.translator.get_ui_string('pleaseWait')}\n")
            
            success, message, response_data = self.geonetwork_service.upload_xml(
                self.xml_file_path,
                uuid_processing=uuid_mode,
                publish_to_all=True,
                reject_if_invalid=True
            )
            
            if success:
                self._append_status(f"\n✓ {message}\n")
                self._append_status(f"\n{self.translator.get_ui_string('uploadedSuccessfully')}")
                
                if response_data:
                    self._append_status(f"\nResponse: {response_data}\n")
                
                self.upload_successful.emit(message, response_data or {})
                QMessageBox.information(self, self.translator.get_ui_string('geocatConnectionStatus'), message)
            else:
                self._append_status(f"\n✗ {message}\n")
                self.upload_failed.emit(message)
                QMessageBox.critical(self, self.translator.get_ui_string('geocatConnectionStatus'), message)
        
        except Exception as e:
            error_msg = f"{self.translator.get_ui_string('unexpectedError')}: {str(e)}"
            self._append_status(f"\n✗ {error_msg}\n")
            self.upload_failed.emit(error_msg)
            QMessageBox.critical(self, self.translator.get_ui_string('unexpectedError'), error_msg)
        
        finally:
            self.progress_bar.setVisible(False)
            self.upload_button.setEnabled(True)
            self.uuid_mode_combo.setEnabled(True)
    
    def _append_status(self, text: str):
        """Append text to status display.
        
        Args:
            text: Text to append
        """
        current = self.status_text.toPlainText()
        self.status_text.setText(current + text)
        
        # Scroll to bottom
        scrollbar = self.status_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
