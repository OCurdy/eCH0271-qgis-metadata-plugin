# 📚 Documentation

Bienvenue dans la documentation du plugin eCH-0271 QGIS Metadata.

## 🚀 Quick Start

Pour démarrer rapidement avec le développement du plugin:

```bash
cd /home/cuo/Projets/eCH0271-qgis-metadata-plugin
make docker-dev
```

Lisez `QUICKSTART_DOCKER.md` pour plus de détails.

## 📖 Guide Complet

| Document | Contenu |
|----------|---------|
| **PROJECT_STRUCTURE.md** | Structure du projet et organisation des fichiers |
| **QUICKSTART_DOCKER.md** | Guide rapide pour développer dans Docker |

## 🔗 Session Documentation

Pour la documentation complète de session (12+ documents), consultez:

📁 `/home/cuo/.copilot/session-state/6558875c-888b-43e3-bb45-258e535e59c0/files/`

Notamment:
- `STATUS_DASHBOARD.txt` - Vue d'ensemble
- `TESTING_GUIDE_PRACTICAL.md` - Guide de test
- `API_ERRORS_EXPLANATION.md` - Explication des warnings
- `RESOURCES_AND_REFERENCES.md` - Référence API complète
- ... et 8+ autres documents

Lire le fichier `_DOCUMENTATION_MANIFEST.txt` pour l'index complet.

## 🛠️ Commandes Utiles

```bash
# Lancer QGIS (dev environment)
make docker-dev

# Lancer bash (debug)
make docker-bash

# Nettoyer les données QGIS
make docker-clean

# Lancer les tests
make test

# Linting
make pylint

# Voir toutes les commandes
make docker-info
```

## 📝 Structure du Projet

```
eCH0271-qgis-metadata-plugin/
├── 🔧 Code du Plugin
│   ├── eCH_0271_plugin.py          # Entry point
│   ├── eCH_0271_plugin_dialog.py   # Main dialog (auto-load ici)
│   ├── eCH_0271_plugin_dialog_base.ui
│   ├── __init__.py
│   ├── metadata.txt
│   └── icon.png
│
├── 🧪 Tests
│   └── test/test_metadata_autoload.py
│
├── 📚 Documentation
│   ├── documentation/              # Guides & tutoriels
│   │   ├── INDEX.md               # Vous êtes ici
│   │   └── QUICKSTART_DOCKER.md   # Quick start
│   └── README.md                  # Racine du projet
│
├── 🔨 Build & Config
│   ├── Makefile
│   ├── pb_tool.cfg
│   ├── pylintrc
│   └── setup.py
│
├── 🛠️ Scripts
│   ├── scripts/
│   │   ├── fix-x11-permissions.sh
│   │   ├── run-qgis-dev.sh
│   │   ├── setup-qgis-manual.sh
│   │   ├── update-strings.sh
│   │   └── compile-strings.sh
│
├── 🌐 Resources
│   ├── config/                    # Configuration
│   ├── eCH-0271-1-0-0/           # Standard files
│   ├── help/                      # Help files
│   ├── i18n/                      # Translations
│   ├── thesaurus/                 # Thesaurus data
│   └── templates/                 # XML templates
│
└── 📋 Data
    ├── codelist.xml
    ├── alpine-convention-ech0271.xml
    └── template-geodata-simple.xml
```

## 🎯 Development Workflow

### 1. Setup Initial
```bash
make docker-dev
# Lancez QGIS
```

### 2. Code Changes
```bash
# Éditez le code sur votre machine
vi eCH_0271_plugin_dialog.py

# Restart QGIS pour voir les changements
# Ctrl+Q dans le conteneur, puis:
make docker-dev
```

### 3. Test
```bash
make test                    # Unit tests
make pylint                  # Linter
python3 -m py_compile *.py   # Syntax check
```

### 4. Commit
```bash
git add .
git commit -m "Description des changements"
git push
```

## 📖 À Lire

### Pour les Développeurs
1. **Ce fichier** (vous le lisez!)
2. `QUICKSTART_DOCKER.md` - Setup Docker
3. `/README.md` - Vue d'ensemble du projet
4. `eCH_0271_plugin_dialog.py` - Le code

### Pour les Testeurs
1. `QUICKSTART_DOCKER.md` - Comment lancer
2. Session doc: `TESTING_GUIDE_PRACTICAL.md`
3. Session doc: `API_ERRORS_EXPLANATION.md`

### Pour les DevOps
1. Session doc: `DOCKER_X11_SETUP_SUMMARY.md`
2. `Makefile` - Build configuration
3. `scripts/` - Utility scripts

## 🔗 Ressources Externes

- **QGIS Documentation**: https://docs.qgis.org/
- **eCH-0271 Standard**: https://www.ech.ch/en/standards/eCH-0271
- **Git Repository**: https://github.com/swisstopo/eCH0271-qgis-metadata-plugin

## ❓ Questions Fréquentes

### "Display not found" error?
→ Lire: Session doc `DOCKER_X11_SETUP_SUMMARY.md`

### Plugin doesn't load?
→ Vérifier: `Help → Python Console → Errors` dans QGIS

### Auto-load not working?
→ Vérifier: Session doc `TESTING_GUIDE_PRACTICAL.md`

### API 400 errors?
→ Normal! Lire: Session doc `API_ERRORS_EXPLANATION.md`

## 📞 Support

Pour les problèmes:
1. Lisez la documentation appropriée (voir ci-dessus)
2. Vérifiez Python Console dans QGIS
3. Lancez les tests: `make test`
4. Vérifiez le code en détail

## ✨ Statut du Projet

| Composant | Status |
|-----------|--------|
| Core Plugin | ✅ Ready |
| Auto-load Feature | ✅ Implemented |
| Tests | ✅ All passing (10/10) |
| Docker Setup | ✅ Working |
| Documentation | ✅ Complete |

**Prochaines Phases**: Améliorations et release

---

**Dernière mise à jour**: 2026-12-03  
**Status**: 🟢 Ready for development
