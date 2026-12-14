"""Pre-merge validation gates and structured models for serial automerge."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import sys
from typing import Any, Mapping, Sequence

if __package__ in (None, ""):
    _REPO_ROOT = Path(__file__).resolve().parents[3]
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))

from scripts.ci.fast_track.common import (
    load_required_ci_checks,
    validate_release_branch_date,
)
from scripts.ci.fast_track.receipt_signer import (
    FastTrackReceipt,
    RELEASE_BRANCH_RE,
    REPO_RE,
    ReceiptValidationError,
    SHA40_RE,
    _validate_owner_coverage,
)


ACK_VERDICT_SCHEMA_VERSION = "fast_track_ack_verdict.v1"

MAIN_REQUIRED_CONTEXTS_CONFIG_PATH: Path = (
    Path(__file__).resolve().parents[1] / "config" / "main-required-contexts.json"
)

# Under #4139, Session Evidence and enforce-release-base execute as steps inside
# the consolidated 3-job PR Gate check runs defined in main-required-contexts.json,
# rather than as standalone GitHub Check Runs.
FAST_TRACK_EXTRA_CI_CHECKS: tuple[str, ...] = ()


def _load_required_ci_checks(
    config_path: Path = MAIN_REQUIRED_CONTEXTS_CONFIG_PATH,
) -> tuple[str, ...]:
    return load_required_ci_checks(config_path, FAST_TRACK_EXTRA_CI_CHECKS)


REQUIRED_CI_CHECKS: tuple[str, ...] = _load_required_ci_checks()

BLOCKING_LABELS: frozenset[str] = frozenset(
    {
        "do-not-merge",
        "hold",
        "release-ejected",
    }
)

DEFAULT_RECEIPT_TTL_SECONDS = 86400


class AutomergeError(RuntimeError):
    """Structured error raised when a fast-track gate or merge operation fails."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


class CasShaMismatchError(AutomergeError):
    """Raised when GitHub Merge API rejects the CAS head SHA (HTTP 409/405)."""

    def __init__(self, message: str) -> None:
        super().__init__("L03_CAS_SHA_MISMATCH", message)


class ReceiptPersistenceError(AutomergeError):
    """Raised fail-closed when merge succeeded but persisting receipt ref failed.

    Carries a deterministic, idempotent backfill compensation manifest so an
    operator or recovery job can persist the exact signed receipt without re-merging.
    """

    def __init__(
        self,
        message: str,
        *,
        compensation_manifest: Mapping[str, Any],
        code: str = "RECEIPT_PERSIST_FAILED",
    ) -> None:
        self.compensation_manifest: dict[str, Any] = dict(compensation_manifest)
        super().__init__(code, message)


@dataclass(frozen=True)
class AutomergeResult:
    """Result of a completed fast-track serial automerge and receipt persistence."""

    repo: str
    pr_number: int
    base_branch: str
    head_sha: str
    merge_commit_sha: str
    expected_patch_id: str
    receipt_ref: str
    receipt_commit_sha: str
    receipt: FastTrackReceipt


def _extract_label_names(raw_labels: Sequence[Any]) -> set[str]:
    names: set[str] = set()
    for item in raw_labels:
        if isinstance(item, str):
            names.add(item.strip().lower())
        elif isinstance(item, Mapping) and isinstance(item.get("name"), str):
            names.add(item["name"].strip().lower())
    return names


def validate_ack_verdict(
    verdict: Mapping[str, Any],
    *,
    expected_repo: str | None = None,
    expected_pr_number: int | None = None,
    now: datetime | None = None,
) -> str:
    """Validate fast_track_ack_verdict.v1 and return verified 40-char head_sha."""
    if not isinstance(verdict, Mapping):
        raise AutomergeError("INVALID_VERDICT", "Verdict must be a mapping.")
    if verdict.get("schema_version") != ACK_VERDICT_SCHEMA_VERSION:
        raise AutomergeError(
            "INVALID_VERDICT_SCHEMA",
            f"Expected schema_version={ACK_VERDICT_SCHEMA_VERSION!r}, got {verdict.get('schema_version')!r}.",
        )
    if verdict.get("fast_track_eligible") is not True:
        raise AutomergeError("VERDICT_NOT_ELIGIBLE", "fast_track_eligible must be strictly True.")
    verdict_repo = verdict.get("repo")
    if not isinstance(verdict_repo, str) or not REPO_RE.fullmatch(verdict_repo.strip()):
        raise AutomergeError("INVALID_VERDICT_REPO", f"verdict.repo must match 'owner/name', got {verdict_repo!r}.")
    if expected_repo is not None and verdict_repo.strip() != expected_repo.strip():
        raise AutomergeError("VERDICT_REPO_MISMATCH", f"verdict.repo {verdict_repo!r} != expected {expected_repo!r}.")
    verdict_pr_number = verdict.get("pr_number")
    if isinstance(verdict_pr_number, bool) or not isinstance(verdict_pr_number, int) or verdict_pr_number <= 0:
        raise AutomergeError("INVALID_VERDICT_PR_NUMBER", f"verdict.pr_number must be a positive int, got {verdict_pr_number!r}.")
    if expected_pr_number is not None and verdict_pr_number != expected_pr_number:
        raise AutomergeError("VERDICT_PR_NUMBER_MISMATCH", f"verdict.pr_number {verdict_pr_number!r} != PR #{expected_pr_number}.")
    verdict_base_branch = verdict.get("base_branch")
    if not isinstance(verdict_base_branch, str) or not verdict_base_branch.strip():
        raise AutomergeError("MISSING_BASE_BRANCH", "verdict.base_branch must be a non-empty release branch string.")
    try:
        validate_release_branch_date(verdict_base_branch.strip(), now=now)
    except ValueError as exc:
        raise AutomergeError("INVALID_BASE_BRANCH", f"verdict.base_branch invalid: {exc}") from exc
    verdict_base_sha = verdict.get("base_sha")
    if not isinstance(verdict_base_sha, str) or not SHA40_RE.fullmatch(verdict_base_sha.strip()):
        raise AutomergeError("INVALID_VERDICT_BASE_SHA", f"verdict.base_sha must be an exact 40-char hex SHA, got {verdict_base_sha!r}.")
    head_sha = verdict.get("head_sha")
    if not isinstance(head_sha, str) or not SHA40_RE.fullmatch(head_sha):
        raise AutomergeError("INVALID_HEAD_SHA", f"Verdict head_sha must be an exact 40-char hex SHA, got {head_sha!r}.")
    bound_head_sha = verdict.get("bound_head_sha")
    if bound_head_sha is not None:
        if not isinstance(bound_head_sha, str) or bound_head_sha.lower() != head_sha.lower():
            raise AutomergeError(
                "VERDICT_HEAD_SHA_MISMATCH",
                f"verdict.bound_head_sha {bound_head_sha!r} does not match head_sha {head_sha!r}.",
            )
    try:
        _validate_owner_coverage(
            verdict.get("required_owners", ()),
            verdict.get("acks", ()),
            head_sha,
            expected_pr_number=verdict_pr_number,
            expected_repo=verdict_repo.strip(),
        )
    except ReceiptValidationError as exc:
        raise AutomergeError("INVALID_ACK_VERDICT", str(exc)) from exc
    return head_sha.lower()


def validate_required_ci_checks(check_runs: Sequence[Mapping[str, Any]]) -> None:
    """Enforce Fail-Closed COMPLETED + SUCCESS for all 8 required CI checks."""
    latest_by_name: dict[str, Mapping[str, Any]] = {}
    for run in check_runs:
        if not isinstance(run, Mapping):
            continue
        name = run.get("name")
        if not isinstance(name, str) or not name:
            continue
        existing = latest_by_name.get(name)
        if existing is None:
            latest_by_name[name] = run
        else:
            existing_id = int(existing.get("id", 0) or 0)
            current_id = int(run.get("id", 0) or 0)
            if current_id >= existing_id:
                latest_by_name[name] = run

    missing: list[str] = []
    failed: list[str] = []
    for required_name in REQUIRED_CI_CHECKS:
        run = latest_by_name.get(required_name)
        if run is None:
            missing.append(required_name)
            continue
        status = str(run.get("status", "")).upper()
        conclusion = str(run.get("conclusion", "")).upper()
        if status != "COMPLETED" or conclusion != "SUCCESS":
            failed.append(f"{required_name} (status={status or 'NONE'}, conclusion={conclusion or 'NONE'})")

    if missing or failed:
        details: list[str] = []
        if missing:
            details.append(f"missing: {', '.join(missing)}")
        if failed:
            details.append(f"non-passing: {', '.join(failed)}")
        raise AutomergeError(
            "L06_REQUIRED_CI_GATE_FAILED",
            f"Required CI whitelist failed closed: {'; '.join(details)}.",
        )


def validate_pr_state(
    pr: Mapping[str, Any],
    *,
    expected_head_sha: str,
    expected_base_branch: str | None = None,
    expected_base_sha: str | None = None,
    now: datetime | None = None,
) -> tuple[str, str]:
    """Validate PR draft status, mergeability, labels, base branch, and head SHA."""
    base_branch = str(pr.get("base_branch", ""))
    try:
        validate_release_branch_date(base_branch, now=now)
    except ValueError as exc:
        raise AutomergeError(
            "INVALID_BASE_BRANCH",
            f"PR base_branch invalid: {exc}",
        ) from exc
    if expected_base_branch is not None and base_branch != expected_base_branch:
        raise AutomergeError(
            "BASE_BRANCH_MISMATCH",
            f"PR base_branch {base_branch!r} does not match verdict base_branch {expected_base_branch!r}.",
        )

    pr_head_sha = str(pr.get("head_sha", "")).lower()
    if not SHA40_RE.fullmatch(pr_head_sha) or pr_head_sha != expected_head_sha.lower():
        raise CasShaMismatchError(
            f"PR head_sha {pr_head_sha!r} does not match verified verdict head_sha {expected_head_sha!r}."
        )

    if pr.get("draft") is True or pr.get("is_draft") is True:
        raise AutomergeError("PR_IS_DRAFT", "Draft pull requests cannot be fast-track merged.")

    mergeable = str(pr.get("mergeable", "")).upper()
    if mergeable != "MERGEABLE":
        raise AutomergeError(
            "PR_NOT_MERGEABLE",
            f"PR mergeable must be 'MERGEABLE', got {pr.get('mergeable')!r}.",
        )

    labels = _extract_label_names(pr.get("labels", ()))
    blocked = sorted(labels & BLOCKING_LABELS)
    if blocked:
        raise AutomergeError(
            "BLOCKING_LABEL_PRESENT",
            f"PR has blocking label(s): {', '.join(blocked)}.",
        )

    base_sha = str(pr.get("base_sha", "")).lower()
    if not SHA40_RE.fullmatch(base_sha):
        raise AutomergeError("INVALID_BASE_SHA", f"PR base_sha must be 40-char hex, got {base_sha!r}.")
    if expected_base_sha is not None and base_sha != expected_base_sha.strip().lower():
        raise AutomergeError(
            "BASE_SHA_MISMATCH",
            f"PR base_sha {base_sha!r} does not match verified verdict base_sha {expected_base_sha!r}; "
            "release branch advanced, refusing stale ACK replay.",
        )

    return base_branch, base_sha


FORBIDDEN_FAST_TRACK_WORKFLOW_PREFIX = ".github/workflows/fast-track-"
PR_FILES_MAX = 3000


def validate_pr_changed_files_for_fast_track(
    changed_files: Sequence[Mapping[str, Any]],
    *,
    declared_changed_files: int | None = None,
) -> None:
    """Fail-closed guard: PRs modifying .github/workflows/fast-track-* cannot auto-merge."""
    if not changed_files:
        raise AutomergeError(
            "EMPTY_PR_CHANGED_FILES",
            "PR changed_files list is empty; refusing fast-track automerge fail-closed.",
        )
    if len(changed_files) >= PR_FILES_MAX:
        raise AutomergeError(
            "PR_CHANGED_FILES_LIMIT_EXCEEDED",
            f"PR changed_files length {len(changed_files)} reached or exceeded GitHub REST "
            f"{PR_FILES_MAX}-file truncation cap; refusing fast-track automerge fail-closed.",
        )
    if isinstance(declared_changed_files, int) and not isinstance(declared_changed_files, bool):
        if declared_changed_files >= PR_FILES_MAX:
            raise AutomergeError(
                "PR_CHANGED_FILES_LIMIT_EXCEEDED",
                f"PR declared changed_files={declared_changed_files} reached or exceeded GitHub REST "
                f"{PR_FILES_MAX}-file truncation cap; refusing fast-track automerge fail-closed.",
            )
        if declared_changed_files != len(changed_files):
            raise AutomergeError(
                "PR_CHANGED_FILES_COUNT_MISMATCH",
                f"PR declared changed_files={declared_changed_files} != loaded={len(changed_files)}.",
            )
    for entry in changed_files:
        if not isinstance(entry, Mapping):
            raise AutomergeError("INVALID_PR_FILE_ENTRY", "PR changed_files entry must be a mapping.")
        filename = entry.get("filename")
        if not isinstance(filename, str) or not filename.strip():
            raise AutomergeError("INVALID_PR_FILE_ENTRY", "PR changed_files entry missing filename.")
        candidates = [filename]
        prev = entry.get("previous_filename")
        if isinstance(prev, str) and prev.strip():
            candidates.append(prev)
        for raw_path in candidates:
            norm = raw_path.strip().replace("\\", "/")
            while norm.startswith("./"):
                norm = norm[2:]
            norm = norm.lstrip("/")
            if norm.lower().startswith(FORBIDDEN_FAST_TRACK_WORKFLOW_PREFIX):
                raise AutomergeError(
                    "FORBIDDEN_FAST_TRACK_WORKFLOW_MODIFICATION",
                    f"PR touches fast-track workflow definition {raw_path!r}; "
                    "fast-track automerge is forbidden, require strict manual Owner review.",
                )


def build_receipt_ref(pr_number: int, head_sha: str) -> str:
    """Return the protected Git Ref path for a fast-track receipt."""
    return f"refs/fast-track/receipts/{pr_number}-{head_sha.lower()}"
