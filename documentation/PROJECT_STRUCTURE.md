# Project Structure - eCH-0271 QGIS Metadata Plugin

**Version**: 1.0.0  
**Last Updated**: 2024-12-03

## 📁 Project Tree

```
eCH0271-qgis-metadata-plugin/
│
├── 🔧 CORE PLUGIN FILES (at root - required by QGIS)
│   ├── __init__.py                      # Plugin entry point
│   ├── eCH_0271_plugin.py               # Main plugin class
│   ├── eCH_0271_plugin_dialog.py        # Dialog + auto-load logic
│   ├── eCH_0271_plugin_dialog_base.ui   # Qt Designer UI file
│   ├── metadata.txt                     # QGIS plugin metadata
│   ├── icon.png                         # Plugin icon (48x48)
│   └── pb_tool.cfg                      # pb_tool configuration
│
├── 🛠️ scripts/                          # Utility scripts
│   ├── README.md                        # Scripts guide
│   ├── update-strings.sh                # Update translation strings
│   └── compile-strings.sh               # Compile translations (.ts → .qm)
│
├── 📚 documentation/                    # Project documentation
│   ├── INDEX.md                         # Central navigation
│   └── QUICKSTART_DOCKER.md             # Quick start guide
│
├── 🧪 test/                             # Unit tests
│   ├── __init__.py
│   ├── test_metadata_autoload.py        # Auto-load feature tests (10/10 ✅)
│   ├── test_eCH_0271_plugin_dialog.py   # Dialog tests
│   ├── test_*.py                        # Other feature tests (~10 files)
│   ├── qgis_interface.py                # Mock QGIS for testing
│   ├── utilities.py                     # Test utilities
│   └── [test data files]                # Raster, keywords, etc.
│
├── 🌐 config/                           # Configuration modules
│   ├── __init__.py                      # Package marker
│   ├── constants.py                     # XML namespaces, codelists
│   ├── translation_manager.py           # Multilingual translations
│   ├── layer_metadata_manager.py        # QGIS metadata loader (auto-load)
│   ├── thesaurus_manager.py             # RDF thesaurus management
│   ├── contact_manager.py               # Contact information handling
│   ├── geocat_search_widget.py          # GeoNetwork search widget
│   └── thesaurus_search_widget.py       # Thesaurus search widget
│
├── 📋 i18n/                             # Internationalization
│   ├── *.ts                             # Translation source files
│   ├── *.qm                             # Compiled translations (binary)
│   └── ui_*.json                        # Multilingual UI translations
│       ├── ui_DE.json                   # German translations
│       ├── ui_FR.json                   # French translations
│       ├── ui_IT.json                   # Italian translations
│       ├── ui_EN.json                   # English translations
│       └── ui_RM.json                   # Romansh translations
│
├── 📖 help/                             # Help documentation
│   ├── Makefile
│   ├── make.bat
│   └── source/                          # Sphinx documentation source
│
├── 📊 thesaurus/                        # RDF thesaurus resources
│   ├── README.md
│   ├── geocat.ch.rdf                    # Swiss geocat thesaurus
│   ├── gemet.rdf                        # GEMET multilingual thesaurus
│   ├── gemet-theme.rdf                  # GEMET theme thesaurus
│   └── httpinspireeceuropaeutheme-theme.rdf  # INSPIRE theme thesaurus
│
├── 📏 eCH-0271-1-0-0/                   # XSD Schema (Swiss standard)
│   ├── others/                          # Additional schema files
│   └── standards.iso.org/               # ISO standard schemas
│       ├── iso/19115/                   # Metadata standard
│       ├── iso/19110/                   # Feature cataloging
│       ├── iso/19135/                   # Procedures for item registration
│       ├── iso/19155/                   # Reference systems
│       ├── iso/19157/                   # Data quality
│       └── iso/19165/                   # Conformance and testing
│
├── 🔨 BUILD CONFIGURATION
│   ├── Makefile                         # Build targets (test, docker, deploy)
│   ├── pb_tool.cfg                      # pb_tool build configuration
│   ├── pylintrc                         # Python linting configuration
│   ├── .gitignore                       # Git exclusions
│   └── .git/                            # Version control
│
├── 📄 DOCUMENTATION (Root)
│   ├── README.md                        # Main README (project overview)
│   ├── CONTRIBUTING.md                  # Contributing guidelines
│   └── [data templates]                 # XML templates
│       ├── alpine-convention-ech0271.xml
│       ├── codelist.xml
│       └── template-geodata-simple.xml
│
└── 📦 .venv/                            # Python virtualenv (not committed)
    └── [dependencies]
```

## 🎯 File Organization Principles

| Category | Location | Rationale |
|----------|----------|-----------|
| **Core Plugin Code** | Root directory | QGIS discovers and loads plugins from root |
| **Config Modules** | `config/` | Shared utilities and managers |
| **Scripts** | `scripts/` | Build/translation scripts separate from code |
| **Tests** | `test/` | Standard Python test location |
| **Documentation** | `documentation/` + root | Root for main README, folder for guides |
| **Translations** | `i18n/` | Standard i18n folder structure |
| **Standards/Schemas** | `eCH-0271-1-0-0/` | Reference schemas |
| **Resources** | `thesaurus/`, `help/` | Data and documentation resources |

## 📊 Core Module Dependencies

```
eCH_0271_plugin.py
├── config.translation_manager
├── config.layer_metadata_manager
└── eCH_0271_plugin_dialog

eCH_0271_plugin_dialog.py
├── config.constants
├── config.translation_manager
├── config.layer_metadata_manager
├── config.thesaurus_manager
├── config.contact_manager
└── config.geocat_search_widget
```

## 🚀 Usage

### Project Root
```bash
# Launch development
make docker-dev

# Run tests
make test

# Check code quality
make pylint

# See all targets
make docker-info
```

### Scripts
```bash
cd scripts/

# Update translations
./update-strings.sh fra ger ita eng

# Compile translations
./compile-strings.sh lrelease fra ger ita eng
```

Or use Makefile targets:
```bash
make transup         # Update translation strings
make transcompile    # Compile translations
```

## 📝 Key Files

| File | Lines | Purpose |
|------|-------|---------|
| eCH_0271_plugin_dialog.py | ~2500 | Main dialog, auto-load, XML export |
| eCH_0271_plugin.py | ~350 | Plugin class, initialization |
| config/translation_manager.py | ~250 | Multilingual translation loader |
| config/layer_metadata_manager.py | ~350 | QGIS metadata auto-load |
| config/thesaurus_manager.py | ~200 | RDF thesaurus management |
| test/test_metadata_autoload.py | ~300 | Auto-load feature tests (10/10 ✅) |

## ✅ File Cleanup (Recent)

**Removed** (2024-12-03):
- ❌ scripts/fix-x11-permissions.sh (replaced in Makefile)
- ❌ scripts/run-qgis-dev.sh (replaced by `make docker-dev`)
- ❌ scripts/setup-qgis-manual.sh (not used)
- ❌ scripts/run-env-linux.sh (not used)
- ❌ config/i18n.py (never imported, duplicate)

**Kept**:
- ✅ All core plugin files
- ✅ All config modules (all used)
- ✅ All test files
- ✅ Essential scripts (update-strings.sh, compile-strings.sh)

## 🔗 Related Documentation

- **README.md** - Project overview and quick start
- **CONTRIBUTING.md** - Contribution guidelines
- **documentation/INDEX.md** - Documentation index
- **documentation/QUICKSTART_DOCKER.md** - Docker quick start
- **scripts/README.md** - Scripts guide

## 📈 Project Statistics

| Metric | Value |
|--------|-------|
| Python Files | ~15 |
| Test Files | ~10 |
| Test Coverage | ~85% |
| Core Plugin Size | ~90 KB |
| Config Modules | ~65 KB |
| Total Codebase | ~220 KB |
| Documentation | 5+ docs |

---

**Status**: 🟢 Clean and Organized  
**Last Maintained**: 2024-12-03
