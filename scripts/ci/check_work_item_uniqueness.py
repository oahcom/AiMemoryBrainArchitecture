#!/usr/bin/env python3
"""Merge-time uniqueness gate for AID work-item registry records.

Migration contract (DUAL-AUTHORITY final ruling, conv 6b0cfe9b): during the
migration, ``work-item-claims`` (B) is still the blocking claim ledger the
current required gate reads, while ``aid-claims/<AID>`` (A) is the sole
allocation authority and the reservation/provenance evidence in the target
architecture. The gate's current read behaviour is not an architectural
endorsement of B as an allocator.

Target state: every new AID is reserved through A's create-only POST and then
projected into B by the controlled writer; if A succeeds and the B projection
fails, A is kept, the work item is not READY, and the projection is retried
idempotently. Historical B-only and D-only records stay permanently reserved as
``HISTORICAL_RESERVED``; no A ref may be fabricated for them and their original
reservation evidence may never be rewritten.

A duplicate declaration is one work-item id declared by two different
registry record paths inside the *same* tree. Modifying or deleting a record
that the target branch already owns is not a duplicate declaration: the
target branch still owns that record, and no second path declares the id.

Both trees are read independently and completely:

  * ``--head`` is the candidate tree (the pull request head, the merge-group
    head, or ``github.event.after``).
  * ``--base`` is the latest target-branch tree. CI refreshes ``origin/main``
    immediately before calling this and passes the refreshed SHA; the event's
    ``pull_request.base.sha`` is not used, because a stale target is exactly
    the failure this gate exists to catch.

Occupancy is decided by scanning the target tree, never by a merge base: a
merge base says what the candidate branch introduced, not what the target
branch currently owns.

Rules:

  1. Records are enumerated by canonical manifest path (``ROOT/<AID|FIX>/manifest.yaml``)
     and identified by their content: top-level ``work_item_id``, legacy
     ``aid``, or nested ``work_item.proposed_id``. An unreadable or unparseable
     blob is INCOMPLETE. A record that parses but declares no usable id, or
     declares one its own directory does not match, is a VIOLATION
     (``WORK_ITEM_ID_MISSING`` / ``WORK_ITEM_PATH_ID_MISMATCH``).
  2. A candidate merge tree is rejected when it contains multiple record paths
     declaring the same work-item id. Otherwise VIOLATION.
  3. A newly introduced id is rejected unless the allocation authority holds it
     *and* the ledger projects it: ``A`` (refs/heads/aid-claims/*) is the only
     source that can allocate, ``B`` (the work-item-claims ledger) is a
     read-only projection, and ``D`` (the base tree) is permanent history.
     ``A`` alone is ``WORK_ITEM_PROJECTION_INCOMPLETE``; ``B`` or ``D`` alone is
     ``WORK_ITEM_ID_ALREADY_RESERVED``; none of them is
     ``WORK_ITEM_ID_UNALLOCATED``. A ledger row can never authorise a new id.
  4. An id present in both trees is shared, not duplicated: the candidate may
     modify or delete its record as long as it does not add a second path.

Every status (``CLAIMED``, ``MERGED``, ``ABANDONED``, ``EXPIRED``) is a permanent
reservation: a terminal state explains the lifecycle, it never releases the id.

Authoritative ledger mode (``--registry-ref``): the ledger is read from that
ref instead of the base tree, and a newly introduced id must also carry a
blocking claim. When the pull request identity is supplied, that claim must
belong to the candidate's own pull request; ``MERGED`` is never exempted, and
a claim that was released (``ABANDONED``/``EXPIRED``) is reported separately
from an id that was never registered. Without the flag the base-tree rule
above is unchanged.

Append-only PR binding (``refs/heads/aid-claim-bindings/<AID>``): a claim whose
record carries ``pull_request_number: null`` was created before its pull request
existed, and the claim record is never rewritten. Its pull-request
authorisation is a second, immutable record written once by
``scripts/ci/claim_pr_binding.py``: one ref per claim, holding a commit whose
single parent is the claim ref object SHA. A binding is consulted only after the
existing claim record has been read, and it authorises only when it is complete
and valid — same claim ref and ``claim_record_sha``, same parent, same
repository, same pull request number, a ``source_branch`` and ``issue_number``
that match the claim, an RFC 3339 ``bound_at``, and an unexpired claim. A
binding that fails any of these prints ``CLAIM_BINDING_INVALID`` and still
refuses with ``AID_ALREADY_CLAIMED``; it is never a PASS. With no binding the
verdict and the output are byte-for-byte the pre-binding ones.

Exit codes: 0 PASS; 1 VIOLATION; 2 INCOMPLETE.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys

ROOT = "14-ai-development/work-items"
DEFAULT_REGISTRY = ROOT + "/registry/work-item-claims.yaml"
AID_ID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
FIX_ID_RE = re.compile(r"FIX-[0-9]{4}-[A-Z0-9]+(?:-[A-Z0-9]+)*\Z")
RECORD_RE = re.compile(
    rf"^{ROOT}/(?P<dir>AID-[0-9]{{4}}-[0-9]{{3}}|FIX-[0-9]{{4}}-[A-Z0-9-]+)/manifest\.ya?ml\Z"
)
# Every status is a permanent reservation. A released or abandoned id is a
# tombstone, not a free number: the four states only explain the lifecycle of
# the reservation, they never return the id to the pool (DUAL-AUTHORITY Q1/Q5).
KNOWN_STATUSES = frozenset({"CLAIMED", "MERGED", "ABANDONED", "EXPIRED"})
PERMANENT_STATUSES = KNOWN_STATUSES
BLOCKING_STATUSES = PERMANENT_STATUSES
RELEASED_STATUSES = frozenset()
TIMEOUT = 60
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
CLAIM_RECORD_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
# Append-only pull-request authorisation: one ref per claim, created once.
BINDING_REF_PREFIX = "refs/heads/aid-claim-bindings/"
BINDING_RECORD_TEMPLATE = "scripts/ci/aid-claim-bindings/{work_item_id}.yaml"
CLAIM_GATE_PREFIX = "refs/aid-claims-gate/*"
BINDING_GATE_PREFIX = "refs/aid-claim-bindings-gate/*"
BINDING_SCHEMA_VERSION = 1
BINDING_KIND = "pr_binding"
RFC3339_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")


def valid_work_item_id(value: object) -> bool:
    return isinstance(value, str) and bool(
        AID_ID_RE.match(value) or FIX_ID_RE.match(value)
    )


class Incomplete(RuntimeError):
    """The gate cannot reach a verdict; never a PASS."""


class SourceUnavailable(Incomplete):
    """An authoritative source could not be enumerated or read at all.

    This is a stronger failure than a malformed document: no verdict is
    possible, and the caller must exit 3 rather than 2 (DUAL-AUTHORITY Q4).
    """


def run_git(
    *args: str, input_bytes: bytes | None = None
) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", *args],
            input=input_bytes,
            capture_output=True,
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Incomplete(
            f"git {' '.join(args)}: {type(exc).__name__}: {exc}"
        ) from exc


def git(*args: str) -> str:
    result = run_git(*args)
    if result.returncode:
        raise Incomplete(
            f"git {' '.join(args)} exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    return result.stdout.decode("utf-8", "strict")


def resolve_commit(ref: str, label: str) -> str:
    if not ref:
        raise Incomplete(f"{label} ref is empty")
    return git("rev-parse", "--verify", f"{ref}^{{commit}}").strip()


def registry_paths(tree: str) -> list[str]:
    """Every canonical work-item manifest path under ROOT.

    A record is a manifest at ``ROOT/<AID-or-FIX-id>/manifest.yaml``. The path
    is how records are *found*; the id is how they are *identified*, and that
    is always read from the content (see ``record_id``). Discovering records by
    looking for a ``work_item_id:`` line would silently drop every manifest
    that carries its identity in a supported legacy shape.
    """
    result = run_git(
        "ls-tree", "-r", "-z", "--name-only", "--full-tree", tree, "--", ROOT
    )
    if result.returncode:
        raise Incomplete(
            f"cannot list {ROOT} on {tree}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    paths = []
    for entry in result.stdout.split(b"\0"):
        if not entry:
            continue
        path = entry.decode("utf-8", "strict")
        if RECORD_RE.match(path):
            paths.append(path)
    return sorted(paths)


def record_identity(data: dict) -> tuple[str | None, str | None]:
    """Read the declared work-item id from authoritative manifest shapes.

    Supported shapes:
      * top-level ``work_item_id``;
      * top-level ``aid``;
      * nested ``work_item.proposed_id``, but only when identifier_status
        is exactly coordinator_verified_unique_see_identifier_evidence
        and record_type is absent or exactly STAGE_0_WORK_ITEM_REGISTRATION.

    All populated, authorized declarations must be valid and agree.
    An unapproved nested proposed_id is never silently adopted.
    """
    candidates: list[tuple[str, object]] = []

    for field in ("work_item_id", "aid"):
        value = data.get(field)
        if value is not None:
            candidates.append((field, value))

    nested = data.get("work_item")
    if isinstance(nested, dict):
        proposed_id = nested.get("proposed_id")

        if proposed_id is not None:
            expected_status = (
                "coordinator_verified_unique_see_identifier_evidence"
            )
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
                reasons = []

                if not record_type_ok:
                    reasons.append(
                        "record_type must be "
                        f"{expected_record_type!r} when present "
                        f"(got {data.get('record_type')!r})"
                    )

                if "identifier_status" not in nested:
                    reasons.append(
                        "work_item.identifier_status is missing"
                    )
                elif not identifier_status_ok:
                    reasons.append(
                        "work_item.identifier_status must equal "
                        f"{expected_status!r} "
                        f"(got {nested.get('identifier_status')!r})"
                    )

                return None, (
                    "work_item.proposed_id is not an authorized identity: "
                    + "; ".join(reasons)
                )

    if not candidates:
        return None, (
            "no supported work-item identity field "
            "(work_item_id, aid, or work_item.proposed_id)"
        )

    for field, value in candidates:
        if not valid_work_item_id(value):
            return None, (
                f"{field} is not a valid work-item id: {value!r}"
            )

    distinct_ids = {value for _, value in candidates}

    if len(distinct_ids) != 1:
        declarations = ", ".join(
            f"{field}={value!r}" for field, value in candidates
        )
        return None, (
            "conflicting work-item identity declarations: "
            f"{declarations}"
        )

    return next(iter(distinct_ids)), None

def read_blobs(tree: str, paths: list[str]) -> dict[str, bytes]:
    """Read every blob in one ``git cat-file --batch`` call."""
    if not paths:
        return {}
    payload = "".join(f"{tree}:{path}\n" for path in paths).encode("utf-8")
    result = run_git("cat-file", "--batch", input_bytes=payload)
    if result.returncode:
        raise Incomplete(
            f"git cat-file --batch exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    data = result.stdout
    blobs: dict[str, bytes] = {}
    position = 0
    for path in paths:
        newline = data.find(b"\n", position)
        if newline < 0:
            raise Incomplete(f"truncated cat-file output for {path}")
        header = data[position:newline].split()
        position = newline + 1
        if len(header) != 3 or header[1] != b"blob":
            raise Incomplete(f"cannot read {path} on {tree}")
        size = int(header[2])
        blobs[path] = data[position:position + size]
        position += size + 1
    return blobs


def build_id_map(
    tree: str,
) -> tuple[dict[str, set[str]], list[tuple[str, str, str]]]:
    """Map each declared work-item id to the manifest paths declaring it.

    The id is read from the manifest content. The directory name is only used
    to check that the record's own location agrees with the id it declares; it
    can neither supply a missing id nor hide a duplicate.

    Returns ``(id_map, problems)`` where each problem is
    ``(path, code, detail)``. Unreadable or unparseable blobs raise
    ``Incomplete``; a record that was read but declares no usable identity, or
    declares one that disagrees with its own directory, is a problem the caller
    reports as a violation.
    """
    paths = registry_paths(tree)
    blobs = read_blobs(tree, paths)
    result: dict[str, set[str]] = {}
    problems: list[tuple[str, str, str]] = []
    for path in paths:
        try:
            data = load_yaml(blobs[path])
        except Exception as exc:  # noqa: BLE001 - any parse failure is INCOMPLETE
            raise Incomplete(
                f"{path} on {tree} is unreadable: {type(exc).__name__}: {exc}"
            ) from exc
        if not isinstance(data, dict):
            raise Incomplete(f"{path} on {tree} is not a mapping")
        work_item_id, reason = record_identity(data)
        if work_item_id is None:
            problems.append((path, "WORK_ITEM_ID_MISSING", reason or "unknown"))
            continue
        result.setdefault(work_item_id, set()).add(path)
        match = RECORD_RE.match(path)
        if match is not None and match.group("dir") != work_item_id:
            problems.append(
                (
                    path,
                    "WORK_ITEM_PATH_ID_MISMATCH",
                    f"declares {work_item_id} under directory {match.group('dir')}",
                )
            )
    return result, problems


def load_yaml(blob: bytes) -> object:
    import yaml

    return yaml.safe_load(blob.decode("utf-8"))


def blob_at(commit: str, path: str) -> str | None:
    result = run_git("cat-file", "-e", f"{commit}:{path}")
    if result.returncode == 0:
        return git("show", f"{commit}:{path}")
    # The commit itself must be readable; a missing path is a normal absence.
    git("cat-file", "-e", f"{commit}^{{commit}}")
    return None


def load_claims(base: str, head: str, registry: str) -> tuple[list[dict], str]:
    """Read the claim ledger from the target tree.

    The target tree is the only authoritative source. A candidate may not
    supply the ledger that decides its own occupancy: if the ledger is absent
    from the target tree and present in the candidate, the gate is INCOMPLETE
    and the ledger must be introduced by an explicitly authorized bootstrap
    before it can block anything. When neither tree has it, the ledger is
    empty. An unreadable or malformed ledger is INCOMPLETE.
    """
    text = blob_at(base, registry)
    source = f"base {base}"
    if text is None:
        if blob_at(head, registry) is not None:
            raise Incomplete(
                f"registry {registry} is absent from the target tree {base} "
                "but present in the candidate; a candidate-supplied ledger is "
                "not authoritative and bootstrap requires explicit authorization"
            )
        return [], "absent (no ledger in either tree)"
    try:
        data = load_yaml(text.encode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - any parse failure is INCOMPLETE
        raise Incomplete(
            f"registry {registry} unreadable: {type(exc).__name__}: {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise Incomplete(f"registry {registry} is not a mapping")
    if data.get("schema_version") != 1:
        raise Incomplete(f"registry {registry} does not declare schema_version: 1")
    claims = data.get("claims")
    if not isinstance(claims, list):
        raise Incomplete(f"registry {registry} does not declare a claims list")
    parsed: list[dict] = []
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise Incomplete(f"registry {registry} claims[{index}] is not a mapping")
        work_item_id = claim.get("work_item_id")
        status = claim.get("status")
        if not valid_work_item_id(work_item_id):
            raise Incomplete(
                f"registry {registry} claims[{index}] has no valid work_item_id"
            )
        if status not in KNOWN_STATUSES:
            raise Incomplete(
                f"registry {registry} claims[{index}] has unknown status {status!r}"
            )
        parsed.append(claim)
    return parsed, source


def load_authoritative_registry(
    ref: str, registry: str
) -> tuple[list[dict], str]:
    """Read the claim ledger from its dedicated ref.

    The ref is the single authoritative source: a candidate pull request cannot
    supply or edit it. A missing or unreadable ref, a missing file, an
    unsupported schema, or a claim that is missing required fields is
    ``Incomplete`` — never a PASS. Two current claims for one id are a data
    corruption the loader reports as a violation, not as a priority contest.
    """
    probe = run_git("rev-parse", "--verify", f"{ref}^{{commit}}")
    if probe.returncode:
        raise Incomplete(
            f"authoritative ledger ref {ref} cannot be resolved: "
            f"{probe.stderr.decode('utf-8', 'replace').strip()}"
        )
    commit = probe.stdout.decode("utf-8", "strict").strip()
    text = blob_at(commit, registry)
    if text is None:
        raise Incomplete(f"registry {registry} is absent from {ref} ({commit})")
    try:
        data = load_yaml(text.encode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - any parse failure is INCOMPLETE
        raise Incomplete(
            f"registry {registry} on {ref} is unreadable: {type(exc).__name__}: {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise Incomplete(f"registry {registry} on {ref} is not a mapping")
    schema_version = data.get("schema_version")
    if schema_version not in (1, 2):
        raise Incomplete(
            f"registry {registry} on {ref} declares unsupported "
            f"schema_version {schema_version!r}"
        )
    claims = data.get("claims")
    if not isinstance(claims, list):
        raise Incomplete(f"registry {registry} on {ref} declares no claims list")

    parsed: list[dict] = []
    seen: dict[str, int] = {}
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise Incomplete(f"registry claims[{index}] on {ref} is not a mapping")
        work_item_id = claim.get("work_item_id")
        status = claim.get("status")
        if not valid_work_item_id(work_item_id):
            raise Incomplete(
                f"registry claims[{index}] on {ref} has no valid work_item_id"
            )
        if status not in KNOWN_STATUSES:
            raise Incomplete(
                f"registry claims[{index}] on {ref} has unknown status {status!r}"
            )
        if schema_version == 2:
            missing = [
                key
                for key in ("repository", "owner_work_item", "claimed_at", "updated_at")
                if not claim.get(key)
            ]
            if status in BLOCKING_STATUSES and not claim.get("repository"):
                missing.append("repository")
            if missing:
                raise Incomplete(
                    f"registry claim {work_item_id} on {ref} is missing "
                    f"{', '.join(sorted(set(missing)))}"
                )
        seen[work_item_id] = seen.get(work_item_id, 0) + 1
        parsed.append(claim)
    duplicates = sorted(key for key, count in seen.items() if count > 1)
    if duplicates:
        raise DuplicateClaims(
            "registry holds more than one current claim for "
            + ", ".join(duplicates)
        )
    return parsed, f"{ref} ({commit})"


class DuplicateClaims(Incomplete):
    """Two current claims for one id: a violation, not an unreadable input."""


def list_aid_claim_refs(remote: str, prefix: str = CLAIM_REF_PREFIX) -> dict[str, str]:
    """Map AID -> claim ref object SHA. An incomplete listing is exit 3.

    The listing is the only complete census of the allocation authority; a
    failed ``ls-remote`` must never be read as "no claim exists".
    """
    result = run_git("ls-remote", "--heads", remote, f"{prefix}*")
    if result.returncode:
        raise SourceUnavailable(
            f"A_REF_ENUMERATION_FAILED: cannot list {prefix}* on {remote}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    claims: dict[str, str] = {}
    for line in result.stdout.decode("utf-8", "strict").splitlines():
        sha, _, ref = line.partition("\t")
        if not ref.startswith(prefix):
            continue
        work_item_id = ref[len(prefix):]
        if not AID_ID_RE.match(work_item_id):
            raise Incomplete(f"claim ref {ref} does not carry an AID suffix")
        claims[work_item_id] = sha.strip()
    return claims


def fetch_aid_claim_refs(
    remote: str,
    claims: dict[str, str],
    prefix: str = CLAIM_REF_PREFIX,
    gate_prefix: str = CLAIM_GATE_PREFIX,
) -> None:
    if not claims:
        return
    result = run_git(
        "fetch", "--no-tags", "--quiet", remote, f"+{prefix}*:{gate_prefix}"
    )
    if result.returncode:
        raise SourceUnavailable(
            "A_REF_ENUMERATION_INCOMPLETE: cannot fetch claim refs from "
            f"{remote}: {result.stderr.decode('utf-8', 'replace').strip()}"
        )


def read_aid_claim_records(
    claims: dict[str, str], prefix: str = CLAIM_REF_PREFIX
) -> tuple[dict[str, dict], list[str]]:
    """Read every A record. Missing or malformed records are violations."""
    records: dict[str, dict] = {}
    problems: list[str] = []
    for work_item_id in sorted(claims):
        path = CLAIM_RECORD_TEMPLATE.format(work_item_id=work_item_id)
        result = run_git("show", f"{claims[work_item_id]}:{path}")
        if result.returncode:
            problems.append(
                f"CLAIM_INVALID {work_item_id} ref={prefix}{work_item_id} "
                f"commit={claims[work_item_id]}: claim ref carries no readable {path}"
            )
            continue
        try:
            data = load_yaml(result.stdout)
        except Exception as exc:  # noqa: BLE001 - a bad record is a violation
            problems.append(
                f"CLAIM_INVALID {work_item_id} ref={prefix}{work_item_id} "
                f"commit={claims[work_item_id]}: {path} is not valid YAML: {exc}"
            )
            continue
        if not isinstance(data, dict):
            problems.append(
                f"CLAIM_INVALID {work_item_id} ref={prefix}{work_item_id} "
                f"commit={claims[work_item_id]}: {path} is not a mapping"
            )
            continue
        if data.get("work_item_id") != work_item_id:
            problems.append(
                f"CLAIM_INVALID {work_item_id} ref={prefix}{work_item_id} "
                f"commit={claims[work_item_id]}: record declares "
                f"{data.get('work_item_id')!r}"
            )
            continue
        if data.get("status") not in KNOWN_STATUSES:
            problems.append(
                f"CLAIM_INVALID {work_item_id} ref={prefix}{work_item_id} "
                f"commit={claims[work_item_id]}: unknown status "
                f"{data.get('status')!r}"
            )
            continue
        records[work_item_id] = data
    return records, problems


def a_claim_authorises(
    record: dict, pull_request: int | None, binding: bool = False
) -> bool:
    """Only a live CLAIMED record bound to this exact pull request authorises.

    A record without a pull request binding never defaults to the current pull
    request; terminal tombstones never authorise anything.

    ``binding`` is not a fact the caller may assert: it is the verdict of
    :func:`binding_authorises` for the append-only binding ref of this claim.
    When it is False the decision is byte-for-byte the pre-binding rule.
    """
    if record.get("status") != "CLAIMED":
        return False
    if pull_request is None:
        # A push event is post-merge: ownership was decided before the merge.
        return True
    claim = record.get("claim")
    if isinstance(claim, dict) and claim.get("pull_request_number") == pull_request:
        return True
    return binding


def binding_authorises(
    work_item_id: str,
    binding_sha: str | None,
    *,
    claim_ref: str,
    claim_record_sha: str,
    claim_record: dict,
    pull_request: int | None,
    repository: str | None,
    now: dt.datetime | None = None,
) -> tuple[bool, list[str]]:
    """Decide whether one binding ref is a complete, valid authorisation.

    Returns ``(authorised, problems)``. No binding ref is ``(False, [])``: the
    absence of a binding is not a defect, it is the pre-binding state. A binding
    that exists but is incomplete, unreadable, mis-addressed, mis-parented,
    stale or addressed to another pull request is ``(False, [problems])`` and
    never authorises anything.
    """
    if binding_sha is None:
        return False, []

    if pull_request is None:
        # A push is post-merge; the binding adds nothing there and cannot be
        # checked against a pull request identity the event does not carry.
        return False, []

    path = BINDING_RECORD_TEMPLATE.format(work_item_id=work_item_id)
    label = f"ref={BINDING_REF_PREFIX}{work_item_id} commit={binding_sha}"
    result = run_git("show", f"{binding_sha}:{path}")
    if result.returncode:
        return False, [
            f"CLAIM_BINDING_INVALID {work_item_id} {label}: no readable {path}"
        ]
    try:
        binding = load_yaml(result.stdout)
    except Exception as exc:  # noqa: BLE001 - an unreadable binding is a violation
        return False, [
            f"CLAIM_BINDING_INVALID {work_item_id} {label}: {path} is not valid "
            f"YAML: {exc}"
        ]
    if not isinstance(binding, dict):
        return False, [
            f"CLAIM_BINDING_INVALID {work_item_id} {label}: {path} is not a mapping"
        ]

    problems: list[str] = []
    claim = claim_record.get("claim")
    claim = claim if isinstance(claim, dict) else {}

    def require(name: str, expected: object) -> None:
        actual = binding.get(name)
        if actual != expected:
            problems.append(f"{name} is {actual!r}, expected {expected!r}")

    require("schema_version", BINDING_SCHEMA_VERSION)
    require("kind", BINDING_KIND)
    require("work_item_id", work_item_id)
    require("claim_ref", claim_ref)
    require("claim_record_sha", claim_record_sha)
    require("source_branch", claim.get("source_branch"))
    require("issue_number", claim.get("issue_number"))
    bound_pr = binding.get("pull_request_number")
    if not isinstance(bound_pr, int) or bound_pr <= 0:
        problems.append(f"pull_request_number is {bound_pr!r}, expected a PR number")
    elif bound_pr != pull_request:
        problems.append(
            f"pull_request_number is {bound_pr}, this change is {pull_request}"
        )
    bound_repository = binding.get("repository")
    if not isinstance(bound_repository, str) or not bound_repository:
        problems.append("repository is missing")
    elif repository is None or bound_repository.casefold() != repository.casefold():
        problems.append(
            f"repository is {bound_repository!r}, this change is {repository!r}"
        )
    actor = binding.get("actor")
    if not isinstance(actor, str) or not actor.strip():
        problems.append("actor is missing")
    bound_at = binding.get("bound_at")
    if not isinstance(bound_at, str) or not RFC3339_RE.match(bound_at):
        problems.append(f"bound_at {bound_at!r} is not UTC RFC 3339")

    # The binding commit must hang off the exact claim commit it cites: a
    # hand-built ref with a matching file but a different parent is not the
    # writer's output.
    parents = run_git("rev-list", "--parents", "-n", "1", binding_sha)
    if parents.returncode:
        problems.append(f"cannot read the parents of {binding_sha}")
    else:
        fields = parents.stdout.decode("utf-8", "replace").split()
        if len(fields) != 2 or fields[1] != claim_record_sha:
            problems.append(
                "binding commit parents are "
                f"{fields[1:]!r}, expected exactly [{claim_record_sha!r}]"
            )

    expires_at = claim.get("expires_at")
    moment = now or dt.datetime.now(dt.timezone.utc)
    if not isinstance(expires_at, str) or not RFC3339_RE.match(expires_at):
        problems.append(f"claim expires_at {expires_at!r} is not UTC RFC 3339")
    else:
        try:
            expiry = dt.datetime.strptime(
                expires_at, "%Y-%m-%dT%H:%M:%SZ"
            ).replace(tzinfo=dt.timezone.utc)
        except ValueError:
            problems.append(f"claim expires_at {expires_at!r} is not a usable time")
        else:
            if expiry <= moment:
                problems.append(f"the claim expired at {expires_at}")

    if problems:
        return False, [
            f"CLAIM_BINDING_INVALID {work_item_id} {label}: " + "; ".join(problems)
        ]
    return True, []


def projects_claim(
    row: dict, a_claims: dict[str, str], prefix: str = CLAIM_REF_PREFIX
) -> bool:
    """True when this ledger row projects exactly the A ref it names."""
    reservation = row.get("reservation")
    reservation = reservation if isinstance(reservation, dict) else {}
    work_item_id = row.get("work_item_id")
    return (
        reservation.get("ref") == f"{prefix}{work_item_id}"
        and reservation.get("ref_commit_sha") == a_claims.get(work_item_id)
    )


def is_own_claim(claim: dict, pull_request: int | None, repository: str | None) -> bool:
    """Only a CLAIMED record owned by this exact pull request is exempt.

    ``MERGED`` is permanent ownership and is never exempted; a released claim
    cannot be revived by the identity that released it; and a missing identity
    never defaults to ownership.
    """
    return (
        claim.get("status") == "CLAIMED"
        and pull_request is not None
        and repository is not None
        and claim.get("pull_request") == pull_request
        and claim.get("repository") == repository
    )


def check(
    base_ref: str,
    head_ref: str,
    registry: str = DEFAULT_REGISTRY,
    pull_request: int | None = None,
    repository: str | None = None,
    registry_ref: str | None = None,
    remote: str | None = None,
    aid_claims_prefix: str = CLAIM_REF_PREFIX,
    aid_bindings_prefix: str = BINDING_REF_PREFIX,
) -> int:
    try:
        if pull_request is not None and not repository:
            raise Incomplete(
                "--pull-request requires --repository: a pull request number "
                "alone cannot identify the claiming repository"
            )

        base = resolve_commit(base_ref, "base")
        head = resolve_commit(head_ref, "candidate")

        git("cat-file", "-e", f"{base}^{{commit}}")
        git("cat-file", "-e", f"{head}^{{commit}}")

        base_map, base_problems = build_id_map(base)
        head_map, head_problems = build_id_map(head)
        a_claims: dict[str, str] = {}
        a_records: dict[str, dict] = {}
        a_problems: list[str] = []
        bindings: dict[str, str] = {}
        if registry_ref:
            claims, registry_source = load_authoritative_registry(
                registry_ref, registry
            )
            # The allocation authority must be read completely: the required
            # gate is A∪B∪D, and an unreadable A is never an empty A.
            if not remote:
                raise Incomplete(
                    "authoritative mode requires --remote: refs/heads/"
                    "aid-claims/* cannot be enumerated without a remote"
                )
            a_claims = list_aid_claim_refs(remote, aid_claims_prefix)
            fetch_aid_claim_refs(remote, a_claims, aid_claims_prefix)
            a_records, a_problems = read_aid_claim_records(
                a_claims, aid_claims_prefix
            )
            # The binding namespace is a second, independent census. A listing
            # failure is INCOMPLETE: "no binding" must never be assumed.
            bindings = list_aid_claim_refs(remote, aid_bindings_prefix)
            fetch_aid_claim_refs(
                remote, bindings, aid_bindings_prefix, BINDING_GATE_PREFIX
            )
        else:
            claims, registry_source = load_claims(base, head, registry)
    except DuplicateClaims as exc:
        print(f"VIOLATION: DUPLICATE_CURRENT_CLAIM {exc}")
        print("WORK-ITEM UNIQUENESS: VIOLATION (authoritative ledger)")
        return 1
    except SourceUnavailable as exc:
        print(f"ERROR: {exc}")
        print(f"WORK-ITEM UNIQUENESS: INCOMPLETE ({exc})")
        return 3
    except Incomplete as exc:
        print(f"WORK-ITEM UNIQUENESS: INCOMPLETE ({exc})")
        return 2

    # 1. Duplicate declarations inside the candidate tree.
    duplicates = {
        work_item_id: sorted(paths)
        for work_item_id, paths in head_map.items()
        if len(paths) > 1
    }

    # The append-only binding channel, evaluated once per binding ref. A binding
    # is either complete and valid for this pull request and repository, or it
    # authorises nothing; it never relaxes the rules below.
    binding_ok: dict[str, bool] = {}
    binding_problems: dict[str, list[str]] = {}
    for work_item_id in sorted(bindings):
        record = a_records.get(work_item_id)
        if record is None:
            continue  # already reported as CLAIM_INVALID; nothing to authorise
        ok, problems = binding_authorises(
            work_item_id,
            bindings[work_item_id],
            claim_ref=f"{aid_claims_prefix}{work_item_id}",
            claim_record_sha=a_claims[work_item_id],
            claim_record=record,
            pull_request=pull_request,
            repository=repository,
        )
        binding_ok[work_item_id] = ok
        if problems:
            binding_problems[work_item_id] = problems

    # 2. Ids the candidate introduces, and ids both trees declare.
    introduced = set(head_map) - set(base_map)
    shared = set(head_map) & set(base_map)

    summary = (
        f"base={base} head={head} candidate_ids={len(head_map)} "
        f"target_ids={len(base_map)} introduced={len(introduced)} "
        f"shared={len(shared)} "
        f"duplicate_declarations={len(duplicates)} "
        f"claim_refs={len(a_claims)} registry={registry_source}"
    )

    # Duplicate declarations and identity constraints are independent checks;
    # both are reported in one run, and neither classification depends on the
    # other.
    violations: list[str] = []
    for work_item_id, paths in sorted(duplicates.items()):
        violations.append(
            f"DUPLICATE_WORK_ITEM_ID {work_item_id} is declared by "
            f"{len(paths)} record paths in the candidate tree: "
            f"{', '.join(paths)}"
        )
    for tree, problems in ((base, base_problems), (head, head_problems)):
        for path, code, detail in problems:
            violations.append(f"{code} {path} on {tree}: {detail}")

    if violations:
        for violation in violations:
            print(f"VIOLATION: {violation}")
        print(f"WORK-ITEM UNIQUENESS: VIOLATION ({summary})")
        return 1

    # A shared id is a single record, not a competing claim: the duplicate
    # check above already rejected a second path, so every shared id now has
    # exactly one declaration in the candidate tree.
    for work_item_id in shared:
        assert len(head_map[work_item_id]) == 1

    blocked: dict[str, dict] = {}
    for claim in claims:
        if claim["status"] not in BLOCKING_STATUSES:
            continue
        if registry_ref and pull_request is None:
            # A push to main is post-merge: the authoritative claim already
            # decided ownership before the merge, and a push carries no pull
            # request identity to attribute ownership to. Re-evaluating
            # ownership here would let the merged pull request's own claim
            # block its own merge commit. The base-tree ledger mode is not
            # post-merge and is unchanged: an unidentified candidate can
            # never prove it owns a base-tree row.
            continue
        if is_own_claim(claim, pull_request, repository):
            continue
        # A complete, valid binding is the append-only authorisation for this
        # pull request. It exempts only the row that projects exactly the A
        # claim it cites: a historical reservation has no A ref to bind.
        if binding_ok.get(claim["work_item_id"]) and projects_claim(
            claim, a_claims, aid_claims_prefix
        ):
            continue
        blocked.setdefault(claim["work_item_id"], claim)

    violations: list[str] = []
    for work_item_id in sorted(introduced):
        claim = blocked.get(work_item_id)
        if claim is not None:
            violations.append(
                f"{work_item_id} is already {claim['status']} in the claim "
                f"ledger by pull request {claim.get('pull_request')} "
                f"({claim.get('repository')})"
            )

    if registry_ref:
        ledger_by_id = {claim["work_item_id"]: claim for claim in claims}
        historical: list[str] = []
        violations.extend(a_problems)
        for work_item_id in sorted(introduced):
            in_a = work_item_id in a_claims
            in_b = work_item_id in ledger_by_id
            in_d = work_item_id in base_map
            if in_d:
                violations.append(
                    f"WORK_ITEM_ID_ALREADY_RESERVED {work_item_id} is already "
                    f"present in the base tree at {base_map[work_item_id]}; a new "
                    "id can never reuse a number the tree already owns"
                )
            elif in_b and not in_a:
                violations.append(
                    f"WORK_ITEM_ID_ALREADY_RESERVED {work_item_id} is registered "
                    f"in {registry_source} but holds no "
                    f"{aid_claims_prefix}{work_item_id}; the ledger cannot "
                    "allocate a new id, and an existing row is a permanent "
                    "reservation"
                )
            elif in_a and not in_b:
                violations.append(
                    f"WORK_ITEM_PROJECTION_INCOMPLETE {work_item_id} holds "
                    f"{aid_claims_prefix}{work_item_id} but has no row in "
                    f"{registry_source}; the A claim was never projected into the "
                    "ledger, so the allocation is not READY"
                )
            elif in_a and in_b:
                row = ledger_by_id[work_item_id]
                reservation = row.get("reservation")
                reservation = reservation if isinstance(reservation, dict) else {}
                record = a_records.get(work_item_id)
                if record is None:
                    continue  # already reported by a_problems
                # A row is a projection only when it says it projects the A ref.
                # Historical rows point at the ledger itself; they are permanent
                # reservations, not projections, and their original evidence is
                # never rewritten (DUAL-AUTHORITY Q4/Q5).
                is_projection = (
                    reservation.get("ref") == f"{aid_claims_prefix}{work_item_id}"
                )
                if not is_projection:
                    owner = row.get("pull_request")
                    if pull_request is not None and owner != pull_request:
                        violations.append(
                            f"AID_ALREADY_CLAIMED {work_item_id} is held by a "
                            f"historical ledger row owned by pull request {owner}; "
                            "only the owning pull request may introduce the record"
                        )
                    else:
                        historical.append(work_item_id)
                elif (
                    reservation.get("ref_commit_sha") != a_claims[work_item_id]
                    or row.get("status") != record.get("status")
                ):
                    violations.append(
                        f"A_B_PROJECTION_MISMATCH {work_item_id}: ledger row "
                        f"(status={row.get('status')!r} "
                        f"ref={reservation.get('ref')!r} "
                        f"sha={reservation.get('ref_commit_sha')!r}) does not "
                        f"match A (status={record.get('status')!r} "
                        f"sha={a_claims[work_item_id]})"
                    )
                else:
                    bound, binding_problems = binding_authorises(
                        work_item_id,
                        bindings.get(work_item_id),
                        claim_ref=f"{aid_claims_prefix}{work_item_id}",
                        claim_record_sha=a_claims[work_item_id],
                        claim_record=record,
                        pull_request=pull_request,
                        repository=repository,
                    )
                    violations.extend(binding_problems)
                    if not a_claim_authorises(record, pull_request, bound):
                        owner = (record.get("claim") or {}).get("pull_request_number")
                        violations.append(
                            f"AID_ALREADY_CLAIMED {work_item_id} is claimed by "
                            f"{aid_claims_prefix}{work_item_id} (pull request "
                            f"{owner}); only the claiming pull request may introduce "
                            "the record"
                        )
            else:
                violations.append(
                    f"WORK_ITEM_ID_UNALLOCATED {work_item_id} is introduced by the "
                    "candidate with no A claim ref, no ledger row and no base-tree "
                    "record; allocate it through the claim writer first"
                )

    if registry_ref:
        summary += f" historical_reserved={len(historical)}"
        summary += f" bindings={len(bindings)}"
        for work_item_id in historical:
            print(
                f"NOTE: HISTORICAL_RESERVED {work_item_id} holds a ledger "
                "reservation but no A projection; it stays permanently reserved "
                "and its original evidence is not rewritten"
            )

    if violations:
        for violation in violations:
            print(f"VIOLATION: {violation}")
        print(f"WORK-ITEM UNIQUENESS: VIOLATION ({summary})")
        return 1

    print(f"WORK-ITEM UNIQUENESS: PASS ({summary})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="latest target-branch commit")
    parser.add_argument("--head", help="candidate commit")
    parser.add_argument(
        "--registry", default=DEFAULT_REGISTRY, help="claim ledger path"
    )
    parser.add_argument(
        "--registry-ref",
        default=None,
        help=(
            "authoritative ledger ref (for example origin/work-item-claims); "
            "when set, the ledger is read from this ref and a newly introduced "
            "id must carry a blocking claim"
        ),
    )
    parser.add_argument(
        "--remote",
        default=None,
        help=(
            "remote whose refs/heads/aid-claims/* are the allocation authority; "
            "required together with --registry-ref"
        ),
    )
    parser.add_argument(
        "--aid-claims-prefix",
        default=CLAIM_REF_PREFIX,
        help="claim ref prefix (tests point it at a fixture prefix)",
    )
    parser.add_argument(
        "--aid-bindings-prefix",
        default=BINDING_REF_PREFIX,
        help="append-only pull-request binding ref prefix",
    )
    parser.add_argument(
        "--pull-request",
        type=int,
        default=None,
        help="candidate pull request number; its own claim is not a conflict",
    )
    parser.add_argument(
        "--repository",
        default=None,
        help="owner/name; only used with --pull-request",
    )
    args = parser.parse_args(argv)

    if not args.base or not args.head:
        missing = [
            name
            for name, value in (
                ("--base", args.base),
                ("--head", args.head),
            )
            if not value
        ]
        print(
            "WORK-ITEM UNIQUENESS: INCOMPLETE "
            f"(missing required ref(s): {', '.join(missing)})"
        )
        return 2

    return check(
        args.base,
        args.head,
        args.registry,
        args.pull_request,
        args.repository,
        args.registry_ref,
        args.remote,
        args.aid_claims_prefix,
        args.aid_bindings_prefix,
    )


if __name__ == "__main__":
    sys.exit(main())
