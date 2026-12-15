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
      last_verification_note: "Draft/Candidate normative contract for Issue #3391 (CM14-03): 5-stage immutable StageEnvelope, Proposal-Only consolidation, and RecompileWorkItemRegistration forget-fence inheritance."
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
    canonical_status: Candidate
    canonical_scope: "Normative design contract and falsifiable acceptance gates for 5-stage immutable StageEnvelope, Proposal-Only consolidation, and RecompileWorkItemRegistration forget-fence inheritance (Issue #3391 / CM14-03)"
    canonical_scope_id: "memory-compiler/stage-immutable-envelope-proposal-only-recompile-fence"
    canonical_scope_keywords:
      - compiler-stage-envelope
      - proposal-only-consolidation
      - recompile-lineage
      - forget-barrier-inheritance
      - provenance-span
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-stage-immutable-envelope-and-recompile-fence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/compiler-stage-immutable-envelope-and-recompile-fence-contract.md"
---

# Memory Compiler Five-Stage Immutable Envelope, Proposal-Only Consolidation, and Recompile Forget-Fence Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture target; not final SSOT until merged and Owner-approved)
- Source: [Normative source specification](../../../04-memory-compiler/compiler-stage-immutable-envelope-and-recompile-fence-contract.md)
- Source revision: cc04d1150ea3977beb86ffd765febb5799739b07
- Scope: standalone zero-collision normative contract and falsifiable acceptance gates (`GATE-MC-STAGE-01..06`) for Issue #3391 (`CM14-03`, closing `E-OPEN-01`, `E-OPEN-07`, and `OPEN-D-RECOMPILE-03`); zero `crates/**` changes and strictly within `I-01..I-24`.

## 1. Authority Boundaries and Grounding

1. **Owner Partitioning**: **Owner E (Memory Compiler)** owns 5-stage immutable envelope generation, read-only consolidation proposal production, and deterministic recompile work-item registration. **Owner D (Canonical Memory)** holds exclusive authority over canonical writes, lifecycle state transitions, and `ConflictSet` adjudication (`in_place_overwrite_forbidden = true`). **Owner B (Domain Model)** owns domain schema and semantic definitions and does not perform runtime truth adjudication.
2. **Relationship to Existing Contracts**: This standalone zero-collision specification closes design gaps `E-OPEN-01` and `E-OPEN-07` in [04-memory-compiler README](README.md), closes `OPEN-D-RECOMPILE-03` in [Module Baseline and Redlines](../../../04-memory-compiler/module-baseline-and-redlines.md), and normatively complements [Compiler Stage Contract](compiler-stage-contract.md) and [Consolidation and Conflict Resolution](consolidation-and-conflict-resolution.md) without modifying those files or `crates/**`. All rules operate strictly within the closed 24-invariant set (`I-01..I-24`); no new invariant is introduced.
3. **Single-Issuer Fence Consumption**: Owner E consumes Owner D's `ForgetFence` and `global_tombstone_watermark` and MUST NOT mint, issue, lower, or bypass any forget fence or tombstone watermark.
4. **External Standards and Engineering Benchmarks**: Content-addressed deterministic hash chains align with [Bazel Remote Execution API v2 (`remote_execution.proto`)](https://github.com/bazelbuild/remote-apis/blob/main/build/bazel/remote/execution/v2/remote_execution.proto), [Nix RFC 0062 Content-Addressed Paths](https://github.com/NixOS/rfcs/blob/master/rfcs/0062-content-addressed-paths.md), and [BuildStream 2.3 Strict Mode](https://docs.buildstream.build/2.3/developing/strict-mode.html); lineage and incremental recomputation align with [OpenLineage ParentRun Facet Spec](https://openlineage.io/docs/spec/facets/run-facets/parent_run/), [dbt State Overview](https://docs.getdbt.com/docs/deploy/dbt-state-about), and [dbt Incremental Models FAQ](https://docs.getdbt.com/faqs/State/incremental-models); memory compilation and incremental consolidation align with [Mem0 (arXiv:2504.19413)](https://arxiv.org/abs/2504.19413) and [Zep / Graphiti (arXiv:2501.13956)](https://arxiv.org/abs/2501.13956).

## 2. Five-Stage Immutable `StageEnvelope` Contract (`E-OPEN-07`)

### 2.1 Ordered Five-Stage Hash Chain

The Memory Compiler pipeline executes five strictly ordered stages: `(1) Ingestion`, `(2) Extraction`, `(3) Normalization`, `(4) Staging` (`STAGED_PRIVATE` derivative + `PREPARED_HIDDEN` publication tuple), and `(5) Publication Gate`. Every stage execution MUST emit an immutable `StageEnvelope` linking the full hash chain:

| Field | Type | Normative Constraint |
|---|---|---|
| `stage_envelope_id` | `sha256` | Deterministic digest `SHA-256(JCS({stage_order, prev_stage_digest, input_digest, stage_param_digest, compiler_version}))` |
| `stage_name` | `enum` | Closed set `INGESTION \| EXTRACTION \| NORMALIZATION \| STAGING \| PUBLICATION_GATE` |
| `stage_order` | `u8` | Strict monotonic order `1..5` matching `stage_name` |
| `prev_stage_digest` | `sha256` | Genesis sentinel `sha256:0000000000000000000000000000000000000000000000000000000000000000` for Stage 1 only; MUST equal upstream stage `output_digest` for Stages 2..5 |
| `input_digest` | `sha256` | Exact canonical digest of the stage input payload |
| `stage_param_digest` | `sha256` | RFC 8785 JCS canonical SHA-256 digest of deterministic logical stage parameters |
| `output_digest` | `sha256` | Exact canonical digest of the stage output artifact |
| `compiler_version` | `string` | Pinned immutable compiler release identifier |
| `provenance_span` | `ProvenanceSpan` | Mandatory structured upstream event and byte/token span anchor (`I-05`) |
| `failure_code` | `MC_STAGE_* \| null` | `null` on success; closed structured failure code on failure |

### 2.2 Noise-Stripped `stage_param_digest` Canonicalization

1. `stage_param_digest` MUST be computed using RFC 8785 JCS (JSON Canonicalization Scheme) over deterministic logical stage parameters only.
2. Canonicalization MUST explicitly strip non-deterministic runtime execution noise before hashing, including `wall_clock_ts`, `worker_host`, `worker_pid`, `trace_span_id`, `request_id`, and `attempt_generation`.
3. Mutating any stripped runtime noise field MUST NOT change `stage_param_digest` or `stage_envelope_id`.

### 2.3 Mandatory `ProvenanceSpan` and Closed `MC_STAGE_*` Failure Taxonomy

1. Every stage artifact MUST carry a non-empty `ProvenanceSpan` containing `source_event_id`, `source_payload_digest`, `byte_offset_start`, `byte_offset_end`, `token_offset_start`, `token_offset_end`, and `upstream_stage_envelope_ids[]` (`I-05`).
2. Downstream stages MUST fail closed if `ProvenanceSpan` is missing, has inverted bounds (`byte_offset_start > byte_offset_end` or `token_offset_start > token_offset_end`), or omits an upstream envelope anchor.
3. All stage failures MUST use the closed structured `MC_STAGE_*` enum:
   - `MC_STAGE_INPUT_DIGEST_MISMATCH`: input payload digest does not match upstream `output_digest` or accepted receipt digest.
   - `MC_STAGE_PREV_CHAIN_BROKEN`: `prev_stage_digest` breaks the 5-stage hash chain.
   - `MC_STAGE_PARAM_CANONICALIZATION_ERROR`: stage parameters fail RFC 8785 JCS canonicalization or leak non-deterministic fields.
   - `MC_STAGE_PROVENANCE_SPAN_MISSING`: mandatory `ProvenanceSpan` is absent or malformed (`I-05`).
   - `MC_STAGE_SCHEMA_VALIDATION_FAILED`: stage IR fails Owner B domain schema validation.
   - `MC_STAGE_PROPOSAL_BOUNDARY_VIOLATION`: output attempts canonical mutation or omits `in_place_overwrite_forbidden = true` (`I-14`).
   - `MC_STAGE_RECOMPILE_BARRIER_REGRESSION`: recompile child forget barrier regresses below the inherited watermark (`I-20`).
   - `MC_STAGE_INTERNAL_NON_DETERMINISTIC`: replay detects divergent `output_digest` for identical logical inputs.
4. Any unknown or unregistered `MC_STAGE_*` failure code MUST fail closed and MUST NOT be coerced into a retryable warning.

## 3. Proposal-Only Consolidation and Conflict Resolution Contract (`E-OPEN-01`)

1. **Five Closed Read-Only Proposal Types**: All consolidation and conflict-analysis outputs emitted by Owner E MUST belong to one of five read-only proposal objects:
   - `ConsolidationProposal`
   - `DuplicateAssessment`
   - `ClaimRevisionProposal`
   - `ConflictSetProposal`
   - `EvidenceComparison`
2. **Mechanical Field-Level Immutability Guard**: Every instance of the five proposal objects MUST carry the literal boolean field `in_place_overwrite_forbidden = true`, together with `proposal_id`, `target_authority = "OWNER_D_CANONICAL_MEMORY"`, `scope_refs[]`, `provenance_span`, `expected_canonical_version`, and `policy_version`. Any proposal omitting `in_place_overwrite_forbidden` or setting it to `false` MUST fail closed with `MC_STAGE_PROPOSAL_BOUNDARY_VIOLATION`.
3. **Exclusive Owner D Adjudication (`I-14`)**: Proposals are untrusted candidates submitted exclusively to **Owner D (Canonical Memory)** for authoritative adjudication, `ConflictSet` registration, and canonical persistence. Owner E MUST NOT overwrite canonical Claims or Facts in place, MUST NOT declare Canonical Truth, and MUST NOT advance lifecycle states directly. Owner B owns domain type definitions only and does not perform runtime truth adjudication.

## 4. Recompile Lineage and Forget-Fence Watermark Inheritance (`OPEN-D-RECOMPILE-03`)

Every recompile derivation MUST register a `RecompileWorkItemRegistration` record prior to executing Stage 1:

| Field | Type | Normative Constraint |
|---|---|---|
| `producer_work_item_id` | `sha256` | Deterministic child ID `SHA-256(JCS({root_work_item_id, parent_work_item_id, recompile_reason_code, target_compiler_version, stage_param_digest, effective_forget_barrier_epoch}))` (`I-16`) |
| `parent_work_item_id` | `OpaqueId` | Immediate parent work item that spawned this recompile (`I-05`) |
| `root_work_item_id` | `OpaqueId` | Immutable originating root work item for full lineage ancestry (`I-05`) |
| `parent_forget_barrier_epoch` | `u64` | Forget barrier epoch recorded on the parent work item |
| `global_tombstone_watermark` | `u64` | Authoritative Owner D global tombstone watermark observed at registration |
| `effective_forget_barrier_epoch` | `u64` | Mandatory inherited barrier `max(parent.forget_barrier_epoch, global_tombstone_watermark)` (`I-20`) |
| `recompile_reason_code` | `string` | Closed reason code (`SCHEMA_UPGRADE \| COMPILER_UPGRADE \| POLICY_RECOMPUTE \| REPAIR`) |

1. **Deterministic Idempotent Child Derivation (`I-16`)**: Re-submitting an identical recompile request MUST derive the exact same `ProducerWorkItemId`, guaranteeing idempotent retries without duplicate derivative fan-out.
2. **Lineage Completeness (`I-05`)**: Every derived recompile item MUST explicitly bind both `parent_work_item_id` and `root_work_item_id`; orphan recompile items MUST fail closed.
3. **Monotonic Non-Decreasing Forget Barrier (`I-20`)**: Every recompile child MUST satisfy `effective_forget_barrier_epoch >= max(parent.forget_barrier_epoch, global_tombstone_watermark)`. Any attempt to register or execute a recompile child with a lower barrier epoch MUST fail closed with `MC_STAGE_RECOMPILE_BARRIER_REGRESSION`, ensuring forgotten data can never be resurrected across recompilation.

## 5. Falsifiable Acceptance Gates (`GATE-MC-STAGE-01..06`)

All six acceptance gates MUST fail on a deliberate counterexample and pass on conforming inputs:

| Gate ID | Target Requirement | Invariants | Falsification / Pass Condition |
|---|---|---|---|
| `GATE-MC-STAGE-01` | 5-stage `StageEnvelope` hash chain and noise-free `stage_param_digest` | `I-05`, `I-16` | Full 5-stage chain verifies end-to-end; mutating `wall_clock_ts`, `worker_host`, or `trace_span_id` leaves `stage_param_digest` unchanged; breaking `prev_stage_digest` fails closed with `MC_STAGE_PREV_CHAIN_BROKEN`. |
| `GATE-MC-STAGE-02` | Proposal-only consolidation boundary | `I-14` | All 5 proposal types carry `in_place_overwrite_forbidden = true` and `target_authority = "OWNER_D_CANONICAL_MEMORY"`; omitting the guard or targeting non-Owner-D storage fails closed with `MC_STAGE_PROPOSAL_BOUNDARY_VIOLATION`. |
| `GATE-MC-STAGE-03` | Deterministic recompile child ID | `I-16` | Submitting identical recompile inputs produces bit-identical `ProducerWorkItemId`; changing logical parameters produces a distinct ID. |
| `GATE-MC-STAGE-04` | Monotonic forget-barrier inheritance | `I-20` | Recompile child satisfies `effective_forget_barrier_epoch = max(parent.forget_barrier_epoch, global_tombstone_watermark)`; any strictly lower epoch fails closed with `MC_STAGE_RECOMPILE_BARRIER_REGRESSION`. |
| `GATE-MC-STAGE-05` | `ProvenanceSpan` and closed `MC_STAGE_*` enum | `I-05` | Missing/malformed `ProvenanceSpan` or unknown `MC_STAGE_*` code fails closed; valid spans anchor exact source event and byte/token offsets. |
| `GATE-MC-STAGE-06` | Bilingual and pure-arch parity | `I-23`, `I-24` | Root spec and `docs/{en,zh-CN}/` mirrors match 1:1:1 on heading tree, RFC 2119 verbs, and `Source revision` blob SHA; zero `crates/**` edits and zero invariants beyond `I-01..I-24`. |
