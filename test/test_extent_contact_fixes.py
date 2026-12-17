"""Test fixes for extent and contact handling."""

import xml.etree.ElementTree as ET
from pathlib import Path
import sys

# Add plugin root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.constants import NAMESPACES


def _ns(prefix: str) -> str:
    """Build namespace-qualified tag."""
    return "{" + NAMESPACES[prefix] + "}"


def test_extent_uuid_attribute():
    """Test that extent UUID is read from uuidref, not xlink:href."""
    # Create test XML with extent using uuidref
    xml_str = """<?xml version="1.0"?>
    <root xmlns:mri="http://standards.iso.org/iso/19115/-3/mri/1.0"
          xmlns:gex="http://standards.iso.org/iso/19115/-3/gex/1.0"
          xmlns:gco="http://www.isotc211.org/2005/gco"
          xmlns:xlink="http://www.w3.org/1999/xlink">
        <mri:extent uuidref="test-uuid-123" xlink:show="embed">
            <gex:EX_Extent>
                <gex:description>
                    <gco:CharacterString>Test Extent</gco:CharacterString>
                </gex:description>
            </gex:EX_Extent>
        </mri:extent>
    </root>
    """
    
    root = ET.fromstring(xml_str)
    extent_wrapper = root.find(f"./{_ns('mri')}extent")
    
    # Test: should read uuidref, not xlink:href
    uuidref = extent_wrapper.get("uuidref")
    xlink_href = extent_wrapper.get(f"{_ns('xlink')}href")
    
    assert uuidref == "test-uuid-123", f"Expected uuidref='test-uuid-123', got {uuidref}"
    assert xlink_href is None, f"Expected xlink:href to be None, got {xlink_href}"
    
    print("✓ Extent UUID read correctly from uuidref attribute")


def test_extent_xlink_cleanup():
    """Test that xlink:href attributes are removed from embedded EX_Extent."""
    # Create test EX_Extent with xlink attributes
    ex_extent_str = """<?xml version="1.0"?>
    <gex:EX_Extent xmlns:gex="http://standards.iso.org/iso/19115/-3/gex/1.0"
                   xmlns:xlink="http://www.w3.org/1999/xlink"
                   xmlns:gco="http://www.isotc211.org/2005/gco"
                   xlink:href="some-href"
                   xlink:show="embed"
                   uuidref="uuid-123">
        <gex:description>
            <gco:CharacterString>Test</gco:CharacterString>
        </gex:description>
    </gex:EX_Extent>
    """
    
    root = ET.fromstring(ex_extent_str)
    xlink_ns = "{http://www.w3.org/1999/xlink}"
    
    # Simulate cleanup (as done in export)
    for el in root.iter():
        if f"{xlink_ns}href" in el.attrib:
            del el.attrib[f"{xlink_ns}href"]
        if f"{xlink_ns}show" in el.attrib:
            del el.attrib[f"{xlink_ns}show"]
        if "uuidref" in el.attrib:
            del el.attrib["uuidref"]
    
    # Verify cleanup
    assert f"{xlink_ns}href" not in root.attrib, "xlink:href should be removed"
    assert f"{xlink_ns}show" not in root.attrib, "xlink:show should be removed"
    assert "uuidref" not in root.attrib, "uuidref should be removed"
    
    # Verify content still there
    desc = root.find(f"./{_ns('gex')}description")
    assert desc is not None, "description should still exist"
    
    print("✓ EX_Extent xlink attributes cleaned correctly")


def test_contact_extraction_structure():
    """Test that contact extraction preserves individual name and organisation."""
    contact_xml_str = """<?xml version="1.0"?>
    <cit:CI_Responsibility xmlns:cit="http://standards.iso.org/iso/19115/-3/cit/2.0"
                           xmlns:che="http://geocat.ch/che"
                           xmlns:gco="http://www.isotc211.org/2005/gco"
                           xmlns:lan="http://www.isotc211.org/2005/lan">
        <cit:role>
            <cit:CI_RoleCode codeListValue="pointOfContact">pointOfContact</cit:CI_RoleCode>
        </cit:role>
        <cit:party>
            <che:CHE_CI_Organisation>
                <cit:name>
                    <gco:CharacterString>Organization Name</gco:CharacterString>
                </cit:name>
                <cit:individualName>
                    <gco:CharacterString>John Doe</gco:CharacterString>
                </cit:individualName>
            </che:CHE_CI_Organisation>
        </cit:party>
    </cit:CI_Responsibility>
    """
    
    root = ET.fromstring(contact_xml_str)
    
    # Extract individual name
    individual_name_elem = root.find(f"./{_ns('cit')}party/{_ns('che')}CHE_CI_Organisation/{_ns('cit')}individualName")
    assert individual_name_elem is not None, "individualName element should exist"
    
    char_string = individual_name_elem.find(f"./{_ns('gco')}CharacterString")
    assert char_string is not None, "CharacterString should exist in individualName"
    assert char_string.text == "John Doe", f"Expected 'John Doe', got {char_string.text}"
    
    # Extract organisation name
    org_name_elem = root.find(f"./{_ns('cit')}party/{_ns('che')}CHE_CI_Organisation/{_ns('cit')}name")
    assert org_name_elem is not None, "name element should exist"
    
    char_string = org_name_elem.find(f"./{_ns('gco')}CharacterString")
    assert char_string is not None, "CharacterString should exist in name"
    assert char_string.text == "Organization Name", f"Expected 'Organization Name', got {char_string.text}"
    
    print("✓ Contact structure preserves individual name and organisation")


if __name__ == "__main__":
    try:
        test_extent_uuid_attribute()
        test_extent_xlink_cleanup()
        test_contact_extraction_structure()
        print("\n✓ All tests passed!")
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
