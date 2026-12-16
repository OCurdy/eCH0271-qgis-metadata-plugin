# Cleanup & Refactoring TODO

## Branche: `refactor/cleanup-and-lint`

### Phase 1: Code Quality (DONE ✅)
- [x] Apply Black formatter (line-length=120)
- [ ] Add helper methods for message dialogs

### Phase 2: Duplication Elimination (TODO)

#### Priority 1: Message Dialog Helpers (~80 occurrences)
Current pattern (repeats 80+ times):
```python
msg_title = self.translation_manager.get_message("key_title")
msg_text = self.translation_manager.get_message("key_text", **kwargs)
QMessageBox.warning(self, msg_title, msg_text)
```

**Solution:** Add these helper methods:
```python
def _show_info(self, title_key: str, text_key: str, **kwargs) -> None
def _show_warning(self, title_key: str, text_key: str, **kwargs) -> None
def _show_error(self, title_key: str, text_key: str, **kwargs) -> None
```

**Expected reduction:** ~80 lines saved, ~80 lines of calls simplified

**Files to refactor:**
- Lines using `QMessageBox.information()`
- Lines using `QMessageBox.warning()`
- Lines using `QMessageBox.critical()`

---

### Phase 3: Complexity Reduction (TODO)

#### Priority 1: `build_xml()` - Complexity 61 🔴
**Current:** 1 massive method (line 1618+)
**Problem:** 61 cyclomatic complexity = unmaintainable

**Solution:** Extract into sub-methods:
```python
def _build_xml_identification_section(self, root) -> None
def _build_xml_status_section(self, root) -> None
def _build_xml_access_section(self, root) -> None
def _build_xml_associated_section(self, root) -> None
def _build_xml_distribution_section(self, root) -> None
```

**Expected reduction:** Complexity 61 → 5-8 per method

---

#### Priority 2: `_populate_form_from_qgis_metadata()` - Complexity 50 🔴
**Current:** 1 massive method with tons of try/except
**Problem:** 50 cyclomatic complexity

**Solution:** Extract sections into helper methods
```python
def _extract_qgis_identification(self) -> None
def _extract_qgis_status(self) -> None
def _extract_qgis_contacts(self) -> None
def _extract_qgis_extents(self) -> None
# etc.
```

**Expected reduction:** Complexity 50 → 2-3 per method

---

#### Priority 3: Other High Complexity Functions
- [ ] `_extract_online_resources_from_xml()` - Complexity 29
- [ ] `_populate_form_from_xml()` - Complexity 28
- [ ] `_extract_ci_responsibility_from_xml()` - Complexity 23

---

### Phase 4: Common Patterns (TODO)

#### Pattern 1: Try/Except for XML Extraction
Occurs in many `_extract_*` methods. Create helper:
```python
def _safe_extract(self, func: Callable, default=None) -> Any:
    """Safely extract data with error handling"""
    try:
        return func()
    except Exception as e:
        print(f"[Extract] Error: {e}")
        return default
```

---

## Metrics Before/After

| Metric | Before | Target | Status |
|--------|--------|--------|--------|
| Lines | 3585 | < 3200 | ⏳ |
| Black compliance | ❌ | ✅ | ✅ |
| Max complexity | 61 | < 15 | ⏳ |
| Helper coverage | 0% | > 90% | ⏳ |
| Duplication (messages) | 80x | 1x | ⏳ |

---

## Implementation Order

1. **Add message helpers** (1-2 hours)
   - Add `_show_info()`, `_show_warning()`, `_show_error()`
   - Replace 80 occurrences with calls to helpers

2. **Refactor `build_xml()`** (2-3 hours)
   - Extract into 5 sub-methods
   - Test with export

3. **Refactor `_populate_form_from_qgis_metadata()`** (1-2 hours)
   - Extract into helper methods
   - Test with QGIS native metadata

4. **Refactor other high-complexity functions** (1-2 hours)
   - Target complexity < 15

5. **Final verification**
   - Run pylint again
   - Run Black again
   - Test all features

---

## Commands

```bash
# Check complexity
python3 -m radon cc eCH_0271_plugin_dialog.py --show-complexity

# Format with Black
python3 -m black eCH_0271_plugin_dialog.py --line-length=120

# Check after refactoring
python3 -m pylint eCH_0271_plugin_dialog.py --disable=all --enable=R,C
```

---

## Status

- Branch: `refactor/cleanup-and-lint`
- Created: 2026-12-16
- Expected completion: TBD
