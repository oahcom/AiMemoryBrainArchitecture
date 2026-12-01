---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Domain Write Lock and Downstream Baseline Rebuild

## 1. Status and authority

This document defines an advisory coordination mechanism for
`oahcom/AiMemoryBrainArchitecture`.

Version: 1.0.0

Authority: advisory only.

This mechanism does not add required checks, alter branch protection,
or replace the existing work-item claim authority.

## 2. Architecture

The coordination model has three layers:

1. Owner: architectural responsibility namespace A through I.
2. Domain: lease competition namespace.
3. Paths: actual Git paths used for overlap detection.

Different Domain identifiers do not prove that their paths are disjoint.

The authoritative conflict algorithm is:

- Unicode NFC normalization.
- Unicode case folding.
- Exact match or segment-boundary prefix overlap.

For example:

- `src/a` and `src/ab` do not overlap.
- `src/a` and `src/a/b` overlap.

Invalid paths are rejected, not silently ignored.

## 3. Domain registry

The machine-readable registry is:

`14-ai-development/governance/write-domains.json`

It explicitly maps:

- Domain ID.
- Owner.
- Path prefixes.

Unmatched paths are rejected.

A change touching multiple Domains must declare every affected Domain.

Workspace and governance files have explicit Domain ownership.

## 4. Lease state

The state snapshot is:

`14-ai-development/governance/domain-write-lock-state.json`

The snapshot uses schema version 1 and a monotonically increasing revision.

A lease contains the MA-compatible fields:

- repo
- pr_number
- owner_pr
- mode
- paths
- base_sha
- status

AIMB extensions include:

- lease_id
- owner
- domain_ids
- acquired_at
- last_push_at
- expires_at
- revision
- release_reason

`owner_pr` must equal `pr_number`.

An expired active write lease is not eligible for conflict authority.

Lease records are retained for audit.

## 5. Lease lifecycle

Acquisition requires a complete declaration and an available path set.

Renewal requires the existing lease identity and expected revision.

Release requires an explicit lifecycle event.

Expiration makes a lease ineligible for conflict authority. It does not
delete the audit record.

Closed PRs, deleted branches, and stale pushes are reconciliation signals.

A deleted branch alone does not establish that its PR is closed.

The first version does not implement automatic lease takeover.

## 6. Concurrency and CAS

Every state mutation reads a revision and checks the expected revision.

A mismatch returns exit code 7.

There is no automatic retry.

The state file is a Git-tracked audit snapshot, not a distributed lock service.

The advisory checker cannot guarantee mutual exclusion between simultaneous
unmerged PRs.

## 7. Parent merge events

The accepted event type is:

`WORK_ITEM_MERGED`

The deterministic event key is:

`evt-<sha256(work_item_id:event_type)>`

An event is idempotent only when both its identifier and payload match.

An identifier reused with a different payload is rejected.

Unknown work items and out-of-order events are recorded as dead letters.

Dead letters are not automatically discarded.

## 8. Downstream state transition

A confirmed parent merge changes its READY and ACTIVE children to:

`REBASE_REQUIRED`

Other child states are not changed automatically.

The transition does not itself certify that a rebase is complete.

## 9. File-set integrity

The original set is calculated using:

`git diff --name-only --no-renames original_base original_head`

The current set is calculated using:

`git diff --name-only --no-renames new_base new_head`

Every path in the original set but absent from the current set receives one
classification:

- ALREADY_IN_BASE
- INTENTIONALLY_DROPPED
- UNEXPECTEDLY_MISSING

An intentional drop requires a waiver containing:

- reason
- approved_by
- event_id

Any UNEXPECTEDLY_MISSING path produces FAIL.

## 10. Blob pin integrity

File-set integrity and manifest blob pin integrity are independent controls.

After rebase, run:

`scripts/ci/check_manifest_blob_pins.py --commit HEAD_SHA`

The original and current file sets must also be reviewed bidirectionally.

A clean file-set report does not prove that manifest blob pins are correct.

## 11. Advisory workflow

The workflow is:

`.github/workflows/domain-governance-advisory.yml`

The job is:

`domain-governance-advisory`

It is not one of the existing required contexts.

Its failure is informational and does not independently block merging.

## 12. Promotion to required

Promotion requires:

- At least 30 calendar days of advisory observation.
- At least 20 independent snapshots.
- At least 20 consecutive snapshots without false positives.
- At least 95% reviewer agreement.
- Independent maintainer approval.

Promotion also requires a separately reviewed change to required-context
governance.

No automatic promotion is permitted.

## 13. Incident prevention

The MA incident involving `eb43519` demonstrates that a change existing
only on feature branches does not establish main-branch CI coverage.

After rebasing or squashing, compare:

`git diff --name-only ORIGINAL_BASE...ORIGINAL_PR_HEAD`

with:

`git diff --name-only TARGET_BASE..REBASED_HEAD`

Inspect both directional differences.

Use `git cherry -v` and `git range-diff` to verify commit preservation.

Never infer that a previously green feature-branch check has reached main.

## 14. Security and operational boundaries

This mechanism:

- Does not use administrator bypass.
- Does not modify branch protection.
- Does not alter existing required job names.
- Does not introduce third-party Python dependencies.
- Does not change the existing Owner governance traceability check.
- Does not grant workflows write permissions to the repository.

The work-item claim tool remains authoritative for AID allocation.

## 15. Compatibility

The seven MA lease fields remain the compatibility core.

AIMB-specific extensions must not redefine those fields.

If both repositories later implement the same state model, migration must
preserve lease identity, revision history, event identifiers, and audit
records.
