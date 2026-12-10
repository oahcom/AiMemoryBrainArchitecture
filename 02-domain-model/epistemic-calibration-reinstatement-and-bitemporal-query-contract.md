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
        - "Issue #3657 (CM18-02): MethodQualifiedConfidenceCalibrationContractV1, AppendOnlyClaimReinstatementLineageV1, and FourAxisBitemporalQueryContractV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3657 (CM18-02); runtime conformance remains OPEN/Unverified."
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
    source: null
    en: "docs/en/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
  steward: "Owner B (Primary: Domain Model), Owner A, Owner D, Owner E, Owner F, Owner G, Owner I"
---

# Method-Qualified Confidence Calibration, Append-Only Claim Reinstatement, and Four-Axis Bitemporal Query Contract (`CM18-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3657` / `CM18-02`)
> **Authority & Boundaries**: Complements `02-domain-model/epistemic-and-temporal-semantics.md` and `02-domain-model/core-entities.md` via deferred Stage-2 back-links. Non-overlapping delegation: fuzzy time interval algebra & 3-valued Allen logic (`CM17-01 #3536`), cryptographic anti-resurrection (`SEC19-06 #3586`). Strictly binds to `I-04`, `I-05`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `MethodQualifiedConfidenceCalibrationContractV1` (`I-04`, `I-14`, `I-22`)

- **Fields**: `raw_score`, `calibrated_value` (`null` unless `calibration_status == CALIBRATED`), `scale` (`PROBABILITY_0_1 | LOG_ODDS | ORDINAL_TIER | UNBOUNDED_SCORE`), `method_ref`, `calibration_population`, `calibration_status` (`CALIBRATED | UNCALIBRATED_RAW | STALE_DRIFT | INSUFFICIENT_SAMPLES`).
- **Calibration Bounds (`[TO_VALIDATE]`)**: `calibration_sample_size >= 500`, `ece <= 0.05` (high-risk `<= 0.02`), `mce <= 0.10`, `brier_score <= 0.15`, `valid_until <= 90d`.
- **Cross-Method Aggregation Guard**: `aggregation_compatibility_key = hash(scale, method_ref, calibration_population)`; `distinct(aggregation_compatibility_key) > 1` fails closed with `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`.

## 2. `AppendOnlyClaimReinstatementLineageV1` & `FourAxisBitemporalQueryContractV1` (`I-05`, `I-15`)

- **Append-Only Reinstatement**: Requires `reinstated_claim_id != prior_retracted_claim_id` (prior claim stays immutable terminal `RETRACTED`) with `retraction_record_id`, `lineage_relation: REINSTATES_AFTER_RETRACTION`, `reinstatement_reason_code`, non-empty `new_evidence_refs`, fresh `reassessed_confidence_ref`, `authorized_by`, and `forget_fence_clearance_ref`. In-place edit triggers `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`; `max_reinstatement_hops <= 3 [TO_VALIDATE]`; ForgetFence domain triggers `ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED`.
- **Four Orthogonal Axes (`[start, end)`)**: `event_time`, `valid_time`, `recorded_time`, and system-monotonic `transaction_time` (forbids backdating or future `tx_time`). Audit evaluation: `B(T1, T2) = { c | c.tx_from <= T2 < c.tx_to AND c.valid_from <= T1 < c.valid_to AND NOT RetractedBy(c, T2) }`. Forbids substituting `recorded_time` for `known_by_t2` or `known_by_t2 > current_tx_watermark`; `clock_skew_tolerance_ms: 5000 [TO_VALIDATE]`.
- **8 Fail-Closed Error Codes (`ERR_EPI_TEMP_*`)**: `UNCALIBRATED_CONFIDENCE_REJECTED`, `CROSS_METHOD_AGGREGATION_FORBIDDEN`, `CALIBRATION_STALE_OR_UNDERPOWERED`, `INPLACE_REINSTATEMENT_FORBIDDEN`, `REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`, `FORGET_FENCE_REINSTATEMENT_DENIED`, `FUTURE_TX_TIME_FORBIDDEN`, `AXIS_CONFLATION_DETECTED`.

## 3. Falsifiable Acceptance Gates (`GATE-CM18-02-01`..`06`)

- `GATE-CM18-02-01`: Heterogeneous `method_ref`/`calibration_population` aggregation returns `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`.
- `GATE-CM18-02-02`: Uncalibrated, stale, or underpowered scores entering probabilistic decisions trigger `UNCALIBRATED_CONFIDENCE_REJECTED` / `CALIBRATION_STALE_OR_UNDERPOWERED`.
- `GATE-CM18-02-03`: In-place mutation of `RETRACTED` triggers `INPLACE_REINSTATEMENT_FORBIDDEN`; valid reinstatement mints a new ID preserving prior `RETRACTED` plus new evidence/confidence.
- `GATE-CM18-02-04`: Late-arriving `recorded_time < T2 < tx_from` is excluded from `B(T1, T2)`; future `known_by_t2` triggers `FUTURE_TX_TIME_FORBIDDEN`.
- `GATE-CM18-02-05`: All uncalibrated thresholds carry `[TO_VALIDATE]` (`I-22`); zero `I-25` and zero `crates/**`.
- `GATE-CM18-02-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity and `CM17-01`/`SEC19-06` delegation alignment pass (`I-23`/`I-24`).
