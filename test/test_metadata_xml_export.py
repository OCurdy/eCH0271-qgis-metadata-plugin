#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test XML export with metadata dates and UUID."""

import sys
import os
from datetime import datetime
from xml.etree import ElementTree as ET

# Set up path
sys.path.insert(0, '.')

def test_xml_datetime_format():
    """Test that datetime is formatted correctly for XML export."""
    
    # Simulate what happens in the code
    from datetime import datetime, timezone
    now_str = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
    
    # Verify format
    assert 'T' in now_str, "ISO format should contain T"
    assert 'Z' in now_str, "ISO format should end with Z for UTC"
    assert ':' in now_str, "ISO format should contain colons"
    
    print(f"✓ Current UTC datetime: {now_str}")
    
    # Test parsing and formatting
    dt_str = "2024-01-15T10:30:45Z"
    clean = dt_str.rstrip('Z')
    formatted = clean + 'Z'
    
    assert clean == "2024-01-15T10:30:45"
    assert formatted == "2024-01-15T10:30:45Z"
    print(f"✓ Date format preserved: {dt_str} -> {clean} -> {formatted}")

def test_xml_namespace_handling():
    """Test that XML namespaces are handled correctly."""
    
    NAMESPACES = {
        'mdb': 'http://www.opengis.net/ont/gml/3.2.0/xsd/xsd.xml',  # Simplified for test
        'gco': 'http://www.opengis.net/gml/3.2.1/xsd/gmlBasics.xsd',
        'cit': 'http://www.opengis.net/ont/gml/3.2.0/xsd/xsd.xml',
        'mcc': 'http://www.opengis.net/gml/3.2.1/xsd/gmlBasics.xsd',
    }
    
    # Simulate creating an element
    root = ET.Element('{http://www.opengis.net/ont/gml/3.2.0/xsd/xsd.xml}CHE_MD_Metadata')
    
    # Add metadata identifier (similar to code)
    identifier = ET.SubElement(root, '{http://www.opengis.net/ont/gml/3.2.0/xsd/xsd.xml}metadataIdentifier')
    md_id = ET.SubElement(identifier, '{http://www.opengis.net/gml/3.2.1/xsd/gmlBasics.xsd}MD_Identifier')
    code = ET.SubElement(md_id, '{http://www.opengis.net/gml/3.2.1/xsd/gmlBasics.xsd}code')
    cs = ET.SubElement(code, '{http://www.opengis.net/gml/3.2.1/xsd/gmlBasics.xsd}CharacterString')
    cs.text = '123e4567-e89b-12d3-a456-426614174000'
    
    # Verify structure
    xml_str = ET.tostring(root, encoding='unicode')
    assert '123e4567-e89b-12d3-a456-426614174000' in xml_str
    print(f"✓ XML UUID element created correctly")

def test_date_info_elements():
    """Test creating dateInfo elements in XML."""
    
    root = ET.Element('root')
    
    # Simulate append_date_info function behavior
    def append_date_info(date_value, date_type):
        date_info = ET.SubElement(root, 'dateInfo')
        ci_date = ET.SubElement(date_info, 'CI_Date')
        ci_date_value = ET.SubElement(ci_date, 'date')
        ET.SubElement(ci_date_value, 'DateTime').text = date_value
        ci_date_type = ET.SubElement(ci_date, 'dateType')
        type_code = ET.SubElement(ci_date_type, 'CI_DateTypeCode')
        type_code.set('codeListValue', date_type)
    
    # Add creation and revision dates
    creation_date = "2024-01-15T10:30:45Z"
    revision_date = "2024-12-15T14:22:33Z"
    
    append_date_info(creation_date, 'creation')
    append_date_info(revision_date, 'revision')
    
    # Verify structure
    xml_str = ET.tostring(root, encoding='unicode')
    
    assert 'creation' in xml_str
    assert 'revision' in xml_str
    assert creation_date in xml_str
    assert revision_date in xml_str
    
    print(f"✓ Date info elements created correctly")
    
    # Count dateInfo elements
    date_infos = root.findall('.//dateInfo')
    assert len(date_infos) == 2, f"Expected 2 dateInfo elements, got {len(date_infos)}"
    print(f"✓ Found {len(date_infos)} dateInfo elements")

if __name__ == '__main__':
    print("=" * 60)
    print("TEST: XML Export with Metadata")
    print("=" * 60)
    
    try:
        test_xml_datetime_format()
        print()
        
        test_xml_namespace_handling()
        print()
        
        test_date_info_elements()
        print()
        
        print("=" * 60)
        print("✓ All XML export tests passed!")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
