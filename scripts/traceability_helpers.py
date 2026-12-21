"""Small cohesive helpers shared by the traceability checker.

Kept separate from the CLI and rule engine so the checker facade remains
below the repository's single-file size limit.
"""
from __future__ import annotations

import datetime
import io
import os
import re
import stat
import tarfile
from pathlib import Path
from typing import Dict, List, Optional, Protocol, TextIO, Tuple

LEGACY_AID_KEY_IDS = {"AID-2026-014", "AID-2026-023", "AID-2026-026"}
MANIFEST_IDENTITY_KEYS = {
    "work_item_id", "aid", "record_type", "registration_status", "date", "title",
}
MANIFEST_TRACEABILITY_KEYS = MANIFEST_IDENTITY_KEYS | {
    "tracking_issue", "base_commit_sha",
}

_YAML_COMMENT_TOKEN_RE = re.compile(
    r'"(?:\\.|[^"\\])*(?:"|\Z)|\'(?:\'\'|[^\'])*(?:\'|\Z)|(?<![^\s])#',
    re.DOTALL,
)
_FENCE_RE = re.compile(r"^[ \t]{0,3}```")
_HTML_COMMENT_RE = re.compile(r"<!--.*?(-->|$)")


def strip_yaml_comment(value: str) -> str:
    """Remove a YAML comment while preserving hashes inside quoted scalars."""
    for match in _YAML_COMMENT_TOKEN_RE.finditer(value):
        if match.group(0).startswith("#"):
            return value[:match.start()].rstrip()
    return value.rstrip()


def reject_symlink_path(path, label: str, repository_root: Path) -> None:
    """Reject every symlink component from the repository root to `path`."""
    root = Path(os.path.abspath(str(repository_root)))
    target = Path(path)
    target = Path(os.path.abspath(str(target if target.is_absolute() else root / target)))
    try:
        relative = target.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"refusing {label} outside repository root: {target}") from exc

    for component in (root, *(root.joinpath(*relative.parts[:i]) for i in range(1, len(relative.parts) + 1))):
        try:
            mode = component.lstat().st_mode
        except FileNotFoundError:
            return
        if stat.S_ISLNK(mode):
            raise ValueError(f"refusing symlink {label}: {component} (path component)")


def safe_work_item_manifest_path(
    repository_root: Path, relative_to_work_items: str
) -> Optional[Path]:
    """Resolve an INDEX target within work-items, rejecting symlink components."""
    work_items_root = repository_root / "14-ai-development/work-items"
    if not isinstance(relative_to_work_items, str) or not relative_to_work_items:
        return None
    relative = Path(relative_to_work_items)
    if relative.is_absolute() or ".." in relative.parts:
        return None

    try:
        if stat.S_ISLNK(work_items_root.lstat().st_mode):
            raise ValueError("refusing symlink work-items directory")
    except FileNotFoundError:
        return None

    current = work_items_root
    for part in relative.parts:
        current = current / part
        try:
            if stat.S_ISLNK(current.lstat().st_mode):
                raise ValueError(f"refusing symlink INDEX target {relative}")
        except FileNotFoundError:
            continue

    resolved_root = work_items_root.resolve()
    resolved = (work_items_root / relative).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError:
        return None
    return resolved


def _mask_html_comments(body: str, in_comment: bool) -> Tuple[str, bool]:
    prefix = ""
    if in_comment:
        end = body.find("-->")
        if end == -1:
            return " " * len(body), True
        prefix, body, in_comment = " " * (end + 3), body[end + 3:], False

    still_open = False

    def _blank(match: re.Match) -> str:
        nonlocal still_open
        if not match.group(1):
            still_open = True
        return " " * len(match.group(0))

    return prefix + _HTML_COMMENT_RE.sub(_blank, body), still_open


def sanitize_index_text(text: str) -> str:
    """Remove HTML comments and fenced code while preserving line positions."""
    sanitized: List[str] = []
    in_html_comment = in_fence = False
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        if in_fence or (not in_html_comment and _FENCE_RE.match(body)):
            in_fence = not in_fence if _FENCE_RE.match(body) else True
            sanitized.append(" " * len(body) + ending)
            continue
        masked, in_html_comment = _mask_html_comments(body, in_html_comment)
        sanitized.append(masked + ending)
    return "".join(sanitized)


class Reporter(Protocol):
    errors: int
    indeterminate: bool
    warnings: int
    warning_stream: TextIO


def verdict(reporter: Reporter) -> Tuple[str, int]:
    """Map the measured state to one word and one exit code."""
    if reporter.errors:
        return "FAIL", 1
    if reporter.indeterminate:
        return "INCOMPLETE", 2
    return "PASS", 0


def summarize(reporter: Reporter, requirement_count: int, work_item_count: int) -> int:
    word, code = verdict(reporter)
    reporter.warning_stream.write(
        f"{word} TRACEABILITY: {requirement_count} requirements / "
        f"{work_item_count} work items / {reporter.errors} errors / "
        f"{reporter.warnings} warnings\n"
    )
    return code


def _load_yaml_doc_and_node(text: str, context: str):
    """Build independent SafeLoader trees and retain the unflattened node graph."""
    import yaml
    from yaml.nodes import MappingNode, SequenceNode

    loader_cls = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    node_loader = loader_cls(text)
    data_loader = None
    try:
        root_node = node_loader.get_single_node()
        if root_node is None:
            return None, None
        pending, seen = [(root_node, 1)], {}
        has_mutating_tag = False
        while pending:
            node, depth = pending.pop()
            if depth > 100:
                raise ValueError(f"{context} YAML nesting exceeds maximum depth 100")
            if seen.get(id(node), 0) >= depth:
                continue
            seen[id(node)] = depth
            if node.tag in ("tag:yaml.org,2002:merge", "tag:yaml.org,2002:value"):
                has_mutating_tag = True
            children = (
                [child for pair in node.value for child in pair]
                if isinstance(node, MappingNode)
                else node.value if isinstance(node, SequenceNode) else ()
            )
            pending.extend((child, depth + 1) for child in children)
        if has_mutating_tag:
            # Preserve the unflattened node graph when YAML merge/value tags
            # are present because construct_document() mutates MappingNode.value.
            data_loader = loader_cls(text)
            document = data_loader.get_single_data()
        else:
            document = node_loader.construct_document(root_node)
        return document, root_node
    except (yaml.YAMLError, RecursionError) as exc:
        raise ValueError(f"invalid {context} YAML: {exc}") from exc
    finally:
        node_loader.dispose()
        if data_loader is not None:
            data_loader.dispose()


def _extract_manifest_field(key: str, value_node, document: dict, seen: set):
    from yaml.nodes import ScalarNode

    if key not in MANIFEST_IDENTITY_KEYS:
        return document.get(key)
    if key in seen:
        raise ValueError(f"duplicate top-level manifest key {key}")
    seen.add(key)
    if not isinstance(value_node, ScalarNode):
        raise ValueError(f"manifest identity field {key} must be a YAML scalar")
    value = document.get(key)
    if key == "date" and isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    if value is not None and not isinstance(value, str):
        raise ValueError(f"manifest field {key} must be a string scalar or null")
    return value


def parse_manifest_document_and_fields(
    text: str,
) -> Tuple[dict, Dict[str, Optional[str]]]:
    """Parse a manifest once and return both the YAML mapping and identity fields."""
    from yaml.nodes import MappingNode, ScalarNode

    document, root_node = _load_yaml_doc_and_node(text, "manifest")
    if not isinstance(document, dict) or not isinstance(root_node, MappingNode):
        raise ValueError("manifest root must be a YAML mapping")

    fields: Dict[str, Optional[str]] = {}
    seen = set()
    for key_node, value_node in root_node.value:
        if isinstance(key_node, ScalarNode) and key_node.value in MANIFEST_TRACEABILITY_KEYS:
            key = key_node.value
            fields[key] = _extract_manifest_field(key, value_node, document, seen)

    if fields.get("record_type") == "STAGE_0_WORK_ITEM_REGISTRATION":
        fields.update(stage0_nested_scalars(text.splitlines(), document, root_node))
    return document, fields


def parse_manifest_fields(text: str) -> Dict[str, Optional[str]]:
    """Parse selected manifest fields with one shared YAML-node policy."""
    _document, fields = parse_manifest_document_and_fields(text)
    return fields


def _non_empty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def stage0_identity_error(aid: str, fields: Dict[str, Optional[str]]) -> Optional[str]:
    """Validate the two historical Stage 0 identity layouts."""
    explicit_checks = (
        ("work_item_id", "explicit top-level work_item_id must be a non-empty string"),
        ("work_item.proposed_id", "explicit work_item.proposed_id must be a non-empty string"),
        ("title", "missing required identity fields: title/work_item.title"),
        ("work_item.title", "missing required identity fields: title/work_item.title"),
    )
    for key, error in explicit_checks:
        if key in fields and not _non_empty_str(fields[key]):
            return error

    top_id, nested_id = fields.get("work_item_id"), fields.get("work_item.proposed_id")
    if top_id is not None and nested_id is not None and top_id != nested_id:
        return f"conflicting work_item_id {top_id!r} and work_item.proposed_id {nested_id!r}"

    manifest_id = top_id if "work_item_id" in fields else nested_id
    title = fields["title"] if "title" in fields else fields.get("work_item.title")
    required = {
        "work_item_id/work_item.proposed_id": manifest_id,
        "title/work_item.title": title,
        "registration_status": fields.get("registration_status"),
        "date": fields.get("date"),
    }
    missing = [key for key, value in required.items() if not _non_empty_str(value)]
    if missing:
        return "missing required identity fields: " + ", ".join(missing)
    return None if manifest_id == aid else f"identity {manifest_id!r} does not match directory"


def manifest_identity_error(aid: str, fields: Dict[str, Optional[str]]) -> Optional[str]:
    """Shared minimum registration-validity policy for all INDEX gates."""
    if fields.get("record_type") == "STAGE_0_WORK_ITEM_REGISTRATION":
        return stage0_identity_error(aid, fields)

    has_wid, has_aid = "work_item_id" in fields, "aid" in fields
    if has_wid == has_aid:
        return (
            "contains both work_item_id and aid"
            if has_wid
            else "has no recognized identity key (work_item_id required)"
        )
    if has_aid:
        if aid not in LEGACY_AID_KEY_IDS:
            return "uses non-normative aid key outside the explicit legacy compatibility list"
        if fields.get("aid") != aid:
            return "aid={!r} does not match directory".format(fields.get("aid"))
    else:
        manifest_id = fields.get("work_item_id")
        if manifest_id != aid:
            return "work_item_id={!r} does not match directory".format(manifest_id)

    for key in ("title", "date"):
        if not _non_empty_str(fields.get(key)):
            return f"missing or invalid required registration field {key}"
    return None


def _stage0_work_item_mapping(document: dict, root_node):
    from yaml.nodes import MappingNode, ScalarNode

    nodes = [
        value_node for key_node, value_node in root_node.value
        if isinstance(key_node, ScalarNode) and key_node.value == "work_item"
    ]
    if not nodes:
        return None, None
    if len(nodes) != 1:
        raise ValueError("duplicate work_item mapping")
    work_item_node, nested_data = nodes[0], document.get("work_item")
    if not isinstance(work_item_node, MappingNode) or not isinstance(nested_data, dict):
        raise ValueError("work_item must be a YAML mapping")
    if any(
        isinstance(k, ScalarNode) and k.tag == "tag:yaml.org,2002:merge"
        for k, _ in work_item_node.value
    ):
        raise ValueError("work_item YAML merge keys are not supported for identity validation")
    return work_item_node, nested_data


def stage0_nested_scalars(
    lines: List[str], document=None, root_node=None
) -> Dict[str, Optional[str]]:
    """Read direct Stage 0 identity scalars; present values must be non-null strings."""
    from yaml.nodes import MappingNode, ScalarNode

    if document is None or root_node is None:
        document, root_node = _load_yaml_doc_and_node("\n".join(lines), "Stage 0")
    if not isinstance(document, dict) or not isinstance(root_node, MappingNode):
        return {}
    work_item_node, nested_data = _stage0_work_item_mapping(document, root_node)
    if work_item_node is None:
        return {}

    found: Dict[str, Optional[str]] = {}
    for key_node, _ in work_item_node.value:
        if not isinstance(key_node, ScalarNode) or key_node.value not in ("proposed_id", "title"):
            continue
        key = key_node.value
        if key_node.start_mark.column not in (2, 4):
            raise ValueError(f"work_item.{key} must use 2 or 4 spaces of indentation")
        result_key = "work_item." + key
        if result_key in found:
            raise ValueError(f"duplicate nested Stage 0 key {key}")
        value = nested_data.get(key)
        if not isinstance(value, str):
            raise ValueError(f"work_item.{key} must be a non-null string scalar")
        found[result_key] = value
    return found


def _resolve_valid_manifest(root, work_item_id, requirement_id, parse_manifest, check_failure_type):
    aid_dir = safe_work_item_manifest_path(root, work_item_id)
    if aid_dir is None:
        return None, None, f"T-03 {requirement_id} has unsafe Work Item directory {work_item_id}"
    if not aid_dir.is_dir():
        return None, None, None
    manifest = safe_work_item_manifest_path(root, f"{work_item_id}/manifest.yaml")
    if manifest is None:
        return None, None, f"T-03 {requirement_id} has unsafe manifest path for {work_item_id}"
    if not manifest.exists():
        return None, None, None
    if not manifest.is_file():
        return None, None, f"T-03 {requirement_id} manifest for {work_item_id} is not a regular file"
    try:
        fields = parse_manifest(manifest)
    except check_failure_type:
        return None, None, None
    if fields is None or manifest_identity_error(work_item_id, fields) is not None:
        return None, None, None
    return manifest, fields, None


def _validate_legacy_index_link(root, work_item_id, requirement_id, index_text, reporter) -> None:
    match = re.search(rf"\[\s*{re.escape(work_item_id)}\s*\]\(([^)]+)\)", index_text or "")
    if not match:
        reporter.error(
            f"T-03 {requirement_id} links {work_item_id} but it has neither "
            "a valid manifest nor an INDEX.md entry"
        )
        return
    target = match.group(1).strip()
    path = safe_work_item_manifest_path(root, target)
    parts = Path(target).parts
    if path is None:
        reporter.error(f"T-03 {requirement_id} has unsafe INDEX path for {work_item_id}: {target}")
    elif not parts or parts[0] != work_item_id:
        reporter.error(
            f"T-03 {requirement_id} INDEX target for {work_item_id} does not match its AID path: {target}"
        )
    elif not path.exists():
        reporter.error(f"T-03 {requirement_id} INDEX target for {work_item_id} does not exist: {target}")


def validate_linked_work_item(
    root, work_item_id, requirement_id, index_text, reporter,
    parse_manifest, validate_identity, check_failure_type,
) -> None:
    """Validate a registry link against a manifest first, then legacy INDEX."""
    try:
        manifest, fields, error = _resolve_valid_manifest(
            root, work_item_id, requirement_id, parse_manifest, check_failure_type
        )
        if error:
            reporter.error(error)
        elif manifest is not None:
            validate_identity(work_item_id, fields, manifest, reporter, root)
        else:
            _validate_legacy_index_link(root, work_item_id, requirement_id, index_text, reporter)
    except ValueError as exc:
        reporter.error(f"T-03 {requirement_id} unsafe Work Item registration for {work_item_id}: {exc}")


def manifest_identity_is_valid(text: str, aid: str) -> bool:
    """Return whether a manifest meets the shared minimum identity policy."""
    import yaml

    try:
        fields = parse_manifest_fields(text)
    except (ValueError, yaml.YAMLError):
        return False
    return manifest_identity_error(aid, fields) is None


def _read_archived_valid_manifests(root, commit, manifest_paths, run_git) -> set:
    if not manifest_paths:
        return set()
    try:
        archive_bytes = run_git(["-C", root, "archive", "--format=tar", commit, "--", *manifest_paths])
        with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:") as archive:
            return _collect_valid_manifest_aids(archive)
    except (tarfile.TarError, EOFError, OSError) as exc:
        raise RuntimeError(f"cannot parse Work Item manifest archive for '{commit}': {exc}") from exc


def _collect_valid_manifest_aids(archive: tarfile.TarFile) -> set:
    manifests = set()
    for member in archive.getmembers():
        parts = member.name.split("/")
        source = archive.extractfile(member) if len(parts) == 4 and member.isfile() else None
        if source is None:
            continue
        try:
            manifest_text = source.read().decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            continue
        if manifest_identity_is_valid(manifest_text, parts[2]):
            manifests.add(parts[2])
    return manifests


def _read_index_text(root, commit, work_items_index, run_git) -> str:
    try:
        return run_git(["-C", root, "show", f"{commit}:{work_items_index}"]).decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"'{work_items_index}' is not valid UTF-8") from exc
    except RuntimeError as exc:
        raise RuntimeError(f"cannot read '{work_items_index}': {exc}") from exc


def _scan_work_item_tree(head_paths, prefix: str) -> Tuple[set, List[str]]:
    directories = {
        name for path in head_paths if path.startswith(prefix)
        for name, sep, _ in (path[len(prefix):].partition("/"),) if sep and name
    }
    manifest_paths = sorted(
        p for p in head_paths
        if p.startswith(prefix + "AID-") and p.endswith("/manifest.yaml") and len(p.split("/")) == 4
    )
    return directories, manifest_paths


def check_work_item_index_membership(
    root, commit, head_paths, run_git, check_version,
    work_items_dir, work_items_index, index_entry_directories,
):
    """Check the logical union of identity-valid manifests and legacy INDEX rows."""
    prefix = work_items_dir + "/"
    directories, manifest_paths = _scan_work_item_tree(head_paths, prefix)
    if not directories:
        raise RuntimeError(
            f"no work-item directories under '{work_items_dir}'; "
            "the membership relation has no directory side to verify"
        )
    if work_items_index not in head_paths:
        raise RuntimeError(f"the work-item index '{work_items_index}' is absent from the tree")

    entries = index_entry_directories(_read_index_text(root, commit, work_items_index, run_git))
    manifests = _read_archived_valid_manifests(root, commit, manifest_paths, run_git)
    required_rows = {name for name in directories if not (name.startswith("AID-") and name in manifests)}
    violations = [
        f"index membership violation: directory present, no manifest or index entry: {prefix}{name}"
        for name in sorted(required_rows - entries)
    ] + [
        f"index membership violation: index entry present, no directory: {prefix}{name}"
        for name in sorted(entries - directories)
    ]
    print(
        f"Work-item logical registry version={check_version} directories={len(directories)} "
        f"manifest_backed={len(manifests)} indexed={len(entries)} rows_required={len(required_rows)} "
        "exemption_basis=identity-valid-only full_schema_validation=independent"
    )
    return violations
