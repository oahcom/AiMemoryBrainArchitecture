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
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-1129/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "EN mirror synchronized with root 02-domain-model/relation-evidence-association-and-assessment-contract.md blob 7eaa698db64b4a609066beada8a377a9afb454a9."
    usage_status: Active
    modification_status: Unchanged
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
    source: "02-domain-model/relation-evidence-association-and-assessment-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/relation-evidence-association-and-assessment-contract.md"
---
# Per-Relation Evidence Association and Assessment Contract

**Status:** Owner Decision D-2 RECORDED (Issue `#1169`, `2026-11-25T21:01:34Z`); Candidate Stage 1 Pure-Architecture Contract (`02-domain-model`).  
**Source revision:** `02-domain-model/relation-evidence-association-and-assessment-contract.md` @ `a95f35741f1978f28b659c587ddd8d4910097049`

## 1. Purpose and Scope
This contract records Owner Decision D-2 for Issue `#1169` and extends `02-domain-model/relationships-and-provenance.md` (§2, §4) and `02-domain-model/core-entities.md` (§7, §8) with per-Relation Evidence association and assessment semantics. It coordinates with `#1103` (Claim–Evidence association), `#1159` (Relation historical revision identity), and `#1160` (Evidence attestation kind vs. canonical Fact semantics).

## 2. Unified Parameterized `EvidenceLink` Model
1. Claim–Evidence and Relation–Evidence associations MUST use one canonical `EvidenceLink` association/assessment type parameterized by exact target revision reference (`ClaimRevisionRef` or `RelationRevisionRef`).
2. Implementations MUST NOT introduce a separate Relation-specific evidence-association type, because parallel association shapes create diverging validators and semantics.
3. `EvidenceLink.role` MUST be the sole authoritative owner of an Evidence item's evidential role relative to its bound target revision; `Evidence` itself MUST NOT own an authoritative global `evidential_role`.
4. One `Evidence` record MAY associate with multiple Relations and Claims through distinct `EvidenceLink` records with independent roles (for example, `supporting` one Relation while `contradicting`, `qualifying`, or `contextual` for another).

## 3. Canonical Fields and Exact Revision Pinning
Every Relation-targeted `EvidenceLink` assessment revision MUST carry:
- `evidence_link_id` and immutable `assessment_revision_id`;
- `target_revision_ref` binding an exact immutable `RelationRevisionRef` — currently a forward-referenced immutable revision-reference contract pending formal freeze by `#1159` in `02-domain-model/core-entities.md` §7 (minimal structural boundary: immutable `(relation_id, revision_id)` tuple; consumers MUST NOT assume `RelationRevisionRef` is already frozen in `core-entities.md` §7 prior to `#1159` closure) — never a mutable Relation head alias;
- `evidence_ref` binding a canonical `EvidenceRef` (referencing a canonical `Evidence` record in the provenance domain, including `evidence_kind=attestation` per `#1160`; canonical `Fact` / `FactRevision` records MUST NOT be bound as `evidence_ref`);
- `role` from the governed `EvidenceLink` role vocabulary (`supporting`, `contradicting`, `qualifying`, `contextual`, `context_only`, with any future additions governed by Owner B per `02-domain-model/relationships-and-provenance.md` §4); `qualifying` is a first-class structured assessment role expressing condition, scope, caveat, or applicability qualification of the bound target revision without implying or triggering `supporting` or `contradicting` inference (so a single `Evidence` MAY qualify a `Relation` without supporting it);
- optional `strength` and `assessment_method` (method identifier and version, describing process rather than truth proof);
- `scope_refs` governing applicability and disclosure visibility;
- `assessed_at` and `recorded_at` timestamps;
- `actor_ref` and `provenance_ref`;
- `correction_lineage` (`predecessor_assessment_revision_ref` and correction reason) for append-only revisions.

1. Where a Relation state or downstream consumer depends on assessment semantics (role, strength, method, or independence), it MUST pin the exact immutable `EvidenceLink` assessment revision via the canonical pair `(evidence_link_ref, assessment_ref)`: `evidence_link_ref` (`EvidenceLinkRef`) identifies the stable `EvidenceLink` association record (`evidence_link_id`, per `02-domain-model/relationships-and-provenance.md` §12.1), and `assessment_ref` is an immutable assessment-revision reference resolving uniquely to the exact `assessment_revision_id` within that `EvidenceLink`'s append-only revision history, guaranteeing deterministic historical reconstruction and auditability.
2. A bare `EvidenceRef` (including legacy `Relation.evidence_refs`) MAY be referenced only where the consumer does not depend on the assessment; consumers MUST NOT infer support, refutation, qualification, or strength from a bare `EvidenceRef` or historical `Evidence.evidential_role`. Authoritative qualification MUST be expressed via a pinned `(evidence_link_ref, assessment_ref)` with `role = qualifying` and MUST NOT be conflated with `supporting`.
3. Correcting a Relation's evidence assessment MUST append a new immutable assessment revision linked via `correction_lineage` and MUST NOT mutate the underlying `Evidence` record or rewrite unrelated Relation or Claim history.

## 4. Common Ancestry and Duplicate Evidence Independence
1. Two or more `Evidence` records sharing a common derivation ancestor in `Provenance` lineage MUST be discounted so they count as at most one independent source for Relation support aggregation.
2. Duplicate `Evidence` representing the same underlying artifact MUST resolve to one canonical `EvidenceRef` and MUST NOT double-count Relation support.
3. Aggregation consumers SHOULD record the exact deduplication and ancestor-discounting lineage alongside computed Relation support.

## 5. Authorization and Forget Traversal
1. Authorization checks and Forget dependency discovery MUST traverse Relation–Evidence `EvidenceLink` records as governed dependency edges using explicit `scope_refs` and Owner I policy.
2. Forgetting an `Evidence` record MUST execute the normative `FORGOTTEN` → `INVALIDATED` forward-propagation transition defined in `02-domain-model/relationships-and-provenance.md` §12.1 and §12.3.1 (within the `ACTIVE` / `RETRACTED` / `INVALIDATED` `EvidenceLink` lifecycle), suppressing all associated `EvidenceLink` records and their support contribution without deleting or mutating the target `Relation` record itself; retaining historical `EvidenceLink` records for auditability confers zero dereference authorization over forgotten `Evidence`.
3. Historical `EvidenceLink` lineage MUST NOT grant authorization to dereference or reconstruct forgotten `Evidence` content.

## 6. Cross-Owner Authority Boundary
Owner B owns `EvidenceLink` domain semantics, role vocabulary, and independence rules. Owner D owns canonical persistence, commit atomicity, and Forget fence execution. Owner E produces derivation candidates and MUST NOT mutate post-commit governance state. Owner F consumes pinned assessments for evaluation without altering canonical bindings. Owner I owns authorization and Forget policy. This document is a Stage 1 pure-architecture contract and MUST NOT be interpreted as authorizing physical schema/DDL or production code changes.

## 7. Deterministic Verification Vectors (Red Cases)
| Vector ID | Scenario | Required Fail-Closed Outcome |
| --- | --- | --- |
| `relation_evidence_uses_same_association_type_as_claim` | Relation link attempts a distinct non-`EvidenceLink` association type | Rejected; only parameterized `EvidenceLink` is valid |
| `shared_ancestor_evidence_does_not_double_count` | Two `Evidence` items share a common `Provenance` ancestor on one Relation | Discounted to single independent source weight |
| `same_evidence_multi_role_isolation` | One `EvidenceRef` is `supporting` Relation A and `contradicting` Relation B | Both `EvidenceLink` records coexist with independent roles |
| `assessment_correction_preserves_history` | Assessment revision R2 supersedes R1 on Relation A | Historical Relation state pinned to R1 remains unchanged |
| `bare_evidence_ref_no_support_inference` | Legacy `Relation.evidence_refs` without `(evidence_link_ref, assessment_ref)` | Treated as non-authoritative; zero support, refutation, qualification, or strength inferred |
| `qualifying_evidence_independent_of_support` | One `EvidenceRef` binds Relation A via pinned `(evidence_link_ref, assessment_ref)` with `role = qualifying` (no `supporting` link), while Relation B carries only a bare `EvidenceRef` | Relation A records explicit structured qualification with zero `supporting` contribution inferred; Relation B remains non-authoritative with zero `supporting`, `contradicting`, or `qualification` inferred |
| `forget_evidence_suppresses_link_not_relation` | Owner I Forget transitions `Evidence` to `FORGOTTEN` on active Relation | `EvidenceLink` transitions to `INVALIDATED` (`FORGOTTEN` → `INVALIDATED` per §12.3.1) and is suppressed; target `Relation` retained intact |
