"""Centralized HTTP client for GeoCAT and GeoNetwork requests."""

try:
    import requests
except ImportError:
    requests = None

import logging
from typing import Any, Dict, Optional, Tuple

LOGGER = logging.getLogger("GeoCATClient")


class GEOCATClient:
    """
    Centralized HTTP client for all GeoCAT/GeoNetwork API requests.

    Features:
    - Unified request handling (GET, POST)
    - SSL certificate verification (enforced by default)
    - Timeout management (configurable per request)
    - Consistent error handling across all services
    - Request/response logging
    - Session management for authenticated requests
    """

    # Base URLs for different API endpoints
    GEOCAT_URLS = {
        "production": "https://www.geocat.ch/geonetwork",
        "development": "https://geocat-int.dev.bgdi.ch/geonetwork",
    }

    def __init__(self, environment: str = "production", timeout: int = 10):
        """
        Initialize GeoCAT HTTP client.

        Args:
            environment: 'production' or 'development'
            timeout: Default request timeout in seconds
        """
        self.environment = environment
        self.base_url = self.GEOCAT_URLS.get(environment, self.GEOCAT_URLS["production"])
        self.timeout = timeout
        self.session: Optional[Any] = None

    def set_environment(self, environment: str) -> None:
        """Select a supported GeoCAT environment."""
        if environment not in self.GEOCAT_URLS:
            raise ValueError(f"Unknown environment: {environment}")
        self.environment = environment
        self.base_url = self.GEOCAT_URLS[environment]

    def set_session(self, session: Optional[Any]) -> None:
        """
        Set an authenticated session (from GeoNetworkService).

        Args:
            session: requests.Session object with authentication configured
        """
        self.session = session

    def get(
        self,
        endpoint: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        timeout: Optional[int] = None,
        verify: bool = True,
    ) -> Tuple[bool, Any, str]:
        """
        Make a GET request to GeoCAT API.

        Args:
            endpoint: API endpoint (e.g., '/srv/api/me')
            params: Query parameters
            headers: Custom headers
            timeout: Override default timeout
            verify: Enable SSL verification (default True)

        Returns:
            Tuple of (success: bool, data: any, error_message: str)
        """
        return self._request(
            "GET",
            endpoint,
            params=params,
            headers=headers,
            timeout=timeout,
            verify=verify,
        )

    def post(
        self,
        endpoint: str,
        json: Optional[Dict] = None,
        data: Optional[Any] = None,
        files: Optional[Dict] = None,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        timeout: Optional[int] = None,
        verify: bool = True,
    ) -> Tuple[bool, Any, str]:
        """
        Make a POST request to GeoCAT API.

        Args:
            endpoint: API endpoint
            json: JSON data to send
            data: Form data to send
            files: Files to upload
            params: Query parameters
            headers: Custom headers
            timeout: Override default timeout
            verify: Enable SSL verification (default True)

        Returns:
            Tuple of (success: bool, response: response object, error_message: str)
        """
        return self._request(
            "POST",
            endpoint,
            json=json,
            data=data,
            files=files,
            params=params,
            headers=headers,
            timeout=timeout,
            verify=verify,
        )

    def _request(
        self,
        method: str,
        endpoint: str,
        headers: Optional[Dict] = None,
        timeout: Optional[int] = None,
        verify: bool = True,
        **kwargs,
    ) -> Tuple[bool, Any, str]:
        """Execute an HTTP request with shared error handling."""
        if requests is None:
            return False, None, "requests library not available"

        url = self._build_url(endpoint)
        request_headers = dict(headers or {})
        request_timeout = timeout or self.timeout

        try:
            LOGGER.debug("%s %s", method, url)
            response = self._make_request(
                method.lower(),
                url,
                headers=request_headers,
                timeout=request_timeout,
                verify=verify,
                **kwargs,
            )
            LOGGER.debug("%s %s returned %s", method, url, response.status_code)

            if not 200 <= response.status_code < 300:
                return False, None, f"HTTP {response.status_code}: {response.text}"

            return True, response, ""
        except requests.exceptions.ConnectionError as exc:
            message = f"Connection error: {exc}"
            LOGGER.warning(message)
            return False, None, message
        except requests.exceptions.Timeout as exc:
            message = f"Timeout error: {exc}"
            LOGGER.warning(message)
            return False, None, message
        except requests.exceptions.RequestException as exc:
            message = f"Request error: {exc}"
            LOGGER.warning(message)
            return False, None, message

    def _build_url(self, endpoint: str) -> str:
        """Build full URL from endpoint."""
        if endpoint.startswith("http"):
            return endpoint

        # Ensure endpoint starts with /
        if not endpoint.startswith("/"):
            endpoint = "/" + endpoint

        return self.base_url + endpoint

    def _make_request(self, method: str, url: str, **kwargs) -> Any:
        """
        Make HTTP request using session or requests library.

        Args:
            method: HTTP method (get, post, etc.)
            url: Full URL
            **kwargs: Keyword arguments for requests

        Returns:
            Response object or None on error
        """
        requester = self.session or requests
        request_method = getattr(requester, method)
        return request_method(url, **kwargs)

    def is_available(self) -> bool:
        """Check if requests library is available."""
        return requests is not None
