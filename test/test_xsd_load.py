#!/usr/bin/env python
import os
from lxml import etree
from pathlib import Path

plugin_dir = r'c:\Users\U80877505\Projets\eCH0271-qgis-metadata-plugin'

# Find the main XSD file
xsd_path = os.path.join(plugin_dir, 'eCH-0271-1-0-0', 'standards.iso.org', 'iso', '19115', '-3', 'eCH-0271-1-0-0.xsd')
# Try using Path and listing files
p = Path(plugin_dir) / 'eCH-0271-1-0-0' / 'standards.iso.org'
print(f"Directory {p} exists: {p.exists()}")
print("Contents:")
for item in sorted(p.rglob("eCH-0271-1-0-0.xsd")):
    print(f"  Found: {item}")
    xsd_path = str(item)
    break

print(f"Using XSD path: {xsd_path}")
print(f"File exists: {os.path.isfile(xsd_path)}")

xlink_path = os.path.join(plugin_dir, 'eCH-0271-1-0-0', 'others', 'xlink', 'xlink.xsd')
xml_path = os.path.join(plugin_dir, 'eCH-0271-1-0-0', 'others', 'xlink', 'xml.xsd')
iso19136_dir = os.path.join(plugin_dir, 'eCH-0271-1-0-0', 'others', 'ISO19136')
print(f"Xlink path: {xlink_path}")
print(f"Xlink exists: {os.path.isfile(xlink_path)}")
print(f"XML path: {xml_path}")
print(f"XML exists: {os.path.isfile(xml_path)}")
print(f"ISO19136 dir: {iso19136_dir}")
print(f"ISO19136 exists: {os.path.isdir(iso19136_dir)}")

class LocalResolver(etree.Resolver):
    def resolve(self, url, public_id, context):
        if url and ('www.w3.org/1999/xlink' in url or url.endswith('/xlink.xsd')):
            if os.path.isfile(xlink_path):
                print(f"  Resolved xlink from: {url}")
                return self.resolve_filename(xlink_path, context)
        if url and ('www.w3.org/2001/xml.xsd' in url or url.endswith('/xml.xsd')):
            if os.path.isfile(xml_path):
                print(f"  Resolved xml from: {url}")
                return self.resolve_filename(xml_path, context)
        # Résoudre les fichiers GML localement
        if url:
            filename = os.path.basename(url)
            gml_path = os.path.join(iso19136_dir, filename)
            if os.path.isfile(gml_path):
                print(f"  Resolved {filename} from: {gml_path}")
                return self.resolve_filename(gml_path, context)
        return None

parser = etree.XMLParser(load_dtd=False, no_network=True, resolve_entities=False)
parser.resolvers.add(LocalResolver())
try:
    schema_doc = etree.parse(xsd_path, parser)
    schema = etree.XMLSchema(schema_doc)
    print('SUCCESS: Schema loaded successfully')
except Exception as e:
    print(f'ERROR: {e}')


