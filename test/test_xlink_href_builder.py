"""Test XLinkHrefBuilder for generating correct xlink:href URLs."""

import sys
import os

# Import directly without going through config/__init__.py which requires QGIS
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Direct import of the module
import importlib.util
spec = importlib.util.spec_from_file_location(
    "xlink_href_builder",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "managers", "xlink_href_builder.py")
)
xlink_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(xlink_module)
XLinkHrefBuilder = xlink_module.XLinkHrefBuilder


def test_contact_href_generation():
    """Test that contact href URLs are generated correctly."""
    contact_uuid = "9d0708c0-cd33-4c0d-93e3-25806ff595e0"
    
    href = XLinkHrefBuilder.build_contact_href(
        contact_uuid,
        process="cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact"
    )
    
    print("[Test] Contact href generation")
    print(f"  UUID: {contact_uuid}")
    print(f"  Generated: {href}")
    
    # Verify structure
    assert href.startswith("local://srv/api/registries/entries/"), "Should start with registries entries URL"
    assert contact_uuid in href, "Should contain the UUID"
    assert "lang=ger,fre,ita,eng,roh" in href, "Should include all languages"
    assert "process=cit:role" in href, "Should include process parameter"
    assert "schema=iso19115-3.2018.che" in href, "Should include schema parameter"
    
    print("  ✓ Contact href structure is correct")


def test_keyword_href_generation():
    """Test that keyword href URLs are generated correctly."""
    thesaurus = "local.theme.geocat.ch"
    
    href = XLinkHrefBuilder.build_keyword_href(thesaurus=thesaurus)
    
    print("\n[Test] Keyword href generation")
    print(f"  Thesaurus: {thesaurus}")
    print(f"  Generated: {href}")
    
    # Verify structure
    assert href.startswith("https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/keyword"), "Should use HTTPS URL"
    assert f"thesaurus={thesaurus}" in href, "Should include thesaurus parameter"
    assert "skipdescriptivekeywords=true" in href, "Should include skip descriptive keywords"
    assert "lang=ger,fre,ita,eng,roh" in href, "Should include all languages"
    
    print("  ✓ Keyword href structure is correct")


def test_uuid_extraction():
    """Test that UUIDs can be extracted from href URLs."""
    test_uuid = "9d0708c0-cd33-4c0d-93e3-25806ff595e0"
    href = XLinkHrefBuilder.build_contact_href(test_uuid)
    
    print("\n[Test] UUID extraction from href")
    print(f"  Original UUID: {test_uuid}")
    print(f"  Href: {href}")
    
    extracted = XLinkHrefBuilder.extract_uuid_from_href(href)
    print(f"  Extracted: {extracted}")
    
    assert extracted is not None, "Should extract UUID from href"
    assert extracted.lower() == test_uuid.lower(), f"Extracted UUID should match original"
    
    print("  ✓ UUID extraction works correctly")


def test_custom_languages():
    """Test that custom language lists can be used."""
    contact_uuid = "test-uuid-123"
    custom_langs = ["ger", "fre"]
    
    href = XLinkHrefBuilder.build_contact_href(
        contact_uuid,
        languages=custom_langs
    )
    
    print("\n[Test] Custom languages")
    print(f"  Languages: {custom_langs}")
    print(f"  Generated: {href}")
    
    assert "lang=ger,fre" in href, "Should use only specified languages"
    assert "eng" not in href, "Should not include unspecified languages"
    
    print("  ✓ Custom languages work correctly")


def test_comparison_with_examples():
    """Test that generated URLs match the expected format from the user."""
    # User provided example for contacts:
    # local://srv/api/registries/entries/9d0708c0-cd33-4c0d-93e3-25806ff595e0?lang=ger,fre,ita,eng&process=cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact&schema=iso19115-3.2018.che
    
    # User provided example for keywords:
    # https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/keyword?skipdescriptivekeywords=true&thesaurus=local.theme.geocat.ch&id=&multiple=false&lang=ger,fre,ita,eng,roh
    
    print("\n[Test] Comparison with user examples")
    
    # Test contact URL format
    contact_uuid = "9d0708c0-cd33-4c0d-93e3-25806ff595e0"
    contact_href = XLinkHrefBuilder.build_contact_href(
        contact_uuid,
        languages=["ger", "fre", "ita", "eng"],  # User example has these
        process="cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact"
    )
    
    print(f"\n  Contact URL:")
    print(f"    Generated: {contact_href}")
    
    # Check key components
    assert "local://srv/api/registries/entries/" in contact_href
    assert contact_uuid in contact_href
    assert "lang=ger,fre,ita,eng" in contact_href
    assert "schema=iso19115-3.2018.che" in contact_href
    
    # Test keyword URL format  
    keyword_href = XLinkHrefBuilder.build_keyword_href()
    print(f"\n  Keyword URL:")
    print(f"    Generated: {keyword_href}")
    
    # Check key components
    assert "https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/keyword" in keyword_href
    assert "thesaurus=local.theme.geocat.ch" in keyword_href
    assert "skipdescriptivekeywords=true" in keyword_href
    assert "multiple=false" in keyword_href
    
    print("\n  ✓ URLs match expected format")


def run_all_tests():
    """Run all tests."""
    print("=" * 70)
    print("Testing XLinkHrefBuilder")
    print("=" * 70)
    
    try:
        test_contact_href_generation()
        test_keyword_href_generation()
        test_uuid_extraction()
        test_custom_languages()
        test_comparison_with_examples()
        
        print("\n" + "=" * 70)
        print("✅ All XLinkHrefBuilder tests passed!")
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
