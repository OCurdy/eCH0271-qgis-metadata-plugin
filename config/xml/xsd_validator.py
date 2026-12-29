"""XSD validation helpers for eCH-0271 XML exports."""

import os
from typing import Tuple

try:
    from lxml import etree as lxml_etree
except ImportError:
    lxml_etree = None


def validate_xml_against_ech0271_xsd(xml_bytes: bytes, plugin_dir: str) -> Tuple[bool, str]:
    """Validate XML against local eCH-0271 XSD files when lxml is available."""
    if lxml_etree is None:
        return True, "Validation XSD ignorée: le module lxml n’est pas disponible."

    xsd_candidates = (
        os.path.join(
            plugin_dir,
            "eCH-0271-1-0-0",
            "standards.iso.org",
            "19115",
            "-3",
            "eCH-0271-1-0-0-validation.xsd",
        ),
        os.path.join(
            plugin_dir, "eCH-0271-1-0-0", "standards.iso.org", "19115", "-3", "eCH-0271-1-0-0.xsd"
        ),
        os.path.join(plugin_dir, "eCH-0271.xsd"),
    )
    xsd_path = next((path for path in xsd_candidates if os.path.isfile(path)), None)
    if xsd_path is None:
        return True, "Validation XSD ignorée: eCH-0271-1-0-0.xsd est introuvable."

    xlink_path = os.path.join(plugin_dir, "eCH-0271-1-0-0", "others", "xlink", "xlink.xsd")
    xml_path = os.path.join(plugin_dir, "eCH-0271-1-0-0", "others", "xlink", "xml.xsd")
    iso19136_dir = os.path.join(plugin_dir, "eCH-0271-1-0-0", "others", "ISO19136")

    class LocalResolver(lxml_etree.Resolver):
        def resolve(self, url, _public_id, context):
            if url and ("www.w3.org/1999/xlink" in url or url.endswith("/xlink.xsd")):
                if os.path.isfile(xlink_path):
                    return self.resolve_filename(xlink_path, context)

            if url and ("www.w3.org/2001/xml.xsd" in url or url.endswith("/xml.xsd")):
                if os.path.isfile(xml_path):
                    return self.resolve_filename(xml_path, context)

            if url:
                filename = os.path.basename(url)
                gml_path = os.path.join(iso19136_dir, filename)
                if os.path.isfile(gml_path):
                    return self.resolve_filename(gml_path, context)

            return None

    try:
        parser = lxml_etree.XMLParser(load_dtd=False, no_network=True, resolve_entities=False)
        parser.resolvers.add(LocalResolver())
        schema_doc = lxml_etree.parse(xsd_path, parser)
        schema = lxml_etree.XMLSchema(schema_doc)
    except lxml_etree.XMLSchemaParseError as exc:
        return False, "Impossible de charger eCH-0271-1-0-0.xsd:\n{}".format(exc)
    except lxml_etree.Error as exc:
        return False, "Erreur de chargement du schéma XSD:\n{}".format(exc)

    try:
        document = lxml_etree.fromstring(xml_bytes)
    except lxml_etree.XMLSyntaxError as exc:
        return False, "XML mal formé:\n{}".format(exc)

    if schema.validate(document):
        return True, "XML valide selon eCH-0271-1-0-0.xsd."

    errors = "\n".join(error.message for error in schema.error_log[-10:])
    return False, "Le XML n’est pas valide selon eCH-0271-1-0-0.xsd:\n{}".format(errors)
