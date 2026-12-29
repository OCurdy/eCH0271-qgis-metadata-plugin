"""Tests for restoring XML values into form widgets."""

import sys
import types
import unittest
from xml.etree import ElementTree as ET

from .support import import_config_module


class _TableItem:
    def __init__(self, text):
        self._text = text


class _ComboBox:
    def __init__(self):
        self.items = [("", ""), ("WWW:LINK", "WWW:LINK")]
        self.current_index = 0

    def findData(self, data):
        for index, (_, item_data) in enumerate(self.items):
            if item_data == data:
                return index
        return -1

    def setCurrentIndex(self, index):
        self.current_index = index

    @property
    def currentData(self):
        return self.items[self.current_index][1]


class _Table:
    def __init__(self):
        self.rows = []

    def rowCount(self):
        return len(self.rows)

    def removeRow(self, row):
        del self.rows[row]

    def insertRow(self, row):
        self.rows.insert(row, {"items": {}, "widgets": {}})

    def setItem(self, row, column, item):
        self.rows[row]["items"][column] = item

    def cellWidget(self, row, column):
        return self.rows[row]["widgets"].get(column)

    def setCellWidget(self, row, column, widget):
        self.rows[row]["widgets"][column] = widget


class _Dialog:
    def __init__(self):
        self.online_table = _Table()

    def _add_online_row(self):
        row = self.online_table.rowCount()
        self.online_table.insertRow(row)
        self.online_table.setCellWidget(row, 1, _ComboBox())


class TestFormPopulationManager(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qt_core = types.ModuleType("PyQt5.QtCore")
        qt_core.QDate = type("QDate", (), {})
        qt_core.QDateTime = type("QDateTime", (), {})
        qt_core.Qt = type("Qt", (), {})
        qt_widgets = types.ModuleType("PyQt5.QtWidgets")
        qt_widgets.QTableWidgetItem = _TableItem
        qt_widgets.QComboBox = _ComboBox
        pyqt = types.ModuleType("PyQt5")
        sys.modules.setdefault("PyQt5", pyqt)
        sys.modules["PyQt5.QtCore"] = qt_core
        sys.modules["PyQt5.QtWidgets"] = qt_widgets

        module = import_config_module("config.managers.form_population_manager")
        cls.manager = module.FormPopulationManager
        cls.namespaces = module.NAMESPACES

    def test_restores_online_resource_protocol_in_combo_box(self):
        ns = self.namespaces
        q = lambda prefix, name: f"{{{ns[prefix]}}}{name}"
        root = ET.Element(q("mdb", "MD_Metadata"))
        distribution = ET.SubElement(root, q("mdb", "distributionInfo"))
        md_distribution = ET.SubElement(distribution, q("mrd", "MD_Distribution"))
        transfer = ET.SubElement(md_distribution, q("mrd", "transferOptions"))
        options = ET.SubElement(transfer, q("mrd", "MD_DigitalTransferOptions"))
        online = ET.SubElement(options, q("mrd", "onLine"))
        resource = ET.SubElement(online, q("cit", "CI_OnlineResource"))
        linkage = ET.SubElement(resource, q("cit", "linkage"))
        ET.SubElement(linkage, q("gco", "CharacterString")).text = "https://example.test"
        protocol = ET.SubElement(resource, q("cit", "protocol"))
        ET.SubElement(protocol, q("gco", "CharacterString")).text = "WWW:LINK"
        dialog = _Dialog()

        self.manager.extract_online_resources_from_xml(dialog, root)

        combo = dialog.online_table.cellWidget(0, 1)
        self.assertEqual(combo.currentData, "WWW:LINK")


if __name__ == "__main__":
    unittest.main()
