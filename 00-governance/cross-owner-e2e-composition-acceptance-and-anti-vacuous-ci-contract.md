---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3633 (PG6-05): CrossOwnerAcceptanceBundleV1, AntiVacuousCiProofPredicateV1, and StagedDecisionGraduationStateMachineV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3633 (PG6-05); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "Tri-party commit-pinned CrossOwnerAcceptanceBundleV1, AntiVacuousCiProofPredicateV1 with canary defect injection, and staged graduation with drift invalidation"
    canonical_scope_id: "security-governance/cross-owner-e2e-acceptance-anti-vacuous-ci"
    canonical_scope_keywords:
      - "cross-owner-acceptance"
      - "anti-vacuous-ci"
      - "staged-graduation"
      - "pg6-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md"
    zh-CN: "docs/zh-CN/00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md"
  steward: "Owner A (Primary: Release Governance), Owner B-I"
---

# Cross-Owner E2E Composition Acceptance Bundle, Anti-Vacuous CI Proof, and Staged Graduation Contract (`PG6-05`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3633` / `PG6-05`)
> **Authority & Boundaries**: Complements `00-governance/2026-11-26-20-decision-acceptance-register.md`, `00-governance/2026-11-26-a-i-storage-acceptance-matrix.md`, and `00-governance/2026-11-26-a-i-storage-e2e-composition-review.md` via deferred Stage-2 back-links. Non-overlapping delegation: approval expiry & DM-14 (`PG4-01`), Layer-12 ADR closure (`PG4-05`), calibration approval (`PG5-05`). Strictly binds to `I-05`, `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `CrossOwnerAcceptanceBundleV1`

- `decision_ids`: Binds `DEC-01..09`, `HC-01..08`, and `E2E-COMP-01..09`.
- `target_commit_sha` (exact 40-char Git SHA) + `git_tree_digest_sha256`.
- `signoffs`: Distinct `producer_owners`, `consumer_owners`, and `governance_arbiter` (`Owner A`), strictly restricted to canonical roles `A-I` with `ABSTAIN` forbidden.
- `issue_close_guard`: Closing `#1212` requires all linked items in `VERIFIED` with zero stale evidence.

## 2. `AntiVacuousCiProofPredicateV1` & `StagedDecisionGraduationStateMachineV1`

- **Anti-Vacuous CI Predicate**: `fresh_execution_attestation: true` (SLSA VSA / in-toto Statement), `cache_replay_detected: false`, `path_filter_bypass_detected: false`, `executed_test_count >= 1`, `skipped_test_count == 0 [TO_VALIDATE]`, `min_negative_vector_quota: 3 [TO_VALIDATE]`, `min_crash_vector_quota: 2 [TO_VALIDATE]`, `canary_defect_injected: true` & `canary_detected: true`, `max_evidence_age_hours: 72 [TO_VALIDATE]`.
- **Staged Graduation**: `OPEN -> SPEC_READY -> EVIDENCE_SUBMITTED -> PRODUCER_SIGNED -> CONSUMER_SIGNED -> VERIFIED`, plus exception states `BLOCKED` and `INVALIDATED_ON_DRIFT` (automatic demotion from `VERIFIED` upon `target_commit_sha` or spec digest drift). Forbids skipping evidence or unilateral sign-off from `SPEC_READY -> VERIFIED`.
- **9 Fail-Closed Error Codes**: `ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE`, `ERR_ACCEPT_E2E_VACUOUS_ZERO_TESTS`, `ERR_ACCEPT_E2E_STALE_COMMIT_SHA`, `ERR_ACCEPT_E2E_CACHE_REPLAY_FORBIDDEN`, `ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF`, `ERR_ACCEPT_E2E_MISSING_NEGATIVE_QUOTA`, `ERR_ACCEPT_E2E_CANARY_UNCAUGHT`, `ERR_ACCEPT_E2E_INVALID_OWNER_OR_INVARIANT`, `ERR_ACCEPT_E2E_ISSUE_CLOSE_PREMATURE`.

## 3. Falsifiable Acceptance Gates (`GATE-PG6-05-01`..`06`)

- `GATE-PG6-05-01`: Promoting `VERIFIED` with spec-only evidence triggers `ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE`.
- `GATE-PG6-05-02`: `executed_test_count == 0`, `cache_replay_detected == true`, or `path_filter_bypass_detected == true` triggers `VACUOUS_ZERO_TESTS` / `CACHE_REPLAY_FORBIDDEN`.
- `GATE-PG6-05-03`: Insufficient negative/crash quota or `canary_detected == false` triggers `MISSING_NEGATIVE_QUOTA` / `CANARY_UNCAUGHT`.
- `GATE-PG6-05-04`: Missing consumer sign-off, `ABSTAIN`, or invalid non-`A-I` / `I-25` token triggers `UNILATERAL_SIGNOFF` / `INVALID_OWNER_OR_INVARIANT`.
- `GATE-PG6-05-05`: SHA mismatch/expired evidence triggers `STALE_COMMIT_SHA`; premature `#1212` close triggers `ISSUE_CLOSE_PREMATURE`.
- `GATE-PG6-05-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity and `[TO_VALIDATE]` bounds pass (`I-22`/`I-23`/`I-24`).
