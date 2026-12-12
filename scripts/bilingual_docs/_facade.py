"""Shared facade lookup so monkeypatches on check_bilingual_docs propagate."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

_MISSING: Any = object()
_FACADE: dict[str, Any] | None = None
_FACADES: list[tuple[dict[str, Any], dict[str, Any]]] = []


def set_facade(namespace: dict[str, Any]) -> None:
    global _FACADE
    _FACADE = namespace
    snapshot = dict(namespace)
    for idx, (existing_ns, _) in enumerate(_FACADES):
        if existing_ns is namespace:
            _FACADES[idx] = (namespace, snapshot)
            return
    _FACADES.append((namespace, snapshot))


def _ensure_facade() -> None:
    if _FACADES:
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

    if not _FACADES:
        set_facade(vars(mod))


def get_attr(name: str, default: Any = _MISSING) -> Any:
    if not _FACADES:
        _ensure_facade()
    for ns, init_ns in reversed(_FACADES):
        if name in ns and (name not in init_ns or ns[name] is not init_ns[name]):
            return ns[name]
    for ns, _ in reversed(_FACADES):
        if name in ns:
            return ns[name]
    if default is not _MISSING:
        return default
    raise KeyError(name)
