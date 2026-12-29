# 🚀 Quick Start: Developing the Plugin in Docker

## Fast Setup

### 1️⃣ Prerequisites
```bash
# Docker installed
docker --version

# Plugin directory
cd /home/cuo/Projets/eCH0271-qgis-metadata-plugin
```

### 2️⃣ Launch QGIS (3 options)

#### Option A: Using Makefile (recommended ⭐)
```bash
# Launch QGIS (GUI only)
make docker-dev

# OR - Launch QGIS with live logs ✨
make docker-dev-logs
```

#### Option B: Using script
```bash
./scripts/docker-dev-logs.sh
```

#### Option C: Direct Docker command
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

## 🎯 Development Workflow

### 1. Load a layer with QGIS metadata
```
QGIS → File → Open
  Load a shapefile/raster
  Properties → Metadata
  Fill in: Title, Summary, Contacts, Keywords
  OK
```

### 2. Open the plugin
```
Right-click on layer
  "Create eCH-0271 Metadata"
  ✅ Fields are automatically pre-filled!
```

### 3. Export XML
```
Plugin menu → "Export XML"
  Save the eCH-0271 XML file
```

---

## 📂 Docker Mounted Volumes

| Host | Container | Purpose |
|------|-----------|---------|
| `/tmp/.X11-unix` | `/tmp/.X11-unix` | X11 display |
| `$HOME/qgis_dev_data` | `/root/.local/share/QGIS` | QGIS data |
| `$(pwd)` | `/root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/ech0271_qgis_metadata_plugin` | **Plugin (live reload)** |

---

## 🔧 Useful Commands

```bash
# Display Docker configuration
make docker-info

# Launch QGIS (GUI)
make docker-dev

# Launch bash (debugging)
make docker-bash

# Clean QGIS data
make docker-clean
```

---

## 🧪 Testing

```bash
# Unit tests
make test

# Python syntax validation
python3 -m compileall -q eCH_0271_plugin_dialog.py config

# Formatting
black --check --line-length 100 eCH_0271_plugin_dialog.py config

# Linting
make pylint

# Check imports
python3 -c "from eCH_0271_plugin_dialog import eCH0271Dialog; print('✓ OK')"
```

---

## 📊 What Does the Plugin Do?

### ✅ Key Features
1. **Auto-load QGIS native metadata**
   - When dialog opens, automatically loads:
     - Title & summary
     - Contacts (POC, Owner)
     - Keywords
     - Extent description

2. **Pre-fills eCH-0271 form**
   - No need to click "Load from layer"
   - QGIS data → eCH-0271 fields (automatically)

3. **Exports to eCH-0271 XML**
   - With XSD validation
   - Compliant with Swiss standard

---

## 🐛 Troubleshooting

### "Display not found"
```bash
export DISPLAY=:0  # or :1, :99 depending on your setup
```

### Plugin doesn't appear
```bash
# In the container:
ls -la /root/.local/share/QGIS/QGIS3/profiles/default/python/plugins/
# Should show: ech0271_qgis_metadata_plugin/
```

### Reinstall plugin
```
QGIS → Plugins → Manage Plugins
  Search "eCH0271"
  Reinstall
  Restart QGIS
```

---

## 🔍 Debugging and Logs

### View real-time logs

```bash
# Option 1: Using Makefile (recommended)
make docker-dev-logs

# Option 2: Using script
./scripts/docker-dev-logs.sh

# Option 3: After container started
docker logs -f qgis_eCH_0271
```

### Restart plugin after code changes

```bash
# Stop QGIS
docker stop qgis_eCH_0271

# Restart with logs
make docker-dev-logs
```

### Access container shell

```bash
docker exec -it qgis_eCH_0271 bash
```

---

## 🧱 Current Code Organization

- `eCH_0271_plugin_dialog.py`: UI construction and event orchestration
- `config/api/`: shared GeoCAT client and domain-specific API services
- `config/managers/`: form state, contacts, extents, persistence and workflows
- `config/ui/`: reusable PyQt dialogs and search widgets
- `config/xml/`: XML builder, helpers and XSD validation

Start XML-generation work in `config/xml/metadata_xml_builder.py`, and API
connectivity work in `config/api/geocat_client.py` plus the related service.

---

## 🎓 Complete Documentation

- 📖 `../README.md` - Project overview
- 📚 `Makefile` - Available targets
- 🧪 `test/test_*.py` - One focused suite per production module
- 🧱 `PROJECT_STRUCTURE.md` - Current architecture and module map
- 📋 `INDEX.md` - Documentation index

---

**Ready to start?** → `make docker-dev` 🚀
