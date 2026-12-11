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
import json
from pathlib import Path
import re
from typing import Iterable, Mapping, Sequence

class PathResolutionError(ValueError):
    """Fail-closed error raised when a path or file set cannot be safely resolved."""


# Single source of truth for owner -> directory mappings.
RELEASE_OWNERS_CONFIG_PATH: Path = (
    Path(__file__).resolve().parents[1] / "config" / "release-owners.json"
)

# Mapped root-level single files allowed without a subdirectory segment.
ROOT_FILE_OWNERS: frozenset[str] = frozenset({"ARCHITECTURE_ROADMAP.md"})

# Supported localized documentation prefixes to strip before layer resolution.
DOCS_LOCALE_PREFIXES: tuple[str, ...] = (
    "docs/en/",
    "docs/zh-CN/",
)

# Forbidden prefixes (non-goal: fast-track must never touch Rust crates).
FORBIDDEN_PREFIXES: tuple[str, ...] = ("crates/",)

# Supplemental fast-track-only mappings for paths not enumerated in release-owners.json.
# Must never overlap with any directory declared in release-owners.json.
_SUPPLEMENTAL_DIRECTORY_OWNERS: dict[str, str] = {
    "11-roadmap-and-phases": "A",
    "ARCHITECTURE_ROADMAP.md": "A",
    "tests": "A",
    ".governance": "I",
}


def _load_release_owners_ssot(
    config_path: Path = RELEASE_OWNERS_CONFIG_PATH,
) -> tuple[dict[str, str], dict[str, str], tuple[str, ...]]:
    """Load LAYER_TO_OWNER, DIRECTORY_TO_OWNER, and bilateral keywords from release-owners.json."""
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PathResolutionError(
            f"Failed to load release-owners SSOT from {config_path}: {exc}"
        ) from exc

    owners_cfg = raw.get("owners")
    if not isinstance(owners_cfg, Mapping) or not owners_cfg:
        raise PathResolutionError("release-owners.json missing non-empty 'owners' mapping.")

    layer_to_owner: dict[str, str] = {}
    ssot_dir_to_owner: dict[str, str] = {}
    bilateral_keywords: list[str] = []

    for owner_id in sorted(owners_cfg.keys()):
        entry = owners_cfg[owner_id]
        if not isinstance(entry, Mapping):
            raise PathResolutionError(f"Invalid owner config entry for {owner_id!r}.")
        layer_to_owner[owner_id] = owner_id
        prefixes = entry.get("path_prefixes") or ()
        if not isinstance(prefixes, Sequence) or isinstance(prefixes, (str, bytes)):
            raise PathResolutionError(f"Invalid path_prefixes for owner {owner_id!r}.")
        for prefix in prefixes:
            if not isinstance(prefix, str) or not prefix.strip():
                raise PathResolutionError(f"Invalid prefix {prefix!r} for owner {owner_id!r}.")
            norm = prefix.strip().rstrip("/")
            if any(
                norm == fp.rstrip("/") or norm.startswith(fp)
                for fp in FORBIDDEN_PREFIXES
            ):
                continue
            for locale_prefix in DOCS_LOCALE_PREFIXES:
                if norm.startswith(locale_prefix):
                    norm = norm[len(locale_prefix) :]
                    break
            norm = norm.strip("/")
            if not norm:
                continue
            existing = ssot_dir_to_owner.get(norm)
            if existing is not None and existing != owner_id:
                raise PathResolutionError(
                    f"Conflicting SSOT owners for '{norm}': {existing} vs {owner_id}."
                )
            ssot_dir_to_owner[norm] = owner_id

        for kw in entry.get("bilateral_path_keywords") or ():
            if isinstance(kw, str) and kw.strip() and kw.strip() not in bilateral_keywords:
                bilateral_keywords.append(kw.strip())

    overlap = sorted(set(ssot_dir_to_owner) & set(_SUPPLEMENTAL_DIRECTORY_OWNERS))
    if overlap:
        raise PathResolutionError(
            f"Supplemental directory mapping overlaps release-owners.json SSOT: {', '.join(overlap)}"
        )

    directory_to_owner = dict(ssot_dir_to_owner)
    directory_to_owner.update(_SUPPLEMENTAL_DIRECTORY_OWNERS)
    return layer_to_owner, directory_to_owner, tuple(bilateral_keywords)


LAYER_TO_OWNER, DIRECTORY_TO_OWNER, BILATERAL_SECURITY_KEYWORDS = _load_release_owners_ssot()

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
            r"(?:^|[/._-])(fast[-_]?track|session[-_]?identity|ratchet|receipt)(?:$|[/._-])",
            re.IGNORECASE,
        ),
        frozenset({"I"}),
    ),
    (
        "ci_workflow_and_script_security",
        re.compile(r"^(?:\.github/workflows/|scripts/ci/|tests/ci/)"),
        frozenset({"I"}),
    ),
    *(
        (
            (
                "security_bilateral_keywords",
                re.compile(
                    r"(?:^|[/._-])("
                    + "|".join(re.escape(k) for k in BILATERAL_SECURITY_KEYWORDS)
                    + r")(?:$|[/._-])",
                    re.IGNORECASE,
                ),
                frozenset({"I"}),
            ),
        )
        if BILATERAL_SECURITY_KEYWORDS
        else ()
    ),
)

_OWNER_LABEL_RE = re.compile(r"^owner:([A-I])$")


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
    effective_path = _strip_docs_locale_prefix(norm_path)
    parts = effective_path.split("/")
    top_segment = parts[0]

    if len(parts) < 2:
        if top_segment in ROOT_FILE_OWNERS and top_segment in DIRECTORY_TO_OWNER:
            return DIRECTORY_TO_OWNER[top_segment]
        raise PathResolutionError(
            f"Unmapped root-level path '{norm_path}': must reside under a mapped layer A-I."
        )

    best_prefix: str | None = None
    for prefix in DIRECTORY_TO_OWNER:
        if prefix in ROOT_FILE_OWNERS:
            continue
        if effective_path == prefix or effective_path.startswith(f"{prefix}/"):
            if best_prefix is None or len(prefix) > len(best_prefix):
                best_prefix = prefix
    if best_prefix is not None:
        return DIRECTORY_TO_OWNER[best_prefix]

    raise PathResolutionError(
        f"Unmapped path '{norm_path}': top segment '{top_segment}' is not in "
        "DIRECTORY_TO_OWNER (no layer-prefix fallback is permitted)."
    )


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
