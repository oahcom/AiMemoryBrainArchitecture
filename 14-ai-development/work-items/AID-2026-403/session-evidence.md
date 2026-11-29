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
        - "14-ai-development/work-items/AID-2026-403/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the narrowed session scope and the distinction between the prior PR #1543 correction and this work item's preventive documentation and tests. It does not claim final-head CI or independent review."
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
    canonical_scope: "AI session evidence for AID-2026-403 squash-merge ledger prevention"
    canonical_scope_id: "ai-development/aid-2026-403-session-evidence"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "ledger"
      - "squash-merge"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2026-403

## Session role / use case

The AI assistant authored the scoped documentation and regression-test
artifacts for AID-2026-403. The user acted as the repository operator,
applied the proposed changes, and ran the repository's local and CI
validation commands.

This session evidence records the AI-assisted work scope and its limits. It
does not claim that the assistant independently accessed or modified a
production environment, pushed commits, merged the pull request, or executed
the user's local validation commands.

Implementing session identity:

implementing_ai_session: 6b0a1b3c-4eb8-83ec-b8db-3edd54c94988

## Actual AI input

The AI was asked to produce a narrowly scoped follow-up for issue #1547 and
PR #1629 in `oahcom/AiMemoryBrainArchitecture`.

The supplied task context established that:

- PR #1543 had already corrected the underlying defect.
- AID-2026-403 was limited to documenting the preventive ledger rule and
  adding two regression tests.
- The ledger must reference the actual target-branch squash commit, not an
  unmerged PR-branch commit whose changes happen to be present in the squash.
- The checker implementation was to remain unchanged.
- The regression tests needed to distinguish the PR-branch commit from the
  target-branch squash commit even when both were created within the same
  timestamp interval.
- Verification claims had to reflect actual results and must not represent
  unexecuted checks as passing.

The task also supplied the relevant test fixture behavior: `make_repin_commit()`
rewrites the pinned file and manifest before committing, while checking out
the baseline restores the old content. The squash test therefore needed to
recreate the repin transition and use a distinct commit message.

## AI-visible output

The AI authored the narrowed work-item documentation and regression-test
content for AID-2026-403.

The documented preventive rule requires a ledger entry for a squash merge to
reference the actual squash commit on the target branch. A non-ancestor
PR-branch commit is not accepted as a substitute merely because the squash
contains the same pin transition.

The two regression tests cover:

1. Acceptance of a ledger entry that references the target-branch squash
   commit, which is an ancestor of the target branch.
2. Rejection of a ledger entry that references the unmerged PR-branch commit,
   with a `NON_ANCESTOR_REPIN` finding, even though the target-branch squash
   contains the same pin transition.

To prevent same-second commit-object collisions, the tests create the
target-branch repin commit using the fixture's normal file-writing behavior
and then amend its commit message to differ from the PR-branch commit's
`repin manifest blob` message. Since the commit message is part of the Git
commit object, the two commits remain distinct even if their timestamps
coincide. Each test also asserts that the two commit SHAs differ.

The AI explicitly scoped out changes to `check_manifest_blob_pins.py`.
The underlying defect correction is attributed to PR #1543; this work item
delivers only the preventive documentation and the two regression tests.

## Scope and implementation record

This work item is associated with issue #1547 and PR #1629.

The implementation scope is:

- Document the squash-merge ledger reference requirement.
- Add the ancestor-squash acceptance regression test.
- Add the unmerged-PR-commit rejection regression test.

The checker implementation remains unchanged. This work item does not
reimplement or claim the underlying defect correction delivered by PR #1543.
It does not introduce non-ancestor equivalence or authorize a ledger reference
based solely on matching blob content or equivalent file changes.

## Relationship to prior correction

PR #1543 corrected the underlying defect associated with issue #1547.

AID-2026-403 is a follow-up preventive change. It records the target-branch
squash-commit reference rule and adds regression coverage to prevent a ledger
from referring to an unmerged PR-branch commit. It does not claim ownership
of, or re-deliver, the implementation performed by PR #1543.

## Execution and verification record

This file records the scoped implementation and the evidence available for
the work item. It does not assert that unreported verification steps have
passed.

The following results must be recorded from the actual final PR head before
they can be treated as completed evidence:

- The manifest pin ledger regression test suite.
- The manifest blob-pin checker CLI.
- The repository hygiene CLI.
- Required CI checks for the final PR head.
- Independent review and acceptance, where required by the repository gates.

No final-head test result, CI result, independent review, merge, or owner
acceptance is asserted here unless separately recorded with its actual
evidence.

Earlier test results from a broader or superseded implementation scope must
not be represented as verification of the narrowed implementation in this
work item.

## Evidence limitations

This session evidence documents the scoped changes and their intended
regression coverage. It is not a substitute for CI results, a final-head
review, or the authoritative work-item claim registry.

The work item remains subject to the repository's required gates and review
process.
