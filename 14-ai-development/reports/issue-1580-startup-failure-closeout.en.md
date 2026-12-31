---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
      verification_status: Verified
      last_verified_date: "2026-11-30"
      last_verification_note: "All numbers are taken from GitHub REST measurements on 2026-11-30 (actions/runs, actions/runs/{id}/attempts/1, commits/{sha}/check-runs, pulls/1500); no second-hand summary is used. This change is documentation only and contains no code change."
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #1580 Closeout — Transient GitHub Actions Startup Failures

**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Issue:** #1580  
**Related PR:** #1500  
**Evidence date:** 2026-11-30  
**Disposition:** Resolved; close issue.

## 1. Final determination

Issue #1580 documented a transient GitHub Actions startup-failure incident affecting PR #1500 head `f4ddc6a8`.

The original incident was real. However, subsequent GitHub API observations establish that the original claim of permanent context loss and mandatory creation of a new commit was incorrect.

The incident was recoverable through workflow reruns on the same head.

This closeout supersedes the original issue's inaccurate statements about the permanent absence of check-runs and the necessity of a new head.

## 2. Corrected incident evidence

### 2.1 Original head

Full head SHA:

`f4ddc6a8b7a3ae5dd471c0b14cbfe4b9d9a5c0e4`

The workflow-runs endpoint returned 16 runs for this head.

The observed current run attempts were all attempt 2:

- 11 runs completed successfully.
- 5 runs completed as cancelled.
- The cancelled runs had successful sibling runs producing the corresponding contexts.

Three sampled attempt-1 records independently confirmed `completed/startup_failure`:

| Run ID | Workflow | Attempt-1 conclusion |
|---|---|---|
| 46219705461 | Session identity ratchet | startup_failure |
| 46219724513 | Bilingual documentation gate | startup_failure |
| 46219705399 | Runner admission policy | startup_failure |

These observations establish that startup failures occurred and that subsequent attempts were executed.

### 2.2 Check-run recovery

The check-runs endpoint for the original head returned:

`total_count = 29`

The required contexts were present with `completed/success` conclusions.

Five cancelled runs also had successful sibling runs for the corresponding contexts. Cancelled duplicate runs do not invalidate the successful results.

Therefore:

- `check-runs total=0` is no longer an accurate description of the observed head state.
- Permanent absence of the required contexts is disproved.
- A new commit was not necessary for recovery.
- The successful reruns demonstrate that the same head could recover the missing check results.

A startup failure itself does not produce a check-run. This does not imply that the missing result can never be recovered: a subsequent workflow attempt can produce it.

### 2.3 PR #1500 final outcome

PR #1500 was merged at:

`2026-11-29T03:54:25Z`

Final head:

`d2be277a7e900eac029040e2588dd15aaeafbb07`

Observed final state:

- PR status check rollup: `SUCCESS`
- Check-runs: 28, all successful
- Workflow runs: 13, all successful

The incident therefore has a verified successful recovery and a completed PR outcome.

## 3. Relationship to PRs #1723 and #1757

PR #1723 introduced required-context production auditing and merge-ref freshness diagnostics.

PR #1757 fixed an array-response handling defect in the checker.

Both PRs reference Issue #1580 as a related issue, but neither implements a dedicated startup-failure/attempt-recovery diagnosis.

The merge-conflict and stale merge-ref explanation associated with PR #1723 is a distinct failure mechanism. It must not be retroactively attributed to the startup-failure incident documented by Issue #1580.

These PRs are not treated as proof that the startup-failure diagnostic capability has been implemented.

## 4. Historical scope boundary

The 19 required contexts observed on 2026-11-30 must not be retroactively applied to the 2026-11-29 incident.

In particular, `Work-item claim uniqueness` and `Session identity preflight` were introduced after the incident date and were not part of the original 16-context incident scope.

This closeout does not change the acceptance criteria of Issues #1350 or #1566.

The offline state of `zesu-x64` remains unrelated background information. No causal relationship between that runner and the documented startup failures has been established.

## 5. Final disposition

Issue #1580 is resolved and should be closed.

The closure is based on the following facts:

1. The original startup failures occurred.
2. Subsequent workflow attempts recovered the required check results on the original head.
3. PR #1500 ultimately passed its checks and was merged.
4. The original assertion that a new head was mandatory is disproved by the observed rerun recovery.

No additional code modification, branch-protection change, required-context baseline modification, or new work-item creation is required to close this historical incident.

Future enhancement of the required-context checker to distinguish unscheduled workflows from startup-failed workflow attempts is a separate potential engineering task and is not a prerequisite for this issue's closure.

## Zero-Drift Combine Parity Verification for #4265 (2026-12-30)

- Verified on `release/2026-12-30`: target commit `1ec09af4675d9d9546445370d948c4e5dfcd9004` (PR #4265, `ORI=0`, retroactive attestation `#5074` already on `origin/main`) achieves zero-drift parity with `origin/main` across all conflict paths; this carrier appends bilingual verification notes only with zero code or CI changes.
