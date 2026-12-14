# -*- coding: utf-8 -*-
"""Credentials Manager - Secure storage of geocat credentials.

Stores and retrieves geocat login credentials using QSettings.
"""

try:
    from qgis.core import QgsSettings
except ImportError:
    QgsSettings = None


class CredentialsManager:
    """
    Manages storage and retrieval of geocat credentials using QSettings.
    
    Features:
    - Store username, password, and base URL in QSettings
    - Retrieve saved credentials
    - Clear credentials
    - Multiple credential sets (future-proofing)
    """
    
    SETTINGS_GROUP = "ECH0271/geocat"
    
    def __init__(self):
        """Initialize the credentials manager."""
        if QgsSettings is None:
            self.settings = None
        else:
            self.settings = QgsSettings()
    
    def save_credentials(self, username: str, password: str, 
                        environment: str = 'production') -> bool:
        """Save geocat credentials to QSettings.
        
        Args:
            username: geocat username
            password: geocat password
            environment: 'production' or 'development'
        
        Returns:
            True if saved successfully, False otherwise
        """
        if self.settings is None:
            return False
        
        try:
            self.settings.beginGroup(self.SETTINGS_GROUP)
            self.settings.setValue(f"username_{environment}", username)
            self.settings.setValue(f"password_{environment}", password)
            self.settings.setValue("environment", environment)
            self.settings.endGroup()
            return True
        except Exception:
            return False
    
    def load_credentials(self, environment: str = 'production') -> tuple:
        """Load geocat credentials from QSettings.
        
        Args:
            environment: 'production' or 'development'
        
        Returns:
            Tuple of (username: str, password: str) or (None, None)
        """
        if self.settings is None:
            return None, None
        
        try:
            self.settings.beginGroup(self.SETTINGS_GROUP)
            username = self.settings.value(f"username_{environment}", None)
            password = self.settings.value(f"password_{environment}", None)
            self.settings.endGroup()
            return username, password
        except Exception:
            return None, None
    
    def get_saved_environment(self) -> str:
        """Get the last used environment.
        
        Returns:
            Environment name ('production' or 'development')
        """
        if self.settings is None:
            return 'production'
        
        try:
            self.settings.beginGroup(self.SETTINGS_GROUP)
            environment = self.settings.value("environment", 'production')
            self.settings.endGroup()
            return environment
        except Exception:
            return 'production'
    
    def save_environment(self, environment: str) -> bool:
        """Save the last used environment.
        
        Args:
            environment: 'production' or 'development'
        
        Returns:
            True if saved successfully
        """
        if self.settings is None:
            return False
        
        try:
            self.settings.beginGroup(self.SETTINGS_GROUP)
            self.settings.setValue("environment", environment)
            self.settings.endGroup()
            return True
        except Exception:
            return False
    
    def clear_credentials(self, environment: str = 'production') -> bool:
        """Clear saved credentials.
        
        Args:
            environment: 'production' or 'development'
        
        Returns:
            True if cleared successfully
        """
        if self.settings is None:
            return False
        
        try:
            self.settings.beginGroup(self.SETTINGS_GROUP)
            self.settings.remove(f"username_{environment}")
            self.settings.remove(f"password_{environment}")
            self.settings.endGroup()
            return True
        except Exception:
            return False
    
    def has_credentials(self, environment: str = 'production') -> bool:
        """Check if credentials are saved.
        
        Args:
            environment: 'production' or 'development'
        
        Returns:
            True if credentials exist
        """
        username, password = self.load_credentials(environment)
        return username is not None and password is not None
