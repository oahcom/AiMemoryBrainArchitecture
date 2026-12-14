"""Preflight and Git-tree evidence validation for session identity ratchet.

Extracted from ``scripts/ci/check_session_identity.py`` to keep that module
within size bounds while preserving CLI and Python API compatibility.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

try:
    from scripts.ci import check_session_identity as _csi
except ImportError:
    import check_session_identity as _csi

Violation = _csi.Violation
WORK_ITEMS = _csi.WORK_ITEMS
_discover_manifests = _csi._discover_manifests
_entry_violations = _csi._entry_violations
_extract_work_items_archive = _csi._extract_work_items_archive
_git = _csi._git
_git_text = _csi._git_text
_normalise_scalar = _csi._normalise_scalar
_read_yaml = _csi._read_yaml
is_parseable_session = _csi.is_parseable_session


def _session_identity_snapshot(root: Path) -> dict:
    """
    Return {(work_item_dir_name, entry_index): entry}.

    Parsing failures are fatal to preflight: an incomplete base/head
    comparison must never be interpreted as an empty change set.
    """
    result = {}

    for manifest in _discover_manifests(root):
        relative = manifest.relative_to(root).as_posix()
        work_item = manifest.parent.name

        try:
            document = _read_yaml(manifest)
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            raise RuntimeError(
                f"cannot parse {relative}: {type(exc).__name__}: {exc}"
            ) from exc

        if not isinstance(document, dict):
            raise RuntimeError(
                f"{relative}: manifest must be a YAML mapping"
            )

        if "session_evidence" not in document:
            continue

        entries = document["session_evidence"]
        if not isinstance(entries, list):
            raise RuntimeError(
                f"{relative}: session_evidence must be a list"
            )

        for index, entry in enumerate(entries, start=1):
            result[(work_item, index)] = entry

    return result


def _identity_pair(entry: Any) -> tuple:
    """
    Preserve raw YAML values. Changes to identity, status, or the
    authoritative evidence reference must trigger preflight.
    """
    if not isinstance(entry, dict):
        return (None, None, None)

    return (
        entry.get("implementing_ai_session"),
        entry.get("session_reference_status"),
        entry.get("session_evidence_ref"),
    )


def _session_evidence_git_path(
    work_item: str,
    entry: Any,
) -> str | None:
    """Return a validated repository-relative evidence path."""
    if not isinstance(entry, dict):
        return None

    reference = entry.get("session_evidence_ref")
    if not isinstance(reference, str) or not reference.strip():
        return None

    reference = reference.strip()
    relative = PurePosixPath(reference)

    if (
        relative.is_absolute()
        or ".." in relative.parts
        or len(relative.parts) < 4
        or relative.parts[:2] != (
            "14-ai-development",
            "work-items",
        )
        or relative.parts[2] != work_item
        or "\\" in reference
    ):
        return None

    return relative.as_posix()


def _git_blob_identity(
    root: Path,
    commit: str,
    path: str,
) -> str | None:
    """
    Return the Git blob ID for commit:path.

    None means that the exact path is absent from the tree.
    Git inspection failures raise RuntimeError.
    """
    listing = _git_text(
        root,
        "ls-tree",
        "-r",
        "--full-tree",
        "--format=%(path)",
        commit,
        "--",
        f":(literal){path}",
    )

    if path not in listing.splitlines():
        return None

    object_type = _git_text(
        root,
        "cat-file",
        "-t",
        f"{commit}:{path}",
    )

    if object_type != "blob":
        raise RuntimeError(
            f"session evidence path is not a Git blob: "
            f"{commit}:{path} type={object_type!r}"
        )

    return _git_text(
        root,
        "rev-parse",
        "--verify",
        f"{commit}:{path}",
    )


def _manifest_paths_in_tree(
    root: Path,
    commit: str,
) -> set[str]:
    """Return manifest paths present in a Git tree."""
    output = _git_text(
        root,
        "ls-tree",
        "-r",
        "--name-only",
        commit,
        "--",
        WORK_ITEMS,
    )

    return {
        line
        for line in output.splitlines()
        if line.endswith("/manifest.yaml")
        and line.startswith(WORK_ITEMS + "/")
    }


def _session_evidence_blob_changed(
    root: Path,
    base_commit: str,
    head_commit: str,
    work_item: str,
    entry: Any,
) -> bool:
    """
    Detect evidence-file creation, deletion, or Git blob replacement.

    Invalid references are handled by the authoritative evidence
    validator; they are not silently treated as unchanged files.
    """
    path = _session_evidence_git_path(work_item, entry)

    if path is None:
        return False

    base_blob = _git_blob_identity(
        root,
        base_commit,
        path,
    )
    head_blob = _git_blob_identity(
        root,
        head_commit,
        path,
    )

    return base_blob != head_blob


def _validate_session_identity_evidence(
    root: Path,
    work_item: str,
    entry: Any,
) -> list[Violation]:
    """
    Verify that a RECORDED session ID is explicitly attested by the
    evidence file declared by this same session_evidence entry.

    Authoritative source:
      session_evidence[].session_evidence_ref

    Required machine-readable line in that file:
      implementing_ai_session: <exact session ID>

    No other file, PR body, work item, or free-text occurrence is
    accepted as proof of identity.
    """
    if not isinstance(entry, dict):
        return []

    status = entry.get("session_reference_status")
    raw_session = entry.get("implementing_ai_session")

    if (
        not isinstance(status, str)
        or status.strip().upper() != "RECORDED"
    ):
        return []

    if not is_parseable_session(raw_session):
        return []

    session = raw_session.strip()
    reference = entry.get("session_evidence_ref")
    manifest_path = (
        f"{WORK_ITEMS}/{work_item}/manifest.yaml"
    )

    if not isinstance(reference, str) or not reference.strip():
        return [
            Violation(
                "SESSION_EVIDENCE_REF_MISSING",
                manifest_path,
                "1",
                "RECORDED identity requires session_evidence_ref",
            )
        ]

    reference = reference.strip()
    relative = PurePosixPath(reference)

    if (
        relative.is_absolute()
        or ".." in relative.parts
        or len(relative.parts) < 4
        or relative.parts[:2] != (
            "14-ai-development",
            "work-items",
        )
        or relative.parts[2] != work_item
    ):
        return [
            Violation(
                "SESSION_EVIDENCE_REF_INVALID",
                manifest_path,
                "1",
                f"session evidence reference must remain inside "
                f"its work-item directory: {reference!r}",
            )
        ]

    evidence_path = root.joinpath(*relative.parts)

    try:
        resolved_root = root.resolve()
        resolved_evidence = evidence_path.resolve(strict=True)
        resolved_evidence.relative_to(resolved_root)

        if not resolved_evidence.is_file():
            raise OSError("evidence reference is not a regular file")

        evidence_text = resolved_evidence.read_text(
            encoding="utf-8"
        )
    except (OSError, UnicodeError, ValueError) as exc:
        return [
            Violation(
                "SESSION_EVIDENCE_REF_INVALID",
                manifest_path,
                "1",
                f"cannot read declared session evidence "
                f"{reference!r}: {exc}",
            )
        ]

    expected = f"implementing_ai_session: {session}"

    if expected not in evidence_text.splitlines():
        return [
            Violation(
                "SESSION_EVIDENCE_ID_MISSING",
                manifest_path,
                "1",
                f"declared evidence {reference!r} does not contain "
                f"the exact identity declaration {expected!r}",
            )
        ]

    return []


def preflight_session_identity(
    root: Path,
    base_ref: str,
) -> tuple[list[Violation], int]:
    """
    Check additions, modifications, removals, and evidence changes.

    Exit-code mapping is performed by main():
      0 = no violations
      1 = changed entries contain violations
      2 = base/head comparison cannot be established
    """
    if not base_ref or not base_ref.strip():
        raise RuntimeError("--preflight requires --base-ref")

    shallow = _git_text(
        root,
        "rev-parse",
        "--is-shallow-repository",
    )
    if shallow == "true":
        raise RuntimeError(
            "preflight requires complete Git history"
        )

    resolved_base = _git_text(
        root,
        "rev-parse",
        "--verify",
        f"{base_ref}^{{commit}}",
    )

    resolved_head = _git_text(
        root,
        "rev-parse",
        "--verify",
        "HEAD^{commit}",
    )

    _git_text(
        root,
        "merge-base",
        resolved_head,
        resolved_base,
    )

    base_root = _extract_work_items_archive(
        root,
        resolved_base,
    )

    try:
        base_snapshot = _session_identity_snapshot(base_root)
        base_manifest_paths = _manifest_paths_in_tree(
            root,
            resolved_base,
        )
    finally:
        shutil.rmtree(base_root, ignore_errors=True)

    head_snapshot = _session_identity_snapshot(root)

    head_manifest_paths = {
        path.relative_to(root).as_posix()
        for path in _discover_manifests(root)
    }

    violations: list[Violation] = []
    changed: dict[tuple[str, int], Any] = {}

    # Process the union, not just the head keys. This makes removals visible.
    all_keys = sorted(
        set(base_snapshot) | set(head_snapshot),
        key=lambda item: (item[0], item[1]),
    )

    for key in all_keys:
        work_item, index = key
        manifest_path = (
            f"{WORK_ITEMS}/{work_item}/manifest.yaml"
        )

        base_entry = base_snapshot.get(key)
        head_entry = head_snapshot.get(key)

        if key not in head_snapshot:
            violations.append(
                Violation(
                    "SESSION_EVIDENCE_ENTRY_REMOVED",
                    manifest_path,
                    str(index),
                    f"session_evidence entry removed: "
                    f"work_item={work_item} entry_index={index}",
                )
            )
            continue

        if key not in base_snapshot:
            changed[key] = head_entry
            continue

        pair_changed = (
            _identity_pair(base_entry)
            != _identity_pair(head_entry)
        )

        evidence_changed = False

        # Check the evidence Git object for every RECORDED head entry.
        if (
            isinstance(head_entry, dict)
            and isinstance(
                head_entry.get("session_reference_status"),
                str,
            )
            and head_entry["session_reference_status"].strip().upper()
                == "RECORDED"
        ):
            evidence_changed = _session_evidence_blob_changed(
                root,
                resolved_base,
                resolved_head,
                work_item,
                head_entry,
            )

        if pair_changed or evidence_changed:
            changed[key] = head_entry

    # A deleted manifest with no session_evidence entries has no entry key
    # in either snapshot. Detect it independently.
    removed_manifest_paths = (
        base_manifest_paths - head_manifest_paths
    )

    removed_work_items_with_entries = {
        work_item
        for (work_item, index) in base_snapshot
        if (work_item, index) not in head_snapshot
    }

    for deleted_path in sorted(removed_manifest_paths):
        work_item = PurePosixPath(deleted_path).parent.name

        if work_item in removed_work_items_with_entries:
            continue

        violations.append(
            Violation(
                "SESSION_EVIDENCE_ENTRY_REMOVED",
                deleted_path,
                "manifest",
                f"manifest removed from head tree: "
                f"work_item={work_item}; "
                "manifest deletion prevents session evidence verification",
            )
        )
        changed[(
            work_item,
            0,
        )] = None

    # Validate every changed head entry.
    for (work_item, index), entry in sorted(
        changed.items(),
        key=lambda item: (item[0][0], item[0][1]),
    ):
        if index == 0:
            continue

        manifest_path = (
            f"{WORK_ITEMS}/{work_item}/manifest.yaml"
        )

        violations.extend(
            _entry_violations(
                manifest_path,
                index,
                entry,
            )
        )

        if (
            isinstance(entry, dict)
            and isinstance(
                entry.get("session_reference_status"),
                str,
            )
            and entry["session_reference_status"].strip().upper()
                == "RECORDED"
            and is_parseable_session(
                entry.get("implementing_ai_session")
            )
        ):
            evidence_violations = (
                _validate_session_identity_evidence(
                    root,
                    work_item,
                    entry,
                )
            )

            for violation in evidence_violations:
                violations.append(
                    Violation(
                        violation.code,
                        manifest_path,
                        str(index),
                        violation.detail,
                    )
                )

    changed_count = len(changed)

    # Removed entries are changes too, even though they have no head entry.
    removed_entry_count = sum(
        1
        for key in base_snapshot
        if key not in head_snapshot
    )

    # Manifest-only removals have already been represented in changed.
    changed_count += removed_entry_count

    return violations, changed_count
