"""Shared facade lookup so monkeypatches on check_bilingual_docs propagate."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

_MISSING: Any = object()
_FACADE: dict[str, Any] | None = None


def set_facade(namespace: dict[str, Any]) -> None:
    global _FACADE
    _FACADE = namespace


def _ensure_facade() -> None:
    if _FACADE:
        return
    existing = sys.modules.get("check_bilingual_docs") or sys.modules.get(
        "scripts.check_bilingual_docs"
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
        mod = importlib.import_module("check_bilingual_docs")
    finally:
        if added_to_path and scripts_dir in sys.path:
            sys.path.remove(scripts_dir)

    if not _FACADE:
        set_facade(vars(mod))


def get_attr(name: str, default: Any = _MISSING) -> Any:
    if not _FACADE:
        _ensure_facade()
    if _FACADE is not None and name in _FACADE:
        return _FACADE[name]
    if default is not _MISSING:
        return default
    raise KeyError(name)
