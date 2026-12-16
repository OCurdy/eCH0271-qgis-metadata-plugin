# -*- coding: utf-8 -*-
"""Configuration module for eCH-0271 plugin.

This package provides:
- Constants and enums (constants.py)
- Managers: specialized domain managers (managers/ submodule)
  - TranslationManager: Multilingual translation services
  - LayerMetadataManager: QGIS layer metadata integration
  - CredentialsManager: Credential storage and retrieval
  - ThesaurusManager: Local thesaurus/vocabulary management
  - ContactsManager: Contact data management
  - ContactManager: Contact search, extraction, and XML building
  - ExtentManager: Extent selection, extraction, and XML building
  - KeywordManager: Keyword selection, extraction, and XML building
  - TopicCategoryManager: Topic/subtopic category filtering
- API services: unified access to GeoNetwork (api/ submodule)
  - SubtemplatesService: search/fetch contact and extent subtemplates
  - KeywordsService: search keywords in vocabularies
- XML utilities: XML building and manipulation (xml/ submodule)
  - XMLHelper: XML element building and manipulation
- UI: search widgets for user interaction (ui/ submodule)
  - KeywordsSearchWidget: search and select keywords
  - ExtentsSearchWidget: search and select extents
  - GeoNetworkLoginDialog: GeoNetwork authentication
  - GeoNetworkUploadDialog: GeoNetwork upload interface
"""

# Re-export API services
from .api import SubtemplatesService, KeywordsService

# Re-export managers from managers/ submodule
from .managers import (
    ContactsManager,
    CredentialsManager,
    LayerMetadataManager,
    ThesaurusManager,
    TranslationManager,
    ContactManager,
    ExtentManager,
    KeywordManager,
    TopicCategoryManager,
)

# Re-export XML helpers
from .xml import XMLHelper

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
    # Data Managers
    "ContactsManager",
    "ThesaurusManager",
    "TranslationManager",
    "LayerMetadataManager",
    "CredentialsManager",
    # Domain Managers
    "ContactManager",
    "ExtentManager",
    "KeywordManager",
    "TopicCategoryManager",
    # XML Helpers
    "XMLHelper",
    # UI Widgets (may be None if QGIS unavailable)
    "KeywordsSearchWidget",
    "ExtentsSearchWidget",
]

