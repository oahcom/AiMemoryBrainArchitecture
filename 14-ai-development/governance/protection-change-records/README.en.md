# Branch Protection Change Records (Append-Only Ledger)

This directory implements the governance-record layer for Issue #1946 (Work Item `AID-2026-552`): an **append-only, machine-checkable, honestly attributed** ledger specification and historical baseline for GitHub branch-protection changes on `oahcom/AiMemoryBrainArchitecture`.

## 1. Design Intent and Scope Boundary

- **Why an append-only ledger is required**: On a personal GitHub account, `GET /orgs/oahcom/audit-log` returns `404`. Earlier live incidents—the `strict` drift (`true -> false -> true`) and required-context expansions (`16 -> 19 -> 22 -> 23`)—left no pre-change record and were only reconciled post-hoc via PRs `#1795`, `#1863`, and `#1916`.
- **Attribution honesty invariants**:
  - Every newly accepted branch-protection baseline update **must** declare `attribution_status: attributable`, with a non-empty `actor` and a valid `work_item_id` (`^AID-\d{4}-\d+$`).
  - Only historical drifts (`PCR-2026-001` through `PCR-2026-004`) may carry `attribution_status: unattributable`, **must** keep `actor: null` (never fabricating an actor), and must state the objective evidence in `evidence_refs` and `rationale`.
- **Boundary with `scripts/ci/**` enforcement wiring**:
  - To respect the `0 crates/**` and non-conflicting `scripts/ci/**` boundary, this slice delivers `schema.json`, the four historical drift records (`PCR-2026-001`..`PCR-2026-004`), the standalone fail-closed validator `scripts/governance/check_protection_change_records.py`, and its unit test suite `tests/test_check_protection_change_records.py`.
  - Wiring `scripts/ci/check_protection_fingerprint.py` to fail on any change (including tightening) across REST/GraphQL paths and require a matching ledger entry is explicitly scoped as the follow-up `scripts/ci/**` slice.

## 2. Directory Layout and Local Verification

- `schema.json`: JSON Schema (Draft 2020-12, `additionalProperties: false`) for append-only records.
- `records/PCR-YYYY-NNN.yaml`: Monotonically numbered append-only protection change records.
- Validator: `python3 scripts/governance/check_protection_change_records.py`
- Unit tests: `python3 -m unittest -v tests/test_check_protection_change_records.py`
