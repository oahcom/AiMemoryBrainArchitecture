#!/usr/bin/env python3
"""Stage-2, guarded application of source-backed manifest proposals."""

from __future__ import annotations

import argparse
import copy
import datetime
import re
import sys
from pathlib import Path
from typing import Any

if __package__:
    from ._apply_manifest_proposals_core import (
        ProposalError,
        RollbackError,
        InsertionUnavailable,
        INSERTABLE_POINTERS,
        DATE_INSERT_ANCHORS,
        sha256_bytes,
        load_yaml_bytes,
        load_json,
        load_schema,
        safe_manifest_path,
        pointer_parts,
        get_pointer,
        remove_pointer,
        semantic_projection,
        schema_enum,
        validate_documentation_value,
        git_stdout,
        first_add_commit,
        validate_source,
        validate_operation,
        yaml,
    )
else:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.insert(0, _SCRIPT_DIR)
    del _SCRIPT_DIR
    from _apply_manifest_proposals_core import (
        ProposalError,
        RollbackError,
        InsertionUnavailable,
        INSERTABLE_POINTERS,
        DATE_INSERT_ANCHORS,
        sha256_bytes,
        load_yaml_bytes,
        load_json,
        load_schema,
        safe_manifest_path,
        pointer_parts,
        get_pointer,
        remove_pointer,
        semantic_projection,
        schema_enum,
        validate_documentation_value,
        git_stdout,
        first_add_commit,
        validate_source,
        validate_operation,
        yaml,
    )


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
    "apply_value",
    "render_yaml",
    "unique_mapping_child",
    "patch_yaml_scalar_line",
    "IndentedDumper",
    "render_implementation_key",
    "insert_implementation_key",
    "insert_top_level_date",
    "is_implementation_insert",
    "write_file",
    "restore_file",
    "prepare_manifest",
    "prepare_batch",
    "commit_batch",
    "parse_args",
    "main",
]


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RollbackError as exc:
        print(f"ROLLBACK_ERROR: {exc}", file=sys.stderr)
        raise SystemExit(3)
    except (ProposalError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
