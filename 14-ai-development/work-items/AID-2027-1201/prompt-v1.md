---
document_metadata:
  domain: ai-development
  role: work-record
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-1201/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #4032 / PR #4021 (AID-2027-1201)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4032 / PR #4021 (AID-2027-1201)."
    canonical_scope_id: "ai-development/aid-2027-1201-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-4032"
      - "pr-4021"
      - "aid-2027-1201"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1201 (Issue #4032 / PR #4021)

1. Tighten `scripts/ci/check_issue_closure_audit.py` so closed Issues require merge evidence landed in `main` ancestry and validate `pr_snippet` `url`/`html_url` repository ownership in `_is_other_repo_source`.
2. Switch `global_contract_path` in `scripts/ci/config/release-owners.json` to `14-ai-development/prompts/global/chatgpt-session-contract-v2.zh-CN.md` and sync unit tests (`scripts/ci/test_check_issue_closure_audit.py`, `scripts/ci/test_release_approval.py`).
3. Register `AID-2027-1201` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) and bind `refs/heads/aid-claims/AID-2027-1201` to PR #4021 so `Session Evidence` and work-item uniqueness gates pass cleanly.
