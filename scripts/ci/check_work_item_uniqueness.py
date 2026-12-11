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

Exit codes: 0 PASS; 1 VIOLATION; 2 INCOMPLETE.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

_CI_DIR = Path(__file__).resolve().parent
if str(_CI_DIR) not in sys.path:
    sys.path.insert(0, str(_CI_DIR))

import work_item_claim_events as _claim_events

ROOT = "14-ai-development/work-items"
DEFAULT_REGISTRY = ROOT + "/registry/work-item-claims.yaml"
AID_ID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3,4}\Z")
FIX_ID_RE = re.compile(r"FIX-[0-9]{4}-[A-Z0-9]+(?:-[A-Z0-9]+)*\Z")
RECORD_RE = re.compile(
    rf"^{ROOT}/(?P<dir>AID-[0-9]{{4}}-[0-9]{{3,4}}|FIX-[0-9]{{4}}-[A-Z0-9-]+)/manifest\.ya?ml\Z"
)
# Every status is a permanent reservation. A released or abandoned id is a
# tombstone, not a free number: the lifecycle states never return an id to the
# pool (DUAL-AUTHORITY Q1/Q5). QUARANTINED is permanently reserved but never
# establishes authorization.
QUARANTINED = "QUARANTINED"
KNOWN_STATUSES = frozenset({
    "CLAIMED",
    "MERGED",
    "ABANDONED",
    "EXPIRED",
    QUARANTINED,
})
PERMANENT_STATUSES = KNOWN_STATUSES
BLOCKING_STATUSES = PERMANENT_STATUSES
RELEASED_STATUSES = frozenset()
TIMEOUT = 60
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
EVENT_REF_PREFIX = "refs/heads/aid-claim-events/"
EVENT_RECORD_TEMPLATE = (
    "scripts/ci/aid-claims/events/{work_item_id}/{event_id}.yaml"
)
EVENT_ID_RE = re.compile(r"[0-9A-Za-z-]+\Z")
CLAIM_RECORD_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
ATTESTATION_TEMPLATE = (
    "scripts/ci/aid-claims/attestations/{work_item_id}.yaml"
)
ORPHAN_BASELINE = "scripts/ci/baselines/aid-claim-orphan-refs.txt"
# Exact-SHA baseline exemption for immutable claim refs (ruleset 28372909)
# whose record carries legacy lowercase status: claimed.
LEGACY_LOWERCASE_CLAIMED_BASELINE: dict[str, str] = {
    "AID-2027-201": "bcdc260a9e1281533e4cf3f8ca861bf27d926cb5",
    "AID-2027-902": "f7ba1fe9e0fd1045f45d9ef6a8c825ac0e299bda",
}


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


def changed_manifest_paths(
    base: str, head: str
) -> list[tuple[str, str | None, str | None]]:
    """Return canonical manifest paths touched between two commits.

    Each tuple is (action, old_path, new_path). A and M use one path;
    D has no new path; R and C carry both paths. The raw Git output is
    NUL-delimited so spaces and other pathname characters are preserved.
    An incomplete or malformed diff is never interpreted as no changes.
    """
    result = run_git(
        "diff", "--name-status", "-z", "--find-renames",
        base, head, "--", ROOT,
    )
    if result.returncode:
        raise Incomplete(
            "cannot enumerate changed work-item manifests: "
            f"git diff exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )

    try:
        fields = result.stdout.split(b"\0")
        if fields and fields[-1] == b"":
            fields.pop()
        changes: list[tuple[str, str | None, str | None]] = []
        index = 0

        while index < len(fields):
            status = fields[index].decode("ascii", "strict")
            index += 1
            if (
                not status
                or status[0] not in "AMDRC"
                or not status[1:].isdigit() and status[1:]
            ):
                raise ValueError(f"invalid Git change status {status!r}")

            action = status[0]
            count = 2 if action in ("R", "C") else 1
            if index + count > len(fields):
                raise ValueError(f"missing pathname for status {status!r}")

            paths = [
                fields[index + offset].decode("utf-8", "strict")
                for offset in range(count)
            ]
            index += count

            if action in ("A", "M", "D"):
                path = paths[0]
                if not RECORD_RE.match(path):
                    continue
                if action == "A":
                    changes.append((action, None, path))
                elif action == "D":
                    changes.append((action, path, None))
                else:
                    changes.append((action, path, path))
            else:
                old_path, new_path = paths
                if (
                    RECORD_RE.match(old_path)
                    or RECORD_RE.match(new_path)
                ):
                    changes.append((action, old_path, new_path))

        return changes
    except (UnicodeError, ValueError, IndexError) as exc:
        raise Incomplete(
            f"malformed Git name-status output for {base}..{head}: {exc}"
        ) from exc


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


def fetch_aid_claim_refs(remote: str, claims: dict[str, str], prefix: str = CLAIM_REF_PREFIX) -> None:
    if not claims:
        return
    result = run_git(
        "fetch", "--no-tags", "--quiet", remote, f"+{prefix}*:refs/aid-claims-gate/*"
    )
    if result.returncode:
        raise SourceUnavailable(
            "A_REF_ENUMERATION_INCOMPLETE: cannot fetch claim refs from "
            f"{remote}: {result.stderr.decode('utf-8', 'replace').strip()}"
        )


def validate_quarantine_attestation(
    data: object,
    work_item_id: str,
    parent_shas: list[str],
) -> str | None:
    """Return a validation error for an invalid QUARANTINED attestation."""
    if not isinstance(data, dict):
        return "attestation is not a mapping"

    if type(data.get("schema_version")) is not int:
        return "schema_version must be integer 1"
    if data.get("schema_version") != 1:
        return "unsupported quarantine schema_version"

    if data.get("work_item_id") != work_item_id:
        return "work_item_id does not match claim ref"
    if data.get("status") != QUARANTINED:
        return "status is not QUARANTINED"

    # Identity comparison is intentional: strings such as "false", 0 and None
    # must not be accepted as an explicit boolean denial of authorization.
    if data.get("authorization_established") is not False:
        return "authorization_established must be boolean false"

    approved_issue = data.get("approved_issue")
    if not isinstance(approved_issue, str) or re.fullmatch(
        r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#[1-9][0-9]*",
        approved_issue,
    ) is None:
        return "approved_issue must match owner/repo#N"

    attestation = data.get("attestation")
    if not isinstance(attestation, dict):
        return "attestation is not a mapping"

    original_tip_sha = attestation.get("original_tip_sha")
    if (
        not isinstance(original_tip_sha, str)
        or re.fullmatch(r"[0-9a-f]{40}", original_tip_sha) is None
    ):
        return "original_tip_sha must be a 40-character lowercase SHA"

    if len(parent_shas) != 1:
        return "quarantine commit must have exactly one parent"
    if original_tip_sha != parent_shas[0]:
        return "original_tip_sha does not equal quarantine commit parent"

    reason = attestation.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        return "attestation.reason must be a non-empty string"

    quarantined_at = attestation.get("quarantined_at")
    if (
        not isinstance(quarantined_at, str)
        or re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T"
            r"[0-9]{2}:[0-9]{2}:[0-9]{2}Z",
            quarantined_at,
        ) is None
    ):
        return "attestation.quarantined_at must be a UTC Z timestamp"

    return None


def load_orphan_baseline() -> dict[str, str]:
    """Claim refs pinned as never-carriers (exact tip sha), from the cwd.

    A claim ref is immutable and one that never carried records/ or
    attestations/ cannot be repaired without fabricating provenance, so the
    exemption is pinned to the exact tip. Absence of the file is not an
    exemption: every orphan ref then fails closed.
    """
    entries: dict[str, str] = {}
    path = Path(ORPHAN_BASELINE)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return entries
    except OSError as exc:
        raise Incomplete(f"cannot read orphan baseline {path}: {exc}") from exc

    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise Incomplete(
                f"orphan baseline line {number} must contain exactly AID and sha"
            )
        work_item_id, sha = parts
        entries[work_item_id] = sha

    return entries


def read_aid_claim_records(
    claims: dict[str, str], prefix: str = CLAIM_REF_PREFIX
) -> tuple[dict[str, dict], list[str]]:
    """Read every A record or quarantine attestation; reject ambiguity."""
    records: dict[str, dict] = {}
    problems: list[str] = []
    orphans = load_orphan_baseline()

    for work_item_id in sorted(claims):
        commit = claims[work_item_id]
        record_path = CLAIM_RECORD_TEMPLATE.format(
            work_item_id=work_item_id
        )
        attestation_path = ATTESTATION_TEMPLATE.format(
            work_item_id=work_item_id
        )

        def invalid(reason: str) -> None:
            problems.append(
                f"CLAIM_INVALID {work_item_id} ref={prefix}{work_item_id} "
                f"commit={commit}: {reason}"
            )

        # First establish that the referenced object is a readable commit.
        commit_check = run_git("cat-file", "-e", f"{commit}^{{commit}}")
        if commit_check.returncode:
            invalid("claim ref does not point to a readable commit")
            continue

        record_check = run_git(
            "cat-file", "-e", f"{commit}:{record_path}"
        )
        attestation_check = run_git(
            "cat-file", "-e", f"{commit}:{attestation_path}"
        )
        has_record = record_check.returncode == 0
        has_attestation = attestation_check.returncode == 0

        # Exactly one representation is permitted. In particular, a normal
        # record cannot shadow an attestation and vice versa. A ref that never
        # carried either is not a claim: it is exempt only when its exact tip
        # is registered in the orphan baseline.
        if has_record == has_attestation:
            if orphans.get(work_item_id) == commit:
                continue
            invalid(
                "exactly one of records/ or attestations/ must exist "
                f"(record={has_record}, attestation={has_attestation})"
            )
            continue

        if has_record:
            result = run_git("show", f"{commit}:{record_path}")
            if result.returncode:
                invalid(f"claim record is unreadable: {record_path}")
                continue
            try:
                data = load_yaml(result.stdout)
            except Exception as exc:  # noqa: BLE001 - malformed YAML is invalid
                invalid(f"{record_path} is not valid YAML: {exc}")
                continue

            if not isinstance(data, dict):
                invalid(f"{record_path} is not a mapping")
                continue
            if data.get("work_item_id") != work_item_id:
                invalid(
                    f"record declares {data.get('work_item_id')!r}"
                )
                continue
            if data.get("status") == QUARANTINED:
                invalid("QUARANTINED must use attestations/, not records/")
                continue
            if (
                data.get("status") == "claimed"
                and LEGACY_LOWERCASE_CLAIMED_BASELINE.get(work_item_id) == commit
            ):
                data["status"] = "CLAIMED"
            if data.get("status") not in KNOWN_STATUSES:
                invalid(f"unknown status {data.get('status')!r}")
                continue

            records[work_item_id] = data
            continue

        # The attestation path is only valid for QUARANTINED. A missing or
        # malformed commit-parent chain is a claim violation, not a skip.
        result = run_git("show", f"{commit}:{attestation_path}")
        if result.returncode:
            invalid(f"attestation is unreadable: {attestation_path}")
            continue
        try:
            data = load_yaml(result.stdout)
        except Exception as exc:  # noqa: BLE001 - malformed YAML is invalid
            invalid(f"{attestation_path} is not valid YAML: {exc}")
            continue

        parent_result = run_git(
            "rev-list", "--parents", "-n", "1", commit
        )
        if parent_result.returncode:
            invalid("cannot read quarantine commit parent")
            continue
        try:
            parent_fields = parent_result.stdout.decode("ascii").split()
        except UnicodeDecodeError:
            invalid("quarantine commit parent output is not ASCII")
            continue

        if not parent_fields or parent_fields[0] != commit:
            invalid("cannot establish quarantine commit identity")
            continue

        error = validate_quarantine_attestation(
            data,
            work_item_id,
            parent_fields[1:],
        )
        if error is not None:
            invalid(error)
            continue

        records[work_item_id] = data

    return records, problems


def list_aid_event_refs(remote: str, prefix: str = EVENT_REF_PREFIX) -> dict[str, dict[str, str]]:
    """Enumerate every immutable event ref; a failed census is INCOMPLETE."""
    result = run_git("ls-remote", "--heads", remote, f"{prefix}*")
    if result.returncode:
        raise SourceUnavailable(
            f"EVENT_REF_ENUMERATION_FAILED: cannot list {prefix}* on {remote}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    events: dict[str, dict[str, str]] = {}
    for line in result.stdout.decode("utf-8", "strict").splitlines():
        sha, _, ref = line.partition("\t")
        if not ref.startswith(prefix):
            continue
        suffix = ref[len(prefix):].split("/")
        if len(suffix) != 2 or not AID_ID_RE.fullmatch(suffix[0]) or not EVENT_ID_RE.fullmatch(suffix[1]):
            raise Incomplete(f"malformed event ref name: {ref}")
        work_item_id, event_id = suffix
        events.setdefault(work_item_id, {})[event_id] = sha.strip()
    return events


def fetch_aid_event_refs(remote: str, events: dict[str, dict[str, str]],
                         prefix: str = EVENT_REF_PREFIX) -> None:
    if not events:
        return
    result = run_git("fetch", "--no-tags", "--quiet", remote,
                     f"+{prefix}*:refs/aid-claim-events-gate/*")
    if result.returncode:
        raise SourceUnavailable(
            "EVENT_REF_ENUMERATION_INCOMPLETE: cannot fetch event refs from "
            f"{remote}: {result.stderr.decode('utf-8', 'replace').strip()}"
        )


def read_aid_claim_events(
    events: dict[str, dict[str, str]], claim_refs: dict[str, str],
) -> tuple[dict[str, list[dict]], list[str]]:
    """Validate event records against schema.yaml, including non-binding types.

    The schema's seven required fields are authoritative. Optional extension
    fields are accepted; when event_id is supplied it must agree with the ref.
    Problems are returned with their AID so callers can fail closed only when
    that AID's event evidence is needed for authorization.
    """
    required = {
        "work_item_id",
        "event_type",
        "actor",
        "created_at",
        "reason",
        "related_pr",
        "claim_ref_sha",
    }
    allowed_types = {"RENEWED", "PR_BOUND", "ABANDONED", "EXPIRED"}

    parsed: dict[str, list[dict]] = {}
    problems: list[str] = []

    for work_item_id in sorted(events):
        for event_id, sha in sorted(events[work_item_id].items()):
            path = EVENT_RECORD_TEMPLATE.format(
                work_item_id=work_item_id, event_id=event_id
            )

            def invalid(detail: str) -> None:
                problems.append(
                    f"CLAIM_EVENT_INVALID {work_item_id}/{event_id}: {detail}"
                )

            result = run_git("show", f"{sha}:{path}")
            if result.returncode:
                invalid(f"unreadable {path}")
                continue

            try:
                data = load_yaml(result.stdout)
            except Exception as exc:  # noqa: BLE001
                invalid(f"invalid YAML: {exc}")
                continue

            if not isinstance(data, dict):
                invalid("not a mapping")
                continue

            missing = sorted(required - data.keys())
            if missing:
                invalid(f"missing required fields: {', '.join(missing)}")
                continue

            valid = (
                data.get("work_item_id") == work_item_id
                and data.get("event_type") in allowed_types
                and isinstance(data.get("actor"), str)
                and bool(data["actor"].strip())
                and isinstance(data.get("created_at"), str)
                and re.fullmatch(
                    r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",
                    data["created_at"],
                ) is not None
                and isinstance(data.get("reason"), str)
                and bool(data["reason"].strip())
                and isinstance(data.get("related_pr"), int)
                and not isinstance(data.get("related_pr"), bool)
                and data["related_pr"] > 0
                and isinstance(data.get("claim_ref_sha"), str)
                and re.fullmatch(
                    r"[0-9a-f]{40}", data["claim_ref_sha"]
                ) is not None
            )

            if "event_id" in data and data["event_id"] != event_id:
                valid = False
            version = data.get("schema_version", 1)
            if version not in (1, 2):
                valid = False
            elif version == 2:
                # A v2 PR_BOUND records the two identity fields the binding
                # rules below read. Absence is malformed, never "legacy": v1 is
                # the only contract that omits them.
                issue = data.get("issue_number")
                if "issue_number" not in data or not (
                    issue is None
                    or (
                        isinstance(issue, int)
                        and not isinstance(issue, bool)
                        and issue > 0
                    )
                ):
                    valid = False
                branch = data.get("source_branch")
                if not isinstance(branch, str) or not branch.strip():
                    valid = False
            if "repository" in data and (
                not isinstance(data["repository"], str)
                or not data["repository"].strip()
            ):
                valid = False

            if not valid:
                invalid("field value or optional extension does not match the event contract")
                continue

            # Valid non-PR_BOUND events remain parsed and validated, but the
            # binding predicate below deliberately ignores them.
            parsed.setdefault(work_item_id, []).append(data)

    return parsed, problems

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
    # Zero matches is not bound; two or more exact matches are ambiguous.
    return len(matching) == 1

def a_claim_authorises(
    record: dict, pull_request: int | None,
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
        events is not None and claim_ref_sha
        and event_binds_claim(events, record.get("work_item_id", ""),
                              pull_request, claim_ref_sha,
                              claim if isinstance(claim, dict) else None)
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


def check(
    base_ref: str,
    head_ref: str,
    registry: str = DEFAULT_REGISTRY,
    pull_request: int | None = None,
    repository: str | None = None,
    registry_ref: str | None = None,
    remote: str | None = None,
    aid_claims_prefix: str = CLAIM_REF_PREFIX,
    pull_request_head_ref: str | None = None,
    maintenance_authorized: bool = False,
    pr_states: dict[int, str] | None = None,
    branch_prs: dict[str, int] | None = None,
    open_pr_work_items: dict[int, set[str]] | None = None,
) -> int:
    pr_state_cache: dict[int, str] = {}
    branch_pr_cache: dict[str, int | None] = {}
    open_pr_cache: dict[str, dict[int, set[str]]] = {}

    def _pr_state(num: int, repo_name: str | None) -> str:
        return _claim_events.fetch_pr_state(
            num,
            repo_name,
            pr_states=pr_states,
            cache=pr_state_cache,
            incomplete_cls=Incomplete,
        )

    def _claim_pr(claim: dict, repo_name: str | None) -> tuple[int | None, str]:
        bound = claim.get("pull_request_number")
        if isinstance(bound, int) and not isinstance(bound, bool) and bound > 0:
            return bound, ""
        branch = claim.get("source_branch")
        if isinstance(branch, str) and branch.strip():
            number = _claim_events.fetch_pr_for_branch(
                branch.strip(),
                repo_name,
                branch_prs=branch_prs,
                cache=branch_pr_cache,
                incomplete_cls=Incomplete,
            )
            if number is not None:
                return number, ""
            return None, f"no pull request was ever opened for source_branch {branch!r}"
        return None, "the claim names neither pull_request_number nor source_branch"

    def _open_pr_work_items() -> dict[int, set[str]]:
        return _claim_events.fetch_open_pr_work_items(
            repository,
            open_pr_work_items=open_pr_work_items,
            cache=open_pr_cache,
            incomplete_cls=Incomplete,
        )

    def _effective_pr_from_events(
        work_item_id: str, record: dict | None, claim_ref_sha: str | None
    ) -> int | None:
        if not isinstance(record, dict) or not claim_ref_sha:
            return None
        claim = record.get("claim")
        claim_dict = claim if isinstance(claim, dict) else None
        events_for_id = [
            ev
            for ev in event_records.get(work_item_id, [])
            if ev.get("work_item_id") == work_item_id
            and ev.get("claim_ref_sha") == claim_ref_sha
            and event_matches_claim_identity(ev, claim_dict)
        ]
        pr_bound = [
            ev for ev in events_for_id if ev.get("event_type") == "PR_BOUND"
        ]
        if len(pr_bound) == 1:
            rel = pr_bound[0].get("related_pr")
            if isinstance(rel, int) and not isinstance(rel, bool) and rel > 0:
                return rel
        if not pr_bound and any(
            ev.get("event_type") == "CLAIM_RELEASED" for ev in events_for_id
        ):
            return -1
        return None

    def _matching_pr_bound_events(
        work_item_id: str, record: dict | None, claim_ref_sha: str | None
    ) -> list[dict]:
        if not isinstance(record, dict) or not claim_ref_sha:
            return []
        claim = record.get("claim")
        claim_dict = claim if isinstance(claim, dict) else None
        return [
            ev
            for ev in event_records.get(work_item_id, [])
            if ev.get("event_type") == "PR_BOUND"
            and ev.get("work_item_id") == work_item_id
            and ev.get("claim_ref_sha") == claim_ref_sha
            and event_matches_claim_identity(ev, claim_dict)
        ]

    def _disambiguate_duplicate_pr_bound(
        work_item_id: str,
        record: dict | None,
        claim_ref_sha: str | None,
        *,
        b_row: dict | None = None,
    ) -> tuple[bool, bool, str]:
        """Return ``(is_duplicate, authorised, reason)`` for duplicate PR_BOUND."""
        if pull_request is None:
            return False, False, ""
        pr_bound = _matching_pr_bound_events(work_item_id, record, claim_ref_sha)
        if len(pr_bound) <= 1:
            return False, False, ""
        resolved, reason = _claim_events.disambiguate_rollup_pr_bound_events(
            work_item_id=work_item_id,
            record=record,
            matching_events=pr_bound,
            current_pull_request=pull_request,
            pull_request_head_ref=pull_request_head_ref,
            repository=repository,
            pr_state_fn=_pr_state,
            claim_pr_fn=_claim_pr,
            open_pr_work_items_fn=_open_pr_work_items,
            b_row=b_row,
        )
        return True, resolved == pull_request and resolved is not None, reason

    event_records: dict[str, list[dict]] = {}
    rollup_inherited: dict[str, str] = {}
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
            a_events = list_aid_event_refs(remote)
            fetch_aid_event_refs(remote, a_events)
            event_records, event_problems = read_aid_claim_events(a_events, a_claims)
            a_records, a_problems = read_aid_claim_records(
                a_claims, aid_claims_prefix
            )
            # Event problems are scoped to the AID whose binding evidence is needed.
            # A malformed event for an unrelated AID must not red this candidate.
            event_problems_by_id: dict[str, list[str]] = {}
            for problem in event_problems:
                match = re.match(r"CLAIM_EVENT_INVALID (AID-[0-9]{4}-[0-9]{3,4})/", problem)
                if match:
                    event_problems_by_id.setdefault(match.group(1), []).append(problem)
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

    # Existing manifests are owned resources. In authoritative mode, a PR
    # may modify, delete, or rename an existing manifest only when its
    # ownership is proven by A or by the compatible historical B projection.
    # Post-merge pushes have no PR identity and deliberately skip this gate.
    # Local base-tree mode retains its historical M/D behaviour.
    if registry_ref and pull_request is not None:
        try:
            touched = changed_manifest_paths(base, head)
        except Incomplete as exc:
            print(f"WORK-ITEM UNIQUENESS: INCOMPLETE ({exc})")
            return 2

        for action, old_path, _new_path in touched:
            if action not in ("M", "D", "R") or old_path is None:
                continue
            match = RECORD_RE.match(old_path)
            if match is None:
                continue

            work_item_id = match.group("dir")
            if (
                work_item_id not in base_map
                or old_path not in base_map[work_item_id]
            ):
                continue

            a_record = a_records.get(work_item_id)
            a_owned = (
                a_record is not None
                and a_claim_authorises(
                    a_record,
                    pull_request,
                    event_records,
                    a_claims.get(work_item_id),
                )
            )
            b_owned = any(
                claim.get("work_item_id") == work_item_id
                and is_own_claim(
                    claim,
                    pull_request,
                    repository,
                    a_record,
                    pull_request_head_ref,
                )
                for claim in claims
            )

            if not (a_owned or b_owned or maintenance_authorized):
                violations.append(
                    f"WORK_ITEM_MANIFEST_NOT_OWNED {work_item_id} "
                    f"path={old_path} action={action} "
                    f"current_pr={pull_request}"
                )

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
        if is_own_claim(
            claim,
            pull_request,
            repository,
            a_records.get(claim["work_item_id"]),
            pull_request_head_ref,
        ):
            continue
        blocked.setdefault(claim["work_item_id"], claim)

    violations: list[str] = []
    historical: list[str] = []
    try:
        for work_item_id in sorted(introduced):
            claim = blocked.get(work_item_id)
            if claim is not None:
                if registry_ref and _claim_events.is_rollup_head_ref(
                    pull_request_head_ref
                ):
                    a_rec = a_records.get(work_item_id)
                    is_dup, dup_ok, dup_reason = _disambiguate_duplicate_pr_bound(
                        work_item_id,
                        a_rec,
                        a_claims.get(work_item_id),
                        b_row=claim,
                    )
                    if is_dup:
                        if dup_ok:
                            rollup_inherited[work_item_id] = dup_reason
                            continue
                        violations.append(
                            f"{work_item_id} has duplicate PR_BOUND events; "
                            f"rollup disambiguation denied: {dup_reason}"
                        )
                        continue
                    eff_pr = _effective_pr_from_events(
                        work_item_id, a_rec, a_claims.get(work_item_id)
                    )
                    ok, reason = _claim_events.rollup_inheritance_authorises(
                        work_item_id=work_item_id,
                        record=a_rec,
                        effective_pull_request=eff_pr,
                        current_pull_request=pull_request,
                        pull_request_head_ref=pull_request_head_ref,
                        repository=repository,
                        pr_state_fn=_pr_state,
                        claim_pr_fn=_claim_pr,
                        open_pr_work_items_fn=_open_pr_work_items,
                        b_row=claim,
                    )
                    if ok:
                        rollup_inherited[work_item_id] = reason
                        continue
                violations.append(
                    f"{work_item_id} is already {claim['status']} in the claim "
                    f"ledger by pull request {claim.get('pull_request')} "
                    f"({claim.get('repository')})"
                )

        if registry_ref:
            ledger_by_id = {claim["work_item_id"]: claim for claim in claims}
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
                    record = a_records.get(work_item_id)
                    is_dup, dup_ok, dup_reason = _disambiguate_duplicate_pr_bound(
                        work_item_id, record, a_claims.get(work_item_id)
                    )
                    if is_dup:
                        if dup_ok:
                            rollup_inherited[work_item_id] = dup_reason
                            continue
                        violations.append(
                            f"AID_ALREADY_CLAIMED {work_item_id} has duplicate "
                            f"PR_BOUND events; rollup disambiguation denied: "
                            f"{dup_reason}"
                        )
                        continue
                    eff_pr = _effective_pr_from_events(
                        work_item_id, record, a_claims.get(work_item_id)
                    )
                    ok, reason = _claim_events.rollup_inheritance_authorises(
                        work_item_id=work_item_id,
                        record=record,
                        effective_pull_request=eff_pr,
                        current_pull_request=pull_request,
                        pull_request_head_ref=pull_request_head_ref,
                        repository=repository,
                        pr_state_fn=_pr_state,
                        claim_pr_fn=_claim_pr,
                        open_pr_work_items_fn=_open_pr_work_items,
                    )
                    if ok:
                        rollup_inherited[work_item_id] = reason
                        continue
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
                            eff_pr = _effective_pr_from_events(
                                work_item_id, record, a_claims.get(work_item_id)
                            )
                            ok, reason = _claim_events.rollup_inheritance_authorises(
                                work_item_id=work_item_id,
                                record=record,
                                effective_pull_request=eff_pr,
                                current_pull_request=pull_request,
                                pull_request_head_ref=pull_request_head_ref,
                                repository=repository,
                                pr_state_fn=_pr_state,
                                claim_pr_fn=_claim_pr,
                                open_pr_work_items_fn=_open_pr_work_items,
                                b_row=row,
                            )
                            if ok:
                                rollup_inherited[work_item_id] = reason
                            else:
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
                    elif pull_request is not None and event_problems_by_id.get(work_item_id):
                        violations.extend(event_problems_by_id[work_item_id])
                        violations.append(
                            f"CLAIM_EVENT_EVIDENCE_INVALID {work_item_id}: "
                            "this AID's event evidence is malformed; no event can "
                            "authorize the requested pull request"
                        )
                    else:
                        is_dup, dup_ok, dup_reason = _disambiguate_duplicate_pr_bound(
                            work_item_id,
                            record,
                            a_claims.get(work_item_id),
                            b_row=row,
                        )
                        if is_dup:
                            if dup_ok:
                                rollup_inherited[work_item_id] = dup_reason
                            else:
                                violations.append(
                                    f"AID_ALREADY_CLAIMED {work_item_id} has duplicate "
                                    f"PR_BOUND events; rollup disambiguation denied: "
                                    f"{dup_reason}"
                                )
                        elif not a_claim_authorises(
                            record, pull_request, event_records,
                            a_claims[work_item_id],
                        ):
                            eff_pr = _effective_pr_from_events(
                                work_item_id, record, a_claims.get(work_item_id)
                            )
                            ok, reason = _claim_events.rollup_inheritance_authorises(
                                work_item_id=work_item_id,
                                record=record,
                                effective_pull_request=eff_pr,
                                current_pull_request=pull_request,
                                pull_request_head_ref=pull_request_head_ref,
                                repository=repository,
                                pr_state_fn=_pr_state,
                                claim_pr_fn=_claim_pr,
                                open_pr_work_items_fn=_open_pr_work_items,
                                b_row=row,
                            )
                            if ok:
                                rollup_inherited[work_item_id] = reason
                                continue
                            owner = (record.get("claim") or {}).get("pull_request_number")
                            violations.append(
                                f"AID_ALREADY_CLAIMED {work_item_id} is claimed by "
                                f"{aid_claims_prefix}{work_item_id} (pull request {owner}); "
                                "only the claiming pull request may introduce the record."
                                + (
                                    " This claim record has no PR binding; the record itself "
                                    "is immutable, so binding must be recorded with "
                                    "scripts/ci/bind_claim_to_pull_request.py or the work "
                                    "re-registered under a new AID"
                                    if owner is None
                                    else ""
                                )
                            )
                else:
                    violations.append(
                        f"WORK_ITEM_ID_UNALLOCATED {work_item_id} is introduced by the "
                        "candidate with no A claim ref, no ledger row and no base-tree "
                        "record; allocate it through the claim writer first"
                    )
    except Incomplete as exc:
        print(f"WORK-ITEM UNIQUENESS: INCOMPLETE ({exc})")
        return 2

    if registry_ref:
        summary += f" historical_reserved={len(historical)}"
        if rollup_inherited:
            summary += f" rollup_inherited={len(rollup_inherited)}"
        for work_item_id in historical:
            print(
                f"NOTE: HISTORICAL_RESERVED {work_item_id} holds a ledger "
                "reservation but no A projection; it stays permanently reserved "
                "and its original evidence is not rewritten"
            )
        for work_item_id, reason in sorted(rollup_inherited.items()):
            print(f"NOTE: ROLLUP_INHERITED {work_item_id} ({reason})")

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
    parser.add_argument(
        "--pull-request-head-ref",
        default=None,
        help=(
            "exact source branch name for the pull-request candidate; "
            "used only to verify legacy null-bound B projections"
        ),
    )
    parser.add_argument(
        "--maintenance-actor-authorized",
        action="store_true",
        help=(
            "trusted workflow authorization for maintenance edits to "
            "existing manifests; does not authorize new allocations"
        ),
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
        args.pull_request_head_ref,
        args.maintenance_actor_authorized,
    )


if __name__ == "__main__":
    sys.exit(main())
