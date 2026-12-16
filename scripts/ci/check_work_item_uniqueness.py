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

Authoritative ledger mode (``--registry-ref``): ``origin/work-item-claims`` is
the sole authoritative out-of-tree projection input (``refs/heads/aid-claims/*``
remains the sole allocation authority; in-tree bootstrap retired, #2025).
New ids must carry a blocking claim for the candidate PR; ``MERGED`` is never
exempted, released claims are reported distinctly, and candidate-introduced
in-tree ledgers are rejected in both ``--registry-ref`` and offline modes.

Exit codes: 0 PASS; 1 VIOLATION; 2 INCOMPLETE.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    from scripts.ci import work_item_rollup_inheritance as _rollup
    from scripts.ci.in_tree_ledger_guard import reject_candidate_in_tree_ledger
    from scripts.ci import work_item_uniqueness_core as _core
    from scripts.ci.work_item_manifest_ownership import (
        collect_touched_manifest_targets,
        resolve_merge_base,
    )
    from scripts.ci.work_item_uniqueness_core import (
        AID_ID_RE,
        ATTESTATION_TEMPLATE,
        BLOCKING_STATUSES,
        CLAIM_RECORD_TEMPLATE,
        CLAIM_REF_PREFIX,
        DEFAULT_REGISTRY,
        DuplicateClaims,
        EVENT_ID_RE,
        EVENT_RECORD_TEMPLATE,
        EVENT_REF_PREFIX,
        FIX_ID_RE,
        Incomplete,
        KNOWN_STATUSES,
        LEGACY_LOWERCASE_CLAIMED_BASELINE,
        ORPHAN_BASELINE,
        PERMANENT_STATUSES,
        QUARANTINED,
        RECORD_RE,
        RELEASED_STATUSES,
        ROOT,
        SourceUnavailable,
        TIMEOUT,
        _MANIFEST_IDENTITY_BY_OID,
        _read_blobs_with_oids,
        blob_at,
        build_id_map,
        changed_manifest_paths,
        git,
        load_authoritative_registry,
        load_claims,
        load_yaml,
        read_blobs,
        record_identity,
        registry_paths,
        resolve_commit,
        run_git,
        valid_work_item_id,
    )
    from scripts.ci.work_item_claim_refs import (
        a_claim_authorises,
        event_binds_claim,
        event_matches_claim_identity,
        fetch_aid_claim_refs,
        fetch_aid_event_refs,
        is_own_claim,
        list_aid_claim_refs,
        list_aid_event_refs,
        load_orphan_baseline,
        read_aid_claim_events,
        read_aid_claim_records,
        resolve_effective_bound_pr,
        validate_quarantine_attestation,
    )
    from scripts.ci import release_promotion_claim as _release_promotion
    from scripts.ci.work_item_claim_ancestry import (
        resolve_promoted_carryovers,
        try_git_text as _try_git_text,
    )
except ImportError:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.append(_SCRIPT_DIR)
    import work_item_rollup_inheritance as _rollup  # type: ignore[no-redef]
    from in_tree_ledger_guard import reject_candidate_in_tree_ledger  # type: ignore[no-redef]
    import work_item_uniqueness_core as _core  # type: ignore[no-redef]
    from work_item_manifest_ownership import (  # type: ignore[no-redef]
        collect_touched_manifest_targets,
        resolve_merge_base,
    )
    from work_item_uniqueness_core import (  # type: ignore[no-redef]
        AID_ID_RE,
        ATTESTATION_TEMPLATE,
        BLOCKING_STATUSES,
        CLAIM_RECORD_TEMPLATE,
        CLAIM_REF_PREFIX,
        DEFAULT_REGISTRY,
        DuplicateClaims,
        EVENT_ID_RE,
        EVENT_RECORD_TEMPLATE,
        EVENT_REF_PREFIX,
        FIX_ID_RE,
        Incomplete,
        KNOWN_STATUSES,
        LEGACY_LOWERCASE_CLAIMED_BASELINE,
        ORPHAN_BASELINE,
        PERMANENT_STATUSES,
        QUARANTINED,
        RECORD_RE,
        RELEASED_STATUSES,
        ROOT,
        SourceUnavailable,
        TIMEOUT,
        _MANIFEST_IDENTITY_BY_OID,
        _read_blobs_with_oids,
        blob_at,
        build_id_map,
        changed_manifest_paths,
        git,
        load_authoritative_registry,
        load_claims,
        load_yaml,
        read_blobs,
        record_identity,
        registry_paths,
        resolve_commit,
        run_git,
        valid_work_item_id,
    )
    from work_item_claim_refs import (  # type: ignore[no-redef]
        a_claim_authorises,
        event_binds_claim,
        event_matches_claim_identity,
        fetch_aid_claim_refs,
        fetch_aid_event_refs,
        is_own_claim,
        list_aid_claim_refs,
        list_aid_event_refs,
        load_orphan_baseline,
        read_aid_claim_events,
        read_aid_claim_records,
        resolve_effective_bound_pr,
        validate_quarantine_attestation,
    )
    import release_promotion_claim as _release_promotion  # type: ignore[no-redef]
    from work_item_claim_ancestry import (  # type: ignore[no-redef]
        resolve_promoted_carryovers,
        try_git_text as _try_git_text,
    )

_DYNAMIC_CORE_ATTRS = frozenset({"_YAML_MODULE", "_YAML_SAFE_LOADER"})


def __getattr__(name: str):
    if name in _DYNAMIC_CORE_ATTRS:
        return getattr(_core, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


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
    pull_request_base_ref: str | None = None,
    pull_request_head_repo: str | None = None,
    pull_request_head_sha: str | None = None,
    pr_info_fn=None,
    resolve_promotion_from_pr: bool = False,
) -> int:
    event_records: dict[str, list[dict]] = {}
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
        event_records: dict[str, list[dict]] = {}
        event_problems_by_id: dict[str, list[str]] = {}
        if registry_ref:
            reject_candidate_in_tree_ledger(
                base, head, registry, blob_at, Incomplete
            )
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

        for action, work_item_id, touched_path in collect_touched_manifest_targets(
            touched, RECORD_RE, base_map
        ):
            a_record = a_records.get(work_item_id)
            if event_problems_by_id.get(work_item_id):
                violations.extend(event_problems_by_id[work_item_id])
                violations.append(
                    f"CLAIM_EVENT_EVIDENCE_INVALID {work_item_id}: "
                    "this AID's event evidence is malformed; no event can "
                    "authorize modifying an existing manifest"
                )
                a_owned = False
                b_owned = False
            else:
                a_owned = (
                    a_record is not None
                    and a_claim_authorises(
                        a_record,
                        pull_request,
                        event_records,
                        a_claims.get(work_item_id),
                        repository=repository,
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
                        events=event_records,
                        claim_ref_sha=a_claims.get(work_item_id),
                        event_problems_by_id=event_problems_by_id,
                    )
                    for claim in claims
                )

            if not (a_owned or b_owned or maintenance_authorized):
                violations.append(
                    f"WORK_ITEM_MANIFEST_NOT_OWNED {work_item_id} "
                    f"path={touched_path} action={action} "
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
            events=event_records,
            claim_ref_sha=a_claims.get(claim["work_item_id"]),
            event_problems_by_id=event_problems_by_id,
        ):
            continue
        blocked.setdefault(claim["work_item_id"], claim)

    promoted_carryovers: dict[str, str] = {}
    if registry_ref and pull_request is not None:
        try:
            promoted_carryovers = resolve_promoted_carryovers(
                introduced=introduced,
                base_map=base_map,
                head_map=head_map,
                a_claims=a_claims,
                a_records=a_records,
                claims=claims,
                event_records=event_records,
                event_problems_by_id=event_problems_by_id,
                registry_ref=registry_ref,
                pull_request=pull_request,
                head=head,
                pull_request_base_ref=pull_request_base_ref,
                pull_request_head_ref=pull_request_head_ref,
                repository=repository,
                pull_request_head_repo=pull_request_head_repo,
                pull_request_head_sha=pull_request_head_sha,
                remote=remote,
                aid_claims_prefix=aid_claims_prefix,
                root=ROOT,
                try_git_fn=lambda *a: _try_git_text(*a, timeout=TIMEOUT),
                pr_info_fn=pr_info_fn,
                resolve_promotion_from_pr=resolve_promotion_from_pr,
            )
        except _release_promotion.PromotionVerificationIncomplete as exc:
            print(f"WORK-ITEM UNIQUENESS: INCOMPLETE ({exc})")
            return 2

    violations: list[str] = []
    historical: list[str] = []
    rollup_ctx = _rollup.RollupInheritanceContext(
        repository=repository,
        pull_request=pull_request,
        pull_request_head_ref=pull_request_head_ref,
        event_records=event_records,
        event_matches_identity_fn=event_matches_claim_identity,
        incomplete_cls=Incomplete,
        pr_states=pr_states,
        branch_prs=branch_prs,
        open_pr_work_items=open_pr_work_items,
        aid_claims_prefix=aid_claims_prefix,
    )
    try:
        for work_item_id in sorted(introduced):
            if work_item_id in promoted_carryovers:
                continue
            claim = blocked.get(work_item_id)
            if claim is not None:
                if registry_ref and _rollup.is_rollup_head_ref(pull_request_head_ref):
                    ok, dup_reason = rollup_ctx.try_inherit(
                        work_item_id,
                        a_records.get(work_item_id),
                        a_claims.get(work_item_id),
                        b_row=claim,
                    )
                    if ok:
                        continue
                    if dup_reason is not None:
                        violations.append(
                            f"{work_item_id} has duplicate PR_BOUND events; "
                            f"rollup disambiguation denied: {dup_reason}"
                        )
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
                    if pull_request is not None and event_problems_by_id.get(work_item_id):
                        violations.extend(event_problems_by_id[work_item_id])
                        violations.append(
                            f"CLAIM_EVENT_EVIDENCE_INVALID {work_item_id}: "
                            "this AID's event evidence is malformed; no event can "
                            "authorize the requested pull request"
                        )
                        continue
                    ok, dup_reason = rollup_ctx.try_inherit(
                        work_item_id, record, a_claims.get(work_item_id)
                    )
                    if ok:
                        continue
                    if dup_reason is not None:
                        violations.append(
                            f"AID_ALREADY_CLAIMED {work_item_id} has duplicate "
                            f"PR_BOUND events; rollup disambiguation denied: "
                            f"{dup_reason}"
                        )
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
                            ok, _ = rollup_ctx.try_inherit(
                                work_item_id,
                                record,
                                a_claims.get(work_item_id),
                                b_row=row,
                            )
                            if not ok:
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
                        if work_item_id in promoted_carryovers:
                            continue
                        ok, dup_reason = rollup_ctx.try_inherit(
                            work_item_id,
                            record,
                            a_claims.get(work_item_id),
                            b_row=row,
                        )
                        if ok:
                            continue
                        if dup_reason is not None:
                            violations.append(
                                f"AID_ALREADY_CLAIMED {work_item_id} has duplicate "
                                f"PR_BOUND events; rollup disambiguation denied: "
                                f"{dup_reason}"
                            )
                        elif not a_claim_authorises(
                            record, pull_request, event_records,
                            a_claims[work_item_id],
                            repository=repository,
                        ):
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
        if rollup_ctx.inherited:
            summary += f" rollup_inherited={len(rollup_ctx.inherited)}"
        for work_item_id in historical:
            print(
                f"NOTE: HISTORICAL_RESERVED {work_item_id} holds a ledger "
                "reservation but no A projection; it stays permanently reserved "
                "and its original evidence is not rewritten"
            )
        for work_item_id, reason in sorted(rollup_ctx.inherited.items()):
            print(f"NOTE: ROLLUP_INHERITED {work_item_id} ({reason})")
        for work_item_id, note in sorted(promoted_carryovers.items()):
            print(f"NOTE: RELEASE_PROMOTION_CARRYOVER {work_item_id}: {note}")

    if violations:
        for violation in violations:
            print(f"VIOLATION: {violation}")
        print(f"WORK-ITEM UNIQUENESS: VIOLATION ({summary})")
        return 1

    print(f"WORK-ITEM UNIQUENESS: PASS ({summary})")
    return 0


_GIT_CWD: str | None = None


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
            "sole authoritative out-of-tree projection input ref (origin/work-item-claims); "
            "when set, the ledger is read from this ref, in-tree ledger bootstrap "
            "is rejected, and a newly introduced id must carry a blocking claim"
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
        "--pull-request-base-ref",
        default=None,
        help=(
            "exact target branch name for the pull-request candidate; "
            "used only for fail-closed release-promotion carryover checks"
        ),
    )
    parser.add_argument(
        "--pull-request-head-repo",
        default=None,
        help=(
            "exact owner/name of the pull-request head repository; "
            "must match --repository for release-promotion carryover"
        ),
    )
    parser.add_argument(
        "--pull-request-head-sha",
        default=None,
        help=(
            "real PR source HEAD commit SHA (github.event.pull_request.head.sha)"
        ),
    )
    parser.add_argument(
        "--resolve-promotion-from-pr",
        action="store_true",
        help=(
            "resolve authoritative PR base/head/repo/sha via GitHub API for "
            "merge_group release-promotion verification"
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
        args.pull_request_base_ref,
        args.pull_request_head_repo,
        args.pull_request_head_sha,
        resolve_promotion_from_pr=args.resolve_promotion_from_pr,
    )


if __name__ == "__main__":
    sys.exit(main())
