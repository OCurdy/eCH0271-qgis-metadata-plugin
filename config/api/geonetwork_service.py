"""GeoNetwork Service - Authentication and metadata upload to geocat.

Provides access to GeoNetwork API for uploading XML metadata records.
"""

try:
    import requests
except ImportError:
    requests = None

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
    ENVIRONMENTS = GEOCATClient.GEOCAT_URLS

    def __init__(self):
        """Initialize the GeoNetwork service."""
        self.client = GEOCATClient()
        self.base_url = "/srv/api"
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
        self.client.set_environment(env)

    def login(
        self, username: str, password: str, environment: str = "production"
    ) -> Tuple[bool, str]:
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

        self.logout()
        try:
            self.set_environment(environment)
            self.username = username
            self.session = requests.Session()
            self.session.auth = (username, password)
            self.session.verify = True  # Enable SSL verification
            self.client.set_session(self.session)

            # Get XSRF token and user info
            success, response, error_message = self.client.get(
                f"{self.base_url}/me",
                headers={"accept": "application/json"},
            )
            if not success:
                self.logout()
                return False, f"Authentication failed: {error_message}"

            # Extract user info
            self.user_info = response.json()

            # Get XSRF token from cookies
            self.xsrf_token = self.session.cookies.get("XSRF-TOKEN")
            if not self.xsrf_token:
                self.logout()
                return False, "Failed to retrieve XSRF token"

            # Update session headers with XSRF token
            self.session.headers.update(
                {"X-XSRF-TOKEN": self.xsrf_token, "accept": "application/json"}
            )

            # Resolve an actual workspace. Never default to group ID 1: in
            # GeoNetwork, group 1 may exist but may not be a workspace.
            self.group_id = self._resolve_workspace_group_id()

            self.authenticated = True
            user_name = (
                self.user_info.get("username")
                if isinstance(self.user_info, dict) and self.user_info.get("username")
                else self.username
            ) or "Unknown"

            return True, f"Successfully authenticated as {user_name}"

        except (AttributeError, TypeError, ValueError) as e:
            self.logout()
            return False, f"Authentication error: {str(e)}"

    def _resolve_workspace_group_id(self) -> Optional[str]:
        """Resolve an upload workspace ID without guessing group 1."""
        success, response, _ = self.client.get(
            f"{self.base_url}/groups",
            headers={"accept": "application/json"},
        )
        if not success:
            return None

        try:
            groups = response.json()
            if not isinstance(groups, list):
                return None

            for group in groups:
                if isinstance(group, dict) and group.get("type") == "Workspace":
                    group_id = group.get("id")
                    if group_id is not None:
                        return str(group_id)
        except (AttributeError, TypeError, ValueError):
            return None

        return None

    def upload_xml(
        self,
        xml_file_path: str,
        uuid_processing: str = "OVERWRITE",
        publish_to_all: bool = True,
        reject_if_invalid: bool = True,
    ) -> Tuple[bool, str, Optional[Dict]]:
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
                "metadataType": "METADATA",
                "uuidProcessing": uuid_processing,
                "rejectIfInvalid": "true" if reject_if_invalid else "false",
                "publishToAll": "true" if publish_to_all else "false",
            }
            if self.group_id:
                params["group"] = self.group_id

            with open(xml_file_path, "rb") as xml_file:
                filename = xml_file_path.replace("\\", "/").rsplit("/", 1)[-1]
                success, response, error_message = self.client.post(
                    f"{self.base_url}/records",
                    files={"file": (filename, xml_file, "text/xml")},
                    params=params,
                )
            if not success:
                return False, f"Upload failed: {error_message}", None

            response_data = response.json()
            message = "Successfully uploaded metadata"

            # Check if response contains metadata ID
            if isinstance(response_data, list) and len(response_data) > 0:
                metadata_id = response_data[0].get("uuid") or response_data[0].get("id")
                if metadata_id:
                    message += f" (UUID: {metadata_id})"
            elif isinstance(response_data, dict):
                metadata_id = response_data.get("uuid") or response_data.get("id")
                if metadata_id:
                    message += f" (UUID: {metadata_id})"

            return True, message, response_data

        except FileNotFoundError:
            return False, f"XML file not found: {xml_file_path}", None
        except OSError as e:
            return False, f"Upload I/O error: {str(e)}", None
        except (AttributeError, TypeError, ValueError) as e:
            return False, f"Upload error: {str(e)}", None

    def logout(self) -> None:
        """Logout and clear session."""
        if self.session:
            self.session.close()
        self.session = None
        self.client.set_session(None)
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
