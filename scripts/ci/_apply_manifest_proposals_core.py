"""Core validation and provenance helpers for Stage-2 manifest proposal application."""

from __future__ import annotations

import copy
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required", file=sys.stderr)
    raise SystemExit(2)


class ProposalError(Exception):
    """A proposal failed validation; no writes should be committed."""


class RollbackError(ProposalError):
    """A write failed and one or more original files could not be restored."""


class InsertionUnavailable(ProposalError):
    """The splice cannot express this document shape; use the canonical renderer."""


# The only `implementation` children this writer may append as a new key.
# Everything else must arrive as a whole-document proposal.
INSERTABLE_POINTERS = frozenset({
    "/implementation/summary",
    "/implementation/files_changed",
    "/implementation/tests",
})


# The only top-level key this writer may insert as a new line, and the anchors
# it may insert before. The first anchor present in the document wins; a
# document with none of them appends after its last top-level key.
DATE_INSERT_ANCHORS = (
    "repository",
    "base_branch",
    "base_commit_sha",
    "tracking_issue",
    "scope",
    "evidence",
    "documentation",
    "session_evidence",
    "implementation",
)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_yaml_bytes(value: bytes, label: str) -> dict:
    try:
        parsed = yaml.safe_load(value.decode("utf-8"))
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ProposalError(f"{label}: invalid YAML: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ProposalError(f"{label}: YAML root must be a mapping")
    return parsed


def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProposalError(f"cannot read proposals JSON {path}: {exc}") from exc
    if not isinstance(value, dict) or not isinstance(value.get("manifests"), list):
        raise ProposalError("proposals JSON must contain a manifests array")
    return value


def load_schema(path: Path) -> dict:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ProposalError(f"cannot read schema {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ProposalError("schema root must be a mapping")
    return value


def safe_manifest_path(root: Path, relative: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ProposalError(f"unsafe manifest path: {relative!r}")

    root_resolved = root.resolve()
    path = root / candidate

    # Reject symlinks in every existing path component.
    current = root
    for part in candidate.parts:
        current = current / part
        if current.is_symlink():
            raise ProposalError(f"symlink path is not allowed: {relative}")

    resolved = path.resolve()
    if resolved != root_resolved and root_resolved not in resolved.parents:
        raise ProposalError(f"manifest escapes repository root: {relative}")

    if not path.is_file():
        raise ProposalError(f"manifest is not a regular file: {relative}")
    return path


def pointer_parts(pointer: str) -> list[str]:
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ProposalError(f"invalid JSON Pointer: {pointer!r}")
    return [
        part.replace("~1", "/").replace("~0", "~")
        for part in pointer[1:].split("/")
    ]


def get_pointer(document: Any, pointer: str) -> Any:
    current = document
    for part in pointer_parts(pointer):
        if isinstance(current, dict):
            current = current.get(part)
        elif isinstance(current, list) and part.isdigit():
            index = int(part)
            current = current[index] if index < len(current) else None
        else:
            return None
    return current


def remove_pointer(document: dict, pointer: str) -> None:
    parts = pointer_parts(pointer)
    if len(parts) == 1:
        document.pop(parts[0], None)
        return

    if len(parts) == 2 and parts[0] == "implementation":
        implementation = document.get("implementation")
        if isinstance(implementation, dict):
            implementation.pop(parts[1], None)
            if not implementation:
                document.pop("implementation", None)
        return

    raise ProposalError(f"unsupported semantic-exclusion pointer: {pointer}")


def semantic_projection(document: dict, pointers: set[str]) -> dict:
    result = copy.deepcopy(document)
    for pointer in sorted(pointers):
        remove_pointer(result, pointer)
    return result


def schema_enum(schema: dict, group: str, key: str) -> list:
    try:
        values = schema["fields"][group][key]
    except (KeyError, TypeError):
        raise ProposalError(
            f"schema is missing fields.{group}.{key}"
        )
    if not isinstance(values, list) or not values:
        raise ProposalError(
            f"schema fields.{group}.{key} must be a non-empty list"
        )
    return values


def validate_documentation_value(value: Any, root: Path, schema: dict) -> None:
    if not isinstance(value, list) or not value:
        raise ProposalError("documentation proposal must be a non-empty list")

    allowed = schema_enum(schema, "documentation", "relationship_enum")
    seen_paths: set[str] = set()

    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise ProposalError(f"documentation[{index}] must be a mapping")
        if set(item) != {"path", "relationship"}:
            raise ProposalError(
                f"documentation[{index}] must contain only path and relationship"
            )

        relative = item["path"]
        relationship = item["relationship"]
        if not isinstance(relative, str) or not relative:
            raise ProposalError(f"documentation[{index}].path must be non-empty")
        if relationship not in allowed:
            raise ProposalError(
                f"documentation[{index}].relationship {relationship!r} "
                f"is outside schema enum {allowed!r}"
            )

        candidate = Path(relative)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise ProposalError(f"unsafe documentation path: {relative!r}")
        if candidate.name.upper() == "INDEX.MD":
            raise ProposalError("INDEX.md is an index, not documentation evidence")

        current = root
        for part in candidate.parts:
            current = current / part
            if current.is_symlink():
                raise ProposalError(f"documentation path is a symlink: {relative}")

        resolved_root = root.resolve()
        resolved = (root / candidate).resolve()
        if resolved_root not in resolved.parents:
            raise ProposalError(f"documentation path escapes root: {relative}")
        if not resolved.is_file():
            raise ProposalError(
                f"documentation source does not exist as a file: {relative}"
            )
        if relative in seen_paths:
            raise ProposalError(f"duplicate documentation path: {relative}")
        seen_paths.add(relative)


def git_stdout(root: Path, arguments: list[str]) -> str:
    """Run one read-only Git query in `root`; fail closed on any error."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root)] + arguments,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        raise ProposalError(f"cannot run git: {exc}") from exc

    if result.returncode != 0:
        raise ProposalError(
            f"git {' '.join(arguments)} failed: {result.stderr.strip()}"
        )
    return result.stdout


def first_add_commit(root: Path, relative: str) -> str:
    """Return the single commit that added `relative` to the current history."""
    lines = [
        line
        for line in git_stdout(
            root,
            ["log", "--diff-filter=A", "--format=%H", "--", relative],
        ).splitlines()
        if line.strip()
    ]
    if len(lines) != 1:
        raise ProposalError(
            f"{relative}: expected exactly one first-add commit, "
            f"found {len(lines)}"
        )
    return lines[0].strip()


def validate_source(
    finding: dict,
    source: Any,
    value: Any,
    document: dict,
    root: Path,
) -> None:
    if not isinstance(source, dict):
        raise ProposalError("PROPOSED finding has no source mapping")

    rule = finding.get("rule")
    pointer = finding.get("pointer")
    source_type = source.get("type")

    if rule in {
        "top_level.documentation.required",
        "documentation.required",
    }:
        if pointer != "/documentation":
            raise ProposalError("documentation proposal has unexpected pointer")
        if source_type != "existing_work_item_markdown":
            raise ProposalError("documentation proposal has unsupported source type")
        if source.get("files") != value:
            raise ProposalError("documentation source.files differs from proposed value")
        return

    if rule == "top_level.date.required":
        if pointer != "/date":
            raise ProposalError("date proposal has unexpected pointer")
        if source_type != "git_first_add_commit":
            raise ProposalError("date proposal has unsupported source type")

        relative = finding.get("manifest")
        if source.get("path") != relative:
            raise ProposalError(
                "date source.path differs from the finding's manifest"
            )

        first_add = source.get("first_add_commit")
        if not isinstance(first_add, str) or not re.fullmatch(
            r"[0-9a-f]{40}", first_add
        ):
            raise ProposalError(
                "date source.first_add_commit must be a full 40-hex SHA"
            )

        actual_first_add = first_add_commit(root, relative)
        if actual_first_add != first_add:
            raise ProposalError(
                "date source.first_add_commit does not match the commit "
                "that added this manifest"
            )

        timestamp = source.get("committer_timestamp")
        actual_timestamp = git_stdout(
            root,
            ["show", "-s", "--format=%cI", first_add],
        ).strip()
        if not isinstance(timestamp, str) or actual_timestamp != timestamp:
            raise ProposalError(
                "date source.committer_timestamp does not match the commit"
            )

        try:
            utc_date = (
                datetime.datetime.fromisoformat(actual_timestamp)
                .astimezone(datetime.timezone.utc)
                .strftime("%Y-%m-%d")
            )
        except ValueError as exc:
            raise ProposalError(
                f"date committer timestamp is unparseable: {actual_timestamp!r}"
            ) from exc

        if source.get("utc_date") != utc_date:
            raise ProposalError(
                "date source.utc_date is not the UTC date of the committer "
                "timestamp"
            )

        if value != utc_date:
            raise ProposalError("date value is not the derived UTC date")
        return

    if rule == "implementation.required_key":
        parts = pointer_parts(pointer)
        if len(parts) != 2 or parts[0] != "implementation":
            raise ProposalError("implementation proposal has unexpected pointer")

        field = parts[1]
        if field not in {"summary", "files_changed", "tests"}:
            raise ProposalError(f"unsupported implementation field: {field}")

        if field == "summary":
            if (
                source_type != "existing_manifest_field"
                or source.get("path") != "scope.objective"
            ):
                raise ProposalError("summary must cite scope.objective")
            scope = document.get("scope")
            objective = scope.get("objective") if isinstance(scope, dict) else None
            if not isinstance(objective, str) or objective.strip() != value:
                raise ProposalError("summary does not match current scope.objective")
            return

        if field == "tests":
            scope = document.get("scope")
            scope_tests = scope.get("tests") if isinstance(scope, dict) else None
            implementation = document.get("implementation")
            impl_tests = (
                implementation.get("tests")
                if isinstance(implementation, dict)
                else None
            )

            if source_type == "existing_manifest_field" and source.get("path") == "scope.tests":
                if not isinstance(scope_tests, list) or scope_tests != value:
                    raise ProposalError("tests do not match current scope.tests")
                return
            if source_type == "existing_manifest_field" and source.get("path") == "implementation.tests":
                if not isinstance(impl_tests, list) or impl_tests != value:
                    raise ProposalError("tests do not match current implementation.tests")
                return
            raise ProposalError("tests proposal has unsupported source")

        if field == "files_changed":
            if source_type == "existing_manifest_field" and source.get("path") == "implementation.files_changed":
                implementation = document.get("implementation")
                current = (
                    implementation.get("files_changed")
                    if isinstance(implementation, dict)
                    else None
                )
                if current != value:
                    raise ProposalError(
                        "files_changed does not match current implementation.files_changed"
                    )
                return

            if source_type == "existing_manifest_scope":
                paths = source.get("paths")
                if paths != value or not isinstance(paths, list) or not paths:
                    raise ProposalError("files_changed scope source does not match value")

                scope = document.get("scope")
                if not isinstance(scope, dict):
                    raise ProposalError("files_changed scope source is missing")
                declared = []
                for key in ("files_to_create", "files_to_modify"):
                    items = scope.get(key)
                    if isinstance(items, list):
                        declared.extend(
                            item.strip()
                            for item in items
                            if isinstance(item, str) and item.strip()
                        )
                if paths != list(dict.fromkeys(declared)):
                    raise ProposalError(
                        "files_changed differs from explicit scope file declarations"
                    )
                for relative in paths:
                    candidate = Path(relative)
                    if candidate.is_absolute() or ".." in candidate.parts:
                        raise ProposalError(f"unsafe files_changed path: {relative!r}")
                return

            raise ProposalError("files_changed proposal has unsupported source")

    if rule == "implementation.status.enum":
        if pointer != "/implementation/status":
            raise ProposalError(
                "implementation status proposal has unexpected pointer"
            )

        if source_type != "existing_manifest_value":
            raise ProposalError(
                "implementation status proposal has unsupported source type"
            )

        if (
            source.get("pointer") != "/implementation/status"
            or source.get("value") != "MERGED"
        ):
            raise ProposalError(
                "implementation status source must record the original MERGED value"
            )

        implementation = document.get("implementation")
        current = (
            implementation.get("status")
            if isinstance(implementation, dict)
            else None
        )
        if current != "MERGED":
            raise ProposalError(
                "implementation status source no longer matches current MERGED value"
            )
        if value != "IMPLEMENTED":
            raise ProposalError(
                "MERGED implementation status may only be mapped to IMPLEMENTED"
            )
        return

    raise ProposalError(f"no Stage-2 source validator for rule {rule!r}")


def validate_operation(
    entry: dict,
    document: dict,
    root: Path,
    schema: dict,
) -> tuple[str, Any]:
    finding = entry.get("finding")
    operation = entry.get("operation")
    value = entry.get("proposed_value")

    if not isinstance(finding, dict) or not isinstance(operation, dict):
        raise ProposalError("PROPOSED finding must contain finding and operation")
    if value is None:
        raise ProposalError("PROPOSED finding has null proposed_value")
    if operation.get("value") != value:
        raise ProposalError("operation.value differs from proposed_value")

    rule = finding.get("rule")
    pointer = finding.get("pointer")

    if operation.get("type") == "insert_top_level_key":
        if (
            rule != "top_level.date.required"
            or pointer != "/date"
            or operation.get("key") != "date"
        ):
            raise ProposalError("unauthorized insert_top_level_key operation")

        if not isinstance(value, str):
            raise ProposalError("date proposal must be a string")

        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ProposalError("date must use YYYY-MM-DD format")

        try:
            datetime.date.fromisoformat(value)
        except ValueError as exc:
            raise ProposalError(
                f"date is not a real calendar date: {value!r}"
            ) from exc

        if operation.get("value") != value:
            raise ProposalError("operation.value differs from proposed date")

        validate_source(
            finding,
            entry.get("source"),
            value,
            document,
            root,
        )
        return pointer, value

    if operation.get("type") == "replace_top_level_key":
        if (
            rule not in {
                "top_level.documentation.required",
                "documentation.required",
            }
            or pointer != "/documentation"
            or operation.get("key") != "documentation"
        ):
            raise ProposalError("unauthorized replace_top_level_key operation")
        validate_documentation_value(value, root, schema)
        validate_source(finding, entry.get("source"), value, document, root)
        return pointer, value

    if operation.get("type") == "set_nested_key":
        parts = operation.get("path")

        # Narrow exception: the exact MERGED -> IMPLEMENTED status mapping.
        if (
            rule == "implementation.status.enum"
            and pointer == "/implementation/status"
            and parts == ["implementation", "status"]
        ):
            if value != "IMPLEMENTED" or operation.get("value") != "IMPLEMENTED":
                raise ProposalError("unauthorized set_nested_key operation")

            allowed = schema_enum(schema, "implementation", "status_enum")
            if "IMPLEMENTED" not in allowed:
                raise ProposalError(
                    "IMPLEMENTED is not allowed by implementation.status schema enum"
                )

            validate_source(
                finding,
                entry.get("source"),
                value,
                document,
                root,
            )
            return pointer, value

        # Existing allowlist for ordinary implementation.required_key proposals.
        if (
            rule != "implementation.required_key"
            or not isinstance(parts, list)
            or len(parts) != 2
            or parts[0] != "implementation"
            or parts[1] not in {"summary", "files_changed", "tests"}
            or pointer != f"/implementation/{parts[1]}"
        ):
            raise ProposalError("unauthorized set_nested_key operation")

        validate_source(finding, entry.get("source"), value, document, root)
        return pointer, value

    raise ProposalError(f"unsupported operation type: {operation.get('type')!r}")


__all__ = [
    "ProposalError",
    "RollbackError",
    "InsertionUnavailable",
    "INSERTABLE_POINTERS",
    "DATE_INSERT_ANCHORS",
    "sha256_bytes",
    "load_yaml_bytes",
    "load_json",
    "load_schema",
    "safe_manifest_path",
    "pointer_parts",
    "get_pointer",
    "remove_pointer",
    "semantic_projection",
    "schema_enum",
    "validate_documentation_value",
    "git_stdout",
    "first_add_commit",
    "validate_source",
    "validate_operation",
]
