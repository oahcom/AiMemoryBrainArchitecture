---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract"
    canonical_scope_id: "memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md"
---

# Activation Feature Calibration, Atomic Conflict Co-Activation, and Context Sufficiency Signal Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md](../../../05-memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md)
- Source revision: 953313f4d0a8a7f36895db54dbf1029783992896

## 1. Scope and Normative Authority

This normative contract resolves `SR21-04` (`I-06`, `I-12`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`) by specifying the Stage-1-to-Stage-2 hard-gate firewall, atomic `ConflictBundle` co-activation, deterministic-to-learned ranker promotion with automatic fallback, and the `Owner G -> Owner F` context sufficiency feedback contract. Planned Stage-2 back-link anchor: `05-memory-runtime/activation-policy-engine.md` (L54, L74, L104-106, L114, L141).

## 2. `ActivationFeatureVectorAndPolicyEnvelope` (`I-06`, `I-13`, `I-14`, `I-20`)

1. Feature vectors MUST bind to a closed 6-value `TaskClass` enum and a 4-tier ordinal `evidence_support_tier` (`TIER_0_UNVERIFIED_INTENT` through `TIER_3_PRIMARY_VERIFIED`); `TIER_0_UNVERIFIED_INTENT` MUST NEVER be promoted or presented as verified fact (`I-06`).
2. **Stage-1 to Stage-2 Hard-Gate Firewall**: Only candidates carrying `stage1_gate_receipt.gate_passed == true` may enter Stage-2 ranking; learned or heuristic rankers have zero authority to resurrect scope-denied or forget-fenced candidates (`I-13`, `I-20`).
3. **Atomic `ConflictBundle` Co-Activation (`I-14`)**: Splitting members of the same `ConflictSet` across `recommend_now` and `exclude` is strictly prohibited. If an entire `ConflictBundle` exceeds the remaining token budget, the whole bundle MUST route atomically to `require_explicit_recall` or `recommend_deferred`.

## 3. `DeterministicBaselineToLearnedRankerPromotionContract` (`I-22`)

1. A zero-LLM deterministic rule/linear baseline is locked as the permanent fallback floor; all numeric weights, thresholds, and ECE tolerances MUST be labeled `TO_VALIDATE` (`I-22`).
2. Promoting a learned ranker requires a signed `PromotionCertificate`, debiased ECE/Brier calibration compliance, `0` hard-gate resurrections, and `conflict_bundle_atomicity_rate == 1.0`.
3. Any calibration regression, schema violation, or anomaly MUST trigger automatic fail-closed fallback (`RANKER_FALLBACK_TO_BASELINE`).

## 4. `ContextSufficiencySignalContract` (`Owner G -> Owner F`)

1. Signal fields: `context_snapshot_epoch`, `scope_id` (`I-13`), `context_budget_remaining_tokens`, `already_resident_memory_version_refs` (suppresses redundant re-activation thrash), `sufficiency_state` in `{SUFFICIENT, MARGINAL_BUDGET, DEFICIT_REQUIRES_RECALL}`, and `eviction_pressure`.
2. When the signal is missing, expired, or scope-mismatched, Owner F MUST default fail-closed to `SUFFICIENCY_SIGNAL_DEGRADED` without relaxing security or conflict preservation.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR21-04-01` | Stage-1 hard-gate firewall enforces `0` resurrections of scope-denied or forget-fenced items (`I-13`, `I-20`). |
| `GATE-SR21-04-02` | `ConflictBundle` atomic co-activation rate equals `1.0` with zero single-sided splits (`I-14`). |
| `GATE-SR21-04-03` | `TIER_0_UNVERIFIED_INTENT` is never elevated or misclassified as verified fact (`I-06`). |
| `GATE-SR21-04-04` | Learned ranker promotion validates `PromotionCertificate` and auto-falls back via `RANKER_FALLBACK_TO_BASELINE` on regression (`I-22`). |
| `GATE-SR21-04-05` | `ContextSufficiencySignal` suppresses resident re-activation thrash and degrades fail-closed to `SUFFICIENCY_SIGNAL_DEGRADED` when absent/stale. |
| `GATE-SR21-04-06` | Pure-architecture boundary and `I-23`/`I-24` bilingual parity pass. |
