#!/usr/bin/env python3
"""Verify fixed-family manifest pins against committed Git objects and their ledger.

Compatibility changes:
1. Generic blob_sha256 key discovery is excluded: phase one checks only fixed field families.
2. Missing source revisions are UNRESOLVED(SOURCE_MISSING), not internal INCOMPLETE errors.
3. Pin verification failures are classified per occurrence; Git execution and integrity failures remain INCOMPLETE.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


MANIFEST_ROOT = "14-ai-development/work-items"
BASELINE_PATH = "scripts/ci/baselines/manifest-blob-pins.txt"
LEDGER_PATH = "scripts/ci/manifest-pin-ledger.md"

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
BASELINE_COMMIT_RE = re.compile(r"Measured against main ([0-9a-f]{40})\.")

LEDGER_HEADER = (
    "manifest",
    "field",
    "path",
    "previous_pin",
    "new_pin",
    "repin_commit",
)
LEDGER_SEPARATOR = re.compile(
    r"^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*){5}\|?$"
)

CLASSIFICATIONS = (
    "VERIFIED",
    "MISMATCH",
    "PATH_MISSING",
    "UNRESOLVED",
    "NON_BLOB",
    "UNCLASSIFIED",
)


class Incomplete(Exception):
    """The checker cannot establish a trustworthy result."""


class SourceMissing(Exception):
    """A pin's source commit cannot be resolved."""


class Violation(Exception):
    """A declared path is absent or a pin transition is unauthorized."""


@dataclass(frozen=True)
class Pin:
    manifest: str
    field: str
    path: str
    declared: str
    source_commit: str
    algorithm: str = "git"

    @property
    def identity(self) -> tuple[str, str, str]:
        return (self.manifest, self.field, self.path)

    @property
    def value_identity(self) -> tuple[str, str, str, str]:
        return (*self.identity, self.algorithm)

    @property
    def occurrence_id(self) -> str:
        return "|".join((*self.identity, self.algorithm))


@dataclass(frozen=True)
class LedgerRecord:
    manifest: str
    field: str
    path: str
    previous_pin: str
    new_pin: str
    repin_commit: str

    @property
    def identity(self) -> tuple[str, str, str]:
        return (self.manifest, self.field, self.path)

    @property
    def algorithm(self) -> str:
        if self.previous_pin.isdigit() and self.new_pin.isdigit():
            return "bytes"
        if HEX64.fullmatch(self.previous_pin) and HEX64.fullmatch(self.new_pin):
            return "sha256"
        return "git"

    @property
    def value_identity(self) -> tuple[str, str, str, str]:
        return (*self.identity, self.algorithm)


@dataclass(frozen=True)
class Finding:
    manifest: str
    field: str
    classification: str
    reason: str
    declared: str
    actual: str
    occurrence_id: str
    object_type: str | None = None

    def render(self) -> str:
        fields = [
            f"manifest={self.manifest}",
            f"field={self.field}",
            f"classification={self.classification}",
            f"reason={self.reason}",
            f"declared={self.declared}",
            f"actual={self.actual}",
        ]
        if self.object_type is not None:
            fields.append(f"object_type={self.object_type}")
        return " ".join(fields)


@dataclass
class ClassificationCounts:
    verified: int = 0
    mismatch: int = 0
    path_missing: int = 0
    unresolved: int = 0
    non_blob: int = 0
    unclassified: int = 0
    silent: int = 0
    duplicate_classifications: int = 0
    duplicate_occurrence_ids: int = 0

    def add(self, classification: str) -> None:
        attribute = classification.lower()
        if attribute not in CLASSIFICATIONS_LOWER:
            raise Incomplete(f"unknown classification {classification!r}")
        setattr(self, attribute, getattr(self, attribute) + 1)

    @property
    def total(self) -> int:
        return (
            self.verified + self.mismatch + self.path_missing
            + self.unresolved + self.non_blob + self.unclassified
        )

    def as_dict(self) -> dict[str, int]:
        return {
            "verified": self.verified,
            "mismatch": self.mismatch,
            "path_missing": self.path_missing,
            "unresolved": self.unresolved,
            "non_blob": self.non_blob,
            "unclassified": self.unclassified,
            "silent": self.silent,
            "duplicate_classifications": self.duplicate_classifications,
            "duplicate_occurrence_ids": self.duplicate_occurrence_ids,
        }


CLASSIFICATIONS_LOWER = tuple(value.lower() for value in CLASSIFICATIONS)


class Git:
    def __init__(self, root: Path):
        self.root = root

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
            raise SourceMissing(f"{description} is absent")
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--verify", f"{ref.strip()}^{{commit}}"],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git rev-parse: {exc}") from exc
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise SourceMissing(
                f"{description} cannot be resolved: {ref!r}"
                + (f": {detail}" if detail else "")
            )
        try:
            resolved = result.stdout.decode("ascii", "strict").strip()
        except UnicodeError as exc:
            raise Incomplete(f"invalid Git revision output for {description}") from exc
        if not HEX40.fullmatch(resolved):
            raise Incomplete(
                f"{description} did not resolve to a full commit SHA: {ref!r}"
            )
        return resolved

    def candidate_tree_sha(self, commit: str) -> str:
        output = self.run("rev-parse", "--verify", f"{commit}^{{tree}}")
        try:
            value = output.decode("ascii", "strict").strip()
        except UnicodeError as exc:
            raise Incomplete("invalid candidate tree SHA output") from exc
        if not HEX40.fullmatch(value):
            raise Incomplete(f"invalid candidate tree SHA {value!r}")
        return value

    def object_type(self, sha: str) -> str | None:
        """Return an existing object's Git type; None means the object is absent."""
        try:
            result = subprocess.run(
                ["git", "cat-file", "-t", sha],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git cat-file -t: {exc}") from exc
        if result.returncode:
            return None
        try:
            kind = result.stdout.decode("ascii", "strict").strip()
        except UnicodeError as exc:
            raise Incomplete(f"invalid object type output for {sha}") from exc
        if kind not in ("blob", "tree", "commit", "tag"):
            raise Incomplete(f"unexpected Git object type {kind!r} for {sha}")
        return kind

    def object_bytes(self, commit: str, path: str) -> bytes:
        """Read a file from a commit tree, distinguishing an absent path."""
        if not isinstance(path, str) or not path.strip():
            raise Violation("PATH_MISSING path=<not-declared>")
        resolved = self.resolve_commit(commit, f"source commit for {path}")
        spec = f"{resolved}:{path}"
        try:
            exists = subprocess.run(
                ["git", "cat-file", "-e", spec],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git cat-file -e {spec}: {exc}") from exc
        if exists.returncode:
            # Recheck the commit independently. A missing commit is not a path
            # absence; command execution errors are handled by Git.run above.
            self.run("cat-file", "-e", f"{resolved}^{{commit}}")
            raise Violation(f"PATH_MISSING path={path}")
        try:
            result = subprocess.run(
                ["git", "cat-file", "blob", spec],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git cat-file blob {spec}: {exc}") from exc
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Incomplete(detail or f"cannot read blob at {spec}")
        return result.stdout

    def has_path(self, commit: str, path: str) -> bool:
        resolved = self.resolve_commit(commit)
        try:
            result = subprocess.run(
                ["git", "cat-file", "-e", f"{resolved}:{path}"],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git cat-file -e: {exc}") from exc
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
        try:
            result = subprocess.run(
                ["git", "merge-base", "--is-ancestor", a, d],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git merge-base: {exc}") from exc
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
                raise Incomplete(f"invalid commit in first-parent history: {commit!r}")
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


def discover_manifests(git: Git, commit: str) -> list[str]:
    names = git.run(
        "ls-tree", "-r", "--name-only", git.resolve_commit(commit)
    ).decode("utf-8", "strict").splitlines()
    return sorted(
        path for path in names
        if path.startswith(MANIFEST_ROOT + "/")
        and path.endswith("/manifest.yaml")
    )


def extract_manifest_pins(
    manifest_path: str,
    document: dict,
    default_commit: str,
) -> list[Pin]:
    """Extract only the explicitly supported phase-one field families."""
    pins: list[Pin] = []

    def add(
        field: str,
        path: Any,
        declared: Any,
        source_commit: Any = None,
        algorithm: str = "git",
    ) -> None:
        if declared is None or (
            isinstance(declared, str) and not declared.strip()
        ):
            return
        normalized_path = path.strip() if isinstance(path, str) else ""
        if algorithm == "bytes":
            declared_text = (
                str(declared).strip()
                if isinstance(declared, (int, str)) and not isinstance(declared, bool)
                else repr(declared)
            )
        else:
            declared_text = (
                declared.strip() if isinstance(declared, str) else repr(declared)
            )
        pins.append(
            Pin(
                manifest=manifest_path,
                field=field,
                path=normalized_path,
                declared=declared_text,
                source_commit=(
                    source_commit.strip()
                    if isinstance(source_commit, str) and source_commit.strip()
                    else default_commit
                ),
                algorithm=algorithm,
            )
        )

    # A: top-level index roots and mirrors.
    for path_key, digest_key in (
        ("root", "root_blob"),
        ("en_mirror", "en_mirror_blob"),
        ("zh_cn_mirror", "zh_cn_mirror_blob"),
    ):
        if digest_key in document:
            add(f"index.{path_key}", document.get(path_key), document.get(digest_key))

    # B: reconstructed root pins with their optional historical source commit.
    for index, item in enumerate(document.get("gate_a_reconstruction", []) or []):
        if not isinstance(item, dict) or "reconstructed_root_blob" not in item:
            continue
        source = item.get("source_commit") or item.get("commit")
        if not source and nonempty(item.get("note")):
            match = re.search(r"\bcommit\s+([0-9a-f]{40})\b", item["note"])
            source = match.group(1) if match else None
        add(
            f"gate_a_reconstruction[{index}].root",
            item.get("root"),
            item.get("reconstructed_root_blob"),
            source,
        )

    # C: authored index pins.
    source_evidence = as_mapping(document.get("baseline_and_source_evidence"))
    authored_indexes = source_evidence.get(
        "authored_indexes", document.get("authored_indexes", [])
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
                )

    # D: related evidence pins.
    for index, item in enumerate(document.get("related_evidence", []) or []):
        if not isinstance(item, dict):
            continue
        for path_key, digest_key in (
            ("path", "blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        ):
            if digest_key in item:
                add(
                    f"related_evidence[{index}].{path_key}",
                    item.get(path_key),
                    item.get(digest_key),
                )

    # E: evidence blob and D-source blob declarations.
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
                    add(f"d_source_blobs[{index}]", "", repr(entry), source)
                    continue
                name, digest = entry.rsplit(":", 1)
                add(
                    f"d_source_blobs[{index}]",
                    name.strip(),
                    digest.strip(),
                    source,
                )

    # F: prompt and session evidence byte/digest pins.
    prompt = as_mapping(document.get("prompt"))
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

    for index, item in enumerate(document.get("session_evidence", []) or []):
        if not isinstance(item, dict):
            continue
        field = f"session_evidence[{index}].executed_prompt_snapshot_file"
        path = item.get("executed_prompt_snapshot_file")
        if "executed_prompt_sha256" in item:
            add(
                field, path, item.get("executed_prompt_sha256"),
                algorithm="sha256",
            )
        if "executed_prompt_bytes" in item:
            add(
                field, path, item.get("executed_prompt_bytes"),
                algorithm="bytes",
            )
    return pins


def load_manifest_pins(
    git: Git,
    commit: str,
    manifest_path: str,
) -> list[Pin]:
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
    return extract_manifest_pins(manifest_path, document, resolved)


def read_all_pins(git: Git, commit: str) -> tuple[list[str], list[Pin]]:
    resolved = git.resolve_commit(commit)
    manifests = discover_manifests(git, resolved)
    if not manifests:
        raise Incomplete(f"no manifests found in commit {resolved}")
    pins: list[Pin] = []
    for manifest_path in manifests:
        pins.extend(load_manifest_pins(git, resolved, manifest_path))
    return manifests, pins


def pin_map_for_manifest(
    git: Git,
    commit: str,
    manifest_path: str,
) -> dict[tuple[str, str, str, str], Pin]:
    pins = load_manifest_pins(git, commit, manifest_path)
    result: dict[tuple[str, str, str, str], Pin] = {}
    for pin in pins:
        if pin.value_identity in result:
            raise Incomplete(
                f"pin identity is not unique at {commit}: "
                f"{pin.manifest}::{pin.field}::{pin.path}::{pin.algorithm}"
            )
        result[pin.value_identity] = pin
    return result


def parse_ledger(raw: bytes) -> list[LedgerRecord]:
    """Parse a valid ledger table; a header-only table is a valid empty ledger."""
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{LEDGER_PATH} is not UTF-8: {exc}") from exc

    lines = content.splitlines()
    header_index = None
    for index, line in enumerate(lines):
        cells = [
            cell.strip().strip("`")
            for cell in line.strip().strip("|").split("|")
        ]
        if tuple(cells) == LEDGER_HEADER:
            header_index = index
            break
    if header_index is None:
        raise Incomplete(f"{LEDGER_PATH} has no exact six-column ledger header")
    if header_index + 1 >= len(lines) or not LEDGER_SEPARATOR.fullmatch(
        lines[header_index + 1].strip()
    ):
        raise Incomplete(f"{LEDGER_PATH} has an invalid Markdown table separator")

    records: list[LedgerRecord] = []
    for line_number, line in enumerate(
        lines[header_index + 2:], start=header_index + 3
    ):
        stripped = line.strip()
        if not stripped:
            continue
        if not stripped.startswith("|") or not stripped.endswith("|"):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: ledger row must be a pipe table row"
            )
        cells = [
            cell.strip().strip("`")
            for cell in stripped[1:-1].split("|")
        ]
        if len(cells) != 6 or any(not cell for cell in cells):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: expected six non-empty cells"
            )
        manifest, field, path, previous_pin, new_pin, repin_commit = cells
        if manifest.startswith("/") or ".." in Path(manifest).parts:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid manifest path {manifest!r}"
            )
        if path.startswith("/") or ".." in Path(path).parts:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid pinned path {path!r}"
            )
        if not field.strip():
            raise Incomplete(f"{LEDGER_PATH}:{line_number}: field must be non-empty")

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
                f"{LEDGER_PATH}:{line_number}: invalid previous_pin {previous_pin!r}"
            )
        if not valid_new:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid new_pin {new_pin!r}"
            )
        if not HEX40.fullmatch(repin_commit):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: repin_commit must be a full lowercase SHA"
            )

        record = LedgerRecord(
            manifest, field, path, previous_pin, new_pin, repin_commit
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
                f"{LEDGER_PATH}:{line_number}: mixed pin kinds in ledger row"
            )
        records.append(record)
    return records


def pin_value_at(
    git: Git,
    commit: str,
    identity: tuple[str, str, str],
    algorithm: str,
) -> str:
    manifest_path, field, path = identity
    pins = load_manifest_pins(git, commit, manifest_path)
    matches = [
        pin for pin in pins
        if pin.field == field and pin.path == path and pin.algorithm == algorithm
    ]
    if len(matches) != 1:
        raise Incomplete(
            f"cannot uniquely resolve pin identity at {commit}: "
            f"{manifest_path}::{field}::{path}::{algorithm} (matches={len(matches)})"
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
    target_mismatch_identities: set[tuple[str, str, str, str]],
) -> list[str]:
    """Check target-mismatching identities and explicit ledger claims after baseline."""
    baseline = git.resolve_commit(baseline_commit, "manifest pin baseline")
    commits = git.first_parent_commits(baseline, target_commit)

    records_by_transition: dict[
        tuple[tuple[str, str, str, str], str], LedgerRecord
    ] = {}
    active_records: dict[
        tuple[tuple[str, str, str, str], str], LedgerRecord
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
                f"({record.algorithm}) at {repin}"
            )
        records_by_transition[key] = record
        active_records[key] = record

    violations: list[str] = []
    scanned_transitions: set[
        tuple[tuple[str, str, str, str], str]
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
                if value_identity not in target_mismatch_identities and record is None:
                    continue

                label = (
                    f"{old_pin.manifest}::{old_pin.field}::{old_pin.path}"
                    f" ({old_pin.algorithm})"
                )
                if record is None:
                    violations.append(
                        f"VIOLATION unledgered pin transition at {commit}: "
                        f"{label}: {old_pin.declared} -> {new_pin.declared}"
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
                    continue
                scanned_transitions.add(transition_key)

    for key, record in active_records.items():
        if key not in scanned_transitions:
            violations.append(
                f"VIOLATION ledger repin is not a matching first-parent "
                f"manifest transition: {record.manifest}::{record.field}::"
                f"{record.path} ({record.algorithm}) at {record.repin_commit}"
            )
    return violations


def verify_ledger(
    git: Git,
    target_commit: str,
    target_manifests: list[str],
    target_pins: list[Pin],
    target_mismatch_identities: set[tuple[str, str, str, str]],
    allow_missing_ledger: bool = False,
) -> tuple[list[str], int]:
    """Validate ledger chains and prove recorded transitions in Git."""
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
    grouped: dict[tuple[str, str, str, str], list[LedgerRecord]] = defaultdict(list)
    for record in records:
        grouped[record.value_identity].append(record)

    target_pin_map: dict[
        tuple[str, str, str, str], list[Pin]
    ] = defaultdict(list)
    for pin in target_pins:
        target_pin_map[pin.value_identity].append(pin)

    baseline_commit = read_baseline_commit(git, resolved_target)

    for value_identity, chain in grouped.items():
        manifest_path, field, path, algorithm = value_identity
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
                    f"{manifest_path}::{field}::{path}: "
                    f"expected previous_pin={previous_new}, "
                    f"found {record.previous_pin}"
                )
            parent_value = pin_value_at(git, parent, record.identity, algorithm)
            repin_value = pin_value_at(git, repin, record.identity, algorithm)
            if parent_value != record.previous_pin:
                raise Incomplete(
                    f"ledger previous_pin does not match first parent for "
                    f"{manifest_path}::{field}::{path} at {repin}: "
                    f"ledger={record.previous_pin} actual={parent_value}"
                )
            if repin_value != record.new_pin:
                raise Incomplete(
                    f"ledger new_pin does not match repin commit for "
                    f"{manifest_path}::{field}::{path} at {repin}: "
                    f"ledger={record.new_pin} actual={repin_value}"
                )
            if not git.is_ancestor(repin, resolved_target):
                raise Incomplete(
                    f"ledger repin commit {repin} is not an ancestor "
                    f"of target {resolved_target}"
                )
            previous_new = record.new_pin

        latest = chain[-1].new_pin
        target_matches = target_pin_map.get(value_identity, [])
        if len(target_matches) != 1:
            raise Incomplete(
                f"latest ledger identity is not unique in target tree: "
                f"{manifest_path}::{field}::{path}::{algorithm}"
            )
        if target_matches[0].declared != latest:
            raise Incomplete(
                f"target pin does not equal latest ledger new_pin for "
                f"{manifest_path}::{field}::{path}: "
                f"ledger={latest} target={target_matches[0].declared}"
            )

    history_violations = verify_unledgered_history(
        git,
        baseline_commit,
        resolved_target,
        records,
        target_mismatch_identities,
    )
    return history_violations, len(records)


def classify_pin(git: Git, pin: Pin) -> Finding:
    """Classify one fixed-family pin occurrence without dropping its declaration."""
    declared = pin.declared
    occurrence_id = pin.occurrence_id

    if not pin.path:
        return Finding(
            pin.manifest, pin.field, "PATH_MISSING", "LOCATOR_MISSING",
            declared, "not_available", occurrence_id,
            "not_queried" if pin.algorithm == "sha256" else None,
        )

    try:
        data = git.object_bytes(pin.source_commit, pin.path)
    except SourceMissing:
        return Finding(
            pin.manifest, pin.field, "UNRESOLVED", "SOURCE_MISSING",
            declared, "not_available", occurrence_id,
            "not_queried" if pin.algorithm == "sha256" else None,
        )
    except Violation:
        return Finding(
            pin.manifest, pin.field, "PATH_MISSING", "LOCATOR_PATH_MISSING",
            declared, "not_available", occurrence_id,
            "not_queried" if pin.algorithm == "sha256" else None,
        )

    if pin.algorithm == "bytes":
        if not re.fullmatch(r"[0-9]+", declared):
            return Finding(
                pin.manifest, pin.field, "UNRESOLVED", "INVALID_DECLARATION",
                declared, str(len(data)), occurrence_id,
            )
        actual = str(len(data))
        classification = "VERIFIED" if actual == declared else "MISMATCH"
        return Finding(
            pin.manifest, pin.field, classification,
            "MATCH" if classification == "VERIFIED" else "VALUE_MISMATCH",
            declared, actual, occurrence_id,
        )

    if pin.algorithm == "sha256":
        if not HEX64.fullmatch(declared):
            return Finding(
                pin.manifest, pin.field, "UNRESOLVED", "INVALID_DECLARATION",
                declared, hashlib.sha256(data).hexdigest(), occurrence_id,
                "not_queried",
            )
        actual = hashlib.sha256(data).hexdigest()
        classification = (
            "VERIFIED" if actual == declared.lower() else "MISMATCH"
        )
        return Finding(
            pin.manifest, pin.field, classification,
            "MATCH" if classification == "VERIFIED" else "VALUE_MISMATCH",
            declared, actual, occurrence_id, "not_queried",
        )

    if not HEX40.fullmatch(declared):
        return Finding(
            pin.manifest, pin.field, "UNRESOLVED", "INVALID_DECLARATION",
            declared, git_blob_sha(data), occurrence_id,
        )

    # Locator scope is established before querying the declared Git object.
    actual = git_blob_sha(data)
    object_type = git.object_type(declared.lower())
    if object_type in ("commit", "tree", "tag"):
        return Finding(
            pin.manifest, pin.field, "NON_BLOB", "DECLARED_OBJECT_NOT_BLOB",
            declared, actual, occurrence_id, object_type,
        )
    if object_type == "blob":
        classification = (
            "VERIFIED" if actual == declared.lower() else "MISMATCH"
        )
        reason = "MATCH" if classification == "VERIFIED" else "VALUE_MISMATCH"
    else:
        # A missing declared object does not short-circuit locator verification.
        classification = (
            "VERIFIED" if actual == declared.lower() else "MISMATCH"
        )
        reason = (
            "MATCH_OBJECT_UNAVAILABLE"
            if classification == "VERIFIED"
            else "VALUE_MISMATCH_OBJECT_UNAVAILABLE"
        )
    return Finding(
        pin.manifest, pin.field, classification, reason,
        declared, actual, occurrence_id, object_type or "missing",
    )


def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
    input_commit_revision: str | None = None,
) -> int:
    git = Git(root)
    resolved = git.resolve_commit(commit, "candidate commit")
    tree_sha = git.candidate_tree_sha(resolved)
    manifests, pins = read_all_pins(git, resolved)

    counts = ClassificationCounts()
    findings: list[Finding] = []
    id_counts: dict[str, int] = defaultdict(int)
    classification_counts: dict[tuple[str, str], int] = defaultdict(int)
    mismatch_identities: set[tuple[str, str, str, str]] = set()

    for pin in pins:
        finding = classify_pin(git, pin)
        findings.append(finding)
        counts.add(finding.classification)
        id_counts[finding.occurrence_id] += 1
        classification_counts[
            (finding.occurrence_id, finding.classification)
        ] += 1
        if finding.classification == "MISMATCH":
            mismatch_identities.add(pin.value_identity)

    counts.duplicate_occurrence_ids = sum(
        count - 1 for count in id_counts.values() if count > 1
    )
    counts.duplicate_classifications = sum(
        count - 1
        for count in classification_counts.values()
        if count > 1
    )

    # Silent means an extracted occurrence received no Finding.
    # Explicitly classified violations are not silent.
    counts.silent = len(pins) - len(findings)
    if counts.silent < 0:
        raise Incomplete(
            f"finding count exceeds candidate count: "
            f"candidates={len(pins)} findings={len(findings)}"
        )

    if counts.total != len(pins):
        raise Incomplete(
            f"classification conservation failed: candidates={len(pins)} "
            f"classified={counts.total}"
        )
    if len(findings) != len(pins):
        raise Incomplete(
            f"finding conservation failed: candidates={len(pins)} "
            f"findings={len(findings)}"
        )

    ledger_records: int | None = None
    ledger_violations: list[str] = []
    ledger_incomplete: str | None = None
    try:
        ledger_violations, ledger_records = verify_ledger(
            git,
            resolved,
            manifests,
            pins,
            mismatch_identities,
            allow_missing_ledger=allow_missing_ledger,
        )
    except SourceMissing as exc:
        ledger_incomplete = str(exc)
    except Violation as exc:
        ledger_violations.append(f"VIOLATION ledger={LEDGER_PATH}: {exc}")
    except Incomplete as exc:
        ledger_incomplete = str(exc)

    if verbose:
        print(f"input_commit_revision={input_commit_revision or commit}")
        print(f"candidate_commit_sha={resolved}")
        print(f"candidate_tree_sha={tree_sha}")
        print(
            f"manifests={len(manifests)} candidate_instances={len(pins)} "
            f"verified={counts.verified} mismatch={counts.mismatch} "
            f"path_missing={counts.path_missing} unresolved={counts.unresolved} "
            f"non_blob={counts.non_blob} unclassified={counts.unclassified}"
        )
        print(
            f"silent={counts.silent} "
            f"duplicate_classifications={counts.duplicate_classifications} "
            f"duplicate_occurrence_ids={counts.duplicate_occurrence_ids}"
        )
        print(
            "conservation_classifications="
            f"{len(pins)}={counts.verified}+{counts.mismatch}+"
            f"{counts.path_missing}+{counts.unresolved}+{counts.non_blob}+"
            f"{counts.unclassified}"
        )
        print("conservation_occurrences=NOT_APPLICABLE_PHASE_ONE")

        if ledger_records is not None:
            print(f"ledger_records={ledger_records}")

        for finding in findings:
            if finding.classification == "UNRESOLVED":
                print(
                    f"INCOMPLETE UNRESOLVED({finding.reason}) "
                    f"{finding.render()}"
                )
            elif finding.classification not in ("VERIFIED", "NON_BLOB"):
                print(f"{finding.classification} {finding.render()}")
            else:
                print(f"NON_BLOB {finding.render()}") if (
                    finding.classification == "NON_BLOB"
                ) else None

        for problem in ledger_violations:
            print(problem)
        if ledger_incomplete:
            print(f"INCOMPLETE ledger={LEDGER_PATH}: {ledger_incomplete}")

    if ledger_incomplete:
        return 2
    if (
        counts.mismatch
        or counts.path_missing
        or counts.unresolved
        or counts.unclassified
        or ledger_violations
    ):
        return 1
    return 0

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument("--commit", default="HEAD")
    parser.add_argument(
        "--allow-missing-ledger",
        action="store_true",
        help="Allow a pre-ledger base measurement to omit the ledger; "
             "never use for candidate verification.",
    )
    args = parser.parse_args(argv)

    try:
        git = Git(args.root)
        commit = git.resolve_commit(args.commit, "candidate commit")
        return verify(
            args.root,
            commit,
            allow_missing_ledger=args.allow_missing_ledger,
            input_commit_revision=args.commit,
        )
    except SourceMissing as exc:
        print(
            "INCOMPLETE UNRESOLVED(SOURCE_MISSING) "
            "manifest=<candidate> field=<candidate> "
            "classification=UNRESOLVED reason=SOURCE_MISSING "
            f"declared={args.commit} actual=not_available ({exc})"
        )
        return 1
    except Incomplete as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

if __name__ == "__main__":
    raise SystemExit(main())
