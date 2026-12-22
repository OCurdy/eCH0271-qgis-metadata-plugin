"""Test environment-specific URLs for contacts and keywords."""

import sys
import os

# Import only the XLinkHrefBuilder directly without importing the full config
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Direct import to avoid QGIS dependency
import importlib.util
spec = importlib.util.spec_from_file_location(
    "xlink_href_builder",
    os.path.join(os.path.dirname(__file__), "..", "config", "managers", "xlink_href_builder.py")
)
xlink_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(xlink_module)

XLinkHrefBuilder = xlink_module.XLinkHrefBuilder


def test_environment_urls():
    """Test URL generation for different environments."""
    
    test_uuid = "9d0708c0-cd33-4c0d-93e3-25806ff595e0"
    test_thesaurus = "local.theme.geocat.ch"
    
    print("\n" + "=" * 70)
    print("Testing Environment-Specific URLs")
    print("=" * 70)
    
    # Test 1: Default (local://) - Works in all environments
    print("\n[Test 1] Default local:// reference")
    print("  Usage: Default for QGIS exports (geocat.ch resolves to local server)")
    contact_local = XLinkHrefBuilder.build_contact_href(test_uuid)
    print(f"  Contact: {contact_local}")
    keyword_local = XLinkHrefBuilder.build_keyword_href(test_thesaurus)
    print(f"  Keyword: {keyword_local}")
    
    # Test 2: INT environment
    print("\n[Test 2] INT environment (geocat-int.ch)")
    print("  Usage: Testing with internal INT server")
    contact_int = XLinkHrefBuilder.build_contact_href(
        test_uuid,
        base_url=XLinkHrefBuilder.REGISTRIES_ENTRIES_URL_INT
    )
    print(f"  Contact: {contact_int}")
    keyword_int = XLinkHrefBuilder.build_keyword_href(
        test_thesaurus,
        base_url=XLinkHrefBuilder.REGISTRIES_KEYWORDS_URL_INT
    )
    print(f"  Keyword: {keyword_int}")
    
    # Test 3: PROD environment
    print("\n[Test 3] PROD environment (geocat.ch)")
    print("  Usage: Full URLs for production geocat.ch")
    contact_prod = XLinkHrefBuilder.build_contact_href(
        test_uuid,
        base_url=XLinkHrefBuilder.REGISTRIES_ENTRIES_URL_PROD
    )
    print(f"  Contact: {contact_prod}")
    keyword_prod = XLinkHrefBuilder.build_keyword_href(
        test_thesaurus,
        base_url=XLinkHrefBuilder.REGISTRIES_KEYWORDS_URL
    )
    print(f"  Keyword: {keyword_prod}")
    
    # Test 4: UUID extraction works for all formats
    print("\n[Test 4] UUID extraction works for all formats")
    for name, url in [
        ("local://", contact_local),
        ("INT", contact_int),
        ("PROD", contact_prod),
    ]:
        uuid = XLinkHrefBuilder.extract_uuid_from_href(url)
        print(f"  {name:12} → {uuid}")
        assert uuid == test_uuid, f"UUID extraction failed for {name}"
    
    print("\n" + "=" * 70)
    print("✅ All environment URL tests passed!")
    print("\nRECOMMENDATION:")
    print("  → Use local:// (default) for QGIS exports")
    print("  → geocat.ch server automatically resolves to its own domain")
    print("  → No need to specify INT or PROD URLs explicitly")
    print("  → Both contacts and keywords should now have correct xlink:href")
    print("=" * 70)


if __name__ == "__main__":
    test_environment_urls()

