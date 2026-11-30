---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Implementation behavior and local test measurements are recorded from the supplied task facts. The prompt snapshot is reconstructed; original platform-transmitted bytes and prompt provenance have not been independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-426

## Session role / use case

- Role: IMPLEMENTER.
- Use case: implement temporal Issue declaration validation for Session Evidence, preserving the legacy validation path for older pull requests while evaluating post-reference Issue edits for newly created pull requests.
- Related Issues: #1626 and #1341.

## Actual AI input

The task input represented by the work-item prompt snapshot is a reconstructed, publishable representation of the instructions used for this implementation.

It is not the original platform-transmitted prompt bytes, a raw conversation export, or an independently verified transcript. Any digest or byte count associated with that snapshot identifies the reconstructed file only. Prompt provenance remains `NOT_VERIFIED`.

## AI-visible output

The AI session produced the implementation design and code changes for loading Issue temporal metadata, integrating that metadata into declaration validation, and adding regression coverage for the new temporal behavior.

The implementation adds:

- `gh_graphql`
- `_issue_first_cross_reference_at`
- `_issue_user_content_edit_times`
- `_load_issue_temporal_metadata`

It extends `IssueRecord` with:

- `reference_at`
- `post_reference_edit_at`
- `temporal_check_complete`
- `temporal_check_source`

It extends `ValidationContext` with `pr_created_at` and connects the temporal metadata loading and validation behavior through `_load_context` and `check_03_issue_policy_declarations`.

This description records the implementation behavior and files, not a verbatim transcript of model output.

## Implementing session

The implementing session identity recorded for this work is:

```yaml
implementing_ai_session: 6b0a1fba-10a4-83ec-af85-8b199b214178
```

The identity is recorded as supplied. This record does not claim independent verification of the original platform session transcript.

## Implementation behavior recorded

The implementation distinguishes newly created pull requests from older pull requests using the PR creation timestamp.

For a new PR whose `created_at` is greater than or equal to `2026-12-01T00:00:00Z`:

1. The validator obtains the Issue's first cross-reference timestamp.
2. It obtains Issue `userContentEdits` timestamps through GraphQL.
3. It compares the edit timestamps with the first cross-reference timestamp.
4. An Issue edit at or after the first cross-reference timestamp, including an edit at exactly the same timestamp, makes the temporal declaration check `INCOMPLETE`.
5. The temporal metadata and check outcome are recorded on the `IssueRecord`, including whether the temporal check completed and the source used.

Older PRs retain the previous validation path. The implementation does not rebuild or substitute historical Issue bodies. The new temporal behavior is not applied retroactively to older PRs.

The temporal metadata is loaded through `_load_issue_temporal_metadata` and made available to declaration validation through the `ValidationContext` created by `_load_context`.

## Test migration and measurements

The test support layer in `tests/session_evidence/support.py` was extended with `pr_reference_at` and `issue_edits` inputs and timeline/GraphQL fakes. These allow tests to exercise the first-reference and Issue-edit timestamp behavior without relying on live GitHub API responses.

Five new test cases cover the new temporal behavior.

Operator-supplied local test measurements:

- `tests/session_evidence`: 158 tests, OK.
- `tests/merge_group`: 43 tests, OK.

For the #1341 merge-group evidence:

- Observed merge-group runs: 0.
- The merge queue is not enabled in the measured environment.
- A real merge-group check-run is therefore recorded as `NOT_APPLICABLE_ENVIRONMENT`, not as a passing merge-group run.
- Supporting evidence consists of workflow wiring, a real PR check-run, and local test runs of 28 and 13 tests.

These measurements are recorded as supplied. They do not establish a successful CI run or an actual merge-group execution.

## Scope boundary

This work covers the temporal Issue declaration behavior for #1626 and the related merge-group evidence and workflow wiring for #1341.

The change does not reconstruct historical Issue bodies. It preserves the old validation path for PRs created before the new cutoff. The temporal rule applies to PRs created at or after `2026-12-01T00:00:00Z`.

The #1341 merge-group limitation is environmental: no merge-group runs were available because the merge queue was not enabled. The check-run status is recorded as `NOT_APPLICABLE_ENVIRONMENT`.

## Review, merge and acceptance state

- Implementation behavior and local test results are recorded above.
- No successful CI result is claimed.
- No merge is claimed.
- No independent exact-Head review is claimed.
- No Owner acceptance is claimed.
- Prompt provenance remains `NOT_VERIFIED`.
