# -*- coding: utf-8 -*-
"""GeoCAT HTTP Client - Centralized API request handling.

Provides a unified HTTP client for all GeoCAT/GeoNetwork API requests.
Handles:
- HTTP methods (GET, POST, etc.)
- SSL verification
- Timeout management
- Error handling and logging
- Request/response formatting
"""

try:
    import requests
except ImportError:
    requests = None

from typing import Dict, Optional, Any, Union, Tuple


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
        'production': 'https://www.geocat.ch/geonetwork',
        'development': 'https://geocat-int.dev.bgdi.ch/geonetwork',
    }
    
    def __init__(self, environment: str = 'production', timeout: int = 10):
        """
        Initialize GeoCAT HTTP client.
        
        Args:
            environment: 'production' or 'development'
            timeout: Default request timeout in seconds
        """
        self.environment = environment
        self.base_url = self.GEOCAT_URLS.get(environment, self.GEOCAT_URLS['production'])
        self.timeout = timeout
        self.session: Optional[Any] = None
        
    def set_session(self, session: Any) -> None:
        """
        Set an authenticated session (from GeoNetworkService).
        
        Args:
            session: requests.Session object with authentication configured
        """
        self.session = session
    
    def get(self, endpoint: str, params: Optional[Dict] = None, 
            headers: Optional[Dict] = None, timeout: Optional[int] = None,
            verify: bool = True) -> Tuple[bool, Any, str]:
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
        if requests is None:
            return False, None, "requests library not available"
        
        url = self._build_url(endpoint)
        timeout = timeout or self.timeout
        headers = headers or {}
        
        try:
            print(f"[GEOCATClient] GET {url}")
            if params:
                print(f"[GEOCATClient] Params: {params}")
            
            response = self._make_request(
                'get',
                url,
                params=params,
                headers=headers,
                timeout=timeout,
                verify=verify
            )
            
            if response is None:
                return False, None, "Request failed"
            
            print(f"[GEOCATClient] Status: {response.status_code}")
            
            if response.status_code not in (200, 201):
                return False, None, f"HTTP {response.status_code}: {response.text}"
            
            return True, response, ""
            
        except requests.exceptions.ConnectionError as e:
            msg = f"Connection error: {str(e)}"
            print(f"[GEOCATClient] {msg}")
            return False, None, msg
        except requests.exceptions.Timeout as e:
            msg = f"Timeout error: {str(e)}"
            print(f"[GEOCATClient] {msg}")
            return False, None, msg
        except Exception as e:
            msg = f"Request error: {str(e)}"
            print(f"[GEOCATClient] {msg}")
            return False, None, msg
    
    def post(self, endpoint: str, json: Optional[Dict] = None, data: Optional[Any] = None,
             files: Optional[Dict] = None, params: Optional[Dict] = None,
             headers: Optional[Dict] = None, timeout: Optional[int] = None,
             verify: bool = True) -> Tuple[bool, Any, str]:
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
        if requests is None:
            return False, None, "requests library not available"
        
        url = self._build_url(endpoint)
        timeout = timeout or self.timeout
        headers = headers or {}
        
        try:
            print(f"[GEOCATClient] POST {url}")
            if json:
                print(f"[GEOCATClient] JSON: {json}")
            if params:
                print(f"[GEOCATClient] Params: {params}")
            
            response = self._make_request(
                'post',
                url,
                json=json,
                data=data,
                files=files,
                params=params,
                headers=headers,
                timeout=timeout,
                verify=verify
            )
            
            if response is None:
                return False, None, "Request failed"
            
            print(f"[GEOCATClient] Status: {response.status_code}")
            
            if response.status_code not in (200, 201):
                return False, None, f"HTTP {response.status_code}: {response.text}"
            
            return True, response, ""
            
        except requests.exceptions.ConnectionError as e:
            msg = f"Connection error: {str(e)}"
            print(f"[GEOCATClient] {msg}")
            return False, None, msg
        except requests.exceptions.Timeout as e:
            msg = f"Timeout error: {str(e)}"
            print(f"[GEOCATClient] {msg}")
            return False, None, msg
        except Exception as e:
            msg = f"Request error: {str(e)}"
            print(f"[GEOCATClient] {msg}")
            return False, None, msg
    
    def _build_url(self, endpoint: str) -> str:
        """Build full URL from endpoint."""
        if endpoint.startswith('http'):
            return endpoint
        
        # Ensure endpoint starts with /
        if not endpoint.startswith('/'):
            endpoint = '/' + endpoint
        
        return self.base_url + endpoint
    
    def _make_request(self, method: str, url: str, **kwargs) -> Optional[Any]:
        """
        Make HTTP request using session or requests library.
        
        Args:
            method: HTTP method (get, post, etc.)
            url: Full URL
            **kwargs: Keyword arguments for requests
            
        Returns:
            Response object or None on error
        """
        try:
            if self.session:
                # Use authenticated session if available
                request_method = getattr(self.session, method)
            else:
                # Use requests library directly
                request_method = getattr(requests, method)
            
            return request_method(url, **kwargs)
        except Exception as e:
            print(f"[GEOCATClient] Request error: {e}")
            return None
    
    def is_available(self) -> bool:
        """Check if requests library is available."""
        return requests is not None
