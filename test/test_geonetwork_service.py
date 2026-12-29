"""Tests for GeoNetwork authentication and upload."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from .support import import_config_module

module = import_config_module("config.api.geonetwork_service")
GeoNetworkService = module.GeoNetworkService


class TestGeoNetworkService(unittest.TestCase):
    def setUp(self):
        self.service = GeoNetworkService()
        self.service.client = Mock()

    def test_login_configures_client_and_workspace(self):
        response = Mock()
        response.json.return_value = {"username": "alice"}
        self.service.client.get.side_effect = [
            (True, response, ""),
            (True, Mock(json=Mock(return_value=[{"id": 42, "type": "Workspace"}])), ""),
        ]
        session = Mock()
        session.cookies.get.return_value = "token"
        module.requests.Session = Mock(return_value=session)

        success, message = self.service.login("alice", "secret", "development")

        self.assertTrue(success)
        self.assertIn("alice", message)
        self.assertEqual(self.service.group_id, "42")
        self.service.client.set_environment.assert_called_once_with("development")
        self.service.client.set_session.assert_called_with(session)

    def test_upload_uses_authenticated_client_and_group(self):
        self.service.authenticated = True
        self.service.group_id = "42"
        response = Mock()
        response.json.return_value = [{"uuid": "record-uuid"}]
        self.service.client.post.return_value = (True, response, "")

        with tempfile.NamedTemporaryFile(suffix=".xml") as xml_file:
            success, message, data = self.service.upload_xml(xml_file.name)

        self.assertTrue(success)
        self.assertIn("record-uuid", message)
        self.assertEqual(data, [{"uuid": "record-uuid"}])
        kwargs = self.service.client.post.call_args.kwargs
        self.assertEqual(kwargs["params"]["group"], "42")
        self.assertEqual(kwargs["params"]["rejectIfInvalid"], "true")

    def test_upload_requires_authentication(self):
        success, message, data = self.service.upload_xml("metadata.xml")

        self.assertFalse(success)
        self.assertIn("Not authenticated", message)
        self.assertIsNone(data)

    def test_logout_clears_session_state(self):
        self.service.session = Mock()
        self.service.authenticated = True
        self.service.group_id = "42"

        self.service.logout()

        self.assertFalse(self.service.is_authenticated())
        self.assertIsNone(self.service.group_id)
        self.service.client.set_session.assert_called_with(None)


if __name__ == "__main__":
    unittest.main()
