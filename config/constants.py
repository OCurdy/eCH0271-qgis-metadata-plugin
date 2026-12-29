"""XML Namespaces and core constants for eCH-0271 plugin."""

LANGUAGES = ("DE", "FR", "IT", "EN", "RM")

NAMESPACES = {
    "che": "http://geocat.ch/che",
    "cat": "http://standards.iso.org/iso/19115/-3/cat/1.0",
    "cit": "http://standards.iso.org/iso/19115/-3/cit/2.0",
    "fcc": "http://standards.iso.org/iso/19110/fcc/1.0",
    "gco": "http://standards.iso.org/iso/19115/-3/gco/1.0",
    "gex": "http://standards.iso.org/iso/19115/-3/gex/1.0",
    "gcx": "http://standards.iso.org/iso/19115/-3/gcx/1.0",
    "gfc": "http://standards.iso.org/iso/19110/gfc/1.1",
    "lan": "http://standards.iso.org/iso/19115/-3/lan/1.0",
    "mcc": "http://standards.iso.org/iso/19115/-3/mcc/1.0",
    "mco": "http://standards.iso.org/iso/19115/-3/mco/1.0",
    "mdb": "http://standards.iso.org/iso/19115/-3/mdb/2.0",
    "mmi": "http://standards.iso.org/iso/19115/-3/mmi/1.0",
    "mrc": "http://standards.iso.org/iso/19115/-3/mrc/2.0",
    "mri": "http://standards.iso.org/iso/19115/-3/mri/1.0",
    "mrd": "http://standards.iso.org/iso/19115/-3/mrd/1.0",
    "msr": "http://standards.iso.org/iso/19115/-3/msr/2.0",
    "mrs": "http://standards.iso.org/iso/19115/-3/mrs/1.0",
    "gml": "http://www.opengis.net/gml/3.2",
    "xlink": "http://www.w3.org/1999/xlink",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
}

# Standard topic categories from ISO 19115
TOPIC_CATEGORIES_CODES = (
    "imageryBaseMapsEarthCover",
    "location",
    "elevation",
    "boundaries",
    "planningCadastre",
    "geoscientificInformation",
    "biota",
    "oceans",
    "inlandWaters",
    "climatologyMeteorologyAtmosphere",
    "environment",
    "society",
    "health",
    "structure",
    "transportation",
    "utilitiesCommunication",
    "intelligenceMilitary",
    "farming",
    "economy",
)

# Maintenance update frequencies
MAINTENANCE_FREQUENCIES_CODES = (
    "continual",
    "daily",
    "weekly",
    "fortnightly",
    "semimonthly",
    "monthly",
    "quarterly",
    "biannually",
    "annually",
    "asNeeded",
    "irregular",
    "notPlanned",
    "periodic",
    "unknown",
    "biennially",
)

# MD_ProgressCode - Status codes
PROGRESS_CODES = (
    "completed",
    "historicalArchive",
    "obsolete",
    "ongoing",
    "planned",
    "required",
    "underDevelopment",
)

# Basic geodata levels
BASIC_GEODATA_LEVELS = (
    "federal",
    "cantonal",
    "communal",
    "other",
)

# Swiss-specific topic categories
SUBTOPIC_CATEGORIES_CODES = (
    "imageryBaseMapsEarthCover_BaseMaps",
    "imageryBaseMapsEarthCover_EarthCover",
    "imageryBaseMapsEarthCover_Imagery",
    "planningCadastre_Planning",
    "planningCadastre_Cadastre",
    "geoscientificInformation_Geology",
    "geoscientificInformation_Soils",
    "geoscientificInformation_NaturalHazards",
    "environment_EnvironmentalProtection",
    "environment_NatureProtection",
    "utilitiesCommunication_Energy",
    "utilitiesCommunication_Utilities",
    "utilitiesCommunication_Communication",
)


def get_subtopic_mapping():
    """Create a mapping of topic categories to their subtopic categories.

    Subtopic codes are prefixed with their parent topic (e.g., 'imageryBaseMapsEarthCover_BaseMaps'
    has parent 'imageryBaseMapsEarthCover'). This extracts the parent prefix and groups subtopics.

    Returns:
        dict: Mapping of topic code to list of subtopic codes
    """
    mapping = {}
    for subtopic in SUBTOPIC_CATEGORIES_CODES:
        # Extract the parent topic (prefix before the underscore)
        if "_" in subtopic:
            parent_topic = subtopic.split("_")[0]
            if parent_topic not in mapping:
                mapping[parent_topic] = []
            mapping[parent_topic].append(subtopic)
    return mapping


# Topic to subtopic mapping (pre-computed for efficiency)
SUBTOPIC_BY_TOPIC = get_subtopic_mapping()

# Associated resource types
ASSOCIATION_TYPES_CODES = (
    "crossReference",
    "largerWorkCitation",
    "partOfSeamlessDatabase",
    "stereoMate",
    "isComposedOf",
    "collectiveTitle",
    "series",
    "dependency",
    "revisionOf",
    "isTemporalStateOf",
    "isDescriptionOf",
    "isDescribedBy",
)

# Online resource protocol types
PROTOCOL_CODES = (
    "WWW:LINK",
    "WWW:DOWNLOAD-URL",
    "OGC API - Coverages",
    "OGC API - Features",
    "OGC API - Maps",
    "OGC API - Records",
    "OGC:WMS",
    "OGC:WFS",
    "OGC:WCS",
    "OGC:WMTS",
    "OGC:WMC",
    "ESRI:REST",
    "CHTOPO:specialised-geoportal",
    "MAP:Preview",
    "OPENDATA:SWISS",
    "WWW:DOWNLOAD-APP",
    "Linked:data",
)

# Open Data license terms (codes and links are fixed)
LEGAL_TERMS_CODES = (
    "",
    "BY",
    "BY-SA",
    "ZERO",
)

# CI_RoleCode - Contact roles
ROLE_CODES = (
    "resourceProvider",
    "custodian",
    "owner",
    "user",
    "distributor",
    "originator",
    "pointOfContact",
    "principalInvestigator",
    "processor",
    "publisher",
    "author",
    "sponsor",
    "coAuthor",
    "collaborator",
    "editor",
    "mediator",
    "rightsHolder",
    "contributor",
    "funder",
    "stakeholder",
)
