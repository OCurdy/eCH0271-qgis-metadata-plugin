"""Form state manager for dialog field reset and metadata info display."""

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QTableWidgetItem


class FormStateManager:
    """Handles technical form state updates and reset operations."""

    def update_metadata_info_display(self, dialog) -> None:
        dialog.metadata_uuid_label.setText(dialog.metadata_uuid if dialog.metadata_uuid else "-")

        creation_date_str = "-"
        if dialog.metadata_creation_date and dialog.metadata_creation_date.isValid():
            creation_date_str = dialog.metadata_creation_date.toString(Qt.ISODate)
        dialog.metadata_creation_date_label.setText(creation_date_str)

        revision_date_str = "-"
        if dialog.metadata_revision_date and dialog.metadata_revision_date.isValid():
            revision_date_str = dialog.metadata_revision_date.toString(Qt.ISODate)
        dialog.metadata_revision_date_label.setText(revision_date_str)

    def add_keyword_row(self, dialog, keyword: str, vocabulary: str = "default") -> None:
        row = dialog.keywords_table.rowCount()
        dialog.keywords_table.insertRow(row)

        keyword_item = QTableWidgetItem(keyword)
        vocab_item = QTableWidgetItem(vocabulary)
        lang_item = QTableWidgetItem("DE")

        dialog.keywords_table.setItem(row, 0, keyword_item)
        dialog.keywords_table.setItem(row, 1, vocab_item)
        dialog.keywords_table.setItem(row, 2, lang_item)

    def clear_form(self, dialog) -> None:
        for field in dialog.title_fields.values():
            if hasattr(field, "setText"):
                field.setText("")
            elif hasattr(field, "setPlainText"):
                field.setPlainText("")

        for field in dialog.abstract_fields.values():
            if hasattr(field, "setPlainText"):
                field.setPlainText("")

        dialog.topic_category.setCurrentIndex(0)
        dialog.maintenance_frequency.setCurrentIndex(0)
        dialog.status.setCurrentIndex(0)

        dialog.extent_info_label.setText("-")
        dialog.extent_title = "-"
        dialog.extent_change_date = "-"
        dialog.extent_subtemplate_uuid = None
        dialog.extent_subtemplate_xml = None
