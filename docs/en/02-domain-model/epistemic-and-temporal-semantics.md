---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "0503980e90b7d7e422513c3205cd3afdc8232a24467341c819cdc240752e2be7"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a mirror that carried no front-matter: records domain, role, status and the canonical source path only (basis, the document's own statement: Status: Core distinctions DECIDED). Claims no canonical authority and does not verify semantic parity with the source. Pre-metadata content blob: 17c09d546a0b7d3eec910f3f59d3494af6ce34e5."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/epistemic-and-temporal-semantics.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/epistemic-and-temporal-semantics.md"
---
# Epistemic and Temporal Semantics

- Document ID: DOMAIN-EPISTEMIC-TEMPORAL-001
- Version: 1.0
- Source: [Normative source specification](../../../02-domain-model/epistemic-and-temporal-semantics.md)
- Source revision: 601213f4d6b4c81f66654a4c682653e775d9d9ed
- Chinese counterpart: [认知与时间语义](../../zh-CN/02-domain-model/epistemic-and-temporal-semantics.md)
- Status: Core distinctions DECIDED; `TimeValue` normalization, irreversible `Claim` retraction/reinstatement, GRADE `strength_tier`, and four-axis `ConfidenceRecord` calibration contracts converged under `COG-20261209-01` (Issue `#3197`, pending approval and separate runtime verification)
- Owner: Memory Domain Model (MB-01; Owner B)
- Linked Invariants & Authority Records: `I-01`, `I-05`, `I-14`, `I-15`, `I-23`, `I-24`; `OWNER-DECISION-FACT-RETRACTION-001`

## 1. Purpose and boundary

Brain must retain assertions without overstating certainty and distinguish when an event happened from when Brain learned or recorded it. This document defines semantic fields, transition constraints, and falsifiable contract gates, not model calibration algorithms, verification algorithms, or query ranking.

This specification preserves the existing `EvidenceLink` / `Claim` / `Fact` authority boundaries and Owner B's decision authority. It defines normative domain contracts and CI gate criteria only; it does not authorize Rust implementation in `crates/**` and does not assert runtime conformance until separately implemented and verified.

## 2. Epistemic status

**DECIDED:** Epistemic Status answers “what is the basis and standing of this proposition?” It is independent of Memory lifecycle.

| Status | Meaning | Minimum basis |
|---|---|---|
| Observed | Directly captured observation of a state or occurrence | Observer/sensor/Adapter identity, scope, observation time or explicit unknown |
| Reported | A source asserts the proposition; Brain has not independently verified it | Identified reporting source and source Evidence |
| Inferred | Derived from premises by a declared process | Parent Claims/Evidence, method reference, derivation time |
| Verified | Passed a declared verification procedure or authoritative attestation | Verification method, verifier/source, Evidence, verification time |
| Disputed | Materially incompatible Claims or Evidence positions remain unresolved | Conflict record or references to incompatible positions |
| Retracted | Prior assertion withdrawn by authorized source/process or invalidated | Reason, actor/authority, time, preserved prior assertion |

This is not a linear confidence ladder. Observed can be disputed; Reported can later be Verified; Inferred can be retracted. Verified does not mean eternally true.

```mermaid
stateDiagram-v2
 [*] --> Observed
 [*] --> Reported
 [*] --> Inferred
 Observed --> Verified: verification evidence
 Reported --> Verified: independent verification
 Inferred --> Verified: verification procedure
 Observed --> Disputed: conflict discovered
 Reported --> Disputed: conflict discovered
 Inferred --> Disputed: conflict discovered
 Verified --> Disputed: counter-evidence
 Disputed --> Verified: explicit resolution
 Disputed --> Retracted: authorized withdrawal
 Observed --> Retracted: source correction
 Reported --> Retracted: reporter withdraws
 Inferred --> Retracted: invalid derivation
 Verified --> Retracted: verification invalidated
```

### 2.1 Irreversible Retraction and Append-Only Reinstatement (`COG-20261209-01`)

**DECIDED:** Transitions are append-only status revisions/events. `Retracted` is terminal and irreversible on the retracted `ClaimRevision` and its retraction event:

1. **Append-only immutability:** A `Retracted` status transition and its underlying `ClaimRevision` MUST NOT be mutated, overwritten, or deleted in place.
2. **Explicit `ReinstatementLink`:** Reinstatement MUST be represented exclusively by appending a new `ReinstatementLink` referencing the immutable retraction record (and, when asserting renewed proposition standing from `t3` onward, a new superseding `Claim` / `ClaimRevision`), never by mutating or deleting the original retraction.
3. **Mandatory relation type:** Every `ReinstatementLink` MUST carry the relation `SUPERSEDES_RETRACTION`.
4. **Authority monotonicity:** The authority level of the actor or governance decision issuing a `ReinstatementLink` MUST be greater than or equal to (`>=`) the authority level of the original retraction; lower-authority reinstatement attempts MUST be rejected.
5. **No `FactOutcome::Revoked` auto-resurrection:** Consistent with `OWNER-DECISION-FACT-RETRACTION-001`, appending a `ReinstatementLink` MUST NOT automatically resurrect any `Fact` whose successor `FactRevision` carries `FactOutcome::Revoked`. Re-establishing a Fact requires a separate, explicitly authorized `Resolution` and independent `Attestation`.
6. **No `[t2, t3)` temporal bleed:** If a Claim is retracted at `t2` and reinstated via a `ReinstatementLink` at `t3` (`t3 >= t2`), the retracted interval `[t2, t3)` MUST NOT be treated as active or retroactively restored. Bitemporal and as-of queries evaluated within `[t2, t3)` MUST observe the retracted state.
7. **Deterministic replay:** Full event and provenance history MUST be preserved so replaying the append-only event stream deterministically reproduces the retraction, the inactive `[t2, t3)` window, and any post-`t3` reinstatement.

## 3. Intent, plan, prediction, and outcome

**DECIDED:** Intent, plan, goal, prediction, pending action, and hypothetical are prospective/modal statements. They cannot be promoted to completed Events or Verified Claims without outcome Evidence.

- planned: desired future action; execution not implied.
- pending: submitted/awaiting result; outcome unknown.
- predicted: forecast, not observation.
- attempted: action attempted; success not implied.
- outcome: captured result; interpretation still requires evidence.
- observed: captured observation; observer reliability remains separately qualified.

An Agent saying “I will save the world” supports a reported intent/plan, not an Event that the world was saved.

## 4. Confidence, Relevance, Trust, Evidence Strength

| Dimension | Question | Semantics |
|---|---|---|
| Confidence | How strongly does a declared method estimate this Claim is supported? | Claim-level, method- and calibration-qualified |
| Relevance | How useful is this asset for a task now? | Query/context-dependent Runtime estimate |
| Trust | How reliable is a source/actor/channel in a declared domain? | Governance/source assessment |
| Evidence Strength | How directly/materially does a specific Evidence item support or refute a Claim? | Assessment on Claim-Evidence relationship |

Rules:
1. Confidence is not truth and is meaningless without method, scale, and calibration context.
2. Relevance must not change epistemic status.
3. Source Trust does not automatically transfer to every Claim from that source.
4. Evidence Strength is specific to a Claim-Evidence link, not global to Evidence.
5. Copies of one source are not independent corroboration.
6. Missing or uncalibrated confidence MUST remain `null`/unknown and MUST NOT be invented or treated as a calibrated probability.

### 4.1 EvidenceAssessment and GRADE `strength_tier` Contract (`COG-20261209-01`)

**DECIDED:**
- **Single owner of relationship role:** `EvidenceLink.role` is the sole authoritative field carrying the evidential relationship role (`supporting`, `contradicting`, `contextual`, etc.). `EvidenceAssessment` MUST NOT define or carry a `role` field.
- **Canonical `EvidenceAssessment` fields:** `evidence_link_ref`, `claim_ref`, `evidence_ref`, `strength_tier`, `method_ref`, `assessed_at`.
- **Closed four-level GRADE enum:** `strength_tier` MUST be normalized to exactly `HIGH | MODERATE | LOW | INSUFFICIENT`. A fifth tier, free-form label, or implicit alias MUST NOT be accepted.

### 4.2 Four-Axis `ConfidenceRecord` and Probability Calibration Contract (`COG-20261209-01`)

**DECIDED:**
- **Four orthogonal axes:** Evidence strength (`EvidenceAssessment.strength_tier`), epistemic confidence (`ConfidenceRecord.raw_score` / method-scoped estimate), temporal certainty (`TimeValue.certainty`), and calibration status (`ConfidenceRecord.calibration_status`) MUST remain separate dimensions; implementations MUST NOT collapse them into a single composite score.
- **Canonical `ConfidenceRecord` fields:** `raw_score`, `scale`, `method_ref`, `calibration_population`, `calibration_status` (`CALIBRATED | UNCALIBRATED | STALE | UNKNOWN`), `calibrated_probability` (`float | null`), `assessed_at`.
- **Calibration probability invariant:** `calibrated_probability` MUST be `null` whenever `calibration_status != CALIBRATED`.
- **Calibrated domain bound:** A non-null `calibrated_probability` MUST be permitted only when `calibration_status == CALIBRATED`, MUST be finite (neither `NaN` nor `±Infinity`), and MUST lie in the closed interval `[0, 1]`.

Numeric aggregation formulas across multiple assessments remain OPEN.

## 5. Temporal model

The minimum axes are:
- **Event Time:** when the represented occurrence happened.
- **Recorded At:** when Brain durably recorded the information.
- **Valid Time:** interval during which a Claim or Relation is asserted to hold.

Do not substitute one for another.

### Event Time
May be unknown, approximate, or source-reported. Retain source timezone/precision where relevant and normalize separately. An inferred time must carry method and uncertainty.

### Recorded At
Assigned by Brain at durable acceptance; immutable. Replay preserves original Recorded At and adds replay metadata.

### Valid Time
Qualifies when a proposition holds. Default interval is half-open `[from, to)`:
- both known: finite interval;
- only from: open-ended;
- only to: start unknown;
- neither: unknown/not specified, not “all time”.

Point-in-time assertions need explicit point semantics; do not invent duration.

**CANDIDATE:** retain canonical version commit time as a fourth operational/transaction-time axis for queries such as “what did Brain believe at T?”. This differs from Event Time and Valid Time.

## 6. Bitemporal history and uncertain time

**DECIDED:** Preserve valid-time history and record-time history separately. A newer report must not erase the historical validity of an older claim.

Example: information recorded on 2026-04-01 says a device has been in Room A since 2026-03-10. Event/effective time is 2026-03-10, Recorded At is 2026-04-01, and Valid Time begins 2026-03-10.

### 6.1 Normalized `TimeValue` Representation (`COG-20261209-01`)

**DECIDED:** Uncertain or fuzzy temporal expressions (such as “early May”, “around 3pm”, or “last winter”) MUST preserve `source_text` and avoid false precision. A normalized `TimeValue` MUST carry four explicit temporal endpoints plus boundary, timezone, and certainty metadata:

| Field | Type / Values | Semantics |
|---|---|---|
| `start_lower` | `timestamp \| null` | Earliest possible start instant (`null` = unknown / `-∞`) |
| `start_upper` | `timestamp \| null` | Latest possible start instant (`null` = unknown) |
| `end_lower` | `timestamp \| null` | Earliest possible end instant (`null` = unknown) |
| `end_upper` | `timestamp \| null` | Latest possible end instant (`null` = unknown / `+∞`) |
| `start_inclusive` | `bool` (default `true`) | Whether the start boundary is closed (`[`) or open (`(`) |
| `end_inclusive` | `bool` (default `false`) | Whether the end boundary is closed (`]`) or open (`)`) |
| `precision` | `enum` (`INSTANT \| SECOND \| MINUTE \| HOUR \| DAY \| MONTH \| SEASON \| YEAR \| UNKNOWN`) | Declared granularity without fabricating finer precision |
| `timezone_mode` | `enum` (`EXPLICIT_OFFSET \| IANA_TZ \| FLOATING_UNKNOWN`) | Timezone qualification mode |
| `timezone` | `string \| null` | Explicit offset or IANA zone; `null` when `FLOATING_UNKNOWN` |
| `certainty` | `enum` (`EXACT \| APPROXIMATE \| INFERRED \| UNKNOWN`) | Temporal certainty axis (separate from epistemic confidence) |
| `source_text` | `string` | Verbatim source temporal phrase |

**Endpoint ordering and validation rules:**
1. Whenever both endpoints in a pair are known, a valid `TimeValue` MUST satisfy: `start_lower <= start_upper`, `end_lower <= end_upper`, `start_lower <= end_lower`, `start_upper <= end_upper`, and `start_lower <= end_upper`.
2. When `start_lower == end_upper` (both known), the `TimeValue` is valid only as a point-in-time assertion with `start_inclusive == true` and `end_inclusive == true`; a degenerate open/half-open interval such as `[t, t)` MUST be rejected as invalid.
3. Any inverted or invalid endpoint order MUST fail validation deterministically and MUST NOT be silently swapped or coerced.

**`FLOATING_UNKNOWN` bounded timezone uncertainty:**
- When `timezone_mode == FLOATING_UNKNOWN`, normalization MUST NOT silently coerce the timestamp to UTC or to a single point instant.
- Normalization MUST bound timezone uncertainty explicitly to `±14` hours around the floating wall-clock bounds when projecting onto the UTC comparison axis: effective lower endpoints shift by `-14h` (`effective_start_lower = start_lower - 14h`, `effective_end_lower = end_lower - 14h`) and effective upper endpoints shift by `+14h` (`effective_start_upper = start_upper + 14h`, `effective_end_upper = end_upper + 14h`), while preserving `source_text` and `timezone_mode = FLOATING_UNKNOWN`.

### 6.2 Symbolic `evaluate_temporal_overlap(A, B)` Contract (`COG-20261209-01`)

**DECIDED:** Temporal overlap evaluation MUST operate symbolically over the effective (timezone-bounded) four-endpoint representation of `A` and `B` and return a deterministic value from `{DEFINITELY_OVERLAPPING, DEFINITELY_DISJOINT, POSSIBLY_OVERLAPPING, INVALID_INPUT}`:

1. **Invalid input:** If either `A` or `B` violates the endpoint ordering or degenerate-boundary rules above, `evaluate_temporal_overlap(A, B)` MUST return `INVALID_INPUT`.
2. **`DEFINITELY_DISJOINT`:** Returned if and only if the maximum possible extents `[start_lower, end_upper]` of `A` and `B` cannot intersect:
   - `A.end_upper` and `B.start_lower` are both known AND (`A.end_upper < B.start_lower` OR (`A.end_upper == B.start_lower` AND NOT (`A.end_inclusive` AND `B.start_inclusive`))), OR
   - `B.end_upper` and `A.start_lower` are both known AND (`B.end_upper < A.start_lower` OR (`B.end_upper == A.start_lower` AND NOT (`B.end_inclusive` AND `A.start_inclusive`))).
   - In particular, adjacent half-open intervals `[t1, t2)` and `[t2, t3)` share boundary `t2` with `A.end_inclusive == false` and therefore evaluate deterministically to `DEFINITELY_DISJOINT`, whereas closed intervals `[t1, t2]` and `[t2, t3]` share `t2` with both boundaries inclusive and evaluate to `DEFINITELY_OVERLAPPING`.
3. **`DEFINITELY_OVERLAPPING`:** Returned if and only if every admissible realization of `A` and `B` MUST share at least one instant — i.e., `A` and `B` each have a non-empty guaranteed core `[start_upper, end_lower]` (with known `start_upper`, `end_lower`) and those guaranteed cores intersect:
   - (`A.start_upper < B.end_lower` OR (`A.start_upper == B.end_lower` AND `A.start_inclusive` AND `B.end_inclusive`)), AND
   - (`B.start_upper < A.end_lower` OR (`B.start_upper == A.end_lower` AND `B.start_inclusive` AND `A.end_inclusive`)).
4. **`POSSIBLY_OVERLAPPING`:** Returned for all remaining valid inputs, including inputs with unknown (`null`) endpoints where neither disjointness nor guaranteed core intersection is provable, and inputs whose uncertainty or `±14h` `FLOATING_UNKNOWN` envelopes overlap without guaranteed core intersection. Unknown bounds MUST NOT be collapsed to `DEFINITELY_OVERLAPPING` or `DEFINITELY_DISJOINT`.

## 7. Conflict and temporal coexistence

Apparently contradictory Claims may both be valid if subject, predicate, scope, environment, modality, or Valid Time differs. Conflict detection compares canonical subject, predicate/polarity, object value, scope/environment, symbolic `evaluate_temporal_overlap` on Valid Time, epistemic status/Evidence, and modality.

Only semantically incompatible claims in compatible scopes and non-disjoint time windows (`DEFINITELY_OVERLAPPING` or `POSSIBLY_OVERLAPPING`, preserving the overlap classification) are conflict candidates. Same Agent in two different Environment Scopes is not a conflict by default.

## 8. Inputs, outputs, workflow

Inputs: source Events/Evidence, candidate Claims, time expressions, scopes, method/actor metadata. Outputs: normalized `TimeValue` records, epistemic qualification, `EvidenceAssessment` and `ConfidenceRecord` payloads, validation issues, and explicit uncertainty.

Workflow:
1. Preserve source time expression and attribution.
2. Normalize only what evidence supports; apply `±14h` uncertainty bounds for `FLOATING_UNKNOWN` rather than coercing to UTC.
3. Assign Recorded At on durable acceptance.
4. Derive Event Time with provenance and uncertainty.
5. Assign Valid Time only when assertion supports it.
6. Assign epistemic status from evidence/process, not similarity.
7. Distinguish temporal coexistence from genuine conflict via `evaluate_temporal_overlap`.
8. Emit qualified Claim, `EvidenceAssessment` (without `role`, with GRADE `strength_tier`), `ConfidenceRecord` (with null `calibrated_probability` outside `CALIBRATED`), and provenance.

## 9. State, concurrency, and recovery

Epistemic changes are append-only revisions/events. Concurrent verification, retraction, reinstatement, and dispute operations require expected Claim/version; stale operations are rejected. Replay is deterministic for source-derived times and append-only retraction/reinstatement histories. Model-assisted inference retains model/method version and input digest.

If time parsing fails, preserve source text and mark normalized time unknown. If Evidence is unavailable, do not fabricate verification. Failure to assess confidence does not block storing a Reported Claim, provided `calibration_status` is non-`CALIBRATED` and `calibrated_probability` is `null`.

## 10. Security and performance

Time metadata can expose routines and location patterns; apply scope and permission rules. Temporal indexes must be scope-filtered before return.

**TO_VALIDATE:** Measure temporal query latency, conflict detection cost, normalization errors on approximate/relative/timezone-bearing expressions, false-conflict and missed-conflict rates separately.

## 11. Acceptance tests and falsifiable CI gates

Core behavioral expectations:
- Reported intent never becomes an outcome through ingestion alone.
- Verified requires method and Evidence.
- Disputed preserves incompatible positions.
- Retraction preserves historical assertion and authority/reason.
- Event Time and Recorded At may differ and remain queryable.
- Valid Time changes preserve history.
- Unknown time is not timeless validity.
- Different Environment Scopes do not conflict by default.
- Relevance updates do not change epistemic status.
- Confidence without method/scale is rejected or marked uncalibrated with `calibrated_probability = null`.

### Falsifiable CI Gates (`COG-20261209-01`)

All three gates below MUST fail on a deliberate counterexample and pass on the conforming contract:

- **GATE-EPI-01 — Schema and field ownership:** schema/contract tests reject `EvidenceAssessment.role`, reject non-GRADE `strength_tier` values (anything outside `HIGH | MODERATE | LOW | INSUFFICIENT`), and enforce `EvidenceLink.role` as the sole evidential relationship role field.
- **GATE-EPI-02 — Temporal algebra:** deterministic boundary/property tests cover all four `TimeValue` endpoints (`start_lower`, `start_upper`, `end_lower`, `end_upper`), `±14h` `FLOATING_UNKNOWN` timezone uncertainty (rejecting silent UTC or point coercion), open/closed boundary equality, unknown bounds, endpoint inversion (`INVALID_INPUT`), and symbolic `evaluate_temporal_overlap` outcomes (`DEFINITELY_OVERLAPPING`, `DEFINITELY_DISJOINT`, `POSSIBLY_OVERLAPPING`, `INVALID_INPUT`).
- **GATE-EPI-03 — Append-only event semantics:** replay tests prove original retraction immutability, required `SUPERSEDES_RETRACTION` relation on `ReinstatementLink`, authority monotonicity (`reinstatement_authority >= retraction_authority`), no `FactOutcome::Revoked` auto-resurrection (`OWNER-DECISION-FACT-RETRACTION-001`), no `[t2, t3)` temporal bleed, and `calibrated_probability = null` whenever `calibration_status != CALIBRATED` (and finite in `[0, 1]` only when `CALIBRATED`).

## 12. Open decisions and interfaces

- **CONVERGED (`COG-20261209-01`, pending approval & separate runtime verification):** `TimeValue` four-endpoint & `±14h` `FLOATING_UNKNOWN` contract, symbolic `evaluate_temporal_overlap`, irreversible `Retracted` + append-only `ReinstatementLink` (`SUPERSEDES_RETRACTION`), `EvidenceAssessment` field ownership & GRADE `strength_tier`, and four-axis `ConfidenceRecord` calibration contract.
- **CANDIDATE:** bitemporal query contract: valid at T, known by T2.
- **TO_VALIDATE:** confidence calibration algorithms, multi-assessment aggregation formulas, Evidence Strength rubric, source Trust maintenance, and separate runtime implementation/conformance verification in `crates/**`.
- Compiler supplies modality, source type, derivation method, and time provenance.
- Lifecycle Manager preserves immutable Claim history.
- Runtime treats Relevance as task-dependent, not canonical truth.
