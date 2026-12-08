# -*- coding: utf-8 -*-
"""Contact management for eCH-0271 metadata."""

import json
from typing import Dict, List, Optional


class ContactsManager:
    """
    Manages contact (CI_Responsibility) data for metadata.
    
    Handles extraction, storage, and XML generation of contact information
    from both manual entry and Elasticsearch search results.
    """
    
    CONTACT_ROLES = [
        'pointOfContact',
        'author',
        'resourceProvider',
        'custodian',
        'owner',
        'user',
        'distributor',
        'originator',
        'principalInvestigator',
        'processor',
        'publisher',
        'editor',
    ]
    
    def __init__(self):
        """Initialize contact manager."""
        self.contacts: List[Dict] = []
    
    def add_contact_from_search(self, name: str, email: str, org: str, 
                               multilingual_names: str = None) -> None:
        """
        Add a contact from Elasticsearch search result.
        
        Args:
            name: Contact name (default language)
            email: Contact email address
            org: Organization name
            multilingual_names: JSON string with multilingual names {lang: value}
        """
        contact = {
            'name': name,
            'email': email,
            'org': org,
            'multilingual_names': {},
            'source': 'elasticsearch'
        }
        
        # Parse multilingual names if provided
        if multilingual_names:
            try:
                contact['multilingual_names'] = json.loads(multilingual_names)
            except (json.JSONDecodeError, TypeError):
                contact['multilingual_names'] = {}
        
        self.contacts.append(contact)
    
    def add_contact_manual(self, name: str, email: str, org: str = '') -> None:
        """
        Add a contact manually entered.
        
        Args:
            name: Contact name
            email: Contact email
            org: Organization name (optional)
        """
        contact = {
            'name': name,
            'email': email,
            'org': org,
            'multilingual_names': {},
            'source': 'manual'
        }
        self.contacts.append(contact)
    
    def get_contact(self, index: int) -> Optional[Dict]:
        """
        Get contact at index.
        
        Args:
            index: Contact index
            
        Returns:
            Contact dict or None if index out of range
        """
        if 0 <= index < len(self.contacts):
            return self.contacts[index]
        return None
    
    def remove_contact(self, index: int) -> bool:
        """
        Remove contact at index.
        
        Args:
            index: Contact index
            
        Returns:
            True if removed, False if index out of range
        """
        if 0 <= index < len(self.contacts):
            self.contacts.pop(index)
            return True
        return False
    
    def get_all_contacts(self) -> List[Dict]:
        """Get all contacts."""
        return self.contacts.copy()
    
    def clear_contacts(self) -> None:
        """Remove all contacts."""
        self.contacts.clear()
    
    def get_name_for_language(self, contact_index: int, language: str) -> Optional[str]:
        """
        Get contact name for specific language.
        
        Args:
            contact_index: Contact index
            language: Language code (de, fr, it, en, rm)
            
        Returns:
            Name in specified language or None
        """
        contact = self.get_contact(contact_index)
        if not contact:
            return None
        
        multilingual = contact.get('multilingual_names', {})
        if language in multilingual:
            return multilingual[language]
        
        # Fallback to default name
        return contact.get('name')
    
    def export_to_dict(self) -> Dict:
        """
        Export all contacts as dictionary for serialization.
        
        Returns:
            Dict representation of all contacts
        """
        return {
            'contacts': self.contacts,
            'count': len(self.contacts)
        }
    
    def import_from_dict(self, data: Dict) -> None:
        """
        Import contacts from dictionary.
        
        Args:
            data: Dictionary with 'contacts' key containing list of contacts
        """
        if isinstance(data, dict) and 'contacts' in data:
            self.contacts = data.get('contacts', [])
    
    def to_xml_dict(self, contact_index: int) -> Optional[Dict]:
        """
        Convert contact to dict format for XML generation.
        
        Args:
            contact_index: Contact index
            
        Returns:
            Dict with keys: name, email, role, multilingual_names
        """
        contact = self.get_contact(contact_index)
        if not contact:
            return None
        
        return {
            'name': contact.get('name', ''),
            'email': contact.get('email', ''),
            'org': contact.get('org', ''),
            'multilingual_names': contact.get('multilingual_names', {}),
        }
