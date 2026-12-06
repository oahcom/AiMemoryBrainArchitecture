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
    modification_status: Unchanged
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

# AID-2027-057 Session Evidence — PR #2848 Applied Evidence Contract

## Session role / use case

Register the documentation-only Applied Evidence contract review correction for PR #2848 and its traceability to Issue #1871. The exact logical-region span failure code is `INVALID_REGION_SPAN`; its definition is present in the canonical contract and both language mirrors. This work item does not claim runtime implementation.

conversation:6b150e60-0700-83e8-8f95-9b71abed31f8
implementing_ai_session: 6b150e60-0700-83e8-8f95-9b71abed31f8

## Actual AI input

The Owner explicitly assigned AID-2027-057 and authorized creation of its three work-item files and one INDEX row on the PR branch, plus execution of the repository's `scripts/ci/claim_work_item.py` to create the dedicated immutable claim ref and project it to `refs/heads/work-item-claims`. The Owner required PR #2848 binding, Issue #1871 traceability, the exact conversation identifier above, and real Session Evidence validation. The complete prompt, including the P0 tool reminder, is captured in `prompt-v1.md`; its SHA-256 and byte count are pinned in `manifest.yaml`.

## AI-visible output

The assistant inspected `ALL_TOOLS`, used GitHub MCP to read PR #2848 and verify its branch, used RMC on `vm-43-ubuntu` to inspect the repository and the actual claim/session validators, and used SMC to query session availability. SMC returned `SESSION_OWNERSHIP_UNKNOWN` for the supplied conversation UUID; the repository's `check_session_identity.py` accepts UUID v4/v8 syntax and does not query SMC. This distinction is retained rather than claiming SMC ownership.

The three normative contract mirrors already contain the independent `INVALID_REGION_SPAN` trigger definition and precedence. This evidence file records the supplied conversation ID and is referenced by the manifest's `session_evidence` entry.
