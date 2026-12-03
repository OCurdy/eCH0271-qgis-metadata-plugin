# Scripts Directory

This directory contains utility scripts for the eCH-0271 QGIS Metadata Plugin.

## Available Scripts

### Build & Internationalization
- `update-strings.sh` - Update translation strings (.ts files)
- `compile-strings.sh` - Compile translations to .qm files

## Usage

### Update Translations
```bash
# Generate/update .ts files
./update-strings.sh fra ger ita eng

# Compile to .qm files
./compile-strings.sh lrelease fra ger ita eng
```

### Via Makefile (Recommended)
```bash
make transup         # Update translation strings
make transcompile    # Compile translations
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
./scripts/update-strings.sh fra ger ita eng
```

Or use Makefile targets which handle paths automatically (recommended):
```bash
make transup         # Uses update-strings.sh
make transcompile    # Uses compile-strings.sh
```

---

**Note**: Prefer using Makefile targets when available for consistency and error handling.
