"""Shared facade lookup so monkeypatches on check_bilingual_docs propagate."""
from __future__ import annotations

from typing import Any

_FACADE: dict[str, Any] | None = None


def set_facade(namespace: dict[str, Any]) -> None:
    global _FACADE
    _FACADE = namespace


def get_attr(name: str, default: Any = None) -> Any:
    if _FACADE is not None and name in _FACADE:
        return _FACADE[name]
    return default
