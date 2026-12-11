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
- Source revision: 7c757128330f0b7ca82a4276c22144f43fa21383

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

- **Neutral Proposal Envelope (Cross-Module Contract §15 Aligned)**: `CandidateConflictProposal` MUST carry `schema_version` (`1.0.0`), `proposal_id`, `proposal_version`, `emitter_owner: OWNER_E_MEMORY_COMPILER`, `authority_receiver: OWNER_D_CONFLICT_SET_AUTHORITY`, `actor_id`, `scope_id`, `correlation_id`, `causation_id`, `idempotency_key`, `proposal_payload_digest` (`RFC8785-JCS+SHA256`), `conflict_type` (`DIRECT_CONTRADICTION_REBUT | PREMISE_UNDERCUT | TEMPORAL_SUPERSEDENCE_CANDIDATE | ENTITY_ATTRIBUTE_COLLISION | SCOPE_OVERLAP_AMBIGUITY`), and `competing_candidate_refs[]` (cardinality `>= 2`).
- **D-Side Failure, Timeout & Duplicate Semantics**:
  - Duplicate delivery with identical `(idempotency_key, proposal_payload_digest)` MUST be treated as an idempotent no-op returning the prior Owner D `ConflictSet` receipt.
  - Same `idempotency_key` with a differing `proposal_payload_digest` MUST fail closed with `IDEMPOTENCY_CONFLICT`.
  - Owner D timeout, `UNKNOWN` ACK, or transient unavailability MUST NOT discard the proposal or advance the consolidation cursor; Owner E MUST enter `D_HANDOFF_PENDING_RECONCILE` and retry idempotently under the same `idempotency_key` only after re-passing `PRE_D_HANDOFF`.
- **Silent-Overwrite Guard (`I-14`)**: `silent_overwrite_guard` forbids compiler-side winner selection or dropping competing candidates; Owner E outcome states remain strictly orthogonal to Owner D's `ConflictSet` resolution lifecycle.

## 3. `ConsolidationForgetAndIdempotencyGateContract`

- **4-Checkpoint `I-20` ForgetFence & Owner D Barrier Linearization**: Mandatory fence verification at:
  1. `WINDOW_OPEN`: verify `d_forget_fence_cursor` and acquire Owner D `ProducerWorkItem` admission before reading window inputs.
  2. `PRE_CLUSTER`: re-verify `d_forget_fence_cursor` immediately before candidate clustering.
  3. `PRE_SYNTHESIS_COMMIT`: stage immutable synthesis outputs privately first, then verify `ForgetFence` and call/resolve `RegisterDerivedDependency` with Owner D before any visibility transition (staged outputs remain strictly private until `PublishDerivedIfFenceCurrent` commits visibility).
  4. `PRE_D_HANDOFF`: re-verify `ForgetFence` and pass Owner D's `PublishDerivedIfFenceCurrent` final Publication/Handoff Gate linearizable with `InstallForgetFence` before `CandidateConflictProposal` visibility.
  Durable denials—specifically a fence hit (`FORGET_FENCE_HIT`), closed D-side barrier (`PRODUCER_BARRIER_CLOSED`), or unverified dependency registration (`DEPENDENCY_REGISTRATION_FAILED`)—MUST fail closed and execute `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES` with zero forgotten-content echo in logs, summaries, or proposals. Conversely, transient `UNKNOWN`/`UNAVAILABLE` fence authority (`FORGET_FENCE_AUTHORITY_UNKNOWN`) MUST NOT infer abort or strip/discard private staged state; it MUST fail closed with zero publication and zero forgotten-content echo, entering nonterminal `FAILED_PARKED` (corresponding to `UNKNOWN_RECONCILIATION` in `compiler-state-and-producer-admission.md` §2 & §C) while preserving private staged state and stable operation identity for Owner D authoritative reconciliation (never closing Owner D's barrier) until authoritative fence verification succeeds or durable denial resolves it to `SUPPRESSED_NO_PUBLICATION`. Disposition mapping strictly distinguishes Phase-1 Event Store ingress rejection outcomes from Owner D's canonical E-to-D terminal disposition vocabulary (`compiler-state-and-producer-admission.md` §C): `FORGOTTEN_TOMBSTONE` is exclusively the Event Store ingress rejection outcome (`phase-1-event-store-contract.md`), whereas on the E-to-D `CompleteProducerWork` boundary durable `FORGET_FENCE_HIT`, `PRODUCER_BARRIER_CLOSED`, or `DEPENDENCY_REGISTRATION_FAILED` outcomes map to `SUPPRESSED_NO_PUBLICATION` (or `CANCELLED_NO_OUTPUT` when durably cancelled with zero outputs).
  - **Canonical Owner D Operation Outcome to Handoff Disposition Mapping (`forget-fence-operation-and-publication-gate.md` §3.2, §3.5, §3.6, §3.9)**:

    | Outcome Class | Canonical Owner D Operation Outcomes | Compiler Gate Classification | Required Handoff Disposition |
    | --- | --- | --- | --- |
    | Durable denial | `FENCE_CLOSED` (§3.2 `RegisterProducerWork`) | `PRODUCER_BARRIER_CLOSED` | MUST fail closed and execute `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES` (E-to-D `CompleteProducerWork` terminal disposition: `SUPPRESSED_NO_PUBLICATION` or `CANCELLED_NO_OUTPUT`), with zero forgotten-content echo. |
    | Durable denial | `SOURCE_FENCED` (§3.5 `RegisterDerivedDependency`) | `FORGET_FENCE_HIT` | MUST fail closed and execute `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES` (E-to-D `CompleteProducerWork` terminal disposition: `SUPPRESSED_NO_PUBLICATION` or `CANCELLED_NO_OUTPUT`), with zero forgotten-content echo. |
    | Durable denial | `FENCE_ADVANCED_OR_COVERS_ANCESTOR` (§3.6 `PublishDerivedIfFenceCurrent`) | `FORGET_FENCE_HIT` | MUST fail closed and execute `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES` (E-to-D `CompleteProducerWork` terminal disposition: `SUPPRESSED_NO_PUBLICATION` or `CANCELLED_NO_OUTPUT`), with zero forgotten-content echo. |
    | Dependency registration error | `LINEAGE_INCOMPLETE` (§3.5 `RegisterDerivedDependency`) | `DEPENDENCY_REGISTRATION_FAILED` | MUST fail closed and execute `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES` (E-to-D `CompleteProducerWork` terminal disposition: `SUPPRESSED_NO_PUBLICATION` or `CANCELLED_NO_OUTPUT`); MUST NOT classify as transient `FORGET_FENCE_AUTHORITY_UNKNOWN`, with zero forgotten-content echo. |
    | Transient / unresolved authority | `FENCE_UNKNOWN` (§3.2/§3.5/§3.6/§3.9), `DEPENDENCY_NOT_DURABLE` (§3.6), `STORAGE_ATOMICITY_UNAVAILABLE` (§3.6), `RECONCILIATION_UNAVAILABLE` (§3.9) | `FORGET_FENCE_AUTHORITY_UNKNOWN` | MUST fail closed into nonterminal `FAILED_PARKED` (preserving private staged state and stable operation identity for Owner D reconciliation); MUST NOT prematurely strip candidates or close Owner D's barrier, with zero publication and zero forgotten-content echo. |
- **Idempotency & Window Replay Rules (`I-16`, `I-22`)**:
  - Deterministic `idempotency_key` and `consolidation_candidate_id` MUST be computed via `RFC8785-JCS+SHA256` over `(scope_id, window_id, canonical_sorted(source_episodic_candidate_refs[]), input_episodes_digest, clustering_policy_version, schema_version)`.
  - Inputs MUST be sorted lexicographically by `(source_event_ts, episodic_candidate_id)` before hashing or clustering so replay ordering never alters candidate IDs.
  - Replaying an identical `(scope_id, window_id)` with a differing `input_episodes_digest` or `clustering_policy_version` MUST fail closed with `IDEMPOTENCY_CONFLICT` unless a new `window_id` is allocated.
  - On crash recovery before synthesis commit or D-handoff ACK, recovery MUST query existing `idempotency_key` state: matching digests resume without minting new IDs, while mismatched digests fail closed with `IDEMPOTENCY_CONFLICT`.
  - Window parameters: `window_duration_sec [TO_VALIDATE]`, `window_max_candidates [TO_VALIDATE]`, and `window_lateness_grace_sec [TO_VALIDATE]`.

## 4. Falsifiable Acceptance Gates (`GATE-CM17-04-01`..`06`)

1. **`GATE-CM17-04-01`**: Consolidation emits strictly `NEUTRAL_CANDIDATE_PROPOSITION` or `NEUTRAL_EXTRACTION_IR`; any `ClaimRef`/`FactRef` minting fails closed.
2. **`GATE-CM17-04-02`**: All `source_episodic_candidate_refs[]` and dissenting outliers are preserved without silent loss.
3. **`GATE-CM17-04-03`**: `CandidateConflictProposal` carries all §15 envelope fields, `>= 2` competing refs, idempotent/conflict/timeout D-handoff semantics, and blocks compiler-side winner selection (`I-14`).
4. **`GATE-CM17-04-04`**: All 4 `I-20` ForgetFence checkpoints linearize with Owner D's Producer Barrier / Dependency Registration / Publication Gate per the §3 1-to-1 mapping table: durable Owner D denials and `RegisterDerivedDependency` lineage rejection (`FENCE_CLOSED` -> `PRODUCER_BARRIER_CLOSED`, `SOURCE_FENCED` -> `FORGET_FENCE_HIT`, `FENCE_ADVANCED_OR_COVERS_ANCESTOR` -> `FORGET_FENCE_HIT`, and `LINEAGE_INCOMPLETE` -> `DEPENDENCY_REGISTRATION_FAILED`) execute `ABORT_IMMEDIATELY_AND_STRIP_AFFECTED_CANDIDATES` (`SUPPRESSED_NO_PUBLICATION`/`CANCELLED_NO_OUTPUT`), whereas transient/unresolved Owner D outcomes (`FENCE_UNKNOWN`, `DEPENDENCY_NOT_DURABLE`, `STORAGE_ATOMICITY_UNAVAILABLE`, `RECONCILIATION_UNAVAILABLE` -> `FORGET_FENCE_AUTHORITY_UNKNOWN`) fail closed into nonterminal `FAILED_PARKED` preserving private state and stable operation identity for Owner D reconciliation without premature candidate stripping, all with zero forgotten-content echo.
5. **`GATE-CM17-04-05`**: Replaying identical consolidation windows yields identical `idempotency_key` and candidate IDs (`I-16`) via canonical ordering and `IDEMPOTENCY_CONFLICT` guards, with zero overlap against `CM15-03 (#3419)` / `CM15-04 (#3420)`.
6. **`GATE-CM17-04-06`**: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and `[TO_VALIDATE]` tagging on all numeric thresholds (`I-22`) pass 100%.
