# -*- coding: utf-8 -*-
"""
Backward compatibility stub.

This module has been reorganized into config.api.subtemplates_service.
Please use: from config.api import SubtemplatesService
"""

from .api.subtemplates_service import SubtemplatesService

# Alias for backward compatibility
SubtemplateManager = SubtemplatesService

__all__ = ['SubtemplateManager']
