---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative architecture contract for Issue #3197 (COG-20261209-01); runtime implementation and CI conformance are tracked separately."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Epistemic TimeValue four-endpoint algebra, irreversible Claim retraction/reinstatement, GRADE strength_tier, and four-axis ConfidenceRecord calibration contract (COG-20261209-01)"
    canonical_scope_id: "domain-model/epistemic-timevalue-retraction-calibration"
    canonical_scope_keywords:
      - epistemic-semantics
      - timevalue-algebra
      - claim-retraction
      - reinstatement-link
      - four-axis-calibration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/epistemic-timevalue-retraction-calibration-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/epistemic-timevalue-retraction-calibration-contract.md"
---

# Epistemic TimeValue, Irreversible Claim Retraction/Reinstatement, and Four-Axis Calibration Contract (`COG-20261209-01`)

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [Normative source specification](../../../02-domain-model/epistemic-timevalue-retraction-calibration-contract.md)
- Source revision: 020ca2852cd55810af6e37a2ac9e5a15bff5d90a
- Scope: pure architecture specification for Issue `#3197` (`COG-20261209-01`), complementing `02-domain-model/epistemic-and-temporal-semantics.md`; no Rust implementation or runtime conformance is claimed.
- Linked Invariants & Authority: `I-01`, `I-05`, `I-14`, `I-15`, `I-23`, `I-24`; `OWNER-DECISION-FACT-RETRACTION-001` (preserves Owner B authority boundaries).

## 1. Evidence Assessment and GRADE Strength Tier

1. **Single Field Ownership for Role**: `EvidenceLink.role` is the sole normative carrier of the evidence relationship role. `EvidenceAssessment` MUST NOT declare, accept, or serialize a duplicate `role` field.
2. **Closed Four-Level GRADE Enum**: `EvidenceAssessment.strength_tier` MUST take exactly one of `HIGH | MODERATE | LOW | INSUFFICIENT`. Implementations MUST reject any fifth tier, numeric alias, or implicit default.

## 2. `TimeValue` Four-Endpoint Model and Symbolic Overlap Algebra

1. **Four Explicit Endpoints**: Every `TimeValue` interval MUST be represented by four explicit endpoints `(start_lower, start_upper, end_lower, end_upper)` with explicit open/closed boundary flags `(start_inclusive, end_inclusive)` and timezone kind.
2. **Endpoint Ordering Rules**: A valid `TimeValue` MUST satisfy `start_lower <= start_upper`, `end_lower <= end_upper`, and `start_lower <= end_upper` whenever endpoints are known. Any endpoint inversion MUST evaluate deterministically to `INVALID_ENDPOINT_ORDER`.
3. **`FLOATING_UNKNOWN` Bounded Timezone Uncertainty**: When timezone kind is `FLOATING_UNKNOWN`, validators MUST expand temporal uncertainty by `±14 hours` (`[-14h, +14h]`) and MUST NOT silently coerce `FLOATING_UNKNOWN` to UTC or collapse it into a point timestamp.
4. **Symbolic `evaluate_temporal_overlap(a, b)`**: Overlap evaluation MUST operate symbolically over the four endpoints and return a deterministic outcome in `{OVERLAP, DISJOINT, INDETERMINATE, INVALID_ENDPOINT_ORDER}`:
   - Inverted endpoints return `INVALID_ENDPOINT_ORDER`.
   - `a.end_upper < b.start_lower` or `b.end_upper < a.start_lower` (or boundary equality with at least one open endpoint) returns `DISJOINT`.
   - `a.start_upper <= b.end_lower` and `b.start_upper <= a.end_lower` (respecting closed boundary equality) returns `OVERLAP`.
   - Unknown bounds or `±14h` floating envelopes preventing proof of separation or intersection return `INDETERMINATE`.

## 3. Irreversible Claim Retraction and Append-Only Reinstatement

1. **Append-Only Irreversibility**: `Retracted` is irreversible and append-only. Systems MUST NOT mutate, delete, or overwrite the original retraction record.
2. **`ReinstatementLink` Requirements**: Reinstatement MUST append a new `ReinstatementLink` with relation `SUPERSEDES_RETRACTION` and authority level `>=` the original retraction authority; lower-authority attempts MUST be rejected.
3. **No Auto-Resurrection**: Reinstatement MUST NOT automatically resurrect `FactOutcome::Revoked`.
4. **No `[t2, t3)` Temporal Bleed**: Reinstating a `Claim` at `t3` after retraction at `t2` (`t3 > t2`) MUST NOT cause `[t2, t3)` to be treated as active; deterministic replay MUST preserve full provenance history.

## 4. Four-Axis `ConfidenceRecord` Calibration Contract

1. **Strict Calibration Gate**: `ConfidenceRecord.calibrated_probability` MUST be `null` whenever `calibration_status != CALIBRATED`.
2. **Domain of Calibrated Values**: A non-null `calibrated_probability` is permitted only for `CALIBRATED` and MUST be finite in `[0.0, 1.0]`.
3. **Four-Axis Separation**: Evidence strength (`strength_tier`), epistemic confidence, temporal certainty, and `calibration_status` MUST remain separate dimensions and MUST NOT be collapsed into a single score.

## 5. Falsifiable Acceptance and CI Gate Matrix

| Gate ID | Normative Target | Pass Condition | Deliberate Counterexample (MUST Fail) |
| --- | --- | --- | --- |
| `GATE-EPI-01` | Schema & field ownership | Only `EvidenceLink.role`; GRADE `strength_tier` in `{HIGH, MODERATE, LOW, INSUFFICIENT}` | `EvidenceAssessment.role` present or `strength_tier: "VERY_LOW"` |
| `GATE-EPI-02` | Temporal algebra | Four endpoints valid, `FLOATING_UNKNOWN` `±14h`, deterministic symbolic overlap | Coercing `FLOATING_UNKNOWN` to UTC or `start_lower > start_upper` |
| `GATE-EPI-03` | Append-only semantics & calibration | Immutable retraction, `SUPERSEDES_RETRACTION`, authority `>=`, no `FactOutcome::Revoked` resurrection, no `[t2, t3)` bleed, `null` probability unless `CALIBRATED` | In-place retraction edit, lower-authority reinstatement, `[t2, t3)` bleed, or non-null probability when `UNCALIBRATED` |
