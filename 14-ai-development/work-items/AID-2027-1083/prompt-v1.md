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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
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
    canonical_scope: "Executed task prompt for AMBA P0 Issue #3327 (PG1-05 V3 freeze SSOT and Metadata Schema v4)."
    canonical_scope_id: "ai-development/issue-3327-pg1-05-prompt-v1"
    canonical_scope_keywords:
      - "issue-3327"
      - "pg1-05"
      - "prompt-snapshot"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Executed Prompt Snapshot — Issue #3327 (`[PG1-05]`)

Deliver AMBA P0 Issue `#3327` (`[PG1-05]` V3 architecture freeze SSOT index and Metadata Schema v4) on branch `feat/issue-3327-pg1-05-gov-ssot-schema-v4` targeting `release/2026-12-12`:
1. Establish machine-readable `13-engineering-decisions/v3-freeze-ssot-index.yaml` and `scripts/check_v3_freeze_ssot.py` verifying zero three-way drift across the index, `architecture-freeze-v3-contract*.md`, `decision-register*.md`, and `.ai/BASELINE_PROMPT.md`.
2. Upgrade document metadata schema and validators to Schema v4 (`pairing_mode` for side-by-side/mirror/embedded/exempt bilingual documents) and forward DM-07/DM-11/DM-12/DM-13 fail-closed diagnostics in `scripts/gov_doc_fail_closed.py`.
3. Do not modify `#3954` files (`04-memory-compiler/phase-1-event-store-contract*.md`, `scripts/dm14_metadata_repair.py`) and keep `0 crates/**`.
4. Claim a unique `AID-2027-XXX` work item, run full local governance and unit test gates, push via SSH, open PR targeting `release/2026-12-12` with `Fixes #3327`, and clean up the worktree.
