---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Reconstructed task snapshot based on the implementation specification and operator report; not the original platform-transmitted prompt bytes."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-418 — Use the pull-request file list for Session Evidence written-path attribution

## Repository and work item

Repository: `oahcom/AiMemoryBrainArchitecture`

Work item: `AID-2026-418`

Tracking Issue: `#1595`

Base branch: `main`

Base commit: `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`

## Defect

The Session Evidence validator previously inferred whether a path was written by the pull request from GitHub's compare endpoint:

`/repos/{repo}/compare/{base_sha}...{head_sha}`

That endpoint reports the difference between two commits. If the base branch advances after the pull request was created, the comparison can include paths introduced by commits that reached the base independently of the pull request. Such paths must not be attributed to the pull request as written paths.

## Implemented behavior to record

The implementation replaces `gh_compare_paths` with `gh_pr_files_paths(repo, pr_number)` in `scripts/governance/session_evidence/validate.py`.

The new helper reads:

`/repos/{repo}/pulls/{pr_number}/files?per_page=100`

through the existing `gh_api` pagination behavior. It accepts either a bare list or the existing API wrapper shape `{"items": [...]}`. It fails closed for a response marked `truncated`, a result containing 3000 or more entries, an entry without `filename`, and a rename entry without `previous_filename`. For each valid entry it includes `filename` and, when present, `previous_filename`, so both sides of a rename are represented.

`_changed_paths_for_manifest` returns `None` for `GITHUB_EVENT_NAME == "merge_group"` without making an API call, because a merge-group event has no single pull request whose file list can be queried. For other events it obtains the written-path set from `gh_pr_files_paths(ctx.repo, ctx.pr_number)`, retaining the existing exception-translation behavior.

The obsolete `gh_compare_paths` helper is deleted. No reference to it remains under `scripts/`, `tests/`, or `.github/`.

## Test migration

In `tests/session_evidence/support.py`, the fake API responds to the pull-request files endpoint with `{"items": []}`.

In `tests/session_evidence/test_validate.py`:
- Ten `patch_validate` targets are changed from `gh_compare_paths` to `gh_pr_files_paths`, with fakes accepting `(repo, pr_number)`.
- The three direct compare-helper tests are replaced by:
  - `test_gh_pr_files_paths_rejects_invalid_input_and_responses`
  - `test_gh_pr_files_paths_rejects_file_limit`
  - `test_gh_pr_files_paths_returns_changed_and_renamed_paths`
- `test_truncated_compare_fails_closed` is renamed to `test_pr_files_failure_fails_closed` and exercises the 3000-entry limit.

## Scope boundary

The change is limited to the source used to determine the pull request's written-path set and the corresponding test migration. It does not change `check_09`, `check_03`, blob-pin behavior, workflow topology, branch protection, branch-protection rules, required contexts, or the written-or-cited rule. It does not redesign or otherwise re-specify the implementation.

## Reported local measurements

The operator reports the following results on the modified tree:

`python -m unittest tests.session_evidence.test_validate`
`Ran 100 tests in 0.241s`
`OK`

`python -m unittest tests.session_evidence.test_gate_stability`
`Ran 4 tests`
`OK`

The operator also reports that no `gh_compare_paths` reference remains under `scripts/`, `tests/`, or `.github/`.

These are operator-reported local test results. They are not a claim that GitHub Actions CI passed.

## Completion constraints

Record the implementation as present in the modified tree and the two test results exactly as reported. Do not claim a CI pass, merge, independent review, or Owner acceptance. Do not claim that the work item has been independently reviewed or accepted.
