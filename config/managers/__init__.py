# -*- coding: utf-8 -*-
"""Manager classes for specialized domain logic.

Provides modular managers for different concerns:
- ContactManager: Contact search, extraction, and XML building
"""

from .contact_manager import ContactManager

__all__ = ['ContactManager']
