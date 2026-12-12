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
        - "14-ai-development/work-items/AID-2027-1221/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #3931 / PR #4052 (AID-2027-1221)."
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
    canonical_scope: "Executed prompt snapshot for Issue #3931 / PR #4052 (AID-2027-1221)."
    canonical_scope_id: "ai-development/aid-2027-1221-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-3931"
      - "pr-4052"
      - "aid-2027-1221"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2027-1221 (Issue #3931 / PR #4052)

## Executed Instruction

Remediate Issue #3931 / PR #4052 (`fix/manifest-base-pointers-release-promotion`): preserve the 23 verified historical squashed release base_commit_sha tuples in `scripts/ci/check_manifest_base_pointers.py`, add fail-closed `release/YYYY-MM-DD` declared-branch ancestor fallback, fetch `refs/heads/release/*` in `.github/workflows/repository-hygiene.yml`, cover with unit tests in `scripts/ci/test_check_manifest_base_pointers.py`, and register work item `AID-2027-1221` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) to satisfy Session Evidence.
