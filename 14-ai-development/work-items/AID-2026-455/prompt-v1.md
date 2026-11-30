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
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The executed platform prompt snapshot and its provenance have not been independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Task input snapshot for temporal declaration coverage and real gate entry tests."
    canonical_scope_id: "ai-development/aid-2026-455-prompt"
    canonical_scope_keywords:
      - "AID-2026-455"
      - "Issue 1736"
      - "Issue 1735"
      - "Issue 1641"
      - "temporal declaration"
      - "pre-cutoff coverage"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Task snapshot — AID-2026-455

## Snapshot identity and provenance

This file is the execution-agent-delivered snapshot of `p1736.md`,
the task prompt supplied for Issues #1736 and #1735.

Snapshot provenance: NOT_VERIFIED.

The original platform prompt, delivery metadata, and implementing AI
session identity have not been independently verified. This document
records the task requirements and the subsequent route-B correction
request. It does not assert that the snapshot is a cryptographically
authenticated copy of the original platform message.

## Repository and baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `444c9c5df47738165711f1243301436998828c85`
- Runtime: Windows, Python 3.12, standard library only
- Test command: `python -m unittest discover -s tests/session_evidence -p "test_*.py"`
- Reported original baseline: 171 tests, OK
- Reported first patched run: 180 tests, one error and one failure
- Tracking Issues: #1736 and #1735

## Original task objective

Define the temporal validation coverage for Session Evidence pull
requests and exercise temporal declaration checks through the real
production gate entry point.

The original task identified that five temporal test methods in
`test_validate.py` were nested under `read_production_effective_time`
and were not collected by unittest.

The requested implementation had to cover pre-cutoff, exact-boundary,
and post-cutoff behavior using `validate.main([])` with patched GitHub
readers, without pytest or third-party dependencies.

## Existing historical contract discovered during correction

Issue #1641 established the historical Issue retroactive-declaration
exemption. Its regression test
`test_historical_issue_later_filled_yes_keeps_legacy_mapping` creates
a historical Issue whose current body contains YES and verifies that
a pre-cutoff PR can retain `LEGACY_UNDECLARED`.

The first implementation attempt rejected this state. The delegated
operator reported that the 180-test run then had one failure and one
error. The failure was the restored temporal test's stale assertion
expecting `PR #101`, while the production message contains `PR=#101`.

## Selected policy: route B

Preserve the #1641 contract.

Pre-cutoff PRs:

- Do not fetch historical Issue timeline or GraphQL body-edit history.
- Explicitly identify their coverage source as
  `pre_cutoff_current_body_only`.
- Validate the explicit source in `check_03_issue_policy_declarations`.
- Preserve `LEGACY_UNDECLARED` for historical Issues even when their
  current body contains a later-added YES or NO declaration.
- Do not claim that current Issue content proves the declaration at
  the PR's first cross-reference.

Post-cutoff PRs:

- Require complete temporal metadata.
- Require a verified cross-reference timestamp.
- Require the source
  `github_timeline_and_graphql_user_content_edits`.
- Reject an Issue body edit at or after the first cross-reference.
- Treat the exact effective-time boundary as post-cutoff.

## Required implementation

1. Give pre-cutoff `IssueRecord` instances an explicit coverage source.
2. Initialize that source explicitly in `_load_context`.
3. Validate the source in the pre-cutoff branch of
   `check_03_issue_policy_declarations`.
4. Preserve the historical `LEGACY_UNDECLARED` behavior established
   by Issue #1641.
5. Restore collection of the five previously nested temporal tests.
6. Correct the stale production-message assertion to `PR=#101`.
7. Add five real-entry temporal tests in
   `test_temporal_declaration_entry.py`.
8. Keep `support.py` and its default `EFFECTIVE_AT` unchanged.
9. Do not modify `test_gate_stability.py` assertions.
10. Do not add dependencies or use pytest.

## Required real-entry cases

- Pre-cutoff PR, current Issue YES, mapping LEGACY_UNDECLARED:
  exit 0, preserving #1641.
- Pre-cutoff PR, current Issue NO, mapping YES:
  nonzero, preserving declaration/mapping consistency.
- Exact-boundary PR with an Issue edit after cross-reference:
  nonzero, with `cannot be established`.
- Post-cutoff PR with missing temporal reference metadata:
  nonzero.
- Post-cutoff PR with all edits preceding the reference and a
  consistent declaration:
  exit 0.

## Verification requirements

Run:

`python -m unittest discover -s tests/session_evidence -p "test_*.py"`

The previous patched run contained 180 tests. This revision adds one
additional real-entry test, so the expected count is 181, assuming
all five restored temporal methods remain collected.

Run all required repository governance gates after the suite passes.

No post-revision test result, CI pass, independent review, merge, or
Owner acceptance is asserted by this snapshot.

## Provenance

The snapshot was supplied by the execution agent as the `p1736.md`
task record. Original prompt provenance remains NOT_VERIFIED.
