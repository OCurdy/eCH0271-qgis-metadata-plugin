# -*- coding: utf-8 -*-
"""Configuration module for eCH-0271 plugin.

This package provides:
- Constants and enums (constants.py)
- Translation services (translation_manager.py)
- QGIS layer metadata integration (layer_metadata_manager.py)
- Credentials management (credentials_manager.py)
- Local thesaurus/vocabulary management (thesaurus_manager.py)
- Data management for contacts (contacts_manager.py)
- API services: unified access to GeoNetwork (api/ submodule)
  - SubtemplatesService: search/fetch contact and extent subtemplates
  - KeywordsService: search keywords in vocabularies
- UI: search widgets for user interaction (ui/ submodule)
  - KeywordsSearchWidget: search and select keywords
  - ExtentsSearchWidget: search and select extents
  - GeoNetworkLoginDialog: GeoNetwork authentication
  - GeoNetworkUploadDialog: GeoNetwork upload interface
"""

# Re-export API services
from .api import SubtemplatesService, KeywordsService

# Re-export managers and services
from .contacts_manager import ContactsManager
from .thesaurus_manager import ThesaurusManager
from .translation_manager import TranslationManager
from .layer_metadata_manager import LayerMetadataManager
from .credentials_manager import CredentialsManager

# Re-export UI widgets (optional if QGIS unavailable)
try:
    from .ui import KeywordsSearchWidget, ExtentsSearchWidget
except ImportError:
    # QGIS not available (testing or offline)
    KeywordsSearchWidget = None
    ExtentsSearchWidget = None

__all__ = [
    # API Services
    "SubtemplatesService",
    "KeywordsService",
    # Managers and Services
    "ContactsManager",
    "ThesaurusManager",
    "TranslationManager",
    "LayerMetadataManager",
    "CredentialsManager",
    # UI Widgets (may be None if QGIS unavailable)
    "KeywordsSearchWidget",
    "ExtentsSearchWidget",
]
