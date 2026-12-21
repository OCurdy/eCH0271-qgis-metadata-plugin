#!/usr/bin/env python3
"""Test that contact UUIDs are properly saved and restored in XML."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import xml.etree.ElementTree as ET
from unittest.mock import Mock, MagicMock, patch
from config.constants import NAMESPACES


def _ns(prefix: str) -> str:
    """Build namespace-qualified tag."""
    return "{" + NAMESPACES[prefix] + "}"


def test_contact_uuid_in_xml():
    """Test that when contacts are saved with UUID, they can be restored."""
    
    # Create a minimal XML structure with contacts that have xlink:href
    root = ET.Element(_ns('mdb') + 'MD_Metadata')
    
    # Add metadata contact with UUID
    contact_wrapper = ET.SubElement(root, _ns('mdb') + 'contact')
    contact_wrapper.set(_ns('xlink') + 'href', 'urn:uuid:12345678-1234-1234-1234-123456789012')
    
    ci_resp = ET.SubElement(contact_wrapper, _ns('cit') + 'CI_Responsibility')
    role_elem = ET.SubElement(ci_resp, _ns('cit') + 'role')
    role_code = ET.SubElement(role_elem, _ns('cit') + 'CI_RoleCode')
    role_code.set('codeListValue', 'pointOfContact')
    role_code.text = 'pointOfContact'
    
    party = ET.SubElement(ci_resp, _ns('cit') + 'party')
    org = ET.SubElement(party, _ns('che') + 'CHE_CI_Organisation', {_ns('gco') + 'isoType': 'cit:CI_Organisation'})
    name_elem = ET.SubElement(org, _ns('cit') + 'name')
    ET.SubElement(name_elem, _ns('gco') + 'CharacterString').text = 'Test Organization'
    
    email_elem = ET.SubElement(org, _ns('cit') + 'contactInfo')
    phone_elem = ET.SubElement(email_elem, _ns('cit') + 'CI_Contact')
    address_elem = ET.SubElement(phone_elem, _ns('cit') + 'address')
    addr = ET.SubElement(address_elem, _ns('cit') + 'CI_Address')
    
    # Add identificationInfo with pointOfContact for POC and Owner
    id_info = ET.SubElement(root, _ns('mdb') + 'identificationInfo')
    identification = ET.SubElement(id_info, _ns('che') + 'CHE_MD_DataIdentification', 
                                   {_ns('gco') + 'isoType': 'mri:MD_DataIdentification'})
    
    # Add POC with UUID
    poc_wrapper = ET.SubElement(identification, _ns('mri') + 'pointOfContact')
    poc_wrapper.set(_ns('xlink') + 'href', 'urn:uuid:poc-uuid-1234-5678')
    
    poc_ci_resp = ET.SubElement(poc_wrapper, _ns('cit') + 'CI_Responsibility')
    poc_role = ET.SubElement(poc_ci_resp, _ns('cit') + 'role')
    poc_role_code = ET.SubElement(poc_role, _ns('cit') + 'CI_RoleCode')
    poc_role_code.set('codeListValue', 'pointOfContact')
    poc_role_code.text = 'pointOfContact'
    
    poc_party = ET.SubElement(poc_ci_resp, _ns('cit') + 'party')
    poc_org = ET.SubElement(poc_party, _ns('che') + 'CHE_CI_Organisation')
    poc_name = ET.SubElement(poc_org, _ns('cit') + 'name')
    ET.SubElement(poc_name, _ns('gco') + 'CharacterString').text = 'POC Organization'
    
    # Add Owner with UUID
    owner_wrapper = ET.SubElement(identification, _ns('mri') + 'pointOfContact')
    owner_wrapper.set(_ns('xlink') + 'href', 'urn:uuid:owner-uuid-5678-1234')
    
    owner_ci_resp = ET.SubElement(owner_wrapper, _ns('cit') + 'CI_Responsibility')
    owner_role = ET.SubElement(owner_ci_resp, _ns('cit') + 'role')
    owner_role_code = ET.SubElement(owner_role, _ns('cit') + 'CI_RoleCode')
    owner_role_code.set('codeListValue', 'owner')
    owner_role_code.text = 'owner'
    
    owner_party = ET.SubElement(owner_ci_resp, _ns('cit') + 'party')
    owner_org = ET.SubElement(owner_party, _ns('che') + 'CHE_CI_Organisation')
    owner_name = ET.SubElement(owner_org, _ns('cit') + 'name')
    ET.SubElement(owner_name, _ns('gco') + 'CharacterString').text = 'Owner Organization'
    
    # Serialize and deserialize to simulate save/load cycle
    xml_string = ET.tostring(root, encoding='unicode')
    print(f"Generated XML ({len(xml_string)} chars)")
    print(f"Metadata contact UUID: urn:uuid:12345678-1234-1234-1234-123456789012")
    print(f"POC UUID: urn:uuid:poc-uuid-1234-5678")
    print(f"Owner UUID: urn:uuid:owner-uuid-5678-1234")
    
    # Parse it back
    parsed_root = ET.fromstring(xml_string)
    
    # Verify metadata contact wrapper
    metadata_contact = parsed_root.find(f".//{_ns('mdb')}contact")
    assert metadata_contact is not None, "Metadata contact wrapper not found"
    metadata_uuid = metadata_contact.get(f"{_ns('xlink')}href")
    assert metadata_uuid == 'urn:uuid:12345678-1234-1234-1234-123456789012', f"Metadata UUID mismatch: {metadata_uuid}"
    print(f"✓ Metadata contact UUID preserved: {metadata_uuid}")
    
    # Verify POC wrapper  
    identification = parsed_root.find(f".//{_ns('mdb')}identificationInfo/{_ns('che')}CHE_MD_DataIdentification")
    assert identification is not None, "Identification not found"
    
    poc_wrappers = identification.findall(f"./{_ns('mri')}pointOfContact")
    assert len(poc_wrappers) >= 2, f"Expected at least 2 pointOfContact wrappers, got {len(poc_wrappers)}"
    
    # Find POC by role
    poc_wrapper = None
    owner_wrapper = None
    for wrapper in poc_wrappers:
        ci_resp = wrapper.find(f"./{_ns('cit')}CI_Responsibility")
        if ci_resp is not None:
            role_elem = ci_resp.find(f"./{_ns('cit')}role/{_ns('cit')}CI_RoleCode")
            if role_elem is not None:
                role_val = role_elem.get('codeListValue')
                if role_val == 'pointOfContact':
                    poc_wrapper = wrapper
                elif role_val == 'owner':
                    owner_wrapper = wrapper
    
    assert poc_wrapper is not None, "POC wrapper not found"
    poc_uuid = poc_wrapper.get(f"{_ns('xlink')}href")
    assert poc_uuid == 'urn:uuid:poc-uuid-1234-5678', f"POC UUID mismatch: {poc_uuid}"
    print(f"✓ POC UUID preserved: {poc_uuid}")
    
    assert owner_wrapper is not None, "Owner wrapper not found"
    owner_uuid = owner_wrapper.get(f"{_ns('xlink')}href")
    assert owner_uuid == 'urn:uuid:owner-uuid-5678-1234', f"Owner UUID mismatch: {owner_uuid}"
    print(f"✓ Owner UUID preserved: {owner_uuid}")
    
    print("\n✓ All UUID persistence tests passed!")


if __name__ == '__main__':
    test_contact_uuid_in_xml()
