# Epistemic Calibration, Reinstatement, and Bitemporal Query Contract (CM18-02)

- Source: [`02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md`](../../../02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md)
- Source revision: 74d8f09521995ee550b500a7a4337fc1c0851eae

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3657` (`CM18-02`, Owner B).
- **Stage 1 Scope**: Normative standalone contract for method-qualified epistemic confidence calibration, append-only claim reinstatement lineage, and four-axis bitemporal query semantics.
- **Explicit Non-Overlap**: Delegates fuzzy temporal intervals and 3-valued Allen algebra to `CM17-01 (#3536)`; delegates cryptographic erasure and anti-resurrection proofs to `SEC19-06 (#3586)`.
- **Governing Invariants**: `I-04`, `I-05`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated statistical and window thresholds are tagged `[TO_VALIDATE]`.

## 2. MethodQualifiedConfidenceCalibrationContractV1
1. **Score & Method Qualification**:
   - Every epistemic score carries `raw_score`, `calibrated_value` (MUST be `null` unless `calibration_status == CALIBRATED`), `scale` (`PROBABILITY_0_1 | LOG_ODDS | ORDINAL_TIER | UNBOUNDED_SCORE`), `method_ref`, and `calibration_population`.
   - `calibration_status` transitions across `CALIBRATED | UNCALIBRATED_RAW | STALE_DRIFT | INSUFFICIENT_SAMPLES`.
2. **Statistical Qualification Thresholds**:
   - `calibration_sample_size >= 500 [TO_VALIDATE]`.
   - `ece <= 0.05 [TO_VALIDATE]` (high-risk domains `<= 0.02 [TO_VALIDATE]`).
   - `mce <= 0.10 [TO_VALIDATE]`; `brier_score <= 0.15 [TO_VALIDATE]`.
   - `valid_until <= 90d [TO_VALIDATE]` from calibration timestamp.
3. **Cross-Method Aggregation Ban**:
   - `aggregation_compatibility_key = hash(scale, method_ref, calibration_population)`.
   - Combining or averaging scores with differing `aggregation_compatibility_key` values MUST fail closed.

## 3. AppendOnlyClaimReinstatementLineageV1
1. **Append-Only Reinstatement**:
   - In-place mutation or resurrection of a retracted claim is strictly forbidden.
   - Reinstatement MUST create a new claim with `reinstated_claim_id != prior_retracted_claim_id`, linked via `REINSTATES_AFTER_RETRACTION`.
2. **Evidence, Reassessment, and Forget-Fence Clearance**:
   - Reinstatement MUST attach non-empty `new_evidence_refs`, a fresh `reassessed_confidence_ref`, and a verified `forget_fence_clearance_ref`.
   - `max_reinstatement_hops <= 3 [TO_VALIDATE]` along any lineage chain; cycles MUST be rejected fail-closed.

## 4. FourAxisBitemporalQueryContractV1
1. **Four Orthogonal Axes**:
   - `event_time`, `valid_time`, `recorded_time`, and `transaction_time` MUST never be conflated; all intervals use half-open `[start, end)` semantics.
2. **Bitemporal As-Of Query Formula**:
   - `B(T1, T2)` selects claims where `valid_time` contains `T1` (`valid_start <= T1 < valid_end`) and `transaction_time` contains `T2` (`tx_start <= T2 < tx_end`), with `T2 <= current_tx_now + clock_skew_tolerance_ms`.
   - Future `transaction_time` queries beyond `clock_skew_tolerance_ms: 5000 [TO_VALIDATE]` MUST fail closed.

## 5. Normative Error Codes
- `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED`: Non-`CALIBRATED` score presented where calibrated probability is required, or non-null `calibrated_value` when uncalibrated.
- `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`: Aggregation attempted across mismatched `aggregation_compatibility_key`.
- `ERR_EPI_TEMP_CALIBRATION_STALE_OR_UNDERPOWERED`: Calibration expired (`valid_until`), sample size `< 500`, or ECE/MCE/Brier threshold exceeded.
- `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`: Attempt to mutate or un-retract an existing claim ID in place.
- `ERR_EPI_TEMP_REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`: Reinstatement introduces a lineage cycle or exceeds `max_reinstatement_hops`.
- `ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED`: Missing or failed `forget_fence_clearance_ref`.
- `ERR_EPI_TEMP_FUTURE_TX_TIME_FORBIDDEN`: Query specifies `transaction_time` beyond allowed clock skew.
- `ERR_EPI_TEMP_AXIS_CONFLATION_DETECTED`: Predicate conflates distinct temporal axes.

## 6. Verification Gates
- `GATE-CM18-02-01`: `calibrated_value` nullability and ECE/MCE/Brier/sample-size/`valid_until` enforcement tests.
- `GATE-CM18-02-02`: `aggregation_compatibility_key` mismatch fail-closed rejection tests.
- `GATE-CM18-02-03`: Append-only `REINSTATES_AFTER_RETRACTION` lineage and in-place mutation rejection tests.
- `GATE-CM18-02-04`: `forget_fence_clearance_ref` and `max_reinstatement_hops` cycle/depth guard tests.
- `GATE-CM18-02-05`: Half-open `[start, end)` `B(T1, T2)` bitemporal query evaluation tests.
- `GATE-CM18-02-06`: Future `transaction_time` (`clock_skew_tolerance_ms`) and axis-conflation fail-closed tests.
