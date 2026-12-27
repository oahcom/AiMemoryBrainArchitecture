---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/convergence-pr-3983-4236-issue-1159.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/convergence-pr-3983-4236-issue-1159.md"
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
        - "14-ai-development/reports/convergence-pr-3983-4236-issue-1159.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "Non-retroactive Schema V2 combine convergence verification for PR #3983 (a2c6d5eb2afb84904d15e98ecb086b7f51d0754c) and PR #4236 (eb5c301d317a828acc25fff60de9a420553900aa) onto origin/main (d9a99084816d) under Issue #1159: removes 1 trailing HTML tracking comment from EN/ZH relationships-and-provenance mirrors so all 7 conflicting paths achieve exact (mode, blob_oid) parity while preserving PROPOSED / PENDING D/I RATIFICATION text verbatim."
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
    canonical_scope: "Combine replay convergence verification record for PR #3983 and PR #4236 (Issue #1159) onto origin/main."
    canonical_scope_id: "ai-development/convergence-pr-3983-4236-issue-1159"
    canonical_scope_keywords:
      - "convergence-verification"
      - "issue-1159"
      - "pr-3983"
      - "pr-4236"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Combine Replay Convergence Verification — PR #3983 & PR #4236 (Issue #1159)

- **Open Tracking Issue**: `#1159`
- **Combined Commits**:
  - PR `#3983` (`a2c6d5eb2afb84904d15e98ecb086b7f51d0754c`)
  - PR `#4236` (`eb5c301d317a828acc25fff60de9a420553900aa`)
- **Target Main Baseline**: `origin/main` (`d9a99084816dc53ff06c0d9b1d2b1522b67d84f8`)
- **Target Release Branch**: `release/2026-12-27` (`7fc6a684e0cf`)

## Verification Summary

- **Content & Parity Verification**: 5 of 7 conflicting paths (`core-entities.md` and mirrors, `domain-model-overview.md` EN/ZH mirrors) already match `origin/main` byte-for-byte. On `docs/en/02-domain-model/relationships-and-provenance.md` and `docs/zh-CN/02-domain-model/relationships-and-provenance.md`, this PR removes only the single trailing HTML comment (`<!-- Aimba-Supersedes-Reconciliation: #3971 (57752862f0ec8f6a526a3575615e8c2d487c012e) -->`) while preserving the entire `PROPOSED / PENDING D/I RATIFICATION` Owner D/I boundary text verbatim, achieving exact `(mode, blob_oid)` parity with `origin/main`.
- **Replay & Merge-Back Status**: Stage 0B-2 parity-aligned merge returned `err=None` and Stage 0B-6b verified 0 unexempt incremental merge-back conflicts (`raw_new` files are strictly new files with `mb_entry is None`). Scope is `3` mirrored reports plus `2` 1-line comment alignments (`0` `crates/**` changes).
