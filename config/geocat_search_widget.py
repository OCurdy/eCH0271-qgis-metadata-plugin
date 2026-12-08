# -*- coding: utf-8 -*-
"""
Backward compatibility stub.

This module has been reorganized into config.ui.keywords_search_widget.
Please use: from config.ui import KeywordsSearchWidget
"""

try:
    from .ui.keywords_search_widget import KeywordsSearchWidget as GeoNetworkSearchWidget
except ImportError:
    # QGIS not available
    GeoNetworkSearchWidget = None

__all__ = ['GeoNetworkSearchWidget']
