# Thesaurus Directory

This directory contains multilingual RDF/SKOS thesaurus files used for keyword management in the eCH-0271 plugin.

## Files

### gemet-theme.rdf
GEMET (GEneral Multilingual Environmental Thesaurus) - EEA thesaurus for environmental concepts.
- **Language support**: DE, FR, IT, EN, and more
- **Keywords**: Environmental topics (agriculture, climate, water, air, nature, etc.)
- **Standard**: SKOS/RDF format
- **Source**: European Environment Agency

### geocat.ch.rdf
Geocat Swiss Thesaurus - Swiss geographic and administrative concepts.
- **Language support**: DE, FR, IT, RM (Romansh)
- **Keywords**: Infrastructure, cadastre, urban planning, natural hazards, administrative units
- **Standard**: SKOS/RDF format
- **Source**: geocat.ch (Swiss Geospatial Information Platform)

### httpinspireeceuropaeutheme-theme.rdf
INSPIRE Thesaurus - European geospatial data infrastructure thesaurus.
- **Language support**: Multiple European languages
- **Keywords**: Administrative units, addresses, cadastral parcels, land cover
- **Standard**: SKOS/RDF format
- **Source**: INSPIRE (Infrastructure for Spatial Information in Europe)

### gemet.rdf (deprecated)
Full GEMET thesaurus with expanded vocabulary. Included for backward compatibility.
- **Note**: The plugin primarily uses `gemet-theme.rdf` for consistent theme-based organization.

## Integration

The `config/i18n.py` module automatically:
1. Scans this directory for `.rdf` files
2. Parses SKOS/RDF format using `RDFThesaurusParser`
3. Extracts keywords by language from `skos:prefLabel` elements
4. Caches keywords in memory for quick access

## Usage

```python
from config.i18n import get_translator

translator = get_translator()
translator.set_language('FR')

# Get keywords from a specific thesaurus in current language
keywords = translator.get_thesaurus('gemet')
# Returns: ['Eau', 'Air', 'Climat', 'Environnement', ...]

# Get all unique keywords from a thesaurus (all languages combined)
all_keywords = translator.get_all_thesaurus_keywords('geocat')

# List available thesaurus names
available = translator.get_available_thesaurus_names()
# Returns: ['geocat', 'gemet', 'inspire']
```

## File Format

All files are in SKOS/RDF format (XML-based). Example structure:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
         xmlns:skos="http://www.w3.org/2004/02/skos/core#"
         xmlns:dc="http://purl.org/dc/elements/1.1/">
    <rdf:Description rdf:about="http://www.opengis.net/ont/gm/example">
        <skos:prefLabel xml:lang="en">Example Term</skos:prefLabel>
        <skos:prefLabel xml:lang="de">Beispieltext</skos:prefLabel>
        <skos:prefLabel xml:lang="fr">Terme Exemple</skos:prefLabel>
    </rdf:Description>
</rdf:RDF>
```

The parser extracts all `skos:prefLabel` elements with their language tags and groups them by language code.

## Maintenance

- **Adding new thesaurus**: Place a new `.rdf` file in this directory. It will be automatically loaded.
- **Updating translations**: Edit the RDF files directly - no code changes needed.
- **Language detection**: Automatic based on `xml:lang` attributes in RDF files.

## Performance Notes

- RDF files are parsed once at startup and cached in memory
- Large files (like gemet.rdf ~6.7MB) are only parsed on first access
- Keywords are grouped by language for fast lookup in multilingual UI scenarios
