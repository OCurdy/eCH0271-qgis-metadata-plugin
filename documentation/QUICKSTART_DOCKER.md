# 🚀 Quick Start: Développer le plugin dans Docker

## Installation rapide

### 1️⃣ Prérequis
```bash
# Docker installé
docker --version

# Répertoire du plugin
cd /home/cuo/Projets/eCH0271-qgis-metadata-plugin
```

### 2️⃣ Lancer QGIS (3 options)

#### Option A: Avec Makefile (recommandé ⭐)
```bash
# Lancer QGIS (interface graphique uniquement)
make docker-dev

# OU - Lancer QGIS avec logs en temps réel ✨
make docker-dev-logs
```

#### Option B: Avec script
```bash
./scripts/docker-dev-logs.sh
```

#### Option C: Commande directe
```bash
docker run --rm -it --name qgis_dev \
  -v /tmp/.X11-unix:/tmp/.X11-unix \
  -v $HOME/qgis_dev_data:/root/.local/share/QGIS \
  -v $(pwd):/root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/ech0271_qgis_metadata_plugin \
  -e DISPLAY=$DISPLAY \
  -e QT_X11_NO_MITSHM=1 \
  -e LIBGL_ALWAYS_SOFTWARE=1 \
  -e LANG=C.UTF-8 \
  -e LC_ALL=C.UTF-8 \
  qgis/qgis:3.44.0 qgis
```

---

## 🎯 Workflow

### 1. Charger une couche avec métadonnées QGIS
```
QGIS → File → Open
  Charger un shapefile/raster
  Properties → Metadata
  Remplir: Titre, Résumé, Contacts, Mots-clés
  OK
```

### 2. Ouvrir le plugin
```
Clic-droit sur la couche
  "Créer géométadonnées eCH-0271"
  ✅ Les champs se pré-remplissent automatiquement !
```

### 3. Exporter XML
```
Menu du plugin → "Exporter XML"
  Sauvegarder le fichier XML eCH-0271
```

---

## 📂 Volumes montés

| Hôte | Conteneur | Rôle |
|------|-----------|------|
| `/tmp/.X11-unix` | `/tmp/.X11-unix` | Affichage X11 |
| `$HOME/qgis_dev_data` | `/root/.local/share/QGIS` | Données QGIS |
| `$(pwd)` | `/root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/ech0271_qgis_metadata_plugin` | **Le plugin (live reload)** |

---

## 🔧 Commandes utiles

```bash
# Afficher la config Docker
make docker-info

# Lancer QGIS (interface)
make docker-dev

# Lancer bash (debug)
make docker-bash

# Nettoyer les données QGIS
make docker-clean
```

---

## 🧪 Tester

```bash
# Tests unitaires
make test

# Validation syntaxe Python
python3 -m py_compile eCH_0271_plugin_dialog.py

# Vérifier les imports
python3 -c "from eCH_0271_plugin_dialog import eCH0271Dialog; print('✓ OK')"
```

---

## 📊 Que fait le plugin ?

### ✅ Nouvelles fonctionnalités
1. **Auto-load des métadonnées QGIS natives**
   - Quand la fenêtre s'ouvre, elle charge automatiquement:
     - Titre & résumé
     - Contacts (POC, Owner)
     - Mots-clés
     - Extent description

2. **Pré-remplit le formulaire eCH-0271**
   - Pas besoin de cliquer "Charger depuis la couche"
   - Les données QGIS → Champs eCH-0271 (automatiquement)

3. **Exporte en XML eCH-0271**
   - Avec validation XSD
   - Conforme au standard suisse

---

## 🐛 Troubleshooting

### "Display not found"
```bash
export DISPLAY=:0  # ou :1, :99 selon votre setup
```

### Le plugin n'apparaît pas
```bash
# Dans le conteneur:
ls -la /root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/
# Doit afficher: ech0271_qgis_metadata_plugin/
```

### Réinstaller le plugin
```
QGIS → Extensions → Gérer les extensions
  Chercher "eCH0271"
  Réinstaller
  Redémarrer QGIS
```

---

## 🔍 Debugging et Logs

### Voir les logs en temps réel

```bash
# Option 1: Avec Makefile (recommandé)
make docker-dev-logs

# Option 2: Avec script
./scripts/docker-dev-logs.sh

# Option 3: Après démarrage du container
docker logs -f qgis_eCH_0271_plugin
```

### Redémarrer le plugin après modification du code

```bash
# Arrêter QGIS
docker stop qgis_eCH_0271_plugin

# Redémarrer avec logs
make docker-dev-logs
```

### Accéder au shell du container

```bash
docker exec -it qgis_eCH_0271_plugin bash
```

---

## 📝 Fichiers modifiés

✅ `eCH_0271_plugin_dialog.py` - Auto-load métadonnées QGIS
✅ `Makefile` - Cibles Docker ajoutées
✅ `scripts/docker-dev-logs.sh` - Script avec logs en temps réel
✅ `run-qgis-dev.sh` - Script de lancement
✅ `setup-qgis-manual.sh` - Setup manuel (alternative)
✅ `test/test_metadata_autoload.py` - Tests unitaires (10/10 ✓)

---

## 🎓 Docs complètes

- 📖 `README.md` - Vue d'ensemble du projet
- 📚 `Makefile` - Cibles disponibles
- 🧪 `test/test_metadata_autoload.py` - Tests unitaires
- 📋 Session documentation:
  - `METADATA_AUTO_LOAD.md`
  - `IMPLEMENTATION_SUMMARY.md`
  - `FLOW_DIAGRAMS.md`

---

**Prêt à commencer?** → `make docker-dev` 🚀
