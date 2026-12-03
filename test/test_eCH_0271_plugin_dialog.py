# coding=utf-8
"""Dialog test.

.. note:: This program is free software; you can redistribute it and/or modify
     it under the terms of the GNU General Public License as published by
     the Free Software Foundation; either version 2 of the License, or
     (at your option) any later version.

"""

__author__ = 'geocat@swisstopo.ch'
__date__ = '2026-11-30'
__copyright__ = 'Copyright 2026, swisstopo'

import unittest

from qgis.core import Qgis
from qgis.PyQt.QtWidgets import QDialogButtonBox, QDialog

from eCH_0271_plugin_dialog import eCH0271Dialog

from utilities import get_qgis_app
QGIS_APP = get_qgis_app()

if Qgis.QGIS_VERSION_INT >= 40000:
    OK_BUTTON = QDialogButtonBox.StandardButton.Ok
    CANCEL_BUTTON = QDialogButtonBox.StandardButton.Cancel
    ACCEPTED = QDialog.DialogCode.Accepted
    REJECTED = QDialog.DialogCode.Rejected
else:
    OK_BUTTON = QDialogButtonBox.Ok
    CANCEL_BUTTON = QDialogButtonBox.Cancel
    ACCEPTED = QDialog.Accepted
    REJECTED = QDialog.Rejected


class eCH0271DialogTest(unittest.TestCase):
    """Test dialog works."""

    def setUp(self):
        """Runs before each test."""
        self.dialog = eCH0271Dialog(None)

    def tearDown(self):
        """Runs after each test."""
        self.dialog = None

    def test_dialog_ok(self):
        """Test we can click OK."""
        button = self.dialog.button_box.button(OK_BUTTON)
        button.click()
        result = self.dialog.result()
        self.assertEqual(result, ACCEPTED)

    def test_dialog_cancel(self):
        """Test we can click cancel."""
        button = self.dialog.button_box.button(CANCEL_BUTTON)
        button.click()
        result = self.dialog.result()
        self.assertEqual(result, REJECTED)

    def test_dialog_has_four_tabs(self):
        """The metadata form exposes the four requested sections."""
        self.assertEqual(self.dialog.tabs.count(), 4)

    def test_build_xml_contains_identification_and_resource_scope(self):
        """Generated XML contains core identification elements."""
        self.dialog.title_fields['DE'].setText('Test geodata')
        self.dialog.abstract_fields['DE'].setPlainText('Test abstract')
        self.dialog.resource_poc_name.setText('Federal office')

        xml = self.dialog.build_xml()

        self.assertIn(b'Test geodata', xml)
        self.assertIn(b'CHE_MD_DataIdentification', xml)
        self.assertIn(b'codeListValue="dataset"', xml)

    def test_xsd_validation_returns_a_verdict(self):
        """XSD validation always returns a validity flag and a readable message."""
        xml = self.dialog.build_xml()
        valid, message = self.dialog.validate_against_xsd(xml)
        self.assertIsInstance(valid, bool)
        self.assertIsInstance(message, str)

if __name__ == "__main__":
    suite = unittest.makeSuite(eCH0271DialogTest)
    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)

