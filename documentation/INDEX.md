# 📚 Documentation Index

Welcome to the **eCH-0271 QGIS Metadata Plugin** documentation.

## 🎯 Choose Your Path

### 👤 I want to **use the plugin in QGIS**
→ Read: **[README.md](../README.md)**
- Installation instructions
- How to open and use the plugin
- Field reference and usage guide
- Troubleshooting

### 👨‍💻 I want to **set up development environment**
→ Read: **[QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md)**
- Prerequisites and installation
- Running QGIS in Docker
- Running tests and linting
- Development workflow

### 📦 I want to **understand the project structure**
→ Read: **[PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)**
- Code organization
- Module descriptions
- File locations and purposes

### 🤝 I want to **contribute code**
→ Follow these steps:

1. Read [README.md#contributing](../README.md#contributing)
2. Read [QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md) to set up dev environment
3. Make your changes in a feature branch
4. Run tests: `make test`
5. Run linting and formatting checks:
   - `make pylint`
   - `black --check --line-length 100 eCH_0271_plugin_dialog.py config`
6. Commit with clear message: `git commit -m "Description"`
7. Push and create a Pull Request

## 📖 Quick Navigation

| Document | Purpose | Audience |
|----------|---------|----------|
| **[../README.md](../README.md)** | Plugin usage guide | End users |
| **[QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md)** | Development setup | Developers |
| **[PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)** | Code organization | Developers, Maintainers |

## 🚀 Common Tasks

### "I just installed the plugin and want to use it"
1. Read [../README.md](../README.md) → Installation section
2. Read [../README.md](../README.md) → Quick Start Usage
3. Done! Start editing metadata

### "I want to fix a bug or add a feature"
1. Read [QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md) → Installation prerequisites
2. Run: `make docker-dev` to start development environment
3. Make changes in your code editor
4. Run `make test`
5. Run `black --check --line-length 100 eCH_0271_plugin_dialog.py config`
6. Commit and push

### "I'm stuck - where do I find help?"
- **For plugin usage**: See [../README.md](../README.md) → Troubleshooting
- **For development issues**: See [QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md) → Troubleshooting
- **For code questions**: Read [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

## 🔧 Developer Resources

### Build Commands
```bash
# Start QGIS in Docker
make docker-dev              # Normal
make docker-dev-logs        # With live logs

# Testing and Quality
make test                   # Run all tests
make pylint                 # Lint code
make docker-clean          # Clean QGIS data

# See all available commands
make docker-info
```

### Key Files for Development
- `eCH_0271_plugin_dialog.py` - Main UI dialog and workflow facade
- `config/` - Configuration modules
  - `api/` - Centralized GeoCAT/GeoNetwork client and services
  - `managers/` - Domain, persistence, form-state and workflow managers
  - `ui/` - Reusable PyQt dialogs and search widgets
  - `xml/` - XML builder, helpers and XSD validation
- `i18n/` - Translation files (FR/DE/IT/EN/RM)
- `test/` - Unit tests

## 🌐 External Resources

- **eCH-0271 Standard**: https://www.ech.ch/en/standards/eCH-0271
- **ISO 19115 (Metadata)**: https://www.iso.org/standard/53798.html
- **QGIS API**: https://qgis.org/pyqgis/
- **GeoCAT**: https://www.geocat.ch/

## ❓ FAQ

**Q: How do I install the plugin?**
A: See [../README.md](../README.md) → Installation

**Q: How do I start developing?**
A: See [QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md)

**Q: Where is the main plugin code?**
A: `eCH_0271_plugin_dialog.py` and `config/`

**Q: How do I add translations?**
A: Edit the files in `i18n/` and use the translation commands in
[QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md).

**Q: Which version of QGIS is supported?**
A: QGIS 3.44+ (see [QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md))

## 📊 Project Status

| Component | Status |
|-----------|--------|
| Core Plugin | ✅ Stable |
| Auto-load Feature | ✅ Working |
| Unit Tests | ✅ Available under `test/` |
| Docker Setup | ✅ Configured |
| Documentation | ✅ Complete |

## 📝 Documentation Versions

- **Language**: English
- **Last Updated**: December 2026
- **Plugin Version**: 1.0.0

---

**Start with**:
- **Users** → [../README.md](../README.md)
- **Developers** → [QUICKSTART_DOCKER.md](QUICKSTART_DOCKER.md)
- **Maintainers** → [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
