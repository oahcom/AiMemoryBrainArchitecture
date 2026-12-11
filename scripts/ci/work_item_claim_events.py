#!/usr/bin/env python3
"""Claim-event parsing, binding resolution, and in-base claim verification.

Extracted from ``check_work_item_claims.py`` to keep both modules concise and
maintainable. Callers inject git/API lookup callables so module-level test
fixtures and monkeypatches on ``check_work_item_claims`` remain authoritative.
"""
from __future__ import annotations

import re
import json
import os
import urllib.error
import urllib.parse
import urllib.request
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
ROLLUP_HEAD_REF_PREFIX = "rollup/"
GITHUB_API_ROOT = "https://api.github.com"
WORK_ITEM_MANIFEST_RE = re.compile(
    r"^14-ai-development/work-items/(?P<aid>AID-[0-9]{4}-[0-9]{3,4})/manifest\.ya?ml\Z"
)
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
    current_pull_request: int | None = None,
    pull_request_head_ref: str | None = None,
    claim_pr_fn: Callable[[dict, str | None], tuple[int | None, str]] | None = None,
    open_pr_work_items_fn: Callable[[], dict[int, set[str]]] | None = None,
    b_row: dict | None = None,
) -> tuple[int | None, list[str]]:
    """The pull request this claim authorises, and why it authorises none.

    Zero valid events leave the record's own binding in force. One event
    replaces it, and only a claim-verified closed-unmerged predecessor may hand
    it on: a merged predecessor finished through that path, and a still-open one
    would leave two pull requests holding the same delivery. Two or more events
    are ambiguous and fail closed unless all fail-closed rollup disambiguation
    invariants hold (current OPEN rollup PR plus closed-unmerged predecessors
    only, never timestamp ordering).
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

    released = [
        event
        for event in events
        if event.get("event_type") == CLAIM_RELEASED
        and event.get("work_item_id") == work_item_id
        and event.get("claim_ref_sha") == claim_ref_sha
    ]
    for event in released:
        released_pr = event.get("related_pr")
        if recorded is not None and released_pr != recorded:
            problems.append(
                f"CLAIM_RELEASED for {work_item_id} references PR {released_pr}, "
                f"but the recorded claim is bound to PR {recorded}; refusing release"
            )
            return None, problems
        state = pr_state_fn(released_pr, repository)
        if state != "CLOSED":
            problems.append(
                f"CLAIM_RELEASED for {work_item_id} PR {released_pr} is {state}; "
                "only closed-unmerged PRs may be released"
            )
            return None, problems

    matching = [
        event
        for event in events
        if event.get("event_type") == PR_BOUND
        and event.get("work_item_id") == work_item_id
        and event.get("claim_ref_sha") == claim_ref_sha
    ]
    if not matching:
        if released:
            return -1, problems
        return recorded, problems
    if len(matching) > 1:
        if (
            current_pull_request is not None
            and is_rollup_head_ref(pull_request_head_ref)
            and claim_pr_fn is not None
            and open_pr_work_items_fn is not None
        ):
            disambiguated, disambig_reason = disambiguate_rollup_pr_bound_events(
                work_item_id=work_item_id,
                record=record,
                matching_events=matching,
                current_pull_request=current_pull_request,
                pull_request_head_ref=pull_request_head_ref,
                repository=repository,
                pr_state_fn=pr_state_fn,
                claim_pr_fn=claim_pr_fn,
                open_pr_work_items_fn=open_pr_work_items_fn,
                b_row=b_row,
            )
            if disambiguated is not None:
                return disambiguated, problems
            identifiers = ", ".join(
                sorted(str(event.get("event_id", "?")) for event in matching)
            )
            problems.append(
                f"{len(matching)} PR_BOUND events bind this claim ref ({identifiers}); "
                f"rollup disambiguation denied: {disambig_reason}"
            )
            return None, problems
        identifiers = ", ".join(
            sorted(str(event.get("event_id", "?")) for event in matching)
        )
        problems.append(
            f"{len(matching)} PR_BOUND events bind this claim ref ({identifiers}); "
            "a duplicated binding is ambiguous and none of them may authorise use"
        )
        return None, problems

    effective = matching[0].get("related_pr")
    if recorded is not None and recorded != effective:
        state = pr_state_fn(recorded, repository)
        if state != "CLOSED":
            problems.append(
                f"binding transfer {recorded} -> {effective} is not authorised: "
                f"pull request {recorded} is {state}, and only a closed, unmerged "
                "pull request may hand the binding on"
            )
            return None, problems
    return effective, problems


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


def is_rollup_head_ref(head_ref: str | None) -> bool:
    """Return True iff head_ref is an explicit rollup/* consolidation branch."""
    return (
        isinstance(head_ref, str)
        and head_ref.startswith(ROLLUP_HEAD_REF_PREFIX)
        and len(head_ref) > len(ROLLUP_HEAD_REF_PREFIX)
    )


def github_api_json(
    path: str,
    *,
    incomplete_cls: type[Exception],
    timeout: int = 30,
    user_agent: str = "work-item-claim-checker",
) -> object:
    """Read a JSON payload from the GitHub REST API; fail closed on any error."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise incomplete_cls(
            "GITHUB_TOKEN is missing; pull request state cannot be read"
        )
    request = urllib.request.Request(
        GITHUB_API_ROOT + path,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": user_agent,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read() or b"null")
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError) as exc:
        raise incomplete_cls(f"GET {path}: {type(exc).__name__}: {exc}") from exc


def fetch_pr_state(
    pull_request: int,
    repository: str | None,
    *,
    pr_states: dict[int, str] | None = None,
    cache: dict[int, str] | None = None,
    incomplete_cls: type[Exception],
) -> str:
    """Return MERGED, OPEN, or CLOSED for a pull request; fail closed on error."""
    if pr_states is not None and pull_request in pr_states:
        return pr_states[pull_request].upper()
    if cache is not None and pull_request in cache:
        return cache[pull_request]
    if not repository:
        raise incomplete_cls(f"pull request {pull_request} state needs --repository")
    payload = github_api_json(
        f"/repos/{repository}/pulls/{pull_request}",
        incomplete_cls=incomplete_cls,
    )
    if not isinstance(payload, dict):
        raise incomplete_cls(f"pull request {pull_request} response is not an object")
    if payload.get("merged_at") or payload.get("merged") is True:
        state = "MERGED"
    elif payload.get("state") == "open":
        state = "OPEN"
    elif payload.get("state") == "closed":
        state = "CLOSED"
    else:
        raise incomplete_cls(
            f"pull request {pull_request} has unknown state {payload.get('state')!r}"
        )
    if cache is not None:
        cache[pull_request] = state
    return state


def fetch_pr_for_branch(
    branch: str,
    repository: str | None,
    *,
    branch_prs: dict[str, int] | None = None,
    cache: dict[str, int | None] | None = None,
    incomplete_cls: type[Exception],
) -> int | None:
    """Return the newest pull request number whose head branch is ``branch``."""
    if branch_prs is not None and branch in branch_prs:
        return branch_prs[branch]
    if cache is not None and branch in cache:
        return cache[branch]
    if not repository or "/" not in repository:
        raise incomplete_cls(f"pull request for {branch!r} needs --repository")
    owner = repository.split("/")[0]
    query = urllib.parse.urlencode(
        {"head": f"{owner}:{branch}", "state": "all", "per_page": 100}
    )
    payload = github_api_json(
        f"/repos/{repository}/pulls?{query}",
        incomplete_cls=incomplete_cls,
    )
    if not isinstance(payload, list):
        raise incomplete_cls(f"pull request list for {branch!r} is not an array")
    numbers = [
        item.get("number")
        for item in payload
        if isinstance(item, dict) and isinstance(item.get("number"), int)
    ]
    result = max(numbers) if numbers else None
    if cache is not None:
        cache[branch] = result
    return result


def fetch_open_pr_work_items(
    repository: str | None,
    *,
    open_pr_work_items: dict[int, set[str]] | None = None,
    cache: dict[str, dict[int, set[str]]] | None = None,
    incomplete_cls: type[Exception],
) -> dict[int, set[str]]:
    """Return ``{open_pr_number: set_of_introduced_aids}`` across all OPEN PRs.

    Fail-closed: any missing repository/token or API error raises ``incomplete_cls``.
    """
    if open_pr_work_items is not None:
        return open_pr_work_items
    if not repository:
        raise incomplete_cls(
            "open pull request collision check requires --repository"
        )
    if cache is not None and repository in cache:
        return cache[repository]

    open_prs: list[int] = []
    page = 1
    while True:
        query = urllib.parse.urlencode(
            {"state": "open", "per_page": 100, "page": page}
        )
        payload = github_api_json(
            f"/repos/{repository}/pulls?{query}",
            incomplete_cls=incomplete_cls,
        )
        if not isinstance(payload, list):
            raise incomplete_cls("open pull request list response is not an array")
        for item in payload:
            num = item.get("number") if isinstance(item, dict) else None
            if isinstance(num, int) and not isinstance(num, bool):
                open_prs.append(num)
        if len(payload) < 100:
            break
        page += 1

    result: dict[int, set[str]] = {}
    for pr_num in open_prs:
        aids: set[str] = set()
        file_page = 1
        while True:
            fquery = urllib.parse.urlencode({"per_page": 100, "page": file_page})
            files = github_api_json(
                f"/repos/{repository}/pulls/{pr_num}/files?{fquery}",
                incomplete_cls=incomplete_cls,
            )
            if not isinstance(files, list):
                raise incomplete_cls(
                    f"pull request #{pr_num} files response is not an array"
                )
            for entry in files:
                if not isinstance(entry, dict):
                    continue
                status = entry.get("status")
                if status not in ("added", "renamed", "copied"):
                    continue
                filename = entry.get("filename")
                if not isinstance(filename, str):
                    continue
                match = WORK_ITEM_MANIFEST_RE.match(filename)
                if match:
                    aids.add(match.group("aid"))
            if len(files) < 100:
                break
            file_page += 1
        result[pr_num] = aids

    if cache is not None:
        cache[repository] = result
    return result


def rollup_inheritance_authorises(
    *,
    work_item_id: str,
    record: dict | None,
    effective_pull_request: int | None,
    current_pull_request: int | None,
    pull_request_head_ref: str | None,
    repository: str | None,
    pr_state_fn: Callable[[int, str | None], str],
    claim_pr_fn: Callable[[dict, str | None], tuple[int | None, str]],
    open_pr_work_items_fn: Callable[[], dict[int, set[str]]],
    b_row: dict | None = None,
) -> tuple[bool, str]:
    """Fail-Closed check for whether a ``rollup/*`` PR may inherit a claimed AID.

    All 5 invariants must hold:
      1. Candidate head ref is an explicit ``rollup/*`` branch with a PR number.
      2. Authoritative A claim exists, matches ``work_item_id``, and has
         ``status == 'CLAIMED'`` (never ABANDONED/EXPIRED/QUARANTINED/MERGED).
      3. Original source PR is resolved and verified ``CLOSED`` (unmerged;
         never ``OPEN`` or ``MERGED``).
      4. If a B ledger row exists, its status is also ``CLAIMED``.
      5. No other currently ``OPEN`` PR introduces the same ``work_item_id``.
    """
    if not is_rollup_head_ref(pull_request_head_ref) or current_pull_request is None:
        return False, "candidate is not a rollup/* pull request"

    if not isinstance(record, dict) or record.get("work_item_id") != work_item_id:
        return False, "authoritative A claim record is missing or mismatched"

    if record.get("status") != "CLAIMED":
        return (
            False,
            f"authoritative A claim status is {record.get('status')!r}, not 'CLAIMED'",
        )

    if b_row is not None and b_row.get("status") != "CLAIMED":
        return (
            False,
            f"ledger row status is {b_row.get('status')!r}, not 'CLAIMED'",
        )

    if effective_pull_request == -1:
        return False, "claim was explicitly released"

    source_pr: int | None = None
    why = ""
    if (
        isinstance(effective_pull_request, int)
        and not isinstance(effective_pull_request, bool)
        and effective_pull_request > 0
    ):
        source_pr = effective_pull_request
    else:
        claim = record.get("claim")
        source_pr, why = claim_pr_fn(
            claim if isinstance(claim, dict) else {}, repository
        )
        if source_pr is None and isinstance(b_row, dict):
            b_pr = b_row.get("pull_request")
            if isinstance(b_pr, int) and not isinstance(b_pr, bool) and b_pr > 0:
                source_pr = b_pr

    if source_pr is None:
        return False, f"source pull request cannot be resolved ({why or 'unknown'})"

    if source_pr == current_pull_request:
        return True, f"already bound to current PR #{current_pull_request}"

    state = pr_state_fn(source_pr, repository)
    if state != "CLOSED":
        return (
            False,
            f"source pull request #{source_pr} is {state}; rollup inheritance "
            "requires a CLOSED (unmerged) source pull request",
        )

    open_map = open_pr_work_items_fn()
    colliding = sorted(
        pr
        for pr, aids in open_map.items()
        if pr != current_pull_request and work_item_id in aids
    )
    if colliding:
        peers = ", ".join(f"#{pr}" for pr in colliding)
        return (
            False,
            f"other open pull request(s) {peers} also introduce {work_item_id}",
        )

    return True, f"inherited from closed unmerged source PR #{source_pr}"


def disambiguate_rollup_pr_bound_events(
    *,
    work_item_id: str,
    record: dict | None,
    matching_events: list[dict],
    current_pull_request: int | None,
    pull_request_head_ref: str | None,
    repository: str | None,
    pr_state_fn: Callable[[int, str | None], str],
    claim_pr_fn: Callable[[dict, str | None], tuple[int | None, str]],
    open_pr_work_items_fn: Callable[[], dict[int, set[str]]],
    b_row: dict | None = None,
) -> tuple[int | None, str]:
    """Fail-closed disambiguation for duplicate PR_BOUND events on one claim ref.

    Never selects by timestamp. Converges to ``current_pull_request`` iff ALL
    invariants hold:
      1. Current PR is a valid ``rollup/*`` PR and its verified state is OPEN.
      2. Across all distinct ``related_pr`` values bound to this claim ref,
         exactly one is ``current_pull_request`` (OPEN), and every other
         distinct ``related_pr`` is verified CLOSED (unmerged).
      3. All 5 ``rollup_inheritance_authorises`` invariants hold (valid CLAIMED
         A record, matching CLAIMED B row if present, CLOSED predecessor, and
         zero other OPEN PRs introducing ``work_item_id``).
    """
    if (
        not is_rollup_head_ref(pull_request_head_ref)
        or not isinstance(current_pull_request, int)
        or isinstance(current_pull_request, bool)
        or current_pull_request <= 0
    ):
        return None, "candidate is not a rollup/* pull request"

    distinct_prs: set[int] = set()
    for event in matching_events:
        rel = event.get("related_pr")
        if not isinstance(rel, int) or isinstance(rel, bool) or rel <= 0:
            return None, f"PR_BOUND event carries invalid related_pr {rel!r}"
        distinct_prs.add(rel)

    if current_pull_request not in distinct_prs:
        return (
            None,
            f"current rollup PR #{current_pull_request} is not among PR_BOUND "
            f"targets {sorted(distinct_prs)}",
        )

    current_state = pr_state_fn(current_pull_request, repository)
    if current_state != "OPEN":
        return (
            None,
            f"current rollup PR #{current_pull_request} is {current_state}, "
            "expected OPEN",
        )

    other_prs = sorted(pr for pr in distinct_prs if pr != current_pull_request)
    for pr in other_prs:
        state = pr_state_fn(pr, repository)
        if state != "CLOSED":
            return (
                None,
                f"competing PR_BOUND target #{pr} is {state}; disambiguation "
                "requires every other bound PR to be CLOSED (unmerged)",
            )

    predecessor_pr = other_prs[0] if other_prs else None
    ok, reason = rollup_inheritance_authorises(
        work_item_id=work_item_id,
        record=record,
        effective_pull_request=predecessor_pr,
        current_pull_request=current_pull_request,
        pull_request_head_ref=pull_request_head_ref,
        repository=repository,
        pr_state_fn=pr_state_fn,
        claim_pr_fn=claim_pr_fn,
        open_pr_work_items_fn=open_pr_work_items_fn,
        b_row=b_row,
    )
    if not ok:
        return None, reason

    claim = record.get("claim") if isinstance(record, dict) else None
    recorded = claim.get("pull_request_number") if isinstance(claim, dict) else None
    if (
        isinstance(recorded, int)
        and not isinstance(recorded, bool)
        and recorded > 0
        and recorded != current_pull_request
    ):
        rec_state = pr_state_fn(recorded, repository)
        if rec_state != "CLOSED":
            return (
                None,
                f"claim.pull_request_number #{recorded} is {rec_state}; "
                "only a CLOSED (unmerged) predecessor may hand the binding on",
            )

    closed_desc = ", ".join(f"#{pr}" for pr in other_prs) or "recorded predecessor"
    return (
        current_pull_request,
        f"disambiguated duplicate PR_BOUND events to OPEN rollup PR "
        f"#{current_pull_request} (closed unmerged predecessor(s): {closed_desc})",
    )
