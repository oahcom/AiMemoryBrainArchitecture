# AID-2027-1129 Prompt v1 — Issue #1169 Per-Relation Evidence Association Contract

Author a Stage 1 pure-architecture contract under `02-domain-model/relation-evidence-association-and-assessment-contract.md` (with synchronized EN and ZH-CN mirrors under `docs/en/` and `docs/zh-CN/`) recording Owner Decision D-2 on Issue `#1169` (`2026-11-25T21:01:34Z`):

1. Unified parameterized `EvidenceLink` association/assessment type for both `ClaimRevisionRef` and `RelationRevisionRef` (rejecting a separate Relation-specific association type).
2. Canonical fields (`evidence_link_id`, `assessment_revision_id`, exact `RelationRevisionRef`, `evidence_ref`, authoritative `role`, optional `strength`/`assessment_method`, `scope_refs`, timestamps, `actor_ref`/`provenance_ref`, `correction_lineage`).
3. Exact `EvidenceLinkRevisionRef` pinning for assessment-dependent Relation states; bare `EvidenceRef` non-authoritative for support/role; append-only correction without mutating `Evidence` or unrelated history.
4. Common-ancestor discounting and duplicate `EvidenceRef` deduplication (`#1160`).
5. Authorization and Forget traversal across `EvidenceLink` (forgetting Evidence suppresses `EvidenceLink`, not `Relation`).
6. Cross-Owner authority boundaries (B/D/E/F/I) and deterministic Red Cases including `relation_evidence_uses_same_association_type_as_claim` and `shared_ancestor_evidence_does_not_double_count`.
