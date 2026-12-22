"""Test that XML exports generate correct xlink:href URLs for contacts and keywords."""

import sys
import os
import xml.etree.ElementTree as ET

# Setup path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import XLinkHrefBuilder directly
import importlib.util
spec = importlib.util.spec_from_file_location(
    "xlink_href_builder",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "managers", "xlink_href_builder.py")
)
xlink_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(xlink_module)
XLinkHrefBuilder = xlink_module.XLinkHrefBuilder


NAMESPACES = {
    'mdb': 'http://standards.iso.org/iso/19115/-3/mdb/2.0',
    'mri': 'http://standards.iso.org/iso/19115/-3/mri/1.0',
    'cit': 'http://standards.iso.org/iso/19115/-3/cit/2.0',
    'gcx': 'http://www.opengis.net/gcx/1.0',
    'xlink': 'http://www.w3.org/1999/xlink',
    'gco': 'http://standards.iso.org/iso/19115/-3/gco/1.0',
    'lan': 'http://standards.iso.org/iso/19115/-3/lan/1.0',
}


def test_contact_xlink_href_in_xml():
    """Test that contact elements get proper xlink:href URLs in XML."""
    print("[Test] Contact xlink:href in generated XML")
    
    # Create a mock XML structure
    root = ET.Element(f"{{{NAMESPACES['mdb']}}}MD_Metadata")
    
    # Add a contact element
    contact_wrapper = ET.SubElement(root, f"{{{NAMESPACES['mdb']}}}contact")
    
    # Simulate what contact_manager.append_ci_responsibility does
    contact_uuid = "9d0708c0-cd33-4c0d-93e3-25806ff595e0"
    href_url = XLinkHrefBuilder.build_contact_href(contact_uuid, process="cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact")
    
    contact_wrapper.set(f"{{{NAMESPACES['xlink']}}}show", "embed")
    contact_wrapper.set(f"{{{NAMESPACES['xlink']}}}href", href_url)
    
    # Serialize and check
    xml_str = ET.tostring(root, encoding='unicode')
    print(f"  Generated XML snippet:")
    print(f"    {xml_str[:300]}...")
    
    # Verify the href is in the XML - check the URL components
    # (ElementTree uses namespace prefixes like ns0, ns1 instead of xlink:)
    assert "local://srv/api/registries/entries/" in xml_str, "Should contain registries URL"
    assert contact_uuid in xml_str, "Should contain UUID"
    assert "lang=ger,fre,ita,eng,roh" in xml_str, "Should contain languages"
    assert "schema=iso19115-3.2018.che" in xml_str, "Should contain schema"
    
    print("  ✓ Contact xlink:href correctly embedded in XML")


def test_keyword_xlink_href_in_xml():
    """Test that keyword thesaurus elements get proper xlink:href URLs in XML."""
    print("\n[Test] Keyword thesaurus xlink:href in generated XML")
    
    # Create a mock XML structure
    root = ET.Element(f"{{{NAMESPACES['mri']}}}MD_Keywords")
    
    # Add thesaurus reference
    thesaurus_elem = ET.SubElement(root, f"{{{NAMESPACES['mri']}}}thesaurusName")
    citation = ET.SubElement(thesaurus_elem, f"{{{NAMESPACES['cit']}}}CI_Citation")
    title = ET.SubElement(citation, f"{{{NAMESPACES['cit']}}}title")
    anchor = ET.SubElement(title, f"{{{NAMESPACES['gcx']}}}Anchor")
    
    # Simulate what keyword_manager.build_keywords_xml does
    thesaurus_key = "local.theme.geocat.ch"
    href_url = XLinkHrefBuilder.build_keyword_href(thesaurus=thesaurus_key)
    
    anchor.set(f"{{{NAMESPACES['xlink']}}}href", href_url)
    anchor.text = thesaurus_key
    
    # Serialize and check
    xml_str = ET.tostring(root, encoding='unicode')
    print(f"  Generated XML snippet:")
    print(f"    {xml_str[:300]}...")
    
    # Verify the href components are in the XML
    # (ElementTree uses namespace prefixes)
    assert "https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/keyword" in xml_str, "Should contain keyword URL"
    assert "thesaurus=local.theme.geocat.ch" in xml_str, "Should contain thesaurus parameter"
    assert "skipdescriptivekeywords=true" in xml_str, "Should contain skip parameter"
    assert "lang=" in xml_str, "Should contain language parameter"
    
    print("  ✓ Keyword thesaurus xlink:href correctly embedded in XML")


def test_uuid_extraction_from_xml():
    """Test that we can extract UUIDs from xlink:href URLs in XML."""
    print("\n[Test] UUID extraction from xlink:href in XML")
    
    contact_uuid = "9d0708c0-cd33-4c0d-93e3-25806ff595e0"
    href_url = XLinkHrefBuilder.build_contact_href(contact_uuid)
    
    # Create XML with the URL
    root = ET.Element(f"{{{NAMESPACES['mdb']}}}contact")
    root.set(f"{{{NAMESPACES['xlink']}}}href", href_url)
    
    # Serialize and parse back
    xml_str = ET.tostring(root, encoding='unicode')
    parsed_root = ET.fromstring(xml_str)
    
    # Extract href from parsed XML
    parsed_href = parsed_root.get(f"{{{NAMESPACES['xlink']}}}href")
    print(f"  Parsed href: {parsed_href}")
    
    # Extract UUID
    extracted_uuid = XLinkHrefBuilder.extract_uuid_from_href(parsed_href)
    print(f"  Extracted UUID: {extracted_uuid}")
    
    assert extracted_uuid is not None, "Should extract UUID"
    assert extracted_uuid.lower() == contact_uuid.lower(), "UUID should match"
    
    print("  ✓ UUID correctly extracted from href in XML")


def run_all_tests():
    """Run all tests."""
    print("=" * 70)
    print("Testing XML Generation with xlink:href URLs")
    print("=" * 70)
    
    try:
        test_contact_xlink_href_in_xml()
        test_keyword_xlink_href_in_xml()
        test_uuid_extraction_from_xml()
        
        print("\n" + "=" * 70)
        print("✅ All XML generation tests passed!")
        print("=" * 70)
        return True
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
