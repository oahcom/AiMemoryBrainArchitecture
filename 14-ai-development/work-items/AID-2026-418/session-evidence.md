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
      last_verification_note: "Session identity was supplied for this record. The prompt snapshot is reconstructed. Test results and source-tree observations are operator-reported and have not been independently reproduced here."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-418

## Session role / use case

- Role: IMPLEMENTER.
- Use case: implement the #1595 correction to Session Evidence written-path attribution and migrate its regression tests.

## Actual AI input

The prompt snapshot at `14-ai-development/work-items/AID-2026-418/prompt-v1.md` is a reconstructed, publishable representation of the implementation task.

It is not the original platform-transmitted prompt bytes, a verbatim transport capture, or an independently verified transcript. Its recorded SHA-256 and byte count identify the reconstructed file only. Prompt provenance remains `NOT_VERIFIED`.

## AI-visible output

The implementing session specified event-specific written-path attribution for Session Evidence: merge-group events retain compare-endpoint attribution using the merge-group base SHA and head SHA, while ordinary pull-request events use the pull request's own files list. The implementation also preserves fail-closed behavior and regression coverage for both event paths.

The operator reports that this implementation was applied to the modified tree. This section describes the work product and does not claim that this record independently inspected the modified working tree or reproduced the implementation.

## Implementing session

The implementing session identity recorded for this work is:

```yaml
implementing_ai_session: 6b0a1fba-10a4-83ec-af85-8b199b214178
```

The session identity is recorded as supplied. This document does not claim independent verification of the platform session transcript.

## Implementation behavior recorded

The operator reports that `scripts/governance/session_evidence/validate.py` now:

- Retains `gh_compare_paths(repo, base_sha, head_sha)` for `GITHUB_EVENT_NAME == "merge_group"`, using the merge-group base SHA and head SHA.
- Uses `gh_pr_files_paths(repo, pr_number)` for ordinary pull-request events, reading `/repos/{repo}/pulls/{pr_number}/files?per_page=100` through `gh_api`.
- Accepts a bare list or `{"items": [...]}` response from the pull-request files endpoint.
- Rejects a PR-files response marked `truncated`.
- Rejects a PR-files result containing 3000 or more entries.
- Rejects PR-files entries without `filename`.
- Rejects rename entries without `previous_filename`.
- Includes both `filename` and `previous_filename` in the PR-files path set when present.
- Fails closed for merge-group events when compare inputs or compare results are missing, invalid, or incomplete.
- Preserves event-specific exception-translation behavior: merge-group compare failures are treated as incomplete validation, while ordinary PR files-list failures retain the PR validation error behavior.

The implementation therefore does not delete `gh_compare_paths`, and merge-group events do not return `None` merely because the event is `merge_group`.

## Test migration and measurements

The operator reports that the test changes preserve coverage for both event paths:

- The shared fake API in `tests/session_evidence/support.py` provides the PR files endpoint response used by ordinary pull-request tests.
- Ordinary PR test patches use `gh_pr_files_paths` with fake functions accepting `(repo, pr_number)`.
- PR-files helper coverage verifies invalid inputs and responses, the 3000-entry limit, and changed plus renamed paths.
- Merge-group integration coverage exercises compare-based written-path attribution.
- The previously failing tests `test_cumulative_candidate_checks_both_member_bodies`, `test_one_invalid_member_makes_entire_candidate_violation`, and `test_summary_records_member_head_and_body_digest` now pass.

The operator reports the following local test results on the modified tree:

```text
python -m unittest discover -s tests/session_evidence -p "test_*.py"
Ran 154 tests
OK

python -m unittest discover -s tests/merge_group -p "test_*.py"
Ran 43 tests
OK
```

These results are operator-reported. They have not been independently reproduced in this record. They are local test results and do not establish a GitHub Actions CI pass.

## Scope boundary

The change is limited to event-specific written-path attribution and the corresponding tests.

Merge-group events continue to use `gh_compare_paths` with the merge-group base SHA and head SHA. Ordinary pull-request events use `gh_pr_files_paths` to obtain the pull request's own files list. The PR-files helper rejects truncated responses, results containing 3000 or more entries, missing filenames, and rename entries without `previous_filename`; it includes both old and new paths for valid rename entries.

The operator reports no changes to `check_09`, `check_03`, blob-pin behavior, the written-or-cited rule, workflow topology, branch protection, or required contexts. No normative governance source document was touched; a bilingual normative-manifest completion claim is therefore not applicable.

## Review, merge and acceptance state

No PR number, implementation commit SHA, or GitHub Actions CI result is supplied in this record.

No merge, independent exact-Head review, or Owner acceptance is claimed. The review contract remains pending, and the acceptance state remains unassigned.
