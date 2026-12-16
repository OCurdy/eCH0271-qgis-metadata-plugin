# Scripts Directory

This directory contains utility scripts for the eCH-0271 QGIS Metadata Plugin.

## Available Scripts

### Docker Development
- `docker-dev-logs.sh` - Launch QGIS in Docker with live streaming logs
  - Recommended for development with real-time output
  - Alternative to `make docker-dev-logs`

### Translation/Internationalization
- `update-strings.sh` - Update translation strings (.ts files)
- `compile-strings.sh` - Compile translations to .qm files

## Usage

### Docker Development
```bash
# Launch QGIS with live logs
./scripts/docker-dev-logs.sh
```

Or use Makefile (recommended):
```bash
make docker-dev       # Launch QGIS (normal)
make docker-dev-logs  # Launch QGIS with logs
```

### Update Translations
```bash
# Generate/update .ts files
./scripts/update-strings.sh fra ger ita eng

# Compile to .qm files
./scripts/compile-strings.sh lrelease fra ger ita eng
```

Or use Makefile targets (recommended):
```bash
make transup         # Update translation strings
make transcompile    # Compile translations
```

## Running Scripts

Always run scripts from the project root:
```bash
cd /home/cuo/Projets/eCH0271-qgis-metadata-plugin
./scripts/docker-dev-logs.sh
./scripts/update-strings.sh fra ger ita eng
```

## Best Practices

1. Keep scripts focused and single-purpose
2. Add proper error handling (`set -e`)
3. Add comments for complex logic
4. Make scripts executable: `chmod +x script.sh`
5. Test before committing

---

**Note**: Prefer using **Makefile targets** when available:
- More robust (handles paths automatically)
- Better error handling
- Consistent across team members
- Documented in `make docker-info`

See `../Makefile` for all available targets.
