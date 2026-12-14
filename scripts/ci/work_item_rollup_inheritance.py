#!/usr/bin/env python3
"""Fail-closed rollup PR work-item claim inheritance and disambiguation.

Extracted from ``check_work_item_claims.py``, ``check_work_item_uniqueness.py``,
and ``work_item_claim_events.py`` so each checker remains under the repository
line-count cap while sharing one authoritative implementation of the rollup
inheritance invariants.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

ROLLUP_HEAD_REF_PREFIX = "rollup/"
GITHUB_API_ROOT = "https://api.github.com"
MAX_PR_FILES_PAGES = 30
AID_ID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3,4}\Z")
WORK_ITEM_MANIFEST_RE = re.compile(
    r"^14-ai-development/work-items/(?P<aid>AID-[0-9]{4}-[0-9]{3,4})/manifest\.ya?ml\Z"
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


def _read_api(
    path: str,
    *,
    incomplete_cls: type[Exception],
    api_fn: Callable[[str, str], object] | None = None,
    token_fn: Callable[[], str] | None = None,
) -> object:
    if api_fn is not None and token_fn is not None:
        return api_fn(path, token_fn())
    return github_api_json(path, incomplete_cls=incomplete_cls)


def fetch_pr_state(
    pull_request: int,
    repository: str | None,
    *,
    pr_states: dict[int, str] | None = None,
    cache: dict[object, str] | None = None,
    incomplete_cls: type[Exception],
    api_fn: Callable[[str, str], object] | None = None,
    token_fn: Callable[[], str] | None = None,
) -> str:
    """Return MERGED, OPEN, or CLOSED for a pull request; fail closed on error."""
    if pr_states is not None and pull_request in pr_states:
        return pr_states[pull_request].upper()
    if not repository:
        raise incomplete_cls(f"pull request {pull_request} state needs --repository")
    cache_key = (repository, pull_request)
    if cache is not None and cache_key in cache:
        return cache[cache_key]
    payload = _read_api(
        f"/repos/{repository}/pulls/{pull_request}",
        incomplete_cls=incomplete_cls,
        api_fn=api_fn,
        token_fn=token_fn,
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
        cache[cache_key] = state
    return state


def fetch_pr_for_branch(
    branch: str,
    repository: str | None,
    *,
    branch_prs: dict[str, int] | None = None,
    cache: dict[str, int | None] | None = None,
    incomplete_cls: type[Exception],
    api_fn: Callable[[str, str], object] | None = None,
    token_fn: Callable[[], str] | None = None,
) -> int | None:
    """Return the unique PR for ``branch``; ambiguity is incomplete."""
    if branch_prs is not None and branch in branch_prs:
        return branch_prs[branch]
    if cache is not None and branch in cache:
        return cache[branch]
    if not repository or "/" not in repository:
        raise incomplete_cls(f"pull request for {branch!r} needs --repository")
    owner = repository.split("/")[0]
    numbers: set[int] = set()
    page = 1
    while True:
        query = urllib.parse.urlencode(
            {
                "head": f"{owner}:{branch}",
                "state": "all",
                "per_page": 100,
                "page": page,
            }
        )
        payload = _read_api(
            f"/repos/{repository}/pulls?{query}",
            incomplete_cls=incomplete_cls,
            api_fn=api_fn,
            token_fn=token_fn,
        )
        if not isinstance(payload, list):
            raise incomplete_cls(
                f"pull request list for {branch!r} is not an array"
            )
        for item in payload:
            if not isinstance(item, dict):
                raise incomplete_cls(
                    f"pull request list for {branch!r} contains a non-object"
                )
            number = item.get("number")
            if (
                not isinstance(number, int)
                or isinstance(number, bool)
                or number <= 0
            ):
                raise incomplete_cls(
                    f"pull request list for {branch!r} contains an invalid number"
                )
            numbers.add(number)
        if len(numbers) > 1:
            raise incomplete_cls(
                f"ambiguous source branch {branch!r}: multiple pull requests "
                f"{sorted(numbers)} share this branch; refusing claim inheritance"
            )
        if len(payload) < 100:
            break
        if page >= 30:
            raise incomplete_cls(
                f"pull request list for {branch!r} reached the 3,000-item "
                "pagination ceiling; cannot establish a unique source PR"
            )
        page += 1
    result = next(iter(numbers), None)
    if cache is not None:
        cache[branch] = result
    return result


def _extract_manifest_aid(
    data: object,
    *,
    incomplete_cls: type[Exception],
) -> str | None:
    if data is None:
        return None
    if not isinstance(data, dict):
        raise incomplete_cls("manifest content is not a mapping")
    candidates: list[tuple[str, object]] = []
    for field in ("work_item_id", "aid"):
        value = data.get(field)
        if value is not None:
            candidates.append((field, value))
    nested = data.get("work_item")
    if isinstance(nested, dict):
        proposed_id = nested.get("proposed_id")
        if proposed_id is not None:
            expected_status = "coordinator_verified_unique_see_identifier_evidence"
            expected_record_type = "STAGE_0_WORK_ITEM_REGISTRATION"
            record_type_ok = (
                "record_type" not in data
                or data.get("record_type") == expected_record_type
            )
            identifier_status_ok = (
                nested.get("identifier_status") == expected_status
            )
            if record_type_ok and identifier_status_ok:
                candidates.append(("work_item.proposed_id", proposed_id))
            elif not candidates:
                raise incomplete_cls(
                    "manifest work_item.proposed_id is not an authorized identity"
                )
    if not candidates:
        return None
    for field, value in candidates:
        if not (isinstance(value, str) and AID_ID_RE.match(value)):
            raise incomplete_cls(
                f"manifest {field} is not a valid work-item id: {value!r}"
            )
    distinct_ids = {str(value) for _, value in candidates}
    if len(distinct_ids) != 1:
        declarations = ", ".join(
            f"{field}={value!r}" for field, value in candidates
        )
        raise incomplete_cls(
            f"conflicting work-item identity declarations: {declarations}"
        )
    return next(iter(distinct_ids))


def _fetch_manifest_aid(
    repository: str,
    filename: str,
    ref_sha: str,
    *,
    incomplete_cls: type[Exception],
) -> str | None:
    import base64
    import yaml

    quoted_path = urllib.parse.quote(filename, safe="/")
    query = urllib.parse.urlencode({"ref": ref_sha})
    payload = github_api_json(
        f"/repos/{repository}/contents/{quoted_path}?{query}",
        incomplete_cls=incomplete_cls,
    )
    if not isinstance(payload, dict):
        raise incomplete_cls(
            f"manifest {filename} at {ref_sha} contents response is not an object"
        )
    content = payload.get("content")
    encoding = payload.get("encoding")
    if not isinstance(content, str) or encoding != "base64":
        raise incomplete_cls(
            f"manifest {filename} at {ref_sha} has unsupported contents encoding {encoding!r}"
        )
    try:
        raw = base64.b64decode(content).decode("utf-8")
        data = yaml.safe_load(raw)
    except Exception as exc:  # noqa: BLE001 - unreadable YAML fails closed
        raise incomplete_cls(
            f"manifest {filename} at {ref_sha} unreadable: {type(exc).__name__}: {exc}"
        ) from exc
    if data is not None and not isinstance(data, dict):
        raise incomplete_cls(
            f"manifest {filename} at {ref_sha} is not a mapping"
        )
    return _extract_manifest_aid(data, incomplete_cls=incomplete_cls)


def fetch_open_pr_work_items(
    repository: str | None,
    *,
    open_pr_work_items: dict[int, set[str]] | None = None,
    cache: dict[str, dict[int, set[str]]] | None = None,
    incomplete_cls: type[Exception],
) -> dict[int, set[str]]:
    """Return ``{open_pr_number: set_of_introduced_aids}`` across all OPEN PRs.

    Fail-closed: any missing repository/token, API error, or 3,000-file
    pagination ceiling raises ``incomplete_cls``.
    """
    if open_pr_work_items is not None:
        return open_pr_work_items
    if not repository:
        raise incomplete_cls(
            "open pull request collision check requires --repository"
        )
    if cache is not None and repository in cache:
        return cache[repository]

    open_prs: list[tuple[int, str | None, str | None]] = []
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
            if not isinstance(item, dict):
                raise incomplete_cls(
                    "open pull request list contains a non-object entry"
                )
            num = item.get("number")
            if not isinstance(num, int) or isinstance(num, bool) or num <= 0:
                raise incomplete_cls(
                    f"open pull request entry has invalid number: {num!r}"
                )
            base_obj = item.get("base")
            head_obj = item.get("head")
            base_sha = base_obj.get("sha") if isinstance(base_obj, dict) else None
            head_sha = head_obj.get("sha") if isinstance(head_obj, dict) else None
            open_prs.append(
                (
                    num,
                    base_sha if isinstance(base_sha, str) and base_sha else None,
                    head_sha if isinstance(head_sha, str) and head_sha else None,
                )
            )
        if len(payload) < 100:
            break
        page += 1

    result: dict[int, set[str]] = {}
    for pr_num, base_sha, head_sha in open_prs:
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
                    raise incomplete_cls(
                        f"pull request #{pr_num} files response contains a non-object entry"
                    )
                status = entry.get("status")
                if not isinstance(status, str) or not status:
                    raise incomplete_cls(
                        f"pull request #{pr_num} file entry has invalid status: {status!r}"
                    )
                filename = entry.get("filename")
                if not isinstance(filename, str) or not filename:
                    raise incomplete_cls(
                        f"pull request #{pr_num} file entry has invalid filename: {filename!r}"
                    )
                if status == "removed":
                    continue
                if status not in ("added", "renamed", "copied", "modified", "changed"):
                    raise incomplete_cls(
                        f"pull request #{pr_num} file entry has invalid status: {status!r}"
                    )
                match = WORK_ITEM_MANIFEST_RE.match(filename)
                if not match:
                    continue
                if status == "modified":
                    if not base_sha or not head_sha:
                        raise incomplete_cls(
                            f"pull request #{pr_num} modified {filename} but "
                            "base/head SHA is missing; cannot verify whether "
                            "a work-item ID was introduced"
                        )
                    head_aid = _fetch_manifest_aid(
                        repository, filename, head_sha, incomplete_cls=incomplete_cls
                    )
                    if head_aid is None:
                        continue
                    base_aid = _fetch_manifest_aid(
                        repository, filename, base_sha, incomplete_cls=incomplete_cls
                    )
                    if head_aid != base_aid:
                        aids.add(head_aid)
                else:
                    if not head_sha:
                        raise incomplete_cls(
                            f"pull request #{pr_num} {status} {filename} but "
                            "head SHA is missing; cannot verify declared "
                            "work-item ID"
                        )
                    head_aid = _fetch_manifest_aid(
                        repository, filename, head_sha, incomplete_cls=incomplete_cls
                    )
                    if head_aid is not None:
                        aids.add(head_aid)
            if len(files) < 100:
                break
            if file_page >= MAX_PR_FILES_PAGES:
                raise incomplete_cls(
                    f"pull request #{pr_num} files reached the 3,000-file "
                    "GitHub API pagination ceiling; cannot verify collision safety"
                )
            file_page += 1
        result[pr_num] = aids

    if cache is not None:
        cache[repository] = result
    return result


def _b_row_is_projection(
    b_row: dict, work_item_id: str, aid_claims_prefix: str
) -> bool:
    reservation = b_row.get("reservation")
    return (
        isinstance(reservation, dict)
        and reservation.get("ref") == f"{aid_claims_prefix}{work_item_id}"
    )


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
    aid_claims_prefix: str = "refs/heads/aid-claims/",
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

    if b_row is not None:
        if not isinstance(b_row, dict):
            return False, "ledger row is not a JSON object"
        if b_row.get("status") != "CLAIMED":
            return (
                False,
                f"ledger row status is {b_row.get('status')!r}, not 'CLAIMED'",
            )
        b_repo = b_row.get("repository")
        if (
            not isinstance(repository, str)
            or not repository.strip()
            or not isinstance(b_repo, str)
            or b_repo != repository
        ):
            return (
                False,
                f"ledger row repository {b_repo!r} does not match {repository!r}",
            )

    if effective_pull_request == -1:
        return False, "claim was explicitly released"

    claim = record.get("claim")
    claim_dict = claim if isinstance(claim, dict) else {}
    a_claim_pr, why = claim_pr_fn(claim_dict, repository)
    source_pr: int | None = None
    if (
        isinstance(effective_pull_request, int)
        and not isinstance(effective_pull_request, bool)
        and effective_pull_request > 0
    ):
        source_pr = effective_pull_request
    else:
        source_pr = a_claim_pr
        if (
            source_pr is None
            and isinstance(b_row, dict)
            and _b_row_is_projection(b_row, work_item_id, aid_claims_prefix)
        ):
            b_pr = b_row.get("pull_request")
            if isinstance(b_pr, int) and not isinstance(b_pr, bool) and b_pr > 0:
                source_pr = b_pr

    if isinstance(b_row, dict):
        b_pr = b_row.get("pull_request")
        is_proj = _b_row_is_projection(b_row, work_item_id, aid_claims_prefix)
        if b_pr is None:
            if not is_proj:
                return (
                    False,
                    "historical ledger row has no pull_request owner; "
                    "cannot verify identity with A claim",
                )
        elif not isinstance(b_pr, int) or isinstance(b_pr, bool) or b_pr <= 0:
            return False, f"ledger row has invalid pull_request {b_pr!r}"
        else:
            allowed_owners = {pr for pr in (source_pr, a_claim_pr) if pr is not None}
            if b_pr not in allowed_owners:
                return (
                    False,
                    f"ledger row owner pull request #{b_pr} does not match "
                    f"A claim source pull request {sorted(allowed_owners)}",
                )
            if b_pr != current_pull_request:
                b_state = pr_state_fn(b_pr, repository)
                if b_state != "CLOSED":
                    return (
                        False,
                        f"ledger row owner pull request #{b_pr} is {b_state}; "
                        "rollup inheritance requires a CLOSED (unmerged) owner",
                    )

    if source_pr is None:
        return False, f"source pull request cannot be resolved ({why or 'unknown'})"

    if source_pr != current_pull_request:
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

    if source_pr == current_pull_request:
        return True, f"already bound to current PR #{current_pull_request}"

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
    aid_claims_prefix: str = "refs/heads/aid-claims/",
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

    # Pass effective_pull_request=None so rollup_inheritance_authorises
    # independently resolves and verifies the authoritative source PR via
    # claim_pr_fn (including legacy claims without a numeric pull_request_number).
    ok, reason = rollup_inheritance_authorises(
        work_item_id=work_item_id,
        record=record,
        effective_pull_request=None,
        current_pull_request=current_pull_request,
        pull_request_head_ref=pull_request_head_ref,
        repository=repository,
        pr_state_fn=pr_state_fn,
        claim_pr_fn=claim_pr_fn,
        open_pr_work_items_fn=open_pr_work_items_fn,
        b_row=b_row,
        aid_claims_prefix=aid_claims_prefix,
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


def evaluate_claim_rollup(
    *,
    work_item_id: str,
    record: dict,
    effective: int | None,
    pull_request: int | None,
    pull_request_head_ref: str | None,
    repository: str | None,
    pr_state_fn: Callable[[int, str | None], str],
    claim_pr_fn: Callable[[dict, str | None], tuple[int | None, str]],
    open_pr_work_items_fn: Callable[[], dict[int, set[str]]],
) -> tuple[bool, str | None]:
    """Evaluate rollup inheritance for one record in ``check_work_item_claims``."""
    claim_block = record.get("claim")
    claim_pr = (
        claim_block.get("pull_request_number")
        if isinstance(claim_block, dict)
        else None
    )
    bound_pr = claim_pr if effective is None else effective
    if pull_request is None or not is_rollup_head_ref(pull_request_head_ref):
        return False, None
    allow_rollup, rollup_reason = rollup_inheritance_authorises(
        work_item_id=work_item_id,
        record=record,
        effective_pull_request=effective,
        current_pull_request=pull_request,
        pull_request_head_ref=pull_request_head_ref,
        repository=repository,
        pr_state_fn=pr_state_fn,
        claim_pr_fn=claim_pr_fn,
        open_pr_work_items_fn=open_pr_work_items_fn,
    )
    if bound_pr == pull_request:
        if allow_rollup:
            return False, None
        return False, (
            rollup_reason if record.get("status") == "CLAIMED" else None
        )
    if allow_rollup:
        return True, None
    return False, (rollup_reason if bound_pr is None else None)


class RollupInheritanceContext:
    """Stateful helper for rollup inheritance in ``check_work_item_uniqueness``."""

    def __init__(
        self,
        *,
        repository: str | None,
        pull_request: int | None,
        pull_request_head_ref: str | None,
        event_records: dict[str, list[dict]],
        event_matches_identity_fn: Callable[[dict, dict | None], bool],
        incomplete_cls: type[Exception],
        pr_states: dict[int, str] | None = None,
        branch_prs: dict[str, int] | None = None,
        open_pr_work_items: dict[int, set[str]] | None = None,
        aid_claims_prefix: str = "refs/heads/aid-claims/",
    ) -> None:
        self.repository = repository
        self.pull_request = pull_request
        self.pull_request_head_ref = pull_request_head_ref
        self.event_records = event_records
        self.event_matches_identity_fn = event_matches_identity_fn
        self.incomplete_cls = incomplete_cls
        self.pr_states = pr_states
        self.branch_prs = branch_prs
        self.open_pr_work_items_override = open_pr_work_items
        self.aid_claims_prefix = aid_claims_prefix
        self.pr_state_cache: dict[object, str] = {}
        self.branch_pr_cache: dict[str, int | None] = {}
        self.open_pr_cache: dict[str, dict[int, set[str]]] = {}
        self.inherited: dict[str, str] = {}

    def pr_state(self, num: int, repo_name: str | None) -> str:
        return fetch_pr_state(
            num,
            repo_name,
            pr_states=self.pr_states,
            cache=self.pr_state_cache,
            incomplete_cls=self.incomplete_cls,
        )

    def claim_pr(self, claim: dict, repo_name: str | None) -> tuple[int | None, str]:
        bound = claim.get("pull_request_number")
        if isinstance(bound, int) and not isinstance(bound, bool) and bound > 0:
            return bound, ""
        branch = claim.get("source_branch")
        if isinstance(branch, str) and branch.strip():
            number = fetch_pr_for_branch(
                branch.strip(),
                repo_name,
                branch_prs=self.branch_prs,
                cache=self.branch_pr_cache,
                incomplete_cls=self.incomplete_cls,
            )
            if number is not None:
                return number, ""
            return None, f"no pull request was ever opened for source_branch {branch!r}"
        return None, "the claim names neither pull_request_number nor source_branch"

    def open_pr_work_items(self) -> dict[int, set[str]]:
        return fetch_open_pr_work_items(
            self.repository,
            open_pr_work_items=self.open_pr_work_items_override,
            cache=self.open_pr_cache,
            incomplete_cls=self.incomplete_cls,
        )

    def effective_pr_from_events(
        self, work_item_id: str, record: dict | None, claim_ref_sha: str | None
    ) -> int | None:
        if not isinstance(record, dict) or not claim_ref_sha:
            return None
        claim = record.get("claim")
        claim_dict = claim if isinstance(claim, dict) else None
        events_for_id = [
            ev
            for ev in self.event_records.get(work_item_id, [])
            if ev.get("work_item_id") == work_item_id
            and ev.get("claim_ref_sha") == claim_ref_sha
            and self.event_matches_identity_fn(ev, claim_dict)
        ]
        pr_bound = [
            ev for ev in events_for_id if ev.get("event_type") == "PR_BOUND"
        ]
        if len(pr_bound) == 1:
            rel = pr_bound[0].get("related_pr")
            if isinstance(rel, int) and not isinstance(rel, bool) and rel > 0:
                recorded_raw = (
                    claim_dict.get("pull_request_number")
                    if isinstance(claim_dict, dict)
                    else None
                )
                predecessor = (
                    recorded_raw
                    if isinstance(recorded_raw, int)
                    and not isinstance(recorded_raw, bool)
                    and recorded_raw > 0
                    else None
                )
                if (
                    predecessor is None
                    and isinstance(claim_dict, dict)
                    and claim_dict.get("source_branch")
                ):
                    resolved_pr, _ = self.claim_pr(claim_dict, self.repository)
                    if resolved_pr is None:
                        return None
                    predecessor = resolved_pr
                if predecessor is not None and predecessor != rel:
                    if self.pr_state(predecessor, self.repository) != "CLOSED":
                        return None
                return rel
        if not pr_bound and any(
            ev.get("event_type") == "CLAIM_RELEASED" for ev in events_for_id
        ):
            return -1
        return None

    def matching_pr_bound_events(
        self, work_item_id: str, record: dict | None, claim_ref_sha: str | None
    ) -> list[dict]:
        if not isinstance(record, dict) or not claim_ref_sha:
            return []
        claim = record.get("claim")
        claim_dict = claim if isinstance(claim, dict) else None
        return [
            ev
            for ev in self.event_records.get(work_item_id, [])
            if ev.get("event_type") == "PR_BOUND"
            and ev.get("work_item_id") == work_item_id
            and ev.get("claim_ref_sha") == claim_ref_sha
            and self.event_matches_identity_fn(ev, claim_dict)
        ]

    def disambiguate_duplicate_pr_bound(
        self,
        work_item_id: str,
        record: dict | None,
        claim_ref_sha: str | None,
        *,
        b_row: dict | None = None,
    ) -> tuple[bool, bool, str]:
        """Return ``(is_duplicate, authorised, reason)`` for duplicate PR_BOUND."""
        if self.pull_request is None:
            return False, False, ""
        pr_bound = self.matching_pr_bound_events(work_item_id, record, claim_ref_sha)
        if len(pr_bound) <= 1:
            return False, False, ""
        resolved, reason = disambiguate_rollup_pr_bound_events(
            work_item_id=work_item_id,
            record=record,
            matching_events=pr_bound,
            current_pull_request=self.pull_request,
            pull_request_head_ref=self.pull_request_head_ref,
            repository=self.repository,
            pr_state_fn=self.pr_state,
            claim_pr_fn=self.claim_pr,
            open_pr_work_items_fn=self.open_pr_work_items,
            b_row=b_row,
            aid_claims_prefix=self.aid_claims_prefix,
        )
        return True, resolved == self.pull_request and resolved is not None, reason

    def try_inherit(
        self,
        work_item_id: str,
        record: dict | None,
        claim_ref_sha: str | None,
        *,
        b_row: dict | None = None,
        check_duplicate: bool = True,
    ) -> tuple[bool, str | None]:
        """Attempt duplicate-PR_BOUND disambiguation or rollup inheritance.

        Returns ``(handled_and_authorised, duplicate_denial_reason)``.
        When ``handled_and_authorised`` is True, ``self.inherited[work_item_id]``
        is populated. When ``duplicate_denial_reason`` is non-None, duplicate
        ``PR_BOUND`` events existed and disambiguation explicitly denied them.
        """
        if check_duplicate:
            is_dup, dup_ok, dup_reason = self.disambiguate_duplicate_pr_bound(
                work_item_id, record, claim_ref_sha, b_row=b_row
            )
            if is_dup:
                if dup_ok:
                    self.inherited[work_item_id] = dup_reason
                    return True, None
                return False, dup_reason
        eff_pr = self.effective_pr_from_events(work_item_id, record, claim_ref_sha)
        ok, reason = rollup_inheritance_authorises(
            work_item_id=work_item_id,
            record=record,
            effective_pull_request=eff_pr,
            current_pull_request=self.pull_request,
            pull_request_head_ref=self.pull_request_head_ref,
            repository=self.repository,
            pr_state_fn=self.pr_state,
            claim_pr_fn=self.claim_pr,
            open_pr_work_items_fn=self.open_pr_work_items,
            b_row=b_row,
            aid_claims_prefix=self.aid_claims_prefix,
        )
        if ok:
            self.inherited[work_item_id] = reason
            return True, None
        return False, None
