#!/bin/bash
# Scripts Directory
#
# This directory contains utility scripts for the eCH-0271 QGIS Metadata Plugin
#

## Available Scripts

### Docker & Development
- `fix-x11-permissions.sh` - Fix X11 display permissions for Docker
- `run-qgis-dev.sh` - Launch QGIS development environment with Docker
- `setup-qgis-manual.sh` - Manual QGIS setup (alternative to Docker)

### Build & Internationalization
- `update-strings.sh` - Update translation strings (.ts files)
- `compile-strings.sh` - Compile translations to .qm files
- `run-env-linux.sh` - Set up Linux environment variables

## Usage

### Launch QGIS Development Environment
```bash
./run-qgis-dev.sh
# or use Makefile:
make docker-dev
```

### Fix X11 Display Issues
```bash
./fix-x11-permissions.sh
```

### Manual Setup (Without Docker)
```bash
./setup-qgis-manual.sh
```

### Update Translations
```bash
# Generate/update .ts files
./update-strings.sh fra ger ita eng

# Compile to .qm files
./compile-strings.sh lrelease fra ger ita eng
```

## Best Practices

1. Keep scripts focused and single-purpose
2. Add proper error handling (set -e)
3. Add comments for complex logic
4. Make scripts executable: chmod +x script.sh
5. Test before committing

## Running Scripts

Always run scripts from the project root:
```bash
cd /home/cuo/Projets/eCH0271-qgis-metadata-plugin
./scripts/fix-x11-permissions.sh
```

Or use Makefile targets which handle paths automatically:
```bash
make docker-dev      # Uses run-qgis-dev.sh
make transup         # Uses update-strings.sh
make transcompile    # Uses compile-strings.sh
```

---

**Note**: Prefer using Makefile targets when available for consistency and error handling.
