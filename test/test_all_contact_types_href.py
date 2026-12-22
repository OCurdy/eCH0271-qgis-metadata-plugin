"""Test that XML export generates correct xlink:href URLs for all contact types."""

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
    'xlink': 'http://www.w3.org/1999/xlink',
    'gco': 'http://standards.iso.org/iso/19115/-3/gco/1.0',
}


def test_metadata_contact_href():
    """Test metadata contact href generation."""
    print("[Test] Metadata contact (mdb:contact) href generation")
    
    root = ET.Element(f"{{{NAMESPACES['mdb']}}}MD_Metadata")
    contact_wrapper = ET.SubElement(root, f"{{{NAMESPACES['mdb']}}}contact")
    
    # Simulate what the dialog does
    uuid = "metadata-contact-uuid-12345"
    href_url = XLinkHrefBuilder.build_contact_href(uuid, process="cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact")
    
    contact_wrapper.set(f"{{{NAMESPACES['xlink']}}}show", "embed")
    contact_wrapper.set(f"{{{NAMESPACES['xlink']}}}href", href_url)
    
    xml_str = ET.tostring(root, encoding='unicode')
    
    print(f"  Generated mdb:contact href: {href_url}")
    
    # Verify
    assert "local://srv/api/registries/entries/metadata-contact-uuid-12345" in xml_str
    assert "process=cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact" in xml_str
    print("  ✓ Metadata contact href correct")


def test_resource_poc_href():
    """Test resource point of contact href generation."""
    print("\n[Test] Resource POC (mri:pointOfContact) href generation")
    
    root = ET.Element(f"{{{NAMESPACES['mri']}}}MD_DataIdentification")
    poc_wrapper = ET.SubElement(root, f"{{{NAMESPACES['mri']}}}pointOfContact")
    
    # Simulate what the dialog does
    uuid = "poc-uuid-67890"
    href_url = XLinkHrefBuilder.build_contact_href(uuid, process="cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact")
    
    poc_wrapper.set(f"{{{NAMESPACES['xlink']}}}show", "embed")
    poc_wrapper.set(f"{{{NAMESPACES['xlink']}}}href", href_url)
    
    xml_str = ET.tostring(root, encoding='unicode')
    
    print(f"  Generated mri:pointOfContact href: {href_url}")
    
    # Verify
    assert "local://srv/api/registries/entries/poc-uuid-67890" in xml_str
    assert "pointOfContact" in xml_str
    print("  ✓ Resource POC href correct")


def test_resource_owner_href():
    """Test resource owner href generation."""
    print("\n[Test] Resource Owner (mri:pointOfContact with owner role) href generation")
    
    root = ET.Element(f"{{{NAMESPACES['mri']}}}MD_DataIdentification")
    owner_wrapper = ET.SubElement(root, f"{{{NAMESPACES['mri']}}}pointOfContact")
    
    # Simulate what the dialog does for owner
    uuid = "owner-uuid-54321"
    href_url = XLinkHrefBuilder.build_contact_href(uuid, process="cit:role/cit:CI_RoleCode/@codeListValue~owner")
    
    owner_wrapper.set(f"{{{NAMESPACES['xlink']}}}show", "embed")
    owner_wrapper.set(f"{{{NAMESPACES['xlink']}}}href", href_url)
    
    xml_str = ET.tostring(root, encoding='unicode')
    
    print(f"  Generated owner href: {href_url}")
    
    # Verify
    assert "local://srv/api/registries/entries/owner-uuid-54321" in xml_str
    assert "process=cit:role/cit:CI_RoleCode/@codeListValue~owner" in xml_str
    print("  ✓ Resource owner href correct")


def test_all_hrefs_have_parameters():
    """Test that all contact hrefs include required parameters."""
    print("\n[Test] All hrefs include required parameters")
    
    # Test all three roles
    roles = {
        "pointOfContact": "poc-test",
        "owner": "owner-test",
        "resourceProvider": "provider-test"
    }
    
    for role, uuid in roles.items():
        href = XLinkHrefBuilder.build_contact_href(uuid, process=f"cit:role/cit:CI_RoleCode/@codeListValue~{role}")
        
        print(f"\n  Role: {role}")
        print(f"    URL: {href}")
        
        # Check required parameters
        assert "local://srv/api/registries/entries/" in href, f"Missing registry entries URL for {role}"
        assert uuid in href, f"Missing UUID for {role}"
        assert "lang=ger,fre,ita,eng,roh" in href, f"Missing languages for {role}"
        assert f"process=cit:role/cit:CI_RoleCode/@codeListValue~{role}" in href, f"Missing process for {role}"
        assert "schema=iso19115-3.2018.che" in href, f"Missing schema for {role}"
        
    print("\n  ✓ All roles have correct parameters")


def run_all_tests():
    """Run all tests."""
    print("=" * 70)
    print("Testing Contact xlink:href Generation for All Wrapper Types")
    print("=" * 70)
    
    try:
        test_metadata_contact_href()
        test_resource_poc_href()
        test_resource_owner_href()
        test_all_hrefs_have_parameters()
        
        print("\n" + "=" * 70)
        print("✅ All contact href tests passed!")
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
