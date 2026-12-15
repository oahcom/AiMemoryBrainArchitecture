---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-1205/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #4041 / PR #4042 (AID-2027-1205)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4041 / PR #4042 (AID-2027-1205)."
    canonical_scope_id: "ai-development/aid-2027-1205-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-4041"
      - "pr-4042"
      - "aid-2027-1205"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1205 (Issue #4041 / PR #4042)

1. Fix `scripts/ci/check_work_item_uniqueness.py:206-209` (`changed_manifest_paths`) to compute `merge_base = git merge-base base head` (fail-closed if unresolvable) and diff `merge_base` vs `head` for manifest modification/deletion ownership checks, while preserving all tree-wide uniqueness checks against `base` and `origin/work-item-claims` unchanged. Add unit tests in `scripts/ci/test_work_item_uniqueness.py` covering both lagging-PR non-false-deletion and genuine unauthorized deletion/modification fail-closed rejection.
2. Fix `.github/workflows/pr-issue-lifecycle.yml:31-33` by wiring `GITHUB_TOKEN: "${{ secrets.GITHUB_TOKEN }}"` into `env:` on the `Validate PR-Issue linkage with trusted validator` step and asserting this invariant in `scripts/ci/test_pr_issue_lifecycle.py`.
3. Register `AID-2027-1205` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) with exact SHA-256 and Git blob pins for Issue `#4041` / PR `#4042` targeting `release/2026-12-12`.
