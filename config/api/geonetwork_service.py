"""GeoNetwork Service - Authentication and metadata upload to geocat.

Provides access to GeoNetwork API for uploading XML metadata records.
"""

try:
    import requests
    from requests import Session
except ImportError:
    requests = None
    Session = None

import json
from typing import Dict, Optional, Tuple, Any

from .geocat_client import GEOCATClient


class GeoNetworkService:
    """
    Provides authentication and upload functionality to GeoNetwork/geocat.
    
    Features:
    - Basic authentication with username/password
    - XSRF token retrieval
    - Group ID and user info retrieval
    - XML metadata upload (POST /records)
    - Error handling and logging
    """
    
    # Available geocat environments
    ENVIRONMENTS = {
        'production': 'https://www.geocat.ch/geonetwork/srv/api',
        'development': 'https://geocat-int.dev.bgdi.ch/geonetwork/srv/api',
    }
    
    def __init__(self):
        """Initialize the GeoNetwork service."""
        self.client = GEOCATClient()
        self.base_url: Optional[str] = None
        self.session: Optional[Any] = None
        self.xsrf_token: Optional[str] = None
        self.group_id: Optional[str] = None
        self.user_info: Optional[Dict] = None
        self.username: Optional[str] = None
        self.authenticated = False
    
    def set_environment(self, env: str) -> None:
        """Set the geocat environment (production or development).
        
        Args:
            env: Environment name ('production' or 'development')
        """
        if env not in self.ENVIRONMENTS:
            raise ValueError(f"Unknown environment: {env}")
        self.base_url = self.ENVIRONMENTS[env]
    
    def login(self, username: str, password: str, environment: str = 'production') -> Tuple[bool, str]:
        """Authenticate with GeoNetwork and retrieve XSRF token and group info.
        
        Args:
            username: geocat username
            password: geocat password
            environment: 'production' or 'development'
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        if requests is None:
            return False, "requests library not available"
        
        try:
            self.set_environment(environment)
            self.username = username
            self.session = requests.Session()
            self.session.auth = (username, password)
            self.session.verify = True  # Enable SSL verification
            
            # Get XSRF token and user info
            response = self.session.get(
                f"{self.base_url}/me",
                headers={'accept': 'application/json'}
            )
            
            if response.status_code != 200:
                return False, f"Authentication failed: {response.status_code} - {response.text}"
            
            # Extract user info
            self.user_info = response.json()
            
            # Get XSRF token from cookies
            self.xsrf_token = self.session.cookies.get("XSRF-TOKEN")
            if not self.xsrf_token:
                return False, "Failed to retrieve XSRF token"
            
            # Update session headers with XSRF token
            self.session.headers.update({
                "X-XSRF-TOKEN": self.xsrf_token,
                "accept": "application/json"
            })
            
            # Resolve an actual workspace. Never default to group ID 1: in
            # GeoNetwork, group 1 may exist but may not be a workspace.
            self.group_id = self._resolve_workspace_group_id()
            
            self.authenticated = True
            user_name = (
                self.user_info.get('username')
                if isinstance(self.user_info, dict) and self.user_info.get('username')
                else self.username
            ) or 'Unknown'
            
            return True, f"Successfully authenticated as {user_name}"
            
        except requests.exceptions.ConnectionError as e:
            return False, f"Connection error: {str(e)}"
        except requests.exceptions.Timeout as e:
            return False, f"Timeout error: {str(e)}"
        except Exception as e:
            return False, f"Authentication error: {str(e)}"

    def _resolve_workspace_group_id(self) -> Optional[str]:
        """Resolve an upload workspace ID without guessing group 1."""
        try:
            response = self.session.get(
                f"{self.base_url}/groups",
                headers={'accept': 'application/json'}
            )
            if response.status_code != 200:
                return None

            groups = response.json()
            if not isinstance(groups, list):
                return None

            for group in groups:
                if isinstance(group, dict) and group.get('type') == 'Workspace':
                    group_id = group.get('id')
                    if group_id is not None:
                        return str(group_id)
        except Exception:
            return None

        return None
    
    def upload_xml(self, xml_file_path: str, 
                   uuid_processing: str = 'OVERWRITE',
                   publish_to_all: bool = True,
                   reject_if_invalid: bool = True) -> Tuple[bool, str, Optional[Dict]]:
        """Upload XML metadata to GeoNetwork.
        
        Args:
            xml_file_path: Path to XML file to upload
            uuid_processing: 'OVERWRITE' or 'GENERATEUUID'
            publish_to_all: Publish metadata to all users
            reject_if_invalid: Reject upload if validation fails
        
        Returns:
            Tuple of (success: bool, message: str, response_data: dict or None)
        """
        if not self.authenticated:
            return False, "Not authenticated. Please login first.", None
        
        if requests is None:
            return False, "requests library not available", None
        
        try:
            params = {
                'metadataType': 'METADATA',
                'uuidProcessing': uuid_processing,
                'rejectIfInvalid': 'true' if reject_if_invalid else 'false',
                'publishToAll': 'true' if publish_to_all else 'false'
            }
            if self.group_id:
                params['group'] = self.group_id

            with open(xml_file_path, 'rb') as f:
                response = self.session.post(
                    f"{self.base_url}/records",
                    files={'file': (xml_file_path.split('/')[-1], f, 'text/xml')},
                    params=params
                )
            
            if response.status_code not in (200, 201):
                return False, f"Upload failed: {response.status_code} - {response.text}", None
            
            response_data = response.json()
            message = f"Successfully uploaded metadata"
            
            # Check if response contains metadata ID
            if isinstance(response_data, list) and len(response_data) > 0:
                metadata_id = response_data[0].get('uuid') or response_data[0].get('id')
                if metadata_id:
                    message += f" (UUID: {metadata_id})"
            elif isinstance(response_data, dict):
                metadata_id = response_data.get('uuid') or response_data.get('id')
                if metadata_id:
                    message += f" (UUID: {metadata_id})"
            
            return True, message, response_data
            
        except FileNotFoundError:
            return False, f"XML file not found: {xml_file_path}", None
        except requests.exceptions.ConnectionError as e:
            return False, f"Connection error: {str(e)}", None
        except requests.exceptions.Timeout as e:
            return False, f"Timeout error: {str(e)}", None
        except Exception as e:
            return False, f"Upload error: {str(e)}", None
    
    def logout(self) -> None:
        """Logout and clear session."""
        if self.session:
            self.session.close()
        self.session = None
        self.xsrf_token = None
        self.group_id = None
        self.user_info = None
        self.username = None
        self.authenticated = False
    
    def is_authenticated(self) -> bool:
        """Check if currently authenticated."""
        return self.authenticated
    
    def get_user_info(self) -> Optional[Dict]:
        """Get current user information."""
        return self.user_info
