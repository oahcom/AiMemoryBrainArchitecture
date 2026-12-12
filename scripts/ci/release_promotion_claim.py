#!/usr/bin/env python3
"""Fail-closed release-promotion carryover verification for work-item claims.

When a feature pull request (#Q) claims an AID work-item ID and merges into a
daily release branch (``release/YYYY-MM-DD``), a subsequent promotion pull
request (#P, ``release/YYYY-MM-DD -> main``) introduces that work-item into
``main`` while the immutable claim ref remains bound to #Q.

This module verifies — fail-closed and without relaxing ownership for ordinary
pull requests — that a claimed work item may be carried into ``main`` by #P
only when ALL of the following hold:

1. #P is a same-repository promotion PR from an exact valid calendar branch
   ``release/YYYY-MM-DD`` into ``main``.
2. ``refs/heads/<head_branch>`` exists on the target remote (when ``remote``
   is configured).
3. The claiming PR #Q is verified via the GitHub API to be ``MERGED`` into a
   valid ``release/YYYY-MM-DD`` branch of the same repository, with a valid
   40-character ``merge_commit_sha``.
4. ``merge_commit_sha`` is a true Git ancestor of the candidate ``head_commit``
   (``git merge-base --is-ancestor``).
5. ``merge_commit_sha`` itself contains ``manifest_path`` and that manifest
   declares ``work_item_id``.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from datetime import date, timedelta
from typing import Any, Callable

import yaml

try:
    from scripts.ci.check_pr_base_release_guard import (
        CARRYOVER_LABEL,
        MetadataError as ReleaseGuardMetadataError,
        current_cst_date,
        has_stale_carryover_exception,
        parse_event as parse_pr_event,
        valid_release_branch as guard_valid_release_branch,
    )
except ImportError:
    from check_pr_base_release_guard import (
        CARRYOVER_LABEL,
        MetadataError as ReleaseGuardMetadataError,
        current_cst_date,
        has_stale_carryover_exception,
        parse_event as parse_pr_event,
        valid_release_branch as guard_valid_release_branch,
    )

ACTIVE_RELEASE_MAX_AGE_DAYS = 1
RELEASE_BRANCH_RE = re.compile(r"^release/(\d{4}-\d{2}-\d{2})$")
SHA40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
API_BASE = "https://api.github.com"
API_TIMEOUT = 15
STAGE0_IDENTIFIER_STATUS = (
    "coordinator_verified_unique_see_identifier_evidence"
)


class PromotionVerificationIncomplete(Exception):
    """Raised when promotion carryover cannot be verified (fail-closed)."""


def _parse_release_branch_date(ref: str | None) -> date | None:
    """Parse ``release/YYYY-MM-DD`` via the Active Release guard SSOT."""
    if not isinstance(ref, str) or ref != ref.strip():
        return None
    return guard_valid_release_branch(ref)


def _event_from_env_for_head(head_branch: str) -> dict[str, Any] | None:
    """Best-effort fail-closed read of GITHUB_EVENT_PATH for carryover auth."""
    event_path = (os.environ.get("GITHUB_EVENT_PATH") or "").strip()
    if not event_path or not os.path.isfile(event_path):
        return None
    try:
        event = parse_pr_event(event_path)
    except ReleaseGuardMetadataError:
        return None
    if event.get("head_ref") != head_branch or event.get("base_ref") != "main":
        return None
    return event


def validate_release_branch_window(
    ref: str | None,
    *,
    today: date | None = None,
    stale_carryover_authorized: bool = False,
    promotion_pr_event: dict[str, Any] | None = None,
) -> tuple[bool, str]:
    """Enforce Active Release CST date-window SSOT (fail-closed).

    - Rejects syntactically/calendar-invalid refs.
    - Unconditionally rejects future release branches (``branch_date > today``),
      e.g. ``release/2099-12-31``, even if stale carryover flags are set.
    - Allows active release branches within ``0..1`` CST days of ``today``.
    - Rejects expired/stale release branches (``age > 1`` CST day) unless an
      explicit defect-carryover exception is authorized (``stale_carryover_authorized``
      or ``has_stale_carryover_exception(event)`` from the PR guard SSOT).
    """
    parsed = _parse_release_branch_date(ref)
    if parsed is None or not isinstance(ref, str):
        return False, f"invalid release branch {ref!r}"
    today_cst = today if today is not None else current_cst_date()
    if parsed > today_cst:
        return (
            False,
            f"future release branch {ref} is forbidden (today CST is {today_cst.isoformat()})",
        )
    age = today_cst - parsed
    if age <= timedelta(days=ACTIVE_RELEASE_MAX_AGE_DAYS):
        return True, f"active release branch {ref} (age={age.days}d)"
    if stale_carryover_authorized:
        return True, f"stale release branch {ref} authorized by explicit carryover"
    event = promotion_pr_event if promotion_pr_event is not None else _event_from_env_for_head(ref)
    if isinstance(event, dict) and has_stale_carryover_exception(event):
        return True, f"stale release branch {ref} authorized by PR carryover exception"
    return (
        False,
        f"expired release branch {ref} is {age.days} CST days old "
        f"(max {ACTIVE_RELEASE_MAX_AGE_DAYS}d) without explicit carryover authorization "
        f"(label '{CARRYOVER_LABEL}' or non-placeholder STALE_RELEASE_CARRYOVER_REASON)",
    )


def valid_release_branch(
    ref: str | None,
    *,
    today: date | None = None,
    stale_carryover_authorized: bool = False,
    promotion_pr_event: dict[str, Any] | None = None,
) -> bool:
    """Return True only for a valid calendar ``release/YYYY-MM-DD`` inside the Active Release SSOT window."""
    ok, _ = validate_release_branch_window(
        ref,
        today=today,
        stale_carryover_authorized=stale_carryover_authorized,
        promotion_pr_event=promotion_pr_event,
    )
    return ok


def is_release_promotion_context(
    *,
    base_branch: str | None,
    head_branch: str | None,
    repository: str | None,
    head_repository: str | None,
    today: date | None = None,
    stale_carryover_authorized: bool = False,
    promotion_pr_event: dict[str, Any] | None = None,
) -> bool:
    """Return True only for a same-repository active/authorized ``release/YYYY-MM-DD -> main`` PR."""
    if base_branch != "main":
        return False
    if not valid_release_branch(
        head_branch,
        today=today,
        stale_carryover_authorized=stale_carryover_authorized,
        promotion_pr_event=promotion_pr_event,
    ):
        return False
    if (
        not isinstance(repository, str)
        or "/" not in repository
        or not repository.strip()
        or repository != repository.strip()
    ):
        return False
    if (
        not isinstance(head_repository, str)
        or not head_repository.strip()
        or head_repository != head_repository.strip()
    ):
        return False
    return head_repository.casefold() == repository.casefold()


def _github_token() -> str:
    token = (
        os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    ).strip()
    if not token:
        raise PromotionVerificationIncomplete(
            "GITHUB_TOKEN is missing; release-promotion source PR cannot be verified"
        )
    return token


def fetch_pull_request_info(
    pull_request: int,
    repository: str,
    token: str | None = None,
) -> dict[str, Any]:
    """Fetch read-only pull request metadata from GitHub REST API."""
    resolved_token = token if token is not None else _github_token()
    url = f"{API_BASE}/repos/{repository}/pulls/{pull_request}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {resolved_token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "aimba-release-promotion-claim-gate",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=API_TIMEOUT) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        OSError,
        json.JSONDecodeError,
        UnicodeDecodeError,
    ) as exc:
        raise PromotionVerificationIncomplete(
            f"GitHub API /repos/{repository}/pulls/{pull_request} failed: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise PromotionVerificationIncomplete(
            f"pull request {pull_request} response is not a JSON object"
        )
    return payload


def resolve_pull_request_promotion_identity(
    pull_request: int,
    repository: str,
    *,
    pr_info_fn: Callable[[int, str], dict[str, Any]] | None = None,
) -> tuple[str, str, str | None, str, dict[str, Any]]:
    """Resolve authoritative PR base/head refs, head repo, head SHA, and carryover event via API."""
    fetcher = pr_info_fn if pr_info_fn is not None else fetch_pull_request_info
    payload = fetcher(pull_request, repository)
    if not isinstance(payload, dict):
        raise PromotionVerificationIncomplete(
            f"pull request {pull_request} metadata is not a JSON object"
        )
    base = payload.get("base")
    head = payload.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict):
        raise PromotionVerificationIncomplete(
            f"pull request {pull_request} metadata lacks base/head objects"
        )
    base_ref = base.get("ref")
    head_ref = head.get("ref")
    head_sha = head.get("sha")
    if not isinstance(base_ref, str) or not base_ref.strip():
        raise PromotionVerificationIncomplete(f"pull request {pull_request} lacks base.ref")
    if not isinstance(head_ref, str) or not head_ref.strip():
        raise PromotionVerificationIncomplete(f"pull request {pull_request} lacks head.ref")
    if not isinstance(head_sha, str) or not SHA40_RE.fullmatch(head_sha):
        raise PromotionVerificationIncomplete(f"pull request {pull_request} lacks valid head.sha")
    head_repo = head.get("repo")
    head_repo_name = head_repo.get("full_name") if isinstance(head_repo, dict) else None
    raw_labels = payload.get("labels")
    labels: list[str] = []
    if isinstance(raw_labels, list):
        for item in raw_labels:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                labels.append(item["name"])
            elif isinstance(item, str):
                labels.append(item)
    body = payload.get("body") if isinstance(payload.get("body"), str) else ""
    promotion_pr_event: dict[str, Any] = {
        "base_ref": base_ref,
        "head_ref": head_ref,
        "labels": labels,
        "body": body,
    }
    return (
        base_ref,
        head_ref,
        head_repo_name if isinstance(head_repo_name, str) else None,
        head_sha,
        promotion_pr_event,
    )


def _manifest_declares_id(raw_yaml: str, work_item_id: str) -> bool:
    """Return True if parsed manifest YAML declares ``work_item_id``."""
    try:
        data = yaml.safe_load(raw_yaml)
    except yaml.YAMLError:
        return False
    if not isinstance(data, dict):
        return False
    top_id = data.get("work_item_id")
    legacy_id = data.get("aid")
    if top_id is not None and legacy_id is not None and top_id != legacy_id:
        return False
    declared = top_id if top_id is not None else legacy_id
    if declared is not None:
        return declared == work_item_id
    if data.get("record_type") == "STAGE_0_WORK_ITEM_REGISTRATION":
        work_item = data.get("work_item")
        if (
            isinstance(work_item, dict)
            and work_item.get("identifier_status") == STAGE0_IDENTIFIER_STATUS
        ):
            return work_item.get("proposed_id") == work_item_id
    return False


def _remote_release_branch_tip(
    remote: str,
    head_branch: str,
    try_git_fn: Callable[..., subprocess.CompletedProcess[str] | None],
) -> str | None:
    expected_ref = f"refs/heads/{head_branch}"
    result = try_git_fn("ls-remote", "--heads", remote, expected_ref)
    if result is None or result.returncode != 0:
        detail = "" if result is None else result.stderr.strip()
        raise PromotionVerificationIncomplete(
            f"cannot verify {expected_ref} on {remote}: "
            f"{detail or 'git ls-remote failed'}"
        )
    matched_shas: list[str] = []
    for line in result.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if ref.strip() == expected_ref:
            candidate = sha.strip()
            if not SHA40_RE.fullmatch(candidate):
                return None
            matched_shas.append(candidate)
    return matched_shas[0] if len(matched_shas) == 1 else None


def verify_release_promotion_carryover(
    *,
    work_item_id: str,
    claiming_pr: int | None,
    head_commit: str,
    pr_head_sha: str | None = None,
    base_branch: str | None,
    head_branch: str | None,
    repository: str | None,
    head_repository: str | None,
    remote: str | None,
    manifest_path: str,
    try_git_fn: Callable[..., subprocess.CompletedProcess[str] | None],
    pr_info_fn: Callable[[int, str], dict[str, Any]] | None = None,
    today: date | None = None,
    stale_carryover_authorized: bool = False,
    promotion_pr_event: dict[str, Any] | None = None,
) -> tuple[bool, str]:
    """Verify whether ``work_item_id`` is a valid release-promotion carryover.

    Returns ``(True, audit_note)`` only when every anti-forgery check succeeds.
    Returns ``(False, reason)`` when the PR is not a valid promotion or the
    claiming PR does not satisfy ancestry/merge/manifest proof.
    Raises ``PromotionVerificationIncomplete`` when verification is required
    for a promotion PR but external evidence (API or git) is unavailable.
    """
    window_ok, window_reason = validate_release_branch_window(
        head_branch,
        today=today,
        stale_carryover_authorized=stale_carryover_authorized,
        promotion_pr_event=promotion_pr_event,
    )
    if not window_ok:
        return False, window_reason
    if not is_release_promotion_context(
        base_branch=base_branch,
        head_branch=head_branch,
        repository=repository,
        head_repository=head_repository,
        today=today,
        stale_carryover_authorized=stale_carryover_authorized,
        promotion_pr_event=promotion_pr_event,
    ):
        return False, "not a same-repository release/YYYY-MM-DD -> main promotion"

    assert repository is not None
    assert head_branch is not None

    if (
        not isinstance(claiming_pr, int)
        or isinstance(claiming_pr, bool)
        or claiming_pr <= 0
    ):
        return False, "claim has no valid bound pull request number"

    if not SHA40_RE.fullmatch(head_commit):
        return False, f"invalid candidate head commit {head_commit!r}"

    if pr_head_sha is not None:
        if not isinstance(pr_head_sha, str) or not SHA40_RE.fullmatch(pr_head_sha):
            return False, f"invalid PR source head commit {pr_head_sha!r}"
        head_anc = try_git_fn("merge-base", "--is-ancestor", pr_head_sha, head_commit)
        if head_anc is None:
            raise PromotionVerificationIncomplete(
                f"cannot check ancestry of PR source head {pr_head_sha} in {head_commit}"
            )
        if head_anc.returncode != 0:
            return (
                False,
                f"PR source head {pr_head_sha} is not an ancestor of candidate {head_commit}",
            )
        source_head_sha = pr_head_sha
    else:
        source_head_sha = head_commit

    if remote:
        remote_tip_sha = _remote_release_branch_tip(remote, head_branch, try_git_fn)
        if remote_tip_sha is None:
            return (
                False,
                f"remote {remote} does not carry refs/heads/{head_branch}",
            )
        have_tip = try_git_fn("cat-file", "-e", f"{remote_tip_sha}^{{commit}}")
        if have_tip is None or have_tip.returncode != 0:
            try_git_fn("fetch", "--no-tags", remote, f"refs/heads/{head_branch}")
            have_tip = try_git_fn("cat-file", "-e", f"{remote_tip_sha}^{{commit}}")
            if have_tip is None or have_tip.returncode != 0:
                raise PromotionVerificationIncomplete(
                    f"cannot inspect remote tip {remote_tip_sha} for "
                    f"refs/heads/{head_branch} on {remote}"
                )
        remote_anc = try_git_fn(
            "merge-base", "--is-ancestor", source_head_sha, remote_tip_sha
        )
        if remote_anc is None:
            raise PromotionVerificationIncomplete(
                f"cannot check ancestry of {source_head_sha} in remote tip {remote_tip_sha}"
            )
        if remote_anc.returncode != 0:
            return (
                False,
                f"PR source head {source_head_sha} is not an ancestor of "
                f"{remote} refs/heads/{head_branch} ({remote_tip_sha})",
            )

    fetcher = pr_info_fn if pr_info_fn is not None else fetch_pull_request_info
    payload = fetcher(claiming_pr, repository)
    if not isinstance(payload, dict):
        raise PromotionVerificationIncomplete(
            f"pull request {claiming_pr} metadata is not a JSON object"
        )

    merged_at = payload.get("merged_at")
    if not isinstance(merged_at, str) or not merged_at.strip():
        return (
            False,
            f"claiming pull request #{claiming_pr} is not merged",
        )

    pr_base = payload.get("base")
    if not isinstance(pr_base, dict):
        return False, f"claiming pull request #{claiming_pr} lacks base metadata"
    pr_base_ref = pr_base.get("ref")
    if not valid_release_branch(
        pr_base_ref,
        today=today,
        stale_carryover_authorized=stale_carryover_authorized,
        promotion_pr_event=promotion_pr_event,
    ):
        return (
            False,
            f"claiming pull request #{claiming_pr} merged into non-release base "
            f"{pr_base_ref!r}",
        )
    if pr_base_ref != head_branch:
        return (
            False,
            f"claiming pull request #{claiming_pr} base branch "
            f"{pr_base_ref!r} does not match promotion head branch {head_branch!r}",
        )
    pr_base_repo = pr_base.get("repo")
    if isinstance(pr_base_repo, dict):
        pr_base_repo_name = pr_base_repo.get("full_name")
        if (
            isinstance(pr_base_repo_name, str)
            and pr_base_repo_name.strip().casefold() != repository.casefold()
        ):
            return (
                False,
                f"claiming pull request #{claiming_pr} base repo "
                f"{pr_base_repo_name!r} does not match {repository!r}",
            )

    merge_commit_sha = payload.get("merge_commit_sha")
    if not isinstance(merge_commit_sha, str) or not SHA40_RE.fullmatch(
        merge_commit_sha
    ):
        return (
            False,
            f"claiming pull request #{claiming_pr} lacks a valid merge_commit_sha",
        )

    ancestor = try_git_fn(
        "merge-base", "--is-ancestor", merge_commit_sha, source_head_sha
    )
    if ancestor is None:
        raise PromotionVerificationIncomplete(
            f"cannot check ancestry of {merge_commit_sha} in {source_head_sha}"
        )
    if ancestor.returncode != 0:
        return (
            False,
            f"claiming pull request #{claiming_pr} merge commit "
            f"{merge_commit_sha} is not an ancestor of {source_head_sha}",
        )

    manifest_show = try_git_fn("show", f"{merge_commit_sha}:{manifest_path}")
    if manifest_show is None or manifest_show.returncode != 0:
        return (
            False,
            f"claiming pull request #{claiming_pr} merge commit "
            f"{merge_commit_sha} does not contain {manifest_path}",
        )

    if not _manifest_declares_id(manifest_show.stdout, work_item_id):
        return (
            False,
            f"manifest {manifest_path} at claiming pull request #{claiming_pr} "
            f"merge commit {merge_commit_sha} does not declare {work_item_id}",
        )

    return (
        True,
        f"verified release promotion {head_branch} -> {base_branch}: "
        f"claiming PR #{claiming_pr} merged into {pr_base_ref} "
        f"(merge_commit={merge_commit_sha[:12]}, ancestor of {source_head_sha[:12]})",
    )


def resolve_claim_validation_pr(
    *,
    record: dict,
    work_item_id: str,
    pull_request: int | None,
    effective: int | None,
    head_commit: str,
    pr_head_sha: str | None = None,
    base_branch: str | None,
    head_branch: str | None,
    repository: str | None,
    head_repository: str | None,
    remote: str,
    manifest_path: str,
    try_git_fn=None,
    pr_info_fn=None,
    resolve_promotion_from_pr: bool = False,
    incomplete_exc_cls=PromotionVerificationIncomplete,
    today: date | None = None,
) -> tuple[int | None, int | None, str | None]:
    """Return (validate_pull_request, validate_effective, promotion_note)."""
    if pull_request is not None and record.get("status") == "CLAIMED":
        claim_block = record.get("claim")
        recorded_pr = (
            claim_block.get("pull_request_number")
            if isinstance(claim_block, dict)
            else None
        )
        claiming_pr = recorded_pr if effective is None else effective
        if claiming_pr not in (None, -1) and claiming_pr != pull_request:
            try:
                promotion_pr_event: dict[str, Any] | None = None
                if resolve_promotion_from_pr and repository:
                    (
                        base_branch,
                        head_branch,
                        head_repository,
                        pr_head_sha,
                        promotion_pr_event,
                    ) = resolve_pull_request_promotion_identity(
                        pull_request, repository, pr_info_fn=pr_info_fn
                    )
                ok, note = verify_release_promotion_carryover(
                    work_item_id=work_item_id,
                    claiming_pr=claiming_pr,
                    head_commit=head_commit,
                    pr_head_sha=pr_head_sha,
                    base_branch=base_branch,
                    head_branch=head_branch,
                    repository=repository,
                    head_repository=head_repository,
                    remote=remote,
                    manifest_path=manifest_path,
                    try_git_fn=try_git_fn,
                    pr_info_fn=pr_info_fn,
                    today=today,
                    promotion_pr_event=promotion_pr_event,
                )
            except PromotionVerificationIncomplete as exc:
                raise incomplete_exc_cls(str(exc)) from exc
            if ok:
                return None, None, f"{work_item_id}: {note}"
    return pull_request, effective, None
