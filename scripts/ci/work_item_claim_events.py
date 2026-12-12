#!/usr/bin/env python3
"""Claim-event parsing, binding resolution, and in-base claim verification.

Extracted from ``check_work_item_claims.py`` to keep both modules concise and
maintainable. Callers inject git/API lookup callables so module-level test
fixtures and monkeypatches on ``check_work_item_claims`` remain authoritative.
"""
from __future__ import annotations

import re
from typing import Callable

import yaml

CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
ATTESTATION_PATH_TEMPLATE = "scripts/ci/aid-claims/attestations/{work_item_id}.yaml"
EVENT_REF_PREFIX = "refs/heads/aid-claim-events/"
EVENT_PATH_TEMPLATE = "scripts/ci/aid-claims/events/{work_item_id}/{event_id}.yaml"
EVENT_ID_RE = re.compile(r"[0-9A-Za-z-]+\Z")
PR_BOUND = "PR_BOUND"
CLAIM_RELEASED = "CLAIM_RELEASED"
QUARANTINED = "QUARANTINED"
EVENT_TYPES = frozenset({"RENEWED", PR_BOUND, CLAIM_RELEASED, "ABANDONED", "EXPIRED"})
EVENT_REQUIRED_FIELDS = (
    "work_item_id",
    "event_type",
    "actor",
    "created_at",
    "reason",
    "related_pr",
    "claim_ref_sha",
)


def list_event_refs(
    remote: str,
    *,
    try_git_fn: Callable,
    aid_re: re.Pattern[str],
    incomplete_cls: type[Exception],
) -> dict[str, dict[str, str]]:
    """Map AID -> {event_id: ref object SHA}. A failed census is INCOMPLETE."""
    result = try_git_fn("ls-remote", "--heads", remote, f"{EVENT_REF_PREFIX}*")
    if result is None or result.returncode:
        detail = "" if result is None else result.stderr.strip()
        raise incomplete_cls(
            f"cannot list {EVENT_REF_PREFIX}* on {remote}: "
            f"{detail or 'git ls-remote failed'}"
        )
    events: dict[str, dict[str, str]] = {}
    for line in result.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if not ref.startswith(EVENT_REF_PREFIX):
            continue
        suffix = ref[len(EVENT_REF_PREFIX) :].split("/")
        if (
            len(suffix) != 2
            or not aid_re.fullmatch(suffix[0])
            or not EVENT_ID_RE.fullmatch(suffix[1])
        ):
            raise incomplete_cls(
                f"claim event ref {ref} has no <AID>/<event_id> suffix"
            )
        events.setdefault(suffix[0], {})[suffix[1]] = sha.strip()
    return events


def fetch_event_refs(
    remote: str,
    events: dict[str, dict[str, str]],
    *,
    try_git_fn: Callable,
    incomplete_cls: type[Exception],
) -> None:
    if not events:
        return
    result = try_git_fn(
        "fetch",
        "--no-tags",
        "--quiet",
        remote,
        f"+{EVENT_REF_PREFIX}*:refs/aid-claim-events-check/*",
    )
    if result is None or result.returncode:
        detail = "" if result is None else result.stderr.strip()
        raise incomplete_cls(
            f"cannot fetch claim event refs from {remote}: {detail}"
        )


def _event_values_valid(event: dict, event_id: str) -> bool:
    """The event schema's required values.

    Version 2 is the contract that records the two identity fields; a v2 event
    that omits them is malformed, never "legacy". Version 1 is the only shape
    that may omit them, and it keeps authorising under the contract in force
    when it was published.
    """
    related_pr = event.get("related_pr")
    version = event.get("schema_version", 1)
    if version not in (1, 2):
        return False
    if version == 2:
        issue = event.get("issue_number")
        branch = event.get("source_branch")
        if "issue_number" not in event:
            return False
        if issue is not None and (
            not isinstance(issue, int) or isinstance(issue, bool) or issue <= 0
        ):
            return False
        if not isinstance(branch, str) or not branch.strip():
            return False
    return (
        event.get("work_item_id") is not None
        and event.get("event_type") in EVENT_TYPES
        and isinstance(event.get("actor"), str)
        and bool(event["actor"].strip())
        and isinstance(event.get("created_at"), str)
        and re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?Z", event["created_at"]
        )
        is not None
        and isinstance(event.get("reason"), str)
        and bool(event["reason"].strip())
        and isinstance(related_pr, int)
        and not isinstance(related_pr, bool)
        and related_pr > 0
        and isinstance(event.get("claim_ref_sha"), str)
        and re.fullmatch(r"[0-9a-f]{40}", event["claim_ref_sha"]) is not None
        and event.get("event_id", event_id) == event_id
        and (
            "repository" not in event
            or (
                isinstance(event["repository"], str)
                and bool(event["repository"].strip())
            )
        )
    )


def read_claim_events(
    events: dict[str, dict[str, str]],
    work_item_id: str,
    claim_ref_sha: str,
    record: dict,
    *,
    try_git_fn: Callable,
    event_matches_claim_identity_fn: Callable,
) -> tuple[list[dict], list[str]]:
    """Valid claim events for this claim lifecycle, plus integrity problems.

    An event whose ``claim_ref_sha`` names a different claim object is not
    evidence about this claim and is ignored. A malformed event is never
    ignored: the absence of trustworthy binding evidence cannot be inferred from
    evidence that failed to parse.
    """
    bound: list[dict] = []
    problems: list[str] = []
    for event_id, sha in sorted(events.get(work_item_id, {}).items()):
        path = EVENT_PATH_TEMPLATE.format(
            work_item_id=work_item_id, event_id=event_id
        )
        result = try_git_fn("show", f"{sha}:{path}")
        if result is None or result.returncode:
            problems.append(
                f"{EVENT_REF_PREFIX}{work_item_id}/{event_id} carries no readable {path}"
            )
            continue
        try:
            data = yaml.safe_load(result.stdout)
        except yaml.YAMLError as exc:
            problems.append(f"{path} at {sha} is not valid YAML: {exc}")
            continue
        if not isinstance(data, dict):
            problems.append(f"{path} at {sha} is not a mapping")
            continue
        missing = [key for key in EVENT_REQUIRED_FIELDS if key not in data]
        if missing:
            problems.append(f"{path} at {sha} is missing {', '.join(missing)}")
            continue
        if not _event_values_valid(data, event_id):
            problems.append(f"{path} at {sha} violates the event contract")
            continue
        if data.get("claim_ref_sha") != claim_ref_sha:
            continue
        # A v2 event may only confirm what the claim already records: an
        # identity field it contradicts vetoes the binding, never grants it.
        claim = record.get("claim")
        if not event_matches_claim_identity_fn(
            data, claim if isinstance(claim, dict) else None
        ):
            continue
        bound.append(data)
    return bound, problems


def resolve_binding(
    record: dict,
    *,
    work_item_id: str,
    claim_ref_sha: str,
    events: list[dict],
    repository: str | None,
    pr_state_fn: Callable,
) -> tuple[int | None, list[str]]:
    """The pull request this claim authorises, and why it authorises none.

    Zero valid events leave the record's own binding in force. One event
    replaces it, and only a claim-verified closed-unmerged predecessor may hand
    it on: a merged predecessor finished through that path, and a still-open one
    would leave two pull requests holding the same delivery. Two or more events
    are ambiguous and fail closed instead of falling back to the record, because
    a duplicated binding is an integrity error, not an absent binding.
    """
    problems: list[str] = []
    claim = record.get("claim")
    recorded = claim.get("pull_request_number") if isinstance(claim, dict) else None
    if recorded is not None and (
        isinstance(recorded, bool) or not isinstance(recorded, int) or recorded <= 0
    ):
        problems.append(
            f"claim.pull_request_number {recorded!r} is not a positive integer"
        )
        return None, problems

    relevant = [
        (idx, event)
        for idx, event in enumerate(events)
        if event.get("event_type") in (PR_BOUND, CLAIM_RELEASED)
        and event.get("work_item_id") == work_item_id
        and event.get("claim_ref_sha") == claim_ref_sha
    ]
    relevant.sort(
        key=lambda item: (
            str(item[1].get("created_at") or ""),
            str(item[1].get("event_id") or ""),
            item[0],
        )
    )

    active_pr: int | None = recorded
    bound_by_event = False
    was_released = False
    active_bound_ids: list[str] = []

    for _, event in relevant:
        etype = event.get("event_type")
        related_pr = event.get("related_pr")
        if etype == CLAIM_RELEASED:
            if active_pr is None or related_pr != active_pr:
                problems.append(
                    f"CLAIM_RELEASED for {work_item_id} references PR {related_pr}, "
                    f"but the active claim is bound to PR {active_pr}; refusing release"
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
            was_released = True
            active_bound_ids = []
        elif etype == PR_BOUND:
            if bound_by_event:
                active_bound_ids.append(str(event.get("event_id", "?")))
                identifiers = ", ".join(sorted(active_bound_ids))
                problems.append(
                    f"{len(active_bound_ids)} PR_BOUND events bind this claim ref "
                    f"({identifiers}); a duplicated binding is ambiguous and none of "
                    "them may authorise use"
                )
                return None, problems
            if active_pr is not None and active_pr != related_pr:
                state = pr_state_fn(active_pr, repository)
                if state != "CLOSED":
                    problems.append(
                        f"binding transfer {active_pr} -> {related_pr} is not authorised: "
                        f"pull request {active_pr} is {state}, and only a closed, unmerged "
                        "pull request may hand the binding on"
                    )
                    return None, problems
            active_pr = related_pr
            bound_by_event = True
            active_bound_ids = [str(event.get("event_id", "?"))]

    if active_pr is None and was_released:
        return -1, problems
    return active_pr, problems


def read_quarantine(
    sha: str, work_item_id: str, *, try_git_fn: Callable
) -> dict | None:
    """The quarantine attestation this claim commit carries, when it carries one."""
    path = ATTESTATION_PATH_TEMPLATE.format(work_item_id=work_item_id)
    result = try_git_fn("show", f"{sha}:{path}")
    if result is None or result.returncode:
        return None
    try:
        data = yaml.safe_load(result.stdout)
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict) or data.get("status") != QUARANTINED:
        return None
    return data


def unreadable_claim(
    work_item_id: str, ref_sha: str, reason: str, *, try_git_fn: Callable
) -> tuple[str, bool]:
    """Violation for a claim ref with no usable record, and whether it is quarantined."""
    attestation = read_quarantine(ref_sha, work_item_id, try_git_fn=try_git_fn)
    prefix = f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}"
    if attestation is None:
        return f"CLAIM_INVALID {work_item_id} {prefix}: {reason}", False
    detail = attestation.get("attestation")
    detail = detail if isinstance(detail, dict) else {}
    code = detail.get("reason") or attestation.get("reason") or "UNSPECIFIED"
    quarantined_at = (
        detail.get("quarantined_at")
        or attestation.get("quarantined_at")
        or "UNKNOWN"
    )
    return (
        f"QUARANTINED {work_item_id} {prefix}: status=QUARANTINED reason={code} "
        f"quarantined_at={quarantined_at}; the id is permanently reserved and "
        "never authorises a new use",
        True,
    )


def check_in_base_claim(
    *,
    work_item_id: str,
    ref_sha: str,
    base_paths: list[str],
    record: dict,
    event_refs: dict[str, dict[str, str]],
    pull_request: int | None,
    repository: str | None,
    try_git_fn: Callable,
    pr_state_fn: Callable,
    claim_pr_fn: Callable,
    event_matches_claim_identity_fn: Callable,
    incomplete_cls: type[Exception],
) -> tuple[bool, str | None]:
    """Validate a claim ref whose AID is already present on the base tree.

    Returns ``(is_historical, violation_message)``. Resolves ``PR_BOUND`` and
    ``CLAIM_RELEASED`` events before checking the effective pull request's merge
    state so a transferred claim whose replacement PR merged is recognized as
    historical evidence rather than a false-positive tree mismatch.
    """
    bound_events, event_problems = read_claim_events(
        event_refs,
        work_item_id,
        ref_sha,
        record,
        try_git_fn=try_git_fn,
        event_matches_claim_identity_fn=event_matches_claim_identity_fn,
    )
    if event_problems:
        return False, (
            f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
            f"commit={ref_sha}: {'; '.join(event_problems)}"
        )

    claim = record.get("claim")
    try:
        effective, binding_problems = resolve_binding(
            record,
            work_item_id=work_item_id,
            claim_ref_sha=ref_sha,
            events=bound_events,
            repository=repository,
            pr_state_fn=pr_state_fn,
        )
        if binding_problems:
            return False, (
                f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                f"commit={ref_sha}: {'; '.join(binding_problems)}"
            )
        if effective == -1:
            number, why = None, "claim was released with no replacement pull request"
        elif (
            isinstance(effective, int)
            and not isinstance(effective, bool)
            and effective > 0
        ):
            number, why = effective, ""
        elif effective is None:
            number, why = claim_pr_fn(
                claim if isinstance(claim, dict) else {}, repository
            )
        else:
            return False, (
                f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                f"commit={ref_sha}: effective pull request binding {effective!r} is invalid"
            )
        state = pr_state_fn(number, repository) if number is not None else None
    except incomplete_cls as exc:
        number, why, state = None, str(exc), None

    if number is None or state is None:
        return False, (
            f"CLAIM_UNVERIFIED {work_item_id} "
            f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}: the id "
            f"is already present in the base tree at {base_paths} "
            f"and {why}; merged work must be attributed to a pull request "
            "whose merge state can be read"
        )
    if state == "MERGED":
        return True, None
    holder = "this change" if number == pull_request else f"pull request #{number}"
    return False, (
        f"CLAIM_TREE_MISMATCH {work_item_id} "
        f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}: the id is "
        f"already present in the base tree at {base_paths} and "
        f"{holder} still holds it (state={state}); a claim cannot authorise "
        "an id the tree already owns"
    )
