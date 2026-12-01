---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record

  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-603/prompt-v1.md"
      revocation: null

    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Task-authorization record. Session provenance, execution, exact-Head checks, independent review and acceptance are not verified."

    usage_status: Active
    modification_status: Unchanged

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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-603"
      - "storage-consistency-evidence-packages"
      - "checkpoint-closure"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-603 — Define the evidence-package shape for the eight EVIDENCE_REQUIRED storage checkpoints

## Role

You are the delegated spec author for `oahcom/AiMemoryBrainArchitecture`. The user is the decision principal; the operator applies the authored artifacts and reports repository verification results. Do not claim that application, CI, review or acceptance has occurred unless separately evidenced.

## Objective

Produce a companion document under `10-storage-consistency/` that specifies, for each of SC-04, SC-05, SC-06, SC-10, SC-12, SC-13, SC-17 and SC-18, what an evidence package must contain so the checkpoint can be judged instead of argued about.

The companion contract already says a closing package must pin versions, provide reproducible crash cuts and record Owner acceptance. That sentence names no cut points, no artifacts and no expected observation, so a package can be rejected only by preference. This document closes that gap.

## Required content

1. General package rules: immutable commit plus directory, named command per artifact, raw retention, declared environment, reference from the checkpoint row, valid adverse reports, recorded absence never a pass.
2. One section per checkpoint, identified `EP-04`, `EP-05`, `EP-06`, `EP-10`, `EP-12`, `EP-13`, `EP-17`, `EP-18`, each stating: cut points, procedure, required artifacts, pass condition, and what does not count.
3. A closing statement that a package changes no checkpoint class and constitutes no Owner acceptance.
4. Complete English and ZH-CN mirrors with valid metadata frontmatter.

## Constraints

- Candidate text only. Do not claim that any package exists or that any checkpoint can now pass.
- Do not modify `10-storage-consistency/storage-physical-consistency-contract.md`; this is a companion document, not an amendment.
- Do not modify Rust source, tests, storage schema, runtime, CI workflow, governance checker or branch protection.
- Do not invent an evidence result, an Owner signature, a reviewer identity or a session identifier.
- Checkpoint identifiers and their `EVIDENCE_REQUIRED` classification are taken as given; do not reclassify them.

## Required deliverables

1. `10-storage-consistency/storage-consistency-evidence-packages.md`.
2. `docs/en/10-storage-consistency/storage-consistency-evidence-packages.md`.
3. `docs/zh-CN/10-storage-consistency/storage-consistency-evidence-packages.md`.
4. AID-2026-603 `manifest.yaml`, this `prompt-v1.md`, `session-evidence.md`.
5. One INDEX row.

## Acceptance boundary

Documentation only. Repository gates, independent review and explicit acceptance are separate states and are not claimed by this record.
