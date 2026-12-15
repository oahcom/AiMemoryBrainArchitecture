---
document_metadata:
  steward: "Architecture Governance"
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
- Source revision: 8af9c95a0c85eeb3ba741eb02995f2e19b4629b4

## 1. Scope and Normative Authority

This normative contract resolves `SR21-04` (`I-06`, `I-12`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`) by specifying the Stage-1-to-Stage-2 hard-gate firewall, atomic `ConflictBundle` co-activation, deterministic-to-learned ranker promotion with automatic fallback, and the `Owner G -> Owner F` context sufficiency feedback contract. Planned Stage-2 back-link anchor: `05-memory-runtime/activation-policy-engine.md` (§1 Purpose, §4 Inputs / Outputs, §7 Policy Model and Weights, §9 Claim / Conflict — INT-P1-02, §18 Dependencies and Open Questions).

## 2. `ActivationFeatureVectorAndPolicyEnvelope` (`I-06`, `I-13`, `I-14`, `I-20`)

1. **Closed Enumerations**:
   - `TaskClass` (closed 6-value enum): `{FACTUAL_LOOKUP, PROCEDURE_EXECUTION, DECISION_SUPPORT, CONTINUITY_RECALL, CONFLICT_AUDIT, SAFETY_VERIFICATION}`.
   - `evidence_support_tier` (closed 4-level ordinal enum): `{TIER_0_UNVERIFIED_INTENT, TIER_1_SINGLE_DERIVED, TIER_2_CORROBORATED_OBSERVATION, TIER_3_PRIMARY_VERIFIED}`; `TIER_0_UNVERIFIED_INTENT` MUST NEVER be promoted or presented as verified fact (`I-06`).
2. **Stage-1 to Stage-2 Hard-Gate Firewall & Abnormal-Feature Fail-Closed Handling**:
   - Only candidates carrying `stage1_gate_receipt.gate_passed == true` MAY enter Stage-2 ranking; missing, unverified, or failed receipts MUST hard-reject the candidate with `EXCLUDE_HARD_GATE` (`I-13`, `I-20`).
   - Unknown or missing `evidence_support_tier` values MUST clamp fail-closed to `TIER_0_UNVERIFIED_INTENT`.
   - Any `NaN`, `Inf`, or out-of-range numeric feature or score MUST immediately trigger `RANKER_FALLBACK_TO_BASELINE`.
3. **Atomic `ConflictBundle` Co-Activation (`I-14`)**:
   - Splitting or partially truncating a `ConflictBundle` (e.g., placing one side into `recommend_now` while dropping or excluding contradicting members) is strictly prohibited and MUST fail closed with `ERR_CONFLICT_BUNDLE_SPLIT_FORBIDDEN`.
   - **`ConflictSet` Identity Mapping & Member Closure**: Each `ConflictBundle` MUST carry a deterministic `conflict_set_id` mapping 1:1 to its canonical `Conflict Set` (`INT-P1-02`) and a `member_closure_digest` verified against the full `Conflict Set` membership; incomplete or unverified closures MUST fail closed with `ERR_CONFLICT_BUNDLE_SPLIT_FORBIDDEN`.
   - **Over-Budget Whole-Bundle Routing**: If a complete `ConflictBundle` exceeds `context_budget_remaining_tokens`, the runtime MUST route the entire bundle atomically to `require_explicit_recall` whenever conflict severity is `blocking` OR `sufficiency_state in {DEFICIT_REQUIRES_RECALL, SUFFICIENCY_SIGNAL_DEGRADED}` (including when `sufficiency_state == SUFFICIENT`), and MAY route atomically to `recommend_deferred` only when conflict severity is `non-blocking` AND `sufficiency_state in {SUFFICIENT, MARGINAL_BUDGET}`—never emitting a single-sided subset.

## 3. `DeterministicBaselineToLearnedRankerPromotionContract` (`I-22`)

1. A zero-LLM deterministic rule/linear baseline is locked as the permanent fallback floor; all numeric weights, thresholds, and ECE tolerances MUST be labeled `TO_VALIDATE` (`I-22`).
2. **`PromotionCertificate` Mandatory `I-22` Fields**: `model_artifact_digest`, `feature_schema_version`, `calibration_dataset_digest`, `debiased_ece_score` (`TO_VALIDATE`), `brier_score` (`TO_VALIDATE`), `hard_gate_resurrection_count` (MUST equal `0`), `conflict_bundle_atomicity_rate` (MUST equal `1.0`), `issued_at_utc`, `expires_at_utc`, and `issuer_signature`.
3. **Four Mandatory Promotion Gates**: Promoting a learned ranker MUST satisfy all four gates: (a) valid unexpired `issuer_signature` and `feature_schema_version` match, (b) `debiased_ece_score` and `brier_score` within `TO_VALIDATE` tolerance, (c) `hard_gate_resurrection_count == 0`, and (d) `conflict_bundle_atomicity_rate == 1.0`.
4. Any calibration regression, certificate expiry, schema violation, or `NaN`/`Inf`/out-of-range anomaly MUST trigger automatic fail-closed fallback (`RANKER_FALLBACK_TO_BASELINE`).

## 4. `ContextSufficiencySignalContract` (`Owner G -> Owner F`)

1. Signal fields & Owner F Consumption: `context_snapshot_epoch`, `scope_id` (`I-13`), `context_budget_remaining_tokens`, `already_resident_memory_version_refs` (suppresses redundant re-activation thrash), `sufficiency_state` (closed 4-value enum `{SUFFICIENT, MARGINAL_BUDGET, DEFICIT_REQUIRES_RECALL, SUFFICIENCY_SIGNAL_DEGRADED}`), and `eviction_pressure`. Owner F MUST validate `scope_id` and freshness on consumption, falling back fail-closed to `SUFFICIENCY_SIGNAL_DEGRADED` with a conservative budget cap whenever the signal is missing, expired, or scope-mismatched.
2. **`ContextSufficiencySignal` Decision Matrix**:

| Signal Condition | Activation & Admission Action | Over-Budget `ConflictBundle` Routing |
| :--- | :--- | :--- |
| `SUFFICIENT` | Suppress `already_resident_memory_version_refs` re-activation; admit only high-value net-new candidates within `context_budget_remaining_tokens`. | Atomic `require_explicit_recall` (if `blocking`) or `recommend_deferred` (if `non-blocking`) |
| `MARGINAL_BUDGET` | Suppress resident refs; tighten admission under `eviction_pressure` while preserving `I-13`/`I-14`/`I-20`. | Atomic `require_explicit_recall` (if `blocking`) or `recommend_deferred` (if `non-blocking`) |
| `DEFICIT_REQUIRES_RECALL` | Expand bounded recall within safety/budget limits without relaxing hard gates. | Atomic `require_explicit_recall` |
| `SUFFICIENCY_SIGNAL_DEGRADED` (or Missing / Expired / Scope-Mismatch) | Fail closed to `SUFFICIENCY_SIGNAL_DEGRADED` with conservative budget cap (`I-13`/`I-14`/`I-20` intact). | Atomic `require_explicit_recall` |

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR21-04-01` | Stage-1 hard-gate firewall enforces `0` resurrections (`EXCLUDE_HARD_GATE` on missing/failed receipt; `I-13`, `I-20`). |
| `GATE-SR21-04-02` | `ConflictBundle` atomic co-activation equals `1.0`, rejects single-sided splits with `ERR_CONFLICT_BUNDLE_SPLIT_FORBIDDEN`, and routes over-budget bundles atomically (`I-14`). |
| `GATE-SR21-04-03` | `TIER_0_UNVERIFIED_INTENT` is never elevated as verified fact and unknown tiers clamp fail-closed to `TIER_0_UNVERIFIED_INTENT` (`I-06`). |
| `GATE-SR21-04-04` | Learned ranker validates all `PromotionCertificate` `I-22` fields and 4 promotion gates, falling back via `RANKER_FALLBACK_TO_BASELINE` on regression or `NaN`/`Inf`/out-of-range inputs (`I-22`). |
| `GATE-SR21-04-05` | `ContextSufficiencySignal` enforces the 4-state decision matrix, suppresses resident re-activation thrash, and degrades fail-closed to `SUFFICIENCY_SIGNAL_DEGRADED` when absent/stale/mismatched. |
| `GATE-SR21-04-06` | Pure-architecture boundary and `I-23`/`I-24` bilingual parity pass. |
