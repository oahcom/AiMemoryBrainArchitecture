---
document_metadata:
  domain: "domain-model"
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
        - "Issue #3657 (CM18-02): English mirror of method-qualified confidence calibration, append-only claim reinstatement, and four-axis bitemporal query contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3657 (CM18-02); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Method-qualified confidence calibration with cross-method aggregation guard, append-only claim reinstatement lineage, and four-axis bitemporal query semantics"
    canonical_scope_id: "domain-model/epistemic-calibration-reinstatement-bitemporal-query"
    canonical_scope_keywords:
      - "epistemic-calibration"
      - "append-only-reinstatement"
      - "bitemporal-query"
      - "cm18-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
  steward: "Owner B (Primary: Domain Model), Owner A, Owner D, Owner E, Owner F, Owner G, Owner I"
---

# Method-Qualified Confidence Calibration, Append-Only Claim Reinstatement, and Four-Axis Bitemporal Query Contract (`CM18-02`)

- Source specification: [Canonical root contract](../../../02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md)
- Source revision: 62715acf4db15301b0c56afed416b5a4405c0acf
- Chinese counterpart: [Claim 置信度方法校准、追加式撤回恢复血缘与四轴双时态查询契约](../../zh-CN/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3657` / `CM18-02`; binds to `I-04`, `I-05`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Confidence Calibration & Append-Only Reinstatement

- `MethodQualifiedConfidenceCalibrationContractV1` enforces `calibrated_value: null` unless `CALIBRATED`, `[TO_VALIDATE]` ECE/MCE/Brier/sample/window caps, and `aggregation_compatibility_key` guard against cross-method averaging.
- `AppendOnlyClaimReinstatementLineageV1` requires new `reinstated_claim_id`, immutable `RETRACTED` prior record, fresh evidence/confidence, `max_reinstatement_hops <= 3 [TO_VALIDATE]`, and ForgetFence block.

## 2. Four-Axis Bitemporal Query & Gates (`GATE-CM18-02-01`..`06`)

- Separates `event_time`, `valid_time`, `recorded_time`, and system-monotonic `transaction_time` (`B(T1, T2)` excludes `recorded_time < T2 < tx_from`; rejects future `known_by_t2`); 8 `ERR_EPI_TEMP_*` codes and `GATE-CM18-02-01..06`.
