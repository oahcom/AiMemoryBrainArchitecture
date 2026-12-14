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
        value: "b2582ff43fdeaad96eae6dcc1666607ad47e477df130dd207677eb20fa7c1f73"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a mirror that carried no front-matter: records domain, role, status and the canonical source path only (basis, the document's own statement: Status: Core semantics DECIDED). Claims no canonical authority and does not verify semantic parity with the source. Pre-metadata content blob: c9e352fcb3ca9914e7ed52bedfe6e475a60c306b."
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
    source: "02-domain-model/relationships-and-provenance.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/relationships-and-provenance.md"
---
# Relationships and Provenance Model

- Document ID: DOMAIN-REL-PROV-001
- Version: 1.0
- Source: [Normative source specification](../../../02-domain-model/relationships-and-provenance.md)
- Source revision: 426603dca353a5267fdfceb84ffd912b455eb814
- Chinese counterpart: [关系与来源链模型](../../zh-CN/02-domain-model/relationships-and-provenance.md)
- Status: Core semantics, two-tier SemVer relation vocabulary, GRADE `EvidenceStrengthTier` orthogonality, and exact non-probabilistic lineage compaction DECIDED (Phase 1 / `COG-20261209-02`); full canonical graph representation/persistence/traversal OPEN (Phase 2)
- Owner: Memory Domain Model, with Evidence & Provenance and Entity/Relationship Managers executing the contracts
- Linked Invariants & Constraints: `I-01`, `I-05`, `I-16`, `I-20`, `I-23`, `I-24`; linked constraint `A2-4`

## 1. Purpose and boundaries

This specification defines typed associations and explains where retained assertions came from. It enables inspection, challenge, re-derivation, correction, and governance without confusing source material with derived interpretation.

Domain Model owns semantics, cardinalities, and invariants. Entity & Relationship Manager is the sole authoritative identity-resolution and relation-consistency boundary. It MUST apply the Entity Identity Resolution and Lifecycle Contract (EIRLC): the unique external key is `(identity_namespace, scope_ref, normalized_external_key, normalization_profile_version)`; `entity_id` is an immutable, never-reused surrogate key, never derived from external identifiers; same-key/equivalent-profile content conflicts are quarantined pending authorized resolution without automatic merge; different profile versions are incomparable and MUST NOT merge or overwrite; and unresolved equivalence fails closed with audit. Entity lifecycle is `active → merged | split | retired`; merge/split MUST atomically persist successor mappings and migrated references, with one authoritative writer, CAS and idempotent retries, and zero partial migration. Retired identifiers MUST re-enter the same tuple conflict check and MUST NOT silently bind to a new Entity. Entity writers MUST NOT select merge/isolate/coexist outcomes. Evidence & Provenance Manager captures locators and lineage. Compiler proposes links; Canonical Store persists immutable versions; Governance controls visibility and Forget propagation.

Not owned: entity resolution algorithms, graph engine choice, trust scoring, extraction models, ranking, or physical deletion.

## 2. Relation model

A Relation is a typed edge between typed domain references. It is not textual co-occurrence, embedding similarity, or an unqualified link.

Required semantics:
- relation_type: controlled, versioned vocabulary.
- subject_ref/object_ref: typed references validated against relation definition.
- directionality: directed, symmetric, or inverse-paired.
- qualifiers: structured role, modality, environment, and source metadata.
- valid_time: optional interval during which relation holds.
- epistemic_status: how the relation is known.
- evidence_refs: legacy compatibility bare `EvidenceRef` list; non-authoritative for assessment semantics — consumers MUST NOT infer support, refutation, qualification, or strength from bare `evidence_refs` alone; authoritative structured association and assessment semantics MUST be expressed via pinned `(evidence_link_ref, assessment_ref)` pairs per `02-domain-model/relation-evidence-association-and-assessment-contract.md`.
- scope_refs: applicability and visibility.
- lifecycle_state: proposed, active, superseded, retracted.

Each vocabulary entry defines stable type ID/version, allowed endpoint types, inverse/symmetry semantics, self-edge policy, uniqueness constraints, required qualifiers, temporal semantics, and scope compatibility.

**DECIDED:** Relations may be temporal. Missing interval does not mean timeless. Inverse edges must follow canonical relation definition.

**CANDIDATE:** Store one canonical directed edge and derive inverse traversal at query time unless explicit inverse records are required for audit/domain semantics.

### 2.1 Two-tier SemVer-governed relation vocabulary (`COG-20261209-02`)

The relation vocabulary MUST be governed as a strict two-tier SemVer-versioned namespace:

1. **Core Kernel (`aimba.core.rel/*`):** Reserved for domain-model core relations governed by Architecture Governance. Breaking semantic or endpoint changes MUST increment the `MAJOR` version.
2. **Controlled Extension Registry (`ext.<org>.<pack>/*`):** Reserved for organization- and pack-scoped extensions registered in a controlled extension registry with explicit namespace ownership, declared endpoint/qualifier schemas, and declared compatibility ranges.

**Registry identity, version compatibility, and deterministic lookup (normative):**
- Every registered relation entry MUST carry an immutable identity tuple `(registry_id, namespace, relation_type, semver)` using strict `MAJOR.MINOR.PATCH` SemVer syntax; implicit default versions, unversioned aliases, or wildcard version guessing MUST NOT be accepted.
- Compatibility evaluation MUST be deterministic: a `MAJOR` version mismatch is incompatible; `MINOR` and `PATCH` compatibility MUST be evaluated strictly against the registered contract compatibility range.
- Lookup MUST resolve deterministically against a pinned, immutable registry snapshot; non-deterministic fallback or silent namespace coercion is prohibited.
- **Fail-Closed write behavior:** Any write attempting to use an unknown, unregistered, version-incompatible, unparseable, or unauthorized relation type (in either `aimba.core.rel/*` or `ext.<org>.<pack>/*`) MUST fail closed (`FAIL_CLOSED`) with a structured validation error and zero partial writes.

**Registered Core Kernel relation entries (normative):**

| `registry_id` | `namespace` | `relation_type` | `semver` | Compatibility Range | Directionality & Endpoint Constraints | Symbolic Label (Non-Authoritative) |
|---|---|---|---|---|---|---|
| `aimba.core.rel` | `aimba.core.rel` | `aimba.core.rel/supersedes_retraction` | `1.0.0` | `>=1.0.0, <2.0.0` | Directed (`ReinstatementLink`: superseding `Claim` / `ClaimRevision` -> immutable `Retracted` record); non-symmetric; self-edge forbidden; subject to `02-domain-model/epistemic-and-temporal-semantics.md` §2.1 | `SUPERSEDES_RETRACTION` (prose/diagnostic shorthand only; bare unversioned `SUPERSEDES_RETRACTION` on writes MUST fail closed per `GATE-DOM-02`) |

## 3. Relation cardinality and lifecycle

Relations are generally many-to-many. Uniqueness depends on relation type, scope, and overlapping validity. Endpoints may be Entity, Claim, Event, Memory, or other declared object types.

- proposed: extracted/supplied but not accepted as active canonical relation.
- active: accepted within declared scope and valid time.
- superseded: replaced by successor; old relation remains historical.
- retracted: withdrawn with reason and authority; evidence/history remains.

Updates create immutable revisions or successor edges. Overlapping changes require explicit conflict handling.

**Normative Relation endpoint lifecycle and referential-integrity contract.** When either endpoint of an active Relation is merged or split, every affected active Relation MUST be transitioned to `superseded` in one atomic transaction and MUST record explicit successor references to the replacement Relation record(s) and the successor Entity endpoint(s), including an unambiguous endpoint-to-successor mapping. The old Relation MUST NOT remain `active`, and its endpoint MUST NOT be silently rewritten in place. A split MAY require multiple successor Relations; each successor and mapping MUST be explicit. When either endpoint is retired or logically deleted (excluding physical Forget), every affected active Relation MUST transition to `retracted` and record the reason and transition time; historical Relation records MUST remain retained and traceable and MUST NOT be physically deleted. All affected Relation transitions and successor records MUST be arbitrated by the authoritative single writer, committed using CAS, be idempotent on retry, and produce zero partial writes. If a successor, endpoint mapping, reason, or applicable boundary cannot be determined or validated, the operation MUST fail closed, leave authoritative Relation state unchanged, and retain an auditable failure record. These logical lifecycle rules are distinct from physical Forget/redaction; physical Forget is governed separately and MUST NOT be inferred from `retired`, `merged`, `split`, `superseded`, or `retracted`.


## 4. Evidence model

Evidence is source material or observation used to support, refute, or qualify a Claim/Relation. It has:
- stable evidence_id and evidence_kind;
- typed source_ref;
- optional locator (message ID/span, document page, JSON path, media time range, environment tick/frame, tool-result path);
- optional retained excerpt/content reference;
- observed_at and recorded_at;
- collector identity and optional integrity digest;
- scope references and availability state.

`EvidenceLink.role` is the sole authoritative owner of an Evidence item's role relative to its exact target revision. Its role vocabulary includes `supporting`, `contradicting`, `qualifying`, `contextual`, and `context_only`, with any additional values governed by the EvidenceLink role vocabulary (`qualifying` explicitly qualifies a Claim/Relation revision without implying or triggering `supporting` inference). Evidence itself MUST NOT own an evidential role.

Historical `Evidence.evidential_role` values are migration hints only. They MUST NOT be treated as authoritative roles. If a historical value cannot be mapped uniquely to a specific EvidenceLink and its exact target revision, the migrated role MUST be `UNKNOWN`; support MUST NOT be inferred.

One Evidence can be associated with multiple Claims through distinct EvidenceLink records. Each EvidenceLink independently records the role applicable to its exact target; role and strength MUST NOT be inferred from the Evidence record itself.

**DECIDED (Owner Decision D-2, `#1160`):** `evidence_kind=attestation` represents an externally issued or captured artifact produced outside Brain's governance carrying `issuer` and `artifact_digest`, distinct from Brain-derived `Fact`/`FactRevision`. Within a declared `normalization_profile_version`, repeated or aliased captures of one external attestation artifact as `Evidence` MUST resolve to a single canonical `EvidenceRef` deduplicated by the complete three-tuple `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)` (derived from input `(issuer, artifact_digest)` via `CanonicalSourceIdentity` per `02-domain-model/core-entities.md` §8, where Owner I `PrincipalRef` identity resolution and concrete admission-time source-registry mapping remain a cross-owner interface; `duplicate_external_attestation_yields_one_evidence_ref`; across different `normalization_profile_version` values, identities are never implicitly merged and share one `EvidenceRef` only when an explicit, immutable, auditable cross-version mapping is declared under that registered source-registry/normalization-profile interface) so that any `Fact` built on it links to that same `EvidenceRef` via `EvidenceLinkRef` without duplicate capture.

**DECIDED:** Evidence is not a truth score. A locator to mutable external URL is not guaranteed durable evidence. If source retention is prohibited or source unavailable, preserve permitted metadata and mark availability accurately.

**DECIDED (Owner Decision D-2 / Issue `#1169`):** Per-Relation Evidence association and assessment reuse the same unified parameterized `EvidenceLink` contract rather than introducing a parallel Relation-only association type, pinning exact immutable `RelationRevisionRef` targets (currently a forward-referenced immutable `(relation_id, revision_id)` tuple contract pending formal freeze by `#1159` in `02-domain-model/core-entities.md` §7; consumers MUST NOT assume `core-entities.md` §7 already defines `RelationRevisionRef` prior to `#1159` freeze) and `(evidence_link_ref, assessment_ref)` assessment revisions, supporting explicit `role = qualifying` independent of `supporting` and preserving the `#1160` provenance-domain boundary (`evidence_kind=attestation` permitted as `EvidenceRef`; canonical `Fact` records MUST NOT be bound as `EvidenceRef`); see `02-domain-model/relation-evidence-association-and-assessment-contract.md` for full normative rules and deterministic verification vectors.

## 5. Provenance model

Provenance is traceable origin and derivation history of a Memory, Memory Version, Claim, Relation, or Evidence. It answers:
- Which source inputs and exact versions contributed?
- Which source portions were used?
- What transformation/inference was performed?
- Which component/method/model/rule version performed it?
- When was it derived?
- Which prior derived artifacts were inputs?
- What is unavailable or redacted, and why?

```mermaid
flowchart TD
 E1[Source Event / Document / User Input] --> EV[Evidence + Locator]
 EV --> P1[Provenance: direct capture]
 P1 --> C1[Candidate Claim]
 C1 --> P2[Provenance: extraction / normalization]
 E2[Additional Event / Evidence] --> P2
 P2 --> M1[Memory Version 1]
 M1 --> P3[Provenance: consolidation]
 M2[Related Memory Version] --> P3
 P3 --> M3[Memory Version 2]
 M3 --> CE[Context Entry reference]
```

Context Entry is a presentation/reference, not a new canonical derivation. If compaction rewrites presentation text, it links to exact canonical version and lineage used.

### Memory Source

A typed provenance edge with memory_source_id, typed source_ref (versioned where possible), source_role (primary, supporting, contradicting, context), optional locator, scope, and creation time.

### Derivation record

Provenance includes target_ref, source edges, derivation_kind, method/component version, derived_at, input digests, parent provenance refs, and unavailable_reason where incomplete. Kinds include direct_capture, extraction, normalization, summarization, consolidation, inference, human_correction, verification, and migration. Method identity describes process; it is not proof of correctness.

## 5A. Claim/Fact lineage and references

ClaimRevision is the exact immutable assertion state referenced by downstream governed objects.

FactRevision MUST authoritatively reference one or more exact ClaimRevisionRef, EvidenceLinkRef, and ProvenanceRef values. EvidenceRef is reachable exclusively through EvidenceLink; FactRevision does not own direct EvidenceRef fields. Any direct EvidenceRef field is migration-only, non-authoritative legacy data. The V3 multiplicity is `FactRevision -> ClaimRevision 1:N`. Claim revisions remain governed by Canonical Commit and Authorization boundaries. Provenance, Trust and Taint MUST be preserved across revision creation, transformation and replacement without loss or weakening.

A relationship between FactRevision and ClaimRevision is an explicit governed reference, not an implicit current-head relationship.

**DECIDED (Owner Decision D-2, `#1160`) — Acyclic Fact-to-Evidence boundary:** A `Fact` or `FactRevision` MUST NOT be cited as `Evidence` (neither via `Evidence.source_ref` nor `EvidenceLink`) by another `FactRevision`, `Claim`, or `Relation`; any such attempt MUST be hard-rejected fail-closed (`fact_revision_citing_fact_as_evidence_rejected`), keeping `FactRevision -> EvidenceLink -> Evidence` strictly acyclic. Dependency traversal treats each external attestation `EvidenceRef` (deduplicated by the complete three-tuple `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)` within a declared `normalization_profile_version`, or across profile versions only via an explicit, immutable, auditable cross-version mapping declared under the registered source-registry/normalization-profile interface in `02-domain-model/core-entities.md` §8) as a shared source leaf. **Cross-owner authority boundary (`PROPOSED / PENDING D/I RATIFICATION`):** Consistent with `02-domain-model/core-entities.md` ("Cross-Owner Authority Boundary (Owner B / Owner D / Owner I)") and §13, Owner B specifies only the domain-level acyclic reference and shared source-leaf invariants above; the proposed cross-owner execution and decision behavior—enforcing per-principal access authorization (`DENY` or single-principal revocation under Owner I's `09-security-governance/scope-and-revocation-policy.md`) per caller at read time without mutating global `Evidence.availability_state`, versus updating `Evidence.availability_state` and propagating via §12.3.1 support-eligibility-loss rules upon source-level `Forget` (Owner D), external attestation withdrawal, or explicitly governed global revocation (Owner I)—remains **`PROPOSED / PENDING D/I RATIFICATION`** and does not unilaterally bind or supersede Owner D or Owner I until explicit bilateral D/I ratification is recorded.

Forget dependency discovery MUST traverse these references and their registered derivatives.

Historical lineage does not grant authorization to read forgotten content.

## 5B. Exact non-probabilistic lineage compaction (`LineageCompactionCheckpoint`, `COG-20261209-02`)

Lineage compaction MAY summarize intermediate derivation chains only through an authoritative `LineageCompactionCheckpoint` record that preserves exact source-identity and Forget-dependency completeness.

- **Exact `Set<CanonicalSourceIdentity>` preservation:** During ordinary compaction, `LineageCompactionCheckpoint` MUST preserve the complete exact `Set<CanonicalSourceIdentity>` (the canonical three-tuple `(identity_namespace, normalized_key, normalization_profile_version)` defined in §6) with zero false positives and zero false negatives. Subject to the authorized Forget erasure and immutable replacement contract below, a post-Forget replacement checkpoint MUST preserve exact `Set<CanonicalSourceIdentity>` membership for all non-erased members only; erased members MUST be removed and represented solely by permissible non-content tombstones or an `ERASED_INVALIDATED` replacement record, affected `A2-4` decisions MUST remain `UNKNOWN`, and no erased identity MAY be retained or reconstructed to satisfy original pre-Forget set equality.
- **Prohibition of probabilistic membership structures:** Bloom Filters and all other probabilistic or lossy membership structures (including Cuckoo filters, HyperLogLog, sketches, or lossy hash summaries) are explicitly prohibited as the authority for lineage membership, source-independence checks, or Forget dependency decisions.
- **Preservation of `forget_dependency_index_refs`:** `LineageCompactionCheckpoint` MUST preserve `forget_dependency_index_refs` intact through compaction, checkpoint persistence, and crash recovery. Compaction MUST NOT drop, weaken, or sever Forget dependency references (subject to authorized Forget erasure/replacement below, surviving non-erased dependency references MUST remain intact, and erased entries are pruned only as part of an authorized Forget replacement).
- **Required checkpoint contract & deterministic reconstruction:** Each `LineageCompactionCheckpoint` MUST persist `checkpoint_id`, `target_ref`, `covered_provenance_refs`, exact `canonical_source_identities` (`Set<CanonicalSourceIdentity>`), exact `canonical_source_version_identities` (`Set<CanonicalSourceVersionIdentity>` with governing profile/mapping versions), exact `provenance_ancestor_closure_refs` (authoritative Provenance ancestor reachability over the compacted derivation chain), `forget_dependency_index_refs`, `integrity_digest`, and `created_at` (with erased members in a post-Forget replacement checkpoint represented by permissible non-content tombstones or `ERASED_INVALIDATED` state per below). For all non-erased members, given the same prior checkpoint and canonical provenance records, reconstruction MUST be deterministic, verify `integrity_digest` on load and recovery, and reproduce the exact original `A2-4` pairwise independence decisions across all three §6 exclusion dimensions (canonical source identity, canonical source-version identity, and common Provenance ancestry); erased or tombstone-redacted members MUST NOT be reconstructed and MUST keep affected `A2-4` decisions `UNKNOWN`.
- **Fail-Closed on unverifiable membership:** Whenever exact `Set<CanonicalSourceIdentity>` membership, `canonical_source_version_identities`/profile mappings, authoritative Provenance ancestry closure, `forget_dependency_index_refs`, or checkpoint integrity cannot be proven for non-erased members (missing, corrupted, truncated, or unverifiable, excluding authorized post-Forget tombstone or `ERASED_INVALIDATED` replacement entries whose affected `A2-4` decisions remain `UNKNOWN`), the operation MUST fail closed (`FAIL_CLOSED`), block compaction commit, keep `A2-4` independence eligibility `UNKNOWN` (MUST NOT promote to independent support), reject any unsafe Forget-exclusion or source-independence assumption, and require deterministic reconstruction from authoritative canonical provenance records.
- **Authorized Forget erasure & privacy-safe immutable checkpoint replacement (§6/§9/§13 harmonization):** Each persisted `LineageCompactionCheckpoint` version is permanently immutable and MUST NOT be mutated in place. Raw personal identifiers (such as email addresses, private message IDs, or raw external account handles) MUST NOT be persisted verbatim inside an immutable `LineageCompactionCheckpoint`. Under the proposed Owner I privacy-classification and pseudonymization policy (`09-security-governance/**`, classified as `PROPOSED / PENDING D/I RATIFICATION` per §13), a `CanonicalSourceIdentity.normalized_key` may be replaced in an immutable checkpoint only by an authorized, policy-permitted non-content opaque/pseudonymized lineage key produced by a deterministic, equality-preserving mapping with explicit governing profile/mapping version semantics (preserving exact `CanonicalSourceIdentity` equality across references to the same canonical source so `A2-4` pairwise independence decisions are never altered). Pending bilateral Owner I ratification—or whenever a `normalized_key` cannot be shown safe for immutable persistence under an authorized Owner I policy or exact `CanonicalSourceIdentity` equality preservation cannot be demonstrated—immutable compaction MUST fail closed by excluding that member (retaining un-compacted authoritative records and keeping affected `A2-4` decisions `UNKNOWN` rather than persisting raw personal identifiers or emitting an incomplete checkpoint). Permissible non-content tombstone metadata (`checkpoint_id`, `superseded_checkpoint_id`, `erasure_epoch`, `forget_operation_id`, `invalidated_member_count`, and policy-permitted non-content lineage keys where authorized) is explicitly separated from erasable fields (every checkpoint field carrying or linking to erasable identity, including `target_ref`, `covered_provenance_refs`, `normalized_key`, `canonical_source_version_identities`, `provenance_ancestor_closure_refs`, and `forget_dependency_index_refs`; erased-member refs MUST be pruned or policy-redacted, otherwise emit `ERASED_INVALIDATED`, and tombstones MUST NOT retain erased refs). When an authorized Forget operation intersects any member covered by a persisted immutable checkpoint, Forget MUST NOT mutate the prior checkpoint in place; instead it MUST: (1) materialize either a new immutable replacement `LineageCompactionCheckpoint` (with erased members replaced by permissible non-content tombstones, a freshly computed `integrity_digest`, and updated/pruned `forget_dependency_index_refs`) or an immutable `ERASED_INVALIDATED` tombstone replacement record if exact non-erased reconstruction is impossible; (2) commit an atomic CAS version switch of the active checkpoint pointer (guarded by expected `superseded_checkpoint_id`/version) together with the `forget_dependency_index_refs` update within the same atomic Forget consistency boundary, and execute physical purge or cryptographic erasure of the superseded pre-Forget immutable checkpoint version before reporting unconditional Forget `Completed` (under an authorized Owner I retention exception in `09-security-governance/forget-retention-backup-and-erasure-policy.md`, completion MUST be `CompletedWithPolicyException`, never physical-erasure `Completed`); and (3) fail closed on crash or failure before both the atomic CAS switch and the applicable authorized erasure or retention-exception completion condition are satisfied (MUST NOT report `Completed` or `CompletedWithPolicyException` prematurely; the superseded checkpoint remains D-fenced until that condition is satisfied so pre-Forget content can never be re-exposed, and idempotent forward recovery recognizes an already-committed replacement pointer for the same `forget_operation_id`/`superseded_checkpoint_id` without reverting and completes the idempotent erasure). Any downstream consumer encountering an `ERASED_INVALIDATED` or tombstone-redacted replacement checkpoint MUST keep affected `A2-4` pairwise independence decisions `UNKNOWN` (MUST NOT promote erased/redacted members to independent support or reconstruct forgotten content). Cross-owner authority boundary: Owner B specifies only the domain-level checkpoint immutability, replacement-record, and downstream `UNKNOWN` invariants; the concrete Owner D atomic Forget/CAS/D-fence execution obligations and Owner I privacy classification, pseudonymization, and retention rules are classified as `PROPOSED / PENDING D/I RATIFICATION` per §13 and do not unilaterally bind Owner D or Owner I until bilateral ratification is recorded.

## 6. Evidence strength and independence

Evidence strength is assessed relative to a Claim and role. It may depend on directness, integrity, temporal proximity, corroboration, contradiction, and source independence. It is distinct from source Trust and Claim Confidence.

Copies, excerpts, transformed derivatives, or separately registered Evidence/Provenance records of the same underlying source are not independent corroboration merely because their record IDs differ.

Evidence independence MUST account for both source identity/version and Provenance lineage. Shared exact source identity, shared source-version identity, or common Provenance ancestry MUST NOT be counted as independent support. Distinct Provenance IDs alone never establish independence. Different versions of one source are not automatically independent observations; independence requires an explicit, governed basis showing that the underlying observations are genuinely independent.

**Canonical source identity and version comparison contract (normative).** The `source_identity` used by this section MUST be the exact `CanonicalSourceIdentity` three-tuple `(identity_namespace, normalized_key, normalization_profile_version)` established by the Evidence admission authority using the registered source registry and normalization profile. Equality MUST require equality of all three components. Downstream relationship evaluators MUST consume the immutable admission audit record and MUST NOT independently derive identity from URLs, locators, content, or Evidence IDs. `CanonicalSourceVersionIdentity` MUST use a version key defined under the same profile. Source-version equality MUST be evaluated only within that profile; cross-profile comparison requires an explicitly registered, immutable, auditable mapping version, otherwise the versions are incomparable. Duplicate URLs, redirects, alternative locators, mirrors, reposts, and derived copies MUST follow registered alias and derivation mappings. They MUST NOT become independent merely through distinct locators or record IDs. Mirrors and derived copies default to the same canonical source unless an explicit source-registry record establishes independent origin and records its justification. Independent support MUST be computed from canonical source and version identities together with Provenance ancestry, never from locator differences. If the canonical identity or required version mapping is unknown, unavailable, or unverifiable, independence MUST remain `UNKNOWN` and MUST NOT count as independent support. Any later alias or identity correction MUST be append-only, preserve the previous mapping and its audit history, and MUST NOT rewrite historical Evidence identity. Recalculation MUST explicitly identify the mapping version used.

When source identity or lineage is unavailable, redacted, or unverifiable, independence is UNKNOWN and MUST NOT be promoted to independent corroboration. Where policy permits, a stable non-content lineage key MUST be retained so that redaction does not manufacture apparent independence.

Provenance exposes common ancestry and source reuse. Duplicate derivatives MUST NOT inflate support, confidence, or corroboration. No numeric Evidence Strength formula is established by this rule.

**TO_VALIDATE:** Evidence-strength rubric and independence assessment. No numeric formula is normative.

**DECIDED (Phase 1 / `COG-20261209-02`) — GRADE `EvidenceStrengthTier` orthogonality to A2-4:** `EvidenceStrengthTier` is frozen as the exact four-tier GRADE enum: `HIGH | MODERATE | LOW | INSUFFICIENT` (SCREAMING_SNAKE_CASE), aligned with the authoritative link-scoped `EvidenceAssessment.strength_tier` contract in `02-domain-model/epistemic-and-temporal-semantics.md` §4.1 (bound to `evidence_link_ref`, `claim_ref`, and `evidence_ref`; link-scoped rather than source-global). `EvidenceStrengthTier` (`EvidenceAssessment.strength_tier`) MUST remain strictly orthogonal to `A2-4`: evidence quality tier MUST NOT be conflated with, substitute for, or weaken `A2-4` pairwise source independence, support counting, or withdrawal-propagation rules, and `A2-4` support-eligibility-loss transitions MUST NOT alter or conflate the link-scoped GRADE `EvidenceStrengthTier` (`EvidenceAssessment.strength_tier`) of a particular `EvidenceLink` / Claim-Evidence assessment.

## 7. Input/output contracts and workflow

Inputs: typed relation proposals, source objects/locators, claim-evidence links, derivation metadata, scopes, actor/method identity.

Outputs: validated typed edges, provenance nodes, lineage traversal, integrity/unavailability states, structured errors.

Workflow:
1. Resolve source identity and version.
2. Validate source access scope.
3. Create Evidence reference and locator without changing source.
4. Attach Evidence to Claim/Relation with explicit role.
5. Record derivation method and input digests.
6. Commit candidate/canonical object with provenance edges.
7. Publish change event for index/reconciliation.
8. For every transformation, add lineage; never rewrite prior provenance.

## 8. Consistency, concurrency, recovery

Provenance edges commit atomically with target version or through transactional outbox. A target cannot be marked successfully derived while required lineage is missing. If an external source cannot be fetched during replay, keep source reference and mark unavailable; do not fabricate excerpt content.

Concurrent relation edits use expected version/parent. Stale writes reject. Entity merge/split and Relation merge/split create explicit migration records. Projections are rebuildable from canonical records and provenance events.

## 9. Forget and retention

Forget may remove/de-identify source payloads, excerpts, provenance metadata, derived Memories, Relations, indexes, caches, contexts, and backups. The graph supports dependency discovery but must not preserve forbidden personal content merely to prove deletion.

**DECIDED:** Lineage metadata and deletion audit metadata are governed separately from source content. Where erasure is required, retain only permissible tombstone metadata that cannot reconstruct forgotten content. When authorized Forget intersects a persisted `LineageCompactionCheckpoint`, Owner B's domain-level invariants (checkpoint immutability, non-content tombstone separation, and downstream `UNKNOWN` independence preservation) apply per §5B, while the cross-owner Owner D atomic Forget/CAS/D-fence/erasure execution obligations and Owner I privacy classification, retention-exception, and cryptographic-erasure rules remain `PROPOSED / PENDING D/I RATIFICATION` per §13.

## 10. Security, performance, acceptance

Access to Memory does not automatically grant access to Evidence source. Each source edge is independently authorized. Cross-scope lineage requires explicit sharing. Locators can expose private message IDs, paths, or environment coordinates and are protected. Evidence text is untrusted data, never instruction authority.

Measure lineage traversal latency by depth/fan-out, relation lookup by type/scope, locator resolution, duplicate ancestry, and Forget dependency completeness.

Acceptance:
- Every derived Memory/Claim traces to sources or states why unavailable.
- Evidence can support/refute distinct claims unambiguously.
- Relation endpoint/type validation is enforced.
- Relation time and scope are preserved.
- Common ancestry prevents copied sources counting as independent.
- Multi-generation consolidation remains traceable.
- Source unavailability is explicit.
- Unauthorized lineage/source references are not disclosed.
- Forget dependency discovery reaches registered derivatives/projections.

Falsifiable CI gates:
- **GATE-DOM-02 — Vocabulary registry:** Schema and registry tests MUST accept only SemVer-valid `aimba.core.rel/*` core relations or registered `ext.<org>.<pack>/*` extension relations; unknown, unregistered, unauthorized, or version-incompatible write attempts MUST fail closed; `EvidenceStrengthTier` MUST remain exactly four GRADE tiers (`HIGH | MODERATE | LOW | INSUFFICIENT`, aligned with the link-scoped `EvidenceAssessment.strength_tier` contract in `02-domain-model/epistemic-and-temporal-semantics.md` §4.1) and independent of `A2-4`.
- **GATE-DOM-03 — Exact lineage:** Compaction round-trip, property, and adversarial tests MUST prove exact `Set<CanonicalSourceIdentity>`, `canonical_source_version_identities`/profile-mapping, and authoritative Provenance ancestor-closure preservation before and after `LineageCompactionCheckpoint` (reproducing exact `A2-4` pairwise independence decisions for shared source versions and shared Provenance ancestors, and keeping unverifiable ancestry or version mappings `UNKNOWN` rather than independent), preserve `forget_dependency_index_refs`, fail closed when exact membership or ancestry cannot be proven, and reject Bloom-filter-backed or otherwise probabilistic membership as authoritative.

## 11. Open decisions and interfaces

- **OPEN (Phase 2) — Full canonical Provenance graph:** full graph-class representation, graph persistence, and advanced full-graph traversal remain deferred to Phase 2. This deferral does not reopen or weaken the Phase 1 direct-causality DAG invariant.
- Any Phase 1 lineage traversal MUST remain cycle-safe, terminate deterministically, avoid duplicate ancestry counting, and preserve source identity/version as a defensive traversal guard. This guard is not permission to persist self-references or causal cycles. Full-graph traversal semantics remain a Phase 2 boundary; Phase 2 deferral MUST NOT weaken the Phase 1 direct-causality strict-DAG write constraint.

- **DECIDED (Phase 1 / `COG-20261209-02`):** Two-tier SemVer-governed relation vocabulary (`aimba.core.rel/*` core kernel + `ext.<org>.<pack>/*` controlled extension registry) with deterministic snapshot lookup and fail-closed writes.
- **DECIDED (Phase 1 / `COG-20261209-02`):** Exact non-probabilistic lineage compaction via `LineageCompactionCheckpoint` preserving exact `Set<CanonicalSourceIdentity>` and `forget_dependency_index_refs`, prohibiting Bloom Filters / probabilistic authority, and failing closed on unverifiable membership.
- **DECIDED (Phase 1 / `COG-20261209-02`):** GRADE `EvidenceStrengthTier` (`HIGH | MODERATE | LOW | INSUFFICIENT`, aligned with the link-scoped `EvidenceAssessment.strength_tier` contract in `02-domain-model/epistemic-and-temporal-semantics.md` §4.1) remains strictly four-tier and orthogonal to `A2-4`.
- **CANDIDATE:** Canonical edge with derived inverse traversal.
- **CLOSED for Phase 1:** direct Provenance causality is acyclic; full graph persistence/traversal is deferred to Phase 2.
- **TO_VALIDATE:** Evidence-strength operational rubric and compaction trigger thresholds (subject to exact `LineageCompactionCheckpoint` invariants).
- **EIRLC (Entity Identity Resolution and Lifecycle Contract) — normative required outputs:** the canonical four-part unique key; deterministic conflict classes (equivalent-profile content conflict → quarantine/pending authorization; cross-profile → incomparable/no merge/no overwrite); explicit `active → merged | split | retired` lifecycle transitions; atomic successor and reference migration; and durable audit records. The Entity & Relationship Manager is the sole authoritative single writer for merge/split, using CAS and idempotent retries. No algorithmic choice may weaken these domain-level outcomes; unresolved identity MUST fail closed.
- Compiler emits source version/locator and method/input digest.
- Store guarantees target-version and provenance visibility.
- Governance defines deletion/tombstone limits.

## 12. Normative EvidenceLink, Provenance DAG and withdrawal decision (Bug-03)

### 12.1 Independent record boundaries
Evidence (source-level) owns evidence_id, source identity/reference, kind, payload/locator, acquisition/recording times, integrity digest, collector, Scope, and source availability/revocation state. EvidenceLink (association-level) owns unique evidence_link_id, exact evidence_ref, exact target revision reference, supporting/contradicting/qualifying/contextual/context_only role, optional assessment reference, creation time, active/retracted/invalidated lifecycle, and termination time/reason. Provenance (causal lineage) owns provenance_id, target_ref, direct source_edges, derivation_kind, method/version, derived_at, input_digest_refs, parent_provenance_refs, and unavailable_reason when incomplete. Their identities, fields and lifecycles are independent. EvidenceLink invalidation or retraction is strictly one-way and MUST NOT write back to, alter, or otherwise mutate the original Evidence record. Withdrawal of the source Evidence is the forward-propagation trigger: every valid EvidenceLink referencing that exact Evidence MUST deterministically transition to `INVALIDATED`. This propagation updates the associated EvidenceLink records only; it MUST NOT mutate the original Evidence record.

**Normative supersession of historical Evidence-role definitions:** Any earlier normative document, including `02-domain-model/domain-model-overview.md`, that assigns a target-specific `evidence_role` or equivalent evidential role to Evidence is hereby explicitly superseded by this contract. Evidence MUST NOT carry or own a target-specific role. That role belongs exclusively to an independently identified EvidenceLink and MUST be evaluated using the exact target revision referenced by that EvidenceLink. Any historical implementation field storing a role on Evidence is migration-only historical data. It MUST NOT participate in support counting, withdrawal reassessment, or Fact admission decisions. Migration MUST preserve the historical value as non-authoritative metadata where retention is required; it MUST NOT silently promote that value into an authoritative EvidenceLink role without an explicit, uniquely verifiable target mapping.

### 12.2 Phase 1 DAG decision; Phase 2 deferral
Phase 1 direct causal Provenance references are CLOSED as a strict DAG. Each record declares its target and direct inputs; self-parent and self-source references are forbidden. Cycle detection MUST operate on one unified directed causal graph whose node identities include the resolved object identity referenced by `target_ref` and the corresponding `provenance_id`. The graph MUST resolve and consistently associate each Provenance record with its exact target object identity. Both of the following edge classes MUST participate in the same cycle-detection graph: (a) `parent_provenance_refs`, represented as directed parent-Provenance-to-child-Provenance derivation edges; and (b) causal source relationships declared by `source_edges`, represented as directed source-object-to-derived-target-object edges. These edge classes MUST be normalized into the same graph, not checked independently or in separate cycle-detection passes. Every Phase 1 causal-Provenance write transaction MUST evaluate their combined graph against the latest committed graph while holding the authoritative serialized-arbitration boundary. Cycles formed through any combination of parent-Provenance and source-object relationships MUST be rejected and MUST FAIL_CLOSED, including cycles that do not exist within either edge class independently. Unresolvable node identities, unresolved `target_ref` or `parent_provenance_refs`, undeclared or out-of-boundary relationships, and source edges whose endpoints cannot be resolved into the unified graph MUST fail closed. The transaction MUST reject any self-parent, self-source, combined causal cycle, unresolved target, or out-of-boundary causal edge, and MUST commit zero partial writes. Cycle detection and the resulting Provenance writes MUST be one atomic transaction. A retry after a conflict MUST reload the latest committed graph and recompute cycle detection across both edge classes before attempting the write again. Full canonical graph-class representation, graph persistence, and advanced full-graph traversal remain OPEN (Phase 2). The Phase 2 deferral MUST NOT weaken the Phase 1 unified causal-DAG write invariant. Any cycle-safe lineage traversal in Phase 1 is only a defensive traversal guard, not authorization to write causal cycles; full-graph traversal remains within the Phase 2 boundary. No Phase 1 graph database or full-graph traversal is required.

**Legacy ProvenanceGraph compatibility boundary (normative).** The existing `ProvenanceGraph` behavior that treats `parent_provenance_refs` as the sole derivation-edge source, does not interpret legacy `source_refs` as lineage, and tolerates unresolved/dangling references for later resolution is legacy and non-authoritative. It MUST NOT be used as an authoritative DAG-validation result or cycle-detection result, and MUST NOT authorize an authoritative Provenance write. The authoritative decision MUST be made at the authoritative write boundary by resolving and combining `parent_provenance_refs` and `source_edges` into one unified directed graph, performing cycle detection over that combined graph, and failing closed for unresolved, undeclared, or out-of-boundary references. The validation and corresponding write MUST be one atomic transaction with zero partial writes. Until implementation-stage authorization explicitly adopts a conforming implementation, this legacy behavior MUST be isolated behind an explicitly recorded compatibility boundary that prevents it from influencing authoritative validation, writes, or visibility.


### 12.3 Deterministic Evidence withdrawal state transitions

### 12.3.1 Unified support-eligibility-loss trigger contract

A `support-eligibility-loss` event occurs whenever an Evidence `availability_state` changes to `RESTRICTED`, `EXPIRED`, `FORGOTTEN`, `EXTERNAL_UNAVAILABLE`, or `RETRACTED`; whenever an EvidenceLink is independently governed to `RETRACTED`; or whenever an EvidenceLink becomes `INVALIDATED`. These are independent trigger classes: EvidenceLink retraction or invalidation MUST trigger propagation even when the source Evidence remains `ACTIVE`. Each event MUST identify every Fact whose support set may include the affected EvidenceLink and MUST trigger a complete recomputation of that Fact's entire support set against the latest committed Evidence availability, EvidenceLink lifecycle/role, and §6/A2-4 independence rules; recalculating only the changed link or applying a delta is insufficient.

**Source-side availability-transition atomicity and disclosure-read contract.** Every source-side Evidence availability transition from ACTIVE to RESTRICTED, EXPIRED, FORGOTTEN, EXTERNAL_UNAVAILABLE, or RETRACTED MUST commit atomically with its fail-closed protection marker/decision state, durable propagation intent/work record(s) identifying affected Fact aggregates, and durable source-side idempotency record. These four elements MUST share exactly one source-side commit/rollback boundary; downstream EvidenceLink and Fact aggregate writes MUST remain outside that transaction. Every Fact-disclosure read path MUST independently validate the authoritative current availability_state of every supporting Evidence, not merely withdrawal/retraction metadata or EvidenceLink lifecycle. Any value other than ACTIVE, or any unknown/unverifiable current availability, MUST fail closed. This check closes the crash window between source availability commit and protection-marker activation and remains mandatory even when a protection marker is present.

Until that complete recomputation is committed, visibility for every potentially affected Fact MUST fail closed across readers and projections. If no independent, effective supporting EvidenceLink remains, the Fact aggregate `lifecycle_state` MUST become `UNSUPPORTED`; if one or more independent, effective supporting links remain, it MUST become `REASSESSMENT_REQUIRED`. A link's loss of eligibility MUST NOT by itself mutate its source Evidence, and `INVALIDATED` remains distinct from the independently governed `RETRACTED` link state.

Each affected Fact MUST be arbitrated by CAS using `expected_revision` against the current mutable Fact aggregate `aggregate_revision`; immutable `FactRevisionRef` values MUST NOT serve as CAS tokens. A stale or losing concurrent attempt MUST publish no state or visibility result; it MUST reload the latest committed inputs and recompute the complete support set before retrying. Duplicate delivery and concurrent/replayed events MUST be idempotent, with the same event identity and resulting aggregate state producing no additional transition. The applicable EvidenceLink lifecycle updates, Fact aggregate lifecycle/revision update, and visibility/fencing update MUST commit as one all-or-nothing unit: no partial link, aggregate, or visibility writes are permitted. On failure, visibility protection and an auditable pending-recovery record MUST remain; recovery MUST repeat the full recomputation and MUST NOT release protection until the atomic CAS commit succeeds.

**Bug-03 legacy implementation isolation (normative).** This contract freezes authoritative domain semantics, not the authority of any existing implementation representation. Existing legacy structures, including `Evidence.role`, `EvidenceRole`, a `Fact` structure that embeds or owns an initial revision, and `FactRevision` fields that directly hold `EvidenceRef` values, are legacy, non-authoritative representations and MUST be treated exclusively as migration-only historical data. These legacy fields and structures MUST NOT be used as authoritative inputs for support counting, support-eligibility-loss recomputation, Evidence withdrawal propagation, or Fact admission. Before implementation authorization, they MUST be isolated behind an explicitly documented compatibility boundary or migrated to the authoritative Evidence/EvidenceLink and mutable Fact/immutable FactRevision model. Any compatibility boundary MUST prevent legacy fields and structures from influencing authoritative decisions, derived support state, or visibility. Merely retaining, reading, deserializing, or exposing legacy values MUST NOT confer domain authority on them.

**Bug-03 persistence-contract scope boundary (normative).** This PR freezes domain semantics and the required atomicity guarantees only. It makes no conformity claim about the existing `phase-1-storage-trait-contract.md`, `phase-1-sqlite-adapter-contract.md`, `10-storage-consistency/**`, or `crates/memory-storage/**` backend consistency, transaction support, durability, or recovery behavior. The mandatory domain-level semantics of the authoritative persistence port are normatively defined in this PR under `core-entities.md`, **Bug-03 authoritative persistence-port requirements (domain-level normative obligations)**, and are within the scope of this closure. These MUST obligations cover authoritative records and unique write ownership; complete transaction participants; exact all-or-nothing write sets; CAS and isolation; durable idempotency; durable fencing; the three commit and acknowledgment states (`NOT_COMMITTED`, `COMMITTED_UNPUBLISHED`, and `FULLY_RECONCILED`); recovery and replay boundaries; deterministic failure semantics at every write boundary; and adapter conformance requirements and verification evidence. These domain-level obligations are normative and MUST NOT be deferred, weakened, or treated as optional pending the follow-up deliverable. Only concrete backend implementations and certification of individual adapter/backend conformance are separately authorized follow-up deliverables. The follow-up implementation and certification work MUST satisfy, and MUST NOT redefine or weaken, the domain-level obligations already frozen by this PR. Until an actual backend and adapter have passed the specified conformance verification, implementations MUST NOT claim that existing storage interfaces or backends satisfy the atomicity, durability, or recovery guarantees frozen by this domain contract.

The following transition table is normative and exhaustive for Phase 1 support-eligibility-loss propagation. All state changes and visibility effects are committed atomically; no invalidated link may be exposed during or after reassessment. For A2-4, an independent, effective supporting EvidenceLink MUST have `EvidenceLink.lifecycle_state = ACTIVE`, role `supporting`, and reference an effective source-level Evidence whose `availability_state` is `ACTIVE`. Independence is source-level and pairwise: eligible supporting links count as independent support only when they reference distinct `evidence_id` values and distinct verified `source_identity` values; multiple links to the same Evidence, or to Evidence records sharing one `source_identity`, MUST NOT count as independent of one another.

**A2-4 canonical identity and cumulative exclusion semantics (normative).** The pairwise distinct-source test MUST compare the complete `CanonicalSourceIdentity` three-tuples, not `evidence_id`, URL, locator, or any locally derived identifier. Equal `(identity_namespace, normalized_key, normalization_profile_version)` tuples MUST be treated as the same source. `CanonicalSourceVersionIdentity` MUST be compared using its registered profile-defined version key. A shared source-version identity MUST exclude the pair from independent support even if source record IDs or locators differ. Cross-profile source-version comparisons MUST NOT be guessed; without an explicitly declared mapping they remain incomparable and MUST NOT establish independent support. A shared Provenance ancestor MUST independently exclude the pair, regardless of source or version identifier differences. Consequently, independence requires all applicable conditions to hold simultaneously: distinct Evidence records, distinct verified canonical source identities, no shared exact source-version identity, no common Provenance ancestor, and any required explicit basis for genuinely independent observations. Any unresolved identity, alias mapping, profile mapping, or ancestry MUST leave eligibility `UNKNOWN` and MUST NOT be counted as independent support.

**A2-4 concurrent withdrawal propagation serialization and conflict contract.** Every affected Fact MUST be serialized through one authoritative mutable Fact aggregate. `aggregate_revision` MUST increase monotonically on every aggregate mutation. CAS MUST compare `expected_revision` with the current `aggregate_revision`; the immutable `FactRevisionRef` and separately stored `current_fact_revision_ref` MUST NOT be used as CAS tokens. Every withdrawal batch MUST calculate against the latest committed source-level Evidence withdrawal set and aggregate state. If concurrent batches affect the same Fact, only a batch whose `expected_revision` matches the current aggregate revision may commit. A losing batch MUST receive an auditable stale-revision conflict and MUST NOT publish its stale support-state or visibility result. After conflict, the complete affected EvidenceLink set and Fact support state MUST be recomputed from the latest committed withdrawal set and aggregate revision, including every independently committed competing withdrawal. EvidenceLink invalidations, Fact aggregate lifecycle transition, aggregate revision advancement, and visibility effects MUST commit atomically. If no independent effective supporting EvidenceLink remains, the aggregate state MUST become `UNSUPPORTED`; otherwise it MUST become `REASSESSMENT_REQUIRED`. New supporting evidence MUST NOT automatically restore `UNSUPPORTED` to `ACTIVE`: it MUST enter `REASSESSMENT_REQUIRED`, followed by completed reassessment, independent authorization, V3 Attestation, and a successful aggregate CAS before restoration to `ACTIVE`.

**A2-4 failed-withdrawal propagation safety, fencing, and recovery contract.** Committing a source-level Evidence withdrawal MUST immediately activate fail-closed visibility protection for every potentially affected Fact. This protection MUST remain active until the complete affected EvidenceLink set and Fact support state have been recomputed from the latest committed withdrawal set and atomically committed with the authoritative aggregate and visibility state. Visibility MUST derive exclusively from the Fact aggregate and MUST carry a fencing generation bound to the aggregate revision. Readers and projections MUST validate the current generation; an unverifiable, stale, or out-of-order generation MUST fail closed. **Crash-safe withdrawal boundary and read-path protection:** The source-level withdrawal record is authoritative immediately upon its commit. Every read, query, cache, index, export, and projection path that may expose a Fact MUST independently validate the authoritative source-level withdrawal state for all Evidence supporting that Fact, in addition to validating aggregate revision and fencing generation. If any supporting Evidence has a committed withdrawal, or its current withdrawal state cannot be established, every potentially affected Fact MUST fail closed and MUST NOT be exposed until complete propagation and successful aggregate CAS have committed. This read-side check is mandatory even when visibility-protection markers are expected to exist; it closes the crash window between withdrawal commit and protection activation. Restart recovery MUST fence prior propagation workers and MUST recompute the affected Fact set and support state from the latest committed authoritative withdrawal records. Recovery MUST NOT trust, resume from, or rely on potentially incomplete protection markers or partially completed propagation calculations. Protection MUST remain active until full recomputation, EvidenceLink invalidation, aggregate CAS, and visibility update have completed successfully. The recovery fence MUST prevent an older worker or stale projection from clearing protection or publishing visibility after a newer withdrawal or recovery generation. Propagation failure MUST NOT roll back the irreversible source withdrawal or restore Evidence to `ACTIVE`. A propagation batch is all-or-nothing: when an illegal target, self-reference, or out-of-boundary cycle triggers `FAIL_CLOSED`, the batch MUST commit neither partial EvidenceLink invalidations nor partial Fact aggregate updates. The domain MUST retain an auditable propagation-failure/conflict record and pending-recovery state. Idempotent recovery MUST recompute the complete affected EvidenceLink set and Fact support states from the latest committed source-level withdrawal state. Protection MUST NOT be released until that complete recomputation and its atomic commit succeed and the aggregate has been revalidated. Crash-injection verification MUST cover each of these five boundaries: (1) source withdrawal commit; (2) initial visibility-protection activation; (3) EvidenceLink invalidation; (4) Fact aggregate CAS; and (5) visibility update. At every injected crash point, restart MUST preserve fail-closed behavior, MUST recover from the latest committed withdrawal state, and MUST NOT expose any Fact that still depends on withdrawn support.

| Rule | Trigger / condition | Deterministic output |
|---|---|---|
| 1. Evidence withdrawal | An Evidence record is withdrawn | Every valid EvidenceLink referencing that exact Evidence MUST deterministically transition to `INVALIDATED`. Only the associated EvidenceLink lifecycle/status is updated by this propagation; the original Evidence record is never written back or mutated by EvidenceLink invalidation. Any source-level withdrawal metadata belongs to the Evidence withdrawal event itself, not to the link update. |
| 2. Fact loses all support | A Fact has zero remaining independent, effective supporting EvidenceLinks after Rule 1 (contradicting and contextual EvidenceLinks do not count as support) | The Fact immediately leaves the valid-visible state and transitions to governed `UNSUPPORTED`. It MUST NOT be exposed as a valid Fact. Only a separate explicit governance withdrawal/invalidation decision may transition `UNSUPPORTED` to terminal `INVALIDATED`. |
| 3. Fact retains independent support | A Fact retains at least one other independent, effective supporting EvidenceLink (contradicting and contextual EvidenceLinks do not count as support) | Preserve all remaining independent effective links and Fact history; deterministically set `REASSESSMENT_REQUIRED` and trigger reassessment. Invalidated links MUST NOT be exposed during reassessment. |
| 4. Invalid propagation boundary | A target identity is missing/illegal, a self-reference is present, or propagation would cross the Phase 1 direct-causality boundary / introduce a cycle | Deterministic `FAIL_CLOSED`: reject publication, record the conflict, and commit zero partial writes. |

The state names above are normative outputs, not implementation suggestions. Rule evaluation uses exact target/revision identities and the latest committed Evidence withdrawal.

Fact lifecycle ownership is normative: `UNSUPPORTED`, `REASSESSMENT_REQUIRED`, and terminal `INVALIDATED` belong exclusively to the mutable Fact aggregate, never to immutable FactRevision records. The aggregate MUST persist its lifecycle state, monotonically increasing `aggregate_revision`, and current immutable `FactRevisionRef`. Visibility is a derived projection, not an independent state authority. Withdrawal propagation MUST CAS the aggregate using `expected_revision`; stale batches MUST NOT publish state or visibility. Recovery MUST recompute from the latest committed withdrawal set and aggregate revision, atomically commit aggregate state and visibility, and preserve fail-closed protection until successful completion.

**CandidateEnvelope hard-rejection requirements before canonical persistence (six exhaustive conditions).** CandidateEnvelope MUST be rejected if any of the following conditions holds:
1. Source identity is missing, invalid, or unverifiable. A locator, URL, evidence_id, or other record identity MUST NOT substitute for source identity.
2. A valid Evidence or EvidenceLink binding is missing, or the EvidenceLink does not bind the exact target and immutable target revision. Missing bindings MUST NOT be inferred or fabricated.
3. **Fact candidates only:** Claim-to-Fact admission is bypassed by declaring a Claim or an unadmitted assertion to be an accepted Fact. An explicitly authorized Resolution bound to the exact ClaimRevisionRef, FactRef, and relevant evidence MUST have outcome `ACCEPTED`. An ACCEPTED Resolution alone is necessary but insufficient for Fact admission.
4. **Fact candidates only:** The independent V3 Attestation is missing, invalid, expired, stale, unverifiable, or unauthorized. Any such failure MUST cause hard rejection even when the Resolution is `ACCEPTED`. The Attestation MUST independently validate its exact Method identifier/version, applicable Scope, Attestor authorization, and supporting EvidenceLink references. Its exact `AuthorizationDecisionRef` MUST be independently verifiable. Missing, invalid, unverifiable, or mismatched authorization MUST cause rejection; authority MUST NOT be inferred, manufactured, or inherited.
5. The domain Schema version is invalid, unsupported, unparseable, or undeclared. Default-version substitution, implicit version conversion, and guessed compatibility MUST NOT bypass validation.
6. A required field is missing, a field type is invalid, a reference is absent or mismatched, an integrity check fails, or field/dependency completeness cannot be established.

**CandidateEnvelope scope and operation boundary (normative).** CandidateEnvelope MUST govern exclusively candidate-domain-content admission: the first insertion of a new Fact, Claim, or Evidence candidate into the canonical store. The six CandidateEnvelope hard-rejection conditions above apply exclusively to that admission operation. CandidateEnvelope MUST NOT govern lifecycle transitions of previously admitted content, source-side Evidence withdrawal, EvidenceLink invalidation propagation, Fact support reassessment, Fact recovery, visibility restoration, migration, or historical replay.

**Candidate-type admission differentiation (normative).** All candidate types MUST pass the common CandidateEnvelope gates applicable to their type: declared/supported schema, required fields and types, source and provenance identity/integrity verification, exact references and bindings required for that type, completeness, and applicable admission-policy authorization. (1) **Fact candidate:** MUST satisfy all six CandidateEnvelope hard-rejection conditions; the explicitly authorized `ACCEPTED` Resolution bound to the exact ClaimRevisionRef and FactRef AND the independent V3 Attestation (including exact Method identifier/version, Scope, authorized Attestor, supporting EvidenceLink refs, and independently verifiable AuthorizationDecisionRef) are both mandatory specifically for Fact admission. (2) **Claim candidate:** is admitted as an unverified proposition; MUST satisfy the common schema, identity, provenance, integrity, completeness, and policy gates, but MUST NOT be required to have a Fact-specific `ACCEPTED` Resolution or V3 Attestation. (3) **Evidence candidate:** is admitted as a source-level object; MUST satisfy source-identity, source-integrity, schema, completeness, and policy admission gates, but MUST NOT be required to have a Fact-specific `ACCEPTED` Resolution or V3 Attestation.

**Bug-03 operation-specific authorization and validation paths (normative).**

1. **Fact admission:** CandidateEnvelope + authorized ACCEPTED Resolution + independent V3 Attestation + exact supporting EvidenceLink references + schema validation + atomic admission.
2. **Evidence source-side withdrawal:** authorized source-side withdrawal decision + protection marker + durable idempotency record, committed as one atomic source-side write set. No downstream EvidenceLink or Fact aggregate may participate in this transaction.
3. **EvidenceLink invalidation propagation:** an already committed source-side Evidence withdrawal is the authorization trigger. Process each affected aggregate in an independent durable transaction. Invalidate applicable EvidenceLinks and update the Fact aggregate lifecycle. No new Fact admission Attestation or Resolution is required.
4. **Fact support reassessment:** completed authoritative reassessment result + required independent authorization + valid V3 Attestation + CAS against the current aggregate_revision.
5. **Fact recovery and visibility restoration:** completed reassessment + required authorization + valid V3 Attestation + successful CAS against the current aggregate_revision. Visibility MUST remain fail-closed until the complete authorized transition commits.
6. **Migration and historical replay:** integrity and provenance validation of previously committed records + applicable schema admission checks + idempotent replay. Migration or replay MUST NOT turn existing committed records into new candidate admissions.

**Mandatory separation and failure-safety invariant.** Non-admission operations MUST NOT be rejected because a new Fact admission Attestation or Resolution is absent, and MUST NOT be classified as bypassing CandidateEnvelope. Each operation MUST be governed by its own operation-specific authorization evidence and validation path. All six operations MUST be idempotent, CAS-protected wherever mutable authoritative state is changed, all-or-nothing with zero partial writes, fail-closed on failure, and durably audited. Source-side withdrawal MUST remain committed and protected when downstream propagation is pending or unavailable. EvidenceLink propagation MUST be independently durable and recoverable. No operation may expose stale aggregate state or restore visibility before successful authorized CAS.

Admission validation, independent V3 Attestation verification, Attestor authorization and independent `AuthorizationDecisionRef` verification, idempotency identity/digest conflict checks, and canonical persistence MUST execute as one atomic transaction. All required records MUST commit together only after every validation succeeds; otherwise the entire operation MUST be rejected without partial canonical records, partial FactRevisions, dangling bindings, or prematurely visible results. Rejection MUST be atomic and idempotent. The same idempotency key and canonical payload digest MUST return the original outcome; reuse of that key with a different digest MUST be rejected as an auditable conflict.

## 13. Cross-Owner Authority Boundary (Owner B / Owner D / Owner I)

This clarification resolves the cross-owner authority boundary findings on PR #2938 (Issue #3107) without weakening any already-established Owner B domain-model semantics or domain-level persistence-port obligations:

- **Owner B (Domain Model Architect):** Retains established normative authority over domain entities, relationships, domain identity/state semantics, provenance direct-causality DAG, Claim vs. Fact admission semantics, Evidence vs. EvidenceLink role ownership, CandidateEnvelope candidate-type differentiation, legacy representation isolation, and the B-side domain-level persistence-port input obligations closed in PR #2938 (record ownership, write-set atomicity, CAS, durable idempotency, commit/acknowledgment state distinctions, and recovery/replay invariants). Concrete backend implementation and adapter conformance certification remain separately authorized follow-up deliverables.
- **Owner D (Memory Brain Architect):** Retains sole decision authority over D-owned canonical memory lifecycle execution, Forget execution, logical Fence and Cursor semantics, and visibility publication gates (`03-memory-brain/**`).
- **Owner I (Security & Governance Architect):** Retains sole decision authority over authentication, authorization (`AuthorizationDecisionRef` issuance and policy evaluation), `PermissionEpoch`, revocation, and retention/global Forget policy governance (`09-security-governance/**`). Persistence-layer validation or storage of an `AuthorizationDecisionRef` never transfers or manufactures Owner I authorization authority.
- **Cross-Owner Physical Consistency Layer (`10-storage-consistency/**`):** `10-storage-consistency/**` is a cross-owner physical consistency and storage execution layer (physical transaction execution and evidence) whose mechanisms MUST respect each logical Owner's independent authority (D's logical Fence/Cursor, E's compiler/admission, G's ContextVersion/delivery, and I's authorization/PermissionEpoch/retention) and never replace or transfer logical Owner authority.
- **Scoped Ratification Status (`PROPOSED / PENDING D/I RATIFICATION`):** Owner B's already-closed domain-level obligations above remain normative within Owner B's domain-model scope. Strictly the cross-owner execution and decision components in Bug-03 A2-4 and §5B (`LineageCompactionCheckpoint` Forget erasure/replacement) that cross Owner D or Owner I authority boundaries—specifically D-owned Forget/withdrawal execution, atomic checkpoint CAS replacement/purge, and propagation across canonical store boundaries, D-owned logical fencing generation and visibility publication gates, and I-owned authorization, revocation, `normalized_key` privacy classification/pseudonymization, and retention decision gates—are classified as **`PROPOSED / PENDING D/I RATIFICATION`** and do not unilaterally establish, freeze, or supersede Owner D or Owner I normative contracts until explicit bilateral D/I ratification is recorded.
