#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Simple syntax validation script."""

import ast
import sys

files_to_check = [
    'config/thesaurus_search_widget.py',
    'eCH_0271_plugin_dialog.py',
]

all_ok = True
for filepath in files_to_check:
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            ast.parse(f.read())
        print(f'✓ {filepath}: OK')
    except SyntaxError as e:
        print(f'✗ {filepath}: {e}')
        all_ok = False

if all_ok:
    print('\n✓ All files have valid Python syntax')
    sys.exit(0)
else:
    print('\n✗ Some files have syntax errors')
    sys.exit(1)
