"""Tests for contact extraction and XML generation."""

import unittest
from xml.etree import ElementTree as ET

try:
    from config.constants import NAMESPACES
    from config.managers.contact_manager import ContactManager

    HAS_QGIS = True
except ImportError:
    HAS_QGIS = False


@unittest.skipUnless(HAS_QGIS, "QGIS is required")
class TestContactManager(unittest.TestCase):
    def setUp(self):
        self.manager = ContactManager()

    def test_extracts_contact_from_responsibility_xml(self):
        xml = f"""
        <cit:CI_Responsibility
            xmlns:cit="{NAMESPACES['cit']}"
            xmlns:che="{NAMESPACES['che']}"
            xmlns:gco="{NAMESPACES['gco']}">
          <cit:role><cit:CI_RoleCode codeListValue="owner"/></cit:role>
          <cit:party>
            <che:CHE_CI_Organisation>
              <cit:name><gco:CharacterString>Office</gco:CharacterString></cit:name>
              <cit:individualName>
                <gco:CharacterString>Alice</gco:CharacterString>
              </cit:individualName>
              <cit:contactInfo><cit:CI_Contact><cit:address>
                <cit:CI_Address><cit:electronicMailAddress>
                  <gco:CharacterString>alice@example.test</gco:CharacterString>
                </cit:electronicMailAddress></cit:CI_Address>
              </cit:address></cit:CI_Contact></cit:contactInfo>
            </che:CHE_CI_Organisation>
          </cit:party>
        </cit:CI_Responsibility>
        """

        contact = self.manager.extract_ci_responsibility_from_xml(
            ET.fromstring(xml), "pointOfContact"
        )

        self.assertEqual(contact["role"], "owner")
        self.assertEqual(contact["organisation"], "Office")
        self.assertEqual(contact["individual_name"], "Alice")
        self.assertEqual(contact["email"], "alice@example.test")

    def test_updates_responsibility_role(self):
        element = ET.fromstring(f"""<cit:CI_Responsibility xmlns:cit="{NAMESPACES['cit']}">
              <cit:role><cit:CI_RoleCode codeListValue="pointOfContact"/>
              </cit:role>
            </cit:CI_Responsibility>""")

        self.manager.set_responsibility_role(element, "owner")

        role = element.find(f"./{{{NAMESPACES['cit']}}}role/{{{NAMESPACES['cit']}}}CI_RoleCode")
        self.assertEqual(role.get("codeListValue"), "owner")


if __name__ == "__main__":
    unittest.main()
