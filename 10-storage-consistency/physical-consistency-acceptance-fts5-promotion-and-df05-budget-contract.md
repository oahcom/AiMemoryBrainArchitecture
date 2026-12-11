---
document_metadata:
  domain: "consistency-recovery"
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
        - "Issue #3519 (SR21-06): CrossOwnerPhysicalConsistencyAcceptanceEnvelope, FTS5PromotionGatePredicate, and DF05EndToEndLatencyBudgetProtocol (closes storage-physical-consistency L292-390 & DF-05)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3519 (SR21-06); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Candidate"
    canonical_scope: "Canonical Owner G+D+I mapping (retiring ghost Storage label), 5/5 commit-SHA sign-off, 3-condition FTS5 promotion gate, and DF-05 steady-vs-storm latency budget protocol"
    canonical_scope_id: "consistency-recovery/physical-consistency-acceptance-fts5-df05-budget"
    canonical_scope_keywords:
      - "cross-owner-acceptance"
      - "fts5-promotion-gate"
      - "df-05-latency"
      - "sr21-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md"
  steward: "Owner G (Primary: Storage / Context), Owner D (Memory Brain), Owner E (Memory Compiler), Owner F (Memory Runtime), Owner I (Security), Owner A (System Architecture)"
---

# Physical Consistency Cross-Owner Acceptance, FTS5 Promotion Gate, and `DF-05` End-to-End Latency Budget Contract (`SR21-06`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3519` / `SR21-06`, closing `DF-05`)
> **Authority & Boundaries**: Complements `10-storage-consistency/storage-physical-consistency-contract.md` (L292–390) and `01-system-architecture/data-flows.md` (L308 `DF-05`) via deferred Stage-2 back-links for zero file collision. Strictly binds to `I-16`, `I-20`, `I-22`, `I-23`, `I-24` without introducing any new invariant beyond `I-24`.

## 1. `CrossOwnerPhysicalConsistencyAcceptanceEnvelope`

- **Retirement of Ghost `Storage` Label**: The non-authoritative `Storage` label is formally retired (zero 10th Owner) and mapped strictly to authoritative **`Owner G + Owner D + Owner I`**.
- **5/5 Same-Commit-SHA Sign-Off**: Physical consistency acceptance requires 5/5 sign-off records bound to the identical Commit SHA across `Owner D, Owner E, Owner G, Owner I, Owner A`, with `self_approval_forbidden: true` and mandatory advisory CC to `Owner F`.

## 2. `FTS5PromotionGatePredicate` (`I-16`, `I-20`)

Promoting SQLite FTS5 from `TO_VALIDATE` requires all three conjunctive predicates to evaluate `true` simultaneously:
1. `external_content_sync_verified` (`Owner G`),
2. `concurrent_read_write_isolation_verified` (`Owner D`, enforcing `read_uncommitted = OFF`), and
3. `forget_erasure_and_integrity_check_verified` (`Owner I`, binding the `SR19-06` evidence bundle SHA-256).
- **Fail-Closed Regression Policy**: Enforces `auto_promote_only_if_all_true: true` and `revert_to_to_validate_on_regression: true`.

## 3. `DF05EndToEndLatencyBudgetProtocol` (`I-20`, `I-22`)

- **Frozen 4-Path Start/End Boundaries**: Freezes exact start-to-end timing boundaries for `acceptance`, `recall`, `sync`, and `forgetting` (explicitly terminating at `physical_purge_complete_ms`, `I-20`).
- **Regime Separation (`pooling_forbidden: true`)**: Measurements MUST separate `STEADY_STATE` from `COMPACTION_OR_FORGET_STORM` (never pooled together), emitting `p50/p95/p99`, `sample_count`, and `tail_error_rate`. All numeric latency budgets remain explicitly tagged `TO_VALIDATE` (`I-22`).

## 4. Falsifiable Acceptance Gates (`GATE-SR21-06-01`..`06`)

- `GATE-SR21-06-01`: Retiring ghost `Storage` label (zero 10th Owner), 5/5 same-SHA sign-off, and `self_approval_forbidden: true` pass validation.
- `GATE-SR21-06-02`: Any `false` predicate in the 3-condition FTS5 gate blocks promotion and reverts status to `TO_VALIDATE`.
- `GATE-SR21-06-03`: FTS5 concurrent isolation (`read_uncommitted = OFF`) and `SR19-06` erasure evidence SHA-256 binding pass (`I-20`).
- `GATE-SR21-06-04`: `DF-05` 4-path boundaries are complete (`forgetting` terminates at `physical_purge_complete_ms`).
- `GATE-SR21-06-05`: `STEADY_STATE` vs `COMPACTION_OR_FORGET_STORM` separation (`pooling_forbidden: true`) and `TO_VALIDATE` tags pass (`I-22`).
- `GATE-SR21-06-06`: Pure-Architecture compliance and `I-23`/`I-24` bilingual mirror parity pass.
