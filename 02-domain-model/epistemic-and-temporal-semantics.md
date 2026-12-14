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
        value: "488d479ee27533423411ff7f31a5de3e317d5d6da080839d9e41362ccc109ff2"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a normative root that carried no front-matter: records domain, role and the status the document states in its own body (Status: Core distinctions DECIDED). Claims no canonical authority (canonical_status stays Non-Canonical) and records no Owner approval. Pre-metadata content blob: 8c03a20db1ed54c90db1d5c4c64f5ea7b1324ed7."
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
    source: null
    en: "docs/en/02-domain-model/epistemic-and-temporal-semantics.md"
    zh-CN: "docs/zh-CN/02-domain-model/epistemic-and-temporal-semantics.md"
---
# Epistemic and Temporal Semantics

**Status:** Core distinctions DECIDED; `TimeValue`, irreversible retraction/reinstatement, GRADE `strength_tier`, and four-axis `ConfidenceRecord` contracts converged under `COG-20261209-01` (Issue `#3197`, pending approval and separate runtime verification).
**Owner:** Memory Domain Model (MB-01; Owner B).
**Content Authority:** For bilingual mirror synchronization, this root file is the single source-revision authority (`docs/en/` and `docs/zh-CN/` mirrors are structurally equivalent translations/views, not competing specifications); formal `GOV-DOC-002` `canonical_status` in frontmatter remains `Non-Canonical` until Owner approval.
**Linked Invariants & Authority Records:** `I-01`, `I-05`, `I-14`, `I-15`, `I-23`, `I-24`; `OWNER-DECISION-FACT-RETRACTION-001`.

## 1. Purpose and boundary

Brain preserves assertions without overstating certainty and separates event occurrence time from record time. This specification defines normative domain fields, transition constraints, and falsifiable contract gates (`EvidenceLink` / `Claim` / `Fact` boundaries under Owner B); it does not define calibration, verification, or ranking algorithms, does not authorize `crates/**` implementation, and claims no runtime conformance prior to independent verification.

## 2. Epistemic status

**DECIDED:** Epistemic Status answers "what is the basis and standing of this proposition?" independently of Memory lifecycle.

| Status | Meaning | Minimum basis |
|---|---|---|
| Observed | Direct observation of a state or occurrence | Observer/sensor/Adapter identity, scope, observation time or explicit unknown |
| Reported | Source-asserted proposition without independent Brain verification | Identified reporting source and source Evidence |
| Inferred | Derived from premises by a declared process | Parent Claims/Evidence, method reference, derivation time |
| Verified | Passed a declared verification procedure or authoritative attestation | Verification method, verifier/source, Evidence, verification time |
| Disputed | Materially incompatible Claims or Evidence positions remain unresolved | Conflict record or references to incompatible positions |
| Retracted | Prior assertion withdrawn by authorized source/process or invalidated | Reason, actor/authority, time, preserved prior assertion |

This is not a linear confidence ladder: Observed can be disputed, Reported can be verified, Inferred can be retracted, and Verified does not imply eternal truth.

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

1. **Append-only immutability:** A `Retracted` transition and its underlying `ClaimRevision` MUST NOT be mutated, overwritten, or deleted in place.
2. **Explicit `ReinstatementLink`:** Reinstatement MUST be represented exclusively by appending a `ReinstatementLink` referencing the immutable retraction record (and a superseding `Claim` / `ClaimRevision` when renewing proposition standing from `t3` onward), never by mutating or deleting the original retraction.
3. **Mandatory relation type:** Every `ReinstatementLink` MUST carry the registered Core Kernel SemVer relation `aimba.core.rel/supersedes_retraction` (`semver: 1.0.0`, immutable identity tuple `("aimba.core.rel", "aimba.core.rel", "aimba.core.rel/supersedes_retraction", "1.0.0")`, registered in `02-domain-model/relationships-and-provenance.md` §2.1). The short symbolic label `SUPERSEDES_RETRACTION` is non-authoritative shorthand only; bare unversioned `SUPERSEDES_RETRACTION` write attempts MUST fail closed per `GATE-DOM-02`.
4. **Authority monotonicity:** The issuing actor or governance decision authority level MUST be `>=` the original retraction authority level under the governing authorization rank order; lower, unknown, or incomparable authority reinstatement attempts MUST fail closed.
5. **No `FactOutcome::Revoked` auto-resurrection:** Per `OWNER-DECISION-FACT-RETRACTION-001`, appending a `ReinstatementLink` MUST NOT automatically resurrect any `Fact` whose successor `FactRevision` carries `FactOutcome::Revoked`; re-establishing a Fact requires an independent authorized `Resolution` and `Attestation`.
6. **No `[t2, t3)` temporal bleed:** For retraction at `t2` and reinstatement at `t3` (`t3 >= t2`), `[t2, t3)` MUST NOT be treated as active or retroactively restored; bitemporal and as-of queries within `[t2, t3)` MUST observe the retracted state.
7. **Deterministic replay:** Full event and provenance history MUST be preserved so event-stream replay deterministically reproduces the retraction, the inactive `[t2, t3)` window, and any post-`t3` reinstatement.

## 3. Intent, plan, prediction, and outcome

**DECIDED:** Prospective/modal statements (`intent`, `plan`, `goal`, `prediction`, `pending action`, `hypothetical`, including `planned`, `pending`, `predicted`, `attempted` statuses) MUST NOT be promoted to completed `outcome` / `observed` Events or `Verified` Claims without outcome Evidence (e.g., an Agent's stated intent supports a `Reported` plan, not a completed Event).

## 4. Confidence, Relevance, Trust, Evidence Strength

| Dimension | Question | Semantics |
|---|---|---|
| Confidence | How strongly does a declared method estimate Claim support? | Claim-level, method- and calibration-qualified |
| Relevance | How useful is this asset for a task now? | Query/context-dependent Runtime estimate |
| Trust | How reliable is a source/actor/channel in a declared domain? | Governance/source assessment |
| Evidence Strength | How directly does an Evidence item support or refute a Claim? | Assessment on a specific Claim-Evidence link |

Rules: Confidence is not truth and requires method, scale, and calibration context; Relevance MUST NOT alter epistemic status; Source Trust does not auto-transfer to Claims; Evidence Strength is link-scoped, not Evidence-global; duplicate copies of one source are not independent corroboration; missing or uncalibrated confidence MUST remain `null`/unknown and MUST NOT be fabricated or treated as calibrated probability.

### 4.1 `EvidenceAssessment` and GRADE `strength_tier` Contract (`COG-20261209-01`)

**DECIDED:**
- **Single owner of relationship role:** `EvidenceLink.role` is the sole authoritative field for evidential role (`supporting`, `contradicting`, `contextual`, etc.). `EvidenceAssessment` MUST NOT define or carry `role`; payloads carrying `EvidenceAssessment.role` MUST fail closed.
- **Canonical fields:** `evidence_link_ref`, `claim_ref`, `evidence_ref`, `strength_tier`, `method_ref`, `assessed_at`.
- **Closed four-level GRADE enum:** `strength_tier` MUST be `HIGH | MODERATE | LOW | INSUFFICIENT`; any fifth tier, alias, or free-form label MUST NOT be accepted.

### 4.2 Four-Axis `ConfidenceRecord` and Probability Calibration Contract (`COG-20261209-01`)

**DECIDED:**
- **Four orthogonal axes:** Evidence strength (`EvidenceAssessment.strength_tier`), epistemic confidence (`ConfidenceRecord.raw_score`), temporal certainty (`TimeValue.certainty`), and calibration status (`ConfidenceRecord.calibration_status`) MUST remain separate and MUST NOT be collapsed into one composite score.
- **Canonical fields:** `raw_score`, `scale`, `method_ref`, `calibration_population`, `calibration_status` (`CALIBRATED | UNCALIBRATED | STALE | UNKNOWN`), `calibrated_probability` (`float | null`), `assessed_at`.
- **Calibration invariant (fail-closed):** `calibrated_probability` MUST be `null` whenever `calibration_status != CALIBRATED`. A non-null `calibrated_probability` MUST be permitted only when `calibration_status == CALIBRATED`, MUST be finite (not `NaN`/`±Infinity`), and MUST lie in `[0, 1]`; any violation or unknown `calibration_status` MUST fail closed.

### 4.3 Evidence `attestation` Kind vs. Canonical `Fact` Semantics (Owner Decision D-2, `#1160`)

**DECIDED (Owner Decision D-2, Issue `#1160`):**
- **External source domain of `evidence_kind=attestation`:** `evidence_kind=attestation` denotes an externally issued or captured artifact produced outside Brain's governance (e.g., certificate, signed statement, sensor capture, or signed log) whose truth Brain does not compute. Its source domain MUST be external and it MUST carry its `issuer` identity and `artifact_digest` (consistent with `CanonicalSourceIdentity` in `02-domain-model/core-entities.md` §8).
- **Distinction by derivation:** `Evidence` is what was presented (externally attested or captured input); `Fact` / `FactRevision` is what Brain concluded (an independently governed Brain attestation derived through an authorized `Resolution`). An external attestation is evidence *of* something; a `Fact` is a conclusion *about* something. When one external artifact participates in both roles, they remain two distinct records (`Evidence` vs. `Fact`/`FactRevision`).
- **Hard prohibition on citing `Fact` / `FactRevision` as `Evidence`:** A `Fact` or `FactRevision` MUST NOT be cited as `Evidence` (neither as `Evidence.source_ref` nor via an `EvidenceLink`) by any `Claim`, `Relation`, or other `FactRevision`. Any attempt MUST be hard-rejected fail-closed (not merely discouraged), because Facts derive from Evidence and citing a Fact as Evidence closes a self-supporting cycle (`fact_revision_citing_fact_as_evidence_rejected`). If an external attestation artifact was captured as `Evidence` and also grounds a `Fact`, downstream citations MUST reference that `EvidenceRef` via `EvidenceLink`, never the `Fact` or `FactRevision`.
- **Single-`EvidenceRef` deduplication:** Within a declared `normalization_profile_version`, repeated or aliased captures of one external attestation artifact as `Evidence` MUST resolve to a single canonical `EvidenceRef` deduplicated by the complete three-tuple `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)` (derived from input `(issuer, artifact_digest)` via `CanonicalSourceIdentity` per `02-domain-model/core-entities.md` §8, where `PrincipalRef` issuer verification remains under Owner I authority `09-security-governance/principal-actor-and-authorization-contract.md` and concrete admission-time source-registry mapping remains a cross-owner interface; `duplicate_external_attestation_yields_one_evidence_ref`). Across different `normalization_profile_version` values, identities are never implicitly merged and share one `EvidenceRef` only when an explicit, immutable, auditable cross-version mapping is declared under the registered source-registry/normalization-profile interface (`02-domain-model/core-entities.md` §8). When a `Fact` is built on that external attestation, the `FactRevision` references that same `EvidenceRef` via `EvidenceLinkRef`; neither Brain nor downstream consumers re-capture the artifact into a duplicate `EvidenceRef`.
- **Cross-owner authorization vs. source-level Forget/withdrawal interface (`PROPOSED / PENDING D/I RATIFICATION`):** Consistent with `02-domain-model/core-entities.md` ("Cross-Owner Authority Boundary (Owner B / Owner D / Owner I)"), Owner B's `DECIDED` scope in this section is strictly limited to domain-level `Evidence` vs. `Fact` separation, acyclic referencing, and single-`EvidenceRef` deduplication. The proposed cross-owner execution and decision interface—where per-principal access authorization (Owner I authority, `09-security-governance/scope-and-revocation-policy.md`) is evaluated per requesting principal/scope at read/query time without mutating global `Evidence.availability_state` or invalidating other authorized principals' `Fact` records, while source-level `Forget` (Owner D execution authority, `03-memory-brain/**`), external attestation withdrawal, or an explicitly governed global revocation under Owner I's revocation contract updates the single shared `Evidence.availability_state` and propagates to referencing `Fact` records via `EvidenceLink` support-eligibility-loss rules (`02-domain-model/core-entities.md` §8 and `02-domain-model/relationships-and-provenance.md` §12.3.1) without collapsing `Evidence`/`Fact` identities or letting historical lineage authorize disclosure of forgotten content—remains **`PROPOSED / PENDING D/I RATIFICATION`** and does not unilaterally establish, freeze, or supersede Owner D or Owner I normative contracts until explicit bilateral D/I ratification is recorded.

## 5. Temporal model

The minimum non-substitutable axes are **Event Time** (when the occurrence happened; may be unknown/approximate and carries method/uncertainty if inferred), **Recorded At** (immutable Brain durable-acceptance timestamp preserved across replay), and **Valid Time** (interval during which a proposition holds; default half-open `[from, to)`, unknown endpoints never mean "all time", and point assertions MUST NOT invent duration).

**CANDIDATE:** Retain canonical version commit time as a fourth transaction-time axis for "what did Brain believe at T?" queries.

## 6. Bitemporal history and uncertain time

**DECIDED:** Preserve valid-time history and record-time history separately; a newer report MUST NOT erase an older claim's historical validity.

### 6.1 Normalized `TimeValue` Representation (`COG-20261209-01`)

**DECIDED:** Uncertain or fuzzy temporal expressions MUST preserve `source_text` without fabricating precision. A normalized `TimeValue` MUST carry:

| Field | Type / Values | Semantics |
|---|---|---|
| `start_lower` | `timestamp \| null` | Earliest possible start instant (`null` = unknown / `-∞`) |
| `start_upper` | `timestamp \| null` | Latest possible start instant (`null` = unknown) |
| `end_lower` | `timestamp \| null` | Earliest possible end instant (`null` = unknown) |
| `end_upper` | `timestamp \| null` | Latest possible end instant (`null` = unknown / `+∞`) |
| `start_inclusive` | `bool` (default `true`) | Closed (`[`) vs open (`(`) start boundary |
| `end_inclusive` | `bool` (default `false`) | Closed (`]`) vs open (`)`) end boundary |
| `precision` | `enum` (`INSTANT \| SECOND \| MINUTE \| HOUR \| DAY \| MONTH \| SEASON \| YEAR \| UNKNOWN`) | Declared granularity without fabricating finer precision |
| `timezone_mode` | `enum` (`EXPLICIT_OFFSET \| IANA_TZ \| FLOATING_UNKNOWN`) | Timezone qualification mode |
| `timezone` | `string \| null` | Explicit offset or IANA zone; `null` iff `FLOATING_UNKNOWN` |
| `certainty` | `enum` (`EXACT \| APPROXIMATE \| INFERRED \| UNKNOWN`) | Temporal certainty axis (independent of epistemic confidence) |
| `source_text` | `string` | Verbatim source temporal phrase |

**Validation rules (fail-closed):**
1. Whenever both endpoints in a pair are known, `TimeValue` MUST satisfy `start_lower <= start_upper`, `end_lower <= end_upper`, `start_lower <= end_lower`, `start_upper <= end_upper`, and `start_lower <= end_upper`.
2. When `start_lower == end_upper` (both known), the value is valid only as a point assertion with `start_inclusive == true` and `end_inclusive == true`; degenerate open/half-open intervals such as `[t, t)` MUST be rejected.
3. `timezone` MUST be `null` when `timezone_mode == FLOATING_UNKNOWN`, MUST be a valid non-null UTC offset (e.g., `Z` or `±HH:MM`) when `timezone_mode == EXPLICIT_OFFSET`, and MUST be a valid non-null IANA timezone identifier (e.g., `Asia/Tokyo`) when `timezone_mode == IANA_TZ`; any cross-mode mismatch MUST fail validation as `INVALID_INPUT`.
4. Any endpoint inversion, degenerate boundary, or timezone inconsistency MUST fail validation deterministically and MUST NOT be silently swapped or coerced.

**`FLOATING_UNKNOWN` bounded timezone uncertainty:**
- When `timezone_mode == FLOATING_UNKNOWN`, normalization MUST NOT coerce to UTC or to a single instant.
- When projecting onto the UTC comparison axis, normalization MUST bound uncertainty to `±14h`: `effective_start_lower = start_lower - 14h`, `effective_end_lower = end_lower - 14h`, `effective_start_upper = start_upper + 14h`, `effective_end_upper = end_upper + 14h`, while preserving `source_text` and `timezone_mode = FLOATING_UNKNOWN`.

### 6.2 Symbolic `evaluate_temporal_overlap(A, B)` Contract (`COG-20261209-01`)

**DECIDED:** Overlap evaluation MUST operate symbolically over effective (timezone-bounded) four-endpoint values `A` and `B` and deterministically return `{DEFINITELY_OVERLAPPING, DEFINITELY_DISJOINT, POSSIBLY_OVERLAPPING, INVALID_INPUT}`:

1. **`INVALID_INPUT`:** Returned fail-closed if `A` or `B` violates any §6.1 endpoint, boundary, or timezone rule.
2. **`DEFINITELY_DISJOINT`:** Returned iff the maximum extents `[start_lower, end_upper]` cannot intersect:
   - `A.end_upper` and `B.start_lower` known AND (`A.end_upper < B.start_lower` OR (`A.end_upper == B.start_lower` AND NOT (`A.end_inclusive` AND `B.start_inclusive`))), OR
   - `B.end_upper` and `A.start_lower` known AND (`B.end_upper < A.start_lower` OR (`B.end_upper == A.start_lower` AND NOT (`B.end_inclusive` AND `A.start_inclusive`))).
   - Adjacent half-open intervals `[t1, t2)` and `[t2, t3)` evaluate to `DEFINITELY_DISJOINT`; closed intervals `[t1, t2]` and `[t2, t3]` evaluate to `DEFINITELY_OVERLAPPING`.
3. **`DEFINITELY_OVERLAPPING`:** Returned iff both `A` and `B` have known, non-empty guaranteed cores `[start_upper, end_lower]` (i.e., `start_upper < end_lower` OR (`start_upper == end_lower` AND `start_inclusive` AND `end_inclusive`)) that intersect:
   - (`A.start_upper < B.end_lower` OR (`A.start_upper == B.end_lower` AND `A.start_inclusive` AND `B.end_inclusive`)), AND
   - (`B.start_upper < A.end_lower` OR (`B.start_upper == A.end_lower` AND `B.start_inclusive` AND `A.end_inclusive`)).
4. **`POSSIBLY_OVERLAPPING`:** Returned for all remaining valid inputs (including unknown `null` endpoints or overlapping `±14h` envelopes without guaranteed core intersection). Unknown bounds MUST NOT collapse to `DEFINITELY_OVERLAPPING` or `DEFINITELY_DISJOINT`.

## 7. Conflict and temporal coexistence

Only semantically incompatible claims in compatible scopes/environments and non-disjoint Valid Time windows (`DEFINITELY_OVERLAPPING` or `POSSIBLY_OVERLAPPING`, preserving the classification) are conflict candidates. Same Agent in distinct Environment Scopes is not a conflict by default.

## 8. Inputs, outputs, workflow

Inputs: source Events/Evidence, candidate Claims, time expressions, scopes, and method/actor metadata. Outputs: normalized `TimeValue` (§6.1), epistemic qualification (§2), `EvidenceAssessment` (§4.1), `ConfidenceRecord` (§4.2), validation errors, and explicit uncertainty.

Workflow: (1) preserve verbatim time expressions and attribution; (2) normalize time per §6.1 and assign immutable `Recorded At` on durable acceptance; (3) assign epistemic status strictly from evidence/process, never similarity; (4) classify temporal conflict vs coexistence via `evaluate_temporal_overlap` (§6.2); (5) emit validated `Claim`, `EvidenceAssessment`, `ConfidenceRecord`, and provenance.

## 9. State, concurrency, and recovery

Epistemic mutations are append-only revisions/events requiring expected Claim/version and a caller-supplied unique `operation_id` (idempotency key) per mutation; stale concurrent operations MUST be rejected unless the `operation_id` matches an already persisted event. Duplicate retries carrying the same `operation_id` and identical canonical payload MUST return the original persisted event/result without appending a duplicate record, whereas reusing an `operation_id` with a conflicting payload MUST fail closed. Legacy timestamp migration maps exact timestamps to `[t, t]` with explicit zone/offset (or `FLOATING_UNKNOWN` `±14h` when zone is absent) and preserves unparseable values as unknown (`source_text`). Replay is deterministic for source-derived times and retraction/reinstatement histories; model-assisted inference retains model/method version and input digest. Time parse failure preserves `source_text` as unknown; missing Evidence MUST NOT fabricate verification; absent confidence does not block storing a `Reported` Claim when `calibration_status != CALIBRATED` and `calibrated_probability == null`.

## 10. Security and performance

Temporal metadata can reveal routines and locations; scope and permission rules apply and temporal indexes MUST be scope-filtered before return. **TO_VALIDATE:** temporal query latency, conflict detection cost, normalization error rates, and separate false-conflict / missed-conflict rates.

## 11. Acceptance tests and falsifiable CI gates

All four gates below MUST fail on a deliberate counterexample and pass on conforming inputs:

- **GATE-EPI-01 — Schema and field ownership:** rejects `EvidenceAssessment.role`, rejects non-GRADE `strength_tier` values outside `HIGH | MODERATE | LOW | INSUFFICIENT`, and enforces `EvidenceLink.role` as the sole evidential role field.
- **GATE-EPI-02 — Temporal algebra:** deterministic property/boundary tests verify four-endpoint `TimeValue` ordering, degenerate `[t, t)` rejection, timezone-mode consistency, `±14h` `FLOATING_UNKNOWN` bounds (rejecting UTC/point coercion), unknown bounds, and all four `evaluate_temporal_overlap` outcomes.
- **GATE-EPI-03 — Append-only event & calibration semantics:** replay tests prove retraction immutability, idempotent retry deduplication (and fail-closed rejection on conflicting `operation_id` payload), registered Core Kernel relation `aimba.core.rel/supersedes_retraction` (`1.0.0`, symbolic label `SUPERSEDES_RETRACTION`, with bare unversioned writes failing closed per `GATE-DOM-02`) on `ReinstatementLink`, authority monotonicity (`>=`), no `FactOutcome::Revoked` auto-resurrection (`OWNER-DECISION-FACT-RETRACTION-001`), no `[t2, t3)` bleed, and `calibrated_probability == null` whenever `calibration_status != CALIBRATED` (finite in `[0, 1]` only when `CALIBRATED`).
- **GATE-EPI-04 — Evidence `attestation` vs. canonical `Fact` boundary (Owner Decision D-2, `#1160`):** fail-closed rejection tests prove `fact_revision_citing_fact_as_evidence_rejected` (citing any `Fact`/`FactRevision` as `Evidence` is rejected outright without cycle formation) and `duplicate_external_attestation_yields_one_evidence_ref` (capturing one external attestation artifact—including issuer aliases or deterministic digest aliases admitted by the declared registered `normalization_profile_version`, such as uppercase-to-lowercase hex case folding for a recognized `<hash_alg>`, that normalize to the same complete three-tuple `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)` under that `normalization_profile_version`, or across profile versions only via an explicit, immutable, auditable cross-version mapping declared under the registered source-registry/normalization-profile interface in `02-domain-model/core-entities.md` §8—yields one shared `EvidenceRef` referenced by `FactRevision` via `EvidenceLinkRef`; whereas any unresolvable `issuer`, unverified/unmapped `PrincipalRef`, unregistered/unrecognized digest algorithm, missing algorithm prefix, or unverifiable non-canonical digest encoding MUST remain `UNKNOWN` (fail-closed) and MUST NOT merge into any `CanonicalSourceIdentity`).

## 12. Open decisions and interfaces

- **CANDIDATE:** bitemporal query contract (valid at `T`, known by `T2`).
- **TO_VALIDATE:** confidence calibration algorithms, multi-assessment aggregation formulas, evidence strength rubric, source trust maintenance, and separate runtime implementation/conformance in `crates/**`.
- **Interfaces:** Compiler supplies modality, source type, derivation method, and time provenance; Lifecycle Manager preserves immutable Claim history; Runtime treats Relevance as task-dependent, never canonical truth.
