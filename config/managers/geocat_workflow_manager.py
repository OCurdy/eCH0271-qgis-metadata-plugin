"""GeoCat workflow manager for login, upload, and help actions."""

from qgis.PyQt.QtWidgets import QDialog, QMessageBox

from ..constants import NAMESPACES
from ..ui.geonetwork_login_dialog import GeoNetworkLoginDialog
from ..ui.geonetwork_upload_dialog import GeoNetworkUploadDialog


class GeocatWorkflowManager:
    """Orchestrates GeoCat UI workflow logic outside of the main dialog class."""

    def handle_login_clicked(self, dialog) -> None:
        login_dialog = GeoNetworkLoginDialog(dialog)
        login_dialog.login_successful.connect(dialog._on_geocat_login_successful)
        login_dialog.login_failed.connect(dialog._on_geocat_login_failed)

        if login_dialog.exec_() == QDialog.Accepted:
            dialog.geonetwork_service = login_dialog.get_geonetwork_service()
            if dialog.geonetwork_service.is_authenticated():
                self.update_geocat_status(dialog, True)

    def handle_login_successful(self, dialog, message: str, authenticated_service=None) -> None:
        if authenticated_service is not None:
            dialog.geonetwork_service = authenticated_service

        user_info = dialog.geonetwork_service.get_user_info()
        api_username = user_info.get("username") if user_info else None
        dialog.geocat_username = (
            api_username or getattr(dialog.geonetwork_service, "username", None) or "Unknown"
        )
        dialog.geocat_logged_in = True
        self.update_geocat_status(dialog, True)
        dialog.ui_helper.show_info_with_message(
            dialog.translation_manager.get_ui_string("geocatConnectionStatus"), message
        )

    def handle_login_failed(self, dialog, message: str) -> None:
        dialog.geocat_logged_in = False
        self.update_geocat_status(dialog, False)
        dialog.ui_helper.show_error_with_message(
            dialog.translation_manager.get_ui_string("geocatConnectionStatus"), message
        )

    def update_geocat_status(self, dialog, logged_in: bool) -> None:
        if logged_in:
            dialog.geocat_login_button.setText(
                f"{dialog.translation_manager.get_ui_string('geocatLogout')} ({dialog.geocat_username})"
            )
            dialog.geocat_push_button.setEnabled(True)
        else:
            dialog.geocat_login_button.setText(
                dialog.translation_manager.get_ui_string("loginGeocat")
            )
            dialog.geocat_push_button.setEnabled(False)

    def generate_xml_in_memory(self, dialog) -> tuple:
        if not dialog.validate():
            return None, None

        try:
            xml_root = dialog.build_xml()
            xml_bytes = dialog.metadata_export_manager.render_export_xml_bytes(
                xml_root=xml_root,
                namespaces=NAMESPACES,
                layer=dialog.layer,
            )

            valid, validation_msg = dialog.validate_against_xsd(xml_bytes)
            if not valid:
                reply = QMessageBox.warning(
                    dialog,
                    dialog.translation_manager.get_message("xsdValidationFailed"),
                    validation_msg,
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply != QMessageBox.Yes:
                    return None, None

            temp_path = dialog.metadata_export_manager.create_temp_xml_file(xml_bytes)
            return xml_bytes, temp_path

        except Exception:
            dialog.ui_helper.show_error("exportErrorTitle", "exportErrorTitle")
            return None, None

    def handle_push_clicked(self, dialog) -> None:
        if not dialog.geocat_logged_in:
            dialog.ui_helper.show_warning_with_message(
                dialog.translation_manager.get_ui_string("geocatConnectionStatus"),
                dialog.translation_manager.get_ui_string("geocatLoginRequired"),
            )
            return

        _, temp_path = self.generate_xml_in_memory(dialog)
        if not temp_path:
            return

        try:
            upload_dialog = GeoNetworkUploadDialog(dialog.geonetwork_service, temp_path, dialog)
            upload_dialog.upload_successful.connect(
                lambda msg, data: dialog._on_geocat_upload_successful(msg, data, temp_path)
            )
            upload_dialog.upload_failed.connect(
                lambda msg: dialog._on_geocat_upload_failed(msg, temp_path)
            )
            upload_dialog.exec_()
        except Exception:
            dialog.ui_helper.show_error("exportErrorTitle", "exportErrorTitle")
        finally:
            dialog.metadata_export_manager.cleanup_temp_file(temp_path)

    def handle_upload_successful(
        self, dialog, _message: str, _response_data: dict, temp_path: str
    ) -> None:
        try:
            dialog.metadata_export_manager.cleanup_temp_file(temp_path)
        except Exception:
            pass

    def handle_upload_failed(self, dialog, _message: str, temp_path: str) -> None:
        try:
            dialog.metadata_export_manager.cleanup_temp_file(temp_path)
        except Exception:
            pass

    def open_help(self, dialog) -> None:
        help_url = "https://info.geocat.ch/fr/normes-et-modeles"
        try:
            try:
                from qgis.gui import QgsGui

                if hasattr(QgsGui, "openBrowser"):
                    QgsGui.openBrowser(help_url)
                    return
            except (ImportError, AttributeError):
                pass

            try:
                from qgis.PyQt.QtCore import QUrl
                from qgis.PyQt.QtGui import QDesktopServices

                QDesktopServices.openUrl(QUrl(help_url))
                return
            except (ImportError, AttributeError):
                pass

            try:
                import webbrowser

                webbrowser.open(help_url, new=2)
                return
            except Exception:
                pass

            raise RuntimeError("No browser available")

        except Exception as exc:
            dialog.ui_helper.show_warning("helpOpenErrorTitle", "helpOpenErrorMsg", exc=str(exc))
