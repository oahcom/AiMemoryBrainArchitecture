"""Pure policy primitives for the repository's architecture-only boundary."""
from __future__ import annotations

import re
from typing import Sequence

FORBIDDEN_ROOTS = ("crates", "benchmarks")
FORBIDDEN_FILENAMES = frozenset({"cargo.toml", "cargo.lock"})
ABSOLUTE_BLOCKING_LABELS = frozenset({"rust-impl-out-of-scope", "do-not-merge"})


def is_forbidden_path(path: str) -> bool:
    if not isinstance(path, str) or not path or "\x00" in path:
        raise ValueError("invalid changed path")
    normalized = path.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        raise ValueError(f"absolute changed path: {path!r}")
    parts = normalized.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"non-canonical changed path: {path!r}")
    normalized = "/".join(parts).casefold()
    return (
        any(normalized == root or normalized.startswith(root + "/") for root in FORBIDDEN_ROOTS)
        or parts[-1].casefold() in FORBIDDEN_FILENAMES
        or normalized.endswith(".rs")
    )


def has_absolute_blocker(labels: Sequence[str]) -> bool:
    if not isinstance(labels, (list, tuple, set, frozenset)):
        raise ValueError("labels are missing or malformed")
    if any(not isinstance(label, str) or not label.strip() for label in labels):
        raise ValueError("labels are missing or malformed")
    return bool({label.strip().casefold() for label in labels} & ABSOLUTE_BLOCKING_LABELS)
