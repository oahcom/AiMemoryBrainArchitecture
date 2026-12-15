"""Authoritative A-claim ref, event, and ownership helpers."""
from __future__ import annotations

from datetime import datetime
import re
import sys
from pathlib import Path

try:
    from scripts.ci.work_item_uniqueness_core import (
        AID_ID_RE,
        ATTESTATION_TEMPLATE,
        CLAIM_RECORD_TEMPLATE,
        CLAIM_REF_PREFIX,
        EVENT_ID_RE,
        EVENT_RECORD_TEMPLATE,
        EVENT_REF_PREFIX,
        KNOWN_STATUSES,
        LEGACY_LOWERCASE_CLAIMED_BASELINE,
        ORPHAN_BASELINE,
        QUARANTINED,
        Incomplete,
        SourceUnavailable,
        _active_run_git,
        load_yaml,
    )
    from scripts.ci.work_item_claim_liveness import (
        event_binds_claim,
        event_matches_claim_identity,
        resolve_effective_bound_pr,
    )
except ImportError:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.append(_SCRIPT_DIR)
    from work_item_uniqueness_core import (  # type: ignore[no-redef]
        AID_ID_RE,
        ATTESTATION_TEMPLATE,
        CLAIM_RECORD_TEMPLATE,
        CLAIM_REF_PREFIX,
        EVENT_ID_RE,
        EVENT_RECORD_TEMPLATE,
        EVENT_REF_PREFIX,
        KNOWN_STATUSES,
        LEGACY_LOWERCASE_CLAIMED_BASELINE,
        ORPHAN_BASELINE,
        QUARANTINED,
        Incomplete,
        SourceUnavailable,
        _active_run_git,
        load_yaml,
    )
    from work_item_claim_liveness import (  # type: ignore[no-redef]
        event_binds_claim,
        event_matches_claim_identity,
        resolve_effective_bound_pr,
    )


def _valid_utc_timestamp(value: object) -> bool:
    """Validate UTC RFC3339 syntax and reject impossible calendar/time values."""
    if not isinstance(value, str) or re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z", value
    ) is None:
        return False
    try:
        datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        return False
    return True


def list_aid_claim_refs(remote: str, prefix: str = CLAIM_REF_PREFIX) -> dict[str, str]:
    """Map AID -> claim ref object SHA. An incomplete listing is exit 3.

    The listing is the only complete census of the allocation authority; a
    failed ``ls-remote`` must never be read as "no claim exists".
    """
    result = _active_run_git()("ls-remote", "--heads", remote, f"{prefix}*")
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
    result = _active_run_git()(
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
        commit_check = _active_run_git()("cat-file", "-e", f"{commit}^{{commit}}")
        if commit_check.returncode:
            invalid("claim ref does not point to a readable commit")
            continue

        record_check = _active_run_git()(
            "cat-file", "-e", f"{commit}:{record_path}"
        )
        attestation_check = _active_run_git()(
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
            result = _active_run_git()("show", f"{commit}:{record_path}")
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
        result = _active_run_git()("show", f"{commit}:{attestation_path}")
        if result.returncode:
            invalid(f"attestation is unreadable: {attestation_path}")
            continue
        try:
            data = load_yaml(result.stdout)
        except Exception as exc:  # noqa: BLE001 - malformed YAML is invalid
            invalid(f"{attestation_path} is not valid YAML: {exc}")
            continue

        parent_result = _active_run_git()(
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
    result = _active_run_git()("ls-remote", "--heads", remote, f"{prefix}*")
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
    result = _active_run_git()("fetch", "--no-tags", "--quiet", remote,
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
    allowed_types = {"RENEWED", "PR_BOUND", "CLAIM_RELEASED", "ABANDONED", "EXPIRED"}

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

            result = _active_run_git()("show", f"{sha}:{path}")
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
                and _valid_utc_timestamp(data.get("created_at"))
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
            elif data.get("event_type") == "CLAIM_RELEASED" and version != 2:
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


def a_claim_authorises(
    record: dict, pull_request: int | None,
    events: dict[str, list[dict]] | None = None,
    claim_ref_sha: str | None = None,
    *,
    pr_state_fn=None,
    repository: str | None = None,
) -> bool:
    """A CLAIMED record authorises only its single authoritative bound PR.

    A push remains post-merge and needs no PR binding. Binding transfers
    (``PR_BOUND``) and explicit releases (``CLAIM_RELEASED``) are replayed in
    chronological order via ``resolve_effective_bound_pr()`` so that at most one
    PR is authorised at any point in time and ambiguous event sequences fail
    closed.
    """
    if record.get("status") != "CLAIMED":
        return False
    if pull_request is None:
        return True
    effective_pr = resolve_effective_bound_pr(
        record,
        events=events,
        claim_ref_sha=claim_ref_sha,
        pr_state_fn=pr_state_fn,
        repository=repository,
    )
    return effective_pr == pull_request


def is_own_claim(
    claim: dict,
    pull_request: int | None,
    repository: str | None,
    a_record: dict | None = None,
    pull_request_head_ref: str | None = None,
    *,
    events: dict[str, list[dict]] | None = None,
    claim_ref_sha: str | None = None,
    pr_state_fn=None,
    event_problems_by_id: dict[str, list[str]] | None = None,
) -> bool:
    """Exempt an exact B owner or a verified legacy null-bound A projection.

    An explicit B pull_request binding is authoritative and is never
    overridden by branch evidence. A null-bound B row is exempt only when
    its exact A-claim reservation ref and corresponding live A record prove
    the current PR's source branch AND no A-side lifecycle event (PR_BOUND
    transfer, CLAIM_RELEASED, or malformed event evidence) revokes or
    invalidates the current PR's ownership.
    """
    if (
        claim.get("status") != "CLAIMED"
        or pull_request is None
        or repository is None
        or claim.get("repository") != repository
    ):
        return False

    work_item_id = claim.get("work_item_id")
    b_pull_request = claim.get("pull_request")
    if b_pull_request is not None:
        if b_pull_request != pull_request:
            return False
        if (
            event_problems_by_id
            and isinstance(work_item_id, str)
            and event_problems_by_id.get(work_item_id)
        ):
            return False
        if isinstance(a_record, dict):
            if (
                a_record.get("work_item_id") != work_item_id
                or a_record.get("status") != "CLAIMED"
            ):
                return False
            if events and isinstance(work_item_id, str) and events.get(work_item_id):
                effective_pr = resolve_effective_bound_pr(
                    a_record,
                    events=events,
                    claim_ref_sha=claim_ref_sha,
                    pr_state_fn=pr_state_fn,
                    repository=repository,
                )
                if effective_pr != pull_request:
                    return False
        elif events and isinstance(work_item_id, str) and events.get(work_item_id):
            return False
        return True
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

    if event_problems_by_id and isinstance(work_item_id, str) and event_problems_by_id.get(work_item_id):
        return False

    if events and isinstance(work_item_id, str) and events.get(work_item_id):
        effective_pr = resolve_effective_bound_pr(
            a_record,
            events=events,
            claim_ref_sha=claim_ref_sha,
            pr_state_fn=pr_state_fn,
            repository=repository,
        )
        if effective_pr != pull_request:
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
