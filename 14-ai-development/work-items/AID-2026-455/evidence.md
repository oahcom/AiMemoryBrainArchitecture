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
        - "14-ai-development/work-items/AID-2026-455/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The 180-test failure report is operator-supplied. The route-B correction has not yet been executed."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Evidence record for AID-2026-455 implementation and correction."
    canonical_scope_id: "ai-development/aid-2026-455-evidence"
    canonical_scope_keywords:
      - "AID-2026-455"
      - "Issue 1736"
      - "Issue 1735"
      - "Issue 1641"
      - "180 tests"
      - "temporal coverage"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Implementation and correction evidence — AID-2026-455

## Identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work Item: `AID-2026-455`
- Related Issues: #1736, #1735
- Existing contract: #1641
- Base branch: `main`
- Base commit: `444c9c5df47738165711f1243301436998828c85`
- Effective time: `2026-12-01T00:00:00Z`

## First implementation result — operator-reported

The delegated operator applied the first implementation and ran:

`python -m unittest discover -s tests/session_evidence -p "test_*.py"`

The exact reported summary was:

- Ran 180 tests.
- One error.
- One failure.

The error was:

`test_historical_issue_later_filled_yes_keeps_legacy_mapping (test_gate_stability.IssueDeclarationStabilityTests)`

The failure was:

`test_new_pr_fails_closed_when_user_content_edit_is_after_cross_reference (test_validate.TemporalDeclarationTests)`

These results are operator-reported measurements. They are not independently reproduced in this record.

## Conflict analysis and decision

The first implementation added a rejection for any current YES or NO
declaration when the mapping was LEGACY_UNDECLARED.

That behavior conflicts with the existing Issue #1641 contract.

The existing test in
`tests/session_evidence/test_gate_stability.py` constructs:

- A historical Issue created at `2098-01-01T00:00:00Z`.
- A current Issue body containing YES.
- A PR created at `2098-06-01T00:00:00Z`.
- An effective time of `2099-01-01T00:00:00Z`.
- A mapping of `LEGACY_UNDECLARED` with no evidence references.

The test intentionally expects validation to succeed.

This is not an accidental test fixture. It protects the product decision
that historical Issue declarations are not retroactively validated
against current Issue content when the PR predates the effective time.

### Correction decision

Route B is selected.

Issue #1641 is preserved. Issue #1736 defines the temporal coverage
states rather than reversing the historical exemption.

Pre-cutoff coverage is explicitly identified by:

`pre_cutoff_current_body_only`

This state means:

- No historical timeline request is made.
- No GraphQL body-edit-history request is made.
- Current Issue content is available but cannot establish the declaration
  at the PR's first cross-reference.
- A historical LEGACY_UNDECLARED mapping remains valid under the
  existing historical policy.
- A current NO declaration with a contradictory YES mapping remains
  invalid through the existing declaration/mapping consistency rule.

Post-cutoff coverage remains:

`github_timeline_and_graphql_user_content_edits`

Missing metadata, missing cross-reference timestamps, unsupported
sources, and edits at or after the cross-reference remain fail-closed.

## Second failure analysis

The restored temporal test reached its assertion and found:

- Expected substring: `PR #101`
- Actual production message: `PR=#101`

The production message format is unchanged. The test assertion is
corrected to match the actual message format.

No production error wording change is required.

## Revised regression coverage

The revised entry-test file contains five tests, all invoking
`validate.main([])`:

| Case | Expected result |
|---|---|
| Pre-cutoff current YES, LEGACY_UNDECLARED | Exit 0 |
| Pre-cutoff current NO, YES mapping | Nonzero |
| Exact cutoff, post-reference Issue edit | Nonzero |
| Post-cutoff, missing temporal reference | Nonzero |
| Post-cutoff, all edits before reference | Exit 0 |

The original five temporal test methods remain restored in
`TemporalDeclarationTests`.

The existing `IssueDeclarationStabilityTests` assertions are retained.

## Expected suite size

The operator-reported first patched run contained 180 tests.

The revised entry-test file contains five tests rather than the previous
four, adding one test without deleting any existing test.

Expected total:

181 tests.

This is an expected count, not an executed result.

## Verification status

The following are NOT_RECORDED for the route-B revision:

- Full unittest discovery result.
- Confirmation of 181 passing tests.
- Individual real-entry test results.
- Confirmation that all five restored temporal tests pass.
- Document-management gate.
- Manifest blob-pin gate.
- Manifest base-pointer gate.
- Repository-hygiene gate.
- Test-reachability gate.
- Work-item manifest-schema gate.
- PR-body preflight.
- Independent exact-head review.
- Owner acceptance.

No successful test run, CI pass, merge, or acceptance is claimed.
