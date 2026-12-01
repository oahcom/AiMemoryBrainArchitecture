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
        - "14-ai-development/work-items/AID-2026-602/prompt-v1.md"
      revocation: null

    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Task-authorization record. Session provenance, execution, exact-Head checks, independent review and Owner acceptance are not verified."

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
      - "AID-2026-602"
      - "storage-physical-consistency-contract"
      - "implementation-state-of-record"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-602 — Record the source-verified implementation state of the Storage consistency contract

## Role

You are the delegated spec-convergence author for `oahcom/AiMemoryBrainArchitecture`. The user is the decision principal; the coordinating operator applies the authored artifacts mechanically and reports repository verification results. Do not claim that operator application, CI, independent review, or Owner acceptance has occurred unless separately evidenced.

## Objective

Converge `10-storage-consistency/storage-physical-consistency-contract.md` onto the repository's actual, inspectable state so that its two open ambiguities stop being ambiguous:

1. the section 9 statement that a "current source-level discrepancy remains" is a claim without references;
2. the 2026-11-30 addendum lists eight MUST clauses and a three-item remediation plan with no clause identifiers, no per-item status and no mapping to the SC checkpoints it is supposed to unblock.

The result must let a reviewer check every assertion by opening a named file at a named line, and must not change any checkpoint result.

## Required content

1. Replace the section 9 discrepancy paragraph with a statement that names all three Fence write paths now present in the tree and defers exact references to the new section.
2. Give the eight addendum core atomicity requirements stable identifiers `AA-01` .. `AA-08` without renumbering the list.
3. Append a new section 10 recording, with file-and-line references:
   - the three Fence write paths, their entry points, where their sequence values come from, and whether they advance the authority watermark;
   - which read gates consult both the legacy and the authoritative fence tables;
   - what `apply_authoritative_forget_fence` establishes and what it does not;
   - the per-item status of the addendum's remediation plan;
   - the `AA-*` to `SC-*` mapping;
   - an explicit statement that no evidence gate is satisfied.
4. Keep `docs/en/` and `docs/zh-CN/` mirrors semantically equivalent to the canonical document, including the new section.

## Supplied baseline

- Default-branch HEAD at authoring time: `f299f8221c7482af39edb6077bd115cbba80603c`.
- The authoritative D/I projection was added by PR #1919 (AID-2026-550); it is present, read-gated, and mints nothing.
- The legacy `next_fence_sequence` path and the event-store `fence_meta.next_seq` path are still present and still reachable.
- The checkpoint table in section 8 currently records 10 `DOCUMENTED_ONLY` rows and 8 `EVIDENCE_REQUIRED` rows.

## Explicit authority and evidence boundary

This work item is documentation only. It is a source-inspection record, not acceptance.

Do not:

- change any SC row's class, PASS/FAIL result or count;
- declare the contract D/E/I/Storage-accepted, Verified, Approved or Canonical;
- claim backend conformance, crash, flush, replica, restore or anti-rollback evidence;
- modify Rust source, tests, storage schema, migration, runtime, CI workflow, governance checker or branch protection;
- open a competing Fence authority or propose new normative rules;
- invent line numbers that are not present in the recorded HEAD;
- claim independent review, CI success, merge or production readiness.

## Required deliverables

1. Canonical document change in `10-storage-consistency/`.
2. Equivalent `docs/en/` and `docs/zh-CN/` mirror changes.
3. AID-2026-602 `manifest.yaml`, this `prompt-v1.md`, and `session-evidence.md`.
4. One INDEX row that reports dispatch, review and acceptance without implying approval.

## Acceptance boundary

The deliverable is ready for operator application only when all four artifacts above are internally consistent and every recorded line reference resolves in the recorded HEAD. Repository schema checks, bilingual checks, session-evidence checks, exact-Head CI, independent review and Owner acceptance are separate states; do not collapse them into one success claim.
