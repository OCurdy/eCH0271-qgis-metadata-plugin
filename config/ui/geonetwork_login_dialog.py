# -*- coding: utf-8 -*-
"""GeoNetwork Login Dialog - User authentication for geocat."""

import os
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QComboBox, QMessageBox, QCheckBox
)
from qgis.PyQt.QtCore import pyqtSignal, QTimer

from ..api.geonetwork_service import GeoNetworkService
from ..managers.credentials_manager import CredentialsManager
from ..managers.translation_manager import TranslationManager


class GeoNetworkLoginDialog(QDialog):
    """
    Dialog for authenticating with GeoNetwork/geocat.
    
    Features:
    - Username/password input
    - Environment selection (production/development)
    - Credential saving option
    - Connection status feedback
    """
    
    # Signals
    login_successful = pyqtSignal(str, object)  # Emits success message and authenticated service
    login_failed = pyqtSignal(str)      # Emits error message
    
    def __init__(self, parent=None):
        """Initialize the GeoNetwork login dialog.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.geonetwork_service = GeoNetworkService()
        self.credentials_manager = CredentialsManager()
        
        # Initialize translator with plugin directory
        plugin_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.translator = TranslationManager(plugin_dir)
        
        self.setWindowTitle(self.translator.get_ui_string('loginTitle'))
        self.setModal(True)
        self.setMinimumWidth(400)
        
        self._setup_ui()
        self._load_saved_credentials()
    
    def _setup_ui(self):
        """Setup the dialog UI."""
        layout = QVBoxLayout()
        
        # Environment selection
        env_layout = QHBoxLayout()
        env_label = QLabel(self.translator.get_ui_string('geocatEnvironment'))
        self.environment_combo = QComboBox()
        self.environment_combo.addItems(['production', 'development'])
        saved_env = self.credentials_manager.get_saved_environment()
        idx = self.environment_combo.findText(saved_env)
        if idx >= 0:
            self.environment_combo.setCurrentIndex(idx)
        env_layout.addWidget(env_label)
        env_layout.addWidget(self.environment_combo)
        layout.addLayout(env_layout)
        
        # Username input
        username_layout = QHBoxLayout()
        username_label = QLabel(self.translator.get_ui_string('username'))
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText(self.translator.get_ui_string('username'))
        username_layout.addWidget(username_label, 1)
        username_layout.addWidget(self.username_input, 2)
        layout.addLayout(username_layout)
        
        # Password input
        password_layout = QHBoxLayout()
        password_label = QLabel(self.translator.get_ui_string('password'))
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText(self.translator.get_ui_string('password'))
        password_layout.addWidget(password_label, 1)
        password_layout.addWidget(self.password_input, 2)
        layout.addLayout(password_layout)
        
        # Save credentials checkbox
        self.save_credentials_check = QCheckBox(self.translator.get_ui_string('saveCredentialsLocally'))
        layout.addWidget(self.save_credentials_check)
        
        # Status label
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(self.status_label)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.login_button = QPushButton(self.translator.get_ui_string('loginButton'))
        self.login_button.clicked.connect(self._on_login_clicked)
        button_layout.addWidget(self.login_button)
        
        cancel_button = QPushButton(self.translator.get_ui_string('cancelButton'))
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def _load_saved_credentials(self):
        """Load saved credentials if available."""
        env = self.environment_combo.currentText()
        username, password = self.credentials_manager.load_credentials(env)
        
        if username:
            self.username_input.setText(username)
            self.status_label.setText(self.translator.get_ui_string('loggingIn'))
        
        if password:
            self.password_input.setText(password)
    
    def _on_login_clicked(self):
        """Handle login button click."""
        username = self.username_input.text().strip()
        password = self.password_input.text()
        environment = self.environment_combo.currentText()
        
        # Validation
        if not username:
            QMessageBox.warning(self, self.translator.get_ui_string('validationError'), 
                              self.translator.get_ui_string('username'))
            return
        
        if not password:
            QMessageBox.warning(self, self.translator.get_ui_string('validationError'), 
                              self.translator.get_ui_string('password'))
            return
        
        # Attempt login
        self.login_button.setEnabled(False)
        self.status_label.setText(self.translator.get_ui_string('loggingIn'))
        QTimer.singleShot(0, lambda: self._perform_login(username, password, environment))
    
    def _perform_login(self, username: str, password: str, environment: str):
        """Perform the actual login.
        
        Args:
            username: Username
            password: Password
            environment: Environment name
        """
        try:
            success, message = self.geonetwork_service.login(username, password, environment)
            
            if success:
                # Save credentials if requested
                if self.save_credentials_check.isChecked():
                    self.credentials_manager.save_credentials(username, password, environment)
                    self.credentials_manager.save_environment(environment)
                
                self.status_label.setText(message)
                self.status_label.setStyleSheet("color: green;")
                self.login_successful.emit(message, self.geonetwork_service)
                
                # Close dialog after short delay
                QTimer.singleShot(500, self.accept)
            else:
                self.status_label.setText(message)
                self.status_label.setStyleSheet("color: red;")
                self.login_failed.emit(message)
                QMessageBox.critical(self, self.translator.get_ui_string('geocatConnectionStatus'), message)
        
        except Exception as e:
            error_msg = f"{self.translator.get_ui_string('unexpectedError')}: {str(e)}"
            self.status_label.setText(error_msg)
            self.status_label.setStyleSheet("color: red;")
            self.login_failed.emit(error_msg)
            QMessageBox.critical(self, self.translator.get_ui_string('unexpectedError'), error_msg)
        
        finally:
            self.login_button.setEnabled(True)
    
    def get_geonetwork_service(self) -> GeoNetworkService:
        """Get the authenticated GeoNetworkService instance.
        
        Returns:
            GeoNetworkService instance
        """
        return self.geonetwork_service
