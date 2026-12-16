"""Validate work-item registry records from an immutable Git tree.

Exit codes:
    0 PASS
    1 VIOLATION
    2 INCOMPLETE
    3 VIOLATION_AND_INCOMPLETE
    4 CONFIGURATION_ERROR
    5 NOT_APPLICABLE (diagnostic mode only)

Dependencies: Python 3.12/3.13 standard library, PyYAML, jsonschema.
The validator reads Git tree entries and blobs only. It never reads registry
YAML, manifests, or INDEX content from the working tree.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath
from typing import Any

if __package__:
    from ._check_work_item_registry_core import (
        SCHEMA_PATH,
        REGISTRY_PREFIX,
        MANIFEST_PREFIX,
        INVENTORY_PATH,
        WORK_ITEM_ID_RE,
        FIX_ID_RE,
        SHA256_RE,
        GIT_SHA_RE,
        EXIT_PASS,
        EXIT_VIOLATION,
        EXIT_INCOMPLETE,
        EXIT_BOTH,
        EXIT_CONFIG,
        EXIT_NA,
        CHECKS,
        SUMMARY_KEYS,
        ConfigurationError,
        GitReadError,
        StrictYAMLLoader,
        _construct_mapping,
        TreeBlob,
        Event,
        RunResult,
        GitTree,
        parse_yaml,
        json_pointer,
        actual_value_summary,
        emit,
        load_schema,
        registry_yaml_paths,
        expected_id_from_registry_path,
        record_id,
        schema_error_code,
        schema_error_events,
        scan_registry,
        check_path_identity,
        check_unique_ids,
        check_schema,
    )
else:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.insert(0, _SCRIPT_DIR)
    del _SCRIPT_DIR
    from _check_work_item_registry_core import (
        SCHEMA_PATH,
        REGISTRY_PREFIX,
        MANIFEST_PREFIX,
        INVENTORY_PATH,
        WORK_ITEM_ID_RE,
        FIX_ID_RE,
        SHA256_RE,
        GIT_SHA_RE,
        EXIT_PASS,
        EXIT_VIOLATION,
        EXIT_INCOMPLETE,
        EXIT_BOTH,
        EXIT_CONFIG,
        EXIT_NA,
        CHECKS,
        SUMMARY_KEYS,
        ConfigurationError,
        GitReadError,
        StrictYAMLLoader,
        _construct_mapping,
        TreeBlob,
        Event,
        RunResult,
        GitTree,
        parse_yaml,
        json_pointer,
        actual_value_summary,
        emit,
        load_schema,
        registry_yaml_paths,
        expected_id_from_registry_path,
        record_id,
        schema_error_code,
        schema_error_events,
        scan_registry,
        check_path_identity,
        check_unique_ids,
        check_schema,
    )


def get_nested(document: Any, *keys: str) -> Any:
    value = document
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def field_state_value(field: Any) -> tuple[str | None, Any]:
    if not isinstance(field, dict):
        return None, None
    return field.get("state"), field.get("value")


def prompt_pin_check(
    tree: GitTree,
    path: str,
    record: dict[str, Any],
    result: RunResult,
) -> None:
    prompt = record.get("prompt")
    if not isinstance(prompt, dict):
        return

    status = prompt.get("prompt_status")
    if status != "PINNED":
        return

    result.prompt_pins_checked += 1
    required_fields = (
        ("prompt_path", prompt.get("prompt_path")),
        ("prompt_sha256", prompt.get("prompt_sha256")),
        ("prompt_commit_sha", prompt.get("prompt_commit_sha")),
    )

    missing = [
        name
        for name, value in required_fields
        if field_state_value(value)[0] != "KNOWN"
    ]
    if missing:
        result.prompt_pins_failed += 1
        emit(
            result,
            "registry.prompt_pin",
            "VIOLATION",
            "PROMPT_PIN_REQUIRED_FIELD_NOT_KNOWN",
            path=path,
            work_item_id=record.get("work_item_id"),
            fields=missing,
        )
        return

    prompt_path = prompt["prompt_path"]["value"]
    expected_sha = prompt["prompt_sha256"]["value"]
    commit_sha = prompt["prompt_commit_sha"]["value"]

    if not isinstance(prompt_path, str) or not prompt_path:
        result.prompt_pins_failed += 1
        emit(
            result,
            "registry.prompt_pin",
            "VIOLATION",
            "PROMPT_PIN_PATH_INVALID",
            path=path,
            work_item_id=record.get("work_item_id"),
        )
        return

    pure_path = PurePosixPath(prompt_path)
    if (
        pure_path.is_absolute()
        or ".." in pure_path.parts
        or "\\" in prompt_path
        or prompt_path.startswith("/")
    ):
        result.prompt_pins_failed += 1
        emit(
            result,
            "registry.prompt_pin",
            "VIOLATION",
            "PROMPT_PIN_PATH_UNSAFE",
            path=path,
            work_item_id=record.get("work_item_id"),
            prompt_path=prompt_path,
        )
        return

    if not isinstance(expected_sha, str) or not SHA256_RE.fullmatch(expected_sha):
        result.prompt_pins_failed += 1
        emit(
            result,
            "registry.prompt_pin",
            "VIOLATION",
            "PROMPT_PIN_SHA256_INVALID",
            path=path,
            work_item_id=record.get("work_item_id"),
        )
        return

    if not isinstance(commit_sha, str) or not GIT_SHA_RE.fullmatch(commit_sha):
        result.prompt_pins_failed += 1
        emit(
            result,
            "registry.prompt_pin",
            "VIOLATION",
            "PROMPT_PIN_COMMIT_INVALID",
            path=path,
            work_item_id=record.get("work_item_id"),
        )
        return

    try:
        prompt_blob = tree.blob_at_commit(commit_sha, prompt_path)
    except GitReadError as exc:
        result.prompt_pins_failed += 1
        emit(
            result,
            "registry.prompt_pin",
            "INCOMPLETE",
            "PROMPT_PIN_BLOB_UNREADABLE",
            path=path,
            work_item_id=record.get("work_item_id"),
            prompt_path=prompt_path,
            detail=str(exc),
        )
        return

    actual_sha = hashlib.sha256(prompt_blob.data).hexdigest()
    if actual_sha.lower() != expected_sha.lower():
        result.prompt_pins_failed += 1
        emit(
            result,
            "registry.prompt_pin",
            "VIOLATION",
            "PROMPT_PIN_SHA256_MISMATCH",
            path=path,
            work_item_id=record.get("work_item_id"),
            prompt_path=prompt_path,
            expected_sha256=expected_sha,
            actual_sha256=actual_sha,
        )
        return

    prompt_bytes = prompt.get("prompt_bytes")
    if prompt_bytes is not None:
        state, declared_bytes = field_state_value(prompt_bytes)
        if state == "KNOWN" and declared_bytes != len(prompt_blob.data):
            result.prompt_pins_failed += 1
            emit(
                result,
                "registry.prompt_pin",
                "VIOLATION",
                "PROMPT_PIN_BYTES_MISMATCH",
                path=path,
                work_item_id=record.get("work_item_id"),
                expected_bytes=len(prompt_blob.data),
                declared_bytes=declared_bytes,
            )
            return

    emit(
        result,
        "registry.prompt_pin",
        "PASS",
        "PROMPT_PIN_VALID",
        path=path,
        work_item_id=record.get("work_item_id"),
        prompt_path=prompt_path,
        prompt_sha256=actual_sha,
    )


def manifest_identity(document: Any) -> str | None:
    if not isinstance(document, dict):
        return None

    candidates: list[Any] = []
    for key in ("work_item_id", "aid"):
        value = document.get(key)
        if value is not None:
            candidates.append(value)

    work_item = document.get("work_item")
    if isinstance(work_item, dict) and (
        work_item.get("identifier_status")
        == "coordinator_verified_unique_see_identifier_evidence"
    ):
        value = work_item.get("proposed_id")
        if value is not None:
            candidates.append(value)

    if not candidates:
        return None
    if any(
        not isinstance(value, str)
        or not (WORK_ITEM_ID_RE.fullmatch(value) or FIX_ID_RE.fullmatch(value))
        for value in candidates
    ):
        return None
    if len(set(candidates)) != 1:
        return None
    return candidates[0]


def load_inventory(tree: GitTree) -> dict[str, Any]:
    raw = tree.blob(INVENTORY_PATH).data
    inventory = parse_yaml(raw, INVENTORY_PATH)
    if not isinstance(inventory, dict):
        raise ValueError("inventory root is not an object")
    if inventory.get("inventory_version") != 1:
        raise ValueError("inventory_version must be 1")
    if inventory.get("source_prefix") != MANIFEST_PREFIX:
        raise ValueError("inventory source_prefix is invalid")
    if not isinstance(inventory.get("source_tree"), str):
        raise ValueError("inventory source_tree must be a string")
    if not isinstance(inventory.get("entries"), list):
        raise ValueError("inventory entries must be a list")
    return inventory


def check_inventory(
    tree: GitTree,
    records: dict[str, dict[str, Any]],
    result: RunResult,
) -> None:
    try:
        inventory = load_inventory(tree)
    except (GitReadError, ValueError) as exc:
        emit(
            result,
            "registry.inventory",
            "INCOMPLETE",
            "INVENTORY_UNAVAILABLE_OR_INVALID",
            path=INVENTORY_PATH,
            detail=str(exc),
        )
        return

    entries: dict[str, dict[str, Any]] = {}
    for entry in inventory["entries"]:
        if not isinstance(entry, dict):
            emit(
                result,
                "registry.inventory",
                "VIOLATION",
                "INVENTORY_ENTRY_NOT_OBJECT",
                actual=actual_value_summary(entry),
            )
            continue
        work_item_id = entry.get("work_item_id")
        if not isinstance(work_item_id, str):
            emit(
                result,
                "registry.inventory",
                "VIOLATION",
                "INVENTORY_WORK_ITEM_ID_INVALID",
                actual=actual_value_summary(work_item_id),
            )
            continue
        if work_item_id in entries:
            emit(
                result,
                "registry.inventory",
                "VIOLATION",
                "INVENTORY_DUPLICATE_WORK_ITEM_ID",
                work_item_id=work_item_id,
            )
            continue
        entries[work_item_id] = entry

    registry_ids = {
        record.get("work_item_id")
        for record in records.values()
        if isinstance(record.get("work_item_id"), str)
    }

    source_manifest_ids: dict[str, str] = {}
    manifest_paths = [
        path
        for path in tree.paths(MANIFEST_PREFIX)
        if path.endswith("/manifest.yaml")
        and len(path[len(MANIFEST_PREFIX):].split("/")) == 2
    ]

    for path in manifest_paths:
        try:
            document = parse_yaml(tree.blob(path).data, path)
        except (GitReadError, ValueError) as exc:
            emit(
                result,
                "registry.inventory",
                "INCOMPLETE",
                "INVENTORY_SOURCE_MANIFEST_UNREADABLE",
                path=path,
                detail=str(exc),
            )
            continue

        work_item_id = manifest_identity(document)
        if work_item_id is None:
            emit(
                result,
                "registry.inventory",
                "INCOMPLETE",
                "INVENTORY_SOURCE_ID_UNRESOLVED",
                path=path,
            )
            continue
        if work_item_id in source_manifest_ids:
            emit(
                result,
                "registry.inventory",
                "VIOLATION",
                "DUPLICATE_SOURCE_MANIFEST_ID",
                work_item_id=work_item_id,
                paths=sorted([source_manifest_ids[work_item_id], path]),
            )
            continue
        source_manifest_ids[work_item_id] = path

    for work_item_id, source_path in sorted(source_manifest_ids.items()):
        if work_item_id not in entries:
            emit(
                result,
                "registry.inventory",
                "VIOLATION",
                "INVENTORY_ENTRY_MISSING",
                work_item_id=work_item_id,
                source_manifest=source_path,
            )

    for work_item_id, entry in sorted(entries.items()):
        state = entry.get("migration_state")
        registry_path = entry.get("registry_path")
        source_path = entry.get("source_manifest")
        if work_item_id not in source_manifest_ids:
            if state != "EXCLUDED_BY_AUTHORITY":
                emit(
                    result,
                    "registry.inventory",
                    "VIOLATION",
                    "INVENTORY_SOURCE_MISSING",
                    work_item_id=work_item_id,
                    source_manifest=source_path,
                )
            continue

        if source_manifest_ids[work_item_id] != source_path:
            emit(
                result,
                "registry.inventory",
                "VIOLATION",
                "INVENTORY_SOURCE_PATH_MISMATCH",
                work_item_id=work_item_id,
                expected=source_manifest_ids[work_item_id],
                actual=source_path,
            )

        if state == "NOT_MIGRATED":
            if registry_path is not None or work_item_id in registry_ids:
                emit(
                    result,
                    "registry.inventory",
                    "VIOLATION",
                    "INVENTORY_REGISTRY_STATE_MISMATCH",
                    work_item_id=work_item_id,
                    registry_path=registry_path,
                )
        elif state in {"MIGRATED", "MIGRATED_WITH_UNCONFIRMED_FIELDS"}:
            if work_item_id not in registry_ids:
                emit(
                    result,
                    "registry.inventory",
                    "VIOLATION",
                    "MIGRATED_RECORD_MISSING",
                    work_item_id=work_item_id,
                )
        elif state == "EXCLUDED_BY_AUTHORITY":
            evidence = entry.get("exclusion")
            if not isinstance(evidence, dict) or not evidence.get("source_ref") or not evidence.get("reason"):
                emit(
                    result,
                    "registry.inventory",
                    "VIOLATION",
                    "EXCLUSION_UNAUTHORIZED",
                    work_item_id=work_item_id,
                )
        else:
            emit(
                result,
                "registry.inventory",
                "VIOLATION",
                "INVENTORY_MIGRATION_STATE_INVALID",
                work_item_id=work_item_id,
                migration_state=state,
            )

    if not any(event.check == "registry.inventory" for event in result.events):
        emit(
            result,
            "registry.inventory",
            "PASS",
            "INVENTORY_CONSISTENT",
            inventory_entries=len(entries),
            source_manifests=len(source_manifest_ids),
        )


def emit_index_projection_deferred(result: RunResult) -> None:
    emit(
        result,
        "registry.index_projection",
        "NOT_APPLICABLE",
        "INDEX_PROJECTION_DEFERRED_TO_PHASE_D",
        owner="scripts/ci/check_work_item_index.py",
    )


def run_checks(
    root: str,
    revision: str,
    *,
    mode: str = "required",
    strict_inventory: bool = False,
) -> RunResult:
    tree = GitTree(root, revision)
    result = RunResult(tree=tree.tree_oid)

    try:
        schema = load_schema(tree)
    except ConfigurationError as exc:
        emit(
            result,
            "registry.schema",
            "INCOMPLETE",
            "SCHEMA_UNAVAILABLE_OR_INVALID",
            detail=str(exc),
        )
        emit_index_projection_deferred(result)
        return result

    records = scan_registry(tree, result)

    if not records and result.registry_files == 0:
        emit(
            result,
            "registry.path_identity",
            "PASS",
            "REGISTRY_EMPTY",
            records=0,
        )
        emit(
            result,
            "registry.unique_ids",
            "PASS",
            "REGISTRY_EMPTY",
            unique_ids=0,
        )
        emit(
            result,
            "registry.schema",
            "PASS",
            "REGISTRY_EMPTY",
            validated=0,
        )
        emit(
            result,
            "registry.prompt_pin",
            "PASS",
            "NO_PROMPT_PINS",
            checked=0,
        )
        if strict_inventory:
            check_inventory(tree, records, result)
        else:
            emit(
                result,
                "registry.inventory",
                "NOT_APPLICABLE",
                "STRICT_INVENTORY_NOT_REQUESTED",
            )
        emit_index_projection_deferred(result)
        return result

    check_path_identity(records, result)
    check_unique_ids(records, result)
    check_schema(records, schema, result)

    for path, record in sorted(records.items()):
        prompt_pin_check(tree, path, record, result)

    if result.prompt_pins_checked == 0:
        emit(
            result,
            "registry.prompt_pin",
            "PASS",
            "NO_PROMPT_PINS",
            checked=0,
        )

    if strict_inventory:
        check_inventory(tree, records, result)
    else:
        emit(
            result,
            "registry.inventory",
            "NOT_APPLICABLE",
            "STRICT_INVENTORY_NOT_REQUESTED",
        )

    emit_index_projection_deferred(result)
    return result


def diagnostic_not_applicable(result: RunResult) -> bool:
    """Diagnostic mode returns 5 only when no registry record exists."""
    return result.registry_files == 0 and result.overall == "PASS"


def built_in_self_test() -> tuple[bool, list[dict[str, Any]]]:
    """Execute independent input cases and verify their expected outcomes."""
    cases: list[tuple[str, Any, str]] = [
        ("valid_object", {"work_item_id": "AID-2026-001"}, "object"),
        ("root_array", [], "not_object"),
        ("root_scalar", "x", "not_object"),
        ("duplicate_yaml_keys", b"work_item_id: AID-2026-001\nwork_item_id: AID-2026-002\n", "parse_error"),
        ("invalid_yaml", b"work_item_id: [\n", "parse_error"),
        ("invalid_id", {"work_item_id": "AID-26-1"}, "invalid_id"),
        ("missing_id", {"title": "x"}, "missing_id"),
    ]
    results = []
    passed = True

    for name, value, expected in cases:
        actual = "object"
        if isinstance(value, bytes):
            try:
                parsed = parse_yaml(value, f"<self-test:{name}>")
            except ValueError:
                actual = "parse_error"
            else:
                actual = "object" if isinstance(parsed, dict) else "not_object"
        elif not isinstance(value, dict):
            actual = "not_object"
        elif not isinstance(value.get("work_item_id"), str):
            actual = "missing_id"
        elif not WORK_ITEM_ID_RE.fullmatch(value["work_item_id"]):
            actual = "invalid_id"

        ok = actual == expected
        passed = passed and ok
        results.append(
            {
                "case": name,
                "expected": expected,
                "actual": actual,
                "passed": ok,
            }
        )

    return passed, results


def write_jsonl(result: RunResult, *, diagnostic: bool = False) -> None:
    for event in result.events:
        print(json.dumps(event.as_dict(), ensure_ascii=False, sort_keys=True))

    summary = result.summary()
    if diagnostic and diagnostic_not_applicable(result):
        summary["overall"] = "NOT_APPLICABLE"
        summary["exit_code"] = EXIT_NA
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", help="candidate commit or tree object")
    parser.add_argument("--root", default=".", help="Git repository root")
    parser.add_argument(
        "--mode",
        choices=("required", "diagnostic"),
        default="required",
    )
    parser.add_argument("--strict-inventory", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--diagnose-legacy", action="store_true")
    parser.add_argument("--jsonl", action="store_true")
    # Kept for CLI compatibility. INDEX projection is owned by Phase D.
    parser.add_argument("--index-check", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        passed, cases = built_in_self_test()
        for case in cases:
            print(json.dumps(case, sort_keys=True))
        print(
            json.dumps(
                {
                    "type": "self_test_summary",
                    "cases": len(cases),
                    "passed": sum(case["passed"] for case in cases),
                    "failed": sum(not case["passed"] for case in cases),
                    "exit_code": 0 if passed else 1,
                },
                sort_keys=True,
            )
        )
        return 0 if passed else 1

    if not args.tree:
        parser.error("--tree is required unless --self-test is used")

    try:
        result = run_checks(
            args.root,
            args.tree,
            mode=args.mode,
            strict_inventory=args.strict_inventory,
        )
    except ConfigurationError as exc:
        print(
            json.dumps(
                {
                    "type": "check",
                    "check": "registry.configuration",
                    "status": "INCOMPLETE",
                    "code": "CONFIGURATION_ERROR",
                    "detail": str(exc),
                    "tree": None,
                },
                sort_keys=True,
            )
        )
        print(f"CONFIGURATION ERROR: {exc}", file=sys.stderr)
        return EXIT_CONFIG
    except GitReadError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return EXIT_INCOMPLETE

    write_jsonl(result, diagnostic=args.mode == "diagnostic")

    if args.mode == "diagnostic" and diagnostic_not_applicable(result):
        return EXIT_NA
    return result.exit_code


__all__ = [
    "SCHEMA_PATH",
    "REGISTRY_PREFIX",
    "MANIFEST_PREFIX",
    "INVENTORY_PATH",
    "WORK_ITEM_ID_RE",
    "FIX_ID_RE",
    "SHA256_RE",
    "GIT_SHA_RE",
    "EXIT_PASS",
    "EXIT_VIOLATION",
    "EXIT_INCOMPLETE",
    "EXIT_BOTH",
    "EXIT_CONFIG",
    "EXIT_NA",
    "CHECKS",
    "SUMMARY_KEYS",
    "ConfigurationError",
    "GitReadError",
    "StrictYAMLLoader",
    "_construct_mapping",
    "TreeBlob",
    "Event",
    "RunResult",
    "GitTree",
    "parse_yaml",
    "json_pointer",
    "actual_value_summary",
    "emit",
    "load_schema",
    "registry_yaml_paths",
    "expected_id_from_registry_path",
    "record_id",
    "schema_error_code",
    "schema_error_events",
    "scan_registry",
    "check_path_identity",
    "check_unique_ids",
    "check_schema",
    "get_nested",
    "field_state_value",
    "prompt_pin_check",
    "manifest_identity",
    "load_inventory",
    "check_inventory",
    "emit_index_projection_deferred",
    "run_checks",
    "diagnostic_not_applicable",
    "built_in_self_test",
    "write_jsonl",
    "build_parser",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())
