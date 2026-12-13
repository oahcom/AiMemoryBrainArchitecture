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
        - "Issue #3519 (SR21-06): English mirror of physical consistency cross-owner acceptance, FTS5 promotion gate, and DF-05 end-to-end latency budget contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3519 (SR21-06); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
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
    source: "10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md"
  steward: "Owner G (Primary: Storage / Context), Owner D (Memory Brain), Owner E (Memory Compiler), Owner F (Memory Runtime), Owner I (Security), Owner A (System Architecture)"
---

# Physical Consistency Cross-Owner Acceptance, FTS5 Promotion Gate, and `DF-05` End-to-End Latency Budget Contract (`SR21-06`)

- Source: [Canonical root contract](../../../10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md)
- Source revision: 3dd089ad6c60466d4349b709e303330279c71299
- Chinese counterpart: [物理一致性跨 Owner 验收映射、FTS5 晋升三条件门禁与 DF-05 端到端延迟预算协议](../../zh-CN/10-storage-consistency/physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3519` / `SR21-06`, closing `DF-05`; binds to `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; no new invariant beyond `I-24`).

## 1. Cross-Owner Acceptance & FTS5 Promotion Gate

- Retires ghost `Storage` label (zero 10th Owner) in favor of `Owner G + Owner D + Owner I`; requires 5/5 same-Commit-SHA sign-off (`Owner D, E, G, I, A`), `self_approval_forbidden: true`, and advisory CC to `Owner F`.
- `FTS5PromotionGatePredicate`: (1) `external_content_sync_verified` (`Owner G`), (2) `concurrent_read_write_isolation_verified` (`Owner D`, `read_uncommitted = OFF`), (3) `forget_erasure_and_integrity_check_verified` (`Owner I`, `SR19-06` SHA-256), with `auto_promote_only_if_all_true: true` and `revert_to_to_validate_on_regression: true`.

## 2. `DF-05` Latency Protocol & Acceptance Gates (`GATE-SR21-06-01`..`06`)

- Freezes `acceptance`, `recall`, `sync`, `forgetting` (ending at `physical_purge_complete_ms`, `I-20`), measurements MUST separate `STEADY_STATE` from `COMPACTION_OR_FORGET_STORM` (`pooling_forbidden: true`), outputs `p50/p95/p99`/`sample_count`/`tail_error_rate`, and keeps numeric budgets `TO_VALIDATE` (`I-22`).
- `GATE-SR21-06-01..06` verify ghost-label retirement & 5/5 sign-off, 3-condition FTS5 gate, `read_uncommitted = OFF` + `SR19-06` digest, `DF-05` boundaries, non-pooled regimes + `TO_VALIDATE`, and `I-23`/`I-24` parity.
