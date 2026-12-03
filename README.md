# eCH-0271 QGIS Metadata Plugin

**Plugin QGIS pour créer et exporter des métadonnées géospatiales au format eCH-0271 (standard suisse)**

## 🚀 Quick Start

```bash
# Lancer le plugin en développement
make docker-dev

# Voir les commandes disponibles
make docker-info
```

## 📚 Documentation

- **📖 Développement rapide**: Voir `documentation/QUICKSTART_DOCKER.md`
- **📋 Index complet**: Voir `documentation/INDEX.md`
- **🛠️ Scripts utilitaires**: Voir `scripts/README.md`

**Documentation de session complète** (12+ documents):
📁 `/home/cuo/.copilot/session-state/6558875c-888b-43e3-bb45-258e535e59c0/files/`
- Lire: `_DOCUMENTATION_MANIFEST.txt` pour l'index complet
- Lire: `STATUS_DASHBOARD.txt` pour l'état du projet

## 🎯 Features

✅ **Auto-load** des métadonnées QGIS natives
✅ **Formulaire** pour éditer métadonnées eCH-0271
✅ **Export XML** conforme au standard
✅ **Multi-langue** (FR/DE/IT/EN/RM)
✅ **Tests unitaires** (10/10 passing)

## 🔧 Development

```bash
# Tests
make test

# Linting
make pylint

# Nettoyer données QGIS
make docker-clean
```

---

## 📋 Tableau des Champs eCH-0271

Voir ci-dessous pour la documentation détaillée du format eCH-0271 et le mapping des champs.

## A. En-tête de la métadonnée (`che:CHE_MD_Metadata`)

| Champ | Card. | Widget | Élément XML cible |
|---|---|---|---|
| Identifiant de la métadonnée (UUID) | [1..1] | QLineEdit (auto-généré) | `mdb:metadataIdentifier/mcc:MD_Identifier/mcc:code` + `mcc:codeSpace`=`urn:uuid` |
| Langue de la métadonnée (défaut) | [1..1] | QComboBox (DE/FR/IT/EN) | `mdb:defaultLocale/lan:PT_Locale` |
| Autres langues de la métadonnée | [0..n] | QListWidget / checkboxes | `mdb:otherLocale` (× n) |
| Portée (`resourceScope`) | [1..1] | QComboBox (`dataset`, `series`, …) | `mdb:metadataScope/mdb:MD_MetadataScope/mdb:resourceScope` |
| Date de création | [1..1] | QDateTimeEdit | `mdb:dateInfo[creation]` |
| Date de révision | [1..1] | QDateTimeEdit | `mdb:dateInfo[revision]` |
| Norme de métadonnée | [1..1] | (fixe) | `mdb:metadataStandard` = `eCH-0271` |

## B. Identification de la ressource (`che:CHE_MD_DataIdentification`)

| Champ | Card. | Widget | Élément XML cible |
|---|---|---|---|
| **Title** | [1..5] | 5 QLineEdit (DE/FR/IT/EN/RM) | `mri:citation/cit:CI_Citation/cit:title` (PT_FreeText) |
| **Alternate title** | [1..5] | 5 QLineEdit | `cit:alternateTitle` (PT_FreeText) |
| Date de la citation | [1..1] | QDateTimeEdit | `cit:CI_Citation/cit:date/cit:CI_Date` |
| **Abstract** | [1..5] | 5 QPlainTextEdit | `mri:abstract` (PT_FreeText) |
| **Default Locale of the Resource** | [1..1] | QComboBox (FR/DE/IT/EN) | `mri:defaultLocale/lan:PT_Locale` |
| **Topic Category** | [1..1] | QComboBox (codelist ISO) | `mri:topicCategory/mri:MD_TopicCategoryCode` |
| **Sub Topic Category** | [0..1] | QComboBox (codelist `CHE_MD_SubTopicCategoryCode`) | `che:subTopicCategory/che:CHE_MD_SubTopicCategoryCode` |
| **Keywords** | [1..n] | QTableWidget (mot-clé multilingue + thésaurus) | `mri:descriptiveKeywords/mri:MD_Keywords` |
| **Maintenance and update frequency** | [1..1] | QComboBox (codelist `MD_MaintenanceFrequencyCode`) | `mri:resourceMaintenance/che:CHE_MD_MaintenanceInformation/mmi:maintenanceAndUpdateFrequency` |
| **Point of contact for the resource** | [1..1] | Sélecteur d'objet réutilisable + checkbox « Embed » | `mri:pointOfContact/cit:CI_Responsibility` (rôle `pointOfContact`) |
| **Data owner** *(recommandé)* | [0..1] | Sélecteur d'objet réutilisable | `mri:pointOfContact/cit:CI_Responsibility` (rôle `owner`) |
| **Legal Constraints (otherConstraints)** | [1..1] | QComboBox (termes opendata.swiss / codelist ISO) | `mri:resourceConstraints/che:CHE_MD_LegalConstraints/mco:otherConstraints` |
| **Online Resource** | [0..n] | QTableWidget (URL + protocole + nom + description multilingue) | `mdb:distributionInfo/mrd:MD_Distribution/mrd:transferOptions/mrd:MD_DigitalTransferOptions/mrd:onLine/cit:CI_OnlineResource` |
| **Associated Resource** | [0..n] | QTableWidget (titre multilingue + code `DS_AssociationTypeCode`) | `mri:associatedResource/mri:MD_AssociatedResource` |
| **Basic Geodata** | [0..1] | QCheckBox + champ code + QComboBox niveau légal | `che:basicGeodata` + `che:basicGeodataInformation/che:CHE_MD_BasicGeodataInformation` |

## C. Distribution (`mdb:distributionInfo`)

| Champ | Card. | Widget | Élément XML cible |
|---|---|---|---|
| **Distribution format** | [0..n] | Sélecteur réutilisable (`xlink:show="embed" uuidref="..."`) | `mrd:distributionFormat/mrd:MD_Format/mrd:formatSpecificationCitation/cit:CI_Citation/cit:title` |
| **Online Resource (distribution)** | [0..n] | QTableWidget (URL multilingue + protocole + nom + description multilingue + fonction) | `mrd:transferOptions/mrd:MD_DigitalTransferOptions/mrd:onLine/cit:CI_OnlineResource` |

## D. Ordre des enfants dans `che:CHE_MD_DataIdentification`

| # | Élément | Card. |
|---|---|---|
| 1 | `mri:citation` | [1..1] |
| 2 | `mri:abstract` | [1..1] |
| 3 | `mri:extent` | [0..n] |
| 4 | `mri:resourceMaintenance` | [1..1] |
| 5 | `mri:resourceConstraints` | [1..1] |
| 6 | `mri:pointOfContact` (rôle `pointOfContact`) | [1..1] |
| 7 | `mri:pointOfContact` (rôle `owner`) | [0..1] |
| 8 | `mri:descriptiveKeywords` | [1..n] |
| 9 | `mri:associatedResource` | [0..n] |
| 10 | `mri:defaultLocale` | [1..1] |
| 11 | `che:subTopicCategory` | [0..1] |
| 12 | `che:basicGeodata` | [0..1] |
| 13 | `che:basicGeodataInformation` | [0..1] |

> ⚠️ L'ordre exact des éléments 4 à 9 et 11 à 13 doit être **validé contre le XSD `eCH-0271-1-0-0.xsd`** avant de figer le code d'export.