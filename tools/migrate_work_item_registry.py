#!/usr/bin/env python3
"""Read-only, tree-based migration assessor for the work-item registry.

Inventory and source evidence deliberately have different trust boundaries:

* --source-tree selects the immutable Git commit being assessed. Work-item
  manifests and referenced Git blobs are read only from that commit.
* --inventory is a current-working-tree input. Its source_tree declaration
  must identify the exact resolved source commit.
* Inventory rows are matched by source_manifest.
* The registry schema is an output of a later governance phase. If absent
  from the selected source commit, schema validation is explicitly deferred.

The assessor never writes registry records. With --dry-run, --output is a
destination declaration only and is never created, inspected, or modified.
All report output is written to stdout; diagnostics are written to stderr.

Exit codes:
    0: all requested discovery, inventory, parsing, and pin checks completed.
       A schema absent from the historical source tree is reported as deferred.
    2: an assertion failed or a fail-closed data condition was encountered.
    4: command-line, inventory, or present-schema configuration is invalid.

Dependencies: Python 3.12 standard library and PyYAML.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

try:
    from ._migrate_work_item_registry_core import (
        CLASS_RE,
        COMMIT_PREFIX_RE,
        COMMIT_RE,
        FIELD_NAMES,
        IDENTITY_RE,
        IDENTITY_SHAPES,
        INVENTORY_STATES,
        INVENTORY_VERSION,
        OWNER_PATHS,
        PROMPT_COMMIT_PATHS,
        PROMPT_FILE_PATHS,
        PROMPT_ID_PATHS,
        PROMPT_ID_RE,
        PROMPT_SHA_PATHS,
        PROMPT_STATUS_PATHS,
        PROMPT_STATUS_VALUES,
        RISK_VALUES,
        SCHEMA_PATH,
        SHA256_RE,
        STATUS_VALUES,
        WORK_ITEMS_PREFIX,
        AssessmentError,
        ConfigurationError,
        GitBlob,
        Manifest,
        UniqueKeyLoader,
        _construct_unique_mapping,
        _inventory_file_path,
        _normalise_inventory_entries,
        candidate,
        discover_manifests,
        extract_identity,
        get_path,
        git,
        line_for_path,
        list_tree,
        load_inventory,
        parse_yaml,
        raw_text,
        read_blob,
        resolve_commit,
        resolve_tree,
        scalar_truncations,
        state_result,
        validate_inventory,
        walk_mapping,
    )
except ImportError:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.insert(0, _SCRIPT_DIR)
    from _migrate_work_item_registry_core import (  # type: ignore[no-redef]
        CLASS_RE,
        COMMIT_PREFIX_RE,
        COMMIT_RE,
        FIELD_NAMES,
        IDENTITY_RE,
        IDENTITY_SHAPES,
        INVENTORY_STATES,
        INVENTORY_VERSION,
        OWNER_PATHS,
        PROMPT_COMMIT_PATHS,
        PROMPT_FILE_PATHS,
        PROMPT_ID_PATHS,
        PROMPT_ID_RE,
        PROMPT_SHA_PATHS,
        PROMPT_STATUS_PATHS,
        PROMPT_STATUS_VALUES,
        RISK_VALUES,
        SCHEMA_PATH,
        SHA256_RE,
        STATUS_VALUES,
        WORK_ITEMS_PREFIX,
        AssessmentError,
        ConfigurationError,
        GitBlob,
        Manifest,
        UniqueKeyLoader,
        _construct_unique_mapping,
        _inventory_file_path,
        _normalise_inventory_entries,
        candidate,
        discover_manifests,
        extract_identity,
        get_path,
        git,
        line_for_path,
        list_tree,
        load_inventory,
        parse_yaml,
        raw_text,
        read_blob,
        resolve_commit,
        resolve_tree,
        scalar_truncations,
        state_result,
        validate_inventory,
        walk_mapping,
    )

__all__ = [
    "CLASS_RE",
    "COMMIT_PREFIX_RE",
    "COMMIT_RE",
    "FIELD_NAMES",
    "IDENTITY_RE",
    "IDENTITY_SHAPES",
    "INVENTORY_STATES",
    "INVENTORY_VERSION",
    "OWNER_PATHS",
    "PROMPT_COMMIT_PATHS",
    "PROMPT_FILE_PATHS",
    "PROMPT_ID_PATHS",
    "PROMPT_ID_RE",
    "PROMPT_SHA_PATHS",
    "PROMPT_STATUS_PATHS",
    "PROMPT_STATUS_VALUES",
    "RISK_VALUES",
    "SCHEMA_PATH",
    "SHA256_RE",
    "STATUS_VALUES",
    "WORK_ITEMS_PREFIX",
    "AssessmentError",
    "ConfigurationError",
    "GitBlob",
    "Manifest",
    "UniqueKeyLoader",
    "_construct_unique_mapping",
    "_inventory_file_path",
    "_normalise_inventory_entries",
    "candidate",
    "discover_manifests",
    "extract_identity",
    "get_path",
    "git",
    "line_for_path",
    "list_tree",
    "load_inventory",
    "parse_yaml",
    "raw_text",
    "read_blob",
    "resolve_commit",
    "resolve_tree",
    "scalar_truncations",
    "state_result",
    "validate_inventory",
    "walk_mapping",
    "apply_truncation_policy",
    "assess_field",
    "assess_identity",
    "assess_owner",
    "choose_scalar",
    "extract_candidates",
    "main",
    "validate_schema_presence",
]


def apply_truncation_policy(
    result: dict[str, Any],
    affected: dict[tuple[str, ...], dict[str, Any]],
) -> dict[str, Any]:
    """Downgrade any field whose selected evidence includes an affected scalar."""
    matches = []
    for item in result.get("candidates", []):
        source = item.get("source", "")
        if not isinstance(source, str) or not source.startswith("manifest."):
            continue
        suffix = source[len("manifest."):]
        candidate_path = tuple(suffix.split("."))
        details = affected.get(candidate_path)
        if details is None:
            continue
        matches.append({
            "source": source,
            "line": details["line"],
            "raw": details["raw"],
            "parsed": details["parsed"],
            "style": details["style"],
        })

    if not matches:
        return result

    result = dict(result)
    result["state"] = "UNCONFIRMED"
    result["authority"] = None
    details_text = json.dumps(matches, ensure_ascii=True, sort_keys=True)
    result["reason"] = (
        "raw Git blob scalar-boundary check found an ambiguous plain-scalar "
        "comment tail; field is UNCONFIRMED. raw/parsed evidence and line "
        f"number(s): {details_text}"
    )
    result["truncation_evidence"] = matches
    return result


def extract_candidates(
    manifest: Manifest,
    text: str,
    source_paths: tuple[tuple[str, ...], ...],
    source_prefix: str,
):
    found = []
    for path in source_paths:
        value = get_path(manifest.document, path)
        if value is None:
            continue
        found.append(candidate(
            source_prefix + "." + ".".join(path),
            manifest.blob, line_for_path(text, path), value,
        ))
    return found


def choose_scalar(
    candidates: list[dict[str, Any]],
    *,
    validator,
    missing_reason: str,
    invalid_reason: str,
    conflict_reason: str = "populated authoritative candidates disagree",
):
    if not candidates:
        return state_result("UNKNOWN", None, [], missing_reason)
    values = [item["value"] for item in candidates]
    if any(not validator(value) for value in values):
        return state_result("UNCONFIRMED", None, candidates, invalid_reason)
    canonical = {
        json.dumps(value, sort_keys=True, ensure_ascii=True) for value in values
    }
    if len(canonical) != 1:
        return state_result("UNCONFIRMED", None, candidates, conflict_reason)
    return state_result(
        "KNOWN", candidates[0]["path"], candidates,
        "all populated authoritative candidates agree and satisfy the field rule",
    )


def assess_identity(manifest: Manifest, text: str):
    work_item_id, declarations, reason = extract_identity(manifest.document)
    candidates = [
        candidate(
            f"manifest.{source}", manifest.blob,
            line_for_path(text, tuple(source.split(".")[-1:])), value,
        )
        for source, value in declarations
    ]
    if work_item_id is None:
        return state_result("UNCONFIRMED", None, candidates, reason)
    if work_item_id != manifest.directory_id:
        return state_result(
            "UNCONFIRMED", None, candidates,
            f"content identity {work_item_id} does not match directory {manifest.directory_id}",
        )
    return state_result("KNOWN", manifest.path, candidates, reason)


def assess_owner(manifest: Manifest, text: str):
    found: list[tuple[int, dict[str, Any]]] = []
    for priority, path in enumerate(OWNER_PATHS):
        value = get_path(manifest.document, path)
        if value is None:
            continue
        found.append((priority, candidate(
            "manifest." + ".".join(path), manifest.blob,
            line_for_path(text, path), value,
        )))
    if not found:
        return state_result(
            "UNKNOWN", None, [],
            "no accountable-owner declaration was found; attribution is not an owner alias",
        )
    candidates = [item for _, item in found]
    values = {
        json.dumps(item["value"], sort_keys=True, ensure_ascii=True)
        for item in candidates
    }
    if len(values) != 1 or any(
        not isinstance(item["value"], str) or not item["value"].strip()
        for item in candidates
    ):
        return state_result(
            "UNCONFIRMED", None, candidates,
            "accountable-owner declarations disagree or contain invalid values",
        )
    selected = min(found, key=lambda item: item[0])[1]
    return state_result(
        "KNOWN", selected["path"], candidates,
        "accountable-owner declarations agree; highest-precedence populated source selected",
    )


def assess_field(
    field: str,
    manifest: Manifest,
    text: str,
    all_blobs: dict[str, str],
    root: str,
    commit: str,
):
    doc = manifest.document

    if field == "work_item_id":
        return assess_identity(manifest, text)

    if field == "title":
        value = get_path(doc, ("title",))
        if value is None:
            return state_result("UNKNOWN", None, [], "top-level title is absent")
        item = candidate("manifest.title", manifest.blob, line_for_path(text, ("title",)), value)
        if not isinstance(value, str) or not value.strip():
            return state_result("UNCONFIRMED", None, [item], "title is not a non-empty YAML scalar")
        return state_result(
            "KNOWN", manifest.path, [item],
            "top-level YAML title scalar selected",
        )

    if field == "owner":
        return assess_owner(manifest, text)

    if field == "class":
        value = get_path(doc, ("class",))
        if value is None:
            return state_result("UNKNOWN", None, [], "top-level class is absent")
        item = candidate("manifest.class", manifest.blob, line_for_path(text, ("class",)), value)
        if (
            not isinstance(value, str) or not CLASS_RE.fullmatch(value)
            or value == "NOT_ASSIGNED"
            or re.search(r"(?:^|/)(?:R1|R2|R3)(?:$|[ /+])", value)
        ):
            return state_result(
                "UNCONFIRMED", None, [item],
                "class is outside the policy grammar, unassigned, provisional, or mixes risk into class",
            )
        return state_result("KNOWN", manifest.path, [item], "class matches policy grammar")

    if field == "risk":
        value = get_path(doc, ("risk",))
        if value is None:
            return state_result("UNKNOWN", None, [], "top-level risk is absent")
        item = candidate("manifest.risk", manifest.blob, line_for_path(text, ("risk",)), value)
        if not isinstance(value, str) or value not in RISK_VALUES:
            return state_result(
                "UNCONFIRMED", None, [item],
                "risk is not one of the policy's exact allowed values",
            )
        return state_result("KNOWN", manifest.path, [item], "risk matches exact allowed-value set")

    if field == "status":
        value = get_path(doc, ("status",))
        if value is None:
            return state_result("UNKNOWN", None, [], "top-level status is absent")
        item = candidate("manifest.status", manifest.blob, line_for_path(text, ("status",)), value)
        if not isinstance(value, str) or value not in STATUS_VALUES:
            return state_result(
                "UNCONFIRMED", None, [item],
                "status is not an exact member of the policy enum",
            )
        return state_result("KNOWN", manifest.path, [item], "status matches exact allowed-value set")

    if field == "prompt_id":
        return choose_scalar(
            extract_candidates(manifest, text, PROMPT_ID_PATHS, "manifest"),
            validator=lambda value: isinstance(value, str) and bool(PROMPT_ID_RE.fullmatch(value)),
            missing_reason="no registered prompt ID declaration was found",
            invalid_reason="registered prompt ID is not a valid non-empty identifier",
        )

    if field == "prompt_status":
        return choose_scalar(
            extract_candidates(manifest, text, PROMPT_STATUS_PATHS, "manifest"),
            validator=lambda value: isinstance(value, str) and value in PROMPT_STATUS_VALUES,
            missing_reason="no registered prompt status declaration was found",
            invalid_reason="registered prompt status is outside the exact allowed set",
        )

    if field == "prompt_sha256":
        found = extract_candidates(manifest, text, PROMPT_SHA_PATHS, "manifest")
        if not found:
            return state_result("UNKNOWN", None, [], "no registered prompt digest declaration was found")
        if any("executed_prompt_sha256" in item["source"] for item in found):
            raise AssessmentError(
                "executed prompt digest leaked into registered prompt_sha256 candidates: "
                f"{manifest.path}"
            )
        values = [item["value"] for item in found]
        if any(not isinstance(value, str) or not SHA256_RE.fullmatch(value) for value in values):
            return state_result(
                "UNCONFIRMED", None, found,
                "registered prompt digest is not a 64-hex SHA-256",
            )
        if len(set(value.lower() for value in values)) != 1:
            return state_result(
                "UNCONFIRMED", None, found,
                "registered prompt digest candidates disagree",
            )
        prompt_paths = extract_candidates(manifest, text, PROMPT_FILE_PATHS, "manifest")
        prompt_commits = extract_candidates(manifest, text, PROMPT_COMMIT_PATHS, "manifest")
        if len(prompt_paths) != 1 or len(prompt_commits) != 1:
            return state_result(
                "UNCONFIRMED", None, found + prompt_paths + prompt_commits,
                "a single explicit registered prompt path and prompt commit are required",
            )
        prompt_path = prompt_paths[0]["value"]
        prompt_commit = prompt_commits[0]["value"]
        if not isinstance(prompt_path, str) or not prompt_path:
            return state_result("UNCONFIRMED", None, found + prompt_paths, "registered prompt path is invalid")
        if not isinstance(prompt_commit, str) or not COMMIT_RE.fullmatch(prompt_commit):
            return state_result(
                "UNCONFIRMED", None, found + prompt_commits,
                "registered prompt commit must be a full 40-character commit SHA",
            )
        pure = PurePosixPath(prompt_path)
        if pure.is_absolute() or ".." in pure.parts or "\\" in prompt_path:
            return state_result(
                "UNCONFIRMED", None, found + prompt_paths,
                "registered prompt path is not a safe repository-relative path",
            )
        try:
            prompt_blob_oid = git(
                root, "rev-parse", "--verify", f"{prompt_commit}:{prompt_path}"
            ).stdout.decode("ascii").strip()
            if not re.fullmatch(r"[0-9a-f]{40}", prompt_blob_oid):
                raise AssessmentError(f"invalid prompt blob object ID: {prompt_blob_oid!r}")
            prompt_blob = read_blob(root, prompt_blob_oid, prompt_path)
        except AssessmentError:
            return state_result(
                "UNCONFIRMED", None, found + prompt_paths + prompt_commits,
                "registered prompt commit or blob is unreadable",
            )
        expected = values[0].lower()
        actual = hashlib.sha256(prompt_blob.data).hexdigest()
        found.append({
            "source": "registered_prompt_blob.sha256",
            "path": prompt_path, "line": None,
            "blob_sha256": prompt_blob.sha256, "value": actual,
        })
        if actual != expected:
            return state_result(
                "UNCONFIRMED", None, found,
                "registered prompt digest does not match the referenced Git blob bytes",
            )
        return state_result(
            "KNOWN", found[0]["path"], found,
            "registered prompt digest matches the exact referenced Git blob bytes",
        )

    if field in {"implementation", "review", "acceptance"}:
        return state_result(
            "UNKNOWN", None, [],
            "no independently authoritative registry-notes record was supplied in this source tree",
        )

    raise AssessmentError(f"unsupported registry field: {field}")


def validate_schema_presence(root: str, commit: str):
    result = git(root, "cat-file", "-e", f"{commit}:{SCHEMA_PATH}", check=False)
    if result.returncode != 0:
        return {
            "status": "NOT_PRESENT", "validation": "DEFERRED",
            "reason": "schema is a later-phase artifact and is absent from the selected source commit",
            "path": SCHEMA_PATH,
        }
    try:
        raw = git(root, "show", f"{commit}:{SCHEMA_PATH}").stdout
        schema = json.loads(raw.decode("utf-8", errors="strict"))
    except (UnicodeDecodeError, json.JSONDecodeError, AssessmentError) as exc:
        raise ConfigurationError(f"registry schema is unreadable or invalid JSON: {exc}") from exc
    if not isinstance(schema, dict) or schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        raise ConfigurationError("registry schema must declare JSON Schema Draft 2020-12")
    return {
        "status": "PRESENT", "validation": "STRUCTURE_CHECKED",
        "reason": "schema is present and declares JSON Schema Draft 2020-12",
        "path": SCHEMA_PATH,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--report", choices=("json",), required=True)
    parser.add_argument("--root", default=".", help="Git repository root (default: current directory)")
    parser.add_argument(
        "--cells-csv", default=None,
        help="Optional external evidence cross-check; never read unless explicitly supplied",
    )
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="strict")

    if not args.dry_run:
        print("CONFIGURATION ERROR: this implementation only supports --dry-run", file=sys.stderr)
        return 4
    if (
        not args.output or args.output.startswith("/") or "\\" in args.output
        or ".." in PurePosixPath(args.output).parts
    ):
        print("CONFIGURATION ERROR: --output must be a repository-relative path", file=sys.stderr)
        return 4

    try:
        commit, tree_oid = resolve_tree(args.root, args.source_tree)
        blobs = list_tree(args.root, tree_oid)
        schema_report = validate_schema_presence(args.root, commit)
        inventory = load_inventory(args.root, args.inventory)
        manifests, discovery_failures = discover_manifests(args.root, blobs)
        entries = validate_inventory(
            inventory, manifests, discovery_failures, args.source_tree, commit,
        )
        if discovery_failures:
            raise AssessmentError(
                "one or more manifests could not be read or have a resolvable identity: "
                + json.dumps(discovery_failures, ensure_ascii=True)
            )

        by_id: dict[str, Manifest] = {}
        for manifest in manifests:
            work_item_id, _, _ = extract_identity(manifest.document)
            if work_item_id is None:
                raise AssessmentError(f"unresolved identity: {manifest.path}")
            if work_item_id in by_id:
                raise AssessmentError(f"duplicate resolved manifest identity: {work_item_id}")
            by_id[work_item_id] = manifest
        # Inventory validation and discovery-failure checks above establish
        # the complete identity/path correspondence for this source tree.

        item_results = []
        state_counts: Counter[str] = Counter()
        prompt_sha_pass = 0
        prompt_sha_fail = 0
        affected_field_count = 0

        for work_item_id in sorted(entries):
            entry = entries[work_item_id]
            manifest = by_id.get(work_item_id)
            if manifest is None:
                raise AssessmentError(f"inventory item has no manifest: {work_item_id}")
            if entry["source_manifest"] != manifest.path:
                raise AssessmentError(
                    f"inventory source_manifest does not match resolved manifest for "
                    f"{work_item_id}: {entry['source_manifest']!r} != {manifest.path!r}"
                )
            try:
                text = raw_text(manifest.blob)
                truncations = scalar_truncations(manifest.blob.data, manifest.path)
            except UnicodeDecodeError as exc:
                raise AssessmentError(f"manifest is not UTF-8: {manifest.path}") from exc

            field_results = {}
            for field in FIELD_NAMES:
                try:
                    result = assess_field(
                        field, manifest, text, blobs, args.root, commit,
                    )
                    result = apply_truncation_policy(result, truncations)
                except (AssessmentError, UnicodeDecodeError) as exc:
                    result = state_result(
                        "UNCONFIRMED", None, [],
                        f"field assessment failed closed: {exc}",
                    )
                field_results[field] = result
                state_counts[result["state"]] += 1
                if result.get("truncation_evidence"):
                    affected_field_count += 1
                if field == "prompt_sha256":
                    if result["state"] == "KNOWN":
                        prompt_sha_pass += 1
                    elif result["state"] == "UNCONFIRMED":
                        prompt_sha_fail += 1

            item_results.append({
                "work_item_id": work_item_id,
                "source_manifest": manifest.path,
                "migration_state": entry["migration_state"],
                "registry_path": entry.get("registry_path"),
                "fields": field_results,
            })

        total_cells = len(item_results) * len(FIELD_NAMES)

        report = {
            "source_tree": commit,
            "source_tree_oid": tree_oid,
            "inventory_path": args.inventory,
            "inventory_source": "current_working_tree",
            "schema": schema_report,
            "summary": {
                "items": len(item_results),
                "fields_per_item": len(FIELD_NAMES),
                "field_cells": total_cells,
                "field_state_counts": dict(sorted(state_counts.items())),
                "truncation_affected_field_count": affected_field_count,
                "truncation_detection_semantics": (
                    "Count of assessed field cells downgraded to UNCONFIRMED because "
                    "their source YAML scalar is a plain scalar followed by an inline "
                    "whitespace-# tail. Detection uses raw Git blob bytes and YAML "
                    "node scalar style/boundaries. This is not a line count."
                ),
                "prompt_sha256_validation_passed": prompt_sha_pass,
                "prompt_sha256_validation_failed": prompt_sha_fail,
            },
            "items": item_results,
        }

        print(json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2))
        print(
            f"migration dry-run completed: items={len(item_results)} "
            f"field_cells={total_cells} "
            f"prompt_sha256_pass={prompt_sha_pass} "
            f"prompt_sha256_fail={prompt_sha_fail} "
            f"schema={schema_report['status']}/{schema_report['validation']}",
            file=sys.stderr,
        )
        return 0

    except ConfigurationError as exc:
        print(f"CONFIGURATION ERROR: {exc}", file=sys.stderr)
        return 4
    except (AssessmentError, subprocess.SubprocessError) as exc:
        print(f"FAIL-CLOSED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
