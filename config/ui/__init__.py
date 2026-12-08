# -*- coding: utf-8 -*-
"""UI Widgets for eCH-0271 plugin.

Widgets for user interactions with GeoNetwork search and form input.
"""

try:
    from .keywords_search_widget import KeywordsSearchWidget
    from .contacts_search_widget import ContactsSearchWidget
    from .extents_search_widget import ExtentsSearchWidget
    
    __all__ = [
        'KeywordsSearchWidget',
        'ContactsSearchWidget',
        'ExtentsSearchWidget',
    ]
except ImportError:
    # QGIS not available (testing or offline)
    __all__ = []
