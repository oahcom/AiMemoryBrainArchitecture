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
      verification_status: Verified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror verified against Issue #1946 historical drift inventory and standalone fail-closed validator."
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

## 1. Design Intent and Scope Boundary

- **Why an append-only ledger is required**: On a personal GitHub account, `GET /orgs/oahcom/audit-log` returns `404`. Earlier live incidents—the `strict` drift (`true -> false -> true`) and required-context expansions (`16 -> 19 -> 22 -> 23`)—left no pre-change record and were only reconciled post-hoc via PRs `#1795`, `#1863`, and `#1916`.
- **Attribution honesty invariants**:
  - Every newly accepted branch-protection baseline update **must** declare `attribution_status: attributable`, with a non-empty `actor` and a valid `work_item_id` (`^AID-\d{4}-\d+$`).
  - Only historical drifts (`PCR-2026-001` through `PCR-2026-004`) may carry `attribution_status: unattributable`, **must** keep `actor: null` (never fabricating an actor), and must state the objective evidence in `evidence_refs` and `rationale`.
- **Boundary with `scripts/ci/**` enforcement wiring**:
  - To respect the `0 crates/**` and `0 scripts/ci/**` conflict-free boundary while complying with the `Repository hygiene` new-file allowlist, this slice stores append-only records as Markdown files with strict YAML frontmatter (`records/PCR-YYYY-NNN.md`), embeds the canonical JSON Schema (`PCR_RECORD_SCHEMA`) in `scripts/governance/check_protection_change_records.py`, and wires `.github/workflows/protection-change-records.yml` plus 10 unit tests in `tests/test_check_protection_change_records.py`.
  - Wiring `scripts/ci/check_protection_fingerprint.py` to fail on any change (including tightening) across REST/GraphQL paths and require a matching ledger entry is explicitly scoped as the follow-up `scripts/ci/**` slice.

## 2. Directory Layout and Local Verification

- `records/PCR-YYYY-NNN.md`: Monotonically numbered append-only protection change records (structured YAML frontmatter with strict duplicate-key rejection).
- `scripts/governance/check_protection_change_records.py`: Fail-closed validator carrying `PCR_RECORD_SCHEMA`.
- Validator: `python3 scripts/governance/check_protection_change_records.py`
- Unit tests: `python3 -m unittest -v tests/test_check_protection_change_records.py`
