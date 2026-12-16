# -*- coding: utf-8 -*-
"""Data Management Layer - local data managers.

Managers handle internal state and data for:
- Contacts (CI_Responsibility)
"""

from .contacts_manager import ContactsManager

__all__ = [
    "ContactsManager",
]
