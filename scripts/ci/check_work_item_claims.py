#!/usr/bin/env python3
"""Verify that every newly introduced work-item id holds a valid claim ref.

This checker owns exactly one question: *outside* the candidate tree, does
another work item already own this id, and does this change hold a valid claim?
Inside-tree duplicate declarations stay with ``check_work_item_uniqueness.py``;
that rule is not reimplemented here (p76 section 5).

Verdicts (p76 section 4), never merged into one vague "duplicate":

  CLAIM_VALID        exit 0  ref, record, identity binding and status all valid
  UNCLAIMED_ID       exit 1  the candidate introduces an id with no claim ref
  AID_ALREADY_CLAIMED exit 1 the record is structurally valid but its status is a
                              permanent tombstone (MERGED/ABANDONED/EXPIRED), so
                              it never authorises a new use
  CLAIM_INVALID      exit 1  the ref exists but the record cannot authorise this use
  QUARANTINED        exit 1  the claim ref carries an attestations/<AID>.yaml with
                              status: QUARANTINED and no records/<AID>.yaml. The id
                              is permanently reserved and never authorises a new
                              use; this verdict exists so a quarantined id is
                              distinguishable from an absent record, countable, and
                              reportable. It is not a weaker CLAIM_INVALID: it
                              fails exactly the same way, and only adds the reason
                              and the quarantine timestamp to the message.
  CLAIM_UNVERIFIED   exit 1  the id is already on the base tree and the claim names
                              no pull request whose merge state can be read, so
                              history cannot be told apart from a new grab
  CLAIM_TREE_MISMATCH exit 1  the claim and the tree disagree about the id: the id
                              is already on the base tree and its claim is still
                              held by an open pull request, the candidate carries
                              no (or more than one) manifest, the directory and the
                              declared id differ, or the target path is wrong
  INCOMPLETE         exit 2  refs or trees could not be read; uniqueness unproven

UNCLAIMED_IN_BASE exit 0 means the id is already on the base tree and no claim
ref names it. Such an id is legacy debt, not this change's doing: a claim cannot
be created for an id the tree already owns, so it is counted and registered
instead of failing. The count is printed with every verdict and may only shrink;
a count above ``registered_count`` in
``scripts/ci/baselines/claim-unclaimed-in-base.txt`` is exit 1, and so is a
missing, malformed or expired registration. Without that ledger the silent skip
was indistinguishable from a clean run.

NOT_APPLICABLE exit 0 means the run had nothing to check (``checked=0`` and no
historical claim), for example a ``mode=changed`` run whose diff touches no
work-item manifest. It is reported under its own name so that "nothing was
checked" is never printed as PASS: a green PASS with ``checked=0`` is the
signature of a gate that verified nothing.

A 404, a network error or an API permission error is never interpreted as
"unclaimed": only a complete listing may produce UNCLAIMED_ID.

Which pull request may *use* a claim is decided from two sources, in order. The
claim record's ``claim.pull_request_number`` is the binding written at claim
time and can never be rewritten, because the record is create-only. The
append-only ``PR_BOUND`` event family (``refs/heads/aid-claim-events/<AID>/
<event_id>``) lets that binding move without touching the record: exactly one
event whose ``claim_ref_sha`` is this claim ref's own object SHA replaces it.
Zero events leave the record binding in force; two or more are an integrity
error and fail closed rather than falling back. A transfer is authorised only
when the previously bound pull request is verified closed and unmerged, since a
merged predecessor already delivered through that path and an open one would
leave two pull requests holding the same delivery. Occupancy is untouched: this
checker decides use, and ``Occupied(x)`` stays durable across any transfer.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import yaml

try:  # run directly: python scripts/ci/check_work_item_claims.py
    from check_work_item_uniqueness import event_matches_claim_identity
except ImportError:  # imported as scripts.ci.check_work_item_claims
    from scripts.ci.check_work_item_uniqueness import event_matches_claim_identity

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3,4}\Z")
STAGE0_IDENTIFIER_STATUS = (
    "coordinator_verified_unique_see_identifier_evidence"
)
MANIFEST_ROOT = "14-ai-development/work-items"
MANIFEST_RE = re.compile(
    rf"^{MANIFEST_ROOT}/(?P<dir>AID-[0-9]{{4}}-[0-9]{{3,4}})/manifest\.ya?ml$"
)
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
EVENT_REF_PREFIX = "refs/heads/aid-claim-events/"
RECORD_PATH_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
# A quarantined id has no record: quarantine replaces the unused record with an
# attestation inside the claim commit. Reading only records/ therefore renders
# "quarantined" and "never claimed" identical, which is what this path fixes.
ATTESTATION_PATH_TEMPLATE = "scripts/ci/aid-claims/attestations/{work_item_id}.yaml"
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
INDEX_PATH = "14-ai-development/work-items/INDEX.md"
UNCLAIMED_IN_BASE_REGISTRATION = (
    "scripts/ci/baselines/claim-unclaimed-in-base.txt"
)
INDEX_LINK_RE = re.compile(
    r"\[(AID-[0-9]{4}-[0-9]{3,4})\]"
    r"\((AID-[0-9]{4}-[0-9]{3,4})/manifest\.ya?ml\)"
)
KNOWN_STATUSES = frozenset({"CLAIMED", "MERGED", "ABANDONED", "EXPIRED"})
TERMINAL_STATUSES = frozenset({"MERGED", "ABANDONED", "EXPIRED"})
TIMEOUT = 120

# Repository the checker reads. ``None`` means the current working directory;
# tests point it at a throwaway repository.
_GIT_CWD: str | None = None


def _git_command(args: tuple[str, ...]) -> list[str]:
    return ["git", "-C", _GIT_CWD, *args] if _GIT_CWD else ["git", *args]


class Incomplete(RuntimeError):
    """Uniqueness cannot be proven; the check must fail closed."""


# Pull-request state is read from the GitHub REST API with the workflow token.
# Tests inject these maps instead, so no test touches the network.
_PR_STATES: dict[int, str] | None = None
_BRANCH_PRS: dict[str, int] | None = None
API_ROOT = "https://api.github.com"


def _api(path: str, token: str) -> object:
    request = urllib.request.Request(
        API_ROOT + path,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "check-work-item-claims",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read() or b"null")
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError) as exc:
        raise Incomplete(f"GET {path}: {type(exc).__name__}: {exc}") from exc


def _token() -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise Incomplete(
            "GITHUB_TOKEN is missing; pull request state cannot be read"
        )
    return token


def pr_state(pull_request: int, repository: str | None) -> str:
    """MERGED, OPEN or CLOSED for one pull request. Anything else is INCOMPLETE.

    The merge state is the fact that separates a historical claim (the work it
    claimed is merged, so the ref is evidence) from a claim somebody is still
    holding (the id is contested and the claim must keep the check red).
    """
    if _PR_STATES is not None and pull_request in _PR_STATES:
        return _PR_STATES[pull_request].upper()
    if not repository:
        raise Incomplete(
            f"pull request {pull_request} state needs --repository"
        )
    payload = _api(f"/repos/{repository}/pulls/{pull_request}", _token())
    if not isinstance(payload, dict):
        raise Incomplete(f"pull request {pull_request} response is not an object")
    if payload.get("merged_at"):
        return "MERGED"
    return "OPEN" if payload.get("state") == "open" else "CLOSED"


def pr_for_branch(branch: str, repository: str | None) -> int | None:
    """The newest pull request whose head is ``branch``, or None."""
    if _BRANCH_PRS is not None and branch in _BRANCH_PRS:
        return _BRANCH_PRS[branch]
    if not repository or "/" not in repository:
        raise Incomplete(f"pull request for {branch!r} needs --repository")
    owner = repository.split("/")[0]
    query = urllib.parse.urlencode({"head": f"{owner}:{branch}", "state": "all", "per_page": 100})
    payload = _api(f"/repos/{repository}/pulls?{query}", _token())
    if not isinstance(payload, list):
        raise Incomplete(f"pull request list for {branch!r} is not an array")
    numbers = [
        item.get("number")
        for item in payload
        if isinstance(item, dict) and isinstance(item.get("number"), int)
    ]
    return max(numbers) if numbers else None


def claim_pull_request(
    claim: dict, repository: str | None
) -> tuple[int | None, str]:
    """The pull request a claim record is evidence about, or why it is unknown.

    ``claim.pull_request_number`` is authoritative when present. Legacy records
    (the ones already sitting on protected claim refs) predate that field and
    name only their ``source_branch``; the branch still identifies the pull
    request that carried the claim, which is what its merge state is read from.
    """
    bound = claim.get("pull_request_number")
    if isinstance(bound, int) and bound > 0:
        return bound, ""
    branch = claim.get("source_branch")
    if isinstance(branch, str) and branch.strip():
        number = pr_for_branch(branch.strip(), repository)
        if number is not None:
            return number, ""
        return None, f"no pull request was ever opened for source_branch {branch!r}"
    return None, "the claim names neither pull_request_number nor source_branch"


def list_event_refs(remote: str) -> dict[str, dict[str, str]]:
    """Map AID -> {event_id: ref object SHA}. A failed census is INCOMPLETE."""
    result = try_git("ls-remote", "--heads", remote, f"{EVENT_REF_PREFIX}*")
    if result is None or result.returncode:
        detail = "" if result is None else result.stderr.strip()
        raise Incomplete(
            f"cannot list {EVENT_REF_PREFIX}* on {remote}: "
            f"{detail or 'git ls-remote failed'}"
        )
    events: dict[str, dict[str, str]] = {}
    for line in result.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if not ref.startswith(EVENT_REF_PREFIX):
            continue
        suffix = ref[len(EVENT_REF_PREFIX):].split("/")
        if (
            len(suffix) != 2
            or not AID_RE.fullmatch(suffix[0])
            or not EVENT_ID_RE.fullmatch(suffix[1])
        ):
            raise Incomplete(f"claim event ref {ref} has no <AID>/<event_id> suffix")
        events.setdefault(suffix[0], {})[suffix[1]] = sha.strip()
    return events


def fetch_event_refs(remote: str, events: dict[str, dict[str, str]]) -> None:
    if not events:
        return
    result = try_git(
        "fetch",
        "--no-tags",
        "--quiet",
        remote,
        f"+{EVENT_REF_PREFIX}*:refs/aid-claim-events-check/*",
    )
    if result is None or result.returncode:
        detail = "" if result is None else result.stderr.strip()
        raise Incomplete(f"cannot fetch claim event refs from {remote}: {detail}")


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
) -> tuple[list[dict], list[str]]:
    """Valid ``PR_BOUND`` events for this claim lifecycle, plus integrity problems.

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
        result = try_git("show", f"{sha}:{path}")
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
        if not event_matches_claim_identity(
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
        state = pr_state(released_pr, repository)
        if state != "CLOSED":
            problems.append(
                f"CLAIM_RELEASED for {work_item_id} PR {released_pr} is {state}; only closed-unmerged PRs may be released"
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
        state = pr_state(recorded, repository)
        if state != "CLOSED":
            problems.append(
                f"binding transfer {recorded} -> {effective} is not authorised: "
                f"pull request {recorded} is {state}, and only a closed, unmerged "
                "pull request may hand the binding on"
            )
            return None, problems
    return effective, problems


def git(*args: str) -> str:
    try:
        result = subprocess.run(
            _git_command(args), capture_output=True, timeout=TIMEOUT, text=True, encoding="utf-8", errors="replace"
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Incomplete(f"git {' '.join(args)}: {type(exc).__name__}: {exc}") from exc
    if result.returncode:
        raise Incomplete(
            f"git {' '.join(args)} exited {result.returncode}: "
            f"{result.stderr.strip()}"
        )
    return result.stdout


def try_git(*args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            _git_command(args), capture_output=True, timeout=TIMEOUT, text=True, encoding="utf-8", errors="replace"
        )
    except (OSError, subprocess.SubprocessError):
        return None


def resolve(ref: str, label: str) -> str:
    if not ref:
        raise Incomplete(f"{label} ref is empty")
    return git("rev-parse", "--verify", f"{ref}^{{commit}}").strip()


def merge_base(base: str, head: str) -> str:
    """The commit this change actually forks from.

    ``git diff base head`` on a stale branch also reports the base's own newer
    commits as if the candidate reverted them. That would turn main's edits to
    somebody else's manifest into a claim/tree mismatch on this pull request.
    """
    result = try_git("merge-base", base, head)
    if result is None or result.returncode or not result.stdout.strip():
        raise Incomplete(f"cannot compute a merge base for {base} and {head}")
    return result.stdout.strip()


def list_claim_refs(remote: str) -> dict[str, str]:
    """Map AID -> ref object SHA. A failed listing is INCOMPLETE, never empty."""
    result = try_git("ls-remote", "--heads", remote, f"{CLAIM_REF_PREFIX}*")
    if result is None or result.returncode:
        detail = "" if result is None else result.stderr.strip()
        raise Incomplete(
            f"cannot list {CLAIM_REF_PREFIX}* on {remote}: {detail or 'git ls-remote failed'}"
        )
    claims: dict[str, str] = {}
    for line in result.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if not ref.startswith(CLAIM_REF_PREFIX):
            continue
        work_item_id = ref[len(CLAIM_REF_PREFIX):]
        if not AID_RE.match(work_item_id):
            raise Incomplete(f"claim ref {ref} does not carry an AID suffix")
        claims[work_item_id] = sha.strip()
    return claims


def fetch_claim_refs(remote: str, claims: dict[str, str]) -> None:
    if not claims:
        return
    result = try_git(
        "fetch",
        "--no-tags",
        "--quiet",
        remote,
        f"+{CLAIM_REF_PREFIX}*:refs/aid-claims-check/*",
    )
    if result is None or result.returncode:
        detail = "" if result is None else result.stderr.strip()
        raise Incomplete(f"cannot fetch claim refs from {remote}: {detail}")


def read_record(sha: str, work_item_id: str) -> tuple[dict | None, str]:
    """Return (record, reason). A missing or unreadable record is a violation."""
    path = RECORD_PATH_TEMPLATE.format(work_item_id=work_item_id)
    result = try_git("show", f"{sha}:{path}")
    if result is None or result.returncode:
        # Read-only compatibility for pre-schema claim refs. These records
        # predate records/<AID>.yaml and contain a root-level `branch`.
        # Never update the ref or synthesize a new claim record.
        legacy_path = "claim.yaml"
        legacy = try_git("show", f"{sha}:{legacy_path}")
        if legacy is None or legacy.returncode:
            return None, f"claim ref {sha} carries no readable {path}"
        try:
            old = yaml.safe_load(legacy.stdout)
        except yaml.YAMLError as exc:
            return None, f"{legacy_path} at {sha} is not valid YAML: {exc}"
        if not isinstance(old, dict):
            return None, f"{legacy_path} at {sha} is not a mapping"
        if old.get("work_item_id") != work_item_id:
            return None, (
                f"{legacy_path} at {sha} declares work_item_id "
                f"{old.get('work_item_id')!r}, expected {work_item_id!r}"
            )
        branch = old.get("branch")
        if not isinstance(branch, str) or not branch.strip():
            return None, (
                f"{legacy_path} at {sha} has no readable root-level branch"
            )
        return {
            "work_item_id": work_item_id,
            "status": old.get("status"),
            "claim": {
                "source_branch": branch.strip(),
            },
        }, ""
    try:
        data = yaml.safe_load(result.stdout)
    except yaml.YAMLError as exc:
        return None, f"{path} at {sha} is not valid YAML: {exc}"
    if not isinstance(data, dict):
        return None, f"{path} at {sha} is not a mapping"
    return data, ""


def read_quarantine(sha: str, work_item_id: str) -> dict | None:
    """The quarantine attestation this claim commit carries, when it carries one.

    Quarantine is the deliberate third state: the claim ref exists, the record
    was replaced by an attestation, and the id stays permanently reserved. It is
    read here only to name the verdict; it never widens what may merge.
    """
    path = ATTESTATION_PATH_TEMPLATE.format(work_item_id=work_item_id)
    result = try_git("show", f"{sha}:{path}")
    if result is None or result.returncode:
        return None
    try:
        data = yaml.safe_load(result.stdout)
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict) or data.get("status") != QUARANTINED:
        return None
    return data


def unreadable_claim(work_item_id: str, ref_sha: str, reason: str) -> tuple[str, bool]:
    """The violation for a claim ref with no usable record, and whether it is a quarantine.

    Both outcomes are exit 1. The only difference is the verdict name and the
    evidence the message carries: a quarantined id reports its reason code and
    quarantine timestamp instead of the generic "no readable record".
    """
    attestation = read_quarantine(ref_sha, work_item_id)
    prefix = (
        f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}"
    )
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


def validate_record(
    record: dict,
    *,
    work_item_id: str,
    ref_sha: str,
    pull_request: int | None,
    effective_pull_request: int | None = None,
) -> list[str]:
    """Every reason this record cannot authorise the current change."""
    problems: list[str] = []
    if record.get("schema_version") != 1:
        problems.append(f"schema_version is {record.get('schema_version')!r}, expected 1")
    if record.get("work_item_id") != work_item_id:
        problems.append(
            f"record declares work_item_id {record.get('work_item_id')!r}, "
            f"ref suffix is {work_item_id!r}"
        )
    status = record.get("status")
    if status not in KNOWN_STATUSES:
        problems.append(f"status {status!r} is not one of {sorted(KNOWN_STATUSES)}")

    claim = record.get("claim")
    if not isinstance(claim, dict):
        problems.append("claim block is missing or not a mapping")
        claim = {}
    for key in ("principal", "actor", "created_at", "expires_at", "nonce"):
        if not claim.get(key):
            problems.append(f"claim.{key} is missing")
    for key in ("created_at", "expires_at"):
        value = claim.get(key)
        if isinstance(value, str) and not re.match(
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$", value
        ):
            problems.append(f"claim.{key} {value!r} is not UTC RFC 3339")

    target = record.get("target")
    expected_manifest = f"{MANIFEST_ROOT}/{work_item_id}/manifest.yaml"
    if not isinstance(target, dict):
        problems.append("target block is missing or not a mapping")
    elif target.get("manifest_path") != expected_manifest:
        problems.append(
            f"target.manifest_path is {target.get('manifest_path')!r}, "
            f"expected {expected_manifest!r}"
        )

    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        problems.append("provenance block is missing or not a mapping")
    else:
        declared = provenance.get("claim_commit")
        if declared not in (None, "SELF", ref_sha):
            problems.append(
                f"provenance.claim_commit {declared!r} neither SELF nor the ref "
                f"object SHA {ref_sha}"
            )

    # The effective binding is the transferred one when a valid PR_BOUND event
    # exists; only the caller decides that, so this stays structural otherwise.
    bound = (
        claim.get("pull_request_number")
        if effective_pull_request is None
        else effective_pull_request
    )
    if bound not in (None, -1) and pull_request is not None and bound != pull_request:
        problems.append(
            f"claim is bound to pull request {bound}, this change is {pull_request}"
        )
    return problems


def manifest_map_at(
    tree: str,
) -> tuple[dict[str, list[str]], list[tuple[str, str, str]]]:
    """Map declared AID -> manifest paths, plus directory/declaration mismatches.

    The id is read from the manifest content, never from the directory name. A
    manifest whose directory disagrees with the id it declares is reported, and
    a manifest with no usable id is reported too: neither may hide a duplicate.

    The canonical work_item_id field takes precedence; legacy manifests may use
    aid as an alias when work_item_id is absent. If both fields are present,
    they must declare the same identity.

    The nested work_item.proposed_id declaration is considered only for
    STAGE_0_WORK_ITEM_REGISTRATION records and only when
    work_item.identifier_status exactly equals STAGE0_IDENTIFIER_STATUS.
    This follows the adoption rule in policy.md section 2.1 and the
    identifier_status gating in check_work_item_registry.py::manifest_identity.

    An unapproved nested proposed_id is not an identity source. If it is the
    only populated identity declaration, identity resolution fails closed
    through Incomplete. If a top-level identity exists, that top-level identity
    remains effective and an unapproved nested proposed_id is ignored: it
    neither overrides the top-level identity nor creates an identity conflict.

    When the nested declaration is approved, it participates in identity
    consistency checks against populated top-level declarations. A conflicting
    approved nested declaration is reported as an identity conflict.
    Ordinary manifests never read work_item.proposed_id.
    """
    listing = try_git(
        "ls-tree", "-r", "-z", "--name-only", "--full-tree", tree, "--", MANIFEST_ROOT
    )
    if listing is None or listing.returncode:
        raise Incomplete(f"cannot list {MANIFEST_ROOT} on {tree}")
    ids: dict[str, list[str]] = {}
    mismatches: list[tuple[str, str, str]] = []
    for path in listing.stdout.split("\0"):
        if not path or not MANIFEST_RE.match(path):
            continue
        result = try_git("show", f"{tree}:{path}")
        if result is None or result.returncode:
            raise Incomplete(f"cannot read {path} on {tree}")
        try:
            data = yaml.safe_load(result.stdout)
        except yaml.YAMLError as exc:
            raise Incomplete(f"{path} on {tree} is not valid YAML: {exc}") from exc

        is_mapping = isinstance(data, dict)
        work_item_id = data.get("work_item_id") if is_mapping else None
        legacy_aid = data.get("aid") if is_mapping else None
        record_type = data.get("record_type") if is_mapping else None
        directory_id = MANIFEST_RE.match(path).group("dir")

        stage0_proposed_id = None
        if record_type == "STAGE_0_WORK_ITEM_REGISTRATION":
            work_item = data.get("work_item")
            if isinstance(work_item, dict):
                proposed_id = work_item.get("proposed_id")
                identifier_status = work_item.get("identifier_status")

                if (
                    proposed_id is not None
                    and identifier_status == STAGE0_IDENTIFIER_STATUS
                ):
                    stage0_proposed_id = proposed_id
                elif (
                    proposed_id is not None
                    and work_item_id is None
                    and legacy_aid is None
                ):
                    raise Incomplete(
                        f"{path} on {tree} has nested proposed_id "
                        f"{proposed_id!r} without the required "
                        f"work_item.identifier_status "
                        f"{STAGE0_IDENTIFIER_STATUS!r}"
                    )

            if stage0_proposed_id is not None:
                top_level_identity = (
                    work_item_id if work_item_id is not None else legacy_aid
                )
                if (
                    top_level_identity is not None
                    and top_level_identity != stage0_proposed_id
                ):
                    mismatches.append(
                        (
                            path,
                            f"identity conflict: top-level identity="
                            f"{top_level_identity!r}, "
                            f"work_item.proposed_id={stage0_proposed_id!r}",
                            directory_id,
                        )
                    )
                    continue

        if work_item_id is not None and legacy_aid is not None:
            if work_item_id != legacy_aid:
                mismatches.append(
                    (
                        path,
                        f"identity conflict: work_item_id={work_item_id!r}, "
                        f"aid={legacy_aid!r}",
                        directory_id,
                    )
                )
                continue

        declared_id = work_item_id if work_item_id is not None else legacy_aid

        if (
            declared_id is None
            and record_type == "STAGE_0_WORK_ITEM_REGISTRATION"
        ):
            declared_id = stage0_proposed_id

        if (
            not isinstance(declared_id, str)
            or not declared_id
            or not AID_RE.match(declared_id)
        ):
            mismatches.append((path, repr(declared_id), directory_id))
            continue

        ids.setdefault(declared_id, []).append(path)
        if declared_id != directory_id:
            mismatches.append((path, declared_id, directory_id))
    return ids, mismatches


def manifest_ids_at(tree: str) -> dict[str, str]:
    """Map AID -> first manifest path for one tree."""
    ids, _ = manifest_map_at(tree)
    return {work_item_id: paths[0] for work_item_id, paths in ids.items()}


def changed_paths(base: str, head: str) -> list[tuple[str, str]]:
    result = try_git("diff", "--name-status", "--no-renames", base, head)
    if result is None or result.returncode:
        raise Incomplete(f"cannot diff {base}..{head}")
    changed: list[tuple[str, str]] = []
    for line in result.stdout.splitlines():
        fields = line.split("\t")
        if len(fields) == 2 and fields[0] in {"A", "M", "D"}:
            changed.append((fields[0], fields[1]))
    return changed


def blob_map(tree: str) -> dict[str, str]:
    """Every blob path -> sha for one tree."""
    result = try_git("ls-tree", "-r", "--full-tree", tree)
    if result is None or result.returncode:
        raise Incomplete(f"cannot list the tree of {tree}")
    blobs: dict[str, str] = {}
    for line in result.stdout.splitlines():
        meta, _, path = line.partition("\t")
        fields = meta.split()
        if len(fields) >= 3 and fields[1] == "blob":
            blobs[path] = fields[2]
    return blobs


def touched_paths(base: str, head: str, fork: str) -> list[str]:
    """Paths whose content this change actually altered.

    Name-status alone cannot tell the candidate's own edit from a path the base
    added and the branch merely merged in, or from a path the base edited and
    the branch never saw: in both cases the diff lists the path. Comparing the
    blob at the head against the base and against the fork separates them -- a
    path this change really touched matches neither.
    """
    head_blobs = blob_map(head)
    base_blobs = blob_map(base)
    fork_blobs = blob_map(fork)
    touched: set[str] = set()
    for path, sha in head_blobs.items():
        if sha != base_blobs.get(path) and sha != fork_blobs.get(path):
            touched.add(path)
    for path in (base_blobs.keys() & fork_blobs.keys()) - head_blobs.keys():
        touched.add(path)
    return sorted(touched)


def index_rows_at(tree: str) -> dict[str, set[str]]:
    """AID -> the exact INDEX lines that register it, for one tree."""
    listing = try_git("ls-tree", tree, "--", INDEX_PATH)
    if listing is None or listing.returncode:
        raise Incomplete(f"cannot list {INDEX_PATH} at {tree}")
    if not listing.stdout.strip():
        return {}
    rows: dict[str, set[str]] = {}
    for line in git("show", f"{tree}:{INDEX_PATH}").splitlines():
        match = INDEX_LINK_RE.search(line)
        if match:
            rows.setdefault(match.group(1), set()).add(line.strip())
    return rows


def added_index_ids(base: str, head: str, fork: str) -> set[str]:
    """AIDs whose INDEX registration this change actually authored.

    A row inherited from the base is not this change's doing: a stale branch
    that merges main carries main's rows into the candidate tree, and counting
    those would blame the pull request for a registration somebody else made.
    The accident this check exists for added its own row, which differs from the
    one already on the base, so the row text -- not the id -- is what decides.
    """
    base_rows = index_rows_at(base)
    head_rows = index_rows_at(head)
    fork_rows = index_rows_at(fork)
    return {
        work_item_id
        for work_item_id, rows in head_rows.items()
        if (rows - base_rows.get(work_item_id, set()))
        and (rows - fork_rows.get(work_item_id, set()))
    }


def read_unclaimed_in_base_registration(repo: str | None) -> dict[str, str]:
    """The registered size of the unclaimed-in-base population.

    The population is every work-item id the tree carries without a
    ``refs/heads/aid-claims/<AID>`` ref. A key/value file, not a git object: it
    is read from the checkout, so the ledger moves with the same pull request
    that changes the count. An absent or unparsable file returns {} and the
    caller fails closed.
    """
    root = Path(repo) if repo else Path(".")
    try:
        text = (root / UNCLAIMED_IN_BASE_REGISTRATION).read_text(encoding="utf-8")
    except OSError:
        return {}
    values: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    return values


def _check(
    *,
    base_ref: str,
    head_ref: str,
    remote: str,
    pull_request: int | None,
    verify_all: bool,
    repo: str | None = None,
    repository: str | None = None,
    pr_states: dict[int, str] | None = None,
    branch_prs: dict[str, int] | None = None,
) -> int:
    global _GIT_CWD, _PR_STATES, _BRANCH_PRS
    _GIT_CWD = repo
    _PR_STATES = pr_states
    _BRANCH_PRS = branch_prs
    base = resolve(base_ref, "base")
    head = resolve(head_ref, "candidate")

    claims = list_claim_refs(remote)
    fetch_claim_refs(remote, claims)
    event_refs = list_event_refs(remote)
    fetch_event_refs(remote, event_refs)

    base_ids, _ = manifest_map_at(base)
    head_ids, head_mismatches = manifest_map_at(head)
    fork = merge_base(base, head)
    changed = touched_paths(base, head, fork)
    index_added = added_index_ids(base, head, fork)

    touched: set[str] = set()
    for path in changed:
        match = MANIFEST_RE.match(path)
        if match:
            touched.add(match.group("dir"))

    introduced = set(head_ids) - set(base_ids)
    duplicated = {key for key, paths in head_ids.items() if len(paths) > 1}

    violations: list[str] = []
    checked = 0
    historical = 0
    quarantined = 0
    debt_touched: list[str] = []

    # A manifest whose directory and declared id disagree is a tree fact this
    # change introduced or modified; a pre-existing one is not this PR's fault.
    changed_set = {path for path in changed}
    for path, declared, directory in head_mismatches:
        if path in changed_set:
            violations.append(
                f"CLAIM_TREE_MISMATCH {directory} path={path}: manifest declares "
                f"{declared} under directory {directory}"
            )

    candidates = (
        introduced | duplicated | (touched & set(head_ids)) | (index_added & set(head_ids))
    )
    for work_item_id in sorted(candidates):
        paths = head_ids.get(work_item_id, [])
        ref_sha = claims.get(work_item_id)
        in_base = work_item_id in base_ids
        if ref_sha is None:
            if not in_base:
                violations.append(
                    f"UNCLAIMED_ID {work_item_id} ({paths[0] if paths else 'no manifest'}): "
                    f"no {CLAIM_REF_PREFIX}{work_item_id}; claim the id before "
                    "adding the record"
                )
            else:
                # The tree already owns the id and no ref names it: legacy debt.
                # It cannot be claimed retroactively, so this change is not at
                # fault; it is named here, counted below and capped by a
                # registration that may only shrink.
                debt_touched.append(work_item_id)
            continue
        if in_base:
            # The ref cannot be deleted (ruleset) and the id is already on the
            # base tree. Only a claim whose pull request is still holding the
            # id is a contest; a claim whose pull request has merged is the
            # historical evidence of that merge and must not fail every later
            # pull request that touches the same work item.
            record, reason = read_record(ref_sha, work_item_id)
            if record is None:
                message, is_quarantined = unreadable_claim(
                    work_item_id, ref_sha, reason
                )
                quarantined += is_quarantined
                violations.append(message)
                continue
            claim = record.get("claim")
            try:
                number, why = claim_pull_request(
                    claim if isinstance(claim, dict) else {}, repository
                )
                state = pr_state(number, repository) if number is not None else None
            except Incomplete as exc:
                number, why, state = None, str(exc), None
            if number is None or state is None:
                violations.append(
                    f"CLAIM_UNVERIFIED {work_item_id} "
                    f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}: the id "
                    f"is already present in the base tree at {base_ids[work_item_id]} "
                    f"and {why}; merged work must be attributed to a pull request "
                    "whose merge state can be read"
                )
                continue
            if state == "MERGED":
                historical += 1
                continue
            holder = (
                "this change" if number == pull_request else f"pull request #{number}"
            )
            violations.append(
                f"CLAIM_TREE_MISMATCH {work_item_id} "
                f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}: the id is "
                f"already present in the base tree at {base_ids[work_item_id]} and "
                f"{holder} still holds it (state={state}); a claim cannot authorise "
                "an id the tree already owns"
            )
            continue
        if len(paths) != 1:
            violations.append(
                f"CLAIM_TREE_MISMATCH {work_item_id} "
                f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}: the "
                f"candidate tree carries {len(paths)} manifests for this id"
            )
            continue
        record, reason = read_record(ref_sha, work_item_id)
        if record is None:
            message, is_quarantined = unreadable_claim(
                work_item_id, ref_sha, reason
            )
            quarantined += is_quarantined
            violations.append(message)
            continue
        canonical_path = f"{MANIFEST_ROOT}/{work_item_id}/manifest.yaml"
        target = record.get("target")
        if not isinstance(target, dict) or target.get("manifest_path") != canonical_path:
            declared = target.get("manifest_path") if isinstance(target, dict) else target
            violations.append(
                f"CLAIM_TREE_MISMATCH {work_item_id} "
                f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}: claim target "
                f"is {declared!r}, the candidate manifest is {canonical_path!r}"
            )
            continue
        effective = None
        if pull_request is not None:
            bound_events, event_problems = read_claim_events(
                event_refs, work_item_id, ref_sha, record
            )
            if event_problems:
                violations.append(
                    f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                    f"commit={ref_sha}: {'; '.join(event_problems)}"
                )
                continue
            effective, binding_problems = resolve_binding(
                record,
                work_item_id=work_item_id,
                claim_ref_sha=ref_sha,
                events=bound_events,
                repository=repository,
            )
            if binding_problems:
                violations.append(
                    f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                    f"commit={ref_sha}: {'; '.join(binding_problems)}"
                )
                continue
        problems = validate_record(
            record,
            work_item_id=work_item_id,
            ref_sha=ref_sha,
            pull_request=pull_request,
            effective_pull_request=effective,
        )
        if problems:
            violations.append(
                f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                f"commit={ref_sha}: {'; '.join(problems)}"
            )
            continue
        # A terminal record is structurally valid but never authorises a new
        # use: the id is a permanent tombstone (DUAL-AUTHORITY Q1/Q5/Q6).
        if record.get("status") != "CLAIMED":
            violations.append(
                f"AID_ALREADY_CLAIMED {work_item_id} "
                f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={ref_sha}: "
                f"permanent tombstone status={record.get('status')}; the id is "
                "never reissued"
            )
            continue
        checked += 1

    # The census: every id the tree carries with no claim ref at all. These are
    # legacy manifests predating the ledger, so touching one is not a violation
    # -- but the population is counted with every verdict, each touched id is
    # named, and the total is capped by a registration that may only shrink.
    population = sorted(set(head_ids) - set(claims))
    for work_item_id in sorted(set(debt_touched)):
        print(
            f"NOTE: UNCLAIMED_IN_BASE {work_item_id} "
            f"({head_ids[work_item_id][0]}): base-owned, no claim ref"
        )
    registration = read_unclaimed_in_base_registration(repo)
    registered_count = registration.get("registered_count", "")
    expires_on = registration.get("expires_on", "")
    if not registered_count.isdigit():
        violations.append(
            f"UNCLAIMED_IN_BASE {len(population)}: {UNCLAIMED_IN_BASE_REGISTRATION} "
            "is missing or carries no integer registered_count; the census must be "
            "countable, so an absent ledger fails closed"
        )
    elif len(population) > int(registered_count):
        violations.append(
            f"UNCLAIMED_IN_BASE {len(population)} exceeds the registered "
            f"{registered_count} by {len(population) - int(registered_count)}: an "
            "unclaimed id entered the tree; claim it, or register the growth in "
            f"{UNCLAIMED_IN_BASE_REGISTRATION}"
        )
    elif not re.fullmatch(r"\d{4}-\d\d-\d\d", expires_on) or date.today() >= date.fromisoformat(
        expires_on
    ):
        violations.append(
            f"UNCLAIMED_IN_BASE {len(population)}: the registration's expires_on "
            f"{expires_on!r} is not a live date; {len(population)} id(s) are still "
            "unclaimed, so the registration must be resolved or renewed"
        )
    elif len(population) < int(registered_count):
        print(
            f"NOTE: UNCLAIMED_IN_BASE {len(population)} is below the registered "
            f"{registered_count}; shrink {UNCLAIMED_IN_BASE_REGISTRATION}"
        )

    # A claim this change touches must correspond to a manifest the change
    # introduces; a claim whose manifest is absent (or deleted) is a mismatch.
    for work_item_id in sorted((touched | index_added) & set(claims) - set(head_ids)):
        violations.append(
            f"CLAIM_TREE_MISMATCH {work_item_id} "
            f"ref={CLAIM_REF_PREFIX}{work_item_id} commit={claims[work_item_id]}: a "
            "claim exists but the candidate tree has no manifest for it"
        )

    if verify_all:
        for work_item_id, paths in sorted(head_ids.items()):
            ref_sha = claims.get(work_item_id)
            if ref_sha is None:
                violations.append(
                    f"UNCLAIMED_ID {work_item_id} ({paths[0]}): no "
                    f"{CLAIM_REF_PREFIX}{work_item_id}"
                )
                continue
            record, reason = read_record(ref_sha, work_item_id)
            if record is None:
                message, is_quarantined = unreadable_claim(
                    work_item_id, ref_sha, reason
                )
                quarantined += is_quarantined
                violations.append(message)
                continue
            problems = validate_record(
                record, work_item_id=work_item_id, ref_sha=ref_sha, pull_request=None
            )
            if problems:
                violations.append(
                    f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                    f"commit={ref_sha}: {'; '.join(problems)}"
                )
        for work_item_id in sorted(set(claims) - set(head_ids)):
            record, reason = read_record(claims[work_item_id], work_item_id)
            if record is None:
                message, is_quarantined = unreadable_claim(
                    work_item_id, claims[work_item_id], reason
                )
                quarantined += is_quarantined
                violations.append(message)

    summary = (
        f"base={base} head={head} claim_refs={len(claims)} "
        f"checked={checked} historical={historical} quarantined={quarantined} "
        f"unclaimed_in_base={len(population)} "
        f"violations={len(violations)} "
        f"mode={'verify-all' if verify_all else 'changed'}"
    )
    if violations:
        for violation in violations:
            print(f"VIOLATION: {violation}")
        print(f"WORK ITEM ID CLAIM: VIOLATION ({summary})")
        return 1
    if historical:
        print(f"NOTE: HISTORICAL_CLAIM {historical} merged claim(s) accepted as evidence")
    if checked == 0 and historical == 0:
        # Nothing was verified. "PASS (checked=0)" reads as a green gate while
        # having examined nothing, so the empty run gets its own verdict. The
        # exit code stays 0: this is an absence of subject matter, not a failure.
        print(f"WORK ITEM ID CLAIM: NOT_APPLICABLE (checked=0) ({summary})")
        return 0
    print(f"WORK ITEM ID CLAIM: PASS ({summary})")
    return 0


def check(**kwargs) -> int:
    try:
        return _check(**kwargs)
    except Incomplete as exc:
        print(f"WORK ITEM ID CLAIM: INCOMPLETE ({exc})")
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", default="origin/main")
    parser.add_argument("--head-ref", default="HEAD")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--pull-request", type=int, default=None)
    parser.add_argument("--repository", default=None)
    parser.add_argument("--verify-all", action="store_true")
    parser.add_argument("--repo", default=None, help="repository to inspect")
    args = parser.parse_args(argv)

    if args.pull_request is not None and not args.repository:
        print(
            "WORK ITEM ID CLAIM: INCOMPLETE (--pull-request requires --repository)"
        )
        return 2
    try:
        return check(
            base_ref=args.base_ref,
            head_ref=args.head_ref,
            remote=args.remote,
            pull_request=args.pull_request,
            verify_all=args.verify_all,
            repo=args.repo,
            repository=args.repository,
        )
    except Incomplete as exc:
        print(f"WORK ITEM ID CLAIM: INCOMPLETE ({exc})")
        return 2


if __name__ == "__main__":
    sys.exit(main())
