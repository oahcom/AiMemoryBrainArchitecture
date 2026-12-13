"""Shared constants, git/YAML helpers, and claim-ledger I/O for work-item uniqueness."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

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



_YAML_MODULE = None
_YAML_SAFE_LOADER = None


def load_yaml(blob: bytes) -> object:
    global _YAML_MODULE, _YAML_SAFE_LOADER
    if _YAML_MODULE is None:
        import yaml
        _YAML_MODULE = yaml
        _YAML_SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return _YAML_MODULE.load(blob.decode("utf-8"), Loader=_YAML_SAFE_LOADER)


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
    if type(data.get("schema_version")) is not int or data.get("schema_version") != 1:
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
    if type(schema_version) is not int or schema_version not in (1, 2):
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
            if type(version) is not int or version not in (1, 2):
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
    version = event.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2):
        return False
    if version < 2:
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
