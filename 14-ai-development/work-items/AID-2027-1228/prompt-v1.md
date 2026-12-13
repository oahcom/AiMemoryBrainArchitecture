---
document_metadata:
  domain: ai-development
  role: work-record
  steward: USER-PRINCIPAL-DELEGATED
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
        - "14-ai-development/work-items/AID-2027-1228/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #4057 (AID-2027-1228)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4057 (AID-2027-1228)."
    canonical_scope_id: "ai-development/aid-2027-1228-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "bind-claim"
      - "release-branch"
      - "issue-4057"
      - "aid-2027-1228"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2027-1228 (Issue #4057)

## Executed Instruction

Fix `scripts/ci/bind_claim_to_pull_request.py` so that when a pull request targets a non-default `release/*` branch (such as `release/2026-12-12`), it falls back to the repository's canonical PR body issue reference parser `scripts/ci/pr_issue_lifecycle.py:parse_issue_references` when GitHub GraphQL `closingIssuesReferences` omits body references, while preserving strict fail-closed invariants (rejecting forged references in code blocks/HTML comments, cross-repository refs, PR numbers masquerading as issues, and keeping `main` / non-`release/*` behavior unchanged). Add comprehensive unit tests in `scripts/ci/test_bind_claim_to_pull_request.py`, claim and register Work Item `AID-2027-1228` bound to PR #4058 and Issue #4057, and verify all local governance and unit test gates pass with zero edits to `crates/**`.
