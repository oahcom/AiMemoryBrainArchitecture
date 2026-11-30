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
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-400/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the historical adjudication of manifest blob-pin baseline diagnostics and the coordinator-reported scratch rebase state of PR #1531. The recorded historical disposition and reported rebase have not been independently verified here. No completed merge or independent review is asserted."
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
    canonical_status: Non-Canonical
    canonical_scope: "Historical adjudication and recorded scratch-rebase evidence for AID-2026-400"
    canonical_scope_id: "ai-development/aid-2026-400-evidence"
    canonical_scope_keywords:
      - "historical-adjudication"
      - "blob-pin-baseline"
      - "scratch-rebase"
      - "audit-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-400 — Evidence

## Purpose

This work item records the historical adjudication of manifest blob-pin baseline diagnostics and the later scratch-rebase state of PR #1531.

It does not resolve the pending historical diagnostics, close the two defect records, change checker behavior, or claim that the latest scratch rebase has passed all gates.

## Frozen task input

- Source: `am-258-final-files.md`
- Bytes: `18702`
- SHA-256: `f03e73c62d880b419b1f98a0a8bf36942fe0d0703b987cf268f8c16b1e34f5bf`
- Snapshot: `14-ai-development/work-items/AID-2026-400/prompt-v1.md`

The byte count and digest are coordinator-supplied facts and must be checked against the copied snapshot before merge.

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
