"""Facade namespace bridge so tests monkeypatching check_document_management work."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

_FACADE_NS: dict[str, Any] = {}


def set_facade(namespace: dict[str, Any]) -> None:
    global _FACADE_NS
    _FACADE_NS = namespace


def _ensure_facade() -> None:
    if _FACADE_NS:
        return
    existing = sys.modules.get("check_document_management") or sys.modules.get(
        "scripts.check_document_management"
    )
    if existing is not None:
        set_facade(vars(existing))
        return

    scripts_dir = str(Path(__file__).resolve().parents[1])
    added_to_path = False
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
        added_to_path = True
    try:
        mod = importlib.import_module("check_document_management")
    finally:
        if added_to_path and scripts_dir in sys.path:
            sys.path.remove(scripts_dir)

    if not _FACADE_NS:
        set_facade(vars(mod))


def get_attr(name: str) -> Any:
    if not _FACADE_NS:
        _ensure_facade()
    return _FACADE_NS[name]
