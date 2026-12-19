---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (informative record of the Owner-selected #1128 direction; affected domain Owners retain implementation responsibility)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2027-061; informative companion recording Owner-selected Option B; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Records the selected contract direction only; implementation and regression-test conformance are not established."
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
    canonical_status: Non-Canonical
    canonical_scope: "Informative companion recording the Owner-selected safe partial-Scope projection direction"
    canonical_scope_id: "security-governance/partial-scope-projection-addendum"
    canonical_scope_keywords:
      - scope
      - partial-scope
      - memoryversion
      - projection
      - disclosure
      - authorization
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/partial-scope-projection-addendum.md"
    zh-CN: "docs/zh-CN/09-security-governance/partial-scope-projection-addendum.md"
---

# Partial-Scope Projection Addendum

This document is an informative companion to the canonical Scope and Revocation Policy. It records the Owner-selected #1128 Option B direction for partial-Scope MemoryVersion disclosure. It does not replace the canonical policy or establish implementation, regression-test conformance or Owner approval of this document version.

## Phase 3.6 — MemoryVersion aggregate disclosure for partial-Scope readers

A MemoryVersion is a canonical versioned object; its aggregate references and summaries are disclosure-bearing data, not harmless structural metadata. Filtering visible Claims MUST NOT leave hidden-scope references or a digest that reveals information about excluded content.

The rule applies to `entity_refs`, `relation_refs`, `source_refs`, `provenance_refs`, equivalent aggregate references, counts, summaries and `content_digest`, whether returned by direct reads, metadata APIs, retrieval, change feeds, Context construction or downstream projections.

| Condition | Required handling | Normative result |
|---|---|---|
| Reader is authorized for every Claim and every referenced target in the MemoryVersion | Validate each Claim and target under the reader's current I authorization and applicable Scope | Full canonical aggregate may be disclosed |
| Reader is authorized for only a subset of Claims | Compute the visible Claim set before constructing aggregate references or summaries | Only references derived from visible Claims may be disclosed |
| Entity, relation, source or provenance reference cannot be bound to an independently authorized Claim and target | Do not return the reference, its identifier, label, count contribution or dereferenceable handle | Suppress the reference; inability to prove binding is DENY |
| Aggregate summary, count or content digest depends on hidden Claims or hidden targets | Do not return the canonical aggregate value to the partial-Scope reader | Suppress it or recompute a separately identified Scope-specific projection |
| Claim-bound filtering is used | Persist a verifiable association from each aggregate reference to its source Claim and target; filter both before serialization | Return only the authorized subset; no hidden reference may survive |
| A partial projection is returned | Mark it explicitly non-canonical and bind its identity, Scope and digest to the projection; never label it as the canonical MemoryVersion or canonical digest | Disclosure is limited to the explicit projection; canonical identity/digest remains hidden |

After filtering and recomputing the derived projections, the implementation MUST recompute a distinct Scope-specific projection digest over that filtered membership and its derived projections. The canonical MemoryVersion and its canonical digest remain immutable and MUST NOT be changed, copied into the projection, exposed to the partial-Scope reader, or used as the projection digest. The projection exposes only its own identity and recomputed digest; no canonical digest or hidden-membership information may be disclosed.

Owner-selected direction — Option B, corresponding exclusively to convergence path (3), is the current direction for this work item: expose an explicitly non-canonical, Scope-specific projection with a separate projection identity and recomputed projection digest. Convergence paths (1) and (2) are unselected alternatives and MUST NOT be used as the implementation basis for this work item or represented as satisfying its acceptance criteria.

For every partial-Scope read, the implementation MUST compute the authorized visible Claim set before serialization and filter every Claim-dependent aggregate reference and metadata field, including entity_refs, relation_refs, source_refs, provenance_refs, equivalent references, counts, summaries and content_digest. No identifier, count contribution, summary or digest derived from a hidden Claim or hidden target may escape through the projection.

#1191 Owner decision status:
- **DECIDED:** The Issue thread records Owner Option C: `claim_revision_refs` is authoritative membership; `entity_refs`, `relation_refs`, `source_refs` and `provenance_refs` are deterministic derived projections.
- **NOT_RECORDED:** This decision has not yet been recorded in the canonical bilingual domain-model documentation.
- **NOT_ESTABLISHED:** Implementation and formal acceptance of the decision have not been established.

Accordingly, the Option B partial-Scope projection MUST derive its aggregate references from the I-authorized visible `ClaimRevision` subset and MUST NOT copy them from the canonical reference arrays. This requirement remains subject to the separate #1191 canonical recording and implementation/formal acceptance work. This companion records the dependency and direction only; it does not claim #1191 implementation, acceptance, closure or supersession, and does not replace the canonical Scope and Revocation Policy.

Each projection MUST carry its own explicit projection identity and recomputed projection digest. The projection identity and digest MUST NOT be represented as the canonical MemoryVersion identity or canonical digest. The canonical MemoryVersion remains immutable; its canonical identity and full canonical digest MUST NOT be disclosed to a partial-Scope reader as metadata for the projection.

The requested Scope set is only a projection selector, never authorization. It MUST be derived from an I-validated authorization result and revalidated at the applicable disclosure boundary. A caller-supplied Scope set, by itself, MUST NOT authorize access or expand the reader's authorized Claim set.
