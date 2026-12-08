# -*- coding: utf-8 -*-
"""
Backward compatibility stub.

This module has been reorganized into config.ui.extents_search_widget.
Please use: from config.ui import ExtentsSearchWidget
"""

try:
    from .ui.extents_search_widget import ExtentsSearchWidget as ExtentSearchWidget
except ImportError:
    # QGIS not available
    ExtentSearchWidget = None

__all__ = ['ExtentSearchWidget']
