"""Syntax tests for plugin source files."""

import ast
import unittest

from .support import ROOT


class TestPythonSyntax(unittest.TestCase):
    def test_all_plugin_python_files_parse(self):
        paths = [ROOT / "__init__.py", *sorted((ROOT / "config").rglob("*.py"))]
        paths.append(ROOT / "eCH_0271_plugin.py")
        paths.append(ROOT / "eCH_0271_plugin_dialog.py")

        for path in paths:
            with self.subTest(path=path.relative_to(ROOT)):
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


if __name__ == "__main__":
    unittest.main()
