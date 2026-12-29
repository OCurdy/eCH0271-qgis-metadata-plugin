# Project Structure - eCH-0271 QGIS Metadata Plugin

**Version**: 1.0.0
**Last Updated**: 2026-12-29

## Project tree

```text
eCH0271-qgis-metadata-plugin/
├── __init__.py                       # QGIS plugin entry point
├── eCH_0271_plugin.py                # Plugin initialization and menu wiring
├── eCH_0271_plugin_dialog.py         # UI orchestration and event handlers
├── eCH_0271_plugin_dialog_base.ui    # Qt Designer source
├── metadata.txt                      # QGIS plugin metadata
├── icon.png
│
├── config/
│   ├── constants.py                  # Namespaces and codelists
│   ├── api/                          # GeoCAT/GeoNetwork integration
│   │   ├── geocat_client.py          # Shared GET/POST client and session
│   │   ├── geonetwork_service.py     # Authentication and record upload
│   │   ├── keywords_service.py       # Vocabulary search
│   │   └── subtemplates_service.py   # Contact and extent subtemplates
│   ├── managers/                     # Domain and workflow services
│   │   ├── contact_manager.py
│   │   ├── extent_manager.py
│   │   ├── form_population_manager.py
│   │   ├── form_state_manager.py
│   │   ├── geocat_workflow_manager.py
│   │   ├── keyword_manager.py
│   │   ├── layer_metadata_manager.py
│   │   ├── metadata_export_manager.py
│   │   ├── thesaurus_manager.py
│   │   ├── topic_category_manager.py
│   │   └── translation_manager.py
│   ├── ui/                           # Reusable PyQt components
│   │   ├── contacts_search_widget.py
│   │   ├── extents_search_widget.py
│   │   ├── keywords_search_widget.py
│   │   ├── geonetwork_login_dialog.py
│   │   └── geonetwork_upload_dialog.py
│   └── xml/                          # XML-specific code
│       ├── metadata_xml_builder.py   # eCH-0271 tree construction
│       ├── xml_helpers.py            # Generic XML helpers
│       └── xsd_validator.py          # Local XSD validation
│
├── test/                             # Unit and integration tests
├── i18n/                             # UI translations
├── scripts/                          # Translation and development scripts
├── documentation/                    # Developer documentation
├── eCH-0271-1-0-0/                   # Local XSD schema collection
├── xml-template/                     # Example metadata/templates
├── resources/
└── help/
```

## Responsibilities

### Root plugin files

Files required directly by QGIS remain at the repository root.

- `eCH_0271_plugin.py` registers the plugin and opens the dialog.
- `eCH_0271_plugin_dialog.py` builds the form, connects signals, and delegates
  specialized work. It should not own low-level HTTP or XML construction.

### `config/api`

All GeoCAT network access goes through `GEOCATClient`.

- URL environment selection, timeout, SSL verification and session reuse are
  centralized in `geocat_client.py`.
- GeoNetwork authentication/upload, keyword searches and subtemplate access use
  this shared client.
- Services return domain data or an explicit success/error result; UI messages
  remain in the caller.

### `config/managers`

Managers implement domain workflows without owning the full UI:

- layer metadata load/save and metadata UUID recovery;
- contact and extent processing;
- form population and state reset;
- export serialization, temporary files and GeoCAT upload orchestration;
- translations, thesauri and codelists.

### `config/xml`

XML code is isolated from API and UI orchestration:

- `MetadataXmlBuilder` builds the eCH-0271 element tree.
- `XMLHelper` provides multilingual text, table and XML-copy utilities.
- `xsd_validator.py` validates generated XML against local schemas without
  network access.

### `config/ui`

Reusable widgets handle search and upload interaction. Widgets consume API
services; they should not duplicate request/error-handling logic.

## Main dependencies

```text
eCH_0271_plugin.py
└── eCH0271Dialog
    ├── config.api
    │   ├── GEOCATClient
    │   ├── GeoNetworkService
    │   ├── KeywordsService
    │   └── SubtemplatesService
    ├── config.managers
    │   ├── LayerMetadataManager
    │   ├── ContactManager / ExtentManager
    │   ├── FormPopulationManager / FormStateManager
    │   └── MetadataExportManager / GeocatWorkflowManager
    └── config.xml
        ├── MetadataXmlBuilder
        ├── XMLHelper
        └── validate_xml_against_ech0271_xsd
```

## Development commands

```bash
# Start QGIS with the live plugin mounted
make docker-dev

# Run tests
make test

# Lint
make pylint

# Format check
black --check --line-length 100 eCH_0271_plugin_dialog.py config

# Syntax check without requiring QGIS
python3 -m compileall -q eCH_0271_plugin_dialog.py config
```

## Refactoring boundaries

When adding behavior, place it according to responsibility:

- HTTP or endpoint-specific behavior → `config/api/`
- reusable domain workflow → `config/managers/`
- reusable visual component → `config/ui/`
- XML construction or validation → `config/xml/`
- UI wiring and user notifications → `eCH_0271_plugin_dialog.py`

Avoid passing the entire dialog into a new component unless it is a temporary
migration boundary. New code should prefer explicit data objects or primitive
values as inputs.

## Related documentation

- [README.md](../README.md)
- [Documentation index](INDEX.md)
- [Docker development quick start](QUICKSTART_DOCKER.md)
- [Contributing guide](../CONTRIBUTING.md)
- [Scripts guide](../scripts/README.md)
