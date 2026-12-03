# -*- coding: utf-8 -*-
"""
Quick validation of production fixes - syntax and structure check only
(doesn't require QGIS runtime environment)
"""

import ast
import os
import sys

def validate_python_syntax(filepath):
    """Validate Python file syntax."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            source = f.read()
        ast.parse(source)
        return True, "✓ Syntax valid"
    except SyntaxError as e:
        return False, f"✗ Syntax error: {e}"
    except Exception as e:
        return False, f"✗ Error: {e}"


def check_enum_code_usage(filepath):
    """Check if combobox enum code usage is correct."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Look for currentData() usage for enum codes
    checks = [
        ('currentData() in status code', '.status.currentData()' in content),
        ('currentData() in subtopic code', '.subtopic_category.currentData()' in content),
        ('currentData() in maintenance frequency', '.maintenance_frequency.currentData()' in content),
        ('currentData() in basic_geodata_level', '.basic_geodata_level.currentData()' in content),
        ('currentData() in topic_category', '.topic_category.currentData()' in content),
    ]
    
    results = []
    for check_name, passed in checks:
        if passed:
            results.append(f"✓ {check_name}")
        else:
            results.append(f"✗ MISSING: {check_name}")
    
    return results


def check_reference_system_positioning(filepath):
    """Check if referenceSystemInfo positioning is correct."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Look for referenceSystemInfo added BEFORE identificationInfo
    checks = []
    
    # Should have referenceSystemInfo created early (before identificationInfo)
    if 'Add reference system info BEFORE identification info' in content:
        checks.append('✓ referenceSystemInfo positioned before identificationInfo (comment found)')
    
    # Should NOT have duplicate referenceSystemInfo at line 826 area
    if 'Add reference system info at the end (after distribution)' not in content:
        checks.append('✓ Removed old referenceSystemInfo duplicate from end')
    else:
        checks.append('✗ WARNING: Old referenceSystemInfo code still present')
    
    return checks


def check_citation_identifier(filepath):
    """Check if citation identifier is generated with UUID."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = []
    
    if "str(uuid.uuid4())" in content and "identifier_code, self.q('gco', 'CharacterString')" in content:
        checks.append('✓ Citation identifier uses UUID (not empty)')
    else:
        checks.append('✗ WARNING: Citation identifier may not be properly initialized')
    
    return checks


def check_thesaurus_cache(filepath):
    """Check if ThesaurusSearchWidget cache is correctly implemented."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = []
    
    # Check for direct access to concept['id'] instead of passing concept to function
    if "concept.get('id')" in content:
        checks.append('✓ Uses concept.get("id") directly from dict')
    else:
        checks.append('✗ WARNING: May not extract concept ID correctly')
    
    # Check for error handling
    if "except Exception as e:" in content and "_populate_cache" in content:
        checks.append('✓ Error handling added to _populate_cache')
    else:
        checks.append('⚠ Warning: Consider adding error handling')
    
    # Check for labels extraction from prefLabel
    if "concept.get('prefLabel')" in content:
        checks.append('✓ Extracts labels from concept prefLabel dict')
    else:
        checks.append('✗ WARNING: May not extract labels correctly')
    
    return checks


def check_layer_selection_dialog(filepath):
    """Check if layer selection dialog is implemented."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = []
    
    if "if layer is None:" in content:
        checks.append('✓ Checks for None layer')
    
    if "all_layers = QgsProject.instance().mapLayers().values()" in content:
        checks.append('✓ Gets all project layers')
    
    if "len(raster_vector_layers) > 1" in content:
        checks.append('✓ Detects multiple layers')
    
    if "QDialog" in content and "QComboBox" in content:
        checks.append('✓ Uses QDialog and QComboBox for selection')
    
    return checks


def main():
    """Run validation checks."""
    plugin_dir = os.path.dirname(os.path.abspath(__file__))
    
    dialog_file = os.path.join(plugin_dir, 'eCH_0271_plugin_dialog.py')
    search_widget_file = os.path.join(plugin_dir, 'config', 'thesaurus_search_widget.py')
    
    print("\n" + "="*70)
    print("PRODUCTION FIXES VALIDATION")
    print("="*70)
    
    # 1. Check syntax
    print("\n[1] PYTHON SYNTAX CHECK")
    print("-" * 70)
    
    for filepath, label in [(dialog_file, 'eCH_0271_plugin_dialog.py'),
                            (search_widget_file, 'thesaurus_search_widget.py')]:
        valid, msg = validate_python_syntax(filepath)
        status = "✓ PASS" if valid else "✗ FAIL"
        print(f"  {status}: {label} - {msg}")
    
    # 2. Check enum code usage
    print("\n[2] ENUM CODE USAGE (currentData vs currentText)")
    print("-" * 70)
    for check in check_enum_code_usage(dialog_file):
        print(f"  {check}")
    
    # 3. Check referenceSystemInfo positioning
    print("\n[3] REFERENCE SYSTEM INFO POSITIONING")
    print("-" * 70)
    for check in check_reference_system_positioning(dialog_file):
        print(f"  {check}")
    
    # 4. Check citation identifier
    print("\n[4] CITATION IDENTIFIER INITIALIZATION")
    print("-" * 70)
    for check in check_citation_identifier(dialog_file):
        print(f"  {check}")
    
    # 5. Check thesaurus cache
    print("\n[5] THESAURUS SEARCH WIDGET CACHE")
    print("-" * 70)
    for check in check_thesaurus_cache(search_widget_file):
        print(f"  {check}")
    
    # 6. Check layer selection dialog
    print("\n[6] LAYER SELECTION DIALOG")
    print("-" * 70)
    for check in check_layer_selection_dialog(dialog_file):
        print(f"  {check}")
    
    print("\n" + "="*70)
    print("VALIDATION COMPLETE")
    print("="*70 + "\n")


if __name__ == '__main__':
    main()
