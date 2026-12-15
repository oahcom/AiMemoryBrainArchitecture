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

try:  # imported as scripts.ci.work_item_claim_ancestry
    from scripts.ci import release_promotion_claim as _release_promotion
    from scripts.ci.work_item_claim_refs import (
        a_claim_authorises,
        event_matches_claim_identity,
    )
except ImportError:  # run directly: python scripts/ci/check_work_item_uniqueness.py
    import release_promotion_claim as _release_promotion  # type: ignore[no-redef]
    from work_item_claim_refs import (  # type: ignore[no-redef]
        a_claim_authorises,
        event_matches_claim_identity,
    )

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



def _resolve_manifest_path(
    work_item_id: str,
    *,
    root: str,
    head_map: dict[str, Any] | None,
    head: str,
    try_git_fn: Callable[..., subprocess.CompletedProcess[str] | None],
) -> str:
    """Resolve the exact manifest path (.yaml or .yml) for a work item."""
    if head_map:
        entry = head_map.get(work_item_id)
        if isinstance(entry, str) and entry:
            return entry
        if isinstance(entry, (list, tuple)) and entry:
            first = entry[0]
            if isinstance(first, str) and first:
                return first
    for ext in ("yaml", "yml"):
        candidate = f"{root}/{work_item_id}/manifest.{ext}"
        probe = try_git_fn("cat-file", "-e", f"{head}:{candidate}")
        if probe is not None and probe.returncode == 0:
            return candidate
    return f"{root}/{work_item_id}/manifest.yaml"


def resolve_promoted_carryovers(
    *,
    introduced: set[str] | dict[str, Any],
    base_map: dict[str, Any],
    head_map: dict[str, Any] | None = None,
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
            manifest_path=_resolve_manifest_path(
                work_item_id,
                root=root,
                head_map=head_map,
                head=head,
                try_git_fn=try_git_fn,
            ),
            try_git_fn=try_git_fn,
            pr_info_fn=pr_info_fn,
            promotion_pr_event=promotion_pr_event if resolved_from_api else None,
        )
        if ok:
            promoted_carryovers[work_item_id] = note
    return promoted_carryovers
