"""Unverified-commit index projection and pure-local Git watermark scanner.

Provides:
- Fail-Closed schema validation for ``unverified-index.json`` (schema_version 1).
- O(1) lookup by issue number (``issue -> tuple[UnverifiedEntry, ...]``) with
  multi-issue / rollup intersection semantics.
- Pure-local Git (zero GitHub API) lightweight watermark incremental scanning
  over ``watermark_sha..target_ref`` to eliminate index-refresh race windows.
- Index projection builder strictly unified on ``pr_issue_lifecycle`` body
  issue parsing (never GraphQL ``closingIssuesReferences``).
"""
from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

UNVERIFIED_INDEX_SCHEMA_VERSION = 1
SHA40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
PR_SUBJECT_RE = re.compile(r"\(#([1-9][0-9]*)\)\s*$")
MERGE_PR_SUBJECT_RE = re.compile(r"^Merge pull request #([1-9][0-9]*)\b")
ISSUE_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])#([1-9][0-9]*)\b")


class IndexSchemaError(ValueError):
    """Raised when unverified-index.json fails Fail-Closed schema validation."""


class WatermarkScanError(RuntimeError):
    """Raised when local Git watermark incremental scanning cannot run safely."""


def _validate_sha40(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not SHA40_RE.fullmatch(value.strip()):
        raise IndexSchemaError(f"{field_name} must be a 40-character hex SHA, got {value!r}")
    return value.strip().lower()


def _validate_positive_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise IndexSchemaError(f"{field_name} must be a positive integer, got {value!r}")
    return value


def _normalize_repo_path(raw: object, field_name: str = "files") -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise IndexSchemaError(f"{field_name} entries must be non-empty strings, got {raw!r}")
    cleaned = raw.strip().replace("\\", "/")
    if cleaned.startswith("/"):
        raise IndexSchemaError(f"{field_name} path must be repository-relative: {raw!r}")
    parts = PurePosixPath(cleaned).parts
    if not parts or any(p in ("..", ".") for p in parts):
        raise IndexSchemaError(f"{field_name} path contains invalid traversal segment: {raw!r}")
    return "/".join(parts)


@dataclass(frozen=True)
class UnverifiedEntry:
    """Single unverified integrated PR/commit entry in unverified-index.json."""

    pr: int
    commit_sha: str
    parent_sha: str
    issues: tuple[int, ...]
    files: tuple[str, ...]

    def __post_init__(self) -> None:
        pr_num = _validate_positive_int(self.pr, "entry.pr")
        commit = _validate_sha40(self.commit_sha, "entry.commit_sha")
        parent = _validate_sha40(self.parent_sha, "entry.parent_sha")
        if commit == parent:
            raise IndexSchemaError(f"entry.commit_sha and entry.parent_sha must differ ({commit})")
        if not isinstance(self.issues, tuple) or not self.issues:
            raise IndexSchemaError("entry.issues must be a non-empty tuple of positive ints")
        issues_norm = tuple(dict.fromkeys(_validate_positive_int(i, "entry.issues[]") for i in self.issues))
        if not isinstance(self.files, tuple) or not self.files:
            raise IndexSchemaError("entry.files must be a non-empty tuple of repo-relative paths")
        files_norm = tuple(dict.fromkeys(_normalize_repo_path(f, "entry.files[]") for f in self.files))
        object.__setattr__(self, "pr", pr_num)
        object.__setattr__(self, "commit_sha", commit)
        object.__setattr__(self, "parent_sha", parent)
        object.__setattr__(self, "issues", issues_norm)
        object.__setattr__(self, "files", files_norm)

    def to_dict(self) -> dict[str, Any]:
        return {
            "pr": self.pr,
            "commit_sha": self.commit_sha,
            "parent_sha": self.parent_sha,
            "issues": list(self.issues),
            "files": list(self.files),
        }

    @classmethod
    def from_mapping(cls, raw: Mapping[str, object]) -> "UnverifiedEntry":
        if not isinstance(raw, Mapping):
            raise IndexSchemaError("index entry must be a JSON object")
        raw_issues = raw.get("issues")
        raw_files = raw.get("files")
        if not isinstance(raw_issues, list) or not raw_issues:
            raise IndexSchemaError("entry.issues must be a non-empty list")
        if not isinstance(raw_files, list) or not raw_files:
            raise IndexSchemaError("entry.files must be a non-empty list")
        return cls(
            pr=raw.get("pr"),  # type: ignore[arg-type]
            commit_sha=raw.get("commit_sha"),  # type: ignore[arg-type]
            parent_sha=raw.get("parent_sha"),  # type: ignore[arg-type]
            issues=tuple(raw_issues),  # type: ignore[arg-type]
            files=tuple(raw_files),  # type: ignore[arg-type]
        )


@dataclass(frozen=True)
class UnverifiedIndex:
    """Validated unverified-index.json projection with O(1) issue-keyed lookup."""

    schema_version: int
    release_branch: str
    watermark_sha: str
    entries: tuple[UnverifiedEntry, ...]
    by_issue: Mapping[int, tuple[UnverifiedEntry, ...]]

    @classmethod
    def from_mapping(
        cls,
        data: Mapping[str, object],
        *,
        expected_release_branch: str | None = None,
    ) -> "UnverifiedIndex":
        if not isinstance(data, Mapping):
            raise IndexSchemaError("unverified-index.json root must be a JSON object")
        ver = data.get("schema_version")
        if isinstance(ver, bool) or ver != UNVERIFIED_INDEX_SCHEMA_VERSION:
            raise IndexSchemaError(
                f"unsupported unverified-index.json schema_version={ver!r}; "
                f"expected {UNVERIFIED_INDEX_SCHEMA_VERSION}"
            )
        branch = data.get("release_branch")
        if not isinstance(branch, str) or not branch.strip():
            raise IndexSchemaError("release_branch must be a non-empty string")
        branch = branch.strip()
        if expected_release_branch and branch != expected_release_branch.strip():
            raise IndexSchemaError(
                f"unverified-index.json release_branch mismatch: "
                f"index has {branch!r}, expected {expected_release_branch!r}"
            )
        watermark = _validate_sha40(data.get("watermark_sha"), "watermark_sha")
        raw_entries = data.get("entries")
        if not isinstance(raw_entries, list):
            raise IndexSchemaError("entries must be a JSON array")
        entries: list[UnverifiedEntry] = []
        seen_keys: set[tuple[int, str]] = set()
        for item in raw_entries:
            entry = UnverifiedEntry.from_mapping(item)
            key = (entry.pr, entry.commit_sha)
            if key in seen_keys:
                raise IndexSchemaError(f"duplicate unverified entry for PR #{entry.pr} ({entry.commit_sha[:12]})")
            seen_keys.add(key)
            entries.append(entry)
        issue_buckets: dict[int, list[UnverifiedEntry]] = {}
        for entry in entries:
            for issue_num in entry.issues:
                issue_buckets.setdefault(issue_num, []).append(entry)
        by_issue = {k: tuple(v) for k, v in issue_buckets.items()}
        return cls(
            schema_version=UNVERIFIED_INDEX_SCHEMA_VERSION,
            release_branch=branch,
            watermark_sha=watermark,
            entries=tuple(entries),
            by_issue=by_issue,
        )

    def find_by_issues(self, issues: Iterable[int]) -> tuple[UnverifiedEntry, ...]:
        """Return all unverified entries whose issue set intersects ``issues`` (O(k))."""
        matched: list[UnverifiedEntry] = []
        seen: set[tuple[int, str]] = set()
        for issue_num in issues:
            for entry in self.by_issue.get(int(issue_num), ()):
                key = (entry.pr, entry.commit_sha)
                if key not in seen:
                    seen.add(key)
                    matched.append(entry)
        return tuple(matched)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "release_branch": self.release_branch,
            "watermark_sha": self.watermark_sha,
            "entries": [e.to_dict() for e in self.entries],
        }


@dataclass(frozen=True)
class DeltaCandidate:
    """Commit discovered in ``watermark_sha..target_ref`` matching a target issue."""

    commit_sha: str
    parent_sha: str
    pr_number: int | None
    subject: str
    body: str
    matched_issues: tuple[int, ...]
    files: tuple[str, ...]


def load_unverified_index(
    source: str | Path | Mapping[str, object],
    *,
    expected_release_branch: str | None = None,
) -> UnverifiedIndex:
    """Load and Fail-Closed validate ``unverified-index.json`` from path or dict."""
    if isinstance(source, Mapping):
        return UnverifiedIndex.from_mapping(source, expected_release_branch=expected_release_branch)
    path = Path(source)
    if not path.is_file():
        raise IndexSchemaError(f"unverified-index.json not found at {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IndexSchemaError(f"failed to parse unverified-index.json at {path}: {exc}") from exc
    return UnverifiedIndex.from_mapping(raw, expected_release_branch=expected_release_branch)


def load_unverified_index_from_git_ref(
    repo_root: str | Path,
    git_ref: str,
    path_in_ref: str = "unverified-index.json",
    *,
    expected_release_branch: str | None = None,
) -> UnverifiedIndex | None:
    """Read ``unverified-index.json`` from a local Git ref (zero GitHub API).

    Returns ``None`` only when the ref or path does not exist (day-0 bootstrap).
    Raises ``IndexSchemaError`` Fail-Closed if the blob exists but is invalid.
    """
    ref_check = subprocess.run(
        ["git", "-C", str(repo_root), "cat-file", "-e", f"{git_ref}:{path_in_ref}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if ref_check.returncode != 0:
        return None
    blob = subprocess.run(
        ["git", "-C", str(repo_root), "show", f"{git_ref}:{path_in_ref}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if blob.returncode != 0:
        raise IndexSchemaError(
            f"failed to read {git_ref}:{path_in_ref}: {blob.stderr.strip()}"
        )
    try:
        raw = json.loads(blob.stdout)
    except json.JSONDecodeError as exc:
        raise IndexSchemaError(f"invalid JSON in {git_ref}:{path_in_ref}: {exc}") from exc
    return UnverifiedIndex.from_mapping(raw, expected_release_branch=expected_release_branch)


def project_unverified_index(
    *,
    release_branch: str,
    watermark_sha: str,
    records: Sequence[Mapping[str, object]],
    issue_parser: Callable[[str], tuple[int, ...]],
) -> dict[str, Any]:
    """Build a canonical ``unverified-index.json`` projection.

    Strictly derives ``issues`` by invoking ``issue_parser(pr_body)`` (unified
    ``pr_issue_lifecycle`` body parser). GraphQL ``closingIssuesReferences`` is
    explicitly prohibited and never trusted.
    """
    entries: list[UnverifiedEntry] = []
    for idx, rec in enumerate(records):
        if not isinstance(rec, Mapping):
            raise IndexSchemaError(f"records[{idx}] must be a mapping")
        if "closingIssuesReferences" in rec and not rec.get("pr_body"):
            raise IndexSchemaError(
                f"records[{idx}] relies on prohibited GraphQL closingIssuesReferences "
                "without pr_body; parse issues from PR body via pr_issue_lifecycle"
            )
        pr_body = rec.get("pr_body")
        if not isinstance(pr_body, str):
            raise IndexSchemaError(
                f"records[{idx}].pr_body must be a string for unified body issue parsing"
            )
        issues = tuple(dict.fromkeys(int(n) for n in issue_parser(pr_body)))
        if not issues:
            raise IndexSchemaError(
                f"records[{idx}] (PR #{rec.get('pr')}) has no parseable issue references in pr_body"
            )
        raw_files = rec.get("files")
        if not isinstance(raw_files, (list, tuple)) or not raw_files:
            raise IndexSchemaError(f"records[{idx}].files must be a non-empty sequence")
        entries.append(
            UnverifiedEntry(
                pr=rec.get("pr"),  # type: ignore[arg-type]
                commit_sha=rec.get("commit_sha"),  # type: ignore[arg-type]
                parent_sha=rec.get("parent_sha"),  # type: ignore[arg-type]
                issues=issues,
                files=tuple(raw_files),  # type: ignore[arg-type]
            )
        )
    idx_obj = UnverifiedIndex.from_mapping(
        {
            "schema_version": UNVERIFIED_INDEX_SCHEMA_VERSION,
            "release_branch": release_branch,
            "watermark_sha": watermark_sha,
            "entries": [e.to_dict() for e in entries],
        }
    )
    return idx_obj.to_dict()


def _run_git(repo_root: str | Path, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _extract_pr_number(subject: str) -> int | None:
    """Extract PR number from squash-merge ``(#N)`` or standard GitHub merge commit subject."""
    m = PR_SUBJECT_RE.search(subject)
    if m:
        return int(m.group(1))
    m = MERGE_PR_SUBJECT_RE.search(subject)
    if m:
        return int(m.group(1))
    return None


def _extract_commit_issues(
    subject: str,
    body: str,
    *,
    pr_number: int | None,
    issue_parser: Callable[[str], tuple[int, ...]] | None,
) -> tuple[int, ...]:
    found: list[int] = []
    full_text = f"{subject}\n{body}" if body else subject
    if issue_parser is not None:
        found.extend(issue_parser(full_text))
    # Lightweight #<issue> scan on commit message, excluding squash (#N) and merge-PR #N tokens.
    subject_without_pr = MERGE_PR_SUBJECT_RE.sub("", PR_SUBJECT_RE.sub("", subject))
    for token in ISSUE_TOKEN_RE.findall(f"{subject_without_pr}\n{body}"):
        num = int(token)
        if pr_number is not None and num == pr_number:
            continue
        found.append(num)
    return tuple(dict.fromkeys(found))


def scan_watermark_delta(
    repo_root: str | Path,
    watermark_sha: str,
    target_ref: str,
    target_issues: Iterable[int],
    *,
    existing_commits: Iterable[str] = (),
    issue_parser: Callable[[str], tuple[int, ...]] | None = None,
    on_demand_verifier: Callable[[DeltaCandidate], bool] | None = None,
    pr_issue_resolver: Callable[[int], Iterable[int]] | None = None,
) -> tuple[UnverifiedEntry, ...]:
    """Scan ``watermark_sha..target_ref`` via pure local Git (zero API calls).

    Only commits whose message references an issue in ``target_issues`` are
    inspected for files and passed to ``on_demand_verifier``. Any matching
    commit that is not explicitly verified by ``on_demand_verifier`` fails
    closed and is returned as an unverified entry.
    """
    watermark = _validate_sha40(watermark_sha, "watermark_sha")
    target_set = {int(i) for i in target_issues}
    if not target_set:
        return ()

    anc = _run_git(repo_root, ["merge-base", "--is-ancestor", watermark, target_ref])
    if anc.returncode != 0:
        raise WatermarkScanError(
            f"watermark_sha {watermark} is not an ancestor of {target_ref!r} "
            f"(git stderr: {anc.stderr.strip() or 'unreachable commit'})"
        )

    log_proc = _run_git(
        repo_root,
        [
            "log",
            "-z",
            "--reverse",
            "--first-parent",
            "--format=%H%x00%P%x00%s%x00%b",
            f"{watermark}..{target_ref}",
        ],
    )
    if log_proc.returncode != 0:
        raise WatermarkScanError(
            f"git log failed for {watermark}..{target_ref}: {log_proc.stderr.strip()}"
        )

    known_commits = {c.lower() for c in existing_commits}
    discovered: list[UnverifiedEntry] = []

    raw_out = log_proc.stdout
    if raw_out:
        if not raw_out.endswith("\x00"):
            raise WatermarkScanError("malformed git log -z output: missing trailing NUL terminator")
        fields = raw_out[:-1].split("\x00")
        if len(fields) % 4 != 0:
            raise WatermarkScanError(
                f"malformed git log -z output: expected 4 NUL-separated fields per commit, got {len(fields)}"
            )
    else:
        fields = []

    for idx in range(0, len(fields), 4):
        commit_sha = fields[idx].strip().lower()
        if not SHA40_RE.fullmatch(commit_sha):
            raise WatermarkScanError(f"malformed git log -z commit SHA: {commit_sha!r}")
        parents = [p.strip().lower() for p in fields[idx + 1].split() if p.strip()]
        subject = fields[idx + 2].strip()
        body = fields[idx + 3].strip()
        if commit_sha in known_commits:
            continue

        pr_number = _extract_pr_number(subject)
        commit_issues = _extract_commit_issues(
            subject, body, pr_number=pr_number, issue_parser=issue_parser
        )
        matched = tuple(i for i in commit_issues if i in target_set)
        if not matched and pr_number is not None and pr_issue_resolver is not None:
            try:
                resolved_issues = tuple(
                    int(i) for i in pr_issue_resolver(pr_number) if int(i) != pr_number
                )
            except Exception as exc:
                raise WatermarkScanError(
                    f"failed to resolve PR #{pr_number} issues for delta commit {commit_sha}: {exc}"
                ) from exc
            commit_issues = tuple(dict.fromkeys((*commit_issues, *resolved_issues)))
            matched = tuple(i for i in commit_issues if i in target_set)
        if not matched:
            continue

        if not parents or not SHA40_RE.fullmatch(parents[0]):
            raise WatermarkScanError(
                f"same-issue delta commit {commit_sha} has no valid first parent"
            )
        parent_sha = parents[0]

        files_proc = _run_git(
            repo_root,
            ["diff-tree", "--no-commit-id", "--name-only", "--no-renames", "-r", "-m", "--first-parent", commit_sha],
        )
        if files_proc.returncode != 0:
            raise WatermarkScanError(
                f"git diff-tree failed for {commit_sha}: {files_proc.stderr.strip()}"
            )
        files = tuple(dict.fromkeys(line.strip() for line in files_proc.stdout.splitlines() if line.strip()))
        if not files:
            continue

        candidate = DeltaCandidate(
            commit_sha=commit_sha,
            parent_sha=parent_sha,
            pr_number=pr_number,
            subject=subject,
            body=body,
            matched_issues=matched,
            files=files,
        )
        verified = False
        if on_demand_verifier is not None:
            try:
                verified = bool(on_demand_verifier(candidate))
            except Exception as exc:
                raise WatermarkScanError(
                    f"on-demand verifier failed for delta commit {commit_sha}: {exc}"
                ) from exc
        if verified:
            continue

        if pr_number is None:
            raise WatermarkScanError(
                f"unverified same-issue delta commit {commit_sha} (parent {parent_sha}, "
                f"issues {', '.join(f'#{i}' for i in matched)}) has no squash PR number (#N) "
                "in its commit subject; blocking Fail-Closed"
            )
        discovered.append(
            UnverifiedEntry(
                pr=pr_number,
                commit_sha=commit_sha,
                parent_sha=parent_sha,
                issues=commit_issues,
                files=files,
            )
        )

    return tuple(discovered)
