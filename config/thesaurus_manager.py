# -*- coding: utf-8 -*-
"""Thesaurus management for keywords - extract from RDF files."""

import os
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple

SKOS_NS = 'http://www.w3.org/2004/02/skos/core#'
RDF_NS = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'
GCCAT_NS = 'http://geocat.ch/'


class ThesaurusManager:
    """Manages thesaurus concepts from RDF files."""

    def __init__(self, plugin_dir: str):
        """Initialize thesaurus manager.
        
        Args:
            plugin_dir: Path to plugin root directory
        """
        self.plugin_dir = plugin_dir
        self.thesaurus_dir = os.path.join(plugin_dir, 'thesaurus')
        self.thesauri: Dict[str, Dict] = {}
        self._load_thesauri()

    def _load_thesauri(self) -> None:
        """Load all RDF thesaurus files."""
        if not os.path.exists(self.thesaurus_dir):
            return

        # Load geocat.ch thesaurus (local)
        geocat_file = os.path.join(self.thesaurus_dir, 'geocat.ch.rdf')
        if os.path.exists(geocat_file):
            self.thesauri['geocat.ch'] = {
                'file': geocat_file,
                'title': 'geocat.ch',
                'url': 'http://www.geocat.ch/concept',
                'type': 'theme',
                'concepts': self._extract_concepts_from_rdf(geocat_file),
            }

        # Load GEMET theme thesaurus (European)
        gemet_theme_file = os.path.join(self.thesaurus_dir, 'gemet-theme.rdf')
        if os.path.exists(gemet_theme_file):
            self.thesauri['GEMET-Themes'] = {
                'file': gemet_theme_file,
                'title': 'GEMET - Themes',
                'url': 'http://www.eionet.europa.eu/gemet/about',
                'type': 'theme',
                'concepts': self._extract_concepts_from_rdf(gemet_theme_file),
            }

    def _extract_concepts_from_rdf(self, rdf_file: str) -> List[Dict[str, str]]:
        """Extract prefLabel and scopeNote from RDF file.
        
        Args:
            rdf_file: Path to RDF file
            
        Returns:
            List of concepts with pref labels and notes
        """
        concepts = []
        try:
            tree = ET.parse(rdf_file)
            root = tree.getroot()

            # Register namespaces
            namespaces = {
                'skos': SKOS_NS,
                'rdf': RDF_NS,
            }

            # Extract all Concepts from rdf:Description elements
            for concept in root.findall('.//rdf:Description', namespaces):
                concept_data = self._extract_concept_labels(concept, namespaces, RDF_NS)
                if concept_data:
                    concepts.append(concept_data)

            # Also extract from skos:Concept elements (alternative format)
            for concept in root.findall('.//skos:Concept', namespaces):
                concept_data = self._extract_concept_labels(concept, namespaces, RDF_NS)
                if concept_data:
                    concepts.append(concept_data)

        except Exception as e:
            print(f"Error parsing RDF file {rdf_file}: {e}")

        return concepts

    def _extract_concept_labels(self, concept_elem, namespaces, rdf_ns: str) -> dict:
        """Extract labels from a concept element.
        
        Args:
            concept_elem: XML element representing a concept
            namespaces: Dictionary of namespace prefixes
            rdf_ns: RDF namespace URI
            
        Returns:
            Dictionary with concept data or None
        """
        concept_data = {}
        concept_id = concept_elem.get('{%s}about' % rdf_ns)
        
        if not concept_id:
            return None

        # Get pref labels (all languages)
        pref_labels = {}
        for pref_label in concept_elem.findall('{%s}prefLabel' % SKOS_NS):
            lang = pref_label.get('{http://www.w3.org/XML/1998/namespace}lang', 'en')
            text = pref_label.text
            if text:
                pref_labels[lang.lower()] = text

        if pref_labels:
            concept_data['id'] = concept_id
            concept_data['prefLabel'] = pref_labels
            return concept_data

        return None

    def get_thesauri_list(self) -> List[str]:
        """Get list of available thesaurus names."""
        return list(self.thesauri.keys())

    def get_thesaurus(self, name: str) -> Dict:
        """Get thesaurus data by name."""
        return self.thesauri.get(name, {})

    def get_concepts_by_thesaurus(self, thesaurus_name: str) -> List[Dict[str, str]]:
        """Get list of concepts from a thesaurus."""
        thesaurus = self.get_thesaurus(thesaurus_name)
        return thesaurus.get('concepts', [])

    def get_concept_labels(self, thesaurus_name: str, concept_id: str) -> Dict[str, str]:
        """Get multilingual labels for a concept.
        
        Args:
            thesaurus_name: Name of thesaurus
            concept_id: Concept identifier
            
        Returns:
            Dictionary with language codes as keys and labels as values
        """
        thesaurus = self.get_thesaurus(thesaurus_name)
        concepts = thesaurus.get('concepts', [])

        for concept in concepts:
            if concept.get('id') == concept_id:
                return concept.get('prefLabel', {})

        return {}
