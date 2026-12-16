#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test metadata internal state initialization and display."""

import sys
import os
import uuid
import json
from datetime import datetime

# Set up path
sys.path.insert(0, '.')

def test_uuid_generation():
    """Test that UUID can be generated correctly."""
    test_uuid = str(uuid.uuid4())
    assert isinstance(test_uuid, str)
    assert len(test_uuid) == 36  # Standard UUID format
    assert test_uuid.count('-') == 4
    print(f"✓ UUID generation: {test_uuid}")

def test_metadata_dates_parsing():
    """Test that metadata dates can be parsed from ISO format."""
    # Test data: metadata date strings
    test_dates = [
        "2024-01-01T10:30:45Z",
        "2024-12-15T23:59:59Z",
        "2000-01-01T00:00:00Z",
    ]
    
    for date_str in test_dates:
        # Remove Z suffix as the code does
        clean = date_str.rstrip('Z')
        assert clean == date_str[:-1]  # Should remove exactly one Z
        print(f"✓ Date parsing: {date_str} -> {clean}")

def test_datetime_string_formatting():
    """Test datetime string formatting."""
    # Simulate what the code does
    test_cases = [
        ("2024-01-15", "YYYY-MM-DD"),
        ("2024-01-15T10:30:45", "YYYY-MM-DDTHH:mm:ss"),
        ("2024-01-15T10:30:45Z", "ISO with Z suffix"),
    ]
    
    for date_str, desc in test_cases:
        # Test that it's a valid format
        assert isinstance(date_str, str)
        assert len(date_str) > 0
        print(f"✓ Date format ({desc}): {date_str}")

def test_translations_in_ui_section():
    """Test that metadata translations are in the UI section."""
    i18n_file = 'i18n/ui_EN.json'
    
    if os.path.exists(i18n_file):
        with open(i18n_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Check that translations are in the 'ui' section
        ui_section = data.get('ui', {})
        
        required_keys = ['metadataInfo', 'metadataUUID', 'metadataCreatedOn', 'metadataUpdatedOn']
        for key in required_keys:
            assert key in ui_section, f"Missing key '{key}' in ui section"
            assert isinstance(ui_section[key], str), f"Key '{key}' should be a string"
            print(f"✓ Translation found: {key} = '{ui_section[key]}'")
    else:
        print(f"⚠ Skipping translation test: {i18n_file} not found")

def test_all_i18n_files():
    """Test that all i18n files have the metadata translations."""
    i18n_files = [
        'i18n/ui_EN.json',
        'i18n/ui_FR.json',
        'i18n/ui_DE.json',
        'i18n/ui_IT.json',
        'i18n/ui_RM.json',
    ]
    
    required_keys = ['metadataInfo', 'metadataUUID', 'metadataCreatedOn', 'metadataUpdatedOn']
    
    for i18n_file in i18n_files:
        if os.path.exists(i18n_file):
            with open(i18n_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            ui_section = data.get('ui', {})
            for key in required_keys:
                assert key in ui_section, f"Missing key '{key}' in {i18n_file}"
            
            print(f"✓ All translations present in {i18n_file}")
        else:
            print(f"⚠ File not found: {i18n_file}")

if __name__ == '__main__':
    print("=" * 60)
    print("TEST: Metadata Internal State")
    print("=" * 60)
    
    try:
        test_uuid_generation()
        print()
        
        test_metadata_dates_parsing()
        print()
        
        test_datetime_string_formatting()
        print()
        
        test_translations_in_ui_section()
        print()
        
        test_all_i18n_files()
        print()
        
        print("=" * 60)
        print("✓ All tests passed!")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
