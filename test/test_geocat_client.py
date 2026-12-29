"""Tests for the shared GeoCAT HTTP client."""

import unittest
from unittest.mock import Mock

from .support import import_config_module

GEOCATClient = import_config_module("config.api.geocat_client").GEOCATClient


class TestGEOCATClient(unittest.TestCase):
    def test_builds_environment_url(self):
        client = GEOCATClient("development")

        self.assertEqual(
            client._build_url("/srv/api/me"),
            "https://geocat-int.dev.bgdi.ch/geonetwork/srv/api/me",
        )

    def test_rejects_unknown_environment(self):
        client = GEOCATClient()

        with self.assertRaisesRegex(ValueError, "Unknown environment"):
            client.set_environment("invalid")

    def test_uses_authenticated_session_with_timeout_and_ssl(self):
        session = Mock()
        response = Mock(status_code=200, text="")
        session.get.return_value = response
        client = GEOCATClient(timeout=3)
        client.set_session(session)

        success, result, error = client.get("/srv/api/me", timeout=7)

        self.assertTrue(success)
        self.assertIs(result, response)
        self.assertEqual(error, "")
        session.get.assert_called_once()
        args, kwargs = session.get.call_args
        self.assertEqual(args[0], "https://www.geocat.ch/geonetwork/srv/api/me")
        self.assertEqual(kwargs["timeout"], 7)
        self.assertTrue(kwargs["verify"])

    def test_reports_non_success_status(self):
        client = GEOCATClient()
        client._make_request = Mock(return_value=Mock(status_code=503, text="Service unavailable"))

        success, response, error = client.post("/endpoint")

        self.assertFalse(success)
        self.assertIsNone(response)
        self.assertIn("503", error)
        self.assertIn("Service unavailable", error)


if __name__ == "__main__":
    unittest.main()
