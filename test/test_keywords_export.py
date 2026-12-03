#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test script to verify thesaurus-based keywords export to XML."""

import sys
sys.path.insert(0, '.')

from datetime import datetime
from xml.etree import ElementTree as ET
from config.thesaurus_manager import ThesaurusManager
from config.constants import LANGUAGES, NAMESPACES

def q(prefix, name):
    """Return qualified namespace tag."""
    uri = NAMESPACES.get(prefix, '')
    return f'{{{uri}}}{name}'

def test_keywords_export():
    """Test keywords export with multilingual support."""
    
    # Initialize thesaurus manager
    mgr = ThesaurusManager('.')
    
    # Simulate selected keywords (as they would be in self.selected_keywords)
    selected_keywords = []
    
    # Get first 2 keywords from geocat.ch
    geocat_concepts = mgr.get_concepts_by_thesaurus('geocat.ch')
    for i, concept in enumerate(geocat_concepts[:2]):
        selected_keywords.append({
            'id': concept['id'],
            'labels': concept['prefLabel'],
            'thesaurus': 'geocat.ch',
            'type': 'theme',
        })
    
    # Get 1 keyword from GEMET
    gemet_concepts = mgr.get_concepts_by_thesaurus('GEMET-Themes')
    if gemet_concepts:
        selected_keywords.append({
            'id': gemet_concepts[0]['id'],
            'labels': gemet_concepts[0]['prefLabel'],
            'thesaurus': 'GEMET-Themes',
            'type': 'theme',
        })
    
    print(f"Testing with {len(selected_keywords)} selected keywords:\n")
    
    # Group keywords by thesaurus
    keywords_by_thesaurus = {}
    for kw in selected_keywords:
        thesaurus = kw['thesaurus']
        if thesaurus not in keywords_by_thesaurus:
            keywords_by_thesaurus[thesaurus] = {
                'type': kw['type'],
                'keywords': []
            }
        keywords_by_thesaurus[thesaurus]['keywords'].append(kw['labels'])
    
    # Generate XML for each thesaurus group
    root = ET.Element(q('mdb', 'MD_Metadata'))
    for prefix, uri in NAMESPACES.items():
        ET.register_namespace(prefix, uri)
    
    identification = ET.SubElement(root, q('mri', 'identificationInfo'))
    
    for thesaurus_name, kw_data in keywords_by_thesaurus.items():
        print(f"\n{'='*60}")
        print(f"Thesaurus: {thesaurus_name} ({len(kw_data['keywords'])} keywords)")
        print(f"Type: {kw_data['type']}")
        print(f"{'='*60}\n")
        
        keyword_group = ET.SubElement(identification, q('mri', 'descriptiveKeywords'))
        md_keywords = ET.SubElement(keyword_group, q('mri', 'MD_Keywords'))

        # Add all keywords for this thesaurus
        for labels_dict in kw_data['keywords']:
            print(f"Keyword: {labels_dict}")
            
            keyword_elem = ET.SubElement(md_keywords, q('mri', 'keyword'))
            keyword_elem.set(q('xsi', 'type'), 'lan:PT_FreeText_PropertyType')
            
            # Default value (German if available, otherwise first available)
            default_label = labels_dict.get('de') or labels_dict.get('DE') or next(iter(labels_dict.values()))
            ET.SubElement(keyword_elem, q('gco', 'CharacterString')).text = default_label

            # Add multilingual text
            free_text = ET.SubElement(keyword_elem, q('lan', 'PT_FreeText'))
            for lang in LANGUAGES:
                label = labels_dict.get(lang.lower()) or labels_dict.get(lang)
                if label:
                    text_group = ET.SubElement(free_text, q('lan', 'textGroup'))
                    localised = ET.SubElement(text_group, q('lan', 'LocalisedCharacterString'),
                                             {'locale': '#' + lang})
                    localised.text = label
                    print(f"  {lang}: {label}")
            print()

        # Add keyword type
        if kw_data['type']:
            keyword_type_element = ET.SubElement(md_keywords, q('mri', 'type'))
            keyword_type_code = ET.SubElement(keyword_type_element, q('mri', 'MD_KeywordTypeCode'))
            keyword_type_code.set('codeListValue', kw_data['type'])

        # Add thesaurus reference
        if thesaurus_name:
            thesaurus_element = ET.SubElement(md_keywords, q('mri', 'thesaurusName'))
            thesaurus_citation = ET.SubElement(thesaurus_element, q('cit', 'CI_Citation'))
            
            # Thesaurus info
            thesaurus_info = mgr.get_thesaurus(thesaurus_name)
            
            thesaurus_title = ET.SubElement(thesaurus_citation, q('cit', 'title'))
            anchor = ET.SubElement(thesaurus_title, q('gcx', 'Anchor'))
            if thesaurus_info.get('url'):
                anchor.set('{http://www.w3.org/1999/xlink}href', thesaurus_info['url'])
            anchor.text = thesaurus_info.get('title', thesaurus_name)
            
            # Publication date
            date_elem = ET.SubElement(thesaurus_citation, q('cit', 'date'))
            ci_date = ET.SubElement(date_elem, q('cit', 'CI_Date'))
            date_value = ET.SubElement(ci_date, q('cit', 'date'))
            ET.SubElement(date_value, q('gco', 'Date')).text = datetime.now().strftime('%Y-%m-%d')
            date_type = ET.SubElement(ci_date, q('cit', 'dateType'))
            date_code = ET.SubElement(date_type, q('cit', 'CI_DateTypeCode'))
            date_code.set('codeListValue', 'publication')
    
    # Format and print XML
    xml_str = ET.tostring(root, encoding='unicode')
    print("\n" + "="*60)
    print("Generated XML:")
    print("="*60)
    print(xml_str[:2000])  # First 2000 chars
    print("\n... (XML truncated for display)\n")
    
    # Save to file for inspection
    output_file = 'test_keywords_output.xml'
    tree = ET.ElementTree(root)
    tree.write(output_file, encoding='utf-8', xml_declaration=True)
    print(f"Full XML saved to: {output_file}")
    
    return True

if __name__ == '__main__':
    try:
        success = test_keywords_export()
        if success:
            print("\n✅ Thesaurus keywords export test completed successfully!")
            sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
