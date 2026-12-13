#!/usr/bin/env python3
"""Claim-event parsing, binding resolution, and in-base claim verification.

Extracted from ``check_work_item_claims.py`` to keep both modules concise and
maintainable. Callers inject git/API lookup callables so module-level test
fixtures and monkeypatches on ``check_work_item_claims`` remain authoritative.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Callable

import yaml

_CI_DIR = Path(__file__).resolve().parent
if str(_CI_DIR) not in sys.path:
    sys.path.insert(0, str(_CI_DIR))

from work_item_rollup_inheritance import (
    disambiguate_rollup_pr_bound_events,
    is_rollup_head_ref,
)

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
    predecessor = recorded
    if (
        predecessor is None
        and isinstance(claim, dict)
        and claim.get("source_branch")
    ):
        if claim_pr_fn is None:
            problems.append(
                f"binding transfer -> {effective} cannot be verified: "
                "legacy claim records source_branch without pull_request_number "
                "and no claim_pr_fn resolver was supplied"
            )
            return None, problems
        resolved_pr, resolve_reason = claim_pr_fn(claim, repository)
        if resolved_pr is None:
            problems.append(
                f"binding transfer -> {effective} is not authorised: "
                f"legacy claim source_branch {claim.get('source_branch')!r} "
                "could not be resolved to a source pull request "
                f"({resolve_reason or 'unknown'})"
            )
            return None, problems
        predecessor = resolved_pr
    if predecessor is not None and predecessor != effective:
        state = pr_state_fn(predecessor, repository)
        if state != "CLOSED":
            problems.append(
                f"binding transfer {predecessor} -> {effective} is not authorised: "
                f"pull request {predecessor} is {state}, and only a closed, unmerged "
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
            claim_pr_fn=claim_pr_fn,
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



def event_matches_claim_identity(event: dict, claim: dict | None) -> bool:
    """The negative identity checks a v2 PR_BOUND event must survive."""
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
    events: dict[str, list[dict]], work_item_id: str, pull_request: int,
    claim_ref_sha: str, claim: dict | None = None,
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
    return len(matching) == 1


def index_rows_at(
    tree: str,
    *,
    try_git_fn: Callable,
    git_fn: Callable,
    index_path: str,
    index_link_re: re.Pattern[str],
    incomplete_cls: type[Exception],
) -> dict[str, set[str]]:
    """AID -> the exact INDEX lines that register it, for one tree."""
    listing = try_git_fn("ls-tree", tree, "--", index_path)
    if listing is None or listing.returncode:
        raise incomplete_cls(f"cannot list {index_path} at {tree}")
    if not listing.stdout.strip():
        return {}
    rows: dict[str, set[str]] = {}
    for line in git_fn("show", f"{tree}:{index_path}").splitlines():
        match = index_link_re.search(line)
        if match:
            rows.setdefault(match.group(1), set()).add(line.strip())
    return rows


def added_index_ids(
    base: str,
    head: str,
    fork: str,
    *,
    try_git_fn: Callable,
    git_fn: Callable,
    index_path: str,
    index_link_re: re.Pattern[str],
    incomplete_cls: type[Exception],
) -> set[str]:
    """AIDs whose INDEX registration this change actually authored."""
    kw = dict(
        try_git_fn=try_git_fn,
        git_fn=git_fn,
        index_path=index_path,
        index_link_re=index_link_re,
        incomplete_cls=incomplete_cls,
    )
    base_rows = index_rows_at(base, **kw)
    head_rows = index_rows_at(head, **kw)
    fork_rows = index_rows_at(fork, **kw)
    return {
        work_item_id
        for work_item_id, rows in head_rows.items()
        if (rows - base_rows.get(work_item_id, set()))
        and (rows - fork_rows.get(work_item_id, set()))
    }


def blob_map(
    tree: str, *, try_git_fn: Callable, incomplete_cls: type[Exception]
) -> dict[str, str]:
    """Every blob path -> sha for one tree."""
    result = try_git_fn("ls-tree", "-r", "--full-tree", tree)
    if result is None or result.returncode:
        raise incomplete_cls(f"cannot list the tree of {tree}")
    blobs: dict[str, str] = {}
    for line in result.stdout.splitlines():
        meta, _, path = line.partition("\t")
        fields = meta.split()
        if len(fields) >= 3 and fields[1] == "blob":
            blobs[path] = fields[2]
    return blobs


def touched_paths(
    base: str,
    head: str,
    fork: str,
    *,
    try_git_fn: Callable,
    incomplete_cls: type[Exception],
) -> list[str]:
    """Paths whose content this change actually altered."""
    head_blobs = blob_map(head, try_git_fn=try_git_fn, incomplete_cls=incomplete_cls)
    base_blobs = blob_map(base, try_git_fn=try_git_fn, incomplete_cls=incomplete_cls)
    fork_blobs = blob_map(fork, try_git_fn=try_git_fn, incomplete_cls=incomplete_cls)
    touched = {
        path
        for path, sha in head_blobs.items()
        if sha != base_blobs.get(path) and sha != fork_blobs.get(path)
    }
    for path in (base_blobs.keys() & fork_blobs.keys()) - head_blobs.keys():
        touched.add(path)
    return sorted(touched)


def a_claim_authorises(
    record: dict,
    pull_request: int | None,
    events: dict[str, list[dict]] | None = None,
    claim_ref_sha: str | None = None,
) -> bool:
    """A CLAIMED record authorises only its explicit PR number or one exact event."""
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


def load_orphan_baseline_file(
    orphan_baseline_path: str, *, incomplete_cls: type[Exception]
) -> dict[str, str]:
    """Claim refs pinned as never-carriers (exact tip sha), from the cwd."""
    entries: dict[str, str] = {}
    path = Path(orphan_baseline_path)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return entries
    except OSError as exc:
        raise incomplete_cls(f"cannot read orphan baseline {path}: {exc}") from exc

    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise incomplete_cls(
                f"orphan baseline line {number} must contain exactly AID and sha"
            )
        work_item_id, sha = parts
        entries[work_item_id] = sha
    return entries
