---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-457/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3762 (CM19-02); Owner adjudication and runtime verification pending."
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
    canonical_scope: "claim-identity-classification-and-entity-merge-split-lineage-contract"
    canonical_scope_id: "domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract"
    canonical_scope_keywords:
      - "cm19-02"
      - "claim-identity"
      - "ci-01-ci-13"
      - "entity-merge-split"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md"
---

# Deterministic CI-01..CI-13 Claim Identity Classification and Entity Merge/Split Redirect Lineage Contract

- Source: [Normative source specification](../../../02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md)
- Source revision: 71571921ea4968cb618fc3694f523db916cd28e2
- Owner: Owner B (Primary, Domain Model); Owner D/E/F/G/I (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3762` (`CM19-02`); invariants `I-04`, `I-05`, `I-13`, `I-14`, `I-16`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `02-domain-model/domain-model-overview.md`, `02-domain-model/phase-2-domain-extension.md`, `02-domain-model/core-entities.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `CM19-02` normative gaps for Issue `#3762` on baseline `origin/release/2026-12-10 @ acf223d17` (invariants `I-04`, `I-05`, `I-13`, `I-14`, `I-16`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.

- **Non-overlap boundary**: Does not duplicate CM16-01 (#3490 memory taxonomy), CM18-01 (#3655 relation vocabulary & provenance DAG), or CM18-02 (#3657 Claim recovery & bi-temporal query). Focuses exclusively on deterministic CI-01..CI-13 classification envelopes, fail-closed ambiguity rejection, and Entity merge/split redirect lineage without mutating historical ClaimRevisionRef.

### 1.1 Exact Baseline Gap Anchors

- `02-domain-model/domain-model-overview.md` §2.4 L76–L150: `CI-01..CI-13` currently has prose principles only, lacking field-level `ClaimIdentityClassificationDecisionEnvelope`, ambiguity isolation, and `CI-08` dual-scope authorization proof binding.
- `02-domain-model/phase-2-domain-extension.md` §3.1 L62–L79 & §3.3 L103–L119 (L119 `PENDING CROSS-OWNER DECISION` with D) + `02-domain-model/core-entities.md` §6 L139–L155: single-field `merged_into_entity_id` cannot represent many-to-one merge audit chains, unmerge compensation, or controlled post-split reference allocation and `UNALLOCATED_AMBIGUOUS` quarantine.

## 2. Production Failure Modes Prevented

1. **FM-01 (Non-deterministic classifier silent fallback to `NEW_REVISION`)**: LLM uncertainty on polarity (`CI-04`), quantifiers (`CI-05`), or temporal qualifiers (`CI-07`) silently falls back to `NEW_REVISION`, polluting Claim identity and conflict coexistence (violates `I-14`).
2. **FM-02 (`CI-08` silent cross-scope transfer privilege escalation)**: In-place mutation of `ClaimRef` scope or cross-scope revision chain reuse without dual-side source/target authorization leaks high-sensitivity evidence (violates `I-13`).
3. **FM-03 (In-place Entity merge overwriting historical `ClaimRevision`)**: `UPDATE` mutates historically accepted subject references, destroying immutable digests and unmerge replayability (violates `I-04`/`I-05`).
4. **FM-04 (Unredirected Entity split orphaning or heuristic misallocation)**: Splitting conflated entities and silently attaching via similarity heuristics or leaving dangling active references causes non-replayable misattribution (violates `I-14`/`I-16`).

## 3. Normative Field-Level Contracts

### 3.1 `ClaimIdentityClassificationDecisionEnvelope`

The classifier MUST bind `(candidate_proposition_canonical_digest, baseline_claim_revision_ref, rule_engine_version, normalization_profile_version)` to guarantee deterministic evaluation, and MUST enumerate all `CI-01..CI-13` dimension states (`UNCHANGED | CHANGED_SUBSTANTIVE | CHANGED_PRESENTATIONAL | AMBIGUOUS`).

The decision output MUST be strictly tri-state: `NEW_CLAIM | NEW_REVISION | AMBIGUOUS_REJECTED_FOR_GOVERNANCE`. Any substantive change in `CI-01..CI-08` MUST yield `NEW_CLAIM`; any ambiguity MUST yield `AMBIGUOUS_REJECTED_FOR_GOVERNANCE` (with `governance_ticket_ref` routed to Owner D), and silent fallback to `NEW_REVISION` MUST NOT occur.

When `CI-08` is triggered, the envelope MUST carry `scope_transition_proof` (both source and target Owner I `AuthorizationDecisionRef`), and Owner F/G consumers MUST consume only the exact `resulting_claim_revision_ref`.

### 3.2 `EntityMergeRedirectAndSuccessorContract`

Entity merge and unmerge operations MUST be recorded as append-only `EntityRedirectRecord` entries (`operation_kind ∈ {MERGE_REDIRECT, UNMERGE_COMPENSATION}`), permanently freezing the source `EntityRef` as `merged` which MUST NOT be reused; `historical_rewrite_policy: FORBIDDEN_IMMUTABLE_HISTORY` MUST forbid rewriting historical `ClaimRevisionRef`.

Before commit, Owner D MUST verify absence of self-loops or multi-hop cycles and enforce `redirect_hop_count <= max_redirect_hops` (initial recommendation `<= 3`, marked `[TO_VALIDATE]` per `I-22`); cross-scope merges MUST attach dual-side Owner I authorization references.

### 3.3 `EntitySplitAllocationAndLineageContract`

Entity split MUST freeze the source `EntityRef` as `split` and declare `len(child_entity_refs) >= 2` (`max_split_fanout [TO_VALIDATE]`); every active downstream reference of the source entity MUST be explicitly accounted for (`ALLOCATED | DUPLICATED_EXPLICIT | UNALLOCATED_AMBIGUOUS`), and `HEURISTIC_SIMILARITY` allocation MUST NOT be used.

Any `UNALLOCATED_AMBIGUOUS` reference MUST bind a `quarantine_ticket_ref` into the governance queue and fail closed on `CurrentCanonical` resolution with `SPLIT_AMBIGUOUS` (aligned with `02-domain-model/fact-retraction-propagation-and-relation-registry-contract.md` §4.2); Owner F/G read paths MUST NOT include quarantined references in deterministic context assembly, and historical exact `ClaimRevisionRef` entries MUST preserve their original `EntityRef`.

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**: `ERR_CLAIM_CLASSIFICATION_AMBIGUOUS`, `ERR_CLAIM_CLASSIFICATION_NONDETERMINISTIC`, `ERR_CLAIM_SILENT_REVISION_FALLBACK_FORBIDDEN`, `ERR_CLAIM_CROSS_SCOPE_TRANSFER_UNAUTHORIZED`, `ERR_CLAIM_REVISION_EXACT_REF_REQUIRED`, `ERR_ENTITY_REDIRECT_CYCLE_DETECTED`, `ERR_ENTITY_REDIRECT_DEPTH_EXCEEDED`, `ERR_ENTITY_HISTORY_MUTATION_FORBIDDEN`, `ERR_ENTITY_SPLIT_COVERAGE_INCOMPLETE`, `ERR_ENTITY_SPLIT_HEURISTIC_ALLOCATION_FORBIDDEN`

1. **`GATE-CM19-02-01`**: CI-01..CI-13 full & ambiguity vector replay 100% deterministic; zero substantive change falls into NEW_REVISION; zero silent ambiguity fallback.
2. **`GATE-CM19-02-02`**: CI-08 missing source/target authorization or reusing old ClaimRef 100% rejected with zero source-scope private evidence leakage.
3. **`GATE-CM19-02-03`**: Self-loops, multi-hop cycles, exceeding max_redirect_hops, and source EntityRef reuse 100% rejected.
4. **`GATE-CM19-02-04`**: Historical ClaimRevisionRef byte digests 100% unchanged across merge/unmerge/split and unmerge replays cleanly.
5. **`GATE-CM19-02-05`**: Split omitting active references or using heuristic allocation 100% rejected; UNALLOCATED_AMBIGUOUS 100% isolated from deterministic assembly.
6. **`GATE-CM19-02-06`**: Stage 1 spec & docs/{en,zh-CN}/ mirrors satisfy I-23/I-24; hop/fanout limits marked [TO_VALIDATE] per I-22.

## 5. External Authoritative References

- [Wikidata Help:Merge](https://www.wikidata.org/wiki/Help:Merge/en)
- [Wikibase Architecture](https://wmde.github.io/wikidata-wikibase-architecture/systems/Repository/05-Building_Block_View.html)
- [Wikidata Help:Conflation](https://www.wikidata.org/wiki/Help:Conflation)
- [W3C OWL 2 Structural Specification](https://www.w3.org/TR/owl2-syntax/)
- [Halpin et al., ISWC 2010 — When owl:sameAs Isn't the Same](https://dblp.org/rec/conf/semweb/HalpinHMMT10)
- [ISO/IEC TR 19583-21:2025 (ISO/IEC 11179-3/-31/-32)](https://committee.iso.org/ru/standard/87339.html)
- [W3C PROV-O Ontology](https://www.w3.org/TR/prov-o/)
