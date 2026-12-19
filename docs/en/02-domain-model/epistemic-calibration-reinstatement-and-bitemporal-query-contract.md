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
        - "Issue #3657 (CM18-02): English mirror of epistemic calibration, reinstatement, and bitemporal query contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3657 (CM18-02); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Method-qualified epistemic confidence calibration, non-destructive reinstatement, and four-axis bitemporal query contract"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
  steward: "Architecture Governance"
---

# Epistemic Calibration, Reinstatement, and Bitemporal Query Contract (CM18-02)

- Source: [`02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md`](../../../02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md)
- Source revision: cbaf48447b495f357c1cf4ee873ba2acaa417a4d

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3657` (`CM18-02`), primary owner **Owner B (Domain Model)**; co-signers `Owner A, D, E, F, G, I`.
- **Stage 1 Scope**: Standalone normative contract closing four epistemic and audit failure modes identified in `02-domain-model/epistemic-and-temporal-semantics.md`: raw uncalibrated scores treated as probabilities, in-place un-retraction destroying audit lineage, four-axis temporal conflation polluting historical views, and blind cross-method score aggregation masking conflict.
- **Stage 2 Follow-Up**: Minimal cross-links into `02-domain-model/epistemic-and-temporal-semantics.md` and `02-domain-model/core-entities.md` after overlapping PRs merge.
- **Explicit Non-Overlap**: Fuzzy temporal interval algebra and 3-valued Allen logic are delegated to `CM17-01 (#3536)`; cryptographic erasure and anti-resurrection security proofs are delegated to `SEC19-06 (#3586)`. Zero `crates/**` modifications and strictly within `I-01..I-24`.
- **Governing Invariants**: `I-04`, `I-05`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`; aligned with `COG-20261209-01` (`OWNER-DECISION-FACT-RETRACTION-001`, authority monotonicity, no `[t2, t3)` bleed).
- **Empirical Threshold Rule**: All unmeasured statistical thresholds and window caps are explicitly tagged `[TO_VALIDATE]` pending reproducible empirical measurement (`I-22` empirical-measurement discipline).

## 2. MethodQualifiedConfidenceCalibrationContractV1
1. **Score and Method Qualification**:
   - Every confidence record MUST carry `raw_score`, `calibrated_value`, `scale` (`PROBABILITY_0_1 | LOG_ODDS | ORDINAL_TIER | UNBOUNDED_SCORE`), `method_ref`, `calibration_population`, and `calibration_status` (`CALIBRATED | UNCALIBRATED_RAW | STALE_DRIFT | INSUFFICIENT_SAMPLES`).
   - `calibrated_value` MUST be `null` whenever `calibration_status != CALIBRATED`; when `CALIBRATED`, it MUST be finite and in `[0, 1]`. Raw LLM logits or self-rated scores MUST NOT be written into `calibrated_value` or `confidence.value` as calibrated probabilities.
   - **Normative Mapping to `COG-20261209-01` (`02-domain-model/epistemic-and-temporal-semantics.md` §4.2)**: `calibrated_value` corresponds 1:1 to `ConfidenceRecord.calibrated_probability`. `ConfidenceRecord.calibration_status` MUST persist the canonical 4-value enum (`CALIBRATED | UNCALIBRATED | STALE | UNKNOWN`) while the companion `MethodQualifiedConfidenceCalibrationContractV1` record retains its finer contract status (`CALIBRATED | UNCALIBRATED_RAW | STALE_DRIFT | INSUFFICIENT_SAMPLES`) projected deterministically and totally onto `ConfidenceRecord.calibration_status` as: `CALIBRATED -> CALIBRATED`, `UNCALIBRATED_RAW -> UNCALIBRATED`, `STALE_DRIFT -> STALE`, and `INSUFFICIENT_SAMPLES -> UNCALIBRATED` (canonical `UNKNOWN` is reserved for records missing a valid contract status or failing provenance verification and MUST NOT be promoted to `CALIBRATED`). Any unrecognized, missing, or invalid status value in either enum MUST fail closed with `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED` while preserving `calibrated_value == null` / `ConfidenceRecord.calibrated_probability == null` whenever `calibration_status != CALIBRATED`.
2. **Statistical Qualification Thresholds and Validity Window**:
   - `calibration_sample_size >= 500 [TO_VALIDATE]`.
   - `ece <= 0.05 [TO_VALIDATE]` (high-risk domains `<= 0.02 [TO_VALIDATE]`).
   - `mce <= 0.10 [TO_VALIDATE]`; `brier_score <= 0.15 [TO_VALIDATE]`.
   - `valid_until <= 90d [TO_VALIDATE]` from calibration timestamp.
   - Any uncalibrated, expired, underpowered, or threshold-breaching record entering a probabilistic decision MUST fail closed with `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED` or `ERR_EPI_TEMP_CALIBRATION_STALE_OR_UNDERPOWERED`.
3. **Cross-Method Blind Aggregation Guard**:
   - `aggregation_compatibility_key = hash(scale, method_ref, calibration_population)`.
   - When `distinct(aggregation_compatibility_key) > 1`, arithmetic averaging or blind cross-method aggregation MUST fail closed with `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`.
   - Callers MUST instead pass through a structured per-method evidence vector preserving conflict visibility (`I-04`, `I-14`) or invoke an explicitly registered meta-calibrator.

## 3. AppendOnlyClaimReinstatementLineageV1
1. **Append-Only New Version**:
   - Reinstatement MUST create a new claim version with `reinstated_claim_id != prior_retracted_claim_id`.
   - The prior retracted record permanently remains in immutable terminal state `RETRACTED`; in-place mutation or un-retraction MUST fail closed with `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`.
2. **Mandatory Reinstatement Lineage Fields and `COG-20261209-01` Mapping**:
   - Every `AppendOnlyClaimReinstatementLineageV1` provenance record MUST carry `retraction_record_id`, `lineage_relation: REINSTATES_AFTER_RETRACTION`, `reinstatement_reason_code`, non-empty `new_evidence_refs`, a fresh `reassessed_confidence_ref` (reusing the prior confidence record is forbidden), `authorized_by` (satisfying authority monotonicity `>=` original retraction authority), and a verified `forget_fence_clearance_ref` (attesting the target claim is outside any active ForgetFence domain).
   - **Normative Link Mapping (`02-domain-model/epistemic-and-temporal-semantics.md` §2.1 & `02-domain-model/relationships-and-provenance.md` §2.1)**: This contract preserves the canonical `ReinstatementLink` edge relation registered as `aimba.core.rel/supersedes_retraction` (`semver: 1.0.0`; non-authoritative symbolic label `SUPERSEDES_RETRACTION`) and does not replace it. Each `AppendOnlyClaimReinstatementLineageV1` record with `lineage_relation: REINSTATES_AFTER_RETRACTION` MUST bind 1:1 to a `ReinstatementLink` carrying registered Core Kernel relation `aimba.core.rel/supersedes_retraction` (`1.0.0`) that references the same immutable `retraction_record_id` and superseding `reinstated_claim_id` (bare unversioned `SUPERSEDES_RETRACTION` on writes fails closed per `GATE-DOM-02`). At most one active `ReinstatementLink(aimba.core.rel/supersedes_retraction@1.0.0)` MAY supersede a given `retraction_record_id` (serialized by monotonic `transaction_time` / optimistic concurrency; competing concurrent reinstatements targeting the same `retraction_record_id` MUST fail closed with `ERR_EPI_TEMP_REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`).
3. **Anti-Oscillation, Cycle, and ForgetFence Guards**:
   - Consecutive retraction-reinstatement oscillation depth MUST satisfy `max_reinstatement_hops <= 3 [TO_VALIDATE]`; cycles or depth overflow MUST fail closed with `ERR_EPI_TEMP_REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`.
   - Any reinstatement targeting a ForgetFence-covered domain—or missing/failing `forget_fence_clearance_ref` non-membership verification—MUST unconditionally fail closed with `ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED` (no bypass or override for ForgetFence-covered domains; cryptographic anti-resurrection proofs delegated to `SEC19-06 (#3586)`).
   - Let `t2` be the retraction `transaction_time` of `prior_retracted_claim_id` and `t3` (`t3 > t2`) be the authorized reinstatement `transaction_time` of `reinstated_claim_id`. `reinstated_claim_id` MUST set `tx_from == t3` (never backdated into `[t2, t3)`) and its `valid_time` interval MUST NOT bleed into historical as-of queries during `[t2, t3)`. Reinstatement MUST also preserve `OWNER-DECISION-FACT-RETRACTION-001` (no automatic `FactOutcome::Revoked` resurrection).

## 4. FourAxisBitemporalQueryContractV1
1. **Four Orthogonal Half-Open Time Axes**:
   - `event_time`, `valid_time` (`[valid_from, valid_to)`), `recorded_time`, and `transaction_time` (`[tx_from, tx_to)`) MUST remain strictly distinct; all intervals use half-open `[start, end)` semantics.
   - `transaction_time` is monotonically system-maintained; backdating into the past or specifying future transaction timestamps is forbidden.
2. **Bitemporal Audit Evaluation Semantics**:
   - Historical as-of audit queries evaluate `B(T1, T2) = { c | c.tx_from <= T2 < c.tx_to AND c.valid_from <= T1 < c.valid_to AND NOT RetractedBy(c, T2) }`.
   - `ReinstatementLink(aimba.core.rel/supersedes_retraction@1.0.0)` (symbolic label `SUPERSEDES_RETRACTION`) NEVER clears `RetractedBy(prior_retracted_claim_id, T2)` for `T2 >= t2`: for any `T2` in `[t2, t3)`, `prior_retracted_claim_id` is excluded by `RetractedBy` and `reinstated_claim_id` is excluded by `T2 < reinstated_claim_id.tx_from == t3` (deterministic replay of the retracted state with zero `[t2, t3)` bleed), while for `T2 >= t3`, `B(T1, T2)` observes `reinstated_claim_id` whenever `reinstated_claim_id.valid_from <= T1 < reinstated_claim_id.valid_to` and `NOT RetractedBy(reinstated_claim_id, T2)`.
3. **Anti-Conflation and Watermark Guards**:
   - Substituting `recorded_time` for `known_by_t2` (transaction time) is forbidden (`ERR_EPI_TEMP_AXIS_CONFLATION_DETECTED`); late-arriving writes with `recorded_time < T2 < tx_from` MUST NOT appear in `B(T1, T2)`.
   - Queries with `known_by_t2 > current_tx_watermark` MUST fail closed with `ERR_EPI_TEMP_FUTURE_TX_TIME_FORBIDDEN`.
   - Clock skew diagnostic bound: `clock_skew_tolerance_ms: 5000 [TO_VALIDATE]` (never authorizes querying `known_by_t2 > current_tx_watermark`).

## 5. Normative Fail-Closed Error Codes
- `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED`: Non-`CALIBRATED` score used where calibrated probability is required, or non-null `calibrated_value` when `calibration_status != CALIBRATED`.
- `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`: Aggregation attempted across `distinct(aggregation_compatibility_key) > 1`.
- `ERR_EPI_TEMP_CALIBRATION_STALE_OR_UNDERPOWERED`: Calibration expired (`valid_until`), `calibration_sample_size < 500 [TO_VALIDATE]`, or ECE/MCE/Brier threshold breached.
- `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`: Attempt to mutate or un-retract an existing `RETRACTED` claim ID in place.
- `ERR_EPI_TEMP_REINSTATEMENT_CYCLE_OR_DEPTH_EXCEEDED`: Reinstatement introduces a lineage cycle or exceeds `max_reinstatement_hops <= 3 [TO_VALIDATE]`.
- `ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED`: Reinstatement targets a ForgetFence-covered domain (unconditionally denied) or lacks valid `forget_fence_clearance_ref` non-membership attestation.
- `ERR_EPI_TEMP_FUTURE_TX_TIME_FORBIDDEN`: Query specifies `known_by_t2 > current_tx_watermark` or attempts future `transaction_time` assignment.
- `ERR_EPI_TEMP_AXIS_CONFLATION_DETECTED`: Query or write conflates distinct temporal axes (e.g., substituting `recorded_time` for `known_by_t2`).

## 6. Falsifiable Acceptance Gates (`GATE-CM18-02-01..06`)
- `GATE-CM18-02-01`: Aggregating heterogeneous `method_ref` or `calibration_population` scores MUST return `ERR_EPI_TEMP_CROSS_METHOD_AGGREGATION_FORBIDDEN`.
- `GATE-CM18-02-02`: Uncalibrated, stale, or underpowered records entering probabilistic decisions MUST trigger `ERR_EPI_TEMP_UNCALIBRATED_CONFIDENCE_REJECTED` or `ERR_EPI_TEMP_CALIBRATION_STALE_OR_UNDERPOWERED`.
- `GATE-CM18-02-03`: In-place modification of `RETRACTED` triggers `ERR_EPI_TEMP_INPLACE_REINSTATEMENT_FORBIDDEN`; legal reinstatement MUST create a new claim ID (`reinstated_claim_id != prior_retracted_claim_id`), preserve immutable `RETRACTED` status on the prior record, bind `lineage_relation: REINSTATES_AFTER_RETRACTION` 1:1 to a `ReinstatementLink(aimba.core.rel/supersedes_retraction@1.0.0)` (symbolic label `SUPERSEDES_RETRACTION`; bare unversioned writes fail closed per `GATE-DOM-02`), attach non-empty `new_evidence_refs` and fresh `reassessed_confidence_ref`, enforce hop/cycle guards, unconditionally deny ForgetFence-covered domain reinstatement (`ERR_EPI_TEMP_FORGET_FENCE_REINSTATEMENT_DENIED`), and prove that as-of queries `B(T1, T2)` for any `T2` in `[t2, t3)` observe the retracted state (zero bleed of `reinstated_claim_id`) while `T2 >= t3` observes `reinstated_claim_id` with `prior_retracted_claim_id` permanently `RETRACTED`.
- `GATE-CM18-02-04`: Late write with `recorded_time < T2 < tx_from` MUST NOT appear in `B(T1, T2)`; future `known_by_t2 > current_tx_watermark` triggers `ERR_EPI_TEMP_FUTURE_TX_TIME_FORBIDDEN`; axis conflation triggers `ERR_EPI_TEMP_AXIS_CONFLATION_DETECTED`.
- `GATE-CM18-02-05`: All unmeasured thresholds carry `[TO_VALIDATE]` pending reproducible empirical measurement (`I-22` discipline), strictly `I-01..I-24`, zero `crates/**` modifications.
- `GATE-CM18-02-06`: `docs/{en,zh-CN}/` bilingual mirrors (with exact source revision pointers) and `CM17-01 (#3536)` / `SEC19-06 (#3586)` delegation boundaries are 100% aligned (`I-23`, `I-24`).

## 7. Primary External Standards References
- [Guo et al. (2017) — On Calibration of Modern Neural Networks (PMLR 70)](https://proceedings.mlr.press/v70/guo17a/guo17a.pdf)
- [Gneiting & Raftery (2007) — Strictly Proper Scoring Rules (JASA)](https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf)
- [Brier (1950) — Verification of Forecasts Expressed in Terms of Probability](https://journals.ametsoc.org/view/journals/mwre/78/1/1520-0493_1950_078_0001_vofeit_2_0_co_2.xml)
- [Kulkarni & Michels (2012) — Temporal Features in SQL:2011 (ACM SIGMOD Record)](https://sigmodrecord.org/2012/09/30/temporal-features-in-sql2011/)
- [Time in XTDB — Bitemporality](https://docs.xtdb.com/about/time-in-xtdb.html)
- [Datomic Information Model](https://docs.datomic.com/datomic-overview.html)
- [W3C PROV-O](https://www.w3.org/TR/prov-o/)
<!-- Aimba-Supersedes-Reconciliation: #3971 (57752862f0ec8f6a526a3575615e8c2d487c012e) -->
