# -*- coding: utf-8 -*-
"""API Access Layer - GeoNetwork services.

Provides clean abstraction over GeoNetwork API endpoints:
- SubtemplatesService: search and fetch contact/extent subtemplates
- KeywordsService: search keywords in vocabularies
"""

from .subtemplates_service import SubtemplatesService
from .keywords_service import KeywordsService

# Backward compatibility aliases
SubtemplateManager = SubtemplatesService  # Old name → new service

__all__ = [
    'SubtemplatesService',
    'KeywordsService',
    'SubtemplateManager',  # Backward compat
]
