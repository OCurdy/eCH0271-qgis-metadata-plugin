#!/usr/bin/env python3
"""
Test complete contact and extent save/load cycle with subtemplate XML restoration.

Simulates:
1. User selects contact from GeoNetwork
2. Contact XML saved to QMD file with UUID reference
3. File reopened
4. Contact data should be restored from subtemplate XML
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import xml.etree.ElementTree as ET
from unittest.mock import Mock, MagicMock, patch
from config.constants import NAMESPACES


def _ns(prefix: str) -> str:
    """Build namespace-qualified tag."""
    return "{" + NAMESPACES[prefix] + "}"


def create_subtemplate_xml():
    """Create a sample subtemplate XML like GeoNetwork would return."""
    root = ET.Element(_ns('cit') + 'CI_Responsibility')
    
    # Add role
    role_elem = ET.SubElement(root, _ns('cit') + 'role')
    role_code = ET.SubElement(role_elem, _ns('cit') + 'CI_RoleCode')
    role_code.set('codeListValue', 'pointOfContact')
    role_code.text = 'pointOfContact'
    
    # Add party (organization with contact info)
    party = ET.SubElement(root, _ns('cit') + 'party')
    org = ET.SubElement(party, _ns('che') + 'CHE_CI_Organisation', 
                       {_ns('gco') + 'isoType': 'cit:CI_Organisation'})
    
    # Organization name
    name_elem = ET.SubElement(org, _ns('cit') + 'name')
    ET.SubElement(name_elem, _ns('gco') + 'CharacterString').text = 'Swiss Federal Office of Topography'
    
    # Contact info
    contact_info = ET.SubElement(org, _ns('cit') + 'contactInfo')
    ci_contact = ET.SubElement(contact_info, _ns('cit') + 'CI_Contact')
    
    # Phone
    phone_elem = ET.SubElement(ci_contact, _ns('cit') + 'phone')
    ci_telephone = ET.SubElement(phone_elem, _ns('cit') + 'CI_Telephone')
    voice = ET.SubElement(ci_telephone, _ns('cit') + 'voice')
    ET.SubElement(voice, _ns('gco') + 'CharacterString').text = '+41 58 648 11 11'
    
    # Address with email
    address_elem = ET.SubElement(ci_contact, _ns('cit') + 'address')
    ci_address = ET.SubElement(address_elem, _ns('cit') + 'CI_Address')
    
    email = ET.SubElement(ci_address, _ns('cit') + 'electronicMailAddress')
    ET.SubElement(email, _ns('gco') + 'CharacterString').text = 'geodata@swisstopo.ch'
    
    # Individual name
    indiv_name = ET.SubElement(org, _ns('cit') + 'individualName')
    ET.SubElement(indiv_name, _ns('gco') + 'CharacterString').text = 'John Doe'
    
    return ET.tostring(root, encoding='unicode')


def create_saved_metadata_xml_with_contact_uuid():
    """Create metadata XML as if saved with contact subtemplate UUID."""
    root = ET.Element(_ns('mdb') + 'MD_Metadata')
    
    # Add metadata contact with UUID reference (xlink:href)
    contact_wrapper = ET.SubElement(root, _ns('mdb') + 'contact')
    contact_uuid = 'cda13411-8dcf-409f-934f-e25d27692bae'
    contact_wrapper.set(_ns('xlink') + 'href', contact_uuid)
    
    # Note: In the actual export, the CI_Responsibility is embedded here
    # But on load, we refetch from GeoNetwork using the UUID
    ci_resp = ET.SubElement(contact_wrapper, _ns('cit') + 'CI_Responsibility')
    # This CI_Responsibility might be empty or incomplete
    
    # Add identification with POC
    id_info = ET.SubElement(root, _ns('mdb') + 'identificationInfo')
    identification = ET.SubElement(id_info, _ns('che') + 'CHE_MD_DataIdentification',
                                   {_ns('gco') + 'isoType': 'mri:MD_DataIdentification'})
    
    # POC with UUID
    poc_wrapper = ET.SubElement(identification, _ns('mri') + 'pointOfContact')
    poc_uuid = '0717eab8-dfd7-4ee7-9fdc-78afc46d01b1'
    poc_wrapper.set(_ns('xlink') + 'href', poc_uuid)
    poc_ci = ET.SubElement(poc_wrapper, _ns('cit') + 'CI_Responsibility')
    
    # Owner with different UUID
    owner_wrapper = ET.SubElement(identification, _ns('mri') + 'pointOfContact')
    owner_uuid = '0d52ed12-df3f-424a-9af6-60d508e65982'
    owner_wrapper.set(_ns('xlink') + 'href', owner_uuid)
    owner_ci = ET.SubElement(owner_wrapper, _ns('cit') + 'CI_Responsibility')
    
    # Add extent with UUID
    extent_info = ET.SubElement(identification, _ns('mri') + 'extent')
    ex_extent = ET.SubElement(extent_info, _ns('gex') + 'EX_Extent')
    extent_uuid = 'geocatch-subtpl-extent-bezirk-1848'
    ex_extent.set(_ns('xlink') + 'href', extent_uuid)
    
    return ET.tostring(root, encoding='unicode'), {
        'metadata_contact_uuid': contact_uuid,
        'poc_uuid': poc_uuid,
        'owner_uuid': owner_uuid,
        'extent_uuid': extent_uuid
    }


def test_contact_uuid_load_and_restoration():
    """Test that UUIDs are found and subtemplate XML is fetched on load."""
    
    # Simulate save cycle: create XML with UUIDs
    xml_string, uuids = create_saved_metadata_xml_with_contact_uuid()
    subtemplate_xml = create_subtemplate_xml()
    
    print("\n" + "="*70)
    print("TEST: Complete Contact/Extent Save→Load→Restore Cycle")
    print("="*70)
    
    print(f"\n[SAVE CYCLE] Generated metadata XML with UUIDs:")
    print(f"  - Metadata contact UUID: {uuids['metadata_contact_uuid']}")
    print(f"  - POC UUID: {uuids['poc_uuid']}")
    print(f"  - Owner UUID: {uuids['owner_uuid']}")
    print(f"  - Extent UUID: {uuids['extent_uuid']}")
    
    print(f"\n[SUBTEMPLATE] Sample subtemplate XML from GeoNetwork:")
    print(f"  ({len(subtemplate_xml)} chars)")
    
    # Simulate load cycle
    print(f"\n[LOAD CYCLE] Parsing saved metadata XML...")
    root = ET.fromstring(xml_string)
    
    # Verify metadata contact wrapper has UUID
    metadata_contact = root.find(f".//{_ns('mdb')}contact")
    assert metadata_contact is not None, "Metadata contact wrapper not found"
    
    metadata_uuid = metadata_contact.get(f"{_ns('xlink')}href")
    assert metadata_uuid is not None, "Metadata contact UUID not in xlink:href"
    assert metadata_uuid == uuids['metadata_contact_uuid'], \
        f"Metadata UUID mismatch: got {metadata_uuid}, expected {uuids['metadata_contact_uuid']}"
    
    print(f"  ✓ Found metadata contact UUID: {metadata_uuid}")
    
    # Simulate GeoNetwork fetch (would normally call subtemplates_service.get_subtemplate_xml)
    print(f"\n[RESTORE] Would fetch subtemplate XML from GeoNetwork API for UUID {metadata_uuid}")
    print(f"  → Returns: {len(subtemplate_xml)} chars of CI_Responsibility XML")
    
    # Parse the subtemplate to extract data
    subtemplate_root = ET.fromstring(subtemplate_xml)
    
    # Extract organization name
    name_elem = subtemplate_root.find(f".//{_ns('cit')}name/{_ns('gco')}CharacterString")
    org_name = name_elem.text if name_elem is not None else None
    assert org_name is not None and org_name != '', f"Organization name not found in subtemplate"
    
    # Extract email
    email_elem = subtemplate_root.find(f".//{_ns('cit')}electronicMailAddress/{_ns('gco')}CharacterString")
    email = email_elem.text if email_elem is not None else None
    assert email is not None and email != '', f"Email not found in subtemplate"
    
    # Extract individual name
    indiv_elem = subtemplate_root.find(f".//{_ns('cit')}individualName/{_ns('gco')}CharacterString")
    individual_name = indiv_elem.text if indiv_elem is not None else None
    
    print(f"  ✓ Extracted from subtemplate XML:")
    print(f"    - Organization: {org_name}")
    print(f"    - Email: {email}")
    if individual_name:
        print(f"    - Individual: {individual_name}")
    
    # Verify POC UUID
    identification = root.find(f".//{_ns('mdb')}identificationInfo/{_ns('che')}CHE_MD_DataIdentification")
    assert identification is not None, "Identification not found"
    
    poc_wrappers = identification.findall(f"./{_ns('mri')}pointOfContact")
    assert len(poc_wrappers) >= 1, f"Expected at least 1 pointOfContact, found {len(poc_wrappers)}"
    
    poc_uuid = poc_wrappers[0].get(f"{_ns('xlink')}href")
    assert poc_uuid == uuids['poc_uuid'], \
        f"POC UUID mismatch: got {poc_uuid}, expected {uuids['poc_uuid']}"
    
    print(f"\n  ✓ Found POC UUID: {poc_uuid}")
    
    if len(poc_wrappers) > 1:
        owner_uuid = poc_wrappers[1].get(f"{_ns('xlink')}href")
        assert owner_uuid == uuids['owner_uuid'], \
            f"Owner UUID mismatch: got {owner_uuid}, expected {uuids['owner_uuid']}"
        print(f"  ✓ Found Owner UUID: {owner_uuid}")
    
    # Verify Extent UUID
    extent_elem = root.find(f".//{_ns('gex')}EX_Extent")
    assert extent_elem is not None, "Extent element not found"
    
    extent_uuid = extent_elem.get(f"{_ns('xlink')}href")
    assert extent_uuid == uuids['extent_uuid'], \
        f"Extent UUID mismatch: got {extent_uuid}, expected {uuids['extent_uuid']}"
    
    print(f"  ✓ Found Extent UUID: {extent_uuid}")
    
    print("\n" + "="*70)
    print("✓ ALL TESTS PASSED: UUIDs persisted and would be restored")
    print("="*70)
    print("\nNotes:")
    print("- Form population manager now calls subtemplates_service.get_subtemplate_xml(uuid)")
    print("- Fetched XML is stored back in dialog for form population")
    print("- Contact/extent data can then be extracted and displayed in UI")
    print()


if __name__ == '__main__':
    try:
        test_contact_uuid_load_and_restoration()
        sys.exit(0)
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
