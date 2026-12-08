# -*- coding: utf-8 -*-
"""
Backward compatibility stub.

This module has been reorganized into config.managers.contacts_manager.
Please use: from config.managers import ContactsManager
"""

from .managers.contacts_manager import ContactsManager

# Alias for backward compatibility
ContactManager = ContactsManager

__all__ = ['ContactManager']
