"""Build correct xlink:href URLs for GeoNetwork subtemplates.

Handles construction of xlink:href values for contacts and keywords
to ensure proper recognition by geocat.ch.
"""

import re
from typing import Optional


class XLinkHrefBuilder:
    """Constructs xlink:href URLs for GeoNetwork subtemplates."""

    # Default languages for geocat
    DEFAULT_LANGUAGES = ["ger", "fre", "ita", "eng", "roh"]
    DEFAULT_LANGUAGES_STR = "ger,fre,ita,eng,roh"

    # GeoNetwork registry endpoints
    # local:// is used for local references (resolved by geocat.ch server itself)
    # Can be overridden with full URLs for INT or PROD environments
    REGISTRIES_ENTRIES_URL_LOCAL = "local://srv/api/registries/entries"
    REGISTRIES_ENTRIES_URL_INT = "https://www.geocat-int.ch/geonetwork/srv/api/registries/entries"
    REGISTRIES_ENTRIES_URL_PROD = "https://www.geocat.ch/geonetwork/srv/api/registries/entries"
    
    REGISTRIES_KEYWORDS_URL = "https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/keyword"
    REGISTRIES_KEYWORDS_URL_INT = "https://www.geocat-int.ch/geonetwork/srv/api/registries/vocabularies/keyword"

    @staticmethod
    def build_contact_href(
        uuid: str,
        languages: Optional[list] = None,
        process: str = "cit:role/cit:CI_RoleCode/@codeListValue~pointOfContact",
        schema: str = "iso19115-3.2018.che",
        base_url: Optional[str] = None,
    ) -> str:
        """
        Build xlink:href for contact subtemplate.

        Args:
            uuid: UUID of the contact subtemplate
            languages: List of language codes (e.g., ['ger', 'fre']). Defaults to all supported.
            process: Process parameter for GeoNetwork registries API
            schema: Schema parameter for eCH-0271
            base_url: Optional base URL override. If None, uses local:// reference.
                     Can be set to REGISTRIES_ENTRIES_URL_INT or REGISTRIES_ENTRIES_URL_PROD.

        Returns:
            Complete xlink:href URL for contact
        """
        if not languages:
            languages = XLinkHrefBuilder.DEFAULT_LANGUAGES

        lang_param = ",".join(languages)
        
        # Use local:// reference by default (resolved by geocat.ch server)
        # or use provided base_url override
        base = base_url if base_url else XLinkHrefBuilder.REGISTRIES_ENTRIES_URL_LOCAL

        return (
            f"{base}/{uuid}"
            f"?lang={lang_param}"
            f"&process={process}"
            f"&schema={schema}"
        )

    @staticmethod
    def build_keyword_href(
        thesaurus: str = "local.theme.geocat.ch",
        languages: Optional[list] = None,
        skip_descriptive_keywords: bool = True,
        base_url: Optional[str] = None,
    ) -> str:
        """
        Build xlink:href for keyword/thesaurus reference.

        Args:
            thesaurus: Thesaurus identifier (e.g., 'local.theme.geocat.ch')
            languages: List of language codes. Defaults to all supported.
            skip_descriptive_keywords: Whether to skip descriptive keywords
            base_url: Optional base URL override for INT or PROD.

        Returns:
            Complete xlink:href URL for keywords
        """
        if not languages:
            languages = XLinkHrefBuilder.DEFAULT_LANGUAGES

        lang_param = ",".join(languages)
        skip_param = "true" if skip_descriptive_keywords else "false"
        
        # Use PROD by default for keywords
        base = base_url if base_url else XLinkHrefBuilder.REGISTRIES_KEYWORDS_URL

        return (
            f"{base}"
            f"?skipdescriptivekeywords={skip_param}"
            f"&thesaurus={thesaurus}"
            f"&id="
            f"&multiple=false"
            f"&lang={lang_param}"
        )

    @staticmethod
    def extract_uuid_from_href(href: str) -> Optional[str]:
        """
        Extract UUID from an xlink:href URL.

        Args:
            href: The xlink:href value

        Returns:
            UUID string or None if not found
        """
        if not href:
            return None

        uuid_pattern = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
        match = re.search(uuid_pattern, href, re.IGNORECASE)

        if match:
            return match.group(0)

        return None
