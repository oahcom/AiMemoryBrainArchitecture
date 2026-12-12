#!/usr/bin/env python3
"""Claim-binding liveness and event-order resolution helpers for AID claims.

Extracted from ``check_work_item_uniqueness.py`` to keep legacy modules under
the line-count ratchet while preserving exact claim-identity and ordered
single-PR binding semantics (``PR_BOUND`` / ``CLAIM_RELEASED``).
"""
from __future__ import annotations


def event_matches_claim_identity(event: dict, claim: dict | None) -> bool:
    """Confirm a v2 claim event carries the same issue and branch as the claim.

    A PR_BOUND event is a binding supplement, not a rewrite of the claim's
    scope. Matching ``work_item_id`` and ``claim_ref_sha`` alone is not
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


def resolve_effective_bound_pr(
    record: dict,
    events: dict[str, list[dict]] | None = None,
    claim_ref_sha: str | None = None,
) -> int | None:
    """Resolve the single authoritative PR bound to a CLAIMED record in event order.

    Starts from ``claim.pull_request_number`` and replays matching ``PR_BOUND``
    and ``CLAIM_RELEASED`` events for ``claim_ref_sha`` in deterministic
    chronological order ``(created_at, event_id, index)``:
    - ``PR_BOUND`` transfers authority to ``related_pr``, deterministically
      revoking any predecessor PR (reopening the predecessor never restores
      authorization; System A additionally verifies live predecessor ``CLOSED``
      state and fails closed while a predecessor is ``OPEN``).
      A second ``PR_BOUND`` while an event-bound PR is still active (without an
      intervening ``CLAIM_RELEASED``) is ambiguous and fails closed (``None``).
    - ``CLAIM_RELEASED`` revokes the currently active PR when ``related_pr``
      matches it, leaving the claim unbound until a subsequent ``PR_BOUND``.
      A contradictory ``CLAIM_RELEASED`` targeting a non-active or already
      unbound PR fails closed (``None``), matching System A.
    """
    if record.get("status") != "CLAIMED":
        return None
    claim = record.get("claim")
    claim_dict = claim if isinstance(claim, dict) else None
    recorded = (
        claim_dict.get("pull_request_number")
        if claim_dict is not None
        else None
    )
    if recorded is not None and (
        isinstance(recorded, bool)
        or not isinstance(recorded, int)
        or recorded <= 0
    ):
        return None

    active_pr: int | None = recorded
    if events is None or not claim_ref_sha:
        return active_pr

    work_item_id = record.get("work_item_id", "")
    relevant = [
        (idx, event)
        for idx, event in enumerate(events.get(work_item_id, []))
        if event.get("event_type") in ("PR_BOUND", "CLAIM_RELEASED")
        and event.get("work_item_id") == work_item_id
        and event.get("claim_ref_sha") == claim_ref_sha
        and event_matches_claim_identity(event, claim_dict)
    ]
    relevant.sort(
        key=lambda item: (
            str(item[1].get("created_at") or ""),
            str(item[1].get("event_id") or ""),
            item[0],
        )
    )

    bound_by_event = False
    for _, event in relevant:
        etype = event.get("event_type")
        related_pr = event.get("related_pr")
        if (
            isinstance(related_pr, bool)
            or not isinstance(related_pr, int)
            or related_pr <= 0
        ):
            return None
        if etype == "CLAIM_RELEASED":
            if active_pr is None or related_pr != active_pr:
                # Contradictory release for a non-active or already-unbound PR
                # fails closed (matching System A work_item_claim_events).
                return None
            active_pr = None
            bound_by_event = False
        elif etype == "PR_BOUND":
            if bound_by_event:
                # Two active PR_BOUND events without an intervening release are
                # ambiguous and fail closed.
                return None
            active_pr = related_pr
            bound_by_event = True

    return active_pr
