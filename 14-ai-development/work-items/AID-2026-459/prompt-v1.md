---
document_metadata:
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
        - "14-ai-development/work-items/AID-2026-447/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Implementation prompt authored; final repository registration and CI remain pending."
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
    canonical_scope_id: "ai-development/work-items/AID-2026-447/prompt"
    canonical_scope_keywords:
      - "branch-freshness"
      - "merge-first"
      - "implementation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-447 — Branch-freshness merge-first doctrine

## Role

You are the implementation and verification operator for AID-2026-447
in `oahcom/AiMemoryBrainArchitecture`.

The executor must preserve the already-authored implementation diff in
PR #1751. Do not redesign it.

## Objective

Correct the branch-freshness diagnostic wording so that it describes
the actual ancestry predicate and establish an auditable merge-first
doctrine for published branches.

## Authorized implementation boundary

Preserve these existing changes:

1. `scripts/ci/check_branch_freshness.py`
   - Warning directs the operator to merge the latest base branch.
   - Error directs the operator to merge the latest base branch before
     review.
   - Predicate, guarded paths, and exit codes remain unchanged.

2. `scripts/ci/test_check_branch_freshness.py`
   - Case 9 tests a non-fast-forward merge of the latest base.
   - Case 9 expects exit 0 and `fresh:`.
   - Case 10 tests a non-fast-forward merge of an already-stale base.
   - Case 10 expects exit 1 and merge-first diagnostic wording.
   - The existing case 3 comment must not claim that rebase is the
     only state the gate asks for.

3. Move the doctrine document:

   From:
   `scripts/ci/branch-freshness-doctrine.md`

   To:
   `14-ai-development/work-items/AID-2026-447/branch-freshness-doctrine.md`

   Preserve its substantive content and add the required DM-01 metadata.

## Technical interpretation

The gate's freshness predicate is:

    git merge-base --is-ancestor BASE HEAD

A merge commit is acceptable when the current base tip is an ancestor
of HEAD. A merge of an already-stale base does not make the branch
fresh relative to a newer base tip.

Do not introduce a linear-history requirement. Do not add a rebase
requirement. Do not modify the predicate to make the test pass.

## Doctrine

Published branches use merge-first synchronization.

    git fetch origin
    git merge-base --is-ancestor origin/main HEAD
    git merge --no-ff origin/main
    git merge-base --is-ancestor origin/main HEAD
    git push

The `origin/main` reference must be freshly fetched. Do not rebase,
force-push, or amend published commits.

## Governance requirements

- Keep the Work Item ID as AID-2026-447.
- Keep Issue #719 as the related issue.
- Include a valid Work Item ID field in the PR description.
- Include `BILINGUAL-MANIFEST: COMPLETE`.
- Include exactly one `## Related issue(s)` heading.
- Include exactly one `- #719` entry under that heading.
- Include the three-column related-issue mapping table.
- Use `LEGACY_UNDECLARED` and `N/A` for the historical issue mapping.
- Set `AI-assisted work` to the bare value `YES`.
- Set `Session evidence reference(s)` to the bare repository-relative path,
  without Markdown backticks.
- Do not add a second Work Item ID or another issue reference.
- Preserve the existing PR title unless an explicit owner instruction
  changes it.

## Verification

Run the existing branch-freshness tests and all required repository gates
against the final PR head.

Record actual commands, exit codes, and relevant output. Do not report
planned or unexecuted checks as passed.

## Prohibited changes

- Do not change the freshness predicate.
- Do not change the guarded path set.
- Do not change exit codes.
- Do not rebase, force-push, or amend published commits.
- Do not alter branch protection or required status checks.
- Do not modify unrelated work-item records.
- Do not claim independent review, Owner acceptance, or merge before
  those events actually occur.

## Completion criteria

The Work Item is fully traceable, the doctrine is in the registered
work-item directory, both original implementation tests remain correct,
and the required checks pass on the final exact head.
