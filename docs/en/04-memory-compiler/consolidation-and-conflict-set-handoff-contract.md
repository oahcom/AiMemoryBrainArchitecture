---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
    source: "04-memory-compiler/consolidation-and-conflict-set-handoff-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/consolidation-and-conflict-set-handoff-contract.md"
---
- Source: [`04-memory-compiler/consolidation-and-conflict-set-handoff-contract.md`](../../../04-memory-compiler/consolidation-and-conflict-set-handoff-contract.md)
- Source revision: 25ad5e333f0b944af91a81b148dad52b59f6af93

# Compiler Consolidation Candidate Synthesis, Neutral `ConflictSet` Handoff & 4-Checkpoint `I-20` Gate Contract (`CM17-04`)

- **Tracking Issue**: `#3540` (`CM17-04`, resolves `E-OPEN-01`)
- **Stage 1 Zero-Collision Delivery**: Standalone `Non-Canonical` Stage-1 normative draft closing `E-OPEN-01` in `04-memory-compiler/README.md` and `04-memory-compiler/compiler-overview.md` (Stage 2 canonical ratification and back-links deferred until overlapping open PRs land).
- **Explicit Zero-Overlap Boundary**: Strictly disjoint from `CM15-03 (#3419)` (entity resolution/alias merge), `CM15-04 (#3420)` (extraction pipeline/error budgets), and `CM16-02`/`CM16-03`.
- **Invariants**: `I-04`, `I-05`, `I-06`, `I-14`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner E`; Co-signers `Owner D`, `Owner B`, `Owner F`, `Owner G`, `Owner I`.

## 1. `CompilerConsolidationCandidateSynthesisContract`

- **Deterministic Neutral Output**: Content-addressed `consolidation_candidate_id` with `output_envelope_class` (`NEUTRAL_CANDIDATE_PROPOSITION | NEUTRAL_EXTRACTION_IR`) and an explicit `authority_boundary_guard` forbidding `ClaimRef`/`FactRef` minting or confidence-to-Fact promotion.
- **Provenance & Outlier Preservation**: Preserves complete `source_episodic_candidate_refs[]` (`I-04`/`I-05`); dissenting/outlier episodes follow `unmerged_outlier_disposition` (`PRESERVE_AS_STANDALONE_CANDIDATE | ATTACH_AS_DISSENTING_EVIDENCE`) and are never silently discarded.
- **Clustering Thresholds (`I-22`)**: `min_cluster_support_count [TO_VALIDATE]` and `cluster_similarity_threshold [TO_VALIDATE]`.

## 2. `ConflictSetProposalAndDAuthorityHandoffContract`

- **Neutral Proposal Envelope**: `CandidateConflictProposal` carries `emitter_owner: OWNER_E_MEMORY_COMPILER`, `authority_receiver: OWNER_D_CONFLICT_SET_AUTHORITY`, `conflict_type` (`DIRECT_CONTRADICTION_REBUT | PREMISE_UNDERCUT | TEMPORAL_SUPERSEDENCE_CANDIDATE | ENTITY_ATTRIBUTE_COLLISION | SCOPE_OVERLAP_AMBIGUITY`), and `competing_candidate_refs[]` (cardinality `>= 2`).
- **Silent-Overwrite Guard (`I-14`)**: `silent_overwrite_guard` forbids compiler-side winner selection or dropping competing candidates; Owner E outcome states remain strictly orthogonal to Owner D's `ConflictSet` resolution lifecycle.

## 3. `ConsolidationForgetAndIdempotencyGateContract`

- **4-Checkpoint `I-20` ForgetFence**: Mandatory fence verification at:
  1. `WINDOW_OPEN`
  2. `PRE_CLUSTER`
  3. `PRE_SYNTHESIS_COMMIT`
  4. `PRE_D_HANDOFF`
  Any fence hit—or any `UNKNOWN` / `UNAVAILABLE` ForgetFence authority state—MUST fail closed and execute `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES` with zero forgotten-content echo in logs, summaries, or proposals.
- **Idempotency & Windowing (`I-16`, `I-22`)**: Deterministic `idempotency_key` guarantees identical candidate IDs across window replays; `window_duration_sec [TO_VALIDATE]`, `window_max_candidates [TO_VALIDATE]`, and `window_lateness_grace_sec [TO_VALIDATE]`.

## 4. Falsifiable Acceptance Gates (`GATE-CM17-04-01`..`06`)

1. **`GATE-CM17-04-01`**: Consolidation emits strictly `NEUTRAL_CANDIDATE_PROPOSITION` or `NEUTRAL_EXTRACTION_IR`; any `ClaimRef`/`FactRef` minting fails closed.
2. **`GATE-CM17-04-02`**: All `source_episodic_candidate_refs[]` and dissenting outliers are preserved without silent loss.
3. **`GATE-CM17-04-03`**: `CandidateConflictProposal` carries `>= 2` competing refs and blocks compiler-side winner selection (`I-14`).
4. **`GATE-CM17-04-04`**: All 4 `I-20` ForgetFence checkpoints abort and strip affected candidates on any fence hit or `UNKNOWN`/`UNAVAILABLE` fence state with zero forgotten-content echo.
5. **`GATE-CM17-04-05`**: Replaying identical consolidation windows yields identical `idempotency_key` and candidate IDs (`I-16`), with zero overlap against `CM15-03 (#3419)` / `CM15-04 (#3420)`.
6. **`GATE-CM17-04-06`**: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and `[TO_VALIDATE]` tagging on all numeric thresholds (`I-22`) pass 100%.
