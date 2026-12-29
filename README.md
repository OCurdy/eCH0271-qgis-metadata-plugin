# eCH-0271 QGIS Metadata Plugin

A QGIS plugin for creating and exporting geospatial metadata in the eCH-0271 standard (Swiss standard).

> **For development setup and Docker**: See [documentation/INDEX.md](documentation/INDEX.md)

## ✨ Features

- ✅ **Auto-load** QGIS native layer metadata
- ✅ **Multi-language editor** (FR/DE/IT/EN/RM)
- ✅ **XML export** compliant with eCH-0271 standard
- ✅ **GeoCAT integration** for publishing metadata
- ✅ **Template support** for extents, contacts, and distributions
- ✅ **Full validation** against official XSD schema

## 🚀 Installation

### Option 1: From QGIS Plugin Repository (Coming Soon)
```bash
QGIS → Plugins → Manage and Install Plugins...
Search for "eCH-0271"
```

### Option 2: Manual Installation
1. Download the latest release (or clone this repository)
2. Navigate to your QGIS plugins directory:
   - **Linux**: `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/`
   - **macOS**: `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/`
   - **Windows**: `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\`
3. Create a folder named `ech0271_qgis_metadata_plugin`
4. Copy all plugin files into that folder
5. Restart QGIS

## 📖 Quick Start Usage

### Opening the Plugin

1. Load a layer in QGIS
2. Right-click the layer → **Edit Metadata** (eCH-0271)
   - OR go to **Raster/Vector** menu → **Edit Metadata**
3. The plugin dialog will open with auto-loaded QGIS metadata

### Basic Workflow

#### 1. Auto-Load Metadata
When you open a layer, the plugin automatically loads:
- Layer name → Metadata title
- Layer description → Abstract
- Extent → Spatial extent
- CRS → Reference system

#### 2. Edit Required Fields
Fill in the mandatory eCH-0271 fields:
- **Title** (required): Dataset name in multiple languages
- **Abstract**: Dataset description
- **Language**: Metadata language (default: French)
- **Resource Scope**: Type of data (dataset, series, service, etc.)
- **Topic Category**: Primary theme (see ISO 19115)
- **Point of Contact**: Responsible party (search template library)
- **Legal Constraints**: Data access/usage rights
- **Maintenance Frequency**: Update schedule
- **Keywords**: Select from vocabulary (GeoCAT, GEMET, local)
- **Extents**: Add spatial and temporal coverage
- **Contacts**: Add data owner, custodian, etc.
- **Distributions**: Link to data download/documentation
- **Associated Resources**: Related datasets or services

#### 3. Validate
- Click **Validate** to check against eCH-0271 XSD schema
- Fix any errors (missing required fields, invalid values)

#### 4. Export XML
1. Click **Export XML**
2. Save the `.xml` file
3. Use for GeoCAT publication or archival

#### 5. Push to GeoCAT (Optional)
- If you have GeoCAT credentials:
  1. Click **GeoCAT Login**
  2. Enter credentials
  3. Click **Upload to GeoCAT**
  4. Metadata is published to your institutional catalog

## 📋 Mandatory Fields (Minimum Requirement)

To create a valid eCH-0271 metadata record, you **must** fill:

1. ✅ Metadata title (at least French)
2. ✅ Metadata language (default)
3. ✅ Metadata creation date
4. ✅ Resource title (at least French)
5. ✅ Resource abstract
6. ✅ Topic category
7. ✅ Resource language
8. ✅ Point of contact
9. ✅ Legal constraints
10. ✅ Reference system (for geodata)

## 🔍 Field Reference

### Metadata Header
- **Metadata Identifier (UUID)**: Auto-generated unique identifier
- **Metadata Language**: Language of this metadata record (not the data)
- **Resource Scope**: Type of resource (dataset, series, service, model, etc.)
- **Creation Date**: When metadata was created
- **Revision Date**: When metadata was last updated

### Identification
- **Title**: Name of the dataset (supports multilingual)
- **Alternate Title**: Secondary name or acronym
- **Abstract**: Description of what the data contains
- **Keywords**: Subject matter terms (from vocabularies or manual)
- **Topic Category**: Primary ISO 19115 category
- **Maintenance Frequency**: How often data is updated

### Distribution
- **Online Resources**: URLs to data, documents, services
- **Distribution Format**: File formats available (GeoTIFF, Shapefile, WMS, etc.)

### Constraints
- **Legal Constraints**: License, copyright, access rights
- **Security Constraints**: Classification, restricted access
- **Usage Constraints**: Recommended uses and limitations

## 🌐 Multi-Language Support

All text fields support multiple languages:
1. Select a language in the **Language** dropdown
2. Enter text for that language
3. Switch languages and enter translations
4. All languages are preserved in XML export

**Supported Languages**:
- 🇫🇷 French (FR)
- 🇩🇪 German (DE)
- 🇮🇹 Italian (IT)
- 🇬🇧 English (EN)
- 🏔️ Romansh (RM)

## 🛠️ Troubleshooting

### "Plugin not found" after installation
1. Check plugin folder name: `ech0271_qgis_metadata_plugin` (lowercase, underscore)
2. Verify files are in correct location (see Installation section)
3. Restart QGIS completely
4. Check **Plugins → Manage Plugins** to enable the plugin

### "Edit Metadata" option not appearing
- Right-click must be on **layer** (not layer group)
- Layer must be loaded in QGIS
- Plugin must be enabled in **Manage Plugins**

### Translation keys not found (e.g., `{missing_key}`)
- Check `i18n/ui_[LANG].json` files
- Restart QGIS to reload translations
- File might be missing or corrupted

### Auto-load not working
- Layer might not have QGIS metadata set
- Try setting layer properties first: right-click → **Properties → Metadata**
- Then open plugin dialog

### XML export fails
- Click **Validate** first to check for errors
- Fix validation errors (red messages)
- Try export again
- Check filesystem permissions

## 📚 Resources

- **Official eCH-0271 Standard**: https://www.ech.ch/en/standards/eCH-0271
- **ISO 19115 (Metadata)**: https://www.iso.org/standard/53798.html
- **QGIS Documentation**: https://docs.qgis.org/

## 🛠️ For Developers

See [documentation/INDEX.md](documentation/INDEX.md) for:
- Setting up development environment
- Running with Docker
- Running tests and linting
- Project structure and module responsibilities

The dialog is intentionally a UI orchestration layer. Specialized behavior is split across:

- `config/api/`: centralized GeoCAT HTTP client, GeoNetwork authentication/upload, keywords and subtemplates
- `config/managers/`: domain managers, form state, metadata load/save and GeoCAT workflows
- `config/xml/`: XML helpers, eCH-0271 builder and XSD validation
- `config/ui/`: reusable PyQt dialogs and search widgets

Code formatting follows Black with a 100-character line length:

```bash
black --check --line-length 100 eCH_0271_plugin_dialog.py config
pylint --rcfile=pylintrc --disable=import-error eCH_0271_plugin_dialog.py config
```

## 👥 Contributing

Contributions are welcome! See [documentation/INDEX.md](documentation/INDEX.md#contributing) for guidelines.

## 📄 License

[To be completed]

---

**Version**: 1.0.0
**Last Updated**: December 2026
**Status**: 🟢 Stable
