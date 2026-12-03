# Structure du Projet eCH-0271 QGIS Metadata Plugin

## 📁 Racine du Projet
```
eCH0271-qgis-metadata-plugin/
│
├── 📄 Core Plugin Files (fichiers essentiels du plugin)
│   ├── __init__.py                        # Point d'entrée du plugin
│   ├── eCH_0271_plugin.py                 # Classe principale du plugin
│   ├── eCH_0271_plugin_dialog.py          # Dialogue principal + logique métier
│   ├── eCH_0271_plugin_dialog_base.ui     # Interface Qt (généré par Designer)
│   ├── metadata.txt                       # Métadonnées du plugin QGIS
│   ├── icon.png                           # Icône du plugin
│   └── pb_tool.cfg                        # Configuration pb_tool
│
├── 📂 scripts/                            # Scripts utilitaires
│   ├── README.md                          # Guide des scripts
│   ├── fix-x11-permissions.sh             # Fix X11 pour Docker
│   ├── run-qgis-dev.sh                    # Lancer QGIS en dev
│   ├── setup-qgis-manual.sh               # Setup manuel QGIS
│   ├── update-strings.sh                  # Mettre à jour traductions
│   ├── compile-strings.sh                 # Compiler traductions
│   └── run-env-linux.sh                   # Variables d'environnement
│
├── 📂 documentation/                      # Documentation du projet
│   ├── INDEX.md                           # Index central des docs
│   └── QUICKSTART_DOCKER.md               # Guide rapide Docker
│
├── 📂 test/                               # Tests unitaires
│   ├── __init__.py
│   ├── test_*.py                          # ~10 fichiers de tests
│   ├── qgis_interface.py                  # Mock QGIS pour tests
│   ├── utilities.py                       # Utilitaires pour tests
│   └── [données de test]                  # Fichiers test (raster, etc)
│
├── 📂 i18n/                               # Internationalization
│   ├── *.ts                               # Fichiers de traduction source
│   └── *.qm                               # Fichiers de traduction compilés
│
├── 📂 config/                             # Configuration
│   └── [fichiers de config]               # Paramètres application
│
├── 📂 help/                               # Aide utilisateur
│   └── [documentation d'aide]
│
├── 📂 thesaurus/                          # Thésaurus RDF
│   ├── geocat.ch.rdf
│   ├── gemet.rdf
│   ├── gemet-theme.rdf
│   ├── httpinspireeceuropaeutheme-theme.rdf
│   └── README.md
│
├── 📂 eCH-0271-1-0-0/                     # XSD du standard eCH-0271
│   └── [schémas XSD]
│
├── 🔧 Configuration Files
│   ├── Makefile                           # Build, test, Docker targets
│   ├── .gitignore                         # Git exclusions
│   ├── pylintrc                           # Configuration pylint
│   └── .git/                              # Repository Git
│
├── 📋 Documentation Root
│   ├── README.md                          # README principal (mise à jour)
│   └── [fichiers XML de templates]        # Templates eCH-0271
│
└── 📦 Virtual Environment
    └── .venv/                             # Python virtualenv (ne pas committer)
```

## 🗂️ Fichiers vs Dossiers - Résumé

### Core Plugin (racine)
- Fichiers Python essentiels: `__init__.py`, `eCH_0271_plugin.py`, `eCH_0271_plugin_dialog.py`
- Fichier config QGIS: `metadata.txt`
- Interface Qt: `eCH_0271_plugin_dialog_base.ui`
- Assets: `icon.png`

### Organisés par Dossiers
- **scripts/** - Tous les scripts `.sh` (utils, Docker, build)
- **documentation/** - Toute la doc `.md` (sauf README.md racine)
- **test/** - Tests unitaires et data de test
- **i18n/** - Traductions (FR/DE/IT/EN/RM)
- **thesaurus/** - Ressources de thésaurus RDF
- **eCH-0271-1-0-0/** - Schémas XSD du standard

## 🎯 Principes d'Organisation

✅ **Code Plugin** = À la racine (accessibilité QGIS)
✅ **Scripts** = Dossier `scripts/`
✅ **Documentation** = Dossier `documentation/`
✅ **Tests** = Dossier `test/`
✅ **Ressources** = Sous-dossiers thématiques

## 🚀 Navigation Rapide

```bash
# Voir la doc
cat README.md                             # Accueil rapide
cat documentation/INDEX.md                # Index complet

# Voir les scripts
ls -la scripts/
cat scripts/README.md                     # Guide scripts

# Lancer les tests
make test

# Développement
make docker-dev

# Nettoyer
make docker-clean
make clean
```

## 📝 Mettre à Jour la Structure

Avant de committer:
```bash
# Vérifier .gitignore
cat .gitignore | grep -E "__pycache__|\.pyc|\.egg"

# Vérifier pas de fichiers générés
ls -la *.html *.txt 2>/dev/null | grep -v metadata.txt
```

---
**Dernière mise à jour**: 2024-12-03
**Version du plugin**: 1.0.0
