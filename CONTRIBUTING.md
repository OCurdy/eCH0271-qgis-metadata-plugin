# Contributing to eCH-0271 QGIS Metadata Plugin

Merci d'intérêt pour contribuer au plugin eCH-0271 QGIS Metadata!

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- QGIS 3.44 LTS minimum
- Docker (optionnel, pour le développement en container)
- Git

### Development Setup

```bash
# Clone the repository
git clone https://github.com/swisstopo/eCH0271-qgis-metadata-plugin.git
cd eCH0271-qgis-metadata-plugin

# Start development environment
make docker-dev
# ou pour setup manuel:
./scripts/setup-qgis-manual.sh
```

Lisez `documentation/QUICKSTART_DOCKER.md` pour plus de détails.

## 🔄 Development Workflow

### 1. Create a Branch
```bash
git checkout -b feature/your-feature-name
# ou
git checkout -b fix/issue-name
```

### 2. Make Changes
```bash
# Edit files in your IDE
# The Docker container auto-mounts your local folder

# Test your changes in QGIS
make docker-dev

# Run tests
make test

# Check code quality
make pylint
```

### 3. Run Tests Locally
```bash
# Install test dependencies (once)
pip install pytest pytest-cov -q

# Run all tests
make test

# Run one module-specific suite
python -m unittest -v test.test_geocat_client

# Run only the tests that do not require QGIS
python -m unittest discover -s test -t .

# Run with coverage
pytest --cov=. test/
```

### 4. Commit Your Changes

We follow conventional commits:

```bash
# Format: type(scope): description
git commit -m "feat(metadata): add auto-load feature"
git commit -m "fix(dialog): resolve X11 display error"
git commit -m "docs(readme): update quick start guide"
git commit -m "test(api): add client error-path coverage"
```

**Conventional commit types**:
- `feat` - Nouvelle fonctionnalité
- `fix` - Correction de bug
- `docs` - Changements de documentation
- `test` - Ajout/modification de tests
- `refactor` - Refactorisation du code
- `perf` - Amélioration de performance
- `ci` - Changements CI/CD
- `chore` - Maintenance, dépendances

### 5. Push & Create Pull Request
```bash
git push origin feature/your-feature-name
# Créez une PR sur GitHub
```

## 🧪 Testing

### Add Tests for Your Feature

```bash
# Create test file (or add to existing)
# Location: test/test_your_feature.py

# Example structure:
import pytest
from unittest.mock import Mock
from eCH_0271_plugin_dialog import eCH0271Dialog

class TestYourFeature:
    def test_something(self):
        # Arrange
        dialog = eCH0271Dialog()
        
        # Act
        result = dialog.your_method()
        
        # Assert
        assert result is not None
```

### Run Tests
```bash
# All tests
make test

# Specific test
pytest test/test_your_feature.py -v

# With coverage
pytest --cov=. --cov-report=html test/

# Check coverage report
open htmlcov/index.html
```

**Coverage targets**: Aim for 80%+ on new code.

## 📝 Code Style

### Python
- Follow PEP 8
- Use type hints where possible
- Maximum line length: 100 characters
- Use docstrings for classes and public methods

### Format Check
```bash
make pylint      # Static analysis
make test        # Including syntax check
```

### Example Code Style
```python
"""Module description."""

from typing import Optional, List
from qgis.core import QgsLayerMetadata, QgsProject


def load_metadata(layer_name: str) -> Optional[QgsLayerMetadata]:
    """Load metadata from QGIS layer.
    
    Args:
        layer_name: Name of the layer to load metadata from
        
    Returns:
        QgsLayerMetadata object or None if layer not found
        
    Raises:
        ValueError: If layer_name is empty
    """
    if not layer_name:
        raise ValueError("layer_name cannot be empty")
    
    project = QgsProject.instance()
    layer = project.mapLayersByName(layer_name)
    
    if layer:
        return layer[0].metadata()
    return None
```

## 📂 Project Structure

Respect la structure du projet:

```
eCH0271-qgis-metadata-plugin/
├── [core files]              # Code du plugin à la racine
├── documentation/            # Documentation (.md)
├── scripts/                  # Scripts utilitaires (.sh)
├── test/                     # Tests unitaires
└── [ressources]              # i18n, config, help, thesaurus
```

Lisez `documentation/PROJECT_STRUCTURE.md` pour plus de détails.

## 🌐 Internationalization

If you add new strings to the UI:

```bash
# Update translation strings
make transup

# Edit translations in i18n/ folder
# Then compile
make transcompile
```

## 🐛 Bug Reports

Quand vous trouvez un bug:

1. **Vérifiez si c'est déjà reporté**
   - Cherchez dans les GitHub Issues
   
2. **Créez un nouveau rapport** si nécessaire:
   - Titre clair et descriptif
   - Étapes pour reproduire
   - Comportement attendu vs réel
   - Logs (Python Console in QGIS)
   - Environnement (QGIS version, OS, Python version)

3. **Lier à un PR** si vous fixez le bug:
   - Dans le PR, réferencez l'issue: `Fixes #123`

## 📚 Documentation

### Add Documentation

If your change requires documentation:

```bash
# Edit existing docs
vi documentation/QUICKSTART_DOCKER.md

# Or create new doc
touch documentation/YOUR_FEATURE.md
# Update documentation/INDEX.md to link it
```

### Documentation Style

- Utilisez Markdown
- Incluez des exemples de code
- Incluez des étapes pour reproduire
- Testez les liens

## 🔍 Code Review Checklist

Before submitting a PR, verify:

- [ ] Tests pass: `make test`
- [ ] Code is clean: `make pylint`
- [ ] Syntax is correct: `python3 -m py_compile *.py`
- [ ] No hardcoded paths or secrets
- [ ] Updated documentation if needed
- [ ] Commits follow conventional format
- [ ] No unnecessary dependencies added
- [ ] Python 3.9+ compatible

## 🚀 Release Process

(For maintainers)

```bash
# Update version in metadata.txt
vi metadata.txt  # Change version = X.Y.Z

# Create release branch
git checkout -b release/X.Y.Z

# Update CHANGELOG
vi CHANGELOG.md

# Commit and tag
git commit -am "Release X.Y.Z"
git tag -a vX.Y.Z -m "Release X.Y.Z"
git push origin release/X.Y.Z --tags
```

## ❓ Questions?

- Lisez la documentation dans `documentation/`
- Vérifiez les issues et PR existants sur GitHub
- Contactez les mainteneurs

## 📄 License

By contributing, you agree that your contributions will be licensed under the project's license (see LICENSE file).

---

**Merci de contribuer!** 🎉

