#!/usr/bin/env python3
"""Stage-2, guarded application of source-backed manifest proposals."""

from __future__ import annotations

import argparse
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


def apply_value(document: dict, pointer: str, value: Any) -> None:
    parts = pointer_parts(pointer)
    if len(parts) == 1:
        document[parts[0]] = copy.deepcopy(value)
        return

    if len(parts) == 2 and parts[0] == "implementation":
        implementation = document.get("implementation")
        if not isinstance(implementation, dict):
            implementation = {}
            document["implementation"] = implementation
        implementation[parts[1]] = copy.deepcopy(value)
        return

    raise ProposalError(f"unsupported write pointer: {pointer}")


def render_yaml(document: dict) -> bytes:
    text = yaml.safe_dump(
        document,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
        width=100,
    )
    return text.encode("utf-8")


def unique_mapping_child(mapping: Any, key: str) -> yaml.Node:
    """Return the value node for the single string key `key` in `mapping`."""
    if not isinstance(mapping, yaml.MappingNode):
        raise ProposalError(f"{key!r} parent is not a mapping")

    matches = []
    for key_node, value_node in mapping.value:
        if (
            isinstance(key_node, yaml.ScalarNode)
            and key_node.tag == "tag:yaml.org,2002:str"
            and key_node.value == key
        ):
            matches.append(value_node)

    if len(matches) != 1:
        raise ProposalError(
            f"expected exactly one YAML key {key!r}, found {len(matches)}"
        )

    return matches[0]


def patch_yaml_scalar_line(
    original_bytes: bytes,
    pointer: str,
    expected_current: str,
    replacement: str,
) -> bytes:
    """Replace one authorized YAML scalar while preserving all other bytes."""
    if pointer != "/implementation/status":
        raise ProposalError(
            f"line patch does not support pointer {pointer!r}"
        )

    if expected_current != "MERGED" or replacement != "IMPLEMENTED":
        raise ProposalError("unauthorized implementation status line patch")

    try:
        source = original_bytes.decode("utf-8")
        root = yaml.compose(source, Loader=yaml.SafeLoader)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ProposalError(f"cannot locate YAML scalar: {exc}") from exc

    if not isinstance(root, yaml.MappingNode):
        raise ProposalError("YAML root must be a mapping")

    implementation_node = unique_mapping_child(root, "implementation")
    status_node = unique_mapping_child(implementation_node, "status")

    if not isinstance(status_node, yaml.ScalarNode):
        raise ProposalError("implementation.status must be a scalar")

    if status_node.tag != "tag:yaml.org,2002:str":
        raise ProposalError("implementation.status must be a string scalar")

    if status_node.value != expected_current:
        raise ProposalError(
            f"implementation.status changed: expected {expected_current!r}, "
            f"found {status_node.value!r}"
        )

    start = status_node.start_mark.index
    end = status_node.end_mark.index
    token = source[start:end]

    if "\n" in token or "\r" in token:
        raise ProposalError("multiline status scalar is not supported")

    # Preserve the original quoting style. Only the scalar content changes.
    if len(token) >= 2 and token[0] == token[-1] and token[0] in {"'", '"'}:
        replacement_token = token[0] + replacement + token[-1]
    else:
        replacement_token = replacement

    line_start = source.rfind("\n", 0, start) + 1
    line_end = source.find("\n", end)
    if line_end < 0:
        line_end = len(source)

    prefix = source[line_start:start]
    suffix = source[end:line_end]

    # This rejects aliases, anchors, flow mappings, and nonstandard
    # locations because the scalar must directly follow "status:".
    if not re.fullmatch(r"[ \t]*status[ \t]*:[ \t]*", prefix):
        raise ProposalError(
            "status scalar is not a uniquely patchable mapping-line value"
        )

    if not re.fullmatch(r"[ \t]*(?:\#.*)?\r?", suffix):
        raise ProposalError(
            "unexpected text after implementation.status scalar"
        )

    byte_start = len(source[:start].encode("utf-8"))
    byte_end = len(source[:end].encode("utf-8"))

    return (
        original_bytes[:byte_start]
        + replacement_token.encode("utf-8")
        + original_bytes[byte_end:]
    )


class IndentedDumper(yaml.SafeDumper):
    """Emit block sequences indented under their key instead of indentless."""

    def increase_indent(self, flow: bool = False, indentless: bool = False) -> Any:
        return super().increase_indent(flow, False)


def render_implementation_key(key: str, value: Any, indent: int) -> bytes:
    """Render one `implementation` child as an indented YAML block."""
    text = yaml.dump(
        {key: value},
        Dumper=IndentedDumper,
        default_flow_style=False,
        allow_unicode=True,
        sort_keys=False,
        width=4096,
    )
    pad = " " * indent
    return "".join(
        pad + line if line.strip() else line
        for line in text.splitlines(keepends=True)
    ).encode("utf-8")


def insert_implementation_key(
    original_bytes: bytes,
    pointer: str,
    value: Any,
) -> bytes:
    """Append one missing `implementation` child, preserving every other byte.

    The child is inserted after the last existing child of the block mapping,
    so comments, ordering, quoting and line endings above it are untouched.
    Flow mappings, aliases and an empty or duplicate `implementation` block
    are rejected rather than rewritten.
    """
    if pointer not in INSERTABLE_POINTERS:
        raise ProposalError(
            f"line insert does not support pointer {pointer!r}"
        )

    key = pointer.rsplit("/", 1)[-1]

    try:
        source = original_bytes.decode("utf-8")
        root = yaml.compose(source, Loader=yaml.SafeLoader)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ProposalError(f"cannot locate YAML mapping: {exc}") from exc

    if not isinstance(root, yaml.MappingNode):
        raise ProposalError("YAML root must be a mapping")

    implementation = None
    for key_node, value_node in root.value:
        if (
            isinstance(key_node, yaml.ScalarNode)
            and key_node.tag == "tag:yaml.org,2002:str"
            and key_node.value == "implementation"
        ):
            if implementation is not None:
                raise ProposalError(
                    "expected exactly one YAML key 'implementation', found 2"
                )
            implementation = value_node

    if implementation is None:
        raise InsertionUnavailable("manifest has no implementation block")

    if not isinstance(implementation, yaml.MappingNode):
        raise InsertionUnavailable("implementation is not a mapping")

    if implementation.flow_style:
        raise InsertionUnavailable("implementation is a flow mapping")

    if not implementation.value:
        raise InsertionUnavailable("implementation has no anchor child")

    for key_node, _ in implementation.value:
        if (
            isinstance(key_node, yaml.ScalarNode)
            and key_node.tag == "tag:yaml.org,2002:str"
            and key_node.value == key
        ):
            raise ProposalError(f"implementation.{key} is already present")

    indent = implementation.value[0][0].start_mark.column
    last_value = implementation.value[-1][1]
    end = last_value.end_mark.index

    # A scalar that ends mid-line (the usual `key: value`) is followed by its
    # own newline, so the block goes after that line. A block scalar ends at
    # the start of the next line it does not own, so the block goes before
    # that line; inserting after it would land inside the following mapping.
    line_start = source.rfind("\n", 0, end) + 1
    if source[line_start:end].strip():
        line_end = source.find("\n", end)
        insert_at = len(source) if line_end < 0 else line_end + 1
    else:
        insert_at = line_start

    block = render_implementation_key(key, value, indent)
    byte_at = len(source[:insert_at].encode("utf-8"))

    return original_bytes[:byte_at] + block + original_bytes[byte_at:]


def insert_top_level_date(
    original_bytes: bytes,
    value: str,
) -> bytes:
    """Insert the one authorized missing top-level `date` without re-rendering.

    The line goes before the first top-level anchor key the document already
    has, or after its last top-level key when it has none. Every other byte --
    comments, quoting, block scalars, line endings -- is preserved. A shape
    this splice cannot express is rejected instead of re-rendered.
    """
    if not isinstance(value, str):
        raise ProposalError("date must be a string")

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ProposalError("date must use YYYY-MM-DD format")

    try:
        datetime.date.fromisoformat(value)
    except ValueError as exc:
        raise ProposalError(
            f"date is not a real calendar date: {value!r}"
        ) from exc

    try:
        source = original_bytes.decode("utf-8")
        root = yaml.compose(source, Loader=yaml.SafeLoader)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise InsertionUnavailable(
            f"cannot locate top-level insertion point: {exc}"
        ) from exc

    if not isinstance(root, yaml.MappingNode):
        raise InsertionUnavailable("YAML root must be a mapping")

    if root.flow_style:
        raise InsertionUnavailable("YAML root is a flow mapping")

    seen: set[str] = set()
    top_level = []

    for key_node, value_node in root.value:
        if (
            not isinstance(key_node, yaml.ScalarNode)
            or key_node.tag != "tag:yaml.org,2002:str"
        ):
            raise InsertionUnavailable("top-level keys must be string scalars")

        key = key_node.value
        if key in seen:
            raise ProposalError(f"duplicate top-level YAML key: {key!r}")
        seen.add(key)
        top_level.append((key, key_node, value_node))

    if "date" in seen:
        raise ProposalError("top-level date already exists")

    if not top_level:
        raise InsertionUnavailable("empty YAML mapping has no insertion anchor")

    newline = "\r\n" if "\r\n" in source else "\n"

    if "\r" in source.replace("\r\n", ""):
        raise InsertionUnavailable("unsupported mixed newline conventions")

    anchor = next(
        (item for item in top_level if item[0] in DATE_INSERT_ANCHORS),
        None,
    )

    if anchor is not None:
        _, key_node, _ = anchor
        if key_node.start_mark.column != 0:
            raise InsertionUnavailable(
                "anchor key does not start at the top-level line start"
            )
        line_start = source.rfind("\n", 0, key_node.start_mark.index) + 1
        if source[line_start:key_node.start_mark.index]:
            raise InsertionUnavailable(
                "anchor key is not the first token on its line"
            )
        insert_at = len(source[:line_start].encode("utf-8"))
        prefix = b""
    else:
        _, _, last_value = top_level[-1]

        if (
            isinstance(last_value, yaml.ScalarNode)
            and last_value.style in {"|", ">"}
        ):
            raise InsertionUnavailable(
                "document ends in a block scalar without a later anchor"
            )

        end = last_value.end_mark.index
        line_end = source.find("\n", end)
        insert_char = len(source) if line_end < 0 else line_end + 1
        insert_at = len(source[:insert_char].encode("utf-8"))
        # A file without a trailing newline still gets a line of its own: the
        # newline is added before the date line, never inside the last scalar.
        prefix = (
            b""
            if insert_char == 0 or source[insert_char - 1] == "\n"
            else newline.encode("utf-8")
        )

    inserted = f'date: "{value}"{newline}'.encode("utf-8")

    return (
        original_bytes[:insert_at]
        + prefix
        + inserted
        + original_bytes[insert_at:]
    )


def is_implementation_insert(
    proposed_entries: list[tuple[int, dict]],
    authorized: dict[str, Any],
) -> bool:
    """True when every authorized pointer is an append of one allowed key."""
    if not authorized or not proposed_entries:
        return False

    if not set(authorized) <= INSERTABLE_POINTERS:
        return False

    for _, entry in proposed_entries:
        pointer = entry["finding"].get("pointer")
        key = pointer.rsplit("/", 1)[-1] if isinstance(pointer, str) else None
        if (
            entry["finding"].get("rule") != "implementation.required_key"
            or pointer not in authorized
            or entry["operation"].get("type") != "set_nested_key"
            or entry["operation"].get("path") != ["implementation", key]
            or entry.get("proposed_value") != authorized[pointer]
        ):
            return False

    return True


def write_file(path: Path, content: bytes) -> None:
    path.write_bytes(content)


def restore_file(path: Path, content: bytes) -> None:
    path.write_bytes(content)


def prepare_manifest(
    root: Path,
    item: dict,
    schema: dict,
) -> dict:
    relative = item.get("manifest")
    if not isinstance(relative, str):
        raise ProposalError("manifest entry has no manifest path")

    path = safe_manifest_path(root, relative)
    original_bytes = path.read_bytes()
    before_hash = sha256_bytes(original_bytes)

    if before_hash != item.get("before_sha256"):
        raise ProposalError(
            f"before_sha256 mismatch for {relative}: "
            f"expected {item.get('before_sha256')}, actual {before_hash}"
        )

    original = load_yaml_bytes(original_bytes, relative)
    proposed = copy.deepcopy(original)
    authorized: dict[str, Any] = {}
    proposed_count = 0
    blocked_count = 0

    entries = item.get("findings")
    if not isinstance(entries, list):
        raise ProposalError(f"{relative}: findings must be a list")

    # Pass 1: validate proposal envelope and detect conflicting values
    # before performing source-specific validation.
    proposed_entries = []

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ProposalError(
                f"{relative}: findings[{index}] must be a mapping"
            )

        status = entry.get("status")
        finding = entry.get("finding")
        if not isinstance(finding, dict):
            raise ProposalError(
                f"{relative}: findings[{index}] has no finding mapping"
            )
        if finding.get("manifest") != relative:
            raise ProposalError(
                f"{relative}: findings[{index}] refers to a different manifest"
            )

        if status == "BLOCKED":
            blocked_count += 1
            continue

        if status != "PROPOSED":
            raise ProposalError(
                f"{relative}: findings[{index}] has unknown status {status!r}"
            )

        pointer = finding.get("pointer")
        value = entry.get("proposed_value")

        if not isinstance(pointer, str) or value is None:
            raise ProposalError(
                f"{relative}: findings[{index}] has invalid PROPOSED pointer/value"
            )

        if pointer in authorized and authorized[pointer] != value:
            raise ProposalError(
                f"{relative}: conflicting PROPOSED values for {pointer}"
            )

        authorized[pointer] = copy.deepcopy(value)
        proposed_entries.append((index, entry))
        proposed_count += 1

    # Pass 2: validate operation shape, source provenance, and schema rules.
    for index, entry in proposed_entries:
        pointer, value = validate_operation(entry, original, root, schema)

        if pointer not in authorized or authorized[pointer] != value:
            raise ProposalError(
                f"{relative}: validated operation differs from its preflight value "
                f"at {pointer}"
            )

    # Reconstruct the candidate document using the existing semantic operation.
    for pointer, value in authorized.items():
        apply_value(proposed, pointer, value)

    # Preserve the Stage-1 hash contract: proposed_sha256 is the hash of
    # the canonical safe_dump() representation, not the final patched bytes.
    canonical_bytes = render_yaml(proposed)
    parsed_canonical = load_yaml_bytes(
        canonical_bytes, f"canonical proposed {relative}"
    )

    if semantic_projection(original, set(authorized)) != semantic_projection(
        parsed_canonical, set(authorized)
    ):
        raise ProposalError(
            f"{relative}: canonical YAML round-trip changed "
            "an unauthorized semantic field"
        )

    for pointer, expected in authorized.items():
        actual = get_pointer(parsed_canonical, pointer)
        if actual != expected:
            raise ProposalError(
                f"{relative}: canonical pointer mismatch at {pointer}"
            )

    canonical_hash = sha256_bytes(canonical_bytes)
    if item.get("proposed_sha256") != canonical_hash:
        raise ProposalError(
            f"{relative}: proposed_sha256 mismatch: "
            f"proposal={item.get('proposed_sha256')}, "
            f"recomputed={canonical_hash}"
        )

    # Two shapes are written as a byte-level splice so the rest of the file
    # keeps its comments, quoting and ordering: the exact MERGED -> IMPLEMENTED
    # status migration, the append of one allowed implementation key, and the
    # insertion of a missing top-level date. Every other authorized operation
    # retains the canonical renderer.
    status_only = (
        set(authorized) == {"/implementation/status"}
        and proposed_count > 0
        and all(
            entry["finding"].get("rule") == "implementation.status.enum"
            and entry["finding"].get("pointer") == "/implementation/status"
            and entry["operation"].get("type") == "set_nested_key"
            and entry["operation"].get("path")
            == ["implementation", "status"]
            and entry.get("source")
            == {
                "type": "existing_manifest_value",
                "pointer": "/implementation/status",
                "value": "MERGED",
            }
            and entry.get("proposed_value") == "IMPLEMENTED"
            for _, entry in proposed_entries
        )
    )

    date_only = (
        set(authorized) == {"/date"}
        and proposed_count == 1
        and all(
            entry["finding"].get("rule") == "top_level.date.required"
            and entry["finding"].get("pointer") == "/date"
            and entry["operation"].get("type") == "insert_top_level_key"
            and entry.get("proposed_value") == authorized["/date"]
            for _, entry in proposed_entries
        )
    )

    if not date_only and any(
        entry["operation"].get("type") == "insert_top_level_key"
        for _, entry in proposed_entries
    ):
        raise ProposalError(
            f"{relative}: insert_top_level_key must be the only operation "
            "applied to a manifest"
        )

    if status_only:
        after_bytes = patch_yaml_scalar_line(
            original_bytes,
            "/implementation/status",
            "MERGED",
            "IMPLEMENTED",
        )
    elif date_only:
        after_bytes = insert_top_level_date(original_bytes, authorized["/date"])
    elif is_implementation_insert(proposed_entries, authorized):
        spliced = original_bytes
        try:
            for pointer in sorted(authorized):
                spliced = insert_implementation_key(
                    spliced, pointer, authorized[pointer],
                )
        except InsertionUnavailable:
            after_bytes = canonical_bytes
        else:
            after_bytes = spliced
    else:
        after_bytes = canonical_bytes

    # Validate the actual bytes that will be written.
    parsed_after = load_yaml_bytes(after_bytes, f"proposed {relative}")

    if semantic_projection(original, set(authorized)) != semantic_projection(
        parsed_after, set(authorized)
    ):
        raise ProposalError(
            f"{relative}: final YAML changed an unauthorized semantic field"
        )

    for pointer, expected in authorized.items():
        actual = get_pointer(parsed_after, pointer)
        if actual != expected:
            raise ProposalError(
                f"{relative}: final pointer mismatch at {pointer}"
            )

    # This is the hash of the actual output bytes and is used by commit_batch().
    after_hash = sha256_bytes(after_bytes)

    return {
        "manifest": relative,
        "path": path,
        "before_bytes": original_bytes,
        "after_bytes": after_bytes,
        "before_sha256": before_hash,
        "after_sha256": after_hash,
        "authorized_pointers": sorted(authorized),
        "proposed_findings": proposed_count,
        "blocked_findings": blocked_count,
        "changed": bool(authorized),
    }


def prepare_batch(root: Path, proposals: dict, schema: dict) -> list[dict]:
    items = proposals.get("manifests")
    if not isinstance(items, list):
        raise ProposalError("proposals.manifests must be a list")

    prepared = []
    seen_paths = set()
    for item in items:
        if not isinstance(item, dict):
            raise ProposalError("each manifest proposal must be a mapping")
        relative = item.get("manifest")
        if relative in seen_paths:
            raise ProposalError(f"duplicate manifest proposal: {relative}")
        seen_paths.add(relative)
        prepared.append(prepare_manifest(root, item, schema))

    return prepared


def commit_batch(prepared: list[dict]) -> None:
    written: list[dict] = []

    try:
        # Recheck every source hash immediately before the first write.
        for item in prepared:
            current = item["path"].read_bytes()
            actual = sha256_bytes(current)
            if actual != item["before_sha256"]:
                raise ProposalError(
                    f"before_sha256 changed before commit for {item['manifest']}: "
                    f"expected {item['before_sha256']}, actual {actual}"
                )

        for item in prepared:
            if not item["changed"]:
                continue
            write_file(item["path"], item["after_bytes"])
            written.append(item)

        # Verify written files against their prepared output.
        # Verify untouched files remain byte-for-byte unchanged.
        written_paths = {item["path"] for item in written}

        for item in prepared:
            current = item["path"].read_bytes()
            actual_hash = sha256_bytes(current)

            if item["path"] in written_paths:
                if actual_hash != item["after_sha256"]:
                    raise ProposalError(
                        f"post-write SHA-256 mismatch for {item['manifest']}"
                    )

                parsed = load_yaml_bytes(current, item["manifest"])
                # Re-parse the candidate and verify the committed semantic content.
                expected = load_yaml_bytes(item["after_bytes"], item["manifest"])
                for pointer in item["authorized_pointers"]:
                    if get_pointer(parsed, pointer) != get_pointer(expected, pointer):
                        raise ProposalError(
                            f"post-write pointer verification failed: "
                            f"{item['manifest']} {pointer}"
                        )
            else:
                if actual_hash != item["before_sha256"]:
                    raise ProposalError(
                        f"untouched file SHA-256 mismatch for {item['manifest']}"
                    )

    except Exception as original_error:
        rollback_errors = []
        for item in reversed(written):
            try:
                restore_file(item["path"], item["before_bytes"])
                restored = item["path"].read_bytes()
                if restored != item["before_bytes"]:
                    raise OSError("restored bytes do not match original bytes")
            except Exception as rollback_error:
                rollback_errors.append(
                    f"{item['manifest']}: {rollback_error}"
                )

        if rollback_errors:
            raise RollbackError(
                f"batch failed: {original_error}; rollback failures: "
                + "; ".join(rollback_errors)
            ) from original_error
        raise ProposalError(
            f"batch failed; all written files restored: {original_error}"
        ) from original_error


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--proposals", required=True, type=Path)
    parser.add_argument("--schema", required=True, type=Path)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply validated proposals. Without this flag, perform dry-run only.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    proposals = load_json(args.proposals)
    schema = load_schema(args.schema)

    prepared = prepare_batch(root, proposals, schema)
    total_proposed = sum(item["proposed_findings"] for item in prepared)
    total_blocked = sum(item["blocked_findings"] for item in prepared)
    changed = sum(item["changed"] for item in prepared)

    if args.apply:
        commit_batch(prepared)
        mode = "APPLIED"
    else:
        mode = "DRY_RUN"

    print(
        f"STAGE2: mode={mode} manifests={len(prepared)} "
        f"proposed_findings={total_proposed} blocked={total_blocked} "
        f"files_to_change={changed} files_written={changed if args.apply else 0}"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RollbackError as exc:
        print(f"ROLLBACK_ERROR: {exc}", file=sys.stderr)
        raise SystemExit(3)
    except (ProposalError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
