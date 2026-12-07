"""Small cohesive helpers shared by the traceability checker.

Kept separate from the CLI and rule engine so the checker facade remains
below the repository's single-file size limit.
"""
from __future__ import annotations

import os
import re
import stat
import datetime
import io
import tarfile
from pathlib import Path
from typing import Dict, List, Optional, Protocol, TextIO, Tuple

import yaml
from yaml.nodes import MappingNode, ScalarNode


def strip_yaml_comment(value: str) -> str:
    """Remove a YAML comment while preserving hashes inside quoted scalars."""
    quote = None
    escaped = False
    position = 0

    while position < len(value):
        char = value[position]
        if quote == '"':
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quote = None
        elif quote == "'":
            if char == "'":
                if position + 1 < len(value) and value[position + 1] == "'":
                    position += 1
                else:
                    quote = None
        elif char in ("'", '"'):
            quote = char
        elif char == "#" and (position == 0 or value[position - 1].isspace()):
            return value[:position].rstrip()
        position += 1

    return value.rstrip()


LEGACY_AID_KEY_IDS = {
    "AID-2026-014",
    "AID-2026-023",
    "AID-2026-026",
}


def reject_symlink_path(path, label: str, repository_root: Path) -> None:
    """Reject every symlink component from the repository root to ``path``."""
    root = Path(os.path.abspath(str(repository_root)))
    target = Path(path)
    target = target if target.is_absolute() else root / target
    target = Path(os.path.abspath(str(target)))
    try:
        relative = target.relative_to(root)
    except ValueError as exc:
        raise ValueError(
            "refusing {} outside repository root: {}".format(label, target)
        ) from exc

    components = [root]
    components.extend(
        root.joinpath(*relative.parts[:index])
        for index in range(1, len(relative.parts) + 1)
    )
    for component in components:
        try:
            mode = component.lstat().st_mode
        except FileNotFoundError:
            return
        if stat.S_ISLNK(mode):
            raise ValueError(
                "refusing symlink {}: {} (path component)".format(label, component)
            )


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

    current = work_items_root
    try:
        if stat.S_ISLNK(work_items_root.lstat().st_mode):
            raise ValueError("refusing symlink work-items directory")
    except FileNotFoundError:
        return None

    for part in relative.parts:
        current = current / part
        try:
            if stat.S_ISLNK(current.lstat().st_mode):
                raise ValueError("refusing symlink INDEX target {}".format(relative))
        except FileNotFoundError:
            continue

    resolved_root = work_items_root.resolve()
    resolved = (work_items_root / relative).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError:
        return None
    return resolved

def sanitize_index_text(text: str) -> str:
    """Remove HTML comments and fenced code while preserving line positions."""
    lines = text.splitlines(keepends=True)
    sanitized = []
    in_html_comment = False
    in_fence = False

    for line in lines:
        body = line.rstrip("\r\n")
        ending = line[len(body):]

        if in_fence:
            if re.match(r"^[ \t]{0,3}```", body):
                in_fence = False
            sanitized.append(" " * len(body) + ending)
            continue

        if not in_html_comment and re.match(r"^[ \t]{0,3}```", body):
            in_fence = True
            sanitized.append(" " * len(body) + ending)
            continue

        result = []
        position = 0

        while position < len(body):
            if in_html_comment:
                end = body.find("-->", position)
                if end == -1:
                    result.extend(" " * (len(body) - position))
                    position = len(body)
                else:
                    result.extend(" " * (end + 3 - position))
                    position = end + 3
                    in_html_comment = False
                continue

            start = body.find("<!--", position)
            if start == -1:
                result.append(body[position:])
                position = len(body)
            else:
                result.append(body[position:start])
                result.append(" " * 4)
                position = start + 4
                in_html_comment = True

        sanitized.append("".join(result) + ending)

    return "".join(sanitized)



class Reporter(Protocol):
    errors: int
    indeterminate: bool
    warnings: int
    warning_stream: TextIO


def verdict(reporter: Reporter) -> Tuple[str, int]:
    """Map the measured state to one word and one exit code.

    The word and the code are derived from the same predicate so the text
    cannot contradict the exit status.
    """
    if reporter.errors:
        return "FAIL", 1

    if reporter.indeterminate:
        return "INCOMPLETE", 2

    return "PASS", 0


def summarize(
    reporter: Reporter,
    requirement_count: int,
    work_item_count: int,
) -> int:
    word, code = verdict(reporter)

    reporter.warning_stream.write(
        "{} TRACEABILITY: {} requirements / {} work items / {} errors / "
        "{} warnings\n".format(
            word,
            requirement_count,
            work_item_count,
            reporter.errors,
            reporter.warnings,
        )
    )

    return code


MANIFEST_IDENTITY_KEYS = {
    "work_item_id",
    "aid",
    "record_type",
    "registration_status",
    "date",
    "title",
}

MANIFEST_TRACEABILITY_KEYS = MANIFEST_IDENTITY_KEYS | {
    "tracking_issue",
    "base_commit_sha",
}


def parse_manifest_fields(text: str) -> Dict[str, Optional[str]]:
    """Parse selected manifest fields with one shared YAML-node policy."""
    try:
        document = yaml.safe_load(text)
        root_node = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as exc:
        raise ValueError("invalid manifest YAML: {}".format(exc)) from exc

    if not isinstance(document, dict) or not isinstance(root_node, MappingNode):
        raise ValueError("manifest root must be a YAML mapping")

    fields: Dict[str, Optional[str]] = {}
    seen = set()
    for key_node, value_node in root_node.value:
        if not isinstance(key_node, ScalarNode):
            continue
        key = key_node.value
        if key not in MANIFEST_TRACEABILITY_KEYS:
            continue
        if key in MANIFEST_IDENTITY_KEYS and key in seen:
            raise ValueError("duplicate top-level manifest key {}".format(key))
        if key in MANIFEST_IDENTITY_KEYS:
            seen.add(key)

        if key in MANIFEST_IDENTITY_KEYS and not isinstance(
            value_node, ScalarNode
        ):
            raise ValueError(
                "manifest identity field {} must be a YAML scalar".format(key)
            )

        value = document.get(key)
        if key in MANIFEST_IDENTITY_KEYS:
            if key == "date" and isinstance(
                value, (datetime.date, datetime.datetime)
            ):
                value = value.isoformat()
            elif value is not None and not isinstance(value, str):
                raise ValueError(
                    "manifest field {} must be a string scalar or null".format(
                        key
                    )
                )
        fields[key] = value

    if fields.get("record_type") == "STAGE_0_WORK_ITEM_REGISTRATION":
        fields.update(stage0_nested_scalars(text.splitlines(), document, root_node))
    return fields


def stage0_identity_error(aid: str, fields: Dict[str, Optional[str]]) -> Optional[str]:
    """Validate the two historical Stage 0 identity layouts."""
    identity_fields = (
        ("work_item_id", "top-level work_item_id"),
        ("work_item.proposed_id", "work_item.proposed_id"),
        ("title", "top-level title"),
        ("work_item.title", "work_item.title"),
    )
    for key, label in identity_fields:
        if key not in fields:
            continue
        value = fields[key]
        if not isinstance(value, str) or not value.strip():
            if key in ("title", "work_item.title"):
                return "missing required identity fields: title/work_item.title"
            return "explicit {} must be a non-empty string".format(label)

    top_id = fields.get("work_item_id")
    nested_id = fields.get("work_item.proposed_id")
    if top_id is not None and nested_id is not None and top_id != nested_id:
        return "conflicting work_item_id {!r} and work_item.proposed_id {!r}".format(
            top_id, nested_id
        )
    manifest_id = top_id if "work_item_id" in fields else nested_id
    title = fields["title"] if "title" in fields else fields.get("work_item.title")
    required = {
        "work_item_id/work_item.proposed_id": manifest_id,
        "title/work_item.title": title,
        "registration_status": fields.get("registration_status"),
        "date": fields.get("date"),
    }
    missing = [
        key for key, value in required.items()
        if not value or (
            key == "title/work_item.title"
            and isinstance(value, str)
            and not value.strip()
        )
    ]
    if missing:
        return "missing required identity fields: {}".format(", ".join(missing))
    if manifest_id != aid:
        return "identity {!r} does not match directory".format(manifest_id)
    return None


def manifest_identity_error(
    aid: str, fields: Dict[str, Optional[str]]
) -> Optional[str]:
    """Shared minimum registration-validity policy for all INDEX gates."""
    if fields.get("record_type") == "STAGE_0_WORK_ITEM_REGISTRATION":
        return stage0_identity_error(aid, fields)

    has_work_item_id = "work_item_id" in fields
    has_aid = "aid" in fields
    if has_work_item_id and has_aid:
        return "contains both work_item_id and aid"
    if not has_work_item_id and not has_aid:
        return "has no recognized identity key (work_item_id required)"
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
        value = fields.get(key)
        if not isinstance(value, str) or not value.strip():
            return "missing or invalid required registration field {}".format(key)
    return None


def stage0_nested_scalars(
    lines: List[str], document=None, root_node=None
) -> Dict[str, Optional[str]]:
    """Read direct Stage 0 identity scalars; present values must be non-null strings."""
    source = "\n".join(lines)
    if document is None or root_node is None:
        try:
            document = yaml.safe_load(source)
            root_node = yaml.compose(source, Loader=yaml.SafeLoader)
        except yaml.YAMLError as exc:
            raise ValueError("invalid Stage 0 YAML: {}".format(exc)) from exc

    if not isinstance(document, dict) or not isinstance(root_node, MappingNode):
        return {}

    work_item_nodes = [
        value_node
        for key_node, value_node in root_node.value
        if isinstance(key_node, ScalarNode) and key_node.value == "work_item"
    ]
    if not work_item_nodes:
        return {}
    if len(work_item_nodes) != 1:
        raise ValueError("duplicate work_item mapping")

    work_item_node = work_item_nodes[0]
    if not isinstance(work_item_node, MappingNode):
        raise ValueError("work_item must be a YAML mapping")
    nested_data = document.get("work_item")
    if not isinstance(nested_data, dict):
        raise ValueError("work_item must be a YAML mapping")

    if any(
        isinstance(key_node, ScalarNode)
        and key_node.tag == "tag:yaml.org,2002:merge"
        for key_node, _ in work_item_node.value
    ):
        raise ValueError(
            "work_item YAML merge keys are not supported for identity validation"
        )

    found: Dict[str, Optional[str]] = {}
    for key_node, _ in work_item_node.value:
        if not isinstance(key_node, ScalarNode):
            continue
        key = key_node.value
        if key not in ("proposed_id", "title"):
            continue
        if key_node.start_mark.column not in (2, 4):
            raise ValueError(
                "work_item.{} must use 2 or 4 spaces of indentation".format(key)
            )

        result_key = "work_item." + key
        if result_key in found:
            raise ValueError("duplicate nested Stage 0 key %s" % key)
        value = nested_data.get(key)
        if not isinstance(value, str):
            raise ValueError(
                "work_item.{} must be a non-null string scalar".format(key)
            )
        found[result_key] = value

    return found


def validate_linked_work_item(
    root, work_item_id, requirement_id, index_text, reporter,
    parse_manifest, validate_identity, check_failure_type,
) -> None:
    """Validate a registry link against a manifest first, then legacy INDEX."""
    try:
        aid_directory = safe_work_item_manifest_path(root, work_item_id)
        if aid_directory is None:
            reporter.error("T-03 {} has unsafe Work Item directory {}".format(
                requirement_id, work_item_id
            ))
            return
        if aid_directory.is_dir():
            manifest_path = safe_work_item_manifest_path(
                root, work_item_id + "/manifest.yaml"
            )
            if manifest_path is None:
                reporter.error("T-03 {} has unsafe manifest path for {}".format(
                    requirement_id, work_item_id
                ))
                return
            if manifest_path.exists():
                if not manifest_path.is_file():
                    reporter.error("T-03 {} manifest for {} is not a regular file".format(
                        requirement_id, work_item_id
                    ))
                    return
                try:
                    fields = parse_manifest(manifest_path)
                except check_failure_type:
                    fields = None
                if fields is not None and manifest_identity_error(
                    work_item_id, fields
                ) is None:
                    validate_identity(
                        work_item_id, fields, manifest_path, reporter, root
                    )
                    return

        index_match = re.search(
            r"\[\s*" + re.escape(work_item_id) + r"\s*\]\(([^)]+)\)",
            index_text or "",
        )
        if not index_match:
            reporter.error("T-03 {} links {} but it has neither a valid manifest "
                           "nor an INDEX.md entry".format(requirement_id, work_item_id))
            return

        index_target = index_match.group(1).strip()
        target_path = safe_work_item_manifest_path(root, index_target)
        if target_path is None:
            reporter.error("T-03 {} has unsafe INDEX path for {}: {}".format(
                requirement_id, work_item_id, index_target
            ))
            return
        target_parts = Path(index_target).parts
        if not target_parts or target_parts[0] != work_item_id:
            reporter.error("T-03 {} INDEX target for {} does not match its AID path: {}".format(
                requirement_id, work_item_id, index_target
            ))
            return
        if not target_path.exists():
            reporter.error("T-03 {} INDEX target for {} does not exist: {}".format(
                requirement_id, work_item_id, index_target
            ))
    except ValueError as exc:
        reporter.error("T-03 {} unsafe Work Item registration for {}: {}".format(
            requirement_id, work_item_id, exc
        ))


def manifest_identity_is_valid(text: str, aid: str) -> bool:
    """Return whether a manifest meets the shared minimum identity policy."""
    try:
        fields = parse_manifest_fields(text)
    except (ValueError, yaml.YAMLError):
        return False
    return manifest_identity_error(aid, fields) is None


def check_work_item_index_membership(
    root, commit, head_paths, run_git, check_version,
    work_items_dir, work_items_index, index_entry_directories,
):
    """Check the logical union of identity-valid manifests and legacy INDEX rows.

    Identity-valid manifests are registrations whether or not an INDEX row
    exists. Invalid or absent manifests are legacy registrations only when a
    valid INDEX row points at their directory. Full schema checks stay separate.
    """
    directories = set()
    for path in head_paths:
        if path.startswith(work_items_dir + "/"):
            name, sep, _ = path[len(work_items_dir) + 1:].partition("/")
            if sep and name:
                directories.add(name)
    if not directories:
        raise RuntimeError(
            "no work-item directories under '{}'; the membership relation "
            "has no directory side to verify".format(work_items_dir)
        )
    if work_items_index not in head_paths:
        raise RuntimeError(
            "the work-item index '{}' is absent from the tree".format(
                work_items_index
            )
        )
    try:
        text = run_git(
            ["-C", root, "show", "{}:{}".format(commit, work_items_index)]
        ).decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeError("'{}' is not valid UTF-8".format(work_items_index)) from exc
    except RuntimeError as exc:
        raise RuntimeError("cannot read '{}': {}".format(work_items_index, exc)) from exc

    entries = index_entry_directories(text)
    manifest_paths = sorted(
        path for path in head_paths
        if path.startswith(work_items_dir + "/AID-")
        and path.endswith("/manifest.yaml")
        and len(path.split("/")) == 4
    )
    manifests = set()
    if manifest_paths:
        try:
            archive_bytes = run_git([
                "-C", root, "archive", "--format=tar", commit,
                "--", *manifest_paths,
            ])
            with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:") as archive:
                for member in archive.getmembers():
                    parts = member.name.split("/")
                    if len(parts) != 4 or not member.isfile():
                        continue
                    source = archive.extractfile(member)
                    if source is None:
                        continue
                    try:
                        manifest_text = source.read().decode("utf-8", errors="strict")
                    except UnicodeDecodeError:
                        continue
                    if manifest_identity_is_valid(manifest_text, parts[2]):
                        manifests.add(parts[2])
        except (tarfile.TarError, EOFError, OSError) as exc:
            raise RuntimeError(
                "cannot parse Work Item manifest archive for '{}': {}".format(
                    commit, exc
                )
            ) from exc

    required_rows = {
        name for name in directories
        if not (name.startswith("AID-") and name in manifests)
    }
    violations = [
        "index membership violation: directory present, no manifest or index entry: "
        "{}/{}".format(work_items_dir, name)
        for name in sorted(required_rows - entries)
    ]
    violations.extend(
        "index membership violation: index entry present, no directory: "
        "{}/{}".format(work_items_dir, name)
        for name in sorted(entries - directories)
    )
    print(
        "Work-item logical registry version={} directories={} manifest_backed={} "
        "indexed={} rows_required={} exemption_basis=identity-valid-only "
        "full_schema_validation=independent".format(
            check_version, len(directories), len(manifests), len(entries),
            len(required_rows),
        )
    )
    return violations
