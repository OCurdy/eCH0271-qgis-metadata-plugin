# -*- coding: utf-8 -*-
"""Configuration module for eCH-0271 plugin.

This package provides:
- Constants and enums (constants.py)
- Translation services (translation_manager.py)
- QGIS layer metadata integration (layer_metadata_manager.py)
- API services: unified access to GeoNetwork (api/ submodule)
  - SubtemplatesService: search/fetch contact and extent subtemplates
  - KeywordsService: search keywords in vocabularies
- Managers: data management for selected data (managers/ submodule)
  - ContactsManager: manage selected contacts
- UI: search widgets for user interaction (ui/ submodule)
  - KeywordsSearchWidget: search and select keywords
  - ExtentsSearchWidget: search and select extents
"""

# Re-export API services
from .api import SubtemplatesService, KeywordsService

# Re-export managers
from .managers import ContactsManager

# Re-export thesaurus manager
from .thesaurus_manager import ThesaurusManager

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
    # Managers
    "ContactsManager",
    "ThesaurusManager",
    # UI Widgets (may be None if QGIS unavailable)
    "KeywordsSearchWidget",
    "ExtentsSearchWidget",
]
