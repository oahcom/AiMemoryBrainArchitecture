#!/usr/bin/env python3
"""Verify manifest blob pins against committed Git objects and their append-only ledger.

Exit status:
  0 PASS
  1 VIOLATION (a pin mismatch, a declared path is missing, an unbound
    blob_sha256 declaration, or an unledgered pin transition)
  2 INCOMPLETE (required Git data, commit history, or ledger evidence is unavailable)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from failure_set_diff import (
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)

from manifest_blob_pin_findings import (
    Finding as ClassifiedFinding,
    Integrity,
    Tally,
    check_occurrence_identity,
)
from manifest_blob_pin_discovery import (
    discover_candidates,
    iter_document_scalars,
    structural_path,
)
from manifest_blob_pin_registration import validate_registrations


MANIFEST_ROOT = "14-ai-development/work-items"
BASELINE_PATH = "scripts/ci/baselines/manifest-blob-pins.txt"
LEDGER_PATH = "scripts/ci/manifest-pin-ledger.md"

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
BASELINE_COMMIT_RE = re.compile(r"Measured against main ([0-9a-f]{40})\.")
HISTORICAL_PROMPT_ALGORITHMS = {
    "prompt-history-sha256",
    "prompt-history-bytes",
}

# A blob_sha256 declaration is a claim about committed file bytes. The name
# token may carry a qualifier suffix (model_blob_sha256_lf); the declaration
# still needs a path binding. An unbound declaration is a violation, not an
# out-of-scope field.
BLOB_SHA256_KEY = re.compile(
    r"^(?P<base>(?:.*_)?)blob_sha256(?:_[a-z0-9]+)*$"
)

LEDGER_HEADER = (
    "manifest",
    "field",
    "path",
    "previous_pin",
    "new_pin",
    "repin_commit",
)
LEDGER_HEADER_V2 = (
    "manifest",
    "field",
    "path",
    "reference_mode",
    "previous_pin",
    "new_pin",
    "repin_commit",
)
LEDGER_SEPARATOR = re.compile(
    r"^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*){5,6}\|?$"
)


class Incomplete(Exception):
    """The checker cannot establish a trustworthy result."""


class Violation(Exception):
    """A declared path is absent or a pin transition is unauthorized."""


@dataclass(frozen=True)
class Finding:
    violation_type: str
    manifest: str
    field: str
    path: str
    algorithm: str
    evidence: str

    def as_failure(self) -> Failure:
        return Failure(
            key=make_failure_key(
                "manifest-blob-pins",
                self.violation_type,
                self.manifest,
                self.field,
                self.path,
                self.algorithm,
            ),
            evidence=self.evidence,
        )


def add_finding(
    findings: list[Finding],
    violation_type: str,
    manifest: str,
    field: str,
    path: str,
    algorithm: str,
    evidence: str,
) -> None:
    findings.append(
        Finding(
            violation_type=violation_type,
            manifest=manifest,
            field=field,
            path=path,
            algorithm=algorithm,
            evidence=evidence,
        )
    )


@dataclass(frozen=True)
class Pin:
    manifest: str
    field: str
    path: str
    declared: str
    source_commit: str
    algorithm: str = "git"
    reference_mode: str = "current"
    excluded: bool = False

    @property
    def identity(self) -> tuple[str, str, str, str]:
        return (
            self.manifest,
            self.field,
            self.path,
            self.reference_mode,
        )

    @property
    def value_identity(self) -> tuple[str, str, str, str, str]:
        return (*self.identity, self.algorithm)


@dataclass(frozen=True)
class LedgerRecord:
    manifest: str
    field: str
    path: str
    previous_pin: str
    new_pin: str
    repin_commit: str
    reference_mode: str = "current"

    @property
    def identity(self) -> tuple[str, str, str, str]:
        return (self.manifest, self.field, self.path, self.reference_mode)

    @property
    def algorithm(self) -> str:
        if self.previous_pin.isdigit() and self.new_pin.isdigit():
            return "bytes"
        if HEX64.fullmatch(self.previous_pin) and HEX64.fullmatch(self.new_pin):
            return "sha256"
        return "git"

    @property
    def value_identity(self) -> tuple[str, str, str, str, str]:
        return (*self.identity, self.algorithm)


@dataclass(frozen=True)
class PolicyFinding:
    manifest: str
    field: str
    reason: str

    def __str__(self) -> str:
        return (
            "REFERENCE_MODE_MISSING_OR_INVALID "
            f"manifest={self.manifest} "
            f"field={self.field} "
            f"reason={self.reason}"
        )


class PinCollection(list[Pin]):
    """List-compatible pin collection carrying entry-level policy findings."""

    def __init__(
        self,
        pins: list[Pin] | None = None,
        policy_findings: list[PolicyFinding] | None = None,
    ) -> None:
        super().__init__(pins or [])
        self.policy_findings = list(policy_findings or [])

    @property
    def excluded_count(self) -> int:
        return sum(1 for pin in self if pin.excluded)

    @property
    def invalid_count(self) -> int:
        return sum(1 for pin in self if pin.reference_mode == "invalid")

    @property
    def pins_checked_count(self) -> int:
        return len(self) - self.excluded_count - self.invalid_count


class Git:
    def __init__(self, root: Path):
        self.root = root
        self._historical_blob_cache: dict[
            tuple[str, str, str], bool
        ] = {}

    def run(self, *args: str) -> bytes:
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git: {exc}") from exc
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Incomplete(
                detail or f"git {' '.join(args)} failed ({result.returncode})"
            )
        return result.stdout

    def resolve_commit(self, ref: str, description: str = "commit") -> str:
        if not isinstance(ref, str) or not ref.strip():
            raise Incomplete(f"{description} is absent")
        try:
            resolved = self.run(
                "rev-parse", "--verify", f"{ref.strip()}^{{commit}}"
            ).decode("ascii", "strict").strip()
        except (Incomplete, UnicodeError) as exc:
            raise Incomplete(
                f"{description} cannot be resolved: {ref!r}"
            ) from exc
        if not HEX40.fullmatch(resolved):
            raise Incomplete(
                f"{description} did not resolve to a full commit SHA: {ref!r}"
            )
        return resolved

    def object_type(self, sha: str) -> str | None:
        """Return an object's type, or None only for a clean batch 'missing' response."""
        if not isinstance(sha, str) or not HEX40.fullmatch(sha):
            raise Incomplete(f"invalid Git object SHA for type probe: {sha!r}")

        try:
            result = subprocess.run(
                ["git", "cat-file", "--batch-check"],
                cwd=self.root,
                input=(sha + "\n").encode("ascii"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except (OSError, ValueError) as exc:
            raise Incomplete(
                f"cannot execute git cat-file --batch-check for {sha}: {exc}"
            ) from exc

        detail = result.stderr.decode("utf-8", "replace").strip()

        if result.returncode != 0:
            raise Incomplete(
                detail
                or f"git cat-file --batch-check failed for {sha} "
                   f"({result.returncode})"
            )

        # Git can emit "<oid> missing" for a corrupt object while also writing
        # unpack/inflate errors to stderr. Never interpret that as true absence.
        if detail:
            raise Incomplete(
                f"git cat-file --batch-check could not inspect {sha}: {detail}"
            )

        output = result.stdout
        if not output.endswith(b"\n") or output.count(b"\n") != 1:
            raise Incomplete(
                f"invalid git cat-file --batch-check response for {sha}"
            )

        try:
            fields = output[:-1].decode("ascii", "strict").split()
        except UnicodeError as exc:
            raise Incomplete(
                f"non-ASCII git cat-file --batch-check response for {sha}"
            ) from exc

        if len(fields) == 2 and fields[0] == sha and fields[1] == "missing":
            return None

        if len(fields) != 3 or fields[0] != sha:
            raise Incomplete(
                f"unexpected git cat-file --batch-check response for {sha}: "
                f"{output!r}"
            )

        object_type = fields[1]
        if object_type not in {"blob", "tree", "commit", "tag"}:
            raise Incomplete(
                f"unexpected Git object type {object_type!r} for {sha}"
            )

        if not fields[2].isdecimal():
            raise Incomplete(
                f"invalid Git object size in type response for {sha}: "
                f"{fields[2]!r}"
            )

        return object_type

    def object_bytes(self, commit: str, path: str) -> bytes:
        """Read a tree path's blob, distinguishing absence from object read failure."""
        if not isinstance(path, str) or not path.strip():
            raise Violation("PATH_MISSING path=<not-declared>")

        if "\0" in path:
            raise Incomplete(f"invalid NUL byte in Git tree path: {path!r}")

        try:
            path_bytes = path.encode("utf-8", "strict")
        except UnicodeError as exc:
            raise Incomplete(
                f"Git tree path is not valid UTF-8: {path!r}"
            ) from exc

        resolved = self.resolve_commit(commit, f"source commit for {path}")

        # Use a literal pathspec so glob characters, colons, and pathspec magic
        # in a manifest locator cannot change the path being queried.
        pathspec = f":(literal){path}"

        try:
            result = subprocess.run(
                [
                    "git",
                    "ls-tree",
                    "-r",
                    "-z",
                    "--full-tree",
                    resolved,
                    "--",
                    pathspec,
                ],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except (OSError, ValueError) as exc:
            raise Incomplete(
                f"cannot inspect Git tree path {path!r}: {exc}"
            ) from exc

        detail = result.stderr.decode("utf-8", "replace").strip()

        if result.returncode != 0:
            raise Incomplete(
                detail
                or f"git ls-tree failed for {resolved}:{path} "
                   f"({result.returncode})"
            )

        if detail:
            raise Incomplete(
                f"git ls-tree could not inspect {resolved}:{path}: {detail}"
            )

        output = result.stdout

        # A successful query with no records is the positive absence result.
        if not output:
            raise Violation(f"PATH_MISSING path={path}")

        if not output.endswith(b"\0"):
            raise Incomplete(
                f"truncated git ls-tree response for {resolved}:{path}"
            )

        matching_entries: list[tuple[bytes, bytes, bytes]] = []

        for record in output[:-1].split(b"\0"):
            if not record:
                raise Incomplete(
                    f"empty record in git ls-tree response for {resolved}:{path}"
                )

            try:
                metadata, entry_path = record.split(b"\t", 1)
                mode, object_kind, object_oid = metadata.split(b" ", 2)
            except ValueError as exc:
                raise Incomplete(
                    f"malformed git ls-tree record for {resolved}:{path}: "
                    f"{record!r}"
                ) from exc

            if entry_path == path_bytes:
                matching_entries.append((mode, object_kind, object_oid))

        if not matching_entries:
            raise Violation(f"PATH_MISSING path={path}")

        if len(matching_entries) != 1:
            raise Incomplete(
                f"ambiguous duplicate tree entries for {resolved}:{path}"
            )

        _mode, object_kind, object_oid = matching_entries[0]

        if object_kind != b"blob":
            raise Incomplete(
                f"Git tree path exists but is not a blob: "
                f"{resolved}:{path} type={object_kind!r}"
            )

        try:
            oid = object_oid.decode("ascii", "strict")
        except UnicodeError as exc:
            raise Incomplete(
                f"invalid object ID in Git tree entry for {resolved}:{path}"
            ) from exc

        if not HEX40.fullmatch(oid):
            raise Incomplete(
                f"invalid object ID in Git tree entry for {resolved}:{path}: "
                f"{oid!r}"
            )

        # Once ls-tree has established that the path exists, a missing or
        # unreadable blob is an execution/integrity failure, not PATH_MISSING.
        return self.object_bytes_by_oid(oid)

    def object_bytes_by_oid(self, sha: str) -> bytes:
        """Read an existing Git blob by OID; all absent/corrupt reads are incomplete."""
        if not isinstance(sha, str) or not HEX40.fullmatch(sha):
            raise Incomplete(f"invalid Git object SHA for blob read: {sha!r}")

        try:
            result = subprocess.run(
                ["git", "cat-file", "--batch"],
                cwd=self.root,
                input=(sha + "\n").encode("ascii"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except (OSError, ValueError) as exc:
            raise Incomplete(
                f"cannot execute git cat-file --batch for {sha}: {exc}"
            ) from exc

        detail = result.stderr.decode("utf-8", "replace").strip()

        if result.returncode != 0:
            raise Incomplete(
                detail
                or f"git cat-file --batch failed for {sha} "
                   f"({result.returncode})"
            )

        # A corrupt loose object can produce a "missing" batch header together
        # with inflate/unpack errors. Any stderr means the lookup was not clean.
        if detail:
            raise Incomplete(
                f"git cat-file could not read object {sha}: {detail}"
            )

        output = result.stdout
        header_end = output.find(b"\n")
        if header_end < 0:
            raise Incomplete(
                f"missing git cat-file batch header for object {sha}"
            )

        try:
            fields = output[:header_end].decode("ascii", "strict").split()
        except UnicodeError as exc:
            raise Incomplete(
                f"non-ASCII git cat-file batch header for object {sha}"
            ) from exc

        if len(fields) == 2 and fields[0] == sha and fields[1] == "missing":
            raise Incomplete(
                f"Git blob object is absent from the object database: {sha}"
            )

        if len(fields) != 3 or fields[0] != sha:
            raise Incomplete(
                f"unexpected git cat-file batch header for {sha}: "
                f"{output[:header_end]!r}"
            )

        object_type = fields[1]
        if object_type != "blob":
            raise Incomplete(
                f"Git object {sha} is not a blob: {object_type!r}"
            )

        if not fields[2].isdecimal():
            raise Incomplete(
                f"invalid Git blob size for {sha}: {fields[2]!r}"
            )

        size = int(fields[2])
        body_start = header_end + 1
        body_end = body_start + size

        if len(output) != body_end + 1 or output[body_end:body_end + 1] != b"\n":
            raise Incomplete(
                f"truncated or malformed git cat-file batch body for {sha}: "
                f"expected {size} bytes"
            )

        return output[body_start:body_end]

    def historical_blob_exists(
        self,
        commit: str,
        path: str,
        declared_blob: str,
    ) -> bool:
        """Prove a declared blob existed at this path anywhere in reachable history."""
        resolved = self.resolve_commit(commit, "historical reference commit")
        if not path or path.startswith("/") or ".." in Path(path).parts:
            raise Incomplete(f"invalid historical reference path: {path!r}")
        if not HEX40.fullmatch(declared_blob):
            raise Incomplete(
                f"historical reference is not a full Git blob SHA: "
                f"{declared_blob!r}"
            )

        cache_key = (resolved, path, declared_blob)
        cached = self._historical_blob_cache.get(cache_key)
        if cached is not None:
            return cached

        output = self.run(
            "log",
            "--format=%H",
            "--diff-filter=AMR",
            resolved,
            "--",
            path,
        )
        commits = [
            line.strip()
            for line in output.decode("ascii", "strict").splitlines()
            if line.strip()
        ]

        found = False
        for historical_commit in commits:
            if not HEX40.fullmatch(historical_commit):
                raise Incomplete(
                    f"invalid commit in historical path log: "
                    f"{historical_commit!r}"
                )
            spec = f"{historical_commit}:{path}"
            object_type = self.run("cat-file", "-t", spec)
            if object_type.decode("ascii", "strict").strip() != "blob":
                continue
            blob_sha = self.run("rev-parse", "--verify", spec)
            resolved_blob = blob_sha.decode("ascii", "strict").strip()
            if not HEX40.fullmatch(resolved_blob):
                raise Incomplete(
                    f"historical path did not resolve to a full blob SHA: {spec}"
                )
            if resolved_blob == declared_blob:
                found = True
                break

        self._historical_blob_cache[cache_key] = found
        return found

    def has_path(self, commit: str, path: str) -> bool:
        """Test tree membership without turning an expected absent path into an error."""
        resolved = self.resolve_commit(commit)
        result = subprocess.run(
            ["git", "cat-file", "-e", f"{resolved}:{path}"],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        self.run("cat-file", "-e", f"{resolved}^{{commit}}")
        return False

    def first_parent(self, commit: str) -> str | None:
        resolved = self.resolve_commit(commit)
        fields = self.run("rev-list", "--parents", "-n", "1", resolved)
        parts = fields.decode("ascii", "strict").strip().split()
        if len(parts) < 2:
            return None
        if not HEX40.fullmatch(parts[1]):
            raise Incomplete(f"invalid first parent for commit {resolved}")
        return parts[1]

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        a = self.resolve_commit(ancestor, "ancestor commit")
        d = self.resolve_commit(descendant, "descendant commit")
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", a, d],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        if result.returncode == 1:
            return False
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise Incomplete(detail or f"cannot establish ancestry: {a} -> {d}")

    def first_parent_commits(self, older: str, newer: str) -> list[str]:
        old = self.resolve_commit(older, "history start")
        new = self.resolve_commit(newer, "history end")
        if not self.is_ancestor(old, new):
            raise Incomplete(f"history start {old} is not an ancestor of {new}")
        output = self.run(
            "rev-list", "--first-parent", "--reverse", f"{old}..{new}"
        )
        commits = [
            line.strip()
            for line in output.decode("ascii", "strict").splitlines()
            if line.strip()
        ]
        for commit in commits:
            if not HEX40.fullmatch(commit):
                raise Incomplete(
                    f"invalid commit in first-parent history: {commit!r}"
                )
        return commits

    def changed_manifest_paths(self, parent: str, commit: str) -> list[str]:
        output = self.run(
            "diff", "--name-only", "--diff-filter=ACMR",
            parent, commit, "--", MANIFEST_ROOT,
        )
        return sorted(
            path for path in output.decode("utf-8", "strict").splitlines()
            if path.startswith(MANIFEST_ROOT + "/")
            and path.endswith("/manifest.yaml")
        )


def git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def as_mapping(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def pointer_token(key: Any) -> str:
    return str(key).replace("~", "~0").replace("/", "~1")


def walk_declarations(
    node: Any,
    pointer: str = "",
    *,
    manifest_path: str,
    git: Git,
    commit: str,
):
    """Yield blob_sha256 declarations, excluding only valid absent-prompt sentinels."""
    stack = [(pointer, node)]
    while stack:
        ptr, current = stack.pop()
        if isinstance(current, dict):
            for key, value in current.items():
                child = f"{ptr}/{pointer_token(key)}"
                if isinstance(key, str) and BLOB_SHA256_KEY.match(key):
                    if not (
                        key == "executed_prompt_sha256"
                        and is_absent_prompt_snapshot_sentinel(
                            manifest_path, current, git, commit
                        )
                    ):
                        yield child, key, value, current
                stack.append((child, value))
        elif isinstance(current, list):
            for index, value in enumerate(current):
                stack.append((f"{ptr}/{index}", value))


def bind_blob_sha256_path(container: dict, field: str) -> tuple[str | None, str | None]:
    """Find the path bound to a blob_sha256 declaration in its own mapping only."""
    match = BLOB_SHA256_KEY.match(field)
    if not match:
        return None, None

    base = match.group("base").rstrip("_")
    names = [f"{base}_path", f"{base}_file"] if base else []

    for name in names + ["path", "file"]:
        value = container.get(name)
        if nonempty(value):
            return name, value.strip()

    # A bare base key ("root" for "root_blob_sha256") counts only when its
    # value reads as a path, so a description string cannot be mistaken for one.
    value = container.get(base) if base else None
    if nonempty(value) and (
        "/" in value or re.search(r"\.[A-Za-z0-9]{1,8}$", value)
    ):
        return base, value.strip()

    return None, None


def discover_manifests(git: Git, commit: str) -> list[str]:
    names = git.run(
        "ls-tree", "-r", "--name-only", git.resolve_commit(commit)
    ).decode("utf-8", "strict").splitlines()
    return sorted(
        path for path in names
        if path.startswith(MANIFEST_ROOT + "/")
        and path.endswith("/manifest.yaml")
    )


def is_absent_prompt_snapshot_sentinel(
    manifest_path: str,
    container: Any,
    git: Git,
    commit: str,
) -> bool:
    """Recognize only the exact historical AID-2026-261 absent-prompt sentinel."""
    if not (
        manifest_path
        == "14-ai-development/work-items/AID-2026-261/manifest.yaml"
        and isinstance(container, dict)
        and container.get("executed_prompt_snapshot_file")
        == "14-ai-development/work-items/AID-2026-261/prompt-v1.md"
        and container.get("executed_prompt_sha256") == "0" * 64
        and type(container.get("executed_prompt_bytes")) is int
        and container.get("executed_prompt_bytes") == 0
    ):
        return False

    snapshot_path = container["executed_prompt_snapshot_file"]

    # The exception represents an absent path, not an empty real file.
    return not git.has_path(commit, snapshot_path)


def validate_current_prompt_pair(
    container: Any,
    scope: str,
    digest_key: str = "prompt_sha256",
    bytes_key: str = "prompt_bytes",
    allow_digest_only: bool = False,
) -> None:
    """Reject one-sided, mixed, or empty current prompt declarations.

    A digest without a byte count is only legal where the historical
    top-level shape allows it, and then it must be a verifiable digest: an
    unverified digest-only declaration pins nothing and would silently pass.
    """
    if not isinstance(container, dict):
        return

    has_digest = digest_key in container
    has_bytes = bytes_key in container
    if not has_digest and not has_bytes:
        return

    def unverified(value: Any) -> bool:
        return isinstance(value, str) and value.strip().upper() == "NOT_VERIFIED"

    def empty(value: Any) -> bool:
        return value is None or (isinstance(value, str) and not value.strip())

    digest = container.get(digest_key)
    if has_bytes and not has_digest:
        raise Incomplete(f"{scope} declares {bytes_key} without {digest_key}")

    if has_digest and not has_bytes:
        if not allow_digest_only:
            raise Incomplete(
                f"{scope} declares {digest_key} without {bytes_key}"
            )
        if unverified(digest):
            raise Incomplete(
                f"{scope} declares an unverified digest-only {digest_key}: "
                "a digest-only declaration must be a verifiable SHA-256"
            )
        if empty(digest):
            raise Incomplete(f"{scope} declares an empty {digest_key}")
        return

    byte_count = container.get(bytes_key)
    if empty(digest) or empty(byte_count):
        raise Incomplete(
            f"{scope} declares an empty prompt pair ({digest_key}/{bytes_key})"
        )
    if unverified(digest) != unverified(byte_count):
        raise Incomplete(
            f"{scope} has a mixed verified/NOT_VERIFIED prompt pair "
            f"({digest_key}/{bytes_key})"
        )


def extract_manifest_pins(
    manifest_path: str,
    document: dict,
    default_commit: str,
    reference_mode_issues: list[PolicyFinding] | None = None,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
    *,
    git: Git,
) -> PinCollection:
    """Extract supported pins and apply the Owner Option C reference semantics.

    Policy findings are recorded once per related_evidence entry.
    Excluded and invalid pins remain in the returned collection.
    """
    pins: list[Pin] = []
    findings = (
        reference_mode_issues
        if reference_mode_issues is not None
        else []
    )

    def add(
        field: str,
        path: Any,
        declared: Any,
        source_commit: Any = None,
        algorithm: str = "git",
        reference_mode: str = "current",
        excluded: bool = False,
    ) -> None:
        if declared is None or (
            isinstance(declared, str) and not declared.strip()
        ):
            return
        if declared == "NOT_VERIFIED":
            return

        normalized_path = path.strip() if isinstance(path, str) else ""

        if algorithm in {"sha256", "prompt-history-sha256"}:
            if not isinstance(declared, str):
                raise Incomplete(
                    f"invalid SHA-256 declaration for {field}: "
                    f"expected string, got {type(declared).__name__}"
                )
            declared_text = declared.strip()
        elif algorithm in {"bytes", "prompt-history-bytes"}:
            if isinstance(declared, bool) or not isinstance(
                declared, (int, str)
            ):
                declared_text = repr(declared)
            else:
                declared_text = str(declared).strip()
        else:
            declared_text = (
                declared.strip()
                if isinstance(declared, str)
                else repr(declared)
            )

        pins.append(
            Pin(
                manifest=manifest_path,
                field=field,
                path=normalized_path,
                declared=declared_text,
                source_commit=(
                    source_commit.strip()
                    if isinstance(source_commit, str)
                    and source_commit.strip()
                    else default_commit
                ),
                algorithm=algorithm,
                reference_mode=reference_mode,
                excluded=excluded,
            )
        )

    for path_key, digest_key in (
        ("root", "root_blob"),
        ("en_mirror", "en_mirror_blob"),
        ("zh_cn_mirror", "zh_cn_mirror_blob"),
    ):
        if digest_key in document:
            add(
                f"index.{path_key}",
                document.get(path_key),
                document.get(digest_key),
            )

    for index, item in enumerate(
        document.get("gate_a_reconstruction", []) or []
    ):
        if not isinstance(item, dict) or (
            "reconstructed_root_blob" not in item
        ):
            continue

        source = item.get("source_commit") or item.get("commit")

        if not source and nonempty(item.get("note")):
            match = re.search(
                r"\bcommit\s+([0-9a-f]{40})\b",
                item["note"],
            )
            source = match.group(1) if match else None

        add(
            f"gate_a_reconstruction[{index}].root",
            item.get("root"),
            item.get("reconstructed_root_blob"),
            source,
        )

    source_evidence = as_mapping(
        document.get("baseline_and_source_evidence")
    )
    authored_indexes = source_evidence.get(
        "authored_indexes",
        document.get("authored_indexes", []),
    )

    for index, item in enumerate(authored_indexes or []):
        if not isinstance(item, dict):
            continue

        for path_key, digest_key in (
            ("root", "root_blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        ):
            if digest_key in item:
                add(
                    f"authored_indexes[{index}].{path_key}",
                    item.get(path_key),
                    item.get(digest_key),
                    reference_mode="historical",
                )

    for index, item in enumerate(
        document.get("related_evidence", []) or []
    ):
        if not isinstance(item, dict):
            continue

        digest_keys = (
            ("path", "blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        )

        declared_pairs = [
            (path_key, digest_key)
            for path_key, digest_key in digest_keys
            if digest_key in item
        ]

        if not declared_pairs:
            continue

        mode_present = "reference_mode" in item
        mode_value = item.get("reference_mode")

        if not mode_present:
            if allow_missing_reference_mode:
                reference_mode = "current"
            else:
                findings.append(
                    PolicyFinding(
                        manifest=manifest_path,
                        field=f"related_evidence[{index}].reference_mode",
                        reason="missing reference_mode",
                    )
                )
                reference_mode = "invalid"

        elif mode_value not in ("historical", "current"):
            findings.append(
                PolicyFinding(
                    manifest=manifest_path,
                    field=f"related_evidence[{index}].reference_mode",
                    reason=f"invalid reference_mode {mode_value!r}",
                )
            )
            reference_mode = "invalid"

        else:
            reference_mode = mode_value

        for path_key, digest_key in declared_pairs:
            add(
                f"related_evidence[{index}].{path_key}",
                item.get(path_key),
                item.get(digest_key),
                reference_mode=reference_mode,
            )

    if "evidence_blob" in document:
        add(
            "evidence_file",
            document.get("evidence_file"),
            document.get("evidence_blob"),
        )

    if "d_source_blobs" in document:
        source = document.get("d_source_commit")
        entries = document.get("d_source_blobs")

        if isinstance(entries, list):
            for index, entry in enumerate(entries):
                if not isinstance(entry, str) or ":" not in entry:
                    add(
                        f"d_source_blobs[{index}]",
                        "",
                        repr(entry),
                        source,
                    )
                    continue

                name, digest = entry.rsplit(":", 1)

                add(
                    f"d_source_blobs[{index}]",
                    name.strip(),
                    digest.strip(),
                    source,
                )

    def prompt_file(document: dict) -> str:
        explicit = document.get("prompt_file")
        if "prompt_file" in document:
            if not isinstance(explicit, str) or not explicit.strip():
                raise Incomplete(
                    f"invalid prompt_file in {manifest_path}: "
                    "expected a non-empty string"
                )
            return explicit.strip()

        version = document.get("prompt_version")
        if not isinstance(version, str):
            raise Incomplete(
                f"cannot resolve current prompt path in {manifest_path}: "
                "prompt_file and prompt_version are both absent"
            )

        version = version.strip().lower()
        filenames = {
            "v1": "prompt-v1.md",
            "v2": "prompt-v2.md",
        }
        filename = filenames.get(version)
        if filename is None:
            raise Incomplete(
                f"unsupported prompt_version {version!r} "
                f"in {manifest_path}"
            )

        return str(PurePosixPath(manifest_path).parent / filename)

    def add_historical_prompt_pair(
        container: dict,
        scope: str,
        digest_key: str,
        bytes_key: str,
    ) -> None:
        """Check one historical digest/byte pair against the sibling v1 snapshot."""
        has_digest = digest_key in container
        has_bytes = bytes_key in container
        if not has_digest and not has_bytes:
            return

        if has_digest != has_bytes:
            raise Incomplete(
                f"historical prompt declaration must contain both "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )

        digest = container[digest_key]
        byte_count = container[bytes_key]
        digest_unverified = (
            isinstance(digest, str)
            and digest.strip().upper() == "NOT_VERIFIED"
        )
        bytes_unverified = (
            isinstance(byte_count, str)
            and byte_count.strip().upper() == "NOT_VERIFIED"
        )

        if digest_unverified and bytes_unverified:
            return
        if digest_unverified != bytes_unverified:
            raise Incomplete(
                f"historical prompt declaration has mixed verified state: "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )
        if digest is None or byte_count is None:
            raise Incomplete(
                f"historical prompt declaration has an empty pair: "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )
        if isinstance(digest, str) and not digest.strip():
            raise Incomplete(
                f"historical prompt declaration has an empty digest: "
                f"{scope}.{digest_key}"
            )
        if isinstance(byte_count, str) and not byte_count.strip():
            raise Incomplete(
                f"historical prompt declaration has an empty byte count: "
                f"{scope}.{bytes_key}"
            )

        v1_path = str(
            PurePosixPath(prompt_file(container)).parent / "prompt-v1.md"
        )
        add(
            f"{scope}.{digest_key}",
            v1_path,
            digest,
            algorithm="prompt-history-sha256",
        )
        add(
            f"{scope}.{bytes_key}",
            v1_path,
            byte_count,
            algorithm="prompt-history-bytes",
        )

    if not allow_legacy_prompt_pairs:
        validate_current_prompt_pair(
            document,
            f"{manifest_path}: top-level current prompt",
            allow_digest_only=True,
        )

    # Legacy top-level current prompt declaration. This is intentionally
    # distinct from the nested `prompt` mapping used by the ledger model.
    if "prompt_sha256" in document:
        add(
            "prompt.top_level.prompt_file",
            prompt_file(document),
            document.get("prompt_sha256"),
            algorithm="sha256",
        )
    if "prompt_bytes" in document:
        add(
            "prompt.top_level.prompt_file",
            prompt_file(document),
            document.get("prompt_bytes"),
            algorithm="bytes",
        )

    for digest_key, bytes_key in (
        ("prompt_sha256_v1", "prompt_bytes_v1"),
        (
            "prompt_original_payload_sha256",
            "prompt_original_payload_bytes",
        ),
    ):
        add_historical_prompt_pair(
            document,
            "prompt.top_level",
            digest_key,
            bytes_key,
        )

    prompt = as_mapping(document.get("prompt"))
    if not allow_legacy_prompt_pairs:
        validate_current_prompt_pair(
            prompt,
            f"{manifest_path}: nested current prompt",
            allow_digest_only=False,
        )
    if "prompt_sha256" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_sha256"),
            algorithm="sha256",
        )

    if "prompt_bytes" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_bytes"),
            algorithm="bytes",
        )

    for digest_key, bytes_key in (
        ("prompt_sha256_v1", "prompt_bytes_v1"),
        (
            "prompt_original_payload_sha256",
            "prompt_original_payload_bytes",
        ),
    ):
        add_historical_prompt_pair(
            prompt,
            "prompt",
            digest_key,
            bytes_key,
        )

    # Top-level executed-prompt snapshot declarations.
    # These are retained as excluded pins rather than treated as active
    # manifest blob pins.
    if not is_absent_prompt_snapshot_sentinel(
        manifest_path, document, git, default_commit
    ):
        if "executed_prompt_sha256" in document:
            add(
                "executed_prompt_snapshot_file",
                document.get("executed_prompt_snapshot_file"),
                document.get("executed_prompt_sha256"),
                algorithm="sha256",
                reference_mode="current",
            )

        if "executed_prompt_bytes" in document:
            add(
                "executed_prompt_snapshot_file",
                document.get("executed_prompt_snapshot_file"),
                document.get("executed_prompt_bytes"),
                algorithm="bytes",
                reference_mode="current",
            )

    for index, item in enumerate(
        document.get("session_evidence", []) or []
    ):
        if not isinstance(item, dict):
            continue

        field = (
            f"session_evidence[{index}]."
            "executed_prompt_snapshot_file"
        )
        path_key = "executed_prompt_snapshot_file"
        if is_absent_prompt_snapshot_sentinel(
            manifest_path, item, git, default_commit
        ):
            continue
        if not allow_legacy_prompt_pairs:
            validate_current_prompt_pair(
                item,
                f"{manifest_path}: session_evidence[{index}] "
                "executed_prompt_snapshot",
                digest_key="executed_prompt_sha256",
                bytes_key="executed_prompt_bytes",
                allow_digest_only=False,
            )
        if "executed_prompt_sha256" in item:
            add(
                field,
                item.get(path_key),
                item.get("executed_prompt_sha256"),
                algorithm="sha256",
                reference_mode="current",
            )

        if "executed_prompt_bytes" in item:
            add(
                field,
                item.get(path_key),
                item.get("executed_prompt_bytes"),
                algorithm="bytes",
                reference_mode="current",
            )

    return PinCollection(
        pins=pins,
        policy_findings=findings,
    )


def load_manifest_pins(
    git: Git,
    commit: str,
    manifest_path: str,
    reference_mode_issues: list[PolicyFinding] | None = None,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
) -> PinCollection:
    resolved = git.resolve_commit(commit)
    raw = git.object_bytes(resolved, manifest_path)

    try:
        document = yaml.safe_load(raw.decode("utf-8"))
    except (UnicodeError, yaml.YAMLError) as exc:
        raise Incomplete(
            f"cannot parse manifest {manifest_path} at {resolved}: {exc}"
        ) from exc

    if not isinstance(document, dict):
        raise Incomplete(
            f"manifest {manifest_path} at {resolved} is not a YAML mapping"
        )

    return extract_manifest_pins(
        manifest_path,
        document,
        resolved,
        reference_mode_issues=reference_mode_issues,
        allow_missing_reference_mode=allow_missing_reference_mode,
        allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
        git=git,
    )


def read_all_pins(
    git: Git,
    commit: str,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
) -> tuple[list[str], PinCollection]:
    resolved = git.resolve_commit(commit)
    manifests = discover_manifests(git, resolved)

    if not manifests:
        raise Incomplete(f"no manifests found in commit {resolved}")

    pins: list[Pin] = []
    findings: list[PolicyFinding] = []

    for manifest_path in manifests:
        manifest_pins = load_manifest_pins(
            git,
            resolved,
            manifest_path,
            reference_mode_issues=findings,
            allow_missing_reference_mode=allow_missing_reference_mode,
            allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
        )
        pins.extend(manifest_pins)

    return manifests, PinCollection(
        pins=pins,
        policy_findings=findings,
    )


def verify_unpinned_prompt_snapshot_paths(
    git: Git,
    commit: str,
    manifests: list[str],
    findings: list[Finding] | None = None,
) -> tuple[int, int, list[str]]:
    """Verify prompt snapshot paths even when no digest or byte pin is declared.

    A non-empty executed_prompt_snapshot_file is an independent existence
    claim. Only the exact absent-prompt sentinel is exempt. Records with
    usable digest/byte metadata are already checked by the ordinary pin
    verification loop and are not checked twice here.
    """
    missing = 0
    incomplete = 0
    problems: list[str] = []
    findings = findings if findings is not None else []

    for manifest_path in manifests:
        try:
            raw = git.object_bytes(commit, manifest_path)
            document = yaml.safe_load(raw.decode("utf-8"))
        except (UnicodeError, yaml.YAMLError, Incomplete, Violation) as exc:
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: {exc}"
            )
            continue

        if not isinstance(document, dict):
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: "
                "top-level YAML is not a mapping"
            )
            continue

        session_evidence = document.get("session_evidence", []) or []
        if not isinstance(session_evidence, list):
            continue

        for index, item in enumerate(session_evidence):
            if not isinstance(item, dict):
                continue

            if is_absent_prompt_snapshot_sentinel(
                manifest_path, item, git, commit
            ):
                continue

            declared_path = item.get("executed_prompt_snapshot_file")
            if not nonempty(declared_path):
                continue

            has_usable_pin = False
            for key in (
                "executed_prompt_sha256",
                "executed_prompt_bytes",
            ):
                value = item.get(key)
                if value is None:
                    continue
                if isinstance(value, str) and (
                    not value.strip() or value == "NOT_VERIFIED"
                ):
                    continue
                has_usable_pin = True
                break

            # The ordinary pin loop already checks the path for these records.
            if has_usable_pin:
                continue

            path = declared_path.strip()
            field = (
                f"session_evidence[{index}]."
                "executed_prompt_snapshot_file"
            )

            try:
                git.object_bytes(commit, path)
            except Violation:
                missing += 1
                diagnostic = (
                    f"PATH_MISSING prompt_snapshot path={path} "
                    f"field={field}"
                )
                problems.append(diagnostic)
                add_finding(
                    findings,
                    "PATH_MISSING",
                    manifest_path,
                    field,
                    path,
                    "prompt_snapshot",
                    "declared snapshot path does not resolve to a Git blob",
                )
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE prompt_snapshot path={path} "
                    f"field={field}: {exc}"
                )

    return missing, incomplete, problems


def verify_blob_sha256_declarations(
    git: Git,
    commit: str,
    manifests: list[str],
    findings: list[Finding] | None = None,
    classified: list[ClassifiedFinding] | None = None,
) -> tuple[int, int, int, int, int, int, list[str]]:
    """Verify and classify every non-empty blob_sha256 declaration."""
    pins = ok = mismatch = missing = incomplete = unbound = 0
    problems: list[str] = []
    findings = findings if findings is not None else []
    classified = classified if classified is not None else []

    for manifest_path in manifests:
        try:
            raw = git.object_bytes(commit, manifest_path)
            document = yaml.safe_load(raw.decode("utf-8"))
        except (UnicodeError, yaml.YAMLError, Incomplete, Violation) as exc:
            incomplete += 1
            problems.append(f"INCOMPLETE manifest={manifest_path}: {exc}")
            continue

        if not isinstance(document, dict):
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: top-level YAML is not a mapping"
            )
            continue

        for pointer, field, declared_value, container in walk_declarations(
            document,
            manifest_path=manifest_path,
            git=git,
            commit=commit,
        ):
            # Empty/null placeholders are not blob identities.
            if declared_value is None or (
                isinstance(declared_value, str) and not declared_value.strip()
            ):
                continue

            pins += 1
            occurrence_field = ".".join(
                part.replace("~1", "/").replace("~0", "~")
                for part in pointer.lstrip("/").split("/")
                if part
            )

            if isinstance(declared_value, bool) or not isinstance(declared_value, str):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"field={occurrence_field} declared={declared_value!r}: "
                    "declaration is not a string"
                )
                continue

            declared = declared_value.strip()
            _, path = bind_blob_sha256_path(container, field)

            if not path:
                unbound += 1
                classified.append(
                    ClassifiedFinding(
                        manifest=manifest_path,
                        field=occurrence_field,
                        classification="UNRESOLVED",
                        reason="LOCATOR_MISSING",
                        declared=declared or "<not-declared>",
                        actual="<not-queried>",
                        path="",
                        algorithm="sha256",
                    )
                )
                add_finding(
                    findings,
                    "UNBOUND_BLOB_SHA256",
                    manifest_path,
                    occurrence_field,
                    "",
                    "sha256",
                    f"unbound declaration {declared}",
                )
                continue

            if not HEX64.fullmatch(declared):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"field={occurrence_field} path={path}: "
                    f"invalid SHA-256 declaration {declared!r}"
                )
                continue

            try:
                data = git.object_bytes(commit, path)
            except Violation:
                missing += 1
                classified.append(
                    ClassifiedFinding(
                        manifest=manifest_path,
                        field=occurrence_field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path=path,
                        algorithm="sha256",
                    )
                )
                add_finding(
                    findings,
                    "PATH_MISSING",
                    manifest_path,
                    occurrence_field,
                    path,
                    "sha256",
                    f"declared digest {declared}; pinned path is absent",
                )
                continue
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"field={occurrence_field} path={path}: {exc}"
                )
                continue

            actual = hashlib.sha256(data).hexdigest()
            if actual != declared.lower():
                mismatch += 1
                classified.append(
                    ClassifiedFinding(
                        manifest=manifest_path,
                        field=occurrence_field,
                        classification="MISMATCH",
                        reason="DIGEST_MISMATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm="sha256",
                    )
                )
                add_finding(
                    findings,
                    "MISMATCH",
                    manifest_path,
                    occurrence_field,
                    path,
                    "sha256",
                    f"declared={declared} actual={actual}",
                )
            else:
                ok += 1
                classified.append(
                    ClassifiedFinding(
                        manifest=manifest_path,
                        field=occurrence_field,
                        classification="VERIFIED",
                        reason="DIGEST_MATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm="sha256",
                    )
                )

    return pins, ok, mismatch, missing, incomplete, unbound, problems


def pin_map_for_manifest(
    git: Git,
    commit: str,
    manifest_path: str,
) -> dict[tuple[str, str, str, str, str], Pin]:
    # Only used to walk first-parent history: those commits predate the
    # current prompt-pair rule and must stay extractable. The candidate's own
    # declarations are validated strictly by read_all_pins().
    pins = load_manifest_pins(
        git, commit, manifest_path, allow_legacy_prompt_pairs=True
    )
    result: dict[tuple[str, str, str, str, str], Pin] = {}
    for pin in pins:
        if pin.value_identity in result:
            raise Incomplete(
                f"pin identity is not unique at {commit}: "
                f"{pin.manifest}::{pin.field}::{pin.path}::"
                f"{pin.reference_mode}::{pin.algorithm}"
            )
        result[pin.value_identity] = pin
    return result


def parse_ledger(raw: bytes) -> list[LedgerRecord]:
    """Parse legacy six-column and mode-aware seven-column ledger tables."""
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{LEDGER_PATH} is not UTF-8: {exc}") from exc

    lines = content.splitlines()
    headers: list[tuple[int, tuple[str, ...]]] = []

    for index, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = tuple(
            cell.strip().strip("`")
            for cell in line.strip().strip("|").split("|")
        )
        if cells in (LEDGER_HEADER, LEDGER_HEADER_V2):
            headers.append((index, cells))

    if not headers:
        raise Incomplete(
            f"{LEDGER_PATH} has no exact six-column or seven-column ledger header"
        )

    records: list[LedgerRecord] = []
    seen_transitions: set[tuple[tuple[str, str, str, str, str], str]] = set()

    for header_index, header in headers:
        columns = len(header)
        if header_index + 1 >= len(lines) or not LEDGER_SEPARATOR.fullmatch(
            lines[header_index + 1].strip()
        ):
            raise Incomplete(
                f"{LEDGER_PATH}: invalid Markdown table separator "
                f"after line {header_index + 1}"
            )

        separator_cells = [
            cell.strip()
            for cell in lines[header_index + 1].strip().strip("|").split("|")
        ]
        if len(separator_cells) != columns:
            raise Incomplete(
                f"{LEDGER_PATH}: separator must have {columns} columns"
            )

        for line_number in range(header_index + 2, len(lines)):
            stripped = lines[line_number].strip()
            if not stripped:
                break
            if not stripped.startswith("|") or not stripped.endswith("|"):
                break

            cells = [
                cell.strip().strip("`")
                for cell in stripped[1:-1].split("|")
            ]
            if len(cells) != columns or any(not cell for cell in cells):
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"expected {columns} non-empty cells"
                )

            if columns == 6:
                manifest, field, path, previous_pin, new_pin, repin_commit = cells
                reference_mode = "current"
            else:
                (
                    manifest,
                    field,
                    path,
                    reference_mode,
                    previous_pin,
                    new_pin,
                    repin_commit,
                ) = cells
                if reference_mode not in ("historical", "current"):
                    raise Incomplete(
                        f"{LEDGER_PATH}:{line_number + 1}: "
                        f"invalid reference_mode {reference_mode!r}"
                    )

            if manifest.startswith("/") or ".." in Path(manifest).parts:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid manifest path {manifest!r}"
                )
            if path.startswith("/") or ".." in Path(path).parts:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid pinned path {path!r}"
                )
            if not field.strip():
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: field must be non-empty"
                )

            valid_previous = (
                previous_pin.isdigit()
                or bool(HEX40.fullmatch(previous_pin))
                or bool(HEX64.fullmatch(previous_pin))
            )
            valid_new = (
                new_pin.isdigit()
                or bool(HEX40.fullmatch(new_pin))
                or bool(HEX64.fullmatch(new_pin))
            )
            if not valid_previous:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid previous_pin {previous_pin!r}"
                )
            if not valid_new:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid new_pin {new_pin!r}"
                )
            if not HEX40.fullmatch(repin_commit):
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    "repin_commit must be a full lowercase SHA"
                )

            record = LedgerRecord(
                manifest=manifest,
                field=field,
                path=path,
                previous_pin=previous_pin,
                new_pin=new_pin,
                repin_commit=repin_commit,
                reference_mode=reference_mode,
            )

            if record.algorithm == "bytes":
                valid_kind = previous_pin.isdigit() and new_pin.isdigit()
            elif record.algorithm == "sha256":
                valid_kind = bool(HEX64.fullmatch(previous_pin)) and bool(
                    HEX64.fullmatch(new_pin)
                )
            else:
                valid_kind = bool(HEX40.fullmatch(previous_pin)) and bool(
                    HEX40.fullmatch(new_pin)
                )
            if not valid_kind:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: mixed pin kinds in ledger row"
                )

            transition_key = (record.value_identity, record.repin_commit)
            if transition_key in seen_transitions:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    "duplicate ledger transition across ledger tables"
                )
            seen_transitions.add(transition_key)
            records.append(record)

    return records


def pin_value_at(
    git: Git,
    commit: str,
    identity: tuple[str, str, str, str],
    algorithm: str,
) -> str:
    manifest_path, field, path, reference_mode = identity
    # Ledger transitions are historical measurements: a commit that predates
    # the current prompt-pair rule must stay readable, or every later target
    # would be unmeasurable. The candidate's own declarations are still
    # validated strictly by read_all_pins().
    pins = load_manifest_pins(
        git, commit, manifest_path, allow_legacy_prompt_pairs=True
    )
    matches = [
        pin for pin in pins
        if (
            pin.field == field
            and pin.path == path
            and pin.reference_mode == reference_mode
            and pin.algorithm == algorithm
        )
    ]
    if len(matches) != 1:
        raise Incomplete(
            f"cannot uniquely resolve pin identity at {commit}: "
            f"{manifest_path}::{field}::{path}::{reference_mode}::{algorithm} "
            f"(matches={len(matches)})"
        )
    return matches[0].declared


def read_baseline_commit(git: Git, target_commit: str) -> str:
    raw = git.object_bytes(target_commit, BASELINE_PATH)
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{BASELINE_PATH} is not UTF-8: {exc}") from exc
    match = BASELINE_COMMIT_RE.search(content)
    if not match:
        raise Incomplete(
            f"{BASELINE_PATH} does not declare "
            "'Measured against main <full-commit-sha>.'"
        )
    baseline = git.resolve_commit(match.group(1), "manifest pin baseline commit")
    if not git.is_ancestor(baseline, target_commit):
        raise Incomplete(
            f"manifest pin baseline {baseline} is not an ancestor "
            f"of target {target_commit}"
        )
    return baseline


def verify_unledgered_history(
    git: Git,
    baseline_commit: str,
    target_commit: str,
    records: list[LedgerRecord],
    target_mismatch_identities: set[tuple[str, str, str, str, str]],
    findings: list[Finding] | None = None,
) -> list[str]:
    """Check only target-mismatching identities after the committed baseline.

    Ledger rows are still checked against actual transitions. Rows at or before
    the baseline are historical context, not transitions to re-audit.
    """
    baseline = git.resolve_commit(baseline_commit, "manifest pin baseline")
    commits = git.first_parent_commits(baseline, target_commit)

    records_by_transition: dict[
        tuple[tuple[str, str, str, str, str], str], LedgerRecord
    ] = {}
    active_records: dict[
        tuple[tuple[str, str, str, str, str], str], LedgerRecord
    ] = {}
    for record in records:
        repin = git.resolve_commit(record.repin_commit, "ledger repin commit")
        if git.is_ancestor(repin, baseline):
            continue
        key = (record.value_identity, repin)
        if key in records_by_transition:
            raise Incomplete(
                f"duplicate ledger record for "
                f"{record.manifest}::{record.field}::{record.path} "
                f"({record.reference_mode}, {record.algorithm}) at {repin}"
            )
        records_by_transition[key] = record
        active_records[key] = record

    violations: list[str] = []
    findings = findings if findings is not None else []
    scanned_transitions: set[
        tuple[tuple[str, str, str, str, str], str]
    ] = set()

    for commit in commits:
        parent = git.first_parent(commit)
        if parent is None:
            raise Incomplete(f"cannot inspect first parent of history commit {commit}")
        for manifest_path in git.changed_manifest_paths(parent, commit):
            if not git.has_path(parent, manifest_path):
                continue
            if not git.has_path(commit, manifest_path):
                continue
            before = pin_map_for_manifest(git, parent, manifest_path)
            after = pin_map_for_manifest(git, commit, manifest_path)

            for value_identity in sorted(set(before).intersection(after)):
                old_pin = before[value_identity]
                new_pin = after[value_identity]
                if old_pin.declared == new_pin.declared:
                    continue

                transition_key = (value_identity, commit)
                record = records_by_transition.get(transition_key)

                # Changes to unrelated identities are outside this baseline
                # authorization check unless a ledger row explicitly claims them.
                if value_identity not in target_mismatch_identities and record is None:
                    continue

                label = (
                    f"{old_pin.manifest}::{old_pin.field}::{old_pin.path}"
                    f" ({old_pin.reference_mode}, {old_pin.algorithm})"
                )
                if record is None:
                    violations.append(
                        f"VIOLATION unledgered pin transition at {commit}: "
                        f"{label}: {old_pin.declared} -> {new_pin.declared}"
                    )
                    add_finding(
                        findings, "UNLEDGERED_TRANSITION",
                        old_pin.manifest, old_pin.field, old_pin.path,
                        old_pin.algorithm,
                        f"unledgered transition at {commit}",
                    )
                    continue
                if (
                    record.previous_pin != old_pin.declared
                    or record.new_pin != new_pin.declared
                ):
                    violations.append(
                        f"VIOLATION ledger row does not authorize actual "
                        f"transition at {commit}: {label}: "
                        f"actual={old_pin.declared}->{new_pin.declared} "
                        f"ledger={record.previous_pin}->{record.new_pin}"
                    )
                    add_finding(
                        findings, "UNAUTHORIZED_TRANSITION",
                        old_pin.manifest, old_pin.field, old_pin.path,
                        old_pin.algorithm,
                        f"ledger row does not authorize transition at {commit}",
                    )
                    continue
                scanned_transitions.add(transition_key)

    for key, record in active_records.items():
        if key not in scanned_transitions:
            violations.append(
                f"VIOLATION ledger repin is not a matching first-parent "
                f"manifest transition: {record.manifest}::{record.field}::"
                f"{record.path} ({record.reference_mode}, {record.algorithm}) "
                f"at {record.repin_commit}"
            )
            add_finding(
                findings, "NON_MATCHING_REPIN_TRANSITION",
                record.manifest, record.field, record.path,
                record.algorithm,
                f"repin {record.repin_commit} is not a matching first-parent transition",
            )
    return violations


def verify_ledger(
    git: Git,
    target_commit: str,
    target_manifests: list[str],
    target_pins: list[Pin],
    target_mismatch_identities: set[tuple[str, str, str, str, str]],
    allow_missing_ledger: bool = False,
    findings: list[Finding] | None = None,
) -> tuple[list[str], int]:
    """Validate mode-separated ledger chains and prove recorded transitions."""
    findings = findings if findings is not None else []
    resolved_target = git.resolve_commit(target_commit)
    tree_paths = set(
        git.run(
            "ls-tree", "-r", "--name-only", resolved_target
        ).decode("utf-8", "strict").splitlines()
    )
    if BASELINE_PATH not in tree_paths:
        return [], 0
    if LEDGER_PATH not in tree_paths:
        if allow_missing_ledger:
            return [], 0
        raise Incomplete(
            f"{LEDGER_PATH} is absent from commit {resolved_target}; "
            "ledger must be present before pin verification can pass"
        )

    records = parse_ledger(git.object_bytes(resolved_target, LEDGER_PATH))
    grouped: dict[tuple[str, str, str, str, str], list[LedgerRecord]] = defaultdict(list)
    for record in records:
        grouped[record.value_identity].append(record)

    target_pin_map: dict[
        tuple[str, str, str, str, str], list[Pin]
    ] = defaultdict(list)
    for pin in target_pins:
        target_pin_map[pin.value_identity].append(pin)

    baseline_commit = read_baseline_commit(git, resolved_target)

    for value_identity, chain in grouped.items():
        manifest_path, field, path, reference_mode, algorithm = value_identity
        if manifest_path not in target_manifests:
            raise Incomplete(
                f"ledger identity references absent manifest: {manifest_path}"
            )
        previous_new: str | None = None
        for record in chain:
            repin = git.resolve_commit(
                record.repin_commit,
                f"ledger repin_commit for {manifest_path}::{field}",
            )
            parent = git.first_parent(repin)
            if parent is None:
                raise Incomplete(f"repin commit {repin} has no first parent")
            if previous_new is not None and record.previous_pin != previous_new:
                raise Incomplete(
                    f"ledger history discontinuity for "
                    f"{manifest_path}::{field}::{path}::{reference_mode}: "
                    f"expected previous_pin={previous_new}, "
                    f"found {record.previous_pin}"
                )
            parent_value = pin_value_at(git, parent, record.identity, algorithm)
            repin_value = pin_value_at(git, repin, record.identity, algorithm)
            if parent_value != record.previous_pin:
                raise Incomplete(
                    f"ledger previous_pin does not match first parent for "
                    f"{manifest_path}::{field}::{path}::{reference_mode} "
                    f"at {repin}: ledger={record.previous_pin} "
                    f"actual={parent_value}"
                )
            if repin_value != record.new_pin:
                raise Incomplete(
                    f"ledger new_pin does not match repin commit for "
                    f"{manifest_path}::{field}::{path}::{reference_mode} "
                    f"at {repin}: ledger={record.new_pin} "
                    f"actual={repin_value}"
                )
            if not git.is_ancestor(repin, resolved_target):
                findings.append(
                    Finding(
                        "NON_ANCESTOR_REPIN",
                        manifest_path,
                        field,
                        path,
                        algorithm,
                        f"ledger repin commit {repin} is not an ancestor "
                        f"of target {resolved_target}",
                    )
                )
            previous_new = record.new_pin

        latest = chain[-1].new_pin
        target_matches = target_pin_map.get(value_identity, [])
        if len(target_matches) != 1:
            raise Incomplete(
                f"latest ledger identity is not unique in target tree: "
                f"{manifest_path}::{field}::{path}::"
                f"{reference_mode}::{algorithm}"
            )
        if target_matches[0].declared != latest:
            raise Incomplete(
                f"target pin does not equal latest ledger new_pin for "
                f"{manifest_path}::{field}::{path}::{reference_mode}: "
                f"ledger={latest} target={target_matches[0].declared}"
            )

    history_violations = verify_unledgered_history(
        git,
        baseline_commit,
        resolved_target,
        records,
        target_mismatch_identities,
        findings=findings,
    )
    return history_violations, len(records)


def verify_reference_modes(
    git: Git,
    target_commit: str,
    pins: list[Pin],
    issues: list[ReferenceModeIssue],
    mismatch_identities: set[tuple[str, str, str, str, str]] | None = None,
    findings: list[Finding] | None = None,
    classified: list[ClassifiedFinding] | None = None,
) -> tuple[int, int, int, list[str]]:
    """Verify historical pins against blobs in reachable history."""
    import json

    mismatch = 0
    incomplete = 0
    ok = 0
    problems: list[str] = []
    classified = classified if classified is not None else []

    def quoted(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    # Each extraction-layer issue represents exactly one entry-level
    # policy finding. Its individual pins must not generate duplicates.
    for issue in issues:
        mismatch += 1
        evidence = f"reason={quoted(issue.reason)}"

        problems.append(
            "REFERENCE_MODE_MISSING_OR_INVALID "
            f"manifest={quoted(issue.manifest)} "
            f"field={quoted(issue.field)} "
            'scope="policy" '
            f"locator={quoted(issue.field)} "
            'declared="" actual="" '
            f"reason={quoted(issue.reason)} "
            'classification="policy" '
            f'basis={quoted(target_commit)}'
        )

        if findings is not None:
            add_finding(
                findings,
                "REFERENCE_MODE_MISSING_OR_INVALID",
                issue.manifest,
                issue.field,
                issue.field,
                "policy",
                evidence,
            )

    for pin in pins:
        if pin.excluded or pin.reference_mode != "historical":
            continue

        declared = str(pin.declared)
        path = pin.path or ""

        if pin.algorithm != "git":
            incomplete += 1
            evidence = (
                "historical reference_mode requires a Git blob SHA-1 pin"
            )
            problems.append(
                f"INCOMPLETE {pin.field} algorithm={pin.algorithm!r}: "
                "historical reference_mode requires git"
            )
            problems.append(
                f"INCOMPLETE {pin.field} path={pin.path}: "
                f"{evidence}"
            )

            if findings is not None:
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    pin.path or "<not-declared>",
                    pin.algorithm,
                    evidence,
                )
            continue

        if not HEX40.fullmatch(declared):
            incomplete += 1
            evidence = (
                f"invalid historical Git blob declaration "
                f"{pin.declared!r}"
            )
            problems.append(
                f"INCOMPLETE {pin.field} path={pin.path}: "
                f"{evidence}"
            )
            problems.append(
                f"INCOMPLETE {pin.field} algorithm=git "
                f"declared={declared!r}: invalid Git object ID"
            )

            if findings is not None:
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    pin.path or "<not-declared>",
                    pin.algorithm,
                    evidence,
                )
            continue

        if not path:
            classified.append(
                ClassifiedFinding(
                    manifest=pin.manifest,
                    field=pin.field,
                    classification="UNRESOLVED",
                    reason="LOCATOR_MISSING",
                    declared=declared,
                    actual="<not-queried>",
                    path="",
                    algorithm="git",
                )
            )
            mismatch += 1
            if mismatch_identities is not None:
                mismatch_identities.add(pin.value_identity)
            reason = "historical reference has no declared path"
            locator = "<not-declared>"
            problems.append(
                "HISTORICAL_REFERENCE_NOT_FOUND "
                f"manifest={quoted(pin.manifest)} "
                f"field={quoted(pin.field)} "
                'scope="reachable-history" '
                f"locator={quoted(locator)} "
                f"declared={quoted(declared)} "
                'actual="" '
                f"reason={quoted(reason)} "
                'classification="historical" '
                f'basis={quoted(target_commit)}'
            )
            if findings is not None:
                add_finding(
                    findings,
                    "HISTORICAL_REFERENCE_NOT_FOUND",
                    pin.manifest,
                    pin.field,
                    locator,
                    pin.algorithm,
                    f"declared={declared} reason={reason}",
                )
            continue

        try:
            exists = git.historical_blob_exists(
                target_commit, path, declared
            )
        except Incomplete as exc:
            incomplete += 1
            problems.append(
                f"INCOMPLETE {pin.field} path={path}: {exc}"
            )
            if findings is not None:
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path,
                    pin.algorithm,
                    str(exc),
                )
            continue

        if exists:
            ok += 1
            classified.append(
                ClassifiedFinding(
                    manifest=pin.manifest,
                    field=pin.field,
                    classification="VERIFIED",
                    reason="DIGEST_MATCH",
                    declared=declared,
                    actual=declared,
                    path=path,
                    algorithm="git",
                )
            )
            continue

        mismatch += 1
        if mismatch_identities is not None:
            mismatch_identities.add(pin.value_identity)

        reason = (
            "declared blob is not present at the declared path "
            "in reachable history"
        )
        locator = path
        problems.append(
            "HISTORICAL_REFERENCE_NOT_FOUND "
            f"manifest={quoted(pin.manifest)} "
            f"field={quoted(pin.field)} "
            'scope="reachable-history" '
            f"locator={quoted(locator)} "
            f"declared={quoted(declared)} "
            'actual="" '
            f"reason={quoted(reason)} "
            'classification="historical" '
            f'basis={quoted(target_commit)}'
        )
        classified.append(
            ClassifiedFinding(
                manifest=pin.manifest,
                field=pin.field,
                classification="MISMATCH",
                reason="DIGEST_MISMATCH",
                declared=declared,
                actual="not-found-in-reachable-history",
                path=path,
                algorithm="git",
            )
        )
        if findings is not None:
            add_finding(
                findings,
                "HISTORICAL_REFERENCE_NOT_FOUND",
                pin.manifest,
                pin.field,
                locator,
                pin.algorithm,
                (
                    f"declared={declared} "
                    f"reason={reason}"
                ),
            )

    return ok, mismatch, incomplete, problems

@dataclass
class ShapeOccurrenceLedger:
    occurrence_ids: set[tuple[str, str]] = field(default_factory=set)
    duplicate_occurrence_ids: int = 0

    def add(self, manifest: str, structural_field_path: str) -> None:
        identity = (manifest, structural_field_path)
        if identity in self.occurrence_ids:
            self.duplicate_occurrence_ids += 1
        else:
            self.occurrence_ids.add(identity)

    def summary_fields(self) -> list[str]:
        return [
            f"occurrence_ids={len(self.occurrence_ids)}",
            f"duplicate_occurrence_ids={self.duplicate_occurrence_ids}",
        ]


_SHAPE_PATH_ESCAPES = {
    "\\": "\\\\",
    ".": "\\.",
    "[": "\\[",
    "]": "\\]",
}


def structural_path(parts: tuple[str | int, ...]) -> str:
    """Encode mapping keys and list indexes without structural collisions."""
    result = ""
    for part in parts:
        if isinstance(part, int):
            if part < 0:
                raise Violation(f"negative structural list index: {part}")
            result += f"[{part}]"
            continue
        if not isinstance(part, str):
            raise Violation(
                f"unsupported structural mapping key type: {type(part).__name__}"
            )
        escaped = "".join(
            _SHAPE_PATH_ESCAPES.get(char, char)
            for char in part
        )
        if result:
            result += "."
        result += escaped
    return result


def _shape_walk(
    document: Any,
):
    """Yield (path, parent, key_or_index, value) for every child occurrence."""
    active: set[int] = set()

    def visit(node: Any, parts: tuple[str | int, ...]):
        if isinstance(node, dict):
            identity = id(node)
            if identity in active:
                raise Violation("recursive YAML mapping alias is not supported")
            active.add(identity)
            try:
                for key, value in node.items():
                    if not isinstance(key, str):
                        raise Violation(
                            "non-string YAML mapping keys are not supported "
                            "in shape structural paths"
                        )
                    child_parts = parts + (key,)
                    yield (
                        structural_path(child_parts),
                        node,
                        key,
                        value,
                    )
                    yield from visit(value, child_parts)
            finally:
                active.remove(identity)
        elif isinstance(node, list):
            identity = id(node)
            if identity in active:
                raise Violation("recursive YAML list alias is not supported")
            active.add(identity)
            try:
                for item_index, value in enumerate(node):
                    child_parts = parts + (item_index,)
                    yield (
                        structural_path(child_parts),
                        node,
                        item_index,
                        value,
                    )
                    yield from visit(value, child_parts)
            finally:
                active.remove(identity)

    yield from visit(document, ())


@dataclass
class ShapeDiscoveryResult:
    counts: dict[str, int]
    documents: dict[str, Any]
    base_documents: dict[str, Any]
    candidates: list[Any]
    registration_issues: list[Any] = field(default_factory=list)


@dataclass
class ShapeVerificationResult:
    findings: list[ClassifiedFinding]
    diagnostics: list[str]
    occurrence_ledger: ShapeOccurrenceLedger
    sentinel_instances: int
    sentinel_suppressed_instances: int
    incomplete: int
    violations: int


def _shape_candidate_container(
    document: Any,
    candidate: Any,
) -> tuple[Any | None, str | int | None]:
    target = candidate.field
    for path, container, key, _value in _shape_walk(document):
        if path == target:
            return container, key
    return None, None


def _shape_candidate_locator(
    document: Any,
    candidate: Any,
) -> tuple[str | None, str | None]:
    container, field_tail = _shape_candidate_container(document, candidate)
    if not isinstance(container, dict) or not isinstance(field_tail, str):
        return None, "LOCATOR_MISSING"

    base = re.sub(
        r"(?:_blob)?_sha256(?:_(?:lf|crlf))?$",
        "",
        field_tail,
    )

    def valid_locator(value: Any) -> bool:
        if not isinstance(value, str) or not value or value != value.strip():
            return False
        if value.startswith("/") or "\\" in value:
            return False
        if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value):
            return False
        if any(part == ".." for part in value.split("/")):
            return False
        return True

    def resolve_level(keys: list[str]) -> tuple[str | None, str | None, bool]:
        declared = [key for key in keys if key in container]
        if not declared:
            return None, None, False
        if len(declared) != 1:
            return None, "LOCATOR_UNRESOLVED", True
        value = container[declared[0]]
        if not valid_locator(value):
            return None, "LOCATOR_UNRESOLVED", True
        return value, None, True

    specific_keys = [f"{base}_path", f"{base}_file"]
    locator, reason, declared = resolve_level(specific_keys)
    if declared:
        return locator, reason

    generic_keys = ["path", "file"]
    locator, reason, declared = resolve_level(generic_keys)
    if declared:
        return locator, reason

    checked_keys = set(specific_keys + generic_keys)
    sibling_keys = [
        key
        for key in container
        if isinstance(key, str)
        and key not in checked_keys
        and (key.endswith("_path") or key.endswith("_file"))
    ]
    locator, reason, declared = resolve_level(sibling_keys)
    if declared:
        return locator, reason

    return None, "LOCATOR_MISSING"


def _shape_value_at_path(document: Any, target: str) -> Any:
    for path, _container, _key, value in _shape_walk(document):
        if path == target:
            return value
    return None


def collect_shape_candidates(
    git: Git,
    commit: str,
    base_commit: str,
    manifests: list[str],
) -> ShapeDiscoveryResult:
    counts = {
        "candidate_instances": 0,
        "discovered_occurrences": 0,
        "mapping_hex_instances": 0,
        "list_scalar_hex_instances": 0,
        "sentinel_instances": 0,
        "malformed_registration_instances": 0,
    }
    documents: dict[str, Any] = {}
    base_documents: dict[str, Any] = {}
    all_candidates: list[Any] = []
    all_registration_issues: list[Any] = []

    for manifest_path in manifests:
        candidate_bytes = git.object_bytes(commit, manifest_path)
        try:
            text = candidate_bytes.decode("utf-8")
            list(iter_document_scalars(text))
            document = yaml.safe_load(text)
        except (UnicodeDecodeError, yaml.YAMLError) as exc:
            raise Incomplete(
                f"cannot decode or parse candidate manifest "
                f"{manifest_path}: {exc}"
            ) from exc

        documents[manifest_path] = document

        try:
            base_bytes = git.object_bytes(base_commit, manifest_path)
        except Violation:
            # object_bytes raises Violation only when ls-tree completed
            # successfully and the exact path has no tree entry.
            # Corrupt trees, missing/corrupt referenced blobs, and Git
            # execution failures propagate as Incomplete.
            base_bytes = None

        if base_bytes is None:
            base_document = None
        else:
            try:
                base_text = base_bytes.decode("utf-8")
                list(iter_document_scalars(base_text))
                base_document = yaml.safe_load(base_text)
            except (UnicodeDecodeError, yaml.YAMLError) as exc:
                raise Incomplete(
                    f"cannot decode or parse trusted base manifest "
                    f"{manifest_path}: {exc}"
                ) from exc


        base_documents[manifest_path] = base_document

        candidates = discover_candidates(
            document,
            manifest_path,
            base_document=base_document,
            raw_text=text,
        )
        all_candidates.extend(candidates)

        for candidate in candidates:
            if candidate.category == "mapping_hex":
                counts["mapping_hex_instances"] += 1
            elif candidate.category == "list_scalar_hex":
                counts["list_scalar_hex_instances"] += 1
            elif candidate.category == "sentinel":
                counts["sentinel_instances"] += 1

        issues = validate_registrations(
            document,
            manifest_path,
            candidates,
        )
        all_registration_issues.extend(issues)
        counts["malformed_registration_instances"] += len(issues)

    counts["discovered_occurrences"] = (
        counts["mapping_hex_instances"]
        + counts["list_scalar_hex_instances"]
        + counts["sentinel_instances"]
    )
    counts["candidate_instances"] = (
        counts["discovered_occurrences"]
        + counts["malformed_registration_instances"]
    )

    return ShapeDiscoveryResult(
        counts=counts,
        documents=documents,
        base_documents=base_documents,
        candidates=all_candidates,
        registration_issues=all_registration_issues,
    )


def verify_shape_candidate(
    git: Git,
    commit: str,
    document: Any,
    candidate: Any,
) -> ClassifiedFinding | None:
    declared = str(candidate.value)
    field = candidate.field

    if candidate.category == "sentinel":
        return None

    normalized_declared = declared.lower()

    if HEX40.fullmatch(normalized_declared):
        object_type = git.object_type(normalized_declared)
        if object_type is None:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason="GIT_OBJECT_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm="git",
                object_type="not_queried",
            )

        if object_type != "blob":
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="NON_BLOB",
                reason="NON_BLOB_OBJECT",
                declared=declared,
                actual="<not-applicable>",
                path="",
                algorithm="git",
                object_type=object_type,
            )

        data = git.object_bytes_by_oid(normalized_declared)
        actual = git_blob_sha(data)
        classification = (
            "VERIFIED" if actual == normalized_declared else "MISMATCH"
        )
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification=classification,
            reason=(
                "DIGEST_MATCH"
                if classification == "VERIFIED"
                else "DIGEST_MISMATCH"
            ),
            declared=declared,
            actual=actual,
            path="",
            algorithm="git",
            object_type=object_type,
        )

    if HEX64.fullmatch(normalized_declared):
        locator, locator_reason = _shape_candidate_locator(
            document,
            candidate,
        )
        if locator is None:
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="UNRESOLVED",
                reason=locator_reason or "LOCATOR_MISSING",
                declared=declared,
                actual="<not-queried>",
                path="",
                algorithm="sha256",
                object_type="not_queried",
            )

        try:
            data = git.object_bytes(commit, locator)
        except Violation:
            # object_bytes raises Violation only for a confirmed absent
            # path in a successfully inspected commit tree.
            # Any Git/tree/blob read failure propagates as Incomplete.
            return ClassifiedFinding(
                manifest=candidate.manifest,
                field=field,
                classification="PATH_MISSING",
                reason="PATH_ABSENT",
                declared=declared,
                actual="<not-queried>",
                path=locator,
                algorithm="sha256",
                object_type="not_queried",
            )

        actual = hashlib.sha256(data).hexdigest()
        classification = (
            "VERIFIED" if actual == normalized_declared else "MISMATCH"
        )
        return ClassifiedFinding(
            manifest=candidate.manifest,
            field=field,
            classification=classification,
            reason=(
                "DIGEST_MATCH"
                if classification == "VERIFIED"
                else "DIGEST_MISMATCH"
            ),
            declared=declared,
            actual=actual,
            path=locator,
            algorithm="sha256",
            object_type="not_queried",
        )


    raise Incomplete(
        f"discovered shape candidate has an unsupported digest: "
        f"{candidate.manifest} field={candidate.field}"
    )


def verify_shape_candidates(
    git: Git,
    commit: str,
    discovery: ShapeDiscoveryResult,
) -> ShapeVerificationResult:
    findings: list[ClassifiedFinding] = []
    diagnostics: list[str] = []
    occurrence_ledger = ShapeOccurrenceLedger()
    sentinel_instances = 0
    sentinel_suppressed_instances = 0
    incomplete = 0
    violations = 0

    for candidate in discovery.candidates:
        if candidate.category == "sentinel":
            sentinel_instances += 1
            base_document = discovery.base_documents.get(candidate.manifest)
            base_value = (
                _shape_value_at_path(base_document, candidate.field)
                if base_document is not None
                else None
            )
            base_declared = (
                str(base_value) if base_value is not None else ""
            )
            normalized_base = base_declared.lower()

            if HEX40.fullmatch(normalized_base):
                algorithm = "git"
            elif HEX64.fullmatch(normalized_base):
                algorithm = "sha256"
            else:
                sentinel_suppressed_instances += 1
                continue

            finding = ClassifiedFinding(
                manifest=candidate.manifest,
                field=candidate.field,
                classification="UNRESOLVED",
                reason="DECLARED_NOT_VERIFIED",
                declared=base_declared,
                actual="<not-queried>",
                path="",
                algorithm=algorithm,
                object_type="not_queried",
            )
            findings.append(finding)
            occurrence_ledger.add(finding.manifest, finding.field)
            diagnostics.append(finding.render_line())
            violations += 1
            continue

        document = discovery.documents[candidate.manifest]
        finding = verify_shape_candidate(
            git,
            commit,
            document,
            candidate,
        )
        if finding is None:
            raise Incomplete(
                f"shape candidate was not classified: "
                f"{candidate.manifest} field={candidate.field}"
            )

        findings.append(finding)
        occurrence_ledger.add(finding.manifest, finding.field)

        if finding.classification != "VERIFIED":
            diagnostics.append(finding.render_line())

        if finding.classification in {
            "MISMATCH",
            "PATH_MISSING",
            "UNRESOLVED",
            "NON_BLOB",
            "UNCLASSIFIED",
        }:
            violations += 1

    for issue in discovery.registration_issues:
        finding = ClassifiedFinding(
            manifest=issue.manifest,
            field=issue.field,
            classification="UNCLASSIFIED",
            reason=issue.reason,
            declared=issue.pin_id,
            actual="<not-queried>",
            path="",
            algorithm="registration",
            object_type="not_queried",
        )
        findings.append(finding)
        occurrence_ledger.add(finding.manifest, finding.field)
        diagnostics.append(finding.render_line())
        violations += 1

    expected = (
        discovery.counts["candidate_instances"]
        - sentinel_suppressed_instances
    )
    if len(findings) != expected:
        raise Incomplete(
            "shape candidate accounting mismatch: "
            f"candidates={expected} findings={len(findings)}"
        )

    return ShapeVerificationResult(
        findings=findings,
        diagnostics=diagnostics,
        occurrence_ledger=occurrence_ledger,
        sentinel_instances=sentinel_instances,
        sentinel_suppressed_instances=sentinel_suppressed_instances,
        incomplete=incomplete,
        violations=violations,
    )

def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
    findings: list[Finding] | None = None,
    *,
    discovery: str = "off",
    shape_base: str | None = None,
) -> int:
    import json

    git = Git(root)
    findings = findings if findings is not None else []
    classified: list[ClassifiedFinding] = []
    integrity = Integrity()
    tally = Tally()

    resolved = git.resolve_commit(commit, "candidate commit")

    manifests, pin_collection = read_all_pins(
        git,
        resolved,
        allow_missing_reference_mode=allow_missing_reference_mode,
        allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
    )
    pins_list = pin_collection
    reference_mode_issues = pin_collection.policy_findings

    ok = mismatch = missing = incomplete = 0
    excluded = 0
    invalid = 0
    unbound = 0

    problems: list[str] = []
    mismatch_identities: set[tuple[str, str, str, str, str]] = set()

    pins = len(pins_list)
    pins_checked = 0

    def quoted(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    (
        historical_ok,
        historical_mismatch,
        historical_incomplete,
        historical_problems,
    ) = verify_reference_modes(
        git,
        resolved,
        pin_collection,
        reference_mode_issues,
        mismatch_identities,
        findings,
        classified=classified,
    )

    ok += historical_ok
    mismatch += historical_mismatch
    incomplete += historical_incomplete
    problems.extend(historical_problems)

    for pin in pins_list:
        if pin.excluded:
            excluded += 1
            continue

        if pin.reference_mode == "invalid":
            invalid += 1
            continue

        if pin.reference_mode == "historical":
            pins_checked += 1
            continue

        pins_checked += 1

        declared = str(pin.declared)
        path = pin.path or ""
        kind = pin.field
        algorithm = pin.algorithm

        is_related_evidence = kind.startswith("related_evidence[")

        if algorithm in {"bytes", "prompt-history-bytes"}:
            if not declared or not re.fullmatch(r"[0-9]+", declared):
                incomplete += 1
                evidence = (
                    f"invalid byte-count declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid byte-count declaration"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        elif algorithm in {"sha256", "prompt-history-sha256"}:
            if not HEX64.fullmatch(declared):
                incomplete += 1
                evidence = (
                    f"invalid SHA-256 declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid SHA-256 declaration"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        elif algorithm == "git":
            if not HEX40.fullmatch(declared):
                incomplete += 1
                evidence = (
                    f"invalid Git blob declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid Git object ID"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        else:
            incomplete += 1
            evidence = (
                f"invalid Git blob declaration {declared!r}"
            )
            problems.append(
                f"INCOMPLETE {kind} algorithm={algorithm!r}: "
                "unsupported algorithm"
            )
            add_finding(
                findings,
                "INCOMPLETE",
                pin.manifest,
                pin.field,
                path or "<not-declared>",
                algorithm,
                evidence,
            )
            continue

        if algorithm == "git":
            try:
                object_type = git.object_type(declared)
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind} declared={declared}: {exc}"
                )
                continue

            if object_type in {"commit", "tree", "tag"}:
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="NON_BLOB",
                        reason="NON_BLOB_OBJECT",
                        declared=declared,
                        actual="<not-applicable>",
                        path=path,
                        object_type=object_type,
                        algorithm=algorithm,
                    )
                )
                continue

        if not path:
            if is_related_evidence:
                mismatch += 1
                mismatch_identities.add(pin.value_identity)

                evidence = (
                    "current reference has no declared path"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    'locator="<not-declared>" '
                    f"declared={quoted(declared)} "
                    'actual="" '
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="UNRESOLVED",
                        reason="LOCATOR_MISSING",
                        declared=declared,
                        actual="<not-queried>",
                        path="",
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    "<not-declared>",
                    algorithm,
                    evidence,
                )
            else:
                missing += 1
                problems.append(
                    f"PATH_MISSING {kind} path=<not-declared> "
                    f"declared={declared}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path="",
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "PATH_MISSING",
                    pin.manifest,
                    pin.field,
                    "<not-declared>",
                    algorithm,
                    f"declared={declared}",
                )
            continue

        try:
            data = git.object_bytes(pin.source_commit, path)

        except Violation as exc:
            if is_related_evidence:
                mismatch += 1
                mismatch_identities.add(pin.value_identity)

                evidence = (
                    "declared path is absent from candidate tree"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    f"locator={quoted(path)} "
                    f"declared={quoted(declared)} "
                    'actual="" '
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    evidence,
                )
            else:
                missing += 1
                problems.append(
                    f"{exc}; declared={declared}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "PATH_MISSING",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    f"{exc}; declared={declared}",
                )
            continue

        except Incomplete as exc:
            incomplete += 1
            problems.append(
                f"INCOMPLETE {kind} path={path}: {exc}"
            )
            add_finding(
                findings,
                "INCOMPLETE",
                pin.manifest,
                pin.field,
                path,
                algorithm,
                str(exc),
            )
            continue

        if algorithm in {"sha256", "prompt-history-sha256"}:
            actual = hashlib.sha256(data).hexdigest()
        elif algorithm in {"bytes", "prompt-history-bytes"}:
            actual = str(len(data))
        else:
            actual = git_blob_sha(data)

        if actual != declared.lower():
            mismatch += 1
            if algorithm not in HISTORICAL_PROMPT_ALGORITHMS:
                mismatch_identities.add(pin.value_identity)

            if is_related_evidence:
                evidence = (
                    "current reference does not match candidate bytes"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    f"locator={quoted(path)} "
                    f"declared={quoted(declared)} "
                    f"actual={quoted(actual)} "
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="MISMATCH",
                        reason="DIGEST_MISMATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    (
                        f"declared={declared} actual={actual}; "
                        f"reason={evidence}"
                    ),
                )
            else:
                problems.append(
                    f"MISMATCH {kind} path={path} "
                    f"declared={declared} actual={actual}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="MISMATCH",
                        reason="DIGEST_MISMATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    f"declared={declared} actual={actual}",
                )
        else:
            ok += 1
            classified.append(
                ClassifiedFinding(
                    manifest=pin.manifest,
                    field=pin.field,
                    classification="VERIFIED",
                    reason="DIGEST_MATCH",
                    declared=declared,
                    actual=actual,
                    path=path,
                    algorithm=algorithm,
                )
            )

    (
        snapshot_missing,
        snapshot_incomplete,
        snapshot_problems,
    ) = verify_unpinned_prompt_snapshot_paths(
        git,
        resolved,
        manifests,
        findings=findings,
    )

    missing += snapshot_missing
    incomplete += snapshot_incomplete
    problems.extend(snapshot_problems)

    (
        blob_pins,
        blob_ok,
        blob_mismatch,
        blob_missing,
        blob_incomplete,
        blob_unbound,
        blob_problems,
    ) = verify_blob_sha256_declarations(
        git,
        resolved,
        manifests,
        findings=findings,
        classified=classified,
    )

    pins += blob_pins
    ok += blob_ok
    mismatch += blob_mismatch
    missing += blob_missing
    incomplete += blob_incomplete
    unbound += blob_unbound
    problems.extend(blob_problems)

    # Blob declarations have no excluded/invalid reference-mode state.
    # The population identity includes them in pins_checked.
    pins_checked = pins - excluded - invalid

    ledger_records: int | None = None
    ledger_violations_count = 0
    try:
        ledger_violations, ledger_records = verify_ledger(
            git,
            resolved,
            manifests,
            pins_list,
            mismatch_identities,
            allow_missing_ledger=allow_missing_ledger,
            findings=findings,
        )
        ledger_violations_count += len(ledger_violations)
        problems.extend(ledger_violations)

    except Violation as exc:
        ledger_violations_count += 1
        problems.append(f"VIOLATION ledger={LEDGER_PATH}: {exc}")
    except Incomplete as exc:
        incomplete += 1
        problems.append(
            f"INCOMPLETE ledger={LEDGER_PATH}: {exc}"
        )

    for finding in classified:
        integrity.add_occurrence(
            finding.manifest,
            finding.field,
            finding.algorithm,
        )
        tally.add(finding)

    pins_total = pins
    pins_checked = pins_total - excluded - invalid
    if pins_checked < 0:
        raise Violation(
            "pin accounting underflow: "
            f"pins={pins_total} excluded={excluded} invalid={invalid}"
        )

    phase1_classified_count = len(classified)
    shape_counts = None
    shape_result = None

    if discovery == "shape":
        if not shape_base:
            raise Incomplete(
                "--discovery=shape requires a trusted --shape-base commit"
            )

        shape_discovery = collect_shape_candidates(
            git,
            resolved,
            shape_base,
            manifests,
        )
        shape_counts = shape_discovery.counts

        shape_result = verify_shape_candidates(
            git,
            resolved,
            shape_discovery,
        )
        classified.extend(shape_result.findings)

        shape_tally = Tally()
        for finding in shape_result.findings:
            shape_tally.add(finding)

        six_classification_total = (
            shape_tally.verified
            + shape_tally.mismatch
            + shape_tally.path_missing
            + shape_tally.unresolved
            + shape_tally.non_blob
            + shape_tally.unclassified
        )
        source_occurrence_total = (
            shape_counts["mapping_hex_instances"]
            + shape_counts["list_scalar_hex_instances"]
            + shape_counts["sentinel_instances"]
            + shape_counts["malformed_registration_instances"]
        )

        accounted_instances = (
            shape_counts["candidate_instances"]
            - shape_result.sentinel_suppressed_instances
        )

        if not (
            accounted_instances == six_classification_total
            and accounted_instances == source_occurrence_total
            and len(shape_result.findings) == accounted_instances
        ):
            raise Incomplete(
                "shape occurrence conservation failed: "
                f"candidate_instances={shape_counts['candidate_instances']} "
                f"sentinel_suppressed_instances="
                f"{shape_result.sentinel_suppressed_instances} "
                f"six_classification_total={six_classification_total} "
                f"source_occurrence_total={source_occurrence_total} "
                f"findings={len(shape_result.findings)}"
            )

    integrity.silent = pins_checked - phase1_classified_count
    if integrity.silent < 0:
        raise Violation(
            "classification accounting overflow: "
            f"pins_checked={pins_checked} "
            f"classified={phase1_classified_count}"
        )
    integrity.unclassified = tally.unclassified

    duplicate_messages = check_occurrence_identity(
        classified[:phase1_classified_count]
    )
    integrity.duplicate_classifications = len(duplicate_messages)

    if verbose:
        print(
            f"main={resolved} manifests={len(manifests)} pins={pins} "
            f"ok={ok} mismatch={mismatch} path_missing={missing} "
            f"incomplete={incomplete} unbound={unbound} "
            f"excluded={excluded} invalid={invalid} "
            f"pins_checked={pins_checked}"
        )

        if ledger_records is not None:
            print(f"ledger_records={ledger_records}")
        print("sixclass: " + " ".join(tally.summary_fields()))
        print(
            f"conservation_classifications={tally.candidate_instances}="
            f"{tally.verified}+{tally.mismatch}+{tally.path_missing}+"
            f"{tally.unresolved}+{tally.non_blob}+{tally.unclassified} "
            f"pins_total={pins_total} pins_checked={pins_checked} "
            f"candidate_instances_equals_pins_checked="
            f"{tally.candidate_instances == pins_checked}"
        )
        if discovery == "shape":
            shape_tally = Tally()
            for finding in shape_result.findings:
                shape_tally.add(finding)

            classified_occurrences = (
                shape_tally.verified
                + shape_tally.mismatch
                + shape_tally.path_missing
                + shape_tally.unresolved
                + shape_tally.non_blob
                + shape_tally.unclassified
            )
            accounted_instances = (
                shape_counts["candidate_instances"]
                - shape_result.sentinel_suppressed_instances
            )
            unaccounted_occurrences = (
                accounted_instances - classified_occurrences
            )
            shape_conservation_holds = (
                unaccounted_occurrences == 0
                and accounted_instances
                == shape_counts["mapping_hex_instances"]
                + shape_counts["list_scalar_hex_instances"]
                + shape_counts["sentinel_instances"]
                - shape_result.sentinel_suppressed_instances
                + shape_counts["malformed_registration_instances"]
                and accounted_instances == classified_occurrences
            )

            print(
                "conservation_occurrences="
                f"candidate_instances={shape_counts['candidate_instances']} "
                f"discovered_occurrences={shape_counts['discovered_occurrences']} "
                f"classified_occurrences={classified_occurrences} "
                f"mapping_hex_instances={shape_counts['mapping_hex_instances']} "
                f"list_scalar_hex_instances={shape_counts['list_scalar_hex_instances']} "
                f"sentinel_instances={shape_result.sentinel_instances} "
                f"sentinel_suppressed_instances={shape_result.sentinel_suppressed_instances} "
                f"malformed_registration_instances={shape_counts['malformed_registration_instances']} "
                "shape_classified="
                f"verified={shape_tally.verified}+"
                f"mismatch={shape_tally.mismatch}+"
                f"path_missing={shape_tally.path_missing}+"
                f"unresolved={shape_tally.unresolved}+"
                f"non_blob={shape_tally.non_blob}+"
                f"unclassified={shape_tally.unclassified} "
                f"unaccounted_occurrences={unaccounted_occurrences} "
                f"shape_conservation_holds={shape_conservation_holds}"
            )

            print(
                "shape_occurrence_ledger: "
                + " ".join(shape_result.occurrence_ledger.summary_fields())
            )
            for diagnostic in shape_result.diagnostics:
                print(diagnostic)
        else:
            print("conservation_occurrences=NOT_APPLICABLE_PHASE_ONE")

        print("integrity: " + " ".join(integrity.summary_fields()))
        print(f"ledger_violations={ledger_violations_count}")
        for finding in classified:
            if finding.classification != "VERIFIED":
                print(finding.render_line())

        for problem in problems:
            if problem.startswith(("MISMATCH ", "UNBOUND_BLOB_SHA256 ")):
                continue
            if problem.startswith("PATH_MISSING "):
                if not problem.startswith("PATH_MISSING prompt_snapshot "):
                    continue

            # Ordinary PATH_MISSING pin findings have already been
            # rendered through `classified`. Unpinned prompt snapshot
            # existence findings are independent of the pin ledger and
            # must remain visible through this problems output path.
            print(problem)

    has_violation = (
        mismatch > 0
        or missing > 0
        or unbound > 0
        or tally.unresolved > 0
        or tally.unclassified > 0
        or (shape_result is not None and shape_result.violations > 0)
        or ledger_violations_count > 0
        or any(
            problem.startswith("VIOLATION ")
            for problem in problems
        )
    )

    if incomplete:
        return 2

    if has_violation:
        return 1

    return 0


def scan_failure_set(
    root: Path,
    commit: str,
    allow_legacy_prompt_pairs: bool = False,
) -> list[Failure]:
    """Measure one commit and return structured, stable-key findings."""
    findings: list[Finding] = []
    status = verify(
        root,
        commit,
        verbose=False,
        allow_missing_ledger=False,
        allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
        findings=findings,
    )
    if status == 2:
        raise Incomplete(f"cannot completely measure manifest pins at {commit}")
    return [finding.as_failure() for finding in findings]


def diff_failure_sets(root: Path, base_ref: str, candidate_ref: str) -> int:
    try:
        git = Git(root)
        base = git.resolve_commit(base_ref, "diff base commit")
        candidate = git.resolve_commit(candidate_ref, "candidate commit")

        # The base side of a differential scan is a base measurement: a
        # pre-existing legacy prompt declaration there must not stop the scan.
        base_failures = scan_failure_set(
            root, base, allow_legacy_prompt_pairs=True
        )
        candidate_failures = scan_failure_set(root, candidate)

        new_failures = compare_failure_sets(base_failures, candidate_failures)
        for failure in new_failures:
            print(
                "NEW: "
                + json.dumps(
                    failure.to_dict(),
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        return 1 if new_failures else 0
    except (FailureSetError, Incomplete) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument(
        "--commit",
        required=True,
        help="Commit to measure; when --diff-base is set, this is the candidate.",
    )
    parser.add_argument(
        "--diff-base",
        help="Compare structured findings at this base commit against --commit.",
    )
    parser.add_argument(
        "--allow-missing-ledger",
        action="store_true",
        help="Allow a pre-ledger base measurement to omit the ledger; "
             "never use for candidate verification. This option is forbidden "
             "with --diff-base because both sides of a differential scan must "
             "have complete ledger evidence.",
    )
    parser.add_argument(
        "--allow-missing-reference-mode",
        action="store_true",
        help="Treat an absent related_evidence.reference_mode as legacy "
             "current mode for base measurement only; invalid values still fail.",
    )
    parser.add_argument(
        "--allow-legacy-prompt-pairs",
        action="store_true",
        help="Allow historical prompt-pair inconsistencies when measuring a "
             "base tree; never use for candidate verification. This option is "
             "forbidden with --diff-base because a differential scan already "
             "measures its base side in legacy mode and its candidate side "
             "strictly.",
    )
    parser.add_argument(
        "--discovery",
        choices=("off", "shape"),
        default="off",
    )
    parser.add_argument(
        "--shape-base",
        help="Trusted PR base commit used for sentinel comparison in --discovery=shape.",
    )
    args = parser.parse_args(argv)

    if args.discovery == "shape" and not args.shape_base:
        parser.error("--discovery=shape requires --shape-base")

    if args.discovery == "off" and args.shape_base:
        parser.error("--shape-base requires --discovery=shape")

    if args.diff_base and args.discovery == "shape":
        parser.error(
            "--diff-base cannot be combined with --discovery=shape"
        )

    if args.diff_base and args.allow_missing_ledger:
        parser.error(
            "--diff-base cannot be combined with --allow-missing-ledger: "
            "both base and candidate scans must have complete ledger evidence"
        )

    if args.diff_base and args.allow_legacy_prompt_pairs:
        parser.error(
            "--diff-base cannot be combined with --allow-legacy-prompt-pairs: "
            "the candidate side of a differential scan must stay strict"
        )

    try:
        git = Git(args.root)
        commit = git.resolve_commit(args.commit, "candidate commit")
        if args.diff_base:
            return diff_failure_sets(args.root, args.diff_base, commit)
        return verify(
            args.root,
            commit,
            allow_missing_ledger=args.allow_missing_ledger,
            allow_missing_reference_mode=args.allow_missing_reference_mode,
            allow_legacy_prompt_pairs=args.allow_legacy_prompt_pairs,
            discovery=args.discovery,
            shape_base=args.shape_base,
        )
    except (Incomplete, FailureSetError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())



