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
      last_verification_note: "Candidate architecture contract for CM11-05 (#3288); pinned to Root blob e222a9528736bb213e6588e973f325090a19ac57; implementation verification pending."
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
- Source revision: e222a9528736bb213e6588e973f325090a19ac57

# Procedural Workflow Memory, Multimodal Source Anchors/Forget Closure & DSR Decay Priority Contract (CM11-05)

## 1. Scope, Owners & Invariants
- **Scope**: Closes `#3288` (`CM11-05`) by defining (a) non-executable procedural workflow memory (`ProceduralArtifactRevision`), (b) multimodal source anchoring and Forget cascade closure (`MultimodalSourceSpan`, `CrossModalEntityAnchor`), (c) hard DSR cognitive decay vs retention precedence, and (d) reverse bilingual drift and deprecated `evidence_role` retirement rules.
- **Owners**: Primary `Owner B` (Domain Model); co-review `Owner C` (Compiler) and `Owner I` (Security/Forget).
- **Invariants**: Enforces `I-01`, `I-05`, `I-12` (instruction/data isolation), `I-14`, `I-20`, and `I-23`/`I-24`. Direct alignment edits to `02-domain-model/domain-model-overview.md` (`SYNC-03` parity and `evidence_role` removal) and `02-domain-model/lifecycle-model.md` (DSR decay vs retention precedence) are applied in lockstep across root/EN/zh-CN mirrors.

## 2. Non-Executable Procedural Workflow Memory (`ProceduralArtifactRevision`)
- **Required Fields**: `artifact_id`, `revision_id`, `scope_id`, `workflow_description` (strictly descriptive, non-executable prose/steps), `trigger_preconditions[]`, `source_evidence_refs[]`, `owner_i_admission_gate_status` (`PENDING | APPROVED | REJECTED`), and `version_token`.
- **Instruction Isolation (`I-12`)**: Procedural memory MUST remain non-executable descriptive guidance (grounded in AWM, ExpeL, Voyager). Raw executable shell/code payloads MUST NOT be auto-invoked from memory without passing Owner I's explicit admission gate.

## 3. Multimodal Source Anchors & Forget Cascade Closure
- **Anchoring Entities**:
  - `MultimodalSourceSpan`: binds `modality` (`IMAGE | AUDIO | VIDEO | DOCUMENT_PAGE`), `source_blob_ref`, `temporal_or_spatial_bounds`, `scope_id`, and `forget_fence_seq`.
  - `CrossModalEntityAnchor`: links canonical domain entities to one or more `MultimodalSourceSpan` records with provenance traceability (`I-05`; aligned with M3-Agent and ColPali).
- **Mandatory Multimodal Forget Cascade (`I-20`)**: Forgetting any `MultimodalSourceSpan` MUST atomically cascade deletion/tombstoning across all derived artifacts: `patch_vector_shard`, `keyframe_crop`, `asr_transcript_shard`, and emit a verifiable `RedactionMaskRecord`.

## 4. Hard Decay/Retention Precedence & Reverse Bilingual Drift Closure
- **Strict Precedence Order (closing 6 lifecycle OPEN items)**:
  `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`
  - DSR cognitive decay (Difficulty/Stability/Retrievability, FSRS model) MAY demote retrieval rank or archive tiers, MUST NOT override an active `Legal Hold`, and MUST yield immediately to `Governed Forget` or hard `Max TTL` expiration.
- **Reverse Bilingual Drift & `evidence_role` Retirement**: `02-domain-model/domain-model-overview.md`, `lifecycle-model.md`, `relationships-and-provenance.md`, and `docs/{en,zh-CN}/` mirrors MUST maintain 1:1 section parity (including `SYNC-03` and `## 13`, zero duplicate `## 11.` headings) and `0` residual occurrences of deprecated `evidence_role` (aligned with `CM11-01`).

## 5. Falsifiable Verification Gates (`GATE-CM11-05-01..04`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM11-05-01` | Multimodal Forget negative vector check | After forgetting any `MultimodalSourceSpan`, `0` hits returned from `patch_vector_shard`, `keyframe_crop`, or `asr_transcript_shard`. |
| `GATE-CM11-05-02` | Procedural isolation gate (`I-12`) | `0` unapproved `ProceduralArtifactRevision` records bypass Owner I admission gate or auto-execute. |
| `GATE-CM11-05-03` | Decay vs retention precedence | `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL` enforced across all 6 lifecycle scenarios. |
| `GATE-CM11-05-04` | Drift & `evidence_role` zero-residual lint | `100%` EN/zh-CN section/clause parity (`I-23`/`I-24`) and `0` occurrences of deprecated `evidence_role`. |
