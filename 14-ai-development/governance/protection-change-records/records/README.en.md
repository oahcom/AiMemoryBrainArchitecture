---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "Issue #1946 (AID-2026-552)"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Companion validator/workflow/test deliverables (scripts/governance/check_protection_change_records.py, .github/workflows/protection-change-records.yml, tests/test_check_protection_change_records.py) are not yet landed in main."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Branch Protection Change Records Ledger (PCR-2026-001 through PCR-2026-004)

This file stores the append-only ```` ```yaml pcr-ledger ```` fenced code block (`pcr_records`) for historical and future branch-protection changes on `oahcom/AiMemoryBrainArchitecture`; the planned `scripts/governance/check_protection_change_records.py` will perform fail-closed validation and bilingual parity checks once landed in `main`.

> **Implementation Status Note**: The companion validator, workflow, and tests referenced here (`scripts/governance/check_protection_change_records.py`, `.github/workflows/protection-change-records.yml`, and `tests/test_check_protection_change_records.py`) are not yet landed in `main`.

```yaml pcr-ledger
pcr_records:
  - record_id: PCR-2026-001
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-28T00:00:00Z..2026-11-30T23:59:59Z"
    change_type: strict_status_checks_drift
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: null
    before_state:
      strict: true
    after_state:
      strict: true
      observed_sequence:
        - true
        - false
        - true
    evidence_refs:
      - "Issue #1946: strict drifted true -> false -> true between 2026-11-28 and 2026-11-30"
      - "GET /orgs/oahcom/audit-log returns HTTP 404 on personal account"
    rationale: "Historical live drift recorded honestly as unattributable because GitHub personal accounts do not expose org audit logs."
  - record_id: PCR-2026-002
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-30T00:00:00Z..2026-12-01T00:00:00Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1795"
    before_state:
      required_context_count: 16
    after_state:
      required_context_count: 19
    evidence_refs:
      - "Issue #1946: required contexts grew 16 -> 19 without a pre-change protection record"
      - "PR #1795: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1795; original protection mutation actor is unattributable."
  - record_id: PCR-2026-003
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-11-30T00:00:00Z..2026-12-01T08:00:00Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1863"
    before_state:
      required_context_count: 19
    after_state:
      required_context_count: 22
    evidence_refs:
      - "Issue #1946: required contexts grew 19 -> 22 without a pre-change protection record"
      - "PR #1863: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1863; original protection mutation actor is unattributable."
  - record_id: PCR-2026-004
    schema_version: 1
    repository: oahcom/AiMemoryBrainArchitecture
    branch: main
    observed_window_utc: "2026-12-01T00:00:00Z..2026-12-01T08:23:46Z"
    change_type: required_contexts_expansion
    attribution_status: unattributable
    actor: null
    work_item_id: null
    reconciliation_pr: "#1916"
    before_state:
      required_context_count: 22
    after_state:
      required_context_count: 23
      added_contexts_group:
        - "Required context drift"
        - "Claim authority drift"
        - "Merge group coverage"
        - "Merge group payload dependencies"
    evidence_refs:
      - "Issue #1946: required contexts grew 22 -> 23; Repository hygiene (hard gate) failed until baseline re-sync"
      - "PR #1916: post-hoc fingerprint baseline reconciliation"
    rationale: "Historical required-context expansion reconciled after the fact by PR #1916; original protection mutation actor is unattributable."
```
