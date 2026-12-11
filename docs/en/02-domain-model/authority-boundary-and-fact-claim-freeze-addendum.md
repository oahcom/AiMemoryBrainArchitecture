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
      last_verification_note: null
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
    source: "02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md"
---
# Domain Model Authority Boundary & Fact/Claim Freeze Addendum (CF-006)

- Document ID: DOMAIN-MODEL-ADDENDUM-3103
- Version: 1.0
- Status: Draft (Pending Owner B / Owner I / Owner E / Owner A joint sign-off)
- Owner: Memory Domain Model (Owner B)
- Source: [02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md](../../../02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md)
- Source revision: b5eebbb5b20dbbf9f413028639d552c5fe5e1eda
- Tracks: #3103, Umbrella #1866, Forward-Revert #3085 (of #3041), Conflict CF-006
- Scope: Pure logical domain semantics and cross-owner port boundaries; defines zero physical storage DDL, wire encoding, or implementation claims.

## 1. Reconvergence Context (#3041 -> #3085 -> #3103)

PR #3041 was forward-reverted by #3085 because it lacked joint Owner B and Owner A acceptance, reopening Domain Model umbrella #1866 while leaving CF-006 (Fact attestation vs. Claim proposition and I1 stable identity) in `Pending-Reapproval`. This standalone addendum reconverges the port authority boundaries and downstream freeze preconditions without colliding with active edits on `core-entities.md`, `lifecycle-model.md`, `relationships-and-provenance.md`, or `scope-and-permission-model.md`.

## 2. Port Authority Boundaries & Scope Hierarchy Semantics

1. **Owner B (Domain Model) Authority**: Owns logical entity identities, domain-model invariant definitions (`I-02`, `I-03`, `I-04`, `I-06`, `I-14`, `I-15`, `I-21`), `Claim`/`Fact` separation, and `ScopeRef` structural taxonomy. Owner B does not authorize physical storage schemas or runtime policy enforcement rules.
2. **Owner I (Access & Scope Governance) Authority**: Owns permission evaluation, cross-scope authorization, principal-to-actor binding, and revocation approval gates. Any cross-scope read, promotion, or revocation MUST fail closed unless Owner I's policy contract explicitly permits it.
3. **Owner E (Memory Compiler / Ingestion) Authority**: Owns event ingestion, extraction orchestration, and gap-free watermark handoff into logical domain objects. Owner E MUST NOT mutate `Fact` attestation state directly or synthesize unverified `Fact` objects bypassing `ClaimRevisionRef` lineage.
4. **Scope Hierarchy Invariant**: `ScopeRef` validity is defined by the closed eight-kind `ScopeKind` enumeration and the complete 8x8 parent-child DAG of `scope-and-permission-model.md` §17; `Tenant` is not a `ScopeKind` and binds through the `Environment` scope. A valid parent-child edge expresses structural namespace containment only and MUST NOT transfer or broaden authorization: ancestor `Allow` grants never cascade to child scopes, and any cross-scope read, promotion, or revocation remains an explicit Owner I policy decision recorded as an Owner I `AuthorizationDecisionRef`. Domain `Provenance` records object derivation lineage only and NEVER carries authorization decisions.

## 3. Verifiable B / I / E / A Joint Acceptance Matrix

| Gate ID | Domain / Boundary | Normative Requirement | Joint Sign-off | Verification Evidence |
| --- | --- | --- | --- | --- |
| `BIE-01` | Port Authority Split | No owner redefines another owner's authoritative entity or policy port | Owner B + Owner A | Cross-spec boundary review |
| `BIE-02` | Scope Containment | Acyclic `ScopeRef` containment; fail-closed default on missing scope | Owner B + Owner I | Scope hierarchy invariant check |
| `BIE-03` | Revocation Authority | Only authorized Owner I principals may trigger `Fact`/`Claim` revocation | Owner I + Owner B | Revocation gate contract check |
| `BIE-04` | Ingestion Handoff | Owner E emits `Event` and a private, pre-canonical `CandidateProposition` (compiler IR per `14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md`, never a canonical entity). It stays non-authoritative and outside canonical admission until a joint Owner B / Owner E consumer-contract specification approves the mapping; only then may it enter through the `CandidateEnvelope` Claim-candidate admission contract in `core-entities.md`. The compiler never fabricates normative `ClaimRevision`, never bypasses `Fact` attestation, and never treats `CandidateProposition` as an admitted `Claim` or `ClaimRevision`; the mapped candidate's field/type schema is deferred to that joint specification | Owner E + Owner B | Compiler handoff contract check |
| `BIE-05` | CF-006 Identity Split | `Claim` (proposition) and `Fact` (attestation) maintain distinct `I1` IDs | Owner B + Owner A | CF-006 identity separation audit |
| `BIE-06` | Non-Overclaim Rule | Logical freeze makes zero assertion of downstream DDL/API/Wire completion | Owner B + Owner E + Owner I | Pure-arch & prose audit |

## 4. CF-006 Normative Inheritance & Downstream Freeze Preconditions

### 4.1 Phase 1 Logical Inheritance Boundary
- **Claim (Proposition Identity)**: Represents a versioned epistemic assertion (`Claim` + immutable `ClaimRevision`). Confidence changes or new supporting evidence produce a new `ClaimRevision`; a `Verified` Claim NEVER auto-promotes to a `Fact`.
- **Fact (Governed Attestation)**: Represents an independently governed attestation (`Fact` + immutable `FactRevision`) referencing one or more exact `ClaimRevisionRef` identifiers under `I1` stable identity.
- **No Direct Evidence Bypass**: `FactRevision` binds exact `ClaimRevisionRef` and exact `EvidenceLinkRef` values; `EvidenceRef` remains reachable exclusively through `EvidenceLink`, so direct `FactRevision -> EvidenceRef` shortcuts are prohibited and existing `EvidenceLink` semantics are never reduced.

### 4.2 Downstream Schema / DDL / API / Wire Freeze Preconditions (Not Yet Implemented)
This addendum freezes **logical semantics only** and explicitly does **not** claim that downstream physical DDL, physical-storage adapters, API payloads, or wire codecs are implemented. Downstream layers may freeze only after:
1. Joint sign-off of `BIE-01` through `BIE-06` by Owner B, Owner I, Owner E, and Owner A, each signing only the gates that Section 3 assigns to it.
2. Owner D binds logical `ClaimRevisionRef` and `FactRevision` immutability to physical persistence constraints in storage contracts.
3. API/Wire owners define explicit versioned serialization schemas preserving distinct `Claim` and `Fact` types without lossy union collapse; the Wire serialization format specification is owned by Owner H.
