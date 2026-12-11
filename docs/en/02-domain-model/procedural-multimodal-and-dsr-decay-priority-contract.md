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
      last_verification_note: "Candidate architecture contract for CM11-05 (#3288); pinned to Root blob 436938308c220de58025b9b76fb0802470d9533c; implementation verification pending."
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
    source: "02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md"
---

- Source: [02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md](../../../02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md)
- Source revision: 436938308c220de58025b9b76fb0802470d9533c

# Procedural Workflow Memory, Multimodal Source Anchors/Forget Closure & DSR Decay Priority Contract (CM11-05)

## 1. Scope, Owners & Invariants
- **Scope**: Closes `#3288` (`CM11-05`) by defining (a) non-executable procedural workflow memory (`ProceduralArtifactRevision`), (b) multimodal source anchoring and Forget fence/cleanup closure (`MultimodalSourceSpan`, `CrossModalEntityAnchor`), (c) hard DSR cognitive decay vs retention precedence, and (d) reverse bilingual drift and deprecated `evidence_role` retirement rules.
- **Owners**: Primary `Owner B` (Domain Model); co-review `Owner C` (Compiler) and `Owner I` (Security/Forget).
- **Invariants**: Enforces `I-01`, `I-05`, `I-12` (instruction/data isolation), `I-14`, `I-20`, and `I-23`/`I-24`. Direct alignment edits to `02-domain-model/domain-model-overview.md` (`SYNC-03` parity and `evidence_role` removal) and `02-domain-model/lifecycle-model.md` (DSR decay vs retention precedence) are applied in lockstep across root/EN/zh-CN mirrors.

## 2. Non-Executable Procedural Workflow Memory (`ProceduralArtifactRevision`)
- **Required Fields**: `artifact_id`, `revision_id`, `scope_id`, `workflow_description` (strictly descriptive, non-executable prose/steps), `trigger_preconditions[]`, `source_evidence_refs[]`, `owner_i_admission_gate_status` (`PENDING | APPROVED | REJECTED`, informative mirror only), `owner_i_authorization_ref` (`AuthorizationDecisionRef` issued by Owner I), and `version_token`.
- **Instruction Isolation & Independently Verifiable Authorization (`I-12`)**: Procedural memory MUST remain non-executable descriptive guidance (grounded in AWM, ExpeL, Voyager). Because memory is untrusted data, a self-asserted `owner_i_admission_gate_status` stored inside a memory record MUST NOT confer admission or execution authority. Any promotion or admission decision MUST be backed by an independently verifiable, content-bearing, outcome-bearing `AuthorizationDecisionRef` issued by Owner I and bound to the exact `artifact_id`, `revision_id`, `scope_id`, admission operation, and applicable policy version, validated through a record-backed Owner I validator; missing, stale, invalid, or unverifiable authorization MUST fail closed.

## 3. Multimodal Source Anchors & Forget Closure
- **Anchoring Entities**:
  - `MultimodalSourceSpan`: binds `modality` (`IMAGE | AUDIO | VIDEO | DOCUMENT_PAGE`), `source_blob_ref`, `temporal_or_spatial_bounds`, `scope_id`, and `forget_fence_seq`.
  - `CrossModalEntityAnchor`: links canonical domain entities to one or more `MultimodalSourceSpan` records with provenance traceability (`I-05`; aligned with M3-Agent and ColPali) and carries `forget_fence_seq`.
- **Mandatory Multimodal Forget Fence, Anchor Invalidation & Async Cleanup (`I-20`)**: Aligned with `01-system-architecture/forget-fence-and-completion-contract.md`, forgetting any `MultimodalSourceSpan` MUST execute in two distinct phases:
  1. **Atomic Fence Installation & Visibility Suppression**: Atomically advance `forget_fence_seq`, suppress ordinary visibility of the target `MultimodalSourceSpan`, and enumerate the complete direct and transitive dependency closure—explicitly including every referencing `CrossModalEntityAnchor` and all derived artifacts (`patch_vector_shard`, `keyframe_crop`, `asr_transcript_shard`).
  2. **Asynchronous Per-Target Cleanup, Fence Validation & Owner I Completion**: Each derivative owner asynchronously tombstones/deletes its dependent targets (`CrossModalEntityAnchor`, `patch_vector_shard`, `keyframe_crop`, `asr_transcript_shard`), emits a verifiable `RedactionMaskRecord` and per-target acknowledgement (retrying partial cleanup failures), and validates the current `forget_fence_seq` before any publication or reuse so stale or concurrent derivation MUST NOT restore forgotten content. Owner I MUST NOT declare Forget terminal completion until complete dependency accounting and required per-target dispositions are verified.

## 4. Hard Decay/Retention Precedence & Reverse Bilingual Drift Closure
- **Strict Precedence Order (closing 6 lifecycle decay/retention scenarios)**:
  `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`
  - DSR cognitive decay (Difficulty/Stability/Retrievability, FSRS model) MAY demote retrieval rank or archive tiers, MUST NOT override an active `Legal Hold`, and MUST yield immediately to `Governed Forget` or hard `Max TTL` expiration.
- **Reverse Bilingual Drift & `evidence_role` Retirement**: `02-domain-model/domain-model-overview.md`, `lifecycle-model.md`, `relationships-and-provenance.md`, and `docs/{en,zh-CN}/` mirrors MUST maintain 1:1 section parity (including `SYNC-03` and `## 13`, zero duplicate `## 11.` headings) and `0` residual occurrences of deprecated `evidence_role` (aligned with `CM11-01`).

## 5. Falsifiable Verification Gates (`GATE-CM11-05-01..04`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM11-05-01` | Multimodal Forget negative vector & fence check | After forgetting any `MultimodalSourceSpan`, `0` hits returned from `CrossModalEntityAnchor`, `patch_vector_shard`, `keyframe_crop`, or `asr_transcript_shard`, and `0` stale/concurrent derivations with `seq < forget_fence_seq` are published or reused. |
| `GATE-CM11-05-02` | Procedural isolation & Owner I authorization gate (`I-12`) | `0` `ProceduralArtifactRevision` records bypass record-backed Owner I `AuthorizationDecisionRef` validation, fail open on missing/stale/invalid authorization, or auto-execute. |
| `GATE-CM11-05-03` | Decay vs retention precedence (6 scenarios) | `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL` verified across all 6 scenarios: (1) DSR decay without hold, (2) DSR decay vs active Legal Hold, (3) active Legal Hold vs Governed Forget, (4) active Legal Hold vs hard Max TTL, (5) DSR decay vs Governed Forget, and (6) DSR decay vs hard Max TTL. |
| `GATE-CM11-05-04` | Drift & `evidence_role` zero-residual lint | `100%` EN/zh-CN section/clause parity (`I-23`/`I-24`) and `0` occurrences of deprecated `evidence_role`. |
