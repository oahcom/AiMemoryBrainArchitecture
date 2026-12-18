"""Manifest declaration loading and verification helpers."""
from __future__ import annotations

import re
from typing import Any

import yaml

import hashlib

from manifest_blob_pin_findings import Finding as ClassifiedFinding
from manifest_blob_pin_extract import (
    bind_blob_sha256_path,
    absent_declaration,
    as_mapping,
    discover_manifests,
    extract_manifest_pins,
    is_absent_prompt_snapshot_sentinel,
    nonempty,
    pointer_token,
    validate_current_prompt_pair,
    walk_declarations,
)
from manifest_blob_pin_types import (
    _load_yaml,
    ABSENT_DECLARATION_SENTINELS,
    BLOB_SHA256_KEY,
    HEX64,
    Git,
    Incomplete,
    Pin,
    Finding,
    PinCollection,
    PolicyFinding,
    Violation,
    add_finding,
    git_blob_sha,
)
from manifest_blob_pins_batch import parse_manifest_bytes_to_pin_map

def load_manifest_pins(
    git: Git,
    commit: str,
    manifest_path: str,
    reference_mode_issues: list[PolicyFinding] | None = None,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
) -> PinCollection:
    resolved = git.resolve_commit(commit)
    raw = git.object_bytes(resolved, manifest_path)

    try:
        document = _load_yaml(raw.decode("utf-8"))
    except (UnicodeError, yaml.YAMLError) as exc:
        raise Incomplete(
            f"cannot parse manifest {manifest_path} at {resolved}: {exc}"
        ) from exc

    if not isinstance(document, dict):
        raise Incomplete(
            f"manifest {manifest_path} at {resolved} is not a YAML mapping"
        )

    return extract_manifest_pins(
        manifest_path,
        document,
        resolved,
        reference_mode_issues=reference_mode_issues,
        allow_missing_reference_mode=allow_missing_reference_mode,
        allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
        git=git,
    )


def read_all_pins(
    git: Git,
    commit: str,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
) -> tuple[list[str], PinCollection]:
    resolved = git.resolve_commit(commit)
    manifests = discover_manifests(git, resolved)

    if not manifests:
        raise Incomplete(f"no manifests found in commit {resolved}")

    pins: list[Pin] = []
    findings: list[PolicyFinding] = []

    for manifest_path in manifests:
        manifest_pins = load_manifest_pins(
            git,
            resolved,
            manifest_path,
            reference_mode_issues=findings,
            allow_missing_reference_mode=allow_missing_reference_mode,
            allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
        )
        pins.extend(manifest_pins)

    return manifests, PinCollection(
        pins=pins,
        policy_findings=findings,
    )


def verify_unpinned_prompt_snapshot_paths(
    git: Git,
    commit: str,
    manifests: list[str],
    findings: list[Finding] | None = None,
) -> tuple[int, int, list[str]]:
    """Verify prompt snapshot paths even when no digest or byte pin is declared.

    A non-empty executed_prompt_snapshot_file is an independent existence
    claim. Only the exact absent-prompt sentinel is exempt. Records with
    usable digest/byte metadata are already checked by the ordinary pin
    verification loop and are not checked twice here.
    """
    missing = 0
    incomplete = 0
    problems: list[str] = []
    findings = findings if findings is not None else []

    for manifest_path in manifests:
        try:
            raw = git.object_bytes(commit, manifest_path)
            document = _load_yaml(raw.decode("utf-8"))
        except (UnicodeError, yaml.YAMLError, Incomplete, Violation) as exc:
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: {exc}"
            )
            continue

        if not isinstance(document, dict):
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: "
                "top-level YAML is not a mapping"
            )
            continue

        session_evidence = document.get("session_evidence", []) or []
        if not isinstance(session_evidence, list):
            continue

        for index, item in enumerate(session_evidence):
            if not isinstance(item, dict):
                continue

            if is_absent_prompt_snapshot_sentinel(
                manifest_path, item, git, commit
            ):
                continue

            declared_path = item.get("executed_prompt_snapshot_file")
            if not nonempty(declared_path):
                continue

            has_usable_pin = False
            for key in (
                "executed_prompt_sha256",
                "executed_prompt_bytes",
            ):
                value = item.get(key)
                if value is None:
                    continue
                if isinstance(value, str) and (
                    not value.strip() or value == "NOT_VERIFIED"
                ):
                    continue
                has_usable_pin = True
                break

            # The ordinary pin loop already checks the path for these records.
            if has_usable_pin:
                continue

            path = declared_path.strip()
            field = (
                f"session_evidence[{index}]."
                "executed_prompt_snapshot_file"
            )

            try:
                git.object_bytes(commit, path)
            except Violation:
                missing += 1
                diagnostic = (
                    f"PATH_MISSING prompt_snapshot path={path} "
                    f"field={field}"
                )
                problems.append(diagnostic)
                add_finding(
                    findings,
                    "PATH_MISSING",
                    manifest_path,
                    field,
                    path,
                    "prompt_snapshot",
                    "declared snapshot path does not resolve to a Git blob",
                )
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE prompt_snapshot path={path} "
                    f"field={field}: {exc}"
                )

    return missing, incomplete, problems


def verify_blob_sha256_declarations(
    git: Git,
    commit: str,
    manifests: list[str],
    findings: list[Finding] | None = None,
    classified: list[ClassifiedFinding] | None = None,
) -> tuple[int, int, int, int, int, int, list[str]]:
    """Verify and classify every non-empty blob_sha256 declaration."""
    pins = ok = mismatch = missing = incomplete = unbound = 0
    problems: list[str] = []
    findings = findings if findings is not None else []
    classified = classified if classified is not None else []

    for manifest_path in manifests:
        try:
            raw = git.object_bytes(commit, manifest_path)
            document = _load_yaml(raw.decode("utf-8"))
        except (UnicodeError, yaml.YAMLError, Incomplete, Violation) as exc:
            incomplete += 1
            problems.append(f"INCOMPLETE manifest={manifest_path}: {exc}")
            continue

        if not isinstance(document, dict):
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: top-level YAML is not a mapping"
            )
            continue

        for pointer, field, declared_value, container in walk_declarations(
            document,
            manifest_path=manifest_path,
            git=git,
            commit=commit,
        ):
            # Empty/null placeholders are not blob identities.
            if declared_value is None or (
                isinstance(declared_value, str) and not declared_value.strip()
            ):
                continue

            pins += 1
            occurrence_field = ".".join(
                part.replace("~1", "/").replace("~0", "~")
                for part in pointer.lstrip("/").split("/")
                if part
            )

            if isinstance(declared_value, bool) or not isinstance(declared_value, str):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"field={occurrence_field} declared={declared_value!r}: "
                    "declaration is not a string"
                )
                continue

            declared = declared_value.strip()
            _, path = bind_blob_sha256_path(container, field)

            if not path:
                unbound += 1
                classified.append(
                    ClassifiedFinding(
                        manifest=manifest_path,
                        field=occurrence_field,
                        classification="UNRESOLVED",
                        reason="LOCATOR_MISSING",
                        declared=declared or "<not-declared>",
                        actual="<not-queried>",
                        path="",
                        algorithm="sha256",
                    )
                )
                add_finding(
                    findings,
                    "UNBOUND_BLOB_SHA256",
                    manifest_path,
                    occurrence_field,
                    "",
                    "sha256",
                    f"unbound declaration {declared}",
                )
                continue

            if not HEX64.fullmatch(declared):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"field={occurrence_field} path={path}: "
                    f"invalid SHA-256 declaration {declared!r}"
                )
                continue

            try:
                data = git.object_bytes(commit, path)
            except Violation:
                missing += 1
                classified.append(
                    ClassifiedFinding(
                        manifest=manifest_path,
                        field=occurrence_field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path=path,
                        algorithm="sha256",
                    )
                )
                add_finding(
                    findings,
                    "PATH_MISSING",
                    manifest_path,
                    occurrence_field,
                    path,
                    "sha256",
                    f"declared digest {declared}; pinned path is absent",
                )
                continue
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"field={occurrence_field} path={path}: {exc}"
                )
                continue

            actual = hashlib.sha256(data).hexdigest()
            if actual != declared.lower():
                mismatch += 1
                classified.append(
                    ClassifiedFinding(
                        manifest=manifest_path,
                        field=occurrence_field,
                        classification="MISMATCH",
                        reason="DIGEST_MISMATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm="sha256",
                    )
                )
                add_finding(
                    findings,
                    "MISMATCH",
                    manifest_path,
                    occurrence_field,
                    path,
                    "sha256",
                    f"declared={declared} actual={actual}",
                )
            else:
                ok += 1
                classified.append(
                    ClassifiedFinding(
                        manifest=manifest_path,
                        field=occurrence_field,
                        classification="VERIFIED",
                        reason="DIGEST_MATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm="sha256",
                    )
                )

    return pins, ok, mismatch, missing, incomplete, unbound, problems


def pin_map_for_manifest_bytes(git: Git, commit: str, manifest_path: str, raw: bytes) -> dict[tuple[str, str, str, str, str], Pin]:
    return parse_manifest_bytes_to_pin_map(git, commit, manifest_path, raw, incomplete_cls=Incomplete, extract_manifest_pins_fn=extract_manifest_pins)


def pin_map_for_manifest(git: Git, commit: str, manifest_path: str) -> dict[tuple[str, str, str, str, str], Pin]:
    resolved = git.resolve_commit(commit)
    return pin_map_for_manifest_bytes(git, resolved, manifest_path, git.object_bytes(resolved, manifest_path))
