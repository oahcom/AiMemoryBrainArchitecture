---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "Owner B"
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
      last_verified_date: "2026-12-10"
      last_verification_note: "GOV-DOC-002 document_metadata backfill for Stage 1 normative contract."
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
    canonical_status: Canonical
    canonical_scope: "Deterministic CI-01..CI-13 claim identity classification and entity merge/split redirect lineage contract (CM19-02, #3762)"
    canonical_scope_id: "domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract"
    canonical_scope_keywords:
      - claim-identity
      - ci-01-ci-13
      - entity-merge-split
      - cm19-02
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md"
    zh-CN: "docs/zh-CN/02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md"
---
# Deterministic CI-01..CI-13 Claim Identity Classification and Entity Merge/Split Redirect Lineage Contract (CM19-02)

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3762` (`CM19-02`, Owner B; co-sign Owners D/E/F/G/I).
- **Stage 1 Scope**: Formalizes the deterministic `CI-01..CI-13` claim identity classification envelope, fail-closed ambiguity rejection, and immutable-history Entity merge/unmerge/split redirect lineage.
- **Explicit Non-Overlap**: Does not duplicate `CM16-01` (`#3490`), `CM18-01` (`#3655`), or `CM18-02` (`#3657`). Stage 2 back-links update `02-domain-model/domain-model-overview.md`, `02-domain-model/phase-2-domain-extension.md`, and `02-domain-model/core-entities.md`.
- **Governing Invariants**: `I-04`, `I-05`, `I-13`, `I-14`, `I-16`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: `max_redirect_hops` (initial suggestion `<= 3`) and `max_split_fanout` are tagged `[TO_VALIDATE]` (`I-22`).

## 2. `ClaimIdentityClassificationDecisionEnvelope` (`CI-01..CI-13`)
1. **Deterministic Evaluation Binding**:
   - Binds `(candidate_proposition_canonical_digest, baseline_claim_revision_ref, rule_engine_version, normalization_profile_version)` and enumerates all `CI-01..CI-13` dimensions as `UNCHANGED | CHANGED_SUBSTANTIVE | CHANGED_PRESENTATIONAL | AMBIGUOUS`.
2. **Strict Tri-State Verdict**:
   - Outputs `NEW_CLAIM | NEW_REVISION | AMBIGUOUS_REJECTED_FOR_GOVERNANCE`.
   - Any substantive change in `CI-01..CI-08` forces `NEW_CLAIM`; any `AMBIGUOUS` dimension forces `AMBIGUOUS_REJECTED_FOR_GOVERNANCE` with `governance_ticket_ref` routed to Owner D. Silent fallback to `NEW_REVISION` is strictly forbidden.
3. **Cross-Scope Proof (`CI-08`)**:
   - Triggering `CI-08` requires `scope_transition_proof` carrying independent source and target Owner I `AuthorizationDecisionRef` records; reusing the prior `ClaimRef` across scopes is forbidden (`I-13`). Owners F/G consume exact `resulting_claim_revision_ref` only.

## 3. `EntityMergeRedirectAndSuccessorContract`
1. **Append-Only Redirect & Unmerge**:
   - Records `EntityRedirectRecord` (`operation_kind` in `{MERGE_REDIRECT, UNMERGE_COMPENSATION}`), permanently freezes the source `EntityRef` as `merged` (never reused), and enforces `historical_rewrite_policy: FORBIDDEN_IMMUTABLE_HISTORY` so historical `ClaimRevisionRef` digests remain byte-identical (`I-04`/`I-05`).
2. **Acyclic Bounded Resolution & Cross-Scope Auth**:
   - Before Owner D commits, verifies zero self-loops or multi-hop cycles and `redirect_hop_count <= max_redirect_hops [TO_VALIDATE]`. Cross-scope merges require dual-sided Owner I authorization references.

## 4. `EntitySplitAllocationAndLineageContract`
1. **Exhaustive Active Reference Allocation**:
   - Freezes source `EntityRef` as `split` with `len(child_entity_refs) >= 2` (`max_split_fanout [TO_VALIDATE]`) and explicitly classifies every active downstream reference as `ALLOCATED | DUPLICATED_EXPLICIT | UNALLOCATED_AMBIGUOUS`.
   - `HEURISTIC_SIMILARITY` auto-allocation is forbidden (`I-14`/`I-16`).
2. **Quarantine & Immutable History**:
   - `UNALLOCATED_AMBIGUOUS` references MUST carry `quarantine_ticket_ref` and are excluded from deterministic F/G context assembly. Exact historical `ClaimRevisionRef` records retain the original source `EntityRef`.

## 5. Fail-Closed Error Codes and Falsifiable Gates
- **Error Codes**: `ERR_CLAIM_CLASSIFICATION_AMBIGUOUS`, `ERR_CLAIM_CLASSIFICATION_NONDETERMINISTIC`, `ERR_CLAIM_SILENT_REVISION_FALLBACK_FORBIDDEN`, `ERR_CLAIM_CROSS_SCOPE_TRANSFER_UNAUTHORIZED`, `ERR_CLAIM_REVISION_EXACT_REF_REQUIRED`, `ERR_ENTITY_REDIRECT_CYCLE_DETECTED`, `ERR_ENTITY_REDIRECT_DEPTH_EXCEEDED`, `ERR_ENTITY_HISTORY_MUTATION_FORBIDDEN`, `ERR_ENTITY_SPLIT_COVERAGE_INCOMPLETE`, `ERR_ENTITY_SPLIT_HEURISTIC_ALLOCATION_FORBIDDEN`.
- **Gates**:
  - `GATE-CM19-02-01`: 100% deterministic replay across `CI-01..CI-13` and ambiguity vectors; zero substantive changes routed to `NEW_REVISION`, zero silent fallbacks.
  - `GATE-CM19-02-02`: `CI-08` missing source/target auth or attempting `ClaimRef` reuse 100% rejected with zero cross-scope evidence leakage.
  - `GATE-CM19-02-03`: Self-loops, multi-hop cycles, `max_redirect_hops` violations, and source `EntityRef` reuse 100% rejected.
  - `GATE-CM19-02-04`: Historical `ClaimRevisionRef` byte digests remain 100% unchanged across merge/unmerge/split with full Unmerge audit replay.
  - `GATE-CM19-02-05`: Incomplete split coverage or heuristic allocation 100% rejected; `UNALLOCATED_AMBIGUOUS` 100% excluded from deterministic assembly.
  - `GATE-CM19-02-06`: Bilingual `docs/{en,zh-CN}/` mirror parity (`I-23`/`I-24`) and `[TO_VALIDATE]` hop/fanout bounds (`I-22`).
