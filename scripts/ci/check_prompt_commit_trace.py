#!/usr/bin/env python3
"""Audit immutable prompt evidence and implementation-commit reachability.

TRACEABLE is deliberately strict: a matching prompt file at the audited HEAD
is not an execution-time pin. At least one immutable prompt pin must verify.
The audit population is every AID manifest in the selected Git tree.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

_YAML_SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_VALID_GIT_KINDS = frozenset({"blob", "tree", "commit", "tag"})
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
PLACEHOLDERS = {
    "", "PENDING", "NOT_STARTED", "NOT_VERIFIED", "NOT_RECORDED",
    "NOT_APPLICABLE", "N/A", "NULL", "NONE",
}
PRE_IMPLEMENTATION_TOP_STATUSES = frozenset({
    "", "PROPOSED", "NOT_STARTED", "DISPATCHED", "IN_PROGRESS",
    "IMPLEMENTATION_IN_PROGRESS", "DRAFT", "CLAIMED", "OPEN", "PLANNED",
    "BLOCKED", "NOT_APPLICABLE",
})
PRE_IMPLEMENTATION_IMPL_STATUSES = frozenset({
    "", "PROPOSED", "NOT_STARTED", "DISPATCHED", "IN_PROGRESS",
    "BLOCKED", "NOT_APPLICABLE",
})
POST_IMPLEMENTATION_STATUSES = frozenset({
    "IMPLEMENTED", "IMPLEMENTED_IN_BRANCH", "IMPLEMENTED_ACCEPTANCE_PENDING",
    "IN_REVIEW", "VERIFIED", "INDEPENDENTLY_VERIFIED", "REVIEWED",
    "ACCEPTED", "ACCEPTED_WITH_CONDITIONS", "APPROVED", "MERGED",
    "DELIVERED", "COMPLETE", "FIXED", "CLOSED", "CLOSED_AT_MERGE",
    "CLOSED_MERGED",
})
PRIMARY = (
    "NO_TRACE",
    "DIGEST_UNPINNED",
    "DIGEST_MISMATCH",
    "COMMIT_UNREACHABLE",
    "TRACEABLE",
)
PROMPT_DIMENSIONS = (
    "PINNED_OK", "HEAD_MATCH", "UNPINNED_MISMATCH", "ABSENT",
)
COMMIT_DIMENSIONS = ("REACHABLE", "UNREACHABLE", "ABSENT")
FINDINGS = (
    "digest_absent",
    "digest_not_verified",
    "digest_unpinned",
    "digest_head_mismatch",
    "digest_pinned_mismatch",
    "commit_absent",
    "commit_pending",
    "commit_unresolvable",
    "commit_unreachable",
    "commit_unexpected_for_lifecycle",
)
SEVERITY = {
    "TRACEABLE": 0,
    "COMMIT_UNREACHABLE": 1,
    "DIGEST_MISMATCH": 2,
    "DIGEST_UNPINNED": 3,
    "NO_TRACE": 4,
}


def git(root: Path, *args: str, check: bool = True) -> bytes:
    proc = subprocess.run(
        ["git", *args],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and proc.returncode:
        raise RuntimeError(
            proc.stderr.decode("utf-8", "replace").strip()
            or f"git {' '.join(args)} exited {proc.returncode}"
        )
    return proc.stdout


def real(value: object) -> bool:
    return (
        isinstance(value, str)
        and value.strip().upper() not in PLACEHOLDERS
    )


def resolve_commit(root: Path, value: object) -> str | None:
    if not real(value) or not re.fullmatch(r"[0-9a-fA-F]{7,40}", str(value)):
        return None
    resolved = git(
        root, "rev-parse", "--verify", f"{value}^{{commit}}", check=False
    ).decode("ascii", "replace").strip().lower()
    return resolved if HEX40.fullmatch(resolved) else None


def is_ancestor(root: Path, ancestor: str | None, descendant: str | None) -> bool:
    if not ancestor or not descendant:
        return False
    proc = subprocess.run(
        ["git", "merge-base", "--is-ancestor", ancestor, descendant],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(
            proc.stderr.decode("utf-8", "replace").strip()
            or "git merge-base --is-ancestor failed"
        )
    return proc.returncode == 0


def read_path_at_commit(
    root: Path, commit: str, path: object
) -> bytes | None:
    if not real(path):
        return None
    normalized = str(path).replace("\\", "/")
    if normalized.startswith("/") or ".." in Path(normalized).parts:
        raise ValueError(f"manifest path is not repository-relative: {path}")
    proc = subprocess.run(
        ["git", "show", f"{commit}:{normalized}"],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else None


def read_git_blob(root: Path, oid: object) -> bytes | None:
    if not isinstance(oid, str) or not HEX40.fullmatch(oid.lower()):
        return None
    kind = git(root, "cat-file", "-t", oid, check=False).decode().strip()
    if kind != "blob":
        return None
    proc = subprocess.run(
        ["git", "cat-file", "blob", oid],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else None


class _GitBatchReader:
    """Persistent git cat-file --batch / --batch-check reader with caches."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._batch_proc: subprocess.Popen[bytes] | None = None
        self._check_proc: subprocess.Popen[bytes] | None = None
        self._resolve_commit_cache: dict[str, str | None] = {}
        self._is_ancestor_cache: dict[tuple[str, str], bool] = {}
        self._path_cache: dict[tuple[str, str], bytes | None] = {}
        self._blob_cache: dict[str, bytes | None] = {}
        self._path_oid_cache: dict[tuple[str, str], str] = {}

    def _ensure_batch(self) -> subprocess.Popen[bytes]:
        if self._batch_proc is None:
            self._batch_proc = subprocess.Popen(
                ["git", "cat-file", "--batch"], cwd=self.root,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
        return self._batch_proc

    def _ensure_check(self) -> subprocess.Popen[bytes]:
        if self._check_proc is None:
            self._check_proc = subprocess.Popen(
                ["git", "cat-file", "--batch-check"], cwd=self.root,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
        return self._check_proc

    @staticmethod
    def _parse_header(header_line: bytes, spec: str) -> tuple[str, str, int] | None:
        if not header_line or not header_line.endswith(b"\n"):
            raise RuntimeError(f"unexpected EOF from git cat-file for {spec!r}")
        line = header_line.rstrip(b"\r\n")
        parts = line.split()
        if len(parts) >= 2 and parts[-1] == b"missing":
            return None
        if len(parts) != 3:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}")
        try:
            oid = parts[0].decode("ascii").lower()
            kind = parts[1].decode("ascii")
            size = int(parts[2])
        except (UnicodeDecodeError, ValueError) as exc:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}") from exc
        if not HEX40.fullmatch(oid) or kind not in _VALID_GIT_KINDS or size < 0:
            raise RuntimeError(f"malformed git cat-file header for {spec!r}: {line!r}")
        return oid, kind, size

    @staticmethod
    def _read_exact(stream, size: int, spec: str) -> bytes:
        chunks: list[bytes] = []
        remaining = size
        while remaining > 0:
            chunk = stream.read(remaining)
            if not chunk:
                raise RuntimeError(f"truncated git cat-file payload for {spec!r}")
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def batch_check(self, spec: str) -> tuple[str, str, int] | None:
        if "\n" in spec or "\r" in spec or "\x00" in spec:
            return None
        proc = self._ensure_check()
        assert proc.stdin is not None and proc.stdout is not None
        proc.stdin.write((spec + "\n").encode("utf-8"))
        proc.stdin.flush()
        return self._parse_header(proc.stdout.readline(), spec)

    def batch_read(self, spec: str) -> tuple[str, str, bytes] | None:
        if "\n" in spec or "\r" in spec or "\x00" in spec:
            return None
        proc = self._ensure_batch()
        assert proc.stdin is not None and proc.stdout is not None
        proc.stdin.write((spec + "\n").encode("utf-8"))
        proc.stdin.flush()
        parsed = self._parse_header(proc.stdout.readline(), spec)
        if parsed is None:
            return None
        oid, kind, size = parsed
        payload = self._read_exact(proc.stdout, size, spec)
        if proc.stdout.read(1) != b"\n":
            raise RuntimeError(f"malformed git cat-file terminator for {spec!r}")
        return oid, kind, payload

    def resolve_commit(self, value: object) -> str | None:
        if not real(value) or not re.fullmatch(r"[0-9a-fA-F]{7,40}", str(value)):
            return None
        key = str(value)
        if key in self._resolve_commit_cache:
            return self._resolve_commit_cache[key]
        info = self.batch_check(f"{key}^{{commit}}")
        resolved = info[0] if info is not None and info[1] == "commit" and HEX40.fullmatch(info[0]) else None
        self._resolve_commit_cache[key] = resolved
        return resolved

    def is_ancestor(self, ancestor: str | None, descendant: str | None) -> bool:
        if not ancestor or not descendant:
            return False
        key = (ancestor, descendant)
        if key in self._is_ancestor_cache:
            return self._is_ancestor_cache[key]
        if ancestor == descendant:
            self._is_ancestor_cache[key] = True
            return True
        result = is_ancestor(self.root, ancestor, descendant)
        self._is_ancestor_cache[key] = result
        return result

    def read_path_at_commit(self, commit: str, path: object) -> bytes | None:
        if not real(path):
            return None
        normalized = str(path).replace("\\", "/")
        if "\x00" in normalized:
            raise ValueError("embedded null byte in path")
        if normalized.startswith("/") or ".." in Path(normalized).parts:
            raise ValueError(f"manifest path is not repository-relative: {path}")
        key = (commit, normalized)
        if key in self._path_cache:
            return self._path_cache[key]
        entry = self.batch_read(f"{commit}:{normalized}")
        if entry is None:
            self._path_cache[key] = None
            return None
        _oid, kind, payload = entry
        if kind == "blob":
            self._path_cache[key] = payload
            return payload
        fallback = read_path_at_commit(self.root, commit, normalized)
        self._path_cache[key] = fallback
        return fallback

    def read_git_blob(self, oid: object) -> bytes | None:
        if not isinstance(oid, str) or not HEX40.fullmatch(oid.lower()):
            return None
        norm_oid = oid.lower()
        if norm_oid in self._blob_cache:
            return self._blob_cache[norm_oid]
        entry = self.batch_read(norm_oid)
        payload = entry[2] if entry is not None and entry[1] == "blob" else None
        self._blob_cache[norm_oid] = payload
        return payload

    def resolve_path_blob_oid(self, commit: str, path: object) -> str:
        key = (commit, str(path))
        if key in self._path_oid_cache:
            return self._path_oid_cache[key]
        info = self.batch_check(f"{commit}:{path}")
        oid = info[0] if info is not None else ""
        self._path_oid_cache[key] = oid
        return oid

    def close(self) -> None:
        for proc in (self._batch_proc, self._check_proc):
            if proc is None:
                continue
            try:
                if proc.stdin is not None:
                    proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                try:
                    if proc.stdout is not None:
                        proc.stdout.close()
                except OSError:
                    pass
        self._batch_proc = None
        self._check_proc = None


def manifest_paths(root: Path, commit: str) -> list[str]:
    names = git(
        root, "ls-tree", "-r", "--name-only", commit
    ).decode("utf-8", "replace").splitlines()
    return sorted(
        path for path in names
        if path.startswith("14-ai-development/work-items/")
        and path.endswith("/manifest.yaml")
    )


def classify_primary(
    digest_present: bool,
    implementation_present: bool,
    any_pin: bool,
    pinned_ok: bool,
    commit_reachable: bool,
    unpinned_mismatch: bool = False,
    all_pinned: bool | None = None,
    has_invalid_digest: bool = False,
) -> str:
    # This precedence is part of the public audit contract.
    if not digest_present or not implementation_present:
        return "NO_TRACE"
    if has_invalid_digest:
        return "DIGEST_MISMATCH"
    if not any_pin:
        return "DIGEST_UNPINNED"
    if not pinned_ok or unpinned_mismatch:
        return "DIGEST_MISMATCH"
    if all_pinned is False:
        return "DIGEST_UNPINNED"
    if not commit_reachable:
        return "COMMIT_UNREACHABLE"
    return "TRACEABLE"


def initial_registration_eligible(
    manifest_path,
    doc,
    prompt_path,
    prompt_blob_sha,
    prompt_commit_sha,
    prompt_blob_bytes,
    head_prompt_bytes,
    implementation_commit,
    merge_commit,
    primary_status,
    findings,
):
    """Verify the narrowly scoped first-registration exception.

    This does not establish TRACEABLE. It only permits a newly introduced
    work item to enter the repository with an immutable, content-pinned
    prompt and no implementation commit yet.

    The Git blob object is the immutable evidence. The prompt file at the
    audited head must have exactly the same bytes as that object.
    """
    if doc.get("prompt_commit_trace_initial_registration") is not True:
        return False

    # A work item already marked as IMPLEMENTED (or beyond) cannot use the
    # initial-registration bootstrap exception to bypass commit traceability,
    # and unknown top-level / implementation lifecycle statuses fail closed.
    top_status = str(doc.get("status") or "").strip().upper()
    if (
        top_status not in PRE_IMPLEMENTATION_TOP_STATUSES
        or top_status in POST_IMPLEMENTATION_STATUSES
        or top_status.startswith("IMPLEMENTED_")
    ):
        return False
    impl_section = doc.get("implementation")
    if isinstance(impl_section, dict):
        impl_status = str(impl_section.get("status") or "").strip().upper()
        if (
            impl_status not in PRE_IMPLEMENTATION_IMPL_STATUSES
            or impl_status in POST_IMPLEMENTATION_STATUSES
            or impl_status.startswith("IMPLEMENTED_")
        ):
            return False
    elif impl_section is not None:
        if str(impl_section).strip().upper() not in PRE_IMPLEMENTATION_IMPL_STATUSES:
            return False

    expected_prompt = (
        Path(manifest_path).parent / "prompt-v1.md"
    ).as_posix()

    if prompt_path != expected_prompt:
        return False

    if not HEX40.fullmatch(str(prompt_blob_sha or "")):
        return False

    # The bootstrap path uses the immutable blob pin, not a commit pin.
    if real(prompt_commit_sha):
        return False

    if prompt_blob_bytes is None or head_prompt_bytes is None:
        return False

    if prompt_blob_bytes != head_prompt_bytes:
        return False

    # An implementation commit or merge target means this is no longer
    # the narrowly defined initial-registration state.
    if real(implementation_commit) or real(merge_commit):
        return False

    if primary_status != "NO_TRACE":
        return False

    # The digest must already be independently verified by audit().
    # The only permitted finding is the absent implementation commit.
    if set(findings) != {"commit_absent"}:
        return False

    return True


def prompt_evidence_candidates(doc: dict) -> list[dict]:
    """Collect prompt digests, inheriting top-level pins only for an exact
    path-and-digest match with a session execution record.
    """
    candidates = []

    if any(
        key in doc
        for key in (
            "prompt_sha256",
            "prompt_file",
            "prompt_file_blob_sha",
            "prompt_file_commit_sha",
        )
    ):
        candidates.append({
            "source": "top_level",
            "digest": doc.get("prompt_sha256"),
            "path": doc.get("prompt_file"),
            "blob_pin": doc.get("prompt_file_blob_sha"),
            "commit_pin": doc.get("prompt_file_commit_sha"),
        })

    evidence = doc.get("session_evidence", [])
    if not isinstance(evidence, list):
        evidence = []

    for index, item in enumerate(evidence):
        if not isinstance(item, dict):
            continue

        digest = item.get("executed_prompt_sha256")
        path = item.get("executed_prompt_snapshot_file")

        # A missing-prompt sentinel is not a real prompt digest.
        if (
            isinstance(digest, str)
            and digest == "0" * 64
            and item.get("executed_prompt_bytes") == 0
        ):
            continue

        if digest is None and path is None:
            continue

        candidates.append({
            "source": f"session_evidence[{index}]",
            "digest": digest,
            "path": path,
            "blob_pin": item.get("prompt_file_blob_sha"),
            "commit_pin": item.get("prompt_file_commit_sha"),
            "bytes": item.get("executed_prompt_bytes"),
        })

    top_level = next(
        (candidate for candidate in candidates
         if candidate["source"] == "top_level"),
        None,
    )

    if (
        top_level is not None
        and real(top_level.get("path"))
        and real(top_level.get("digest"))
    ):
        for candidate in candidates:
            if not candidate["source"].startswith("session_evidence["):
                continue

            # Inherit only when both identity dimensions match exactly.
            if (
                candidate.get("path") != top_level["path"]
                or candidate.get("digest") != top_level["digest"]
            ):
                continue

            if not real(candidate.get("blob_pin")):
                candidate["blob_pin"] = top_level.get("blob_pin")

            if not real(candidate.get("commit_pin")):
                candidate["commit_pin"] = top_level.get("commit_pin")

    return candidates


def audit(root: Path, commit_ref: str, base_ref: str) -> list[dict]:
    reader = _GitBatchReader(root)
    try:
        commit = reader.resolve_commit(commit_ref)
        base = reader.resolve_commit(base_ref)
        if not commit:
            raise RuntimeError(f"cannot resolve audit commit: {commit_ref}")
        if not base:
            raise RuntimeError(f"cannot resolve comparison base: {base_ref}")

        rows = []
        for manifest_path in manifest_paths(root, commit):
            raw = reader.read_path_at_commit(commit, manifest_path)
            if raw is None:
                raise RuntimeError(f"cannot read manifest at {commit}: {manifest_path}")
            doc = yaml.load(raw.decode("utf-8"), Loader=_YAML_SAFE_LOADER) or {}
            if not isinstance(doc, dict):
                raise ValueError(f"{manifest_path}: manifest root is not a mapping")

            work_id = str(doc.get("work_item_id") or Path(manifest_path).parent.name)
            impl_section = doc.get("implementation") or {}
            if not isinstance(impl_section, dict):
                impl_section = {}

            digest = doc.get("prompt_sha256")
            prompt_path = doc.get("prompt_file")
            blob_pin = doc.get("prompt_file_blob_sha")
            prompt_commit_pin = doc.get("prompt_file_commit_sha")

            candidates = prompt_evidence_candidates(doc)

            lifecycle = str(impl_section.get("status", "")).upper()
            implementation_sha = (
                impl_section.get("implementation_commit_sha")
                or doc.get("implementation_commit_sha")
            )
            merge_target = (
                impl_section.get("merge_commit_sha")
                or doc.get("merge_commit_sha")
            )
            findings: list[str] = []

            def add_finding(name: str) -> None:
                if name not in findings:
                    findings.append(name)

            declared = [item for item in candidates if item.get("digest") is not None]
            verified = [
                item for item in declared
                if real(item.get("digest"))
                and isinstance(item.get("digest"), str)
                and HEX64.fullmatch(item["digest"].lower())
            ]

            has_invalid_digest = len(verified) != len(candidates)
            if not declared:
                add_finding("digest_absent")
            if len(verified) != len(candidates) and declared:
                add_finding("digest_not_verified")

            head_matches: list[bool] = []
            pin_results: list[bool] = []
            has_any_pin = False
            has_unpinned_mismatch = False
            blob_bytes = None

            for candidate in verified:
                expected = candidate["digest"].lower()
                path = candidate.get("path")
                source = candidate.get("source")

                head_bytes = reader.read_path_at_commit(commit, path)
                head_ok = bool(
                    head_bytes is not None
                    and hashlib.sha256(head_bytes).hexdigest() == expected
                )
                head_matches.append(head_ok)
                if not head_ok:
                    add_finding("digest_head_mismatch")

                declared_bytes = candidate.get("bytes")
                bytes_ok = True
                if isinstance(declared_bytes, int):
                    bytes_ok = head_bytes is not None and (
                        declared_bytes == len(head_bytes)
                    )
                    if not bytes_ok:
                        add_finding("digest_pinned_mismatch")

                candidate_blob_pin = candidate.get("blob_pin")
                candidate_commit_pin = candidate.get("commit_pin")

                if not (
                    real(candidate_blob_pin)
                    or real(candidate_commit_pin)
                ):
                    add_finding("digest_unpinned")
                    if not head_ok or not bytes_ok:
                        has_unpinned_mismatch = True
                    continue

                has_any_pin = True
                pin_ok = bytes_ok

                if real(candidate_blob_pin):
                    candidate_blob_bytes = reader.read_git_blob(
                        candidate_blob_pin
                    )
                    pin_ok = pin_ok and (
                        candidate_blob_bytes is not None
                        and hashlib.sha256(
                            candidate_blob_bytes
                        ).hexdigest() == expected
                    )

                    if source == "top_level":
                        blob_bytes = candidate_blob_bytes

                if real(candidate_commit_pin):
                    pin_commit = reader.resolve_commit(
                        candidate_commit_pin
                    )
                    pinned_path_bytes = (
                        reader.read_path_at_commit(pin_commit, path)
                        if pin_commit else None
                    )
                    pin_ok = pin_ok and (
                        pinned_path_bytes is not None
                        and hashlib.sha256(
                            pinned_path_bytes
                        ).hexdigest() == expected
                    )

                    if (
                        real(candidate_blob_pin)
                        and pin_commit
                        and real(path)
                    ):
                        commit_blob = reader.resolve_path_blob_oid(
                            pin_commit, path
                        )

                        if commit_blob != str(candidate_blob_pin).lower():
                            pin_ok = False

                pin_results.append(pin_ok)

            all_pinned = bool(candidates) and len(verified) == len(candidates) and all(
                real(item.get("blob_pin")) or real(item.get("commit_pin"))
                for item in candidates
            )
            pinned_ok = bool(has_any_pin and pin_results and all(pin_results))
            if has_any_pin and not pinned_ok:
                add_finding("digest_pinned_mismatch")

            raw_implementation_sha = implementation_sha
            # A lifecycle that has not begun cannot contribute an implementation
            # commit to reachability, even if a stale SHA is present in the record.
            # A placeholder is not a commit either, so it keeps its commit_pending
            # classification: only a real SHA is withdrawn here.
            if lifecycle in {"NOT_STARTED", "DISPATCHED", "NOT_APPLICABLE"}:
                if real(implementation_sha):
                    findings.append("commit_unexpected_for_lifecycle")
                    implementation_sha = None

            if not real(implementation_sha):
                findings.append(
                    "commit_absent"
                    if implementation_sha is None
                    else "commit_pending"
                )
                commit_dimension = "ABSENT"
                resolved_impl = None
            else:
                resolved_impl = reader.resolve_commit(implementation_sha)
                if not resolved_impl:
                    findings.append("commit_unresolvable")
                    commit_dimension = "UNREACHABLE"
                else:
                    target_ref = merge_target if real(merge_target) else base
                    target = reader.resolve_commit(target_ref)
                    reachable = reader.is_ancestor(resolved_impl, target)
                    commit_dimension = "REACHABLE" if reachable else "UNREACHABLE"
                    if not reachable:
                        findings.append("commit_unreachable")

            primary = classify_primary(
                digest_present=bool(verified) or real(digest),
                implementation_present=real(implementation_sha),
                any_pin=has_any_pin,
                pinned_ok=pinned_ok,
                commit_reachable=commit_dimension == "REACHABLE",
                unpinned_mismatch=has_unpinned_mismatch,
                all_pinned=all_pinned,
                has_invalid_digest=has_invalid_digest,
            )

            registration_eligible = initial_registration_eligible(
                manifest_path=manifest_path,
                doc=doc,
                prompt_path=prompt_path,
                prompt_blob_sha=blob_pin,
                prompt_commit_sha=prompt_commit_pin,
                prompt_blob_bytes=blob_bytes,
                head_prompt_bytes=reader.read_path_at_commit(commit, prompt_path),
                implementation_commit=raw_implementation_sha,
                merge_commit=merge_target,
                primary_status=primary,
                findings=findings,
            )

            if not verified:
                prompt_dimension = "ABSENT"
            elif has_invalid_digest:
                prompt_dimension = "UNPINNED_MISMATCH"
            elif has_any_pin:
                prompt_dimension = (
                    "PINNED_OK"
                    if pinned_ok and all_pinned and not has_unpinned_mismatch
                    else "UNPINNED_MISMATCH"
                )
            elif "digest_unpinned" in findings:
                prompt_dimension = "UNPINNED_MISMATCH"
            else:
                prompt_dimension = (
                    "HEAD_MATCH" if all(head_matches) else "UNPINNED_MISMATCH"
                )

            rows.append({
                "manifest": manifest_path,
                "work_item_id": work_id,
                "primary_status": primary,
                "findings": findings,
                "prompt_dimension": prompt_dimension,
                "commit_dimension": commit_dimension,
                "initial_registration_eligible": registration_eligible,
            })
        return rows
    finally:
        reader.close()


def summarize(rows: list[dict]) -> dict:
    primary = {status: 0 for status in PRIMARY}
    matrix = {
        prompt: {commit: 0 for commit in COMMIT_DIMENSIONS}
        for prompt in PROMPT_DIMENSIONS
    }
    findings = {finding: 0 for finding in FINDINGS}
    for row in rows:
        primary[row["primary_status"]] += 1
        matrix[row["prompt_dimension"]][row["commit_dimension"]] += 1
        for finding in row["findings"]:
            if finding in findings:
                findings[finding] += 1
    return {
        "manifest_count": len(rows),
        "primary_status": primary,
        "matrix": matrix,
        "findings": findings,
        "manifests": rows,
    }


def ratchet_violations(
    result: dict,
    baseline: dict,
    base_manifest_ids: set[str],
    base_findings: dict[str, list[str]],
) -> list[str]:
    old = baseline.get("manifests", {})
    violations = []

    for row in result["manifests"]:
        work_id = row["work_item_id"]
        previous = old.get(work_id)

        if work_id not in base_manifest_ids:
            if row["primary_status"] == "TRACEABLE":
                continue
            if (
                row["primary_status"] == "NO_TRACE"
                and row.get("initial_registration_eligible") is True
            ):
                continue
            violations.append(
                f"NEW_FINDINGS:{work_id}:{row['primary_status']}"
            )
            continue

        if previous is None:
            continue

        old_status = previous["primary_status"]
        new_status = row["primary_status"]

        # Severity regression detection remains unchanged.
        if SEVERITY[new_status] > SEVERITY[old_status]:
            violations.append(
                f"REGRESSION:{work_id}:{old_status}->{new_status}"
            )

        old_item_findings = set(previous.get("findings", []))
        base_item_findings = set(base_findings.get(work_id, []))
        head_item_findings = set(row.get("findings", []))

        # Only findings absent from both the historical baseline and the
        # actual comparison-base snapshot are newly introduced.
        added = head_item_findings - old_item_findings - base_item_findings

        # Preserve the narrow digest_unpinned semantic migration.
        may_reclassify_unpinned = (
            "digest_pinned_mismatch" not in old_item_findings
            and bool(
                old_item_findings
                & {"digest_absent", "digest_not_verified"}
            )
        )
        if may_reclassify_unpinned:
            added.discard("digest_unpinned")

        if added:
            violations.append(
                f"NEW_FINDINGS:{work_id}:{','.join(sorted(added))}"
            )

    return violations


def print_report(result: dict) -> None:
    print(f"PROMPT-COMMIT-TRACE manifests={result['manifest_count']}")
    for status, count in result["primary_status"].items():
        print(f"PRIMARY {status}={count}")
    for prompt, commits in result["matrix"].items():
        for commit, count in commits.items():
            print(f"MATRIX {prompt} x {commit}={count}")
    for finding, count in result["findings"].items():
        print(f"FINDING {finding}={count}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--commit", default="HEAD", help="tree/commit to audit")
    parser.add_argument("--base", default="HEAD", help="reachability comparison target")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--audit-only", action="store_true",
        help="report evidence without applying the baseline ratchet",
    )
    parser.add_argument(
        "--emit-baseline", type=Path,
        help="write a reviewed baseline snapshot for the audited commit",
    )
    parser.add_argument(
        "--emit-audit-cache", type=Path,
        help="write verified audit summary cache JSON for reuse across read-only invocations",
    )
    parser.add_argument(
        "--from-audit-cache", type=Path,
        help="load a previously emitted audit summary cache JSON after verifying commit and base",
    )
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--base-snapshot", type=Path)
    args = parser.parse_args(argv)

    try:
        root = args.root.resolve()
        commit = resolve_commit(root, args.commit)
        base = resolve_commit(root, args.base)
        if not commit:
            raise RuntimeError(f"cannot resolve audit commit: {args.commit}")
        if not base:
            raise RuntimeError(f"cannot resolve comparison base: {args.base}")
        if args.from_audit_cache:
            if not args.from_audit_cache.is_file():
                raise RuntimeError("required --from-audit-cache file is missing")
            cached = json.loads(args.from_audit_cache.read_text(encoding="utf-8"))
            if not isinstance(cached, dict) or cached.get("schema_version") != 1:
                raise RuntimeError("invalid audit-cache schema_version")
            cached_commit = resolve_commit(root, cached.get("commit"))
            cached_base = resolve_commit(root, cached.get("base"))
            if cached_commit != commit or cached_base != base:
                raise RuntimeError("--from-audit-cache commit/base does not match")
            summary = cached.get("summary")
            if (
                not isinstance(summary, dict)
                or not isinstance(summary.get("manifest_count"), int)
                or not isinstance(summary.get("primary_status"), dict)
                or not isinstance(summary.get("matrix"), dict)
                or not isinstance(summary.get("findings"), dict)
                or not isinstance(summary.get("manifests"), list)
            ):
                raise RuntimeError("invalid audit-cache summary payload")
            result = summary
        else:
            result = summarize(audit(root, commit, base))
            if args.emit_audit_cache:
                cache_payload = {
                    "schema_version": 1,
                    "commit": commit,
                    "base": base,
                    "summary": result,
                }
                args.emit_audit_cache.write_text(
                    json.dumps(cache_payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

        # The workflow snapshots the exact comparison base before the ratchet
        # run; the snapshot shape is the ratchet input contract.
        if args.emit_baseline:
            snapshot = {
                "schema_version": 1,
                "commit": commit,
                "source_commit": commit,
                "manifests": {
                    row["work_item_id"]: {
                        "primary_status": row["primary_status"],
                        "findings": row["findings"],
                    }
                    for row in result["manifests"]
                },
            }
            args.emit_baseline.write_text(
                json.dumps(snapshot, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            print(json.dumps(snapshot, sort_keys=True, indent=2))
            return 0

        if args.audit_only:
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print_report(result)
            return 0

        if not args.baseline or not args.baseline.is_file():
            raise RuntimeError("required --baseline file is missing")
        if not args.base_snapshot or not args.base_snapshot.is_file():
            raise RuntimeError("required --base-snapshot file is missing")

        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        base_snapshot = json.loads(
            args.base_snapshot.read_text(encoding="utf-8")
        )
        if baseline.get("schema_version") != 1:
            raise RuntimeError("invalid baseline schema_version")
        if base_snapshot.get("schema_version") != 1:
            raise RuntimeError("invalid base-snapshot schema_version")
        if not isinstance(baseline.get("manifests"), dict):
            raise RuntimeError("invalid baseline manifests mapping")
        if not isinstance(base_snapshot.get("manifests"), dict):
            raise RuntimeError("invalid base-snapshot manifests mapping")
        snapshot_commit = resolve_commit(root, base_snapshot.get("commit"))
        if snapshot_commit != base:
            raise RuntimeError("--base-snapshot commit does not match --base")
        baseline_commit = resolve_commit(root, baseline.get("commit"))
        if not baseline_commit or not is_ancestor(root, baseline_commit, base):
            raise RuntimeError("baseline commit is not an ancestor of --base")

        base_ids = set(base_snapshot["manifests"])
        base_findings = {
            work_id: entry.get("findings", [])
            for work_id, entry in base_snapshot["manifests"].items()
        }
        violations = ratchet_violations(
            result,
            baseline,
            base_ids,
            base_findings,
        )
        if args.json:
            result["ratchet_violations"] = violations
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print_report(result)
            for violation in violations:
                print(f"RATCHET {violation}")
        return 1 if violations else 0
    except (OSError, ValueError, RuntimeError, yaml.YAMLError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
