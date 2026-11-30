---
document_metadata:
  steward: "I — Security & Governance Architect"
  domain: security-governance
  role: work-record
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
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
# Erratum for execution-record-010

- Raised: 2026-11-19 19:58 (UTC+8), by coordinator
- Applies to: `14-ai-development/work-items/AID-2026-001/r3-evidence/execution-record-010.md` (commit `81e51b7`, target `b87a7ea`)
- Raised on: Owner D `OD-D-FORGET-DELTA-20261119-007`

## Defects

Record 010 claims three things that its own target commit does not support.
The test counts and the `OK` result for `b87a7ea` are accurate; the delta
descriptions are not.

| # | Record 010 claim | Actual state at `b87a7ea` |
|---|---|---|
| 1 | Item 2: `test_FSTOR_10` "now saves a full snapshot instead of three scalars" | Partly false. `before_nonce_registry = set(...)` and the audit copies were added, but `before_tuple = fresh.atomic_tuple` stayed a bare reference, and `operation_registry` / `inventory_revision` / `lifecycle` were not captured at all. |
| 2 | Item 3: "…and a missing credential is rejected" | False. `_validate_atomic_commit()` used `if authorization.receipt is not None`, so an absent credential skipped the consistency block entirely and validated. |
| 3 | Item 4: "`test_FSTOR_17` swaps the registry entry" | False. No `def test_FSTOR_17...` existed in the `b87a7ea` test blob; the only mention was a docstring reference inside `test_FSTOR_18`. |

## Correction

- Claim 1 was closed in code at `5bdcd32` (`execution-record-012.md`), and claim 3
  likewise — `test_FSTOR_17` was restored in the same commit.
- Claim 2 was closed at `95347a5`: the guard is now unconditional and
  `test_FSTOR_19_missing_credential_is_rejected` proves it
  (`execution-record-013.md`).
- The identity-correct record for the current tip is
  `execution-record-013.md` (commit `95347a5`, model blob `771c1fdc…`,
  test blob `98d322a5…`, 92 tests).
- Do not cite record 010 for the snapshot-completeness, missing-credential, or
  FSTOR_17 assertions. Its `76 contract + 14 forget = 90 tests OK` line
  remains valid.

## Cause

The record was written from the author's intended delta rather than from the
committed blob, and shipped in the same push as the code. No test run was
fabricated — the 90-test `OK` output is real for `b87a7ea`. The defect is that
three prose claims were not verified against the code they describe, which is
exactly the failure mode NR-001 (author ≠ reviewer) exists to catch: the
reviewer found them, not the author.
