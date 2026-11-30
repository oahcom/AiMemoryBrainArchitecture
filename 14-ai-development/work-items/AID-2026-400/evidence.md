---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-400/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Frontmatter added for GOV-DOC-002 classification; body text unchanged."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-400"
      - "AID-2026-400 — Evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
---

# AID-2026-400 — Evidence

## Purpose

This work item records the historical adjudication of manifest blob-pin baseline diagnostics and the later scratch-rebase state of PR #1531.

It does not resolve the pending historical diagnostics, close the two defect records, change checker behavior, or claim that the latest scratch rebase has passed all gates.

## Frozen task input and committed snapshot

### Original execution input

The original execution input is retained as a historical execution
fact:

- Source: `am-258-final-files.md`
- Original execution-input bytes: `18702`
- Original execution-input SHA-256:
  `f03e73c62d880b419b1f98a0a8bf36942fe0d0703b987cf268f8c16b1e34f5bf`
- Original execution-input Git blob:
  `9ff8492ca22436a95e55e02df873db1739f0fc65`

The original execution-input Git blob remains available in the
repository object database. Its recorded size and SHA-256 match the
original frozen values.

### Current committed prompt snapshot

The current manifest pins identify the complete metadata-bearing
committed file:

- Snapshot:
  `14-ai-development/work-items/AID-2026-400/prompt-v1.md`
- Committed snapshot bytes: `19964`
- Committed snapshot SHA-256:
  `5fc35907ea5e8dd1096cc28ef744b293c35de9e565f2eb2124557e09a96c0539`
- Committed snapshot Git blob:
  `711f8854cd10b2b9289da7ccf2b7ffd487ed5e47`

The committed file contains a 1261-byte `document_metadata`
frontmatter block followed by a one-byte separator newline.

Byte-level comparison established that the remaining 18703-byte
prompt body differs from the original 18702-byte execution input
only by one additional leading newline. Removing that one leading
newline yields bytes identical to the original execution input.

Accordingly, the original 18702-byte execution input was not
substantively changed. The committed prompt file was extended with
document metadata and its separator newline; the original execution
content remains byte-for-byte preserved within it after accounting
for that separator.

The original execution-input SHA-256, Git blob, and byte count above
describe the historical execution input. The current manifest
`prompt_sha256`, `prompt_file_blob_sha`, and
`executed_prompt_sha256` identify the complete committed
metadata-bearing snapshot. These values describe different byte
sequences and must not be substituted for one another.

The earlier instruction to verify the coordinator-supplied original
digest and byte count against the current committed snapshot before
merge is superseded by this explicit byte-level reconciliation.

## Historical adjudication anchor

- Commit: `daa935f7a7ecc808f1775be8cf153cf715961b08`
- Original record commit: `4de0e74e5bcf3d0696353236295de37d86f9c721`
- Original record commit parent: `daa935f7a7ecc808f1775be8cf153cf715961b08`

The historical disposition was:

| Disposition | Count |
|---|---:|
| Superseded by current manifest values | 11 |
| Duplicate old-format entries | 2 |
| Transferred to standalone defect records | 6 |
| Retained in pending historical review ledger | 18 |
| Active ratchet findings at that historical snapshot | 4 |

These figures describe the historical snapshot only. They must not be rewritten to describe a later main state.

## Historical diagnostic records

The historical package consists of the unchanged active baseline
and three separately retained audit records:

1. `scripts/ci/baselines/manifest-blob-pins.txt`
   (preserved unchanged; not part of this PR's diff)
2. `14-ai-development/work-items/AID-2026-400/pending-historical-diagnostics.md`
3. `14-ai-development/work-items/AID-2026-400/DEFECT-1-frontmatter-blob-sha.md`
4. `14-ai-development/work-items/AID-2026-400/DEFECT-2-nested-gate-a-reconstruction.md`

The pending ledger retains 18 historical diagnostics.
Both defect records remain OPEN.

The historical manifest-pin ledger note below records the
subsequently corrected provenance issue. It is not a current
checker finding.

### Historical manifest-pin ledger note

An earlier checker version reported a manifest-pin-ledger reachability
failure because the recorded repin commit was not an ancestor of the
target commit. The ledger provenance was subsequently corrected by
PRs #1543 and #1554.

This is historical context only. It is not a current checker finding,
and it must not be interpreted as evidence that the current manifest
blob-pin baseline contains outstanding findings. Evaluate ledger
reachability and the active baseline using the checker and baseline
present in the exact target commit under review.

## PR #1531 history

- PR: #1531
- State: closed
- Merged: false
- Closed at: `2026-11-28T05:58:16Z`
- Closed by: `oahcom`
- Original PR head: `71fc753843c2b7684fd6cf50323ff04cd20f1ca0`
- Recorded PR base at closure: `c72ba09685eff8f4e00cbf05182dcfdf5d1815a4`
- PR head ref: `refs/pull/1531/head` = `71fc753843c2b7684fd6cf50323ff04cd20f1ca0`
- Remote branch ref: `refs/heads/ci/reconcile-manifest-blob-pin-diagnostics` = `78264048012f5d1dc6cdb17990cb756f44a60440`
- The PR head and remote branch head are different and have no ancestor relationship.
- Historical scratch base: `f0843a8f38a420883921cfda96b515204967f885`
- Historical scratch rebase commit: `43bde81a60bfe86e96e2f4b9d00c323cee6c5ca1`
- Historical scratch branch: `scratch/rebase-1531`
- Historical scratch worktree: `D:\code\wt-scratch-1531`

The historical scratch commit was not pushed as the PR head. It is retained only as evidence of the earlier scratch rebase attempt. It is not the current audit candidate and is not the basis of the new PR.

The PR was explicitly closed without merge. The closure disposition freezes the PR: do not push to, rebase, amend, cherry-pick, resolve conflicts in, reopen, delete, or merge the frozen PR branch. The distinct remote branch ref is also preserved without modification. Any continuation must use a new branch and a new PR based on the then-current main.

## Scratch validation

This section records the validation of the new audit-only candidate rebuilt directly on the exact current main. It is distinct from the earlier historical scratch-rebase attempt recorded by commit `43bde81a60bfe86e96e2f4b9d00c323cee6c5ca1`; the historical attempt and its results are not represented as validation of this candidate.

- Validation base: `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`
- Candidate: the current commit at the time of this validation, on local branch `ci/reconcile-manifest-blob-pin-diagnostics-aid-400`
- Candidate parent: `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`
- Candidate has one parent.

### Ratchet

- Baseline ref: `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`
- Base: 2
- Candidate: 2
- Added: 0
- Removed: 0
- Current: 2
- Regressions: 0
- Remaining fixed: 0
- Result: PASS

The candidate preserves the authorized two-entry failure baseline. The ratchet reports no added findings and no regressions. The upstream ledger `INCOMPLETE` finding described in the earlier scratch validation is no longer present in this validation result.

### Repository new-file admission

- New paths checked: 7
- Result: PASS

### Work-item uniqueness

- Result: PASS
- The candidate introduces exactly one new work-item ID relative to the recorded validation base.
- No duplicate declarations were reported.
- The registry was absent in both trees.

### Line endings

- Result: PASS
- No line-ending violations were reported.
- The check completed successfully against the recorded validation base.

### Manifest parsing

- Result: PASS
- All discovered manifests parsed successfully.
- No manifest parse failures were reported.

### Manifest schema

- Result: PASS
- The legacy ratchet is not repository-wide conformance.
- The check is read-only and modifies no manifest or repository file.

### Traceability

- Result: PASS
- No traceability errors were reported.
- Warnings were reported; their exact count is retained in the original validation output.

All seven reported validation gates completed with exit code 0 for the validated candidate commit on local branch `ci/reconcile-manifest-blob-pin-diagnostics-aid-400`, against base `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`. Exact gate counts are preserved in the coordinator-reported raw validation output; this summary intentionally avoids duplicating counts that can change as main advances.

These are local candidate validation results. They do not assert that the candidate has been pushed, that a new PR has been created, that GitHub CI has passed, or that independent review or Owner acceptance has occurred.

## Current status

- PR #1531 is closed and was not merged.
- PR #1531 was closed by `oahcom` at `2026-11-28T05:58:16Z`.
- The closure disposition explicitly freezes the PR and prohibits further changes to, reopening, or merging of that PR.
- `refs/pull/1531/head` remains `71fc753843c2b7684fd6cf50323ff04cd20f1ca0`.
- The distinct remote branch `refs/heads/ci/reconcile-manifest-blob-pin-diagnostics` is at `78264048012f5d1dc6cdb17990cb756f44a60440`.
- Those two refs have no ancestor relationship. Neither ref is modified by this continuation.
- The new audit-only candidate was rebuilt directly on the exact current main recorded as the validation base in this evidence; its commit identity is intentionally not embedded in this self-referential record.
- The new candidate is on local branch `ci/reconcile-manifest-blob-pin-diagnostics-aid-400`; it has not been pushed.
- The candidate's seven local validation gates pass. The ratchet reports `base=2 candidate=2 added=0 removed=0 current=2 regressions=0`.
- The upstream ledger repair has landed through PRs #1543 and #1554. The ledger `repin_commit` references identify `2ab66153dbcdd8a8f2d68d234914751a748a8f74`.
- The manifest blob-pin checker completed against the validated candidate with no `INCOMPLETE`, `MISMATCH`, or `UNBOUND` findings. The two existing AID-2026-261 `PATH_MISSING` sentinel findings remain in the authorized baseline and are not claimed as resolved by this audit-only candidate. The exact checker counts are preserved in the coordinator-reported raw output for this validation.
- The two existing `PATH_MISSING` findings remain part of the current baseline; this candidate does not claim to resolve them.
- No CI success on a new PR, independent exact-head review, Owner acceptance, or merge is asserted.
