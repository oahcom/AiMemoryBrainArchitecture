"""Core Git/tree inspection and audit helpers for manifest_blob_pin_tool."""

from __future__ import annotations

import fnmatch
import hashlib
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from scripts.governance.session_evidence import blob_pins as bp


MANIFEST_ROOT = "14-ai-development/work-items"
MANIFEST_SUFFIX = "/manifest.yaml"
_FULL_SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class AuditUnavailable(RuntimeError):
    """Git data or a required write precondition is unavailable."""


@dataclass(frozen=True)
class TreeEntry:
    mode: str
    object_type: str
    oid: str
    size: int
    path: str


@dataclass(frozen=True)
class Exclusion:
    pattern: str
    rule_id: str


@dataclass(frozen=True)
class Replacement:
    start: int
    end: int
    old: str
    new: str
    location: str
    path: str
    object_id: str
    byte_size: int


def git(repo: Path, *args: str, check: bool = True) -> bytes:
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=str(repo),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise AuditUnavailable(f"cannot execute git: {exc}") from exc

    if check and completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", "replace").strip()
        raise AuditUnavailable(
            f"git {' '.join(args)} failed ({completed.returncode}): {detail}"
        )
    return completed.stdout


def resolve_commit(repo: Path, ref: str) -> str:
    raw = git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}")
    commit = raw.decode("ascii", "strict").strip().lower()
    if not _FULL_SHA_RE.fullmatch(commit):
        raise AuditUnavailable(
            f"resolved commit is not a complete 40-character SHA-1: {commit!r}"
        )
    return commit


def discover_manifests(repo: Path, commit: str) -> list[str]:
    raw = git(
        repo, "ls-tree", "-r", "--name-only", "-z",
        commit, "--", MANIFEST_ROOT,
    )
    paths = [
        item.decode("utf-8", "strict")
        for item in raw.split(b"\0")
        if item
    ]
    return sorted(
        path for path in paths
        if path.startswith(MANIFEST_ROOT + "/")
        and path.endswith(MANIFEST_SUFFIX)
    )


def read_tree(repo: Path, commit: str) -> dict[str, TreeEntry]:
    raw = git(repo, "ls-tree", "-r", "-l", "-z", commit)
    result: dict[str, TreeEntry] = {}

    for record in raw.split(b"\0"):
        if not record:
            continue
        try:
            metadata, path_bytes = record.split(b"\t", 1)
            mode, object_type, oid, size_text = (
                metadata.decode("ascii").split(" ", 3)
            )
            path = path_bytes.decode("utf-8", "strict")
            size = int(size_text)
        except (ValueError, UnicodeDecodeError) as exc:
            raise AuditUnavailable(
                f"cannot parse ls-tree record {record!r}: {exc}"
            ) from exc

        result[path] = TreeEntry(mode, object_type, oid, size, path)

    return result


def read_blob(repo: Path, entry: TreeEntry) -> bytes:
    raw = git(repo, "cat-file", "blob", entry.oid)
    if len(raw) != entry.size:
        raise AuditUnavailable(
            f"blob size mismatch for {entry.path}: "
            f"tree={entry.size}, cat-file={len(raw)}"
        )
    return raw


def decode_manifest(raw: bytes, path: str) -> str:
    try:
        return raw.decode("utf-8", "strict")
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"{path}: manifest blob is not valid UTF-8: {exc}"
        ) from exc


def parse_exclusion(spec: str) -> Exclusion:
    if "=" not in spec:
        raise ValueError(
            f"contract exclusion must be <path-glob>=<rule-id>: {spec!r}"
        )
    pattern, rule_id = spec.split("=", 1)
    if not pattern.strip() or not rule_id.strip():
        raise ValueError(
            f"contract exclusion requires both path-glob and rule-id: {spec!r}"
        )
    return Exclusion(pattern.strip(), rule_id.strip())


def matching_exclusion(path: str, exclusions: list[Exclusion]):
    for exclusion in exclusions:
        if fnmatch.fnmatchcase(path, exclusion.pattern):
            return exclusion
    return None


def iter_mappings(value, location="$"):
    if isinstance(value, dict):
        yield location, value
        for key, child in value.items():
            child_location = bp._location(location, str(key))
            yield from iter_mappings(child, child_location)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from iter_mappings(child, f"{location}[{index}]")


def count_path_declarations(document) -> int:
    """Count explicit file/path declarations, not embedded source-list paths."""
    explicit_path_keys = {
        path_key for path_key, _algorithm in bp._EXPLICIT_BINDINGS.values()
    }
    count = 0
    for _location, mapping in iter_mappings(document):
        for key, value in mapping.items():
            if (
                key in explicit_path_keys
                or (isinstance(key, str) and key.endswith("_file"))
            ):
                if isinstance(value, str) and value:
                    count += 1
    return count


def load_manifest(repo, commit, manifest_path, entries):
    entry = entries.get(manifest_path)
    if entry is None or entry.object_type != "blob":
        raise AuditUnavailable(
            f"manifest discovered by ls-tree is not a blob: {manifest_path}"
        )
    raw = read_blob(repo, entry)
    return raw, decode_manifest(raw, manifest_path)


def pin_tree_for(repo, pin, candidate_entries, historical_cache):
    if pin.source_commit is None:
        return candidate_entries

    source_commit = pin.source_commit.lower()
    if not _FULL_SHA_RE.fullmatch(source_commit):
        raise bp.BlobPinError(
            f"{pin.location}: historical source commit must be a full SHA-1"
        )

    if source_commit not in historical_cache:
        historical_cache[source_commit] = read_tree(repo, source_commit)
    return historical_cache[source_commit]


def verify_one_pin(repo, pin, candidate_entries, historical_cache):
    selected = pin_tree_for(
        repo, pin, candidate_entries, historical_cache
    )
    # Pin paths are always repository-root-relative. There is deliberately
    # no fallback to the manifest's directory.
    entry = selected.get(pin.path)
    if entry is None:
        raise bp.BlobPinError(
            f"{pin.location}: path_not_in_tree: "
            f"{pin.path!r} absent from selected commit tree"
        )
    if entry.object_type != "blob" or entry.mode not in ("100644", "100755"):
        raise bp.BlobPinError(
            f"{pin.location}: {pin.path!r} is not a regular file blob"
        )

    raw = read_blob(repo, entry)
    actual_git_sha = bp._git_blob_sha1(raw)
    if actual_git_sha != entry.oid.lower():
        raise bp.BlobPinError(
            f"{pin.location}: cat-file bytes do not hash to tree object "
            f"{entry.oid}"
        )

    if pin.algorithm == "sha1":
        actual = entry.oid.lower()
    elif pin.algorithm == "sha256":
        actual = hashlib.sha256(raw).hexdigest()
    else:
        raise bp.BlobPinError(
            f"{pin.location}: unsupported algorithm {pin.algorithm!r}"
        )

    if actual != pin.digest.lower():
        raise bp.BlobPinError(
            f"{pin.location}: mismatch for {pin.path}: "
            f"declared={pin.digest}, actual={actual}"
        )

    return entry, raw, actual


def is_contract_error(exc: bp.BlobPinError) -> bool:
    message = str(exc).lower()
    return any(
        marker in message
        for marker in (
            "path_not_in_tree",
            "absent from selected commit tree",
            "is not a regular file blob",
            "historical source commit must be a full sha-1",
            "unsupported algorithm",
        )
    )


def audit(args) -> int:
    repo = Path(args.repo).resolve()
    commit = resolve_commit(repo, args.ref)
    entries = read_tree(repo, commit)
    manifests = discover_manifests(repo, commit)
    exclusions = [parse_exclusion(item) for item in args.contract_exclusion]

    counts = {
        "manifests": len(manifests),
        "parsed": 0,
        "unparsed": 0,
        "pins": 0,
        "path_declarations": 0,
        "mismatches": 0,
        "errors": 0,
        "excluded_by_contract": 0,
    }
    historical_cache = {}

    print(f"commit={commit}")

    for manifest_path in manifests:
        exclusion = matching_exclusion(manifest_path, exclusions)
        if exclusion is not None:
            counts["excluded_by_contract"] += 1
            print(
                f"EXCLUDED rule-id={exclusion.rule_id} "
                f"path={manifest_path}"
            )
            continue

        try:
            _raw, source = load_manifest(
                repo, commit, manifest_path, entries
            )
        except ValueError as exc:
            counts["errors"] += 1
            counts["unparsed"] += 1
            print(f"ERROR path={manifest_path} reason={exc}")
            continue

        records, diagnostics = bp._enumerate_pin_records(source)
        yaml_failed = any(
            item.reason == bp.BlobPinErrorReason.YAML_PARSE
            for item in diagnostics
        )
        if yaml_failed:
            counts["unparsed"] += 1
        else:
            counts["parsed"] += 1

        counts["pins"] += len(records)
        counts["errors"] += len(diagnostics)

        try:
            document = bp._parse_yaml_subset(source)
            counts["path_declarations"] += count_path_declarations(document)
        except bp.BlobPinError:
            # The parser diagnostic above already accounts for this file.
            pass

        for diagnostic in diagnostics:
            print(
                f"ERROR path={manifest_path} location={diagnostic.location} "
                f"reason={diagnostic.reason.value} message={diagnostic.message}"
            )

        for record in records:
            try:
                verify_one_pin(
                    repo, record.pin, entries, historical_cache
                )
            except bp.BlobPinError as exc:
                if is_contract_error(exc):
                    counts["errors"] += 1
                    print(
                        f"ERROR manifest={manifest_path} "
                        f"location={record.pin.location} "
                        f"reason={exc}"
                    )
                else:
                    counts["mismatches"] += 1
                    print(
                        f"MISMATCH manifest={manifest_path} "
                        f"location={record.pin.location} "
                        f"pin_path={record.pin.path} reason={exc}"
                    )

    if counts["manifests"] != counts["parsed"] + counts["unparsed"]:
        counts["errors"] += 1
        print(
            "ERROR invariant manifests != parsed + unparsed: "
            f"{counts['manifests']} != "
            f"{counts['parsed']} + {counts['unparsed']}"
        )

    print("COUNTS " + " ".join(
        f"{key}={counts[key]}" for key in (
            "manifests",
            "parsed",
            "unparsed",
            "pins",
            "path_declarations",
            "mismatches",
            "errors",
            "excluded_by_contract",
        )
    ))
    return 1 if counts["mismatches"] or counts["errors"] else 0
