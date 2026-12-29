"""Helpers for importing config modules without executing QGIS package wiring."""

import importlib
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _ensure_namespace(name: str, path: Path) -> None:
    if name in sys.modules:
        return
    package = types.ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules[name] = package


def import_config_module(name: str):
    """Import one config module without running config/__init__.py."""
    _ensure_namespace("config", ROOT / "config")
    parts = name.split(".")
    for index in range(2, len(parts)):
        package_name = ".".join(parts[:index])
        relative_parts = parts[1:index]
        _ensure_namespace(package_name, ROOT / "config" / Path(*relative_parts))
    return importlib.import_module(name)
