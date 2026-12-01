---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: "04-memory-compiler/decision-change-log.md"
    zh-CN: "04-memory-compiler/decision-change-log.zh-CN.md"
---

# AID-2026-525 — Authority-wide canonical commit_sequence

## Objective

Record and implement the decided scope of the canonical commit sequence for the SQLite memory storage implementation. Ensure both canonical sequence allocation paths use one helper, preserve the existing change-pagination contract, and keep the Chinese decision log semantically aligned with the English decision log.

Repository: `oahcom/AiMemoryBrainArchitecture`

Base: branch `origin/main`, commit `f299f8221`.

Implementation branch: `feat/aid-commit-sequence-scope`.

## Decision to encode

The canonical commit cursor is globally ordered within one Canonical Memory authority:

- There is one canonical commit sequence per `brain_authority_id`.
- The cursor shape is `(brain_authority_id, commit_sequence)`.
- The sequence is not partitioned by Memory aggregate or scope.
- It is not a distributed global clock across Brain authorities.
- A successful canonical transaction receives one sequence value in serialized commit order.
- Sequence allocation and durable canonical commit share the same atomic transaction boundary.
- Rejected, aborted, or rolled-back transactions do not consume a committed sequence value.
- Aggregate revisions and LifecycleEvent cursors remain independent sequence namespaces.

## SQLite allocation requirements

- Use the append-only `commit_log` as the authority-wide ordering record.
- Compute the next sequence from the maximum committed `commit_sequence` in `commit_log`.
- Keep sequence allocation inside the caller's write transaction.
- Direct canonical commit and prepared-version publication must call the same `next_canonical_sequence` helper.
- Prepared versions may use hidden negative sequence values before publication; those values are not canonical committed sequence values.
- Preserve the append-only `commit_log` invariant. Do not add an unrelated allocator table or change the existing persistence model.

## Change pagination contract — preserve exactly

`list_changes` must retain its established behavior:

- Read changes in ascending global `commit_sequence` order.
- Apply scope visibility filtering before applying the requested page limit.
- `next_cursor` is the sequence of the last returned visible record.
- If no visible record is returned, `next_cursor` is `None`.
- Invisible rows do not advance the cursor, including invisible rows at the tail of the scan.
- A zero limit returns an empty page and preserves the input cursor.

Do not alter the trait documentation or existing assertions to accommodate a different cursor interpretation.

## Required integration coverage

The integration test file must cover all of the following:

1. Strictly increasing canonical sequence values across distinct scopes.
2. Reopening the database continues after the last committed sequence.
3. Concurrent or interleaved writers receive unique, non-regressing sequence values.
4. Hidden preparation rows or other invisible sequence gaps do not cause visible records to be skipped or duplicated.
5. An exhausted page with no visible records returns `next_cursor == None`.
6. A rolled-back transaction does not consume a canonical committed sequence value.
7. A zero-limit request preserves its supplied cursor.

Use the existing crate dependencies and repository test conventions. Do not add dependencies. Avoid Clippy warnings, including dropping a `Copy` value explicitly.

## Required documentation changes

In the Chinese decision-log mirror:

- Replace the exact two historical Chinese passages supplied in the task instructions with updated text that records the decided authority-wide sequence scope.
- Insert a Chinese mirror section titled `### Canonical commit_sequence 作用域（DECIDED）` after the final bullet of `### 更新后的依赖处置` and before section 9.
- Preserve the D-REV-P1-003 OPEN status and do not imply that the unrelated producer-registration/atomic-publication barrier is closed.

The English decision log already contains the decision section. Do not rewrite its unrelated historical material.

## Acceptance and evidence rules

- The targeted command `cargo test -p memory-storage-sqlite` must be recorded with its actual unit, integration, and doc-test counts.
- Do not claim `cargo test --workspace`, Clippy, formatting checks, or CI passed unless each was actually run.
- Do not claim that the branch was pushed, a pull request was opened, the change was merged, an independent review occurred, or an Owner accepted the decision unless evidence exists.
- Do not create or cite a tracking issue for this work item.
- Keep `implementation.status` as `IMPLEMENTED`, `review.status` as `PENDING`, and `acceptance_authority` as `NOT_ASSIGNED` until their respective evidence-backed transitions occur.

## Deliverables

- Centralized SQLite canonical sequence allocation helper used by both allocation paths.
- No semantic change to `list_changes`.
- Complete SQLite integration coverage.
- Chinese decision-log replacements and inserted mirror section.
- Work-item manifest, prompt, session evidence, and index registration.
- Pull-request title beginning with `feat(storage):` and a body that describes the decision, implementation, verification, and outstanding review/acceptance boundary without using bare repository paths.
