"""Metadata export manager for XML post-processing and serialization."""

import logging
import os
import tempfile
from xml.etree import ElementTree as ET

LOGGER = logging.getLogger("MetadataExportManager")


class MetadataExportManager:
    """Orchestrates XML export serialization and post-processing steps."""

    def __init__(self, feature_catalogue_manager, translation_manager=None, logger=None):
        self.feature_catalogue_manager = feature_catalogue_manager
        self.translation_manager = translation_manager
        self.logger = logger or LOGGER

    def _post_process_xml_for_export_lxml(self, root_lxml, layer):
        """Auto-populate FeatureCatalogue and serialize an lxml root."""
        try:
            from lxml import etree as lxml_etree

            if layer:
                current_language = "DE"
                if self.translation_manager:
                    current_language = self.translation_manager.get_language()

                success, msg = self.feature_catalogue_manager.auto_populate_feature_catalogue(
                    root_lxml,
                    layer=layer,
                    language=current_language,
                )
                if success:
                    self.logger.info("[FeatureCatalogue Export] ✓ Auto-populated: %s", msg)
                else:
                    self.logger.debug("[FeatureCatalogue Export] Auto-population skipped: %s", msg)
            else:
                self.logger.debug(
                    "[FeatureCatalogue Export] No active layer, skipping auto-population"
                )

            return lxml_etree.tostring(
                root_lxml,
                encoding="utf-8",
                xml_declaration=True,
                pretty_print=False,
            )
        except Exception as exc:
            self.logger.error(
                "[FeatureCatalogue Export] ✗ Error during post-processing: %s",
                exc,
                exc_info=True,
            )
            return None

    def preprocess_loaded_xml_for_form(self, xml_string: str, layer=None) -> str:
        """Auto-populate FeatureCatalogue in loaded XML and return XML string for form population."""
        try:
            from lxml import etree as lxml_etree

            root_lxml = lxml_etree.fromstring(xml_string.encode("utf-8"))
            success, msg = self.feature_catalogue_manager.auto_populate_feature_catalogue(
                root_lxml,
                layer=layer,
            )
            if success:
                self.logger.info("[FeatureCatalogue] Auto-populated: %s", msg)
                return lxml_etree.tostring(root_lxml, encoding="unicode")

            self.logger.debug("[FeatureCatalogue] Could not auto-populate: %s", msg)
            return xml_string
        except Exception as exc:
            self.logger.warning("[FeatureCatalogue] Error during auto-population: %s", exc)
            return xml_string

    def render_export_xml_bytes(self, xml_root, namespaces, layer=None):
        """Render a final pretty-printed XML bytes payload for export."""
        from lxml import etree as lxml_etree

        xml_bytes = ET.tostring(xml_root, encoding="utf-8", xml_declaration=True)
        parser = lxml_etree.XMLParser(remove_blank_text=True)
        root_lxml = lxml_etree.fromstring(xml_bytes, parser=parser)

        nsmap = {prefix: uri for prefix, uri in namespaces.items()}
        root_rebuilt = lxml_etree.Element(
            root_lxml.tag,
            attrib={
                k: v
                for k, v in root_lxml.attrib.items()
                if not k.startswith("{http://www.w3.org/2000/xmlns}")
            },
            nsmap=nsmap,
        )
        for child in root_lxml:
            root_rebuilt.append(child)
        root_lxml = root_rebuilt

        xml_bytes_processed = self._post_process_xml_for_export_lxml(root_lxml, layer)
        if xml_bytes_processed:
            root_lxml = lxml_etree.fromstring(xml_bytes_processed, parser=parser)

        lxml_etree.indent(root_lxml, space="   ")
        return lxml_etree.tostring(
            root_lxml,
            encoding="utf-8",
            xml_declaration=True,
            pretty_print=True,
        )

    def write_xml_file(self, path: str, xml_bytes: bytes) -> int:
        """Write XML to disk and verify file creation and non-empty content."""
        with open(path, "wb") as xml_file:
            xml_file.write(xml_bytes)

        if not os.path.isfile(path):
            raise FileNotFoundError(path)

        file_size = os.path.getsize(path)
        if file_size == 0:
            raise ValueError(f"Empty export file: {path}")

        return file_size

    def create_temp_xml_file(
        self, xml_bytes: bytes, suffix: str = ".xml", prefix: str = "ech0271_"
    ) -> str:
        """Create a temporary XML file and return its path."""
        temp_fd, temp_path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
        try:
            os.write(temp_fd, xml_bytes)
        finally:
            os.close(temp_fd)
        return temp_path

    def cleanup_temp_file(self, path: str) -> None:
        """Remove a temporary file if it exists."""
        if path and os.path.exists(path):
            os.remove(path)
