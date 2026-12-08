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
  - ExtentsManager: manage selected extents
  - KeywordsManager: manage selected keywords
  - ThesaurusManager: manage local RDF vocabularies (thesaurus fallback)
- UI: search widgets for user interaction (ui/ submodule)
  - KeywordsSearchWidget: search and select keywords
  - ContactsSearchWidget: search and select contacts
  - ExtentsSearchWidget: search and select extents
"""

# Re-export API services
from .api import SubtemplatesService, KeywordsService

# Re-export managers
from .managers import ContactsManager, ExtentsManager, KeywordsManager, ThesaurusManager

# Re-export UI widgets (optional if QGIS unavailable)
try:
    from .ui import KeywordsSearchWidget, ContactsSearchWidget, ExtentsSearchWidget
except ImportError:
    # QGIS not available (testing or offline)
    KeywordsSearchWidget = None
    ContactsSearchWidget = None
    ExtentsSearchWidget = None

__all__ = [
    # API Services
    'SubtemplatesService',
    'KeywordsService',
    # Managers
    'ContactsManager',
    'ExtentsManager',
    'KeywordsManager',
    'ThesaurusManager',
    # UI Widgets (may be None if QGIS unavailable)
    'KeywordsSearchWidget',
    'ContactsSearchWidget',
    'ExtentsSearchWidget',
]

