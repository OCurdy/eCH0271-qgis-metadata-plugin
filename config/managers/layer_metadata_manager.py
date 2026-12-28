"""Layer metadata manager for eCH-0271 plugin."""

import os
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET
from typing import Optional, Dict, Any

from qgis.core import QgsMapLayer, QgsVectorLayer, QgsRasterLayer, QgsProject


class LayerMetadataManager:
    """Manages reading and writing eCH-0271 metadata from/to QGIS layers."""
    
    # Custom property key for storing eCH-0271 metadata
    METADATA_PROPERTY_KEY = 'eCH0271_Metadata'
    NAMESPACES = {
        'mdb': 'http://standards.iso.org/iso/19115/-3/mdb/2.0',
        'mri': 'http://standards.iso.org/iso/19115/-3/mri/1.0',
        'mcc': 'http://standards.iso.org/iso/19115/-3/mcc/1.0',
        'gco': 'http://standards.iso.org/iso/19115/-3/gco/1.0',
        'lan': 'http://standards.iso.org/iso/19115/-3/lan/1.0',
    }
    
    def __init__(self, layer: Optional[QgsMapLayer] = None):
        """Initialize metadata manager.
        
        Args:
            layer: QGIS layer to manage metadata for
        """
        self.layer = layer
    
    def set_layer(self, layer: QgsMapLayer) -> None:
        """Set the layer to manage.
        
        Args:
            layer: QGIS layer instance
        """
        self.layer = layer
    
    def has_ech0271_metadata(self) -> bool:
        """Check if layer has eCH-0271 metadata.
        
        Returns:
            True if eCH-0271 metadata exists
        """
        if not self.layer:
            return False
        
        # Check custom property
        metadata_xml = self.layer.customProperty(self.METADATA_PROPERTY_KEY)
        if metadata_xml:
            return True
        
        # Check .qmd file
        qmd_path = self._get_qmd_path()
        if qmd_path and os.path.exists(qmd_path):
            return True
        
        return False
    
    def load_metadata_xml(self) -> Optional[str]:
        """Load eCH-0271 metadata XML from layer.
        
        Returns:
            XML string if found, None otherwise
        """
        if not self.layer:
            return None
        
        # Try custom property first (fastest)
        metadata_xml = self.layer.customProperty(self.METADATA_PROPERTY_KEY)
        if metadata_xml:
            return metadata_xml
        
        # Try .qmd file
        qmd_path = self._get_qmd_path()
        if qmd_path and os.path.exists(qmd_path):
            try:
                with open(qmd_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except (IOError, OSError) as e:
                print(f"Error reading .qmd file: {e}")
        
        return None
    
    def load_metadata_dict(self) -> Dict[str, Any]:
        """Load eCH-0271 metadata as a structured dictionary.
        
        Returns:
            Dictionary with metadata fields (title, abstract, keywords, etc.)
        """
        xml_string = self.load_metadata_xml()
        if not xml_string:
            return self._create_empty_metadata_dict()
        
        try:
            return self._parse_xml_to_dict(xml_string)
        except ET.ParseError as e:
            print(f"Error parsing XML: {e}")
            return self._create_empty_metadata_dict()
    
    def save_metadata_xml(self, xml_string: str) -> bool:
        """Save eCH-0271 metadata XML to layer.
        
        Args:
            xml_string: XML metadata as string
        
        Returns:
            True if successful
        """
        if not self.layer:
            return False
        
        try:
            # Validate XML first
            ET.fromstring(xml_string)
            
            # Save to custom property
            self.layer.setCustomProperty(self.METADATA_PROPERTY_KEY, xml_string)
            
            # Optionally save to .qmd file
            self._save_to_qmd_file(xml_string)
            
            # Save project
            QgsProject.instance().write()
            
            return True
        except (ET.ParseError, Exception) as e:
            print(f"Error saving metadata: {e}")
            return False
    
    def _get_qmd_path(self) -> Optional[str]:
        """Get path to .qmd file for the layer.
        
        Returns:
            Path to .qmd file or None if not applicable
        """
        if not self.layer:
            return None
        
        # Only for vector/raster layers with file source
        if isinstance(self.layer, (QgsVectorLayer, QgsRasterLayer)):
            source = self.layer.source()
            
            # Remove query parameters for GeoPackage layers
            if '|' in source:
                source = source.split('|')[0]
            
            # Only process file-based sources
            if os.path.exists(source):
                base_path = os.path.splitext(source)[0]
                return base_path + '.qmd'
        
        return None
    
    def _save_to_qmd_file(self, xml_string: str) -> bool:
        """Save metadata to .qmd file.
        
        Args:
            xml_string: XML metadata string
        
        Returns:
            True if successful
        """
        qmd_path = self._get_qmd_path()
        if not qmd_path:
            return False
        
        try:
            # Create directory if needed
            os.makedirs(os.path.dirname(qmd_path), exist_ok=True)
            
            with open(qmd_path, 'w', encoding='utf-8') as f:
                f.write(xml_string)
            
            return True
        except (IOError, OSError) as e:
            print(f"Error writing .qmd file: {e}")
            return False
    
    def _parse_xml_to_dict(self, xml_string: str) -> Dict[str, Any]:
        """Parse eCH-0271 XML to dictionary.
        
        Args:
            xml_string: XML metadata string
        
        Returns:
            Dictionary with parsed metadata
        """
        # This is a simplified parser - extend as needed
        root = ET.fromstring(xml_string)
        metadata = self._create_empty_metadata_dict()
        
        # Register namespaces for search
        for prefix, uri in self.NAMESPACES.items():
            ET.register_namespace(prefix, uri)
        
        # Try to extract common fields
        # (Extend this based on your actual XML structure)
        
        return metadata
    
    def _create_empty_metadata_dict(self) -> Dict[str, Any]:
        """Create empty metadata dictionary.
        
        Returns:
            Empty metadata structure
        """
        return {
            'title': {},      # {lang: text}
            'abstract': {},
            'keywords': [],
            'contacts': [],
            'extent': None,
            'topic_category': None,
        }
    
    def get_layer_info(self) -> Dict[str, Any]:
        """Get basic info about the layer.
        
        Returns:
            Dictionary with layer info
        """
        if not self.layer:
            return {}
        
        info = {
            'name': self.layer.name(),
            'type': 'vector' if isinstance(self.layer, QgsVectorLayer) else 'raster',
            'crs': self.layer.crs().authid() if self.layer.crs() else 'Unknown',
            'has_metadata': self.has_ech0271_metadata(),
        }
        
        # Add source info if available
        if hasattr(self.layer, 'source'):
            info['source'] = self.layer.source()
        
        return info
    
    def sync_from_qgis_metadata(self) -> Dict[str, Any]:
        """Extract metadata from QGIS native metadata.
        
        Returns:
            Dictionary with native QGIS metadata
        """
        if not self.layer:
            return {}
        
        qgis_meta = self.layer.metadata()
        
        return {
            'title': qgis_meta.title(),
            'abstract': qgis_meta.abstract(),
            'keywords': qgis_meta.keywords(),
            'extent': str(qgis_meta.extent()),
            'contacts': [str(c) for c in qgis_meta.contacts()],
        }
    
    def update_qgis_metadata(self, metadata_dict: Dict[str, Any]) -> bool:
        """Update QGIS native metadata from dictionary.
        
        Args:
            metadata_dict: Metadata dictionary
        
        Returns:
            True if successful
        """
        if not self.layer:
            return False
        
        try:
            from qgis.core import QgsAbstractMetadataBase
            
            qgis_meta = self.layer.metadata()
            
            # Update title
            if 'title' in metadata_dict:
                title = metadata_dict['title']
                if isinstance(title, dict):
                    # Use first available language
                    title = next(iter(title.values())) if title else ''
                qgis_meta.setTitle(title)
            
            # Update abstract
            if 'abstract' in metadata_dict:
                abstract = metadata_dict['abstract']
                if isinstance(abstract, dict):
                    abstract = next(iter(abstract.values())) if abstract else ''
                qgis_meta.setAbstract(abstract)
            
            self.layer.setMetadata(qgis_meta)
            return True
        
        except Exception as e:
            print(f"Error updating QGIS metadata: {e}")
            return False

    def recover_or_create_uuid(self) -> str:
        """Recover existing UUID or create a new one using fallback strategy."""
        if self.layer:
            try:
                qgis_meta = self.layer.metadata()
                if qgis_meta and hasattr(qgis_meta, "identifier"):
                    identifier = qgis_meta.identifier()
                    if identifier and identifier.strip():
                        print(f"[UUID Recovery] Found identifier in QGIS native metadata: {identifier}")
                        return identifier
            except Exception as e:
                print(f"[UUID Recovery] Could not read QGIS native metadata: {e}")

        if self.layer:
            try:
                xml_string = self.load_metadata_xml()
                if xml_string:
                    root = ET.fromstring(xml_string)
                    uuid_elem = root.find(
                        ".//{" + self.NAMESPACES["mcc"] + "}code/{" + self.NAMESPACES["gco"] + "}CharacterString"
                    )
                    if uuid_elem is not None and uuid_elem.text and uuid_elem.text.strip():
                        print(f"[UUID Recovery] Found UUID in saved eCH-0271 XML: {uuid_elem.text}")
                        return uuid_elem.text.strip()
            except Exception as e:
                print(f"[UUID Recovery] Could not read from saved XML: {e}")

        new_uuid = str(uuid.uuid4())
        print(f"[UUID Recovery] Creating new UUID: {new_uuid}")
        return new_uuid


class LayerMetadataIO:
    """Helper class for I/O operations on layer metadata."""
    
    @staticmethod
    def export_to_file(layer: QgsMapLayer, xml_string: str, filepath: str) -> bool:
        """Export metadata to file.
        
        Args:
            layer: Source layer
            xml_string: XML metadata
            filepath: Destination file path
        
        Returns:
            True if successful
        """
        try:
            # Create directory if needed
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(xml_string)
            
            return True
        except (IOError, OSError) as e:
            print(f"Error exporting to file: {e}")
            return False
    
    @staticmethod
    def import_from_file(filepath: str) -> Optional[str]:
        """Import metadata from file.
        
        Args:
            filepath: Source file path
        
        Returns:
            XML string if successful, None otherwise
        """
        try:
            if not os.path.exists(filepath):
                return None
            
            with open(filepath, 'r', encoding='utf-8') as f:
                xml_string = f.read()
            
            # Validate XML
            ET.fromstring(xml_string)
            
            return xml_string
        except (IOError, OSError, ET.ParseError) as e:
            print(f"Error importing from file: {e}")
            return None
