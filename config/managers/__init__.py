# -*- coding: utf-8 -*-
"""Manager classes for specialized domain logic.

Provides modular managers and services:
- ContactsManager: Contact data management
- CredentialsManager: Credential storage and retrieval
- LayerMetadataManager: QGIS layer metadata integration
- ThesaurusManager: Local thesaurus/vocabulary management
- TranslationManager: Multilingual translation services
- ContactManager: Contact search, extraction, and XML building
- ExtentManager: Extent selection, extraction, and XML building
- KeywordManager: Keyword selection, extraction, and XML building
- TopicCategoryManager: Topic/subtopic category filtering and XML building
- FeatureCatalogueManager: Auto-populate FeatureCatalogue from QGIS layer
- MetadataExportManager: XML export serialization and post-processing pipeline
- GeocatWorkflowManager: geocat login/upload/help workflow orchestration
- FormStateManager: dialog state reset and metadata info display helpers
"""

# Data managers
from .contacts_manager import ContactsManager
from .credentials_manager import CredentialsManager
from .layer_metadata_manager import LayerMetadataManager
from .thesaurus_manager import ThesaurusManager
from .translation_manager import TranslationManager

# Domain-specific managers
from .contact_manager import ContactManager
from .extent_manager import ExtentManager
from .keyword_manager import KeywordManager
from .topic_category_manager import TopicCategoryManager
from .metadata_extraction_manager import MetadataExtractionManager
from .form_population_manager import FormPopulationManager
from .feature_catalogue_manager import FeatureCatalogueManager
from .metadata_export_manager import MetadataExportManager
from .geocat_workflow_manager import GeocatWorkflowManager
from .form_state_manager import FormStateManager

__all__ = [
    # Data managers
    'ContactsManager',
    'CredentialsManager',
    'LayerMetadataManager',
    'ThesaurusManager',
    'TranslationManager',
    # Domain managers
    'ContactManager',
    'ExtentManager',
    'KeywordManager',
    'TopicCategoryManager',
    'MetadataExtractionManager',
    'FormPopulationManager',
    'FeatureCatalogueManager',
    'MetadataExportManager',
    'GeocatWorkflowManager',
    'FormStateManager',
]




