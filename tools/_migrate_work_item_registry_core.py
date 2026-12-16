"""Core constants, Git/YAML loaders, inventory validation, and scalar checks.

Internal support module for ``tools/migrate_work_item_registry.py``.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

try:
    import yaml
    from yaml.nodes import MappingNode, ScalarNode, SequenceNode
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "CONFIGURATION ERROR: PyYAML is required; install pyyaml."
    ) from exc


IDENTITY_RE = re.compile(
    r"^(?:AID-[0-9]{4}-[0-9]{3}|FIX-[0-9]{4}-[A-Z0-9]+(?:-[A-Z0-9]+)*)$"
)
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
COMMIT_PREFIX_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
PROMPT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,255}$")
CLASS_RE = re.compile(
    r"^[A-Z][A-Z0-9_-]*(?:/[A-Z][A-Z0-9_-]*)*"
    r"(?:[ ]*\+[ ]*[A-Z][A-Z0-9_-]*(?:/[A-Z][A-Z0-9_-]*)*)*$"
)
RISK_VALUES = {"R1", "R2", "R3", "NOT_ASSIGNED", "NOT_ADJUDICATED"}
STATUS_VALUES = {
    "DISPATCHED", "MERGED", "REGISTERED", "PROPOSED", "IMPLEMENTED",
    "VERIFIED", "IMPLEMENTED_ACCEPTANCE_PENDING",
    "REMEDIATION_IN_PROGRESS", "CLOSED", "ADOPTED", "COMPLETE",
    "PENDING_FORMAL_REGISTRATION", "DRAFT", "IMPLEMENTATION_IN_PROGRESS",
    "IN_PROGRESS",
}
PROMPT_STATUS_VALUES = {"PINNED", "NOT_PRESENT"}

WORK_ITEMS_PREFIX = "14-ai-development/work-items/"
SCHEMA_PATH = "00-governance/schemas/work-item-registry.schema.json"
INVENTORY_VERSION = 1

IDENTITY_SHAPES = (
    ("work_item_id",),
    ("aid",),
    ("work_item", "proposed_id"),
)
OWNER_PATHS = (
    ("authority", "accountable_owner"),
    ("governance", "accountable_owner"),
    ("accountable_owner",),
    ("owner",),
)
PROMPT_ID_PATHS = (("prompt_id",), ("prompt", "id"))
PROMPT_SHA_PATHS = (
    ("prompt_sha256",),
    ("prompt", "sha256"),
    ("prompt", "prompt_sha256"),
)
PROMPT_STATUS_PATHS = (
    ("prompt_status",),
    ("prompt", "prompt_status"),
)
PROMPT_FILE_PATHS = (
    ("prompt_file",),
    ("prompt", "prompt_file"),
)
PROMPT_COMMIT_PATHS = (
    ("prompt_file_commit_sha",),
    ("prompt", "prompt_file_commit_sha"),
)
FIELD_NAMES = (
    "work_item_id", "title", "owner", "class", "risk", "status",
    "prompt_id", "prompt_sha256", "prompt_status", "implementation",
    "review", "acceptance",
)
INVENTORY_STATES = {
    "NOT_MIGRATED", "MIGRATED", "MIGRATED_WITH_UNCONFIRMED_FIELDS",
    "EXCLUDED_BY_AUTHORITY",
}


class ConfigurationError(Exception):
    """Invalid CLI, inventory, or present-schema configuration."""


class AssessmentError(Exception):
    """A fail-closed data or validation condition."""


@dataclass(frozen=True)
class GitBlob:
    path: str
    oid: str
    data: bytes
    sha256: str


@dataclass(frozen=True)
class Manifest:
    path: str
    directory_id: str
    blob: GitBlob
    document: dict[str, Any]


class UniqueKeyLoader(yaml.SafeLoader):
    """Safe YAML loader rejecting duplicate mapping keys."""


def _construct_unique_mapping(loader: UniqueKeyLoader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in mapping
        except TypeError as exc:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping", node.start_mark,
                "unhashable mapping key", key_node.start_mark,
            ) from exc
        if duplicate:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping", node.start_mark,
                f"duplicate key {key!r}", key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


def git(root: str, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", "-C", root, *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and result.returncode != 0:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise AssessmentError(
            f"git {' '.join(args)} failed ({result.returncode}): {message}"
        )
    return result


def resolve_commit(root: str, revision: str) -> str:
    result = git(root, "rev-parse", "--verify", f"{revision}^{{commit}}")
    value = result.stdout.decode("ascii", errors="strict").strip()
    if not COMMIT_RE.fullmatch(value):
        raise ConfigurationError(
            f"source revision did not resolve to a commit: {revision}"
        )
    return value


def resolve_tree(root: str, revision: str) -> tuple[str, str]:
    commit = resolve_commit(root, revision)
    result = git(root, "rev-parse", "--verify", f"{commit}^{{tree}}")
    tree_oid = result.stdout.decode("ascii", errors="strict").strip()
    if not COMMIT_RE.fullmatch(tree_oid):
        raise ConfigurationError(
            f"source revision did not resolve to a tree: {revision}"
        )
    return commit, tree_oid


def list_tree(root: str, tree_oid: str) -> dict[str, str]:
    result = git(
        root, "ls-tree", "-r", "-z", "--full-tree", tree_oid,
        "--", WORK_ITEMS_PREFIX,
    )
    entries: dict[str, str] = {}
    for raw_entry in result.stdout.split(b"\0"):
        if not raw_entry:
            continue
        try:
            metadata, raw_path = raw_entry.split(b"\t", 1)
            _mode, object_type, oid = metadata.decode("ascii").split()
            path = raw_path.decode("utf-8", errors="strict")
        except (ValueError, UnicodeDecodeError) as exc:
            raise AssessmentError(
                "work-item tree listing contains an invalid entry"
            ) from exc
        if object_type != "blob":
            continue
        if not path.startswith(WORK_ITEMS_PREFIX):
            raise AssessmentError(
                f"Git returned a path outside the requested work-item prefix: {path}"
            )
        if path in entries:
            raise AssessmentError(f"duplicate path in Git tree listing: {path}")
        if not re.fullmatch(r"[0-9a-f]{40}", oid):
            raise AssessmentError(f"invalid blob object ID for {path}")
        entries[path] = oid
    return entries


def read_blob(root: str, oid: str, path: str) -> GitBlob:
    if not re.fullmatch(r"[0-9a-f]{40}", oid):
        raise AssessmentError(f"invalid Git blob object ID for {path}: {oid!r}")
    data = git(root, "cat-file", "blob", oid).stdout
    return GitBlob(path, oid, data, hashlib.sha256(data).hexdigest())


def parse_yaml(data: bytes, path: str) -> dict[str, Any]:
    try:
        text = data.decode("utf-8", errors="strict")
        value = yaml.load(text, Loader=UniqueKeyLoader)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise AssessmentError(f"YAML parse/read failure at {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise AssessmentError(f"YAML root is not a mapping: {path}")
    return value


def get_path(document: Any, path: tuple[str, ...]) -> Any:
    value = document
    for part in path:
        if isinstance(value, list):
            try:
                index = int(part)
                value = value[index]
            except (ValueError, IndexError):
                return None
        elif isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return None
    return value


def line_for_path(text: str, path: tuple[str, ...]) -> int | None:
    if not path:
        return None
    key = re.escape(path[-1])
    match = re.search(rf"^\s*{key}\s*:", text, re.MULTILINE)
    return text.count("\n", 0, match.start()) + 1 if match else None


def candidate(source: str, blob: GitBlob, line: int | None, value: Any):
    return {
        "source": source, "path": blob.path, "line": line,
        "blob_sha256": blob.sha256, "value": value,
    }


def state_result(
    state: str,
    authority: str | None,
    candidates: list[dict[str, Any]],
    reason: str,
):
    return {
        "state": state, "authority": authority,
        "candidates": candidates, "reason": reason,
    }


def extract_identity(document: dict[str, Any]):
    declarations: list[tuple[str, Any]] = []
    for path in IDENTITY_SHAPES:
        value = get_path(document, path)
        if value is None:
            continue
        if path == ("work_item", "proposed_id"):
            status = get_path(document, ("work_item", "identifier_status"))
            if status != "coordinator_verified_unique_see_identifier_evidence":
                declarations.append((
                    "work_item.proposed_id (rejected: identifier_status missing or invalid)",
                    value,
                ))
                continue
        declarations.append((".".join(path), value))

    if not declarations:
        return None, [], "no supported identity declaration was present"
    values = [value for _, value in declarations]
    if any(
        not isinstance(value, str) or not IDENTITY_RE.fullmatch(value)
        for value in values
    ):
        return None, declarations, (
            "one or more identity declarations are malformed or not authorized"
        )
    if len(set(values)) != 1:
        return None, declarations, "supported identity declarations disagree"
    return values[0], declarations, "all supported identity declarations agree"


def discover_manifests(root: str, blobs: dict[str, str]):
    manifests: list[Manifest] = []
    failures: list[dict[str, str]] = []
    for path, oid in sorted(blobs.items()):
        if not path.startswith(WORK_ITEMS_PREFIX) or not path.endswith("/manifest.yaml"):
            continue
        parts = path[len(WORK_ITEMS_PREFIX):].split("/")
        if len(parts) != 2 or parts[1] != "manifest.yaml":
            continue
        directory_id = parts[0]
        if not IDENTITY_RE.fullmatch(directory_id):
            failures.append({
                "path": path,
                "reason": "manifest directory is not an AID/FIX identifier",
            })
            continue
        try:
            blob = read_blob(root, oid, path)
            document = parse_yaml(blob.data, path)
        except AssessmentError as exc:
            failures.append({"path": path, "reason": str(exc)})
            continue
        manifests.append(Manifest(path, directory_id, blob, document))
    return manifests, failures


def _inventory_file_path(root: str, inventory_path: str) -> Path:
    pure = PurePosixPath(inventory_path)
    if (
        not inventory_path or pure.is_absolute() or "\\" in inventory_path
        or any(part in {"", ".", ".."} for part in pure.parts)
    ):
        raise ConfigurationError(
            f"--inventory must be a safe repository-relative path: {inventory_path!r}"
        )
    root_path = Path(root).resolve()
    candidate_path = (root_path / Path(*pure.parts)).resolve()
    try:
        candidate_path.relative_to(root_path)
    except ValueError as exc:
        raise ConfigurationError(
            f"--inventory resolves outside the repository root: {inventory_path}"
        ) from exc
    if not candidate_path.is_file():
        raise ConfigurationError(
            f"inventory is not present in the current working tree: {inventory_path}"
        )
    return candidate_path


def load_inventory(root: str, inventory_path: str):
    path = _inventory_file_path(root, inventory_path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ConfigurationError(
            f"cannot read current-working-tree inventory {inventory_path}: {exc}"
        ) from exc
    try:
        inventory = parse_yaml(data, inventory_path)
    except AssessmentError as exc:
        raise ConfigurationError(str(exc)) from exc
    if type(inventory.get("inventory_version")) is not int or inventory["inventory_version"] != INVENTORY_VERSION:
        raise ConfigurationError(f"inventory_version must be integer {INVENTORY_VERSION}")
    if inventory.get("source_prefix") != WORK_ITEMS_PREFIX:
        raise ConfigurationError(f"source_prefix must be {WORK_ITEMS_PREFIX!r}")
    if not isinstance(inventory.get("source_tree"), str):
        raise ConfigurationError("inventory.source_tree must be a string")
    if not isinstance(inventory.get("entries"), list):
        raise ConfigurationError("inventory.entries must be a list")
    return inventory


def _normalise_inventory_entries(raw_entries: list[Any]):
    normalized = []
    seen: set[str] = set()
    for index, entry in enumerate(raw_entries):
        if not isinstance(entry, dict):
            raise ConfigurationError(f"inventory entry #{index + 1} must be a mapping")
        source_manifest = entry.get("source_manifest")
        pure = PurePosixPath(source_manifest) if isinstance(source_manifest, str) else None
        if (
            not isinstance(source_manifest, str)
            or not source_manifest.startswith(WORK_ITEMS_PREFIX)
            or "\\" in source_manifest
            or pure.is_absolute()
            or ".." in pure.parts
            or pure.as_posix() != source_manifest
        ):
            raise ConfigurationError(
                f"inventory entry #{index + 1} has invalid source_manifest: {source_manifest!r}"
            )
        if source_manifest in seen:
            raise ConfigurationError(f"duplicate inventory source_manifest: {source_manifest}")
        seen.add(source_manifest)
        normalized.append(entry)
    return normalized


def validate_inventory(
    inventory: dict[str, Any],
    manifests: list[Manifest],
    failures: list[dict[str, str]],
    expected_source: str,
    resolved_commit: str,
):
    declared_source = inventory["source_tree"]
    if not COMMIT_RE.fullmatch(declared_source):
        raise ConfigurationError(
            "inventory.source_tree must be a full 40-character hexadecimal commit SHA: "
            f"{declared_source!r}"
        )
    if not resolved_commit.startswith(declared_source.lower()):
        raise ConfigurationError(
            "inventory source_tree does not identify the selected source commit: "
            f"{declared_source} != {resolved_commit}"
        )
    if expected_source:
        expected = expected_source.lower()
        if COMMIT_PREFIX_RE.fullmatch(expected) and not resolved_commit.startswith(expected):
            raise ConfigurationError(
                "--source-tree resolution does not match the requested revision: "
                f"{expected_source} != {resolved_commit}"
            )

    manifest_ids: dict[str, list[str]] = {}
    manifest_by_path: dict[str, Manifest] = {}
    for manifest in manifests:
        if manifest.path in manifest_by_path:
            raise AssessmentError(f"duplicate source manifest path discovered: {manifest.path}")
        manifest_by_path[manifest.path] = manifest
        work_item_id, _, _ = extract_identity(manifest.document)
        if work_item_id is None:
            failures.append({
                "path": manifest.path,
                "reason": "manifest identity could not be resolved",
            })
            continue
        manifest_ids.setdefault(work_item_id, []).append(manifest.path)

    duplicate_ids = {
        work_item_id: paths for work_item_id, paths in manifest_ids.items()
        if len(paths) > 1
    }
    if duplicate_ids:
        raise AssessmentError(
            "duplicate manifest identities: " + json.dumps(duplicate_ids, sort_keys=True)
        )

    entries: dict[str, dict[str, Any]] = {}
    entries_by_source_manifest: dict[str, dict[str, Any]] = {}
    normalized_entries = _normalise_inventory_entries(inventory["entries"])
    for entry in normalized_entries:
        work_item_id = entry.get("work_item_id")
        if not isinstance(work_item_id, str) or not IDENTITY_RE.fullmatch(work_item_id):
            raise ConfigurationError(f"invalid inventory work_item_id: {work_item_id!r}")
        if work_item_id in entries:
            raise ConfigurationError(f"duplicate inventory ID: {work_item_id}")
        migration_state = entry.get("migration_state")
        if migration_state not in INVENTORY_STATES:
            raise ConfigurationError(
                f"invalid migration_state for {work_item_id}: {migration_state!r}"
            )
        source_manifest = entry["source_manifest"]
        if source_manifest in entries_by_source_manifest:
            raise ConfigurationError(f"duplicate inventory source_manifest: {source_manifest}")
        entries[work_item_id] = entry
        entries_by_source_manifest[source_manifest] = entry

    # Inventory size and record-type counts are derived from the selected
    # source tree and validated through the identity/path correspondence below.

    for work_item_id, paths in manifest_ids.items():
        if work_item_id not in entries:
            raise AssessmentError(f"manifest identity missing from inventory: {work_item_id}")
        if len(paths) != 1:
            raise AssessmentError(
                f"manifest identity does not have exactly one source path: {work_item_id}"
            )
        source_manifest = paths[0]
        entry = entries_by_source_manifest.get(source_manifest)
        if entry is None:
            raise AssessmentError(
                f"inventory source_manifest missing for source record {work_item_id}: {source_manifest}"
            )
        if entry.get("work_item_id") != work_item_id:
            raise AssessmentError(
                f"inventory identity/source_manifest mismatch: {source_manifest} declares "
                f"{work_item_id}, inventory declares {entry.get('work_item_id')!r}"
            )

    for work_item_id, entry in entries.items():
        source_manifest = entry["source_manifest"]
        manifest = manifest_by_path.get(source_manifest)
        if manifest is None:
            if entry.get("migration_state") != "EXCLUDED_BY_AUTHORITY":
                raise AssessmentError(
                    "inventory source_manifest is absent from the selected source tree "
                    f"and is not an authorized exclusion: {source_manifest}"
                )
            continue
        manifest_id, _, _ = extract_identity(manifest.document)
        if manifest_id != work_item_id:
            raise AssessmentError(
                f"inventory source_manifest identity mismatch for {work_item_id}: "
                f"{source_manifest} resolves to {manifest_id!r}"
            )
        if entry.get("migration_state") == "NOT_MIGRATED" and entry.get("registry_path") is not None:
            raise AssessmentError(
                f"NOT_MIGRATED entry must have registry_path null: {work_item_id}"
            )

    failed_paths = {failure["path"] for failure in failures}
    for entry in normalized_entries:
        if entry["source_manifest"] in failed_paths and entry.get("migration_state") != "EXCLUDED_BY_AUTHORITY":
            raise AssessmentError(
                "inventory source_manifest points to a manifest that could not be parsed "
                f"or identified: {entry['source_manifest']}"
            )
    return entries


def walk_mapping(document: Any, prefix: tuple[str, ...] = ()):
    if isinstance(document, dict):
        for key, value in document.items():
            path = prefix + (str(key),)
            yield path, value
            yield from walk_mapping(value, path)
    elif isinstance(document, list):
        for index, value in enumerate(document):
            yield from walk_mapping(value, prefix + (str(index),))


def raw_text(blob: GitBlob) -> str:
    return blob.data.decode("utf-8", errors="strict")


def scalar_truncations(data: bytes, path: str) -> dict[tuple[str, ...], dict[str, Any]]:
    """Find plain YAML scalar nodes followed by an inline whitespace-# tail.

    YAML itself treats that tail as a comment and discards it before producing
    the Python value. The raw Git blob is therefore inspected independently.

    Only plain scalar nodes are candidates. A quoted scalar has an explicit
    closing quote, and a block scalar owns its content lines; a # in either
    form is not treated as an ambiguous plain-scalar truncation.
    """
    try:
        source = data.decode("utf-8", errors="strict")
        root = yaml.compose(source, Loader=UniqueKeyLoader)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise AssessmentError(f"cannot inspect raw YAML scalar boundaries at {path}: {exc}") from exc

    if root is None:
        return {}

    lines = source.splitlines()
    affected: dict[tuple[str, ...], dict[str, Any]] = {}

    def visit(node, prefix: tuple[str, ...]):
        if isinstance(node, MappingNode):
            for key_node, value_node in node.value:
                if isinstance(key_node, ScalarNode):
                    key = str(key_node.value)
                else:
                    key = "<non-scalar-key>"
                visit(value_node, prefix + (key,))
            return

        if isinstance(node, SequenceNode):
            for index, child in enumerate(node.value):
                visit(child, prefix + (str(index),))
            return

        if not isinstance(node, ScalarNode) or node.style is not None:
            return

        line_index = node.end_mark.line
        if line_index >= len(lines):
            return
        line = lines[line_index]
        tail = line[node.end_mark.column:]
        if not re.match(r"\s+#", tail):
            return

        line_number = line_index + 1
        raw_line = line
        parsed_value = node.value
        affected[prefix] = {
            "line": line_number,
            "raw": raw_line,
            "parsed": parsed_value,
            "style": "plain",
            "reason": (
                "plain scalar is followed by a whitespace-# comment tail; "
                "the original intended boundary cannot be recovered unambiguously "
                "from the parsed YAML value"
            ),
        }

    visit(root, ())
    return affected
