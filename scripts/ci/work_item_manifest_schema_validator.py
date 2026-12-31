#!/usr/bin/env python3
"""Schema-driven Work Item manifest validation and batch reporting."""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
from typing import Any

import yaml

try:
    from scripts.ci.work_item_manifest_schema_core import (
        AC4,
        Finding,
        GitCommandError,
        GitOutputDecodeError,
        LegacyConfigurationError,
        OTHER_SCHEMA,
        ROOT,
        SCHEMA_FIELD_KEYS,
        SCHEMA_PATH,
        SCHEMA_ROOT_KEYS,
        SchemaConfigurationError,
        _is_retired_derust_doc_path,
        _parse_yaml,
        discover_manifest_paths,
        git_show,
        git_tree_paths,
        validate_text_findings,
    )
except ImportError:
    import sys as _sys
    from pathlib import Path as _Path
    _ci_dir = str(_Path(__file__).resolve().parent)
    if _ci_dir not in _sys.path:
        _sys.path.insert(0, _ci_dir)
    from work_item_manifest_schema_core import (
        AC4,
        Finding,
        GitCommandError,
        GitOutputDecodeError,
        LegacyConfigurationError,
        OTHER_SCHEMA,
        ROOT,
        SCHEMA_FIELD_KEYS,
        SCHEMA_PATH,
        SCHEMA_ROOT_KEYS,
        SchemaConfigurationError,
        _is_retired_derust_doc_path,
        _parse_yaml,
        discover_manifest_paths,
        git_show,
        git_tree_paths,
        validate_text_findings,
    )

# ---------------------------------------------------------------------------
# Schema-driven validation.
# ---------------------------------------------------------------------------

def _schema_error(message: str) -> SchemaConfigurationError:
    return SchemaConfigurationError(message)


def _require_mapping(value: Any, label: str) -> dict:
    if not isinstance(value, dict):
        raise _schema_error(f"{label} must be a mapping")
    return value


def _require_string_list(
    value: Any, label: str, *, nonempty: bool = True,
) -> list[str]:
    if not isinstance(value, list):
        raise _schema_error(f"{label} must be a sequence")
    if nonempty and not value:
        raise _schema_error(f"{label} must not be empty")
    if any(not isinstance(item, str) or not item for item in value):
        raise _schema_error(f"{label} must contain non-empty strings")
    if len(value) != len(set(value)):
        raise _schema_error(f"{label} contains duplicate values")
    return value


def validate_schema_definition(schema: Any) -> dict:
    root = _require_mapping(schema, "schema root")
    unknown_root = set(root) - SCHEMA_ROOT_KEYS
    missing_root = SCHEMA_ROOT_KEYS - set(root)
    if unknown_root:
        raise _schema_error(
            f"unsupported schema root keyword(s): {sorted(unknown_root)}"
        )
    if missing_root:
        raise _schema_error(
            f"missing schema root keyword(s): {sorted(missing_root)}"
        )
    if not isinstance(root["schema_version"], (str, int)):
        raise _schema_error("schema_version must be a string or integer")

    _require_string_list(root["required_top_level_keys"], "required_top_level_keys")
    fields = _require_mapping(root["fields"], "fields")
    unknown_fields = set(fields) - set(SCHEMA_FIELD_KEYS)
    if unknown_fields:
        raise _schema_error(
            f"unsupported schema field(s): {sorted(unknown_fields)}"
        )

    for field_name, allowed_keys in SCHEMA_FIELD_KEYS.items():
        if field_name not in fields:
            raise _schema_error(f"missing schema field definition: {field_name}")
        definition = _require_mapping(fields[field_name], f"fields.{field_name}")
        unknown = set(definition) - allowed_keys
        if unknown:
            raise _schema_error(
                f"unsupported schema keyword(s) in fields.{field_name}: "
                f"{sorted(unknown)}"
            )

    docs = fields["documentation"]
    if docs.get("kind") != "sequence":
        raise _schema_error("fields.documentation.kind must be 'sequence'")
    if not isinstance(docs.get("required"), bool):
        raise _schema_error("fields.documentation.required must be boolean")
    if not isinstance(docs.get("min_items"), int) or docs["min_items"] < 0:
        raise _schema_error("fields.documentation.min_items must be >= 0")
    _require_string_list(
        docs.get("item_required_keys"), "fields.documentation.item_required_keys",
    )
    if docs.get("path_kind") != "repository-relative-path":
        raise _schema_error("unsupported fields.documentation.path_kind")
    if not isinstance(docs.get("path_must_exist_in_git_tree"), bool):
        raise _schema_error(
            "fields.documentation.path_must_exist_in_git_tree must be boolean"
        )
    _require_string_list(docs.get("relationship_enum"), "fields.documentation.relationship_enum")

    session = fields["session_evidence"]
    if session.get("kind") != "sequence":
        raise _schema_error("fields.session_evidence.kind must be 'sequence'")
    if not isinstance(session.get("required"), bool):
        raise _schema_error("fields.session_evidence.required must be boolean")
    _require_string_list(
        session.get("item_required_keys"), "fields.session_evidence.item_required_keys",
    )
    pattern = session.get("session_evidence_ref_pattern")
    if not isinstance(pattern, str) or not pattern:
        raise _schema_error(
            "fields.session_evidence.session_evidence_ref_pattern must be non-empty"
        )
    _require_string_list(
        session.get("session_evidence_ref_exact_allowlist"),
        "fields.session_evidence.session_evidence_ref_exact_allowlist",
        nonempty=False,
    )

    implementation = fields["implementation"]
    if implementation.get("kind") != "mapping":
        raise _schema_error("fields.implementation.kind must be 'mapping'")
    if not isinstance(implementation.get("required"), bool):
        raise _schema_error("fields.implementation.required must be boolean")
    _require_string_list(
        implementation.get("required_keys"), "fields.implementation.required_keys",
    )
    _require_string_list(
        implementation.get("status_enum"), "fields.implementation.status_enum",
    )
    for key in ("files_changed_kind", "tests_kind"):
        if implementation.get(key) != "sequence":
            raise _schema_error(f"fields.implementation.{key} must be 'sequence'")
    return root


def load_manifest_schema(root: Path, tree: str) -> dict:
    try:
        content = git_show(root, tree, SCHEMA_PATH)
    except (GitCommandError, GitOutputDecodeError) as exc:
        raise _schema_error(f"cannot read {SCHEMA_PATH}: {exc}") from exc
    try:
        schema = _parse_yaml(content, SCHEMA_PATH)
    except ValueError as exc:
        raise _schema_error(f"cannot parse {SCHEMA_PATH}: {exc}") from exc
    return validate_schema_definition(schema)


def _pointer(*parts: Any) -> str:
    escaped = [
        str(part).replace("~", "~0").replace("/", "~1")
        for part in parts
    ]
    return "/" + "/".join(escaped)


def _finding(
    manifest_path: str,
    rule_id: str,
    category: str,
    pointer: str,
    message: str,
) -> dict[str, str]:
    return {
        "manifest_path": manifest_path,
        "rule_id": rule_id,
        "category": category,
        "pointer": pointer,
        "message": message,
    }


def finding_identity(finding: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(finding["manifest_path"]),
        str(finding["rule_id"]),
        str(finding["pointer"]),
    )


def finding_id(identity: tuple[str, str, str]) -> str:
    encoded = json.dumps(
        list(identity), ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_against_schema(
    data: Any,
    manifest_path: str,
    schema: dict,
    tree_paths: set[str],
    root: Path | None = None,
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []

    def add(rule_id: str, category: str, pointer: str, message: str) -> None:
        findings.append(_finding(manifest_path, rule_id, category, pointer, message))

    if not isinstance(data, dict):
        add("manifest.root.mapping", "OTHER_SCHEMA", "", "document root must be a mapping")
        return findings

    for key in schema["required_top_level_keys"]:
        if key not in data:
            add(
                f"top_level.{key}.required", "OTHER_SCHEMA", _pointer(key),
                f"missing required top-level key: {key}",
            )

    fields = schema["fields"]
    docs_rule = fields["documentation"]
    docs_present = "documentation" in data
    if docs_rule["required"] and not docs_present:
        add("documentation.required", "AC4", "/documentation", "documentation is required")
    elif docs_present:
        docs = data["documentation"]
        if not isinstance(docs, list):
            add(
                "documentation.kind.sequence", "AC4", "/documentation",
                "documentation must be a sequence",
            )
        else:
            minimum = docs_rule["min_items"]
            if len(docs) < minimum:
                add(
                    "documentation.min_items", "AC4", "/documentation",
                    f"documentation must contain at least {minimum} reference(s)",
                )
            required_keys = docs_rule["item_required_keys"]
            relationships = set(docs_rule["relationship_enum"])
            for index, item in enumerate(docs):
                base = _pointer("documentation", index)
                if not isinstance(item, dict):
                    add(
                        "documentation.item.mapping", "AC4", base,
                        f"documentation[{index}] must be a mapping",
                    )
                    continue
                for key in required_keys:
                    if key not in item:
                        add(
                            "documentation.item.required_key", "AC4",
                            _pointer("documentation", index, key),
                            f"documentation[{index}] missing {key}",
                        )
                if item.get("relationship") not in relationships:
                    add(
                        "documentation.relationship.enum", "AC4",
                        _pointer("documentation", index, "relationship"),
                        "documentation relationship must be one of "
                        f"{sorted(relationships)}",
                    )
                if "path" in item:
                    ref = item.get("path")
                    if not isinstance(ref, str) or not ref:
                        add(
                            "documentation.path.nonempty", "AC4",
                            _pointer("documentation", index, "path"),
                            "documentation path must be a non-empty string",
                        )
                    else:
                        parsed = PurePosixPath(ref)
                        if (
                            parsed.is_absolute() or ".." in parsed.parts
                            or "\\" in ref or ref.startswith("/")
                        ):
                            add(
                                "documentation.path.repository_relative", "AC4",
                                _pointer("documentation", index, "path"),
                                f"documentation path is not repository-relative: {ref}",
                            )
                        elif (
                            docs_rule["path_must_exist_in_git_tree"]
                            and ref not in tree_paths
                            and not _is_retired_derust_doc_path(ref, data, tree_paths, root=root)
                        ):
                            add(
                                "documentation.path.exists_in_git_tree", "AC4",
                                _pointer("documentation", index, "path"),
                                f"documentation path not in git tree: {ref}",
                            )

    session_rule = fields["session_evidence"]
    session_present = "session_evidence" in data
    if session_rule["required"] and not session_present:
        add(
            "session_evidence.required", "OTHER_SCHEMA", "/session_evidence",
            "session_evidence is required",
        )
    elif session_present:
        records = data["session_evidence"]
        if not isinstance(records, list) or not records:
            add(
                "session_evidence.kind.nonempty_sequence", "OTHER_SCHEMA",
                "/session_evidence",
                "session_evidence must be a non-empty sequence",
            )
        else:
            required_keys = session_rule["item_required_keys"]
            pattern = session_rule["session_evidence_ref_pattern"]
            allowlist = set(session_rule["session_evidence_ref_exact_allowlist"])
            for index, item in enumerate(records):
                base = _pointer("session_evidence", index)
                if not isinstance(item, dict):
                    add(
                        "session_evidence.item.mapping", "OTHER_SCHEMA", base,
                        f"session_evidence[{index}] must be a mapping",
                    )
                    continue
                for key in required_keys:
                    if key not in item:
                        add(
                            "session_evidence.item.required_key", "OTHER_SCHEMA",
                            _pointer("session_evidence", index, key),
                            f"session_evidence[{index}] missing {key}",
                        )
                ref = item.get("session_evidence_ref")
                if isinstance(ref, str):
                    basename = PurePosixPath(ref).name
                    if (
                        basename not in allowlist
                        and not fnmatch.fnmatchcase(basename, pattern)
                    ):
                        add(
                            "session_evidence.ref.pattern", "OTHER_SCHEMA",
                            _pointer("session_evidence", index, "session_evidence_ref"),
                            "session_evidence_ref must match "
                            f"{pattern!r} or the exact allowlist",
                        )

    implementation_rule = fields["implementation"]
    implementation_present = "implementation" in data
    if implementation_rule["required"] and not implementation_present:
        add(
            "implementation.required", "OTHER_SCHEMA", "/implementation",
            "implementation is required",
        )
    elif implementation_present:
        implementation = data["implementation"]
        if not isinstance(implementation, dict):
            add(
                "implementation.kind.mapping", "OTHER_SCHEMA", "/implementation",
                "implementation must be a mapping",
            )
        else:
            for key in implementation_rule["required_keys"]:
                if key not in implementation:
                    add(
                        "implementation.required_key", "OTHER_SCHEMA",
                        _pointer("implementation", key),
                        f"implementation missing {key}",
                    )
            if (
                "status" in implementation
                and implementation.get("status")
                not in set(implementation_rule["status_enum"])
            ):
                add(
                    "implementation.status.enum", "OTHER_SCHEMA",
                    "/implementation/status",
                    "implementation.status must be one of "
                    f"{sorted(implementation_rule['status_enum'])}",
                )
            for key, expected_kind in (
                ("files_changed", implementation_rule["files_changed_kind"]),
                ("tests", implementation_rule["tests_kind"]),
            ):
                if key in implementation:
                    if expected_kind == "sequence" and not isinstance(implementation[key], list):
                        add(
                            f"implementation.{key}.kind.sequence", "OTHER_SCHEMA",
                            _pointer("implementation", key),
                            f"implementation.{key} must be a sequence",
                        )
    return findings


def collect_findings(
    root: Path,
    tree: str,
    manifest_paths: list[str],
    schema: dict,
    tree_paths: set[str],
) -> dict[tuple[str, str, str], dict[str, str]]:
    """The single finding collector used by generation and ledger validation."""
    collected: dict[tuple[str, str, str], dict[str, str]] = {}
    for rel in manifest_paths:
        content = git_show(root, tree, rel)
        try:
            data = _parse_yaml(content, rel)
        except ValueError as exc:
            raise LegacyConfigurationError(
                f"cannot parse manifest {rel} in tree {tree}: {exc}"
            ) from exc
        for finding in validate_against_schema(data, rel, schema, tree_paths, root=root):
            identity = finding_identity(finding)
            if identity in collected:
                raise LegacyConfigurationError(
                    f"finding collector produced duplicate identity: {identity}"
                )
            collected[identity] = finding
    return collected


def _json_report(
    tree: str,
    discovered_paths: list[str],
    manifest_results: list[dict],
    schema_source: str,
) -> dict:
    all_findings = [
        finding for result in manifest_results
        for finding in result.get("findings", [])
    ]
    ac4_findings = [f for f in all_findings if f["category"] == "AC4"]
    other_findings = [f for f in all_findings if f["category"] == "OTHER_SCHEMA"]
    parse_errors = sum(1 for r in manifest_results if r["status"] == "PARSE_ERROR")
    decode_errors = sum(1 for r in manifest_results if r["status"] == "DECODE_ERROR")
    read_errors = sum(1 for r in manifest_results if r["status"] == "READ_ERROR")
    incomplete = sum(
        1 for r in manifest_results
        if r["status"] in {"PARSE_ERROR", "DECODE_ERROR", "READ_ERROR"}
    )
    validated = sum(1 for r in manifest_results if r["status"] in {"PASS", "VIOLATION"})
    return {
        "tree": tree,
        "schema_source": schema_source,
        "population": "ALL_DISCOVERED_MANIFESTS",
        "discovered": len(discovered_paths),
        "validated": validated,
        "incomplete": incomplete,
        "parse_errors": parse_errors,
        "decode_errors": decode_errors,
        "read_errors": read_errors,
        "ac4_violations": len(ac4_findings),
        "ac4_manifests": len({f["manifest_path"] for f in ac4_findings}),
        "other_schema_violations": len(other_findings),
        "other_schema_manifests": len({f["manifest_path"] for f in other_findings}),
        "schema_checker_divergences": 0,
        "manifests": manifest_results,
    }


def run_all_manifests(args: argparse.Namespace) -> int:
    try:
        tree_paths = git_tree_paths(args.root, args.tree)
        manifest_paths = discover_manifest_paths(tree_paths)
        if not manifest_paths:
            raise GitCommandError(
                ["git", "ls-tree", "-r", args.tree], 1,
                "no Work Item manifests found in selected Git tree",
            )
        schema = load_manifest_schema(args.root, args.tree)
    except SchemaConfigurationError as exc:
        print(f"ERROR: schema configuration invalid: {exc}", file=sys.stderr)
        return 2
    except GitOutputDecodeError as exc:
        print(
            "ERROR: git output decode failed: "
            f"stream={exc.stream} encoding=utf-8 offset={exc.error.start}",
            file=sys.stderr,
        )
        return 2
    except GitCommandError as exc:
        print(f"ERROR: cannot read selected Git tree: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"ERROR: cannot access Git repository: {exc}", file=sys.stderr)
        return 2

    results: list[dict] = []
    for rel in manifest_paths:
        try:
            content = git_show(args.root, args.tree, rel)
        except GitOutputDecodeError as exc:
            results.append({
                "path": rel, "status": "DECODE_ERROR", "findings": [],
                "error": (
                    "git output decode failed: stream=stdout "
                    f"encoding=utf-8 offset={exc.error.start}"
                ),
            })
            continue
        except (GitCommandError, OSError) as exc:
            results.append({
                "path": rel, "status": "READ_ERROR", "findings": [],
                "error": str(exc),
            })
            continue
        try:
            data = _parse_yaml(content, rel)
        except ValueError as exc:
            results.append({
                "path": rel, "status": "PARSE_ERROR", "findings": [],
                "error": str(exc),
            })
            continue
        findings = validate_against_schema(data, rel, schema, tree_paths, root=args.root)
        results.append({
            "path": rel, "status": "VIOLATION" if findings else "PASS",
            "findings": findings,
        })

    report = _json_report(args.tree, manifest_paths, results, SCHEMA_PATH)
    if args.report:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    else:
        for key in (
            "tree", "schema_source", "population", "discovered", "validated",
            "incomplete", "ac4_violations", "other_schema_violations",
        ):
            print(f"{key}={report[key]}")
        for result in results:
            if result["status"] == "PASS":
                continue
            print(f"{result['status']}: {result['path']}", file=sys.stderr)
            if "error" in result:
                print(f"  {result['error']}", file=sys.stderr)
            for finding in result["findings"]:
                print(
                    f"  {finding['rule_id']} {finding['pointer']}: "
                    f"{finding['message']}",
                    file=sys.stderr,
                )

    if report["incomplete"]:
        print(
            "ERROR: full-tree validation incomplete: "
            f"incomplete={report['incomplete']} "
            f"parse_errors={report['parse_errors']} "
            f"decode_errors={report['decode_errors']} "
            f"read_errors={report['read_errors']}",
            file=sys.stderr,
        )
        return 3 if (
            report["ac4_violations"] or report["other_schema_violations"]
        ) else 2

    has_violations = bool(report["ac4_violations"] or report["other_schema_violations"])
    if args.strict and has_violations:
        print(
            "ERROR: strict schema validation found violations: "
            f"ac4={report['ac4_violations']} "
            f"other={report['other_schema_violations']}",
            file=sys.stderr,
        )
        return 1
    if has_violations:
        print(
            "INFO: diagnostic mode completed with findings; "
            "use --strict to make findings fail the command.",
            file=sys.stderr,
        )
    return 0
