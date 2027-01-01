---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3934-3971-issue-1868.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3934-3971-issue-1868.md"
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
        - "14-ai-development/reports/convergence-pr-3934-3971-issue-1868.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2027-01-01"
      last_verification_note: "Non-retroactive Schema V2 combine convergence verification for PR #3934 (6981b9e68e08f44008cd4b823d2a2f4e0d14cde4) + PR #3971 (57752862f0ec8f6a526a3575615e8c2d487c012e) onto origin/main (b26d597cbf5f): verified 100% parity on all 24 shared spec/doc paths and _compute_combined_final_tree with 0 unresolved conflicts and 0 production/CI edits."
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
    canonical_scope: "Combine replay convergence verification record for PR #3934 and PR #3971 (unit:issue:1868) onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3934-3971-issue-1868"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3934"
      - "pr-3971"
      - "issue-1868"
      - "release-2027-01-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Convergence Verification Record: PR #3934 and PR #3971 (Issue #1868)

- **Combined Historical Commits (2 + 1 carrier = 3 <= 6)**:
  - `#3934` (`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`) — `fix(owner-i): tighten TIER_3_OS_KEYCHAIN_ONLY offline lease ceiling to 0 ms fail-closed (#3934)`
  - `#3971` (`57752862f0ec8f6a526a3575615e8c2d487c012e`) — `fix(stage1-gates): remediate Owner B, D, E, H P1 findings on release/2026-12-11 (#3971)`
- **Linked Issue**: `#1868` (`unit:issue:1868` parity batch)
- **Verification Baseline**: `origin/main` @ `b26d597cbf5f`, `origin/release/2027-01-01` @ `453e4daa937d`
- **Zero-Drift Parity Simulation**: All 24 shared spec/doc paths touched across `#3934` and `#3971` have exact `(mode, blob_oid)` parity between `origin/main` and `origin/release/2027-01-01`; the remaining 6 paths are `14-ai-development/work-items/AID-2027-964` and `14-ai-development/work-items/AID-2027-1071` records absent on `origin/main` that add cleanly without conflict. `_compute_combined_final_tree` succeeds cleanly onto `origin/main` (`err=None`, `0` replay conflicts).
- **Scope**: Pure verification documentation only (`0` business/CI/production file edits, `0` `crates/**` changes).
