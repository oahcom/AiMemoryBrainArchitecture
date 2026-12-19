#!/usr/bin/env python3
"""Claim-binding liveness and event-order resolution helpers for AID claims.

Extracted from ``check_work_item_uniqueness.py`` to keep legacy modules under
the line-count ratchet while preserving exact claim-identity and ordered
single-PR binding semantics (``PR_BOUND`` / ``CLAIM_RELEASED``).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable


def _parse_utc_timestamp(raw: object) -> datetime | None:
    """Parse an ISO-8601 UTC/offset timestamp (with or without fractional seconds)."""
    if isinstance(raw, datetime):
        return raw.astimezone(timezone.utc) if raw.tzinfo is not None else None
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _default_pr_state_lookup(pull_request: int, repository: str | None) -> str:
    """Lazily delegate PR lifecycle lookup to System A's ``pr_state`` helper."""
    try:
        import check_work_item_claims as claims_mod
    except ModuleNotFoundError:
        from scripts.ci import check_work_item_claims as claims_mod
    return claims_mod.pr_state(pull_request, repository)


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
    version = event.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2):
        return False
    if version == 1:
        return True
    claim = claim if isinstance(claim, dict) else {}
    if "issue_number" not in event:
        return False
    ev_issue = event.get("issue_number")
    claim_issue = claim.get("issue_number")
    if ev_issue is not None and (type(ev_issue) is not int or ev_issue <= 0):
        return False
    if type(ev_issue) is not type(claim_issue) or ev_issue != claim_issue:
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


def replay_claim_binding_events(
    record: dict,
    *,
    work_item_id: str,
    claim_ref_sha: str | None,
    events: list[dict],
    repository: str | None = None,
    pr_state_fn: Callable[[int, str | None], str] | None = None,
) -> tuple[int | None, list[str]]:
    """Authoritative System A/B claim-binding event state machine.

    Starts from ``claim.pull_request_number`` and replays matching ``PR_BOUND``
    and ``CLAIM_RELEASED`` events for ``claim_ref_sha`` in deterministic
    chronological order ``(created_at, event_id, index)``:
    - ``CLAIM_RELEASED`` must target the currently active PR and verify that PR
      is ``CLOSED`` (unmerged); otherwise fails closed.
    - ``PR_BOUND`` while another event-bound PR is still active (without an
      intervening ``CLAIM_RELEASED``) is ambiguous and fails closed.
    - ``PR_BOUND`` transferring authority from an active predecessor PR to a
      different ``related_pr`` must verify the predecessor PR is ``CLOSED``
      (unmerged); otherwise fails closed.
    - Returns ``(-1, [])`` when explicitly released with no subsequent
      replacement ``PR_BOUND``; ``(effective_pr, [])`` when bound (or
      ``(None, [])`` for an unbound legacy record with no events);
      ``(None, problems)`` on any contract violation.
    """
    problems: list[str] = []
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
        problems.append(
            f"claim.pull_request_number {recorded!r} is not a positive integer"
        )
        return None, problems

    active_pr: int | None = recorded
    if not claim_ref_sha:
        return active_pr, problems

    for event in events:
        if (
            event.get("event_type") == "CLAIM_RELEASED"
            and event.get("work_item_id") == work_item_id
            and event.get("claim_ref_sha") == claim_ref_sha
            and not event_matches_claim_identity(event, claim_dict)
        ):
            eid = str(event.get("event_id") or "?")
            problems.append(
                f"CLAIM_RELEASED {eid} for {work_item_id} contradicts claim identity; "
                "failing closed"
            )
            return None, problems

    relevant = [
        (idx, event)
        for idx, event in enumerate(events)
        if event.get("event_type") in ("PR_BOUND", "CLAIM_RELEASED")
        and event.get("work_item_id") == work_item_id
        and event.get("claim_ref_sha") == claim_ref_sha
        and event_matches_claim_identity(event, claim_dict)
    ]
    if relevant:
        seen_timestamps: dict[datetime, str] = {}
        for _, ev in relevant:
            raw_ts = ev.get("created_at")
            ts = str(raw_ts or "").strip()
            eid = str(ev.get("event_id") or "?")
            if not ts:
                problems.append(
                    f"event {eid} for {work_item_id} is missing created_at; "
                    "cannot establish deterministic ordering"
                )
                return None, problems
            parsed_ts = _parse_utc_timestamp(raw_ts)
            if parsed_ts is None:
                problems.append(
                    f"event {eid} for {work_item_id} has invalid created_at {ts!r}; "
                    "cannot establish deterministic ordering"
                )
                return None, problems
            if len(relevant) > 1 and parsed_ts in seen_timestamps:
                problems.append(
                    f"ambiguous same-second claim events for {work_item_id} at {ts} "
                    f"({seen_timestamps[parsed_ts]}, {eid}); failing closed instead of "
                    "breaking ties with random event_id"
                )
                return None, problems
            seen_timestamps[parsed_ts] = eid

    _epoch_min = datetime.min.replace(tzinfo=timezone.utc)
    relevant.sort(
        key=lambda item: (
            0 if _parse_utc_timestamp(item[1].get("created_at")) is not None else 1,
            _parse_utc_timestamp(item[1].get("created_at")) or _epoch_min,
            str(item[1].get("event_id") or ""),
            item[0],
        )
    )

    bound_by_event = False
    released_without_replacement = False
    active_pr_bound_ids: list[str] = []
    released_prs: set[int] = set()

    for _, event in relevant:
        etype = event.get("event_type")
        related_pr = event.get("related_pr")
        if (
            isinstance(related_pr, bool)
            or not isinstance(related_pr, int)
            or related_pr <= 0
        ):
            problems.append(
                f"{etype} for {work_item_id} has invalid related_pr {related_pr!r}"
            )
            return None, problems
        if etype == "CLAIM_RELEASED":
            if active_pr is None or related_pr != active_pr:
                problems.append(
                    f"CLAIM_RELEASED for {work_item_id} references PR {related_pr}, "
                    f"but the active claim is bound to PR {active_pr}; refusing release"
                )
                return None, problems
            if pr_state_fn is None:
                problems.append(
                    f"CLAIM_RELEASED for {work_item_id} PR {related_pr} cannot be "
                    "verified: pull request state lookup is unavailable"
                )
                return None, problems
            state = pr_state_fn(related_pr, repository)
            if state != "CLOSED":
                problems.append(
                    f"CLAIM_RELEASED for {work_item_id} PR {related_pr} is {state}; "
                    "only closed-unmerged PRs may be released"
                )
                return None, problems
            active_pr = None
            bound_by_event = False
            released_without_replacement = True
            active_pr_bound_ids.clear()
            released_prs.add(related_pr)
        elif etype == "PR_BOUND":
            if related_pr in released_prs:
                problems.append(
                    f"PR_BOUND for {work_item_id} references PR {related_pr}, "
                    "which was already revoked by CLAIM_RELEASED; refusing re-authorisation"
                )
                return None, problems
            if bound_by_event:
                identifiers = ", ".join(
                    sorted([*active_pr_bound_ids, str(event.get("event_id", "?"))])
                )
                problems.append(
                    f"{len(active_pr_bound_ids) + 1} PR_BOUND events bind this claim "
                    f"ref ({identifiers}); a duplicated binding is ambiguous and none "
                    "of them may authorise use"
                )
                return None, problems
            if active_pr is not None and related_pr != active_pr:
                if pr_state_fn is None:
                    problems.append(
                        f"binding transfer {active_pr} -> {related_pr} is not "
                        "authorised: pull request state lookup is unavailable"
                    )
                    return None, problems
                state = pr_state_fn(active_pr, repository)
                if state != "CLOSED":
                    problems.append(
                        f"binding transfer {active_pr} -> {related_pr} is not "
                        f"authorised: pull request {active_pr} is {state}, and only "
                        "a closed, unmerged pull request may hand the binding on"
                    )
                    return None, problems
            active_pr = related_pr
            bound_by_event = True
            released_without_replacement = False
            active_pr_bound_ids.append(str(event.get("event_id", "?")))

    if released_without_replacement and active_pr is None:
        return -1, problems
    return active_pr, problems


def resolve_effective_bound_pr(
    record: dict,
    events: dict[str, list[dict]] | None = None,
    claim_ref_sha: str | None = None,
    *,
    pr_state_fn: Callable[[int, str | None], str] | None = None,
    repository: str | None = None,
) -> int | None:
    """Resolve the single authoritative PR bound to a CLAIMED record in event order.

    Delegates to ``replay_claim_binding_events`` so System B enforces the exact
    same ``PR_BOUND`` / ``CLAIM_RELEASED`` and closed-unmerged predecessor
    contract as System A, failing closed (``None``) on any contract violation
    or unavailable predecessor PR state lookup.
    """
    if record.get("status") != "CLAIMED":
        return None
    work_item_id = record.get("work_item_id", "")
    event_list = events.get(work_item_id, []) if events is not None else []
    lookup_fn = pr_state_fn
    if lookup_fn is None and repository is not None:
        lookup_fn = _default_pr_state_lookup
    try:
        effective, problems = replay_claim_binding_events(
            record,
            work_item_id=work_item_id,
            claim_ref_sha=claim_ref_sha if events is not None else None,
            events=event_list,
            repository=repository,
            pr_state_fn=lookup_fn,
        )
    except Exception:
        return None
    if problems or effective is None or effective <= 0:
        return None
    return effective
