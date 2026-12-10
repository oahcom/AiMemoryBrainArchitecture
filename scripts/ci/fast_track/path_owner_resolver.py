"""AIMBA Fast-Track Path-to-Owner Resolver (PEP 420 namespace package, stdlib only).

Implements:
- Authoritative LAYER_TO_OWNER matrix (A-I) and real-repo DIRECTORY_TO_OWNER mapping
- docs/{en,zh-CN}/<layer>/... prefix stripping (including root-level mapped files)
- Rename dual-path validation (filename + previous_filename)
- HIGH_RISK_OVERLAY_RULES (Forget/Fence/Auth -> D+I; fast-track/ratchet/receipt -> I)
- crates/ prohibition
- owner:* label union
- Fail-Closed handling for path traversal, unmapped paths, and empty file sets
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable, Mapping, Sequence

# Authoritative AIMBA directory layer -> owner mapping (A-I).
LAYER_TO_OWNER: dict[str, str] = {
    "A": "A",
    "B": "B",
    "C": "C",
    "D": "D",
    "E": "E",
    "F": "F",
    "G": "G",
    "H": "H",
    "I": "I",
}

# Authoritative AIMBA real-repository top-level directory/file -> owner mapping.
DIRECTORY_TO_OWNER: dict[str, str] = {
    # Layer A
    "01-system-architecture": "A",
    "11-roadmap-and-phases": "A",
    "12-testing-and-acceptance": "A",
    "13-engineering-decisions": "A",
    "ARCHITECTURE_ROADMAP.md": "A",
    # Layer B
    "02-domain-model": "B",
    # Layer C
    "07-agent-integration": "C",
    # Layer D
    "03-memory-brain": "D",
    # Layer E
    "04-memory-compiler": "E",
    # Layer F
    "05-memory-runtime": "F",
    # Layer G
    "06-memory-context": "G",
    # Layer H
    "08-bmcp-protocol": "H",
    # Layer I
    "00-governance": "I",
    "09-security-governance": "I",
    "10-storage-consistency": "I",
    "14-ai-development": "I",
    ".github": "I",
    "scripts": "I",
    "tests": "I",
    ".governance": "I",
}

# Mapped root-level single files allowed without a subdirectory segment.
ROOT_FILE_OWNERS: frozenset[str] = frozenset({"ARCHITECTURE_ROADMAP.md"})

# Supported localized documentation prefixes to strip before layer resolution.
DOCS_LOCALE_PREFIXES: tuple[str, ...] = (
    "docs/en/",
    "docs/zh-CN/",
)

# Paths under these prefixes are governance / CI infrastructure owned by Layer I.
CI_GOVERNANCE_PREFIXES: tuple[str, ...] = (
    ".github/",
    "scripts/ci/",
    "tests/ci/",
)

# Forbidden prefixes (non-goal: fast-track must never touch Rust crates).
FORBIDDEN_PREFIXES: tuple[str, ...] = ("crates/",)

# High-risk overlay rules: (rule_name, compiled_regex, overlay_owners).
HIGH_RISK_OVERLAY_RULES: tuple[tuple[str, re.Pattern[str], frozenset[str]], ...] = (
    (
        "security_forget_fence_auth",
        re.compile(r"(?:^|[/._-])(forget|fence|auth)(?:$|[/._-])", re.IGNORECASE),
        frozenset({"D", "I"}),
    ),
    (
        "governance_fast_track_ratchet_receipt",
        re.compile(
            r"(?:^|[/._-])(fast[-_]?track|ratchet|receipt)(?:$|[/._-])",
            re.IGNORECASE,
        ),
        frozenset({"I"}),
    ),
)

_LAYER_SEGMENT_RE = re.compile(r"^([A-I])(?:$|[-_].+)")
_OWNER_LABEL_RE = re.compile(r"^owner:([A-I])$")


class PathResolutionError(ValueError):
    """Fail-closed error raised when a path or file set cannot be safely resolved."""


@dataclass(frozen=True)
class ChangedFile:
    """Represents a changed file entry from a PR diff or GitHub files API."""

    filename: str
    previous_filename: str | None = None
    status: str | None = None


@dataclass(frozen=True)
class PathOwnerResolution:
    """Resolved owner set and metadata for a PR's changed files."""

    required_owners: tuple[str, ...]
    required_owner_labels: tuple[str, ...]
    checked_paths: tuple[str, ...]
    triggered_overlays: tuple[str, ...]


def _validate_safe_relative_path(raw_path: str) -> str:
    """Validate and normalize a repository-relative path (Fail-Closed on traversal)."""
    if not isinstance(raw_path, str):
        raise PathResolutionError("Path must be a string.")
    if "\x00" in raw_path:
        raise PathResolutionError(f"Null byte detected in path: {raw_path!r}")
    if "\\" in raw_path:
        raise PathResolutionError(f"Backslash not allowed in path: {raw_path!r}")
    stripped = raw_path.strip()
    if not stripped:
        raise PathResolutionError("Empty path is not allowed.")
    if stripped.startswith("/"):
        raise PathResolutionError(f"Absolute path not allowed: {raw_path!r}")

    parts = stripped.split("/")
    for part in parts:
        if part in ("", ".", ".."):
            raise PathResolutionError(
                f"Path traversal or empty segment detected: {raw_path!r}"
            )
    return "/".join(parts)


def _check_forbidden_path(norm_path: str) -> None:
    """Fail-Closed if the path touches forbidden directories such as crates/."""
    for prefix in FORBIDDEN_PREFIXES:
        if norm_path == prefix.rstrip("/") or norm_path.startswith(prefix):
            raise PathResolutionError(
                f"Forbidden path '{norm_path}': '{prefix}' is prohibited on fast-track."
            )


def _strip_docs_locale_prefix(norm_path: str) -> str:
    """Strip docs/en/ or docs/zh-CN/ prefix if present."""
    for prefix in DOCS_LOCALE_PREFIXES:
        if norm_path.startswith(prefix):
            remainder = norm_path[len(prefix) :]
            if not remainder or ("/" not in remainder and remainder not in ROOT_FILE_OWNERS):
                raise PathResolutionError(
                    f"Localized doc path '{norm_path}' must include '<layer>/<subpath>'."
                )
            return remainder
    return norm_path


def _resolve_base_layer_owner(norm_path: str) -> str:
    """Map a validated, normalized path to its base AIMBA layer owner (A-I)."""
    _check_forbidden_path(norm_path)

    for ci_prefix in CI_GOVERNANCE_PREFIXES:
        if norm_path.startswith(ci_prefix):
            return LAYER_TO_OWNER["I"]

    effective_path = _strip_docs_locale_prefix(norm_path)
    parts = effective_path.split("/")
    top_segment = parts[0]

    if len(parts) < 2:
        if top_segment in ROOT_FILE_OWNERS and top_segment in DIRECTORY_TO_OWNER:
            return DIRECTORY_TO_OWNER[top_segment]
        raise PathResolutionError(
            f"Unmapped root-level path '{norm_path}': must reside under a mapped layer A-I."
        )

    if top_segment in DIRECTORY_TO_OWNER and top_segment not in ROOT_FILE_OWNERS:
        return DIRECTORY_TO_OWNER[top_segment]

    match = _LAYER_SEGMENT_RE.match(top_segment)
    if not match:
        raise PathResolutionError(
            f"Unmapped path '{norm_path}': top segment '{top_segment}' does not match layers A-I."
        )

    layer = match.group(1)
    if layer not in LAYER_TO_OWNER:
        raise PathResolutionError(f"Unknown layer '{layer}' for path '{norm_path}'.")
    return LAYER_TO_OWNER[layer]


def _resolve_overlay_owners(norm_path: str) -> tuple[frozenset[str], tuple[str, ...]]:
    """Evaluate HIGH_RISK_OVERLAY_RULES against a normalized path."""
    owners: set[str] = set()
    triggered: list[str] = []
    for rule_name, pattern, overlay_owners in HIGH_RISK_OVERLAY_RULES:
        if pattern.search(norm_path):
            owners.update(overlay_owners)
            triggered.append(rule_name)
    return frozenset(owners), tuple(triggered)


def resolve_single_path(raw_path: str) -> tuple[frozenset[str], tuple[str, ...]]:
    """Resolve a single repository-relative path to (owners, triggered_overlays)."""
    norm_path = _validate_safe_relative_path(raw_path)
    base_owner = _resolve_base_layer_owner(norm_path)
    overlay_owners, triggered = _resolve_overlay_owners(norm_path)
    return frozenset({base_owner}) | overlay_owners, triggered


def parse_owner_labels(labels: Iterable[str]) -> frozenset[str]:
    """Extract and validate owner:* labels; fail closed on invalid owner:* labels."""
    owners: set[str] = set()
    for label in labels:
        if not isinstance(label, str):
            raise PathResolutionError(f"Invalid label type: {label!r}")
        if label.startswith("owner:"):
            match = _OWNER_LABEL_RE.match(label)
            if not match:
                raise PathResolutionError(
                    f"Invalid owner label '{label}': expected 'owner:A'..'owner:I'."
                )
            owners.add(LAYER_TO_OWNER[match.group(1)])
    return frozenset(owners)


def _coerce_changed_file(item: str | ChangedFile | Mapping[str, object]) -> ChangedFile:
    if isinstance(item, ChangedFile):
        return item
    if isinstance(item, str):
        return ChangedFile(filename=item)
    if isinstance(item, Mapping):
        filename = item.get("filename")
        if not isinstance(filename, str):
            raise PathResolutionError("File entry missing string 'filename'.")
        prev = item.get("previous_filename")
        if prev is not None and not isinstance(prev, str):
            raise PathResolutionError("File entry 'previous_filename' must be a string.")
        status = item.get("status")
        if status is not None and not isinstance(status, str):
            raise PathResolutionError("File entry 'status' must be a string.")
        return ChangedFile(filename=filename, previous_filename=prev, status=status)
    raise PathResolutionError(f"Unsupported changed file entry: {item!r}")


def resolve_owners_for_changes(
    changed_files: Sequence[str | ChangedFile | Mapping[str, object]],
    pr_labels: Iterable[str] = (),
) -> PathOwnerResolution:
    """Resolve the full union of required owners for changed files and PR owner:* labels.

    Fail-Closed if:
    - changed_files is empty
    - any path (including previous_filename on rename) fails traversal/forbidden/mapping checks
    - any owner:* label is malformed
    - resulting owner set is empty
    """
    if not changed_files:
        raise PathResolutionError("Empty changed_files set: fail-closed.")

    all_owners: set[str] = set()
    checked_paths: list[str] = []
    triggered_overlays: set[str] = set()

    for raw_entry in changed_files:
        entry = _coerce_changed_file(raw_entry)
        norm_filename = _validate_safe_relative_path(entry.filename)
        owners, overlays = resolve_single_path(norm_filename)
        all_owners.update(owners)
        triggered_overlays.update(overlays)
        checked_paths.append(norm_filename)

        if entry.previous_filename is not None:
            norm_prev = _validate_safe_relative_path(entry.previous_filename)
            prev_owners, prev_overlays = resolve_single_path(norm_prev)
            all_owners.update(prev_owners)
            triggered_overlays.update(prev_overlays)
            checked_paths.append(norm_prev)

    label_owners = parse_owner_labels(pr_labels)
    all_owners.update(label_owners)

    if not all_owners:
        raise PathResolutionError("Resolved owner set is empty: fail-closed.")

    sorted_owners = tuple(sorted(all_owners))
    sorted_labels = tuple(f"owner:{owner}" for owner in sorted_owners)
    return PathOwnerResolution(
        required_owners=sorted_owners,
        required_owner_labels=sorted_labels,
        checked_paths=tuple(checked_paths),
        triggered_overlays=tuple(sorted(triggered_overlays)),
    )
