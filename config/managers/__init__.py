# -*- coding: utf-8 -*-
"""Data Management Layer - local data managers.

Managers handle internal state and data for:
- Contacts (CI_Responsibility)
- Extents (EX_Extent)
- Keywords from vocabularies
"""

from .contacts_manager import ContactsManager
from .extents_manager import ExtentsManager
from .keywords_manager import KeywordsManager
from ..thesaurus_manager import ThesaurusManager

__all__ = [
    'ContactsManager',
    'ExtentsManager',
    'KeywordsManager',
    'ThesaurusManager',
]
