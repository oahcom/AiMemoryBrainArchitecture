```yaml
---
document_metadata:
  steward: "B-DOMAIN-MODEL"
  domain: domain-model
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes:
        - "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md"
      supersession_reason: "Successor decision package; the archived ADR stays byte-identical historical evidence."
      effective_date: "2026-12-06"
  authority:
    canonical_status: Candidate
    canonical_conflict_status: Under-Review
    normative_status: Informative
  bilingual_counterpart:
    source: "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
    en: "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
    mirrors:
      - "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
      - "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md"
---
```

# B ADR Successor — Fact / Claim Identity and Version Semantics

- ADR: `B-ADR-FACT-CLAIM-001-SUCCESSOR`
- Superseded record: `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`
- Baseline source commit: `27a68094ffd335951c325d8d721563135b0d2c9d`
- Effective date of this successor record: `2026-12-06`
- Decision status: OPEN
- Domain authority: B
- Required decision authorities: B, Architecture Governance
- Required downstream consumers: D, E, F, G, H, I, Storage, A
- Scope: Fact/Claim identity, revision, snapshot, temporal coupling and downstream semantic constraints only.
- This document is a successor candidate. It does not approve an architecture decision, freeze schemas, storage structures, APIs, wire contracts or implementation behavior.

## 1. Supersession declaration

This successor record supersedes the following conclusions as the current B-domain decision-package reference, effective `2026-12-06`. Supersession is limited to the stated scope; it does not erase, rewrite or retroactively alter the archived record.

| Archived ADR section | Superseded conclusion or current-guidance scope | Reason for successor treatment |
|---|---|---|
| `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md` — `## 1. Decision boundary / 决策边界` | The archived section's presentation of Option A as the current B Owner recommendation is replaced by this successor's consolidated candidate boundary and explicit OPEN decision boundary. The distinction between Claim and Fact remains. | The successor makes the candidate status, authority boundary and non-approval condition explicit in one decision package. |
| Same archived path — `## 2. Claim identity criterion / Claim 身份判据` | The archived proposed Claim identity tuple is replaced as the current reference by the equivalence rule in §2 of this successor. | The successor states the equality test and the identity/non-identity outcomes as a directly applicable decision rule. |
| Same archived path — `## 3. Fact identity criterion / Fact 身份判据` | The archived proposed Fact identity tuple is replaced as the current reference by the equivalence rule in §3 of this successor. | The successor states the equality test, revision-only changes and identity-changing changes together. |
| Same archived path — `## 4. Change semantics / 变更语义` | The archived Claim and Fact change tables are replaced as the current reference by the change classification in §4 of this successor. | The successor distinguishes entity identity, immutable revision and MemoryVersion snapshot effects for each listed change class. |
| Same archived path — `## 5. MemoryVersion and temporal boundaries / MemoryVersion 与时间边界` | The archived MemoryVersion and temporal coupling statements are replaced as the current reference by §5 of this successor. | The successor gives an explicit boundary for MemoryVersion and each of the five temporal dimensions. |
| Same archived path — `## 6. Downstream constraints / 下游约束` | The archived consumer/object constraints are replaced as the current reference by the Owner-specific constraints in §6 of this successor. | The successor enumerates D, E, F, G, H, I, Storage and A individually without transferring their authority. |
| Same archived path — `## 7. Minimum acceptance facts / 最小验收事实` | The archived acceptance checklist is replaced as the current decision checklist by §7 of this successor. | The successor consolidates the minimum decision authorities, pinned evidence, consumer acceptance and approval record required to resolve OPEN. |
| Same archived path — `## 8. Decision status / 决策状态` | The archived OPEN status rationale is superseded only as the current status statement by §8 of this successor. The status remains OPEN. | The successor records the current non-approval boundary and prevents the successor publication itself from being mistaken for approval. |

The archived ADR's historical statements, source evidence, timestamps, review context and original status remain evidence of what was recorded at that time. This successor does not claim that any historical statement was approved or invalidated retroactively.

**Supersession relationship:** this document is the proposed current successor decision package for the listed conclusions. It does not change the archived ADR's bytes, Git status, metadata or historical authority. The successor's `lifecycle.supersession.supersedes` field records the predecessor path; no `superseded_by` field is manually authored.

**Explicit immutability statement:** This file does not modify, rewrite or change any frozen archive's bytes or status. The archived ADR and the archived conflict register continue to exist as immutable historical evidence.

## 2. Claim identity criterion

A Claim represents an attributable proposition thread. Two Claim instances have the same Claim identity **if and only if** every component in the following normalized identity tuple is equal:

\[
ClaimIdentity =
(Subject,\ Predicate,\ Object,\ Polarity,\ MeaningQualifiers,\ ScopeAuthority,\ Modality,\ MeaningBearingTemporalQualification)
\]

The components are defined as follows:

1. `Subject`: normalized identity of the proposition subject.
2. `Predicate`: normalized identity of the asserted relation or property.
3. `Object`: normalized identity of the object or equality of the typed value.
4. `Polarity`: the proposition's positive or negative polarity.
5. `MeaningQualifiers`: all qualifiers that change the proposition's meaning.
6. `ScopeAuthority`: the proposition's scope and applicable authority context.
7. `Modality`: whether the proposition is actual, possible, intended, predicted or conditional, including the exact modality value.
8. `MeaningBearingTemporalQualification`: the asserted temporal qualification when it changes the proposition's meaning.

**Deterministic decision rule:**

- If all eight normalized components are equal, the instances have the same `ClaimRef`.
- If at least one identity-bearing component differs, the instances have distinct `ClaimRef` values.
- If any component cannot be normalized or compared with sufficient evidence, identity is unresolved; the instances must not be automatically merged or deduplicated.
- Text similarity, display wording, extraction position, source-document position, confidence, Evidence count, epistemic status and `MemoryVersion` number do not independently determine Claim identity.

A Claim identity identifies a continuing proposition thread, not a mutable payload. A Claim revision is represented by `ClaimRevisionRef`; an immutable snapshot of the exact revision included in a MemoryVersion is represented by `ClaimSnapshot`.

## 3. Fact identity criterion

A Fact represents an independently addressable attestation thread. A Fact identity does not, merely by being named Fact, establish that the referenced proposition is objectively true.

Two Fact instances have the same Fact identity **if and only if** every component in the following normalized identity tuple is equal:

\[
FactIdentity =
(AttestationSubject,\ Attestor,\ MethodVersion,\ ScopeAuthority,\ IdentityLineage)
\]

The components are defined as follows:

1. `AttestationSubject`: the same `ClaimRef` and the exact same set of `ClaimRevisionRef` values being attested.
2. `Attestor`: the same responsible attestor identity.
3. `MethodVersion`: the same attestation method identity and method version.
4. `ScopeAuthority`: the same attestation scope and authority context.
5. `IdentityLineage`: the same attestation identity lineage.

**Deterministic decision rule:**

- If all five normalized components are equal, the instances have the same `FactRef`.
- If at least one identity-bearing component differs, the instances have distinct `FactRef` values and explicit lineage must be recorded where applicable.
- If any component cannot be normalized or compared with sufficient evidence, identity is unresolved; the instances must not be automatically merged.
- A Fact identity identifies an attributable attestation record. It does not certify the truth of its Claim.

Provided all five identity components remain unchanged, the following are Fact revision content, not independent Fact identity keys:

- Attestation result or status.
- Evidence membership.
- Decision explanation.
- Recorded metadata.
- Validity details that do not change attestation scope.

A Fact revision is represented by `FactRevisionRef`. A Fact revision must never overwrite a previously persisted Fact revision.

## 4. Change semantics

The following table is the candidate classification rule. It does not authorize schema or implementation changes while this ADR remains OPEN.

### 4.1 Claim changes

| Change | Claim entity identity | Revision effect | Snapshot effect |
|---|---|---|---|
| Display label or wording only | Continues; same `ClaimRef` | Create a new immutable `ClaimRevisionRef` if persisted | A MemoryVersion containing the new revision preserves that exact revision |
| New supporting Evidence, same proposition | Continues; same `ClaimRef` | New immutable Claim revision | New snapshot/reference only in a MemoryVersion that captures the new revision |
| Reported → Verified | Continues; same `ClaimRef` | New immutable Claim revision | Existing snapshots remain unchanged |
| Disputed → Retracted | Continues; same `ClaimRef` | Append an attributable immutable Claim revision/state transition | Existing snapshots remain unchanged |
| Confidence or relevance changes | Continues; same `ClaimRef` | New immutable Claim revision if persisted | Snapshot changes only when a new MemoryVersion captures it |
| Subject changes | New Claim identity | New `ClaimRef` and explicit lineage | New snapshot/reference for the new identity |
| Predicate changes | New Claim identity | New `ClaimRef` and explicit lineage | New snapshot/reference for the new identity |
| Object or typed value changes | New Claim identity | New `ClaimRef` and explicit lineage | New snapshot/reference for the new identity |
| Polarity changes | New Claim identity | New `ClaimRef` and explicit lineage | New snapshot/reference for the new identity |
| Meaning-bearing qualifier changes | New Claim identity | New `ClaimRef` and explicit lineage | New snapshot/reference for the new identity |
| Scope or applicable authority context changes | New Claim identity | New `ClaimRef` and explicit lineage | New snapshot/reference for the new identity |
| Modality changes | New Claim identity | New `ClaimRef` and explicit lineage | New snapshot/reference for the new identity |
| Meaning-bearing Valid Time qualification changes | New Claim identity | New `ClaimRef` and explicit lineage | New snapshot/reference for the new identity |

### 4.2 Fact changes

| Change | Fact entity identity | Revision effect | Snapshot effect |
|---|---|---|---|
| New supporting Evidence, same attestation subject and authority | Continues; same `FactRef` | New immutable `FactRevisionRef` | New snapshot/reference only in a MemoryVersion that captures the new revision |
| Explanation changes without changing the attestation subject | Continues; same `FactRef` | New immutable Fact revision | Existing snapshots remain unchanged |
| Attestation status changes | Continues; same `FactRef` | New immutable Fact revision | Existing snapshots remain unchanged |
| Attestation result is corrected, original attestation identity unchanged | Continues; same `FactRef` | New immutable Fact revision preserving the previous result | Existing snapshots remain unchanged |
| Attestor changes | New Fact identity | New `FactRef` and explicit lineage | New snapshot/reference for the new identity |
| Method or method version changes | New Fact identity | New `FactRef` and explicit lineage | New snapshot/reference for the new identity |
| Attestation subject's exact ClaimRevisionRef set changes | New Fact identity | New `FactRef` and explicit lineage | New snapshot/reference for the new identity |
| Attestation scope or authority context changes | New Fact identity | New `FactRef` and explicit lineage | New snapshot/reference for the new identity |
| Attestation identity lineage changes | New Fact identity | New `FactRef` and explicit lineage | New snapshot/reference for the new identity |

### 4.3 Immutable revision and snapshot rules

1. An entity identity (`ClaimRef` or `FactRef`) identifies a continuing semantic thread, not a mutable payload.
2. A revision reference (`ClaimRevisionRef` or `FactRevisionRef`) identifies one immutable revision of that thread.
3. A snapshot preserves the exact revision content and exact revision reference captured by its containing MemoryVersion.
4. A new revision does not mutate an earlier revision.
5. A new MemoryVersion does not mutate an earlier MemoryVersion or any snapshot it contains.
6. A change classified as a new entity identity must not be represented merely by incrementing the old entity's revision.
7. An uncertain identity comparison must remain unresolved and must not trigger automatic merging.

## 5. MemoryVersion and temporal boundaries

### 5.1 MemoryVersion coupling

1. `MemoryVersion` identity is independent of `ClaimRef` and `FactRef`.
2. Embedding a Claim or Fact snapshot in a MemoryVersion does not mint or change Claim or Fact identity.
3. The same `ClaimRevisionRef` may be referenced by multiple MemoryVersions without changing its identity.
4. Each MemoryVersion preserves its own immutable snapshot/reference state.
5. Creating a new MemoryVersion does not imply creating a new Claim or Fact identity.
6. Creating a new Claim or Fact identity does not authorize rewriting an earlier MemoryVersion.
7. Consumers requiring revision-level reproducibility must use exact revision references, not only entity references or display text.

### 5.2 Five temporal dimensions

| Temporal dimension | Coupling boundary |
|---|---|
| Occurred Time | Occurred Time records when the represented event happened; it is not an independent identity key, but it contributes to Claim identity when it is an explicit meaning-bearing part of the asserted event or proposition. |
| Observed Time | Observed Time records when an actor or system observed an event or assertion; changing it alone does not create a new ClaimRef or FactRef. |
| Recorded Time | Recorded Time records when an assertion or revision was recorded; changing it alone does not create a new ClaimRef or FactRef and must not be substituted for Valid Time. |
| Valid Time | Valid Time records when a proposition or attestation applies; it changes Claim identity only when it changes a meaning-bearing proposition qualification, and changes Fact identity only when it changes attestation scope. |
| Transaction Time | Transaction Time records when the storage transaction committed the record; changing it alone does not create a new ClaimRef or FactRef and must not be treated as Recorded Time. |

No temporal dimension may be substituted for another. A correction to Observed Time, Recorded Time or Transaction Time alone is revision/recording metadata and does not independently create a new Claim or Fact identity. A Fact validity change that does not change attestation scope is represented by a new immutable Fact revision.

## 6. Downstream constraints and Owner boundaries

The following constraints are candidate semantic requirements. They do not transfer authority between Owners or establish consumer acceptance.

| Owner | Owned boundary | Required downstream constraint |
|---|---|---|
| D | Canonical identity allocation, persistence and revision commit | D owns canonical `ClaimRef` and `FactRef` allocation and the commit of immutable Claim/Fact revisions after the required decisions are approved. No other Owner independently mints canonical Claim or Fact identities. |
| E | Compiler derivation and extraction | E preserves candidate proposition provenance and exact revision-level Evidence/Provenance bindings; E does not independently decide or mint canonical Claim/Fact identity. |
| F | Runtime retrieval, conflict detection and ConflictSet consumption | F preserves exact revision references, groups exact incompatible `ClaimRevisionRef` values where required, distinguishes identity from epistemic disagreement, and does not infer disputed Claim truth or merge by text similarity alone. |
| G | Context and ContextVersion consumption | G preserves exact MemoryVersion and snapshot references; G does not mint canonical Claim/Fact identities or silently upgrade a candidate identity to an approved one. |
| H | Wire representation and wire contract | H owns wire fields, encoding and wire compatibility. This ADR does not freeze wire fields or authorize a wire-contract change. |
| I | Trust, issuer, attestation authority and authorization | I owns applicable Trust, Issuer, method authority and authorization decisions. A Fact identity does not replace I's trust or authorization decision. |
| Storage | Physical persistence and transaction semantics | Storage owns physical persistence, atomicity, durability, recovery and transaction-time semantics. Logical identity rules do not establish physical implementation acceptance. |
| A | Contract Registry and architecture gate records | A records exact accepted artifact versions, source pins, approval evidence and gate status. A registry entry or gate result does not substitute for the decision authority's approval. |

The following object-level constraints apply across these Owners:

- `ClaimRef` identifies a proposition thread, never a mutable payload.
- `ClaimRevisionRef` identifies one immutable Claim revision.
- `FactRef` identifies an independently addressable attestation thread.
- `FactRevisionRef` identifies one immutable attestation revision.
- `MemoryVersion` preserves exact immutable Claim/Fact snapshot references.
- `ClaimSnapshot` preserves the exact `ClaimRevisionRef` and revision content.
- `FactSnapshot` preserves the exact `FactRevisionRef` and revision content.
- `EvidenceRef` attaches to the exact Claim or Fact revision it supports.
- `Provenance` preserves the source and derivation lineage of the exact revision.
- `Relation` identifies exact Claim/Fact endpoint references and applicable revision semantics.
- `ConflictSet` groups exact incompatible Claim revision references without silently merging Claim identities.
- `ContextEntry` preserves exact MemoryVersion references and does not mint Claim/Fact identities.
- `ContextVersion` does not silently upgrade a ClaimRef or FactRef into an independently approved identity.
- `CandidateProposition` remains pre-canonical and cannot mint canonical ClaimRef or FactRef.
- `ExtractionIR` preserves candidate provenance without deciding canonical identity.
- Retrieval and deduplication do not merge instances by text similarity alone.
- Conflict detection distinguishes proposition identity from epistemic disagreement.
- Correction preserves historical revisions and explicit lineage.
- Retraction appends an attributable revision/state transition; it does not implicitly erase historical identity.
- Supersession preserves predecessor/successor references.
- Forget follows D/I/Storage authority and does not use shared identity to retain reconstructive forgotten content.

## 7. Minimum facts required for decision

The following facts are required before this ADR can move from OPEN to an approved decision status.

| Required decision | Responsible authority | Minimum evidence required |
|---|---|---|
| Approve or reject the separate Claim and Fact identity boundary | B and Architecture Governance | Exact-version B ADR and explicit approval record from the authorized Architecture Governance decision-maker |
| Approve or reject the Claim identity tuple and identity-changing update rules | B and Architecture Governance; D for allocation | Exact-version identity clauses and D's canonical identity allocation/revision-commit contract |
| Approve or reject Fact identity tuple and attestation lineage rules | B and Architecture Governance; I for trust authority; D for allocation | Exact-version attestation subject, attestor, method/version, scope and lineage clauses; I's Trust/Issuer/Authorization policy; D's allocation contract |
| Confirm compiler neutrality and exact revision provenance | E | Exact-version extraction and Evidence/Provenance contract with explicit revision binding |
| Confirm retrieval and ConflictSet consumption | F | Exact-version Retrieval contract and acceptance of exact revision grouping semantics |
| Confirm Context reference behavior | G | Exact-version Context schema and consumer acceptance specifying direct references versus exact MemoryVersion references |
| Confirm wire impact or no wire impact | H | Exact-version wire-contract review with an explicit conclusion |
| Confirm persistence, atomicity and temporal storage boundary | Storage | Exact-version persistence contract and transaction/recovery acceptance |
| Record exact accepted pins and gate impact | A | Updated Contract Registry containing source pins, accepted versions, decision status and gate impact |

### 7.1 Required decision evidence

The minimum decision package must contain all of the following:

1. **Decision authorities:** named B Owner decision-maker and formally designated Architecture Governance decision-maker; named accountable D, E, F, G, H, I and Storage authorities for their respective contracts.
2. **B source artifacts:** the exact-version detailed B canonical ADR `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md`; the exact-version summary ADR `02-domain-model/ADR-001-fact-claim-semantics.md`; and the exact-version consumer mapping `02-domain-model/fact-claim-consumer-mapping.md`.
3. **Consumer artifacts:** exact-version D canonical store and Memory Versioning contracts; E extraction and Evidence/Provenance contracts; F Retrieval contract; G Context contract; H wire contract; I Trust/Issuer/Authorization policy; and Storage persistence contract.
4. **Exact decision clauses:** the clauses defining `ClaimRef`, `ClaimRevisionRef`, `FactRef`, `FactRevisionRef`, identity-changing updates, attestation subject, revision allocation, exact-revision Evidence binding, temporal semantics and approval authority. Each clause must be pinned by repository, ref, path, Blob SHA and exact line range.
5. **Approval evidence:** named decision authority, selected option, exact artifact versions and Blob SHAs, approval timestamp, decision scope and enumerated exceptions.
6. **A registration:** the exact accepted versions, evidence pins, decision status and affected gate status recorded by A.

The exact line ranges of the Owner artifacts must be retrieved from the corresponding pinned artifacts before approval; they must not be guessed or inferred from this successor document.

Candidate opinions, role simulations, Owner silence, an unreviewed mirror, a successful documentation check or a historical recommendation do not constitute approval.

## 8. Decision status

**Decision status: OPEN**

The status remains OPEN because:

1. Option A is recorded as a B Owner candidate, not an approved architecture decision.
2. The detailed B Owner ADR is recorded as ADR-BLOCKED in the source evidence.
3. The source evidence does not establish a named Architecture Governance decision-maker, an approved option and an approval timestamp.
4. Complete exact-version consumer acceptance by D, E, F, G, H, I and Storage has not been established.
5. The required exact-version evidence and line ranges for all affected Owner contracts have not been assembled into an approved decision package.
6. The current architecture evidence retains unresolved Fact/Claim semantic inconsistencies.

Until the minimum facts in §7 are available and the required authorities explicitly approve the decision, all identity rules in this document remain proposed constraints.

No schema, DDL, API, wire contract, implementation authorization, production authorization or architecture freeze may be inferred from this document.

**Archive preservation:** This file does not modify, rewrite or change any frozen archive's bytes or status. The archived `fact-claim-identity-adr.md` and `domain-semantics-conflict-register.md` remain immutable historical evidence. Their original content and Git history remain intact.
