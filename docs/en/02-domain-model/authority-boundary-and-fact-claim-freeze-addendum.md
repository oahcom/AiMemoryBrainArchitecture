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
- Status: Draft (Pending Owner B / Owner I / Owner H / Chief A joint sign-off)
- Owner: Memory Domain Model (Owner B)
- Source: [02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md](../../../02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md)
- Source revision: 91a3f64aea306891e91fc96dcd1a1c3e9181a1c0
- Tracks: #3103, Umbrella #1866, Forward-Revert #3085 (of #3041), Conflict CF-006
- Scope: Pure logical domain semantics and cross-owner port boundaries; defines zero physical storage DDL, wire encoding, or implementation claims.

## 1. Reconvergence Context (#3041 -> #3085 -> #3103)

PR #3041 was forward-reverted by #3085 because it lacked joint Owner B and Chief A acceptance, reopening Domain Model umbrella #1866 while leaving CF-006 (Fact attestation vs. Claim proposition and I1 stable identity) in `Pending-Reapproval`. This standalone addendum reconverges the port authority boundaries and downstream freeze preconditions without colliding with active edits on `core-entities.md`, `lifecycle-model.md`, `relationships-and-provenance.md`, or `scope-and-permission-model.md`.

## 2. Port Authority Boundaries & Scope Hierarchy Semantics

1. **Owner B (Domain Model) Authority**: Owns logical entity identities, invariant definitions (`I-01` through `I-24`), `Claim`/`Fact` separation, and `ScopeRef` structural taxonomy. Owner B does not authorize physical storage schemas or runtime policy enforcement rules.
2. **Owner I (Access & Scope Governance) Authority**: Owns permission evaluation, cross-scope authorization, principal-to-actor binding, and revocation approval gates. Any cross-scope read, promotion, or revocation MUST fail closed unless Owner I's policy contract explicitly permits it.
3. **Owner H (Memory Compiler / Ingestion) Authority**: Owns event ingestion, extraction orchestration, and gap-free watermark handoff into logical domain objects. Owner H MUST NOT mutate `Fact` attestation state directly or synthesize unverified `Fact` objects bypassing `ClaimRevisionRef` lineage.
4. **Scope Hierarchy Invariant**: Every `ScopeRef` forms a strict acyclic containment hierarchy (`Global > Tenant/Workspace > Project/Space > Session/Agent`). Child scopes inherit restriction ceilings from ancestor scopes; widening visibility across sibling or ancestor boundaries requires an explicit Owner I grant recorded in `Provenance`.

## 3. Verifiable B / I / H Joint Acceptance Matrix

| Gate ID | Domain / Boundary | Normative Requirement | Joint Sign-off | Verification Evidence |
| --- | --- | --- | --- | --- |
| `BIH-01` | Port Authority Split | No owner redefines another owner's authoritative entity or policy port | Owner B + Chief A | Cross-spec boundary review |
| `BIH-02` | Scope Containment | Acyclic `ScopeRef` containment; fail-closed default on missing scope | Owner B + Owner I | Scope hierarchy invariant check |
| `BIH-03` | Revocation Authority | Only authorized Owner I principals may trigger `Fact`/`Claim` revocation | Owner I + Owner B | Revocation gate contract check |
| `BIH-04` | Ingestion Handoff | Owner H emits `Event`/`ClaimRevision` only; never bypasses `Fact` attestation | Owner H + Owner B | Compiler handoff contract check |
| `BIH-05` | CF-006 Identity Split | `Claim` (proposition) and `Fact` (attestation) maintain distinct `I1` IDs | Owner B + Chief A | CF-006 identity separation audit |
| `BIH-06` | Non-Overclaim Rule | Logical freeze makes zero assertion of downstream DDL/API/Wire completion | Owner B + Owner H + Owner I | Pure-arch & prose audit |

## 4. CF-006 Normative Inheritance & Downstream Freeze Preconditions

### 4.1 Phase 1 Logical Inheritance Boundary
- **Claim (Proposition Identity)**: Represents a versioned epistemic assertion (`Claim` + immutable `ClaimRevision`). Confidence changes or new supporting evidence produce a new `ClaimRevision`; a `Verified` Claim NEVER auto-promotes to a `Fact`.
- **Fact (Governed Attestation)**: Represents an independently governed attestation (`Fact` + immutable `FactRevision`) referencing one or more exact `ClaimRevisionRef` identifiers under `I1` stable identity.
- **No Direct Evidence Bypass**: `FactRevision` inherits evidentiary grounding strictly through its referenced `ClaimRevisionRef` chain; direct `FactRevision -> EvidenceRef` shortcuts are prohibited.

### 4.2 Downstream Schema / DDL / API / Wire Freeze Preconditions (Not Yet Implemented)
This addendum freezes **logical semantics only** and explicitly does **not** claim that downstream physical DDL, SQLite/storage adapters, API payloads, or wire codecs are implemented. Downstream layers may freeze only after:
1. Joint sign-off of `BIH-01` through `BIH-06` by Owner B, Owner I, Owner H, and Chief A.
2. Owner D binds logical `ClaimRevisionRef` and `FactRevision` immutability to physical persistence constraints in storage contracts.
3. API/Wire owners define explicit versioned serialization schemas preserving distinct `Claim` and `Fact` types without lossy union collapse.
