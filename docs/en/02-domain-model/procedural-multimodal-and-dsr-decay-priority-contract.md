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
      last_verification_note: "Candidate architecture contract for CM11-05 (#3288); pinned to root blob a3466b462e5e2c035350c04f020ac0eecc7d2936; implementation verification pending."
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
- Source revision: a3466b462e5e2c035350c04f020ac0eecc7d2936

# Procedural Workflow Memory, Multimodal Source Anchors/Forget Closure & DSR Decay Priority Contract (CM11-05)

## 1. Scope, Owners & Invariants
- **Scope**: Closes `#3288` (`CM11-05`) by defining (a) non-executable procedural workflow memory (`ProceduralArtifactRevision`), (b) multimodal source anchoring and Forget fence/cleanup closure (`MultimodalSourceSpan`, `CrossModalEntityAnchor`), (c) hard DSR cognitive decay vs retention precedence, and (d) reverse bilingual drift and deprecated `evidence_role` retirement rules.
- **Owners**: Primary `Owner B` (Domain Model); co-review `Owner E` (Memory Compiler) and `Owner I` (Security/Forget).
- **Invariants**: Enforces `I-01`, `I-05`, `I-12` (instruction/data isolation), `I-14`, `I-20`, and `I-23`/`I-24`. Direct alignment edits to `02-domain-model/domain-model-overview.md` (`SYNC-03` parity and `evidence_role` removal) and `02-domain-model/lifecycle-model.md` (DSR decay vs retention precedence) are applied in lockstep across root/EN/zh-CN mirrors.

## 2. Non-Executable Procedural Workflow Memory (`ProceduralArtifactRevision`)
- **Required Fields**: `artifact_id`, `revision_id`, `scope_id`, `workflow_description` (strictly descriptive, non-executable prose/steps), `trigger_preconditions[]`, `source_evidence_refs[]`, `owner_i_admission_gate_status` (`PENDING | APPROVED | REJECTED`, informative mirror only), `owner_i_authorization_ref` (`AuthorizationDecisionRef` issued by Owner I), and `version_token`.
- **Instruction Isolation & Independently Verifiable Authorization (`I-12`)**: Procedural memory MUST remain non-executable descriptive guidance (grounded in AWM, ExpeL, Voyager). Because memory is untrusted data, a self-asserted `owner_i_admission_gate_status` stored inside a memory record MUST NOT confer admission or execution authority. Any promotion or admission decision MUST pass `validate_authorization_decision` on an independently verifiable, content-bearing, outcome-bearing `AuthorizationDecisionRef` issued by Owner I (bound to exact `artifact_id`, `revision_id`, `scope_id`, `Principal`, `ActorRef`, `ScopeBinding`, `PermissionEpoch`, admission operation, and applicable policy version, validated through a record-backed Owner I validator) AND MUST require the recorded `decision_kind` to equal `Approved` (aligned with `02-domain-model/core-entities.md` and `14-ai-development/adr/OWNER-RULING-AUTHORIZATION-PRESENCE-GATE-025.md`); valid `Denied` or `Conditional` records MUST NOT satisfy unconditional admission, and missing, stale, invalid, or unverifiable authorization MUST fail closed.

## 3. Multimodal Source Anchors & Forget Closure
- **Anchoring Entities**:
  - `MultimodalSourceSpan`: binds `modality` (`text | audio | image | video`), `blob_ref`, `time_range_ms`, `spatial_bbox`, and `source_digest`.
  - `CrossModalEntityAnchor`: links canonical domain entities to one or more `MultimodalSourceSpan` records with provenance traceability (`I-05`; aligned with M3-Agent and ColPali), registers dependency edges register-before-visible, and carries `forget_fence_seq` (bound strictly to Owner D `ForgetFenceGeneration` and `ForgetFenceCursor`, never interchangeable with Owner I `PermissionEpoch`).
- **Mandatory Multimodal Forget Fence, Producer Barrier, Anchor Invalidation & Async Cleanup (`I-14`)**: Aligned with `01-system-architecture/forget-fence-and-completion-contract.md`, forgetting any `MultimodalSourceSpan` MUST execute in two distinct phases:
  1. **Atomic Fence Installation, Producer Barrier & Visibility Suppression**: Atomically advance `forget_fence_seq`, capture the producer-registration high-water mark and pre-fence work barrier (tracking all queued and in-flight pre-fence work to terminal disposition before suppression proof closes), suppress ordinary visibility of the target `MultimodalSourceSpan`, and enumerate the complete direct and transitive register-before-visible dependency closure—explicitly including every referencing `CrossModalEntityAnchor`, `text_chunk`, `asr_transcript_shard` / `asr_transcript`, `patch_vector_shard` / `visual_embedding`, `keyframe_crop`, and `RedactionMaskRecord`. Post-fence work registration referencing fenced targets or lineage MUST be rejected, quarantined, or admitted only as suppression/cleanup work (ordinary post-fence derivation work MUST NOT be admitted, aligned with `01-system-architecture/forget-fence-and-completion-contract.md` §4.2).
  2. **Asynchronous Per-Target Cleanup, Atomic Publication Gate & Owner I Completion**: Each derivative owner asynchronously tombstones/deletes its dependent targets (`CrossModalEntityAnchor`, `text_chunk`, `asr_transcript_shard` / `asr_transcript`, `patch_vector_shard` / `visual_embedding`, `keyframe_crop`, and `RedactionMaskRecord`), emits a verifiable `tombstone_receipt` and per-target acknowledgement (retrying partial cleanup failures), and enforces an atomic/linearizable final publication gate at the visibility-transition boundary that revalidates the latest `forget_fence_seq` AND checks both target and source lineage against active and terminal Forget fences—rejecting or quarantining any forbidden publication even when the worker supplies the current `forget_fence_seq`. Discovering an unregistered derivative post-fence MUST reopen/invalidate prior suppression or completion proof. Owner I MUST NOT declare Forget terminal completion until producer-barrier closure, complete dependency accounting, and required per-target dispositions are verified.

## 4. Hard Decay/Retention Precedence & Reverse Bilingual Drift Closure
- **Strict Precedence Order (closing 6 lifecycle decay/retention scenarios)**:
  `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`
  - DSR cognitive decay (Difficulty/Stability/Retrievability, FSRS model) MAY demote retrieval rank or archive tiers, MUST NOT override an active `Legal Hold`, and MUST yield immediately to `Governed Forget` or hard `Max TTL` expiration.
- **Reverse Bilingual Drift & `evidence_role` Retirement**: `02-domain-model/domain-model-overview.md`, `02-domain-model/lifecycle-model.md`, `docs/en/**`, and `docs/zh-CN/**` mirrors MUST maintain 1:1 section parity (including `SYNC-03` and `## 12`, zero duplicate `## 12` headings) and `0` residual occurrences of deprecated `evidence_role` (aligned with `EventEvidenceKind`).

## 5. Falsifiable Verification Gates (`GATE-CM11-05-01..04`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM11-05-01` | Multimodal Forget negative vector, producer barrier & lineage gate | After forgetting any `MultimodalSourceSpan`: `0` hits from `CrossModalEntityAnchor`, `text_chunk`, `asr_transcript_shard` / `asr_transcript`, `patch_vector_shard` / `visual_embedding`, `keyframe_crop`, and `RedactionMaskRecord`; pre-fence in-flight producer work closes through the producer barrier; post-fence work registration referencing fenced targets/lineage is rejected, quarantined, or admitted only as suppression/cleanup work; post-fence derivation attempts referencing fenced source lineage are rejected/quarantined at the independent atomic final publication gate even when carrying the current `forget_fence_seq`; and post-fence unregistered-derivative discovery reopens/invalidates prior proof. |
| `GATE-CM11-05-02` | Procedural isolation & Owner I `AuthorizationDecisionRef` authorization gate (`I-12`) | `0` `ProceduralArtifactRevision` records bypass `validate_authorization_decision` + `decision_kind == Approved`, accept valid `Denied` or `Conditional` records for unconditional admission, fail open on missing/stale/invalid authorization, or auto-execute. |
| `GATE-CM11-05-03` | Decay vs retention precedence (6 scenarios) | `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL` verified across all 6 scenarios: (1) DSR decay without hold, (2) DSR decay vs active Legal Hold, (3) active Legal Hold vs Governed Forget, (4) active Legal Hold vs hard Max TTL, (5) DSR decay vs Governed Forget, and (6) DSR decay vs hard Max TTL. |
| `GATE-CM11-05-04` | Drift & `evidence_role` zero-residual lint | `100%` EN/zh-CN section/clause parity (`SYNC-03`/`## 12`) and `0` occurrences of deprecated `evidence_role`. |
