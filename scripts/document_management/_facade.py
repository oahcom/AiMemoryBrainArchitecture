"""Facade namespace bridge so tests monkeypatching check_document_management work."""

from __future__ import annotations

from typing import Any

_FACADE_NS: dict[str, Any] = {}


def set_facade(namespace: dict[str, Any]) -> None:
    global _FACADE_NS
    _FACADE_NS = namespace


def get_attr(name: str) -> Any:
    return _FACADE_NS[name]
