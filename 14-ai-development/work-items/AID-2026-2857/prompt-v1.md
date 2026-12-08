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
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-2857/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Recorded execution prompt snapshot for AID-2026-2857 (Issue #1946); independent review and Owner acceptance remain unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-552 Prompt Snapshot (v1)

- Work item ID: `AID-2026-552`
- Tracking Issue: `#1946`
- Target base branch: `release/2026-12-09`
- Conversation reference: `conversation:6b161711-fc50-83ec-8ed3-7d4c2155b9cc`

## Objective

Implement Track A for Issue `#1946` (`AID-2026-552`):

1. Inspect Issue `#1946`, closed PR `#1928`, and the existing `scripts/ci/check_protection_fingerprint.py` baseline on `origin/release/2026-12-09`.
2. Reuse existing script abstractions under a narrow non-overlapping file boundary (`scripts/ci/check_branch_protection*.py` + unit tests, `14-ai-development/governance-register/protection-change-records/**`, `14-ai-development/work-items/AID-2026-552/**`) to deliver:
   - Fail-closed branch protection drift checker failing on any change (`changed > 0`, loosened or tightened) across REST and GraphQL paths, preserving exit code `2` on degraded/incomplete paths.
   - Append-only protection change records register, JSON schema, 4 retrospective unattributed records (`PCR-2026-001`..`PCR-2026-004` with `actor: null`, `changed_at: null`, `completeness: partial`), and validator enforcing schema, append-only immutability, AID manifest backing, and baseline-change coupling.
3. Verify positive and negative unit tests (`pytest -q`), documentation-link checks, and document-management checks, then open a PR targeting `release/2026-12-09` with `ready-for-release` label without executing `gh pr merge`.
