---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-06"
      last_verification_note: null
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
---

# AID-2026-1015 Prompt v1

## Work item

- Issue: #2811
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `release/2026-12-06`
- Base commit: `87540589cba75c762228d33bfaaa26e3241fe9ce`
- Authoring session: `6b148682-56e4-83ee-b5ef-2663f622d9c7`
- Account: `acct1`
- Date: 2026-12-06

## Prompt specification

Act as the authoring engineer for Work Item `AID-2026-1015`. Inspect the
specified repository baseline and produce a minimal, standard-library-only
patch for the following three fixes:

1. In `scripts/ci/test_release_train_integration.py`, fix the
   `local_remote_run` test wrapper so it accepts `timeout=None` and forwards
   `timeout=timeout` to the real `GitHubCLI._run` implementation.
2. Add `sync_release_branch_to_main` to
   `scripts/ci/release_train_integration.py`. It must skip locked branches,
   fast-forward an unlocked release branch only when it is a strict ancestor
   of main (`ahead`, `behind_by=0`), leave identical and ahead-of-main
   branches unchanged, and report divergence without force-pushing. Add the
   required `GitHubCLI` compare, SHA lookup, and non-force fast-forward
   operations, and wire synchronization and warning reporting into
   `ensure_branch_locks`.
3. Add a bounded retry for transient `OUTCOME_UNKNOWN` dispatcher failures
   in `dispatch_chatgpt_owner_eval_with_session`, preserving fail-closed
   behavior for other failures and after the retry bound is exhausted.

Keep the change minimal, preserve existing interfaces where possible, and
cover the behavior with focused unit tests. Do not force-push or silently
advance diverged branches. Treat the stated base commit as immutable and
perform no repository writes during inspection.
