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

# Branch Protection Change Records (Append-Only Ledger)

This directory implements the governance-record layer for Issue #1946 (Work Item `AID-2026-552`): an **append-only, machine-checkable, honestly attributed** ledger specification and historical baseline for GitHub branch-protection changes on `oahcom/AiMemoryBrainArchitecture`.

> **Implementation Status Note**: The companion enforcement and test components referenced below—`scripts/governance/check_protection_change_records.py`, `.github/workflows/protection-change-records.yml`, and `tests/test_check_protection_change_records.py`—are planned sibling deliverables not yet landed in `main`. Until those components are merged and enabled, this directory serves solely as the append-only ledger specification and historical baseline.

## 1. Design Intent and Scope Boundary

- **Why an append-only ledger is required**: On a personal GitHub account, `GET /orgs/oahcom/audit-log` returns `404`. Earlier live incidents—the `strict` drift (`true -> false -> true`) and required-context expansions (`16 -> 19 -> 22 -> 23`)—left no pre-change record and were only reconciled post-hoc via PRs `#1795`, `#1863`, and `#1916`.
- **Attribution honesty invariants**:
  - Every newly accepted branch-protection baseline update **must** declare `attribution_status: attributable`, with a non-empty `actor` and a valid `work_item_id` (`^AID-\d{4}-\d+$`).
  - Only historical drifts (`PCR-2026-001` through `PCR-2026-004`) may carry `attribution_status: unattributable`, **must** keep `actor: null` (never fabricating an actor), and must state the objective evidence in `evidence_refs` and `rationale`.
- **Boundary with `scripts/ci/**` enforcement wiring**:
  - To respect the `0 crates/**` and `0 scripts/ci/**` conflict-free boundary while complying with the `Repository hygiene` new-file allowlist, this slice stores append-only records in `records/README.md` and `records/README.en.md` inside fenced ```` ```yaml pcr-ledger ```` code blocks (`pcr_records`); the planned standalone validator `scripts/governance/check_protection_change_records.py` (embedding `PCR_RECORD_SCHEMA`), `.github/workflows/protection-change-records.yml`, and 10 unit tests in `tests/test_check_protection_change_records.py` are not yet landed in `main`.
  - Wiring `scripts/ci/check_protection_fingerprint.py` to fail on any change (including tightening) across REST/GraphQL paths and require a matching ledger entry is explicitly scoped as the follow-up `scripts/ci/**` slice.

## 2. Directory Layout and Local Verification

- `records/README.md` and `records/README.en.md`: Monotonically numbered append-only protection change records ledger (structured `pcr_records` list inside fenced ```` ```yaml pcr-ledger ```` code blocks with strict duplicate-key rejection).
- `scripts/governance/check_protection_change_records.py` (not yet landed in `main`): Planned fail-closed validator carrying `PCR_RECORD_SCHEMA`.
- Planned validator (available after the companion slice lands in `main`): `python3 scripts/governance/check_protection_change_records.py`
- Planned unit tests (available after the companion slice lands in `main`): `python3 -m unittest -v tests/test_check_protection_change_records.py`
