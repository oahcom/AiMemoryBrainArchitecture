#!/usr/bin/env python3
"""Claim identity, PR-binding, and release-promotion ancestry helpers.

Extracted from ``scripts/ci/check_work_item_uniqueness.py`` so that claim
authorization and release-promotion carryover verification live in a dedicated
module under the 1,000-line ceiling while preserving all re-exported symbols on
``check_work_item_uniqueness``.
"""

from __future__ import annotations

import subprocess
from typing import Any, Callable

try:  # run directly: python scripts/ci/check_work_item_uniqueness.py
    import release_promotion_claim as _release_promotion
except ImportError:  # imported as scripts.ci.check_work_item_uniqueness
    from scripts.ci import release_promotion_claim as _release_promotion

DEFAULT_GIT_TIMEOUT = 60


def try_git_text(
    *args: str, timeout: int = DEFAULT_GIT_TIMEOUT
) -> subprocess.CompletedProcess[str] | None:
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            timeout=timeout,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result


def event_matches_claim_identity(event: dict, claim: dict | None) -> bool:
    """The negative identity checks a v2 PR_BOUND event must survive.

    A matching pull request number and claim-ref SHA are necessary but not
    sufficient: the event may only confirm what the claim already records.

    * ``issue_number`` must equal the claim's. A claim that records an issue
      must be matched by an event that records it; a claim that records none
      can never be given one by an event.
    * ``source_branch`` must equal the claim's. Equality is a negative check
      only — protocol R4: a branch name is not proof of pull request identity,
      so it can veto a binding but never authorize one.

    ``schema_version: 1`` events assert neither field, so there is nothing to
    contradict: they are read under the contract that was in force when they
    were published and keep authorizing (protocol R4.1.1). Twelve such events
    exist on main, and one of them — AID-2026-466 -> #1881 — binds a claim that
    records ``issue_number: 1701``. Comparing its absent field against the
    claim's would revoke a binding that already decided a merge, so the
    comparison is scoped to the version that introduced the field. A v2 event
    missing either field is rejected by read_aid_claim_events.
    """
    if event.get("schema_version", 1) < 2:
        return True
    claim = claim if isinstance(claim, dict) else {}
    if event.get("issue_number") != claim.get("issue_number"):
        return False
    claim_branch = claim.get("source_branch")
    if not isinstance(claim_branch, str) or event.get("source_branch") != claim_branch:
        return False
    return True


def event_binds_claim(
    events: dict[str, list[dict]],
    work_item_id: str,
    pull_request: int,
    claim_ref_sha: str,
    claim: dict | None = None,
) -> bool:
    matching = [
        event
        for event in events.get(work_item_id, [])
        if event.get("event_type") == "PR_BOUND"
        and event.get("work_item_id") == work_item_id
        and event.get("related_pr") == pull_request
        and event.get("claim_ref_sha") == claim_ref_sha
        and event_matches_claim_identity(event, claim)
    ]
    # Zero matches is not bound; two or more exact matches are ambiguous.
    return len(matching) == 1


def a_claim_authorises(
    record: dict,
    pull_request: int | None,
    events: dict[str, list[dict]] | None = None,
    claim_ref_sha: str | None = None,
) -> bool:
    """A CLAIMED record authorises only its explicit PR number or one exact event.

    A push remains post-merge and needs no PR binding. Multiple matching events
    are treated as ambiguous and therefore do not authorise.
    """
    if record.get("status") != "CLAIMED":
        return False
    if pull_request is None:
        return True
    claim = record.get("claim")
    if isinstance(claim, dict) and claim.get("pull_request_number") == pull_request:
        return True
    return bool(
        events is not None
        and claim_ref_sha
        and event_binds_claim(
            events,
            record.get("work_item_id", ""),
            pull_request,
            claim_ref_sha,
            claim if isinstance(claim, dict) else None,
        )
    )


def is_own_claim(
    claim: dict,
    pull_request: int | None,
    repository: str | None,
    a_record: dict | None = None,
    pull_request_head_ref: str | None = None,
) -> bool:
    """Exempt an exact B owner or a verified legacy null-bound A projection.

    An explicit B pull_request binding is authoritative and is never
    overridden by branch evidence. A null-bound B row is exempt only when
    its exact A-claim reservation ref and corresponding live A record prove
    the current PR's source branch. This B projection fallback does not
    authorize the A record; A authorization still requires its explicit PR
    number or one exact PR_BOUND event.
    """
    if (
        claim.get("status") != "CLAIMED"
        or pull_request is None
        or repository is None
        or claim.get("repository") != repository
    ):
        return False

    b_pull_request = claim.get("pull_request")
    if b_pull_request is not None:
        return b_pull_request == pull_request

    work_item_id = claim.get("work_item_id")
    reservation = claim.get("reservation")
    if not isinstance(reservation, dict):
        return False
    if reservation.get("ref") != f"refs/heads/aid-claims/{work_item_id}":
        return False

    if not isinstance(a_record, dict):
        return False
    if a_record.get("work_item_id") != work_item_id:
        return False
    if a_record.get("status") != "CLAIMED":
        return False

    a_claim = a_record.get("claim")
    if not isinstance(a_claim, dict):
        return False

    a_pull_request = a_claim.get("pull_request_number")
    if a_pull_request is not None and a_pull_request != pull_request:
        return False

    source_branch = a_claim.get("source_branch")
    return (
        isinstance(source_branch, str)
        and bool(source_branch)
        and source_branch != "manual"
        and isinstance(pull_request_head_ref, str)
        and bool(pull_request_head_ref)
        and source_branch == pull_request_head_ref
    )


def resolve_promoted_carryovers(
    *,
    introduced: set[str] | dict[str, Any],
    base_map: dict[str, Any],
    a_claims: dict[str, str],
    a_records: dict[str, dict],
    claims: list[dict],
    event_records: dict[str, list[dict]],
    event_problems_by_id: dict[str, list[str]],
    registry_ref: str | None,
    pull_request: int | None,
    head: str,
    pull_request_base_ref: str | None,
    pull_request_head_ref: str | None,
    repository: str | None,
    pull_request_head_repo: str | None,
    pull_request_head_sha: str | None = None,
    remote: str | None,
    aid_claims_prefix: str,
    root: str,
    try_git_fn: Callable[..., subprocess.CompletedProcess[str] | None] = try_git_text,
    pr_info_fn=None,
    resolve_promotion_from_pr: bool = False,
) -> dict[str, str]:
    """Identify work items legitimately carried over on a release -> main PR."""
    promoted_carryovers: dict[str, str] = {}
    if not (registry_ref and pull_request is not None):
        return promoted_carryovers
    if not resolve_promotion_from_pr and not _release_promotion.is_release_promotion_context(
            base_branch=pull_request_base_ref,
            head_branch=pull_request_head_ref,
            repository=repository,
            head_repository=pull_request_head_repo,
    ):
        return promoted_carryovers

    eff_base_ref = pull_request_base_ref
    eff_head_ref = pull_request_head_ref
    eff_head_repo = pull_request_head_repo
    eff_head_sha = pull_request_head_sha
    resolved_from_api = False

    ledger_map = {claim["work_item_id"]: claim for claim in claims}
    for work_item_id in sorted(introduced):
        if (
            work_item_id in base_map
            or work_item_id not in a_claims
            or work_item_id not in ledger_map
            or event_problems_by_id.get(work_item_id)
        ):
            continue
        record = a_records.get(work_item_id)
        row = ledger_map[work_item_id]
        reservation = row.get("reservation")
        reservation = reservation if isinstance(reservation, dict) else {}
        if (
            record is None
            or record.get("status") != "CLAIMED"
            or reservation.get("ref") != f"{aid_claims_prefix}{work_item_id}"
            or reservation.get("ref_commit_sha") != a_claims[work_item_id]
            or row.get("status") != record.get("status")
        ):
            continue
        if a_claim_authorises(
            record, pull_request, event_records, a_claims[work_item_id]
        ):
            continue
        claim_block = record.get("claim")
        claiming_pr = (
            claim_block.get("pull_request_number")
            if isinstance(claim_block, dict)
            else None
        )
        if claiming_pr is None:
            pr_bound_prs = [
                event.get("related_pr")
                for event in event_records.get(work_item_id, [])
                if event.get("event_type") == "PR_BOUND"
                and event.get("work_item_id") == work_item_id
                and event.get("claim_ref_sha") == a_claims[work_item_id]
                and event_matches_claim_identity(
                    event,
                    claim_block if isinstance(claim_block, dict) else None,
                )
                and isinstance(event.get("related_pr"), int)
            ]
            if len(pr_bound_prs) == 1:
                claiming_pr = pr_bound_prs[0]
        row_owner = row.get("pull_request")
        if row_owner is not None and row_owner != claiming_pr:
            continue
        if resolve_promotion_from_pr and not resolved_from_api:
            if not repository:
                return promoted_carryovers
            (
                eff_base_ref,
                eff_head_ref,
                eff_head_repo,
                eff_head_sha,
                promotion_pr_event,
            ) = _release_promotion.resolve_pull_request_promotion_identity(
                pull_request, repository, pr_info_fn=pr_info_fn
            )
            resolved_from_api = True
            if not _release_promotion.is_release_promotion_context(
                base_branch=eff_base_ref, head_branch=eff_head_ref,
                repository=repository, head_repository=eff_head_repo,
                promotion_pr_event=promotion_pr_event,
            ):
                return promoted_carryovers
        ok, note = _release_promotion.verify_release_promotion_carryover(
            work_item_id=work_item_id,
            claiming_pr=claiming_pr,
            head_commit=head,
            pr_head_sha=eff_head_sha,
            base_branch=eff_base_ref,
            head_branch=eff_head_ref,
            repository=repository,
            head_repository=eff_head_repo,
            remote=remote,
            manifest_path=f"{root}/{work_item_id}/manifest.yaml",
            try_git_fn=try_git_fn,
            pr_info_fn=pr_info_fn,
            promotion_pr_event=promotion_pr_event if resolved_from_api else None,
        )
        if ok:
            promoted_carryovers[work_item_id] = note
    return promoted_carryovers
