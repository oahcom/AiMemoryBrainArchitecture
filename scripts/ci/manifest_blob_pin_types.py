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
import atexit
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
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
from manifest_blob_pins_batch import (
    fetch_manifest_blobs_for_revisions,
    iter_changed_manifest_pin_maps,
    parse_manifest_bytes_to_pin_map,
)


_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _load_yaml(text: str) -> Any:
    return yaml.load(text, Loader=_YAML_LOADER)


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
# A record that never had a prompt snapshot declares that absence with the
# manifest sentinel rather than by pinning anything. `add()` already skips the
# `NOT_VERIFIED` sentinel for exactly this reason; `NOT_AVAILABLE` reaching the
# classification loop turned a declared absence into INCOMPLETE, which no
# candidate can ever discharge (AID-2026-828 held the whole gate at exit 2).
# The sentinel alone is not enough to skip a pin: the paired path must also be
# absent, so a real file whose digest is merely unmeasured stays INCOMPLETE.
ABSENT_DECLARATION_SENTINELS = frozenset({"NOT_AVAILABLE"})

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
        self._verified_commits: dict[str, str] = {}
        self._object_type_cache: dict[str, str | None] = {}
        self._ancestor_cache: dict[tuple[str, str], bool] = {}
        self._batch_proc: subprocess.Popen[bytes] | None = None
        self._batch_check_proc: subprocess.Popen[bytes] | None = None
        atexit.register(self.close)

    def close(self) -> None:
        for attr in ("_batch_proc", "_batch_check_proc"):
            proc = getattr(self, attr, None)
            setattr(self, attr, None)
            if proc is None:
                continue
            try:
                if proc.stdin is not None:
                    proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.terminate()
                    proc.wait(timeout=2)
                except Exception:
                    try:
                        proc.kill()
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        pass
                    except Exception:
                        pass
            for pipe in (proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass

    def _ensure_batch(self) -> subprocess.Popen[bytes]:
        if self._batch_proc is not None and self._batch_proc.poll() is None:
            return self._batch_proc
        try:
            self._batch_proc = subprocess.Popen(
                ["git", "cat-file", "--batch"],
                cwd=self.root,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git cat-file --batch: {exc}") from exc
        return self._batch_proc

    def _ensure_batch_check(self) -> subprocess.Popen[bytes]:
        if (
            self._batch_check_proc is not None
            and self._batch_check_proc.poll() is None
        ):
            return self._batch_check_proc
        try:
            self._batch_check_proc = subprocess.Popen(
                ["git", "cat-file", "--batch-check"],
                cwd=self.root,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            raise Incomplete(
                f"cannot execute git cat-file --batch-check: {exc}"
            ) from exc
        return self._batch_check_proc

    def _batch_check_query(self, spec: str) -> tuple[str, str] | None:
        if "\n" in spec or "\r" in spec:
            return None
        proc = self._ensure_batch_check()
        assert proc.stdin is not None and proc.stdout is not None
        try:
            proc.stdin.write((spec + "\n").encode("utf-8"))
            proc.stdin.flush()
            header = proc.stdout.readline()
        except OSError as exc:
            self.close()
            raise Incomplete(f"git cat-file --batch-check failed: {exc}") from exc
        if not header:
            self.close()
            raise Incomplete(f"git cat-file --batch-check closed unexpectedly for {spec}")
        line = header.decode("utf-8", "replace").rstrip("\r\n")
        if line.endswith(" missing") or line.endswith(" ambiguous"):
            return None
        parts = line.split()
        if len(parts) < 3:
            raise Incomplete(f"unexpected git cat-file --batch-check header for {spec}: {line!r}")
        return parts[0], parts[1]

    def _batch_read_blob(self, spec: str) -> bytes | None:
        if "\n" in spec or "\r" in spec:
            return None
        proc = self._ensure_batch()
        assert proc.stdin is not None and proc.stdout is not None
        try:
            proc.stdin.write((spec + "\n").encode("utf-8"))
            proc.stdin.flush()
            header = proc.stdout.readline()
        except OSError as exc:
            self.close()
            raise Incomplete(f"cannot read Git blob {spec}: {exc}") from exc
        if not header:
            self.close()
            raise Incomplete(f"git cat-file --batch closed unexpectedly for {spec}")
        line = header.decode("utf-8", "replace").rstrip("\r\n")
        if line.endswith(" missing") or line.endswith(" ambiguous"):
            return None
        parts = line.split()
        if len(parts) < 3:
            raise Incomplete(f"unexpected git cat-file --batch header for {spec}: {line!r}")
        obj_type = parts[1]
        try:
            size = int(parts[2])
        except ValueError as exc:
            raise Incomplete(f"invalid blob size for {spec}: {line!r}") from exc
        data = proc.stdout.read(size)
        trailer = proc.stdout.read(1)
        if len(data) != size or trailer != b"\n":
            self.close()
            raise Incomplete(f"truncated git cat-file --batch payload for {spec}")
        if obj_type != "blob":
            return None
        return data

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
        ref_s = ref.strip()
        if HEX40.fullmatch(ref_s) and ref_s in self._verified_commits:
            return self._verified_commits[ref_s]
        try:
            resolved = self.run(
                "rev-parse", "--verify", f"{ref_s}^{{commit}}"
            ).decode("ascii", "strict").strip()
        except (Incomplete, UnicodeError) as exc:
            raise Incomplete(
                f"{description} cannot be resolved: {ref!r}"
            ) from exc
        if not HEX40.fullmatch(resolved):
            raise Incomplete(
                f"{description} did not resolve to a full commit SHA: {ref!r}"
            )
        self._verified_commits[resolved] = resolved
        return resolved

    def object_type(self, sha: str) -> str | None:
        """Return an existing Git object's type; absence is not an execution error."""
        if not isinstance(sha, str) or not HEX40.fullmatch(sha):
            raise Incomplete(f"invalid Git object SHA for type probe: {sha!r}")
        if sha in self._object_type_cache:
            return self._object_type_cache[sha]
        info = self._batch_check_query(sha)
        if info is None:
            self.run("rev-parse", "--git-dir")
            self._object_type_cache[sha] = None
            return None
        _, object_type = info
        if object_type not in {"blob", "tree", "commit", "tag"}:
            raise Incomplete(f"unexpected Git object type {object_type!r} for {sha}")
        self._object_type_cache[sha] = object_type
        return object_type

    def object_bytes(self, commit: str, path: str) -> bytes:
        """Read a blob from a commit tree, distinguishing absent paths from bad commits."""
        if not isinstance(path, str) or not path.strip():
            raise Violation("PATH_MISSING path=<not-declared>")
        resolved = self.resolve_commit(commit, f"source commit for {path}")
        spec = f"{resolved}:{path}"
        data = self._batch_read_blob(spec)
        if data is None:
            raise Violation(f"PATH_MISSING path={path}")
        return data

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
            info = self._batch_check_query(spec)
            if info is None:
                raise Incomplete(f"historical path cannot be resolved: {spec}")
            resolved_blob, obj_type = info
            if obj_type != "blob":
                continue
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
        """Test commit tree membership via git ls-tree (fail-closed on git/tree errors)."""
        resolved = self.resolve_commit(commit)
        output = self.run("ls-tree", "-z", resolved, "--", path)
        if not output:
            return False
        for record in output.split(b"\0"):
            if not record:
                continue
            tab = record.find(b"\t")
            if tab == -1:
                raise Incomplete(
                    f"malformed git ls-tree output for {resolved}:{path}: {record!r}"
                )
            try:
                entry_path = record[tab + 1 :].decode("utf-8", "strict")
            except UnicodeError as exc:
                raise Incomplete(
                    f"malformed git ls-tree path for {resolved}:{path}: {exc}"
                ) from exc
            if entry_path == path:
                return True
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
        key = (a, d)
        if key in self._ancestor_cache:
            return self._ancestor_cache[key]
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", a, d],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            self._ancestor_cache[key] = True
            return True
        if result.returncode == 1:
            self._ancestor_cache[key] = False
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

    def manifest_blobs_for_revisions(self, parent: str, commit: str, paths: list[str]) -> dict[tuple[str, str], bytes | None]:
        return fetch_manifest_blobs_for_revisions(self, parent, commit, paths, hex40_re=HEX40, incomplete_cls=Incomplete, subprocess_mod=subprocess)


def git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()

