- Mirror of: 13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md
- Mirror language: en
- Mirror baseline commit: 27a68094ffd335951c325d8d721563135b0d2c9d

# B ADR — Fact / Claim Identity and Version Semantics

- ADR: B-ADR-FACT-CLAIM-001
- Decision status: OPEN
- Domain authority: B
- Required decision authorities: B, Architecture Governance
- Required downstream consumers: D, E, F, G, H, I, Storage, A
- Baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Supersedes: Earlier C2/I1 recommendation wording as a current recommendation; does not supersede or constitute approval of the live B Owner candidate.
- Scope: Domain identity semantics only. This ADR does not freeze schemas, storage structures, APIs, wire contracts or implementation behavior.

## 1. Decision boundary

This ADR addresses two independent identity questions:

1. Claim identity: when two proposition instances represent the same continuing proposition.
2. Fact identity: when two attestation instances represent the same continuing attestation record.

A Claim and a Fact are not interchangeable identity types.

The current B Owner branch recommends Option A:

- Claim is an attributable proposition thread with immutable ClaimRevision.
- Fact is a separately addressable, evidence-backed attestation/adjudication object with FactRevision and exact ClaimRevision references.

This is a B Owner candidate, not an approved architecture decision. The distinction required by I-04/P-04 must not be silently weakened or replaced by the earlier C2 recommendation.

## 2. Claim identity criterion

**Proposed deterministic criterion:**

Two Claim instances have the same Claim identity if and only if all of the following normalized semantic components are equal:

1. Subject identity.
2. Predicate identity.
3. Object identity or typed value.
4. Polarity.
5. Qualifiers that change the proposition's meaning.
6. Scope and applicable authority context.
7. Modality, including whether the proposition is actual, possible, intended, predicted or conditional.
8. The asserted temporal qualification when it changes the proposition's meaning.

Display text, wording, extraction position, source-document position, confidence, evidence count, epistemic status and MemoryVersion number are not independent Claim identity keys.

**Proposed identity rule:**

- Equal normalized proposition components: same ClaimRef.
- Any identity-bearing component differs: distinct ClaimRef.
- A changed proposition must not be merged merely because its natural-language wording is similar.
- An uncertain identity comparison must remain unresolved; it must not trigger automatic deduplication.

## 3. Fact identity criterion

**Proposed deterministic criterion:**

A Fact represents an independently addressable attestation thread, not the truth of a proposition merely because the object is named Fact.

Two Fact instances have the same Fact identity if and only if all of the following are equal:

1. The exact attestation subject: the same ClaimRef and exact ClaimRevisionRef set.
2. The responsible attestor identity.
3. The attestation method identity and method version.
4. The attestation scope and authority context.
5. The attestation identity lineage.

The following are revision content rather than independent Fact identity keys, provided the five identity components above remain unchanged:

- Attestation result or status.
- Evidence membership.
- Decision explanation.
- Recorded metadata.
- Validity details that do not change the attestation scope.

A change to the attestation subject, attestor, method/version or scope creates a distinct Fact identity with explicit lineage where applicable.

A Fact identity does not establish that the referenced Claim is objectively true. It identifies an attributable attestation record whose authority, method, evidence and scope remain independently inspectable.

## 4. Change semantics

### 4.1 Claim changes

| Change | Claim identity | Revision/snapshot |
|---|---|---|
| Display label or wording only | Continue | New immutable revision if persisted |
| New Evidence, same proposition | Continue | New immutable revision |
| Reported → Verified | Continue | New immutable revision |
| Disputed → Retracted | Continue | New immutable revision |
| Confidence or relevance changes | Continue | New immutable revision if persisted |
| Subject changes | New identity | New ClaimRef and explicit lineage |
| Predicate changes | New identity | New ClaimRef and explicit lineage |
| Object changes | New identity | New ClaimRef and explicit lineage |
| Polarity changes | New identity | New ClaimRef and explicit lineage |
| Meaning-bearing Scope or Modality changes | New identity | New ClaimRef and explicit lineage |
| Meaning-bearing Valid Time qualification changes | New identity | New ClaimRef and explicit lineage |

A ClaimRef identifies a continuing proposition thread. It does not identify a mutable payload.

A ClaimRevisionRef identifies one immutable revision of that thread.

A ClaimSnapshot is an immutable representation of the exact revision included in a MemoryVersion.

### 4.2 Fact changes

| Change | Fact identity | Revision/snapshot |
|---|---|---|
| New supporting Evidence, same attestation subject and authority | Continue | New FactRevision |
| Explanation changes without changing the attestation subject | Continue | New FactRevision |
| Attestation status changes | Continue | New FactRevision |
| Attestation result is corrected | Continue only if the original attestation identity remains the same | New FactRevision preserving history |
| Attestor changes | New identity | New FactRef and explicit lineage |
| Method/version changes | New identity | New FactRef and explicit lineage |
| Attestation subject ClaimRevisionRef changes | New identity | New FactRef and explicit lineage |
| Attestation Scope changes | New identity | New FactRef and explicit lineage |

A FactRevision must never overwrite a previously persisted FactRevision.

### 4.3 Change semantics

ClaimRef identifies a continuing proposition thread, not a mutable payload.

ClaimRevisionRef identifies one immutable revision of that thread.

ClaimSnapshot is an immutable representation of the exact Revision included in a MemoryVersion.

FactRef identifies a continuing Attestation thread; FactRevisionRef identifies one immutable revision of that thread.

A FactRevision must not overwrite a previously persisted FactRevision.

The two change tables above have normative decision significance, but until this ADR is formally approved they remain candidate rules and must not be treated as frozen Schema contracts.

## 5. MemoryVersion and temporal boundaries

### 5.1 MemoryVersion

1. MemoryVersion identity is independent of ClaimRef and FactRef.
2. A MemoryVersion does not mint Claim or Fact identity merely by embedding a snapshot.
3. A ClaimRevisionRef may be referenced by multiple MemoryVersions without changing its identity.
4. Each MemoryVersion must preserve its own immutable snapshot/reference state.
5. A new MemoryVersion does not imply a new Claim identity.
6. A new Claim identity does not imply that an earlier MemoryVersion may be rewritten.
7. Exact revision references are required wherever downstream consumers need revision-level reproducibility.

### 5.2 Temporal dimensions

| Temporal dimension | Meaning | Identity coupling |
|---|---|---|
| Occurred Time | When the represented event occurred | Not an independent identity key; may contribute to proposition meaning when explicitly part of the asserted event |
| Observed Time | When an actor or system observed the event/assertion | No direct identity coupling |
| Recorded Time | When the assertion or revision was recorded | No direct identity coupling |
| Valid Time | When the proposition or attestation applies | Identity-bearing only when it changes the proposition's semantic temporal qualification or the attestation's scope |
| Transaction Time | When the storage transaction committed the record | No direct identity coupling |

A correction to Observed Time, Recorded Time or Transaction Time does not independently create a new ClaimRef or FactRef.

A change to Valid Time creates a new Claim identity only when the Valid Time is part of the proposition's meaning and its correction changes that meaning.

A change to Fact validity creates a new Fact identity only when it changes the attestation scope. Otherwise it is represented in an immutable FactRevision.

No temporal field may be substituted for another. Transaction Time must not be treated as Recorded Time, and Recorded Time must not be treated as Valid Time.

### 5.3 MemoryVersion and temporal boundaries

1. MemoryVersion identity is independent of ClaimRef and FactRef.
2. A MemoryVersion does not create Claim or Fact identity merely by embedding a Snapshot.
3. The same ClaimRevisionRef may be referenced by multiple MemoryVersions without changing its identity.
4. Each MemoryVersion must preserve its own immutable Snapshot/Reference state.
5. Creating a new MemoryVersion does not imply creating a new Claim identity.
6. Creating a new Claim identity does not imply that an earlier MemoryVersion may be rewritten.
7. Exact Revision references must be used whenever downstream consumers require revision-level reproducibility.

Occurred, Observed, Recorded, Valid and Transaction Time must retain distinct meanings and must not be substituted for one another.

A correction to Observed Time, Recorded Time or Transaction Time does not itself create a new ClaimRef or FactRef.

Valid Time changes Claim identity only when it is part of the proposition's meaning and the correction changes that meaning.

Fact validity changes Fact identity only when it changes the Attestation Scope; otherwise it must be represented as a new immutable FactRevision.

## 6. Downstream constraints

This ADR's proposed identity boundary applies to the following objects and operations:

| Consumer/object | Constraint |
|---|---|
| ClaimRef | Identifies the proposition thread, never a mutable payload |
| ClaimRevisionRef | Identifies one immutable Claim revision |
| FactRef | Identifies the independently addressable attestation thread |
| FactRevisionRef | Identifies one immutable attestation revision |
| MemoryVersion | Must preserve exact immutable Claim/Fact snapshot references |
| ClaimSnapshot | Must preserve the exact ClaimRevisionRef and revision content |
| FactSnapshot | Must preserve the exact FactRevisionRef and revision content |
| EvidenceRef | Must attach to the exact ClaimRevisionRef or FactRevisionRef it supports |
| Provenance | Must preserve the source and derivation lineage of the exact revision |
| Relation | Must identify its exact Claim/Fact endpoint references and applicable revision semantics |
| ConflictSet | Must group exact incompatible ClaimRevisionRef values; it must not silently merge Claim identities |
| ContextEntry | Must preserve exact MemoryVersion references and may not mint Claim/Fact identities |
| ContextVersion | Must not silently upgrade a ClaimRef or FactRef into an independently approved identity |
| CandidateProposition | Remains pre-canonical; it cannot mint canonical ClaimRef or FactRef |
| ExtractionIR | Must preserve candidate provenance without deciding canonical identity |
| Retrieval and deduplication | Must not merge by text similarity alone |
| Conflict detection | Must distinguish proposition identity from epistemic disagreement |
| Correction | Must preserve historical revisions and explicit lineage |
| Retraction | Must append an attributable revision/state transition; never erase historical identity implicitly |
| Supersession | Must preserve predecessor/successor references |
| Forget | Must follow D/I/Storage authority and must not use shared identity to retain reconstructive forgotten content |
| Persistence and ID allocation | D owns canonical identity allocation, persistence and revision commit after approval |
| Compiler derivation | E must not independently mint canonical identity |
| Runtime retrieval | F must not independently decide disputed Claim truth or canonical identity |
| Context reference handling | G must not mint canonical Claim/Fact identity |
| Wire representation | H owns its wire contract; this ADR does not freeze wire fields |
| Trust and attestation authority | I owns applicable trust, issuer and authorization decisions |
| Immutable persistence | Storage owns physical transaction and persistence semantics |
| Contract registry | A records exact accepted versions and gate status |

### 6.1 Downstream constraints

This ADR's candidate identity boundary applies to all objects and operations listed in the table above.

All consumers must preserve exact Revision identity. They must not independently create canonical identities, infer whether a fact is true, or merge records through text similarity.

Each Owner retains its own normative authority. This ADR does not transfer the decision authority of D, E, F, G, H, I, Storage or A.

## 7. Minimum acceptance facts

The following facts are required before this ADR can move from OPEN:

| Required decision | Responsible authority | Minimum source evidence |
|---|---|---|
| Confirm separate Claim and Fact identity boundary | B and Architecture Governance | Exact approved B ADR and explicit Architecture Governance approval record |
| Confirm Claim identity allocation and revision commit | D | Exact-version canonical store and Memory Versioning contract |
| Confirm compiler neutrality and revision provenance | E | Exact-version extraction and Evidence/Provenance contract |
| Confirm retrieval and ConflictSet consumption | F | Exact-version retrieval contract and revision grouping acceptance |
| Confirm Context reference behavior | G | Exact-version Context schema and consumer acceptance |
| Confirm attestation trust and issuer authority | I | Exact-version trust/issuer/authorization policy |
| Confirm persistence and atomicity boundary | Storage | Exact-version persistence contract and transaction acceptance |
| Confirm wire impact, if any | H | Exact-version wire contract review |
| Record exact accepted pins and gate impact | A | Updated contract registry with source pins |

### 7.1 OPEN items

<badge color="warning">OPEN</badge>

The following items remain unresolved:

1. Whether the proposed FactRef identity tuple is accepted as the canonical Fact identity rule.
2. Whether the proposed Claim identity tuple is accepted without additional Owner-specific exceptions.
3. Whether ClaimRevisionRef and FactRevisionRef allocation and persistence are accepted by D.
4. Whether exact-revision Evidence and Provenance attachment is accepted by E and I.
5. Whether ConflictSet grouping semantics are accepted by F.
6. Whether Fact and Claim references may appear directly in ContextEntry, or only through exact MemoryVersion references, under G's contract.
7. Whether the attestation method/version and authority tuple requires additional constraints under I.
8. Whether the proposed time/identity boundaries are accepted by D and Storage.

**Minimum facts required to resolve OPEN:**

- **Who:** B Owner and the formally designated Architecture Governance decision-maker; D, E, F, G, I and Storage for their respective consumer contracts.
- **What documents:** B's detailed canonical ADR `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md`; B's summary ADR `02-domain-model/ADR-001-fact-claim-semantics.md`; B's consumer mapping `02-domain-model/fact-claim-consumer-mapping.md`; D canonical store and Memory Versioning contracts; E extraction and Evidence/Provenance contracts; F retrieval contract; G Context contract; I trust/issuer policy; Storage persistence contract.
- **Which exact lines:** The decision clauses defining ClaimRef, ClaimRevisionRef, FactRef, FactRevisionRef, identity-changing updates, attestation subject, revision allocation, exact-revision Evidence binding and approval authority. The exact line ranges must be recorded from the corresponding pinned Owner artifacts when those artifacts are retrieved.
- **Approval evidence:** Named decision authority, selected option, exact artifact version/Blob SHA, approval timestamp and enumerated exceptions.

Candidate opinions, role simulations, Owner silence or historical recommendations must not be treated as approval.

## 8. Decision status

**Decision status: OPEN**

Rationale:

1. The current B Owner branch identifies Option A as its preferred candidate, not an approved decision.
2. The detailed B Owner ADR remains ADR-BLOCKED.
3. The current sources do not record a named Architecture Governance decision-maker, approved option and approval timestamp.
4. D/E/F/G/I/Storage consumer acceptance has not been established as a complete exact-version acceptance set.
5. The current architecture documents retain unresolved Fact/Claim semantic inconsistencies.

This ADR's status is **OPEN**.

Rationale:

1. The current B Owner branch identifies Option A as its preferred candidate, not an approved decision.
2. The detailed B Owner ADR remains ADR-BLOCKED.
3. The current sources do not record a named Architecture Governance decision-maker, approved option and approval timestamp.
4. A complete exact-version consumer acceptance set for D/E/F/G/I/Storage has not yet been established.
5. The current architecture documents still contain unresolved Fact/Claim semantic inconsistencies.

Until these facts are available, all identity rules in this ADR remain proposed constraints. No schema, DDL, API, wire contract, implementation authorization or architecture freeze may be inferred from this document.
