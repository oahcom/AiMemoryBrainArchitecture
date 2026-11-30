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
      last_verification_note: "This is an authoring record. Session identity, prompt provenance, post-revision execution, CI, independent review and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Implementation-session input, output and provenance record for AID-2026-455."
    canonical_scope_id: "ai-development/aid-2026-455-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-455"
      - "Issue 1736"
      - "Issue 1735"
      - "Issue 1641"
      - "Session Evidence temporal coverage"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Implementation authoring session for AID-2026-455.

The work covers temporal declaration validation in the Session Evidence
gate, specifically Issues #1736 and #1735, while preserving the
historical Issue declaration exemption established by Issue #1641.

The session authors the route-B correction after the first patch exposed
a conflict with the existing historical declaration contract.

# Actual AI input

The task prompt is recorded in
`14-ai-development/work-items/AID-2026-455/prompt-v1.md`.

The correction request supplied these measured facts:

- The first patched suite ran 180 tests.
- It produced one error:
  `test_historical_issue_later_filled_yes_keeps_legacy_mapping`.
- It produced one failure:
  `test_new_pr_fails_closed_when_user_content_edit_is_after_cross_reference`.
- The historical exemption test was introduced by Issue #1641 and
  explicitly preserves LEGACY_UNDECLARED when a historical Issue is
  filled with YES after the PR was opened.
- The temporal failure was a stale message assertion expecting
  `PR #101` while production emits `PR=#101`.

The selected correction is route B. Issue #1641 remains authoritative
for the historical retroactive-declaration exemption.

# AI-visible output

The authored correction consists of:

- `scripts/governance/session_evidence/validate.py`
- `tests/session_evidence/test_temporal_declaration_entry.py`
- `tests/session_evidence/test_validate.py`

The validator explicitly identifies pre-cutoff coverage as
`pre_cutoff_current_body_only`.

The pre-cutoff path performs no historical timeline or GraphQL request.
It validates the explicit coverage source and preserves the #1641
historical mapping exemption.

The post-cutoff path continues to require complete temporal metadata
from `github_timeline_and_graphql_user_content_edits`.

The five real-entry test cases cover:

1. Pre-cutoff current YES with LEGACY_UNDECLARED, accepted under #1641.
2. Pre-cutoff current NO with a YES mapping, rejected.
3. Exact-cutoff PR with a post-reference Issue edit, rejected.
4. Post-cutoff PR with missing cross-reference metadata, rejected.
5. Post-cutoff PR with all edits before the cross-reference and a
   consistent declaration, accepted.

The restored temporal test's stale assertion is changed from `PR #101`
to `PR=#101`.

`tests/session_evidence/test_gate_stability.py` is intentionally
unchanged. Its historical declaration regression assertion remains
the executable expression of the #1641 contract.

No post-revision test execution, successful CI result, independent
review, merge, or Owner acceptance is asserted.

# Unavailable / not recorded

- Implementing AI session identifier: NOT_RECORDED.
- Original platform prompt provenance: NOT_VERIFIED.
- Independent reviewer identity: NOT_ASSIGNED.
- Post-revision full test result: NOT_RECORDED.
- Post-revision governance gate results: NOT_RECORDED.
- Independent exact-head review: NOT_RECORDED.
- Owner acceptance: NOT_RECORDED.
