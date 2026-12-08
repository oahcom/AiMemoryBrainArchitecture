---
document_metadata:
  domain: ai-development
  role: index
  steward: USER-PRINCIPAL-DELEGATED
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
        - "14-ai-development/work-items/AID-2026-2857/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Register index and retrospective unattributed records authored under AID-2026-2857; independent review and Owner acceptance are not asserted."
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Branch Protection Change Records Register

**Chinese primary**: [`README.md`](README.md)
**Work item**: `AID-2026-2857` (tracking Issue `#1946`)

## Purpose and Background

Four historical branch-protection drifts occurred without any contemporaneous write record: `strict` drifted `true -> false -> true` between 2026-11-28 and 2026-11-30, and required status contexts grew `16 -> 19 -> 22 -> 23`. Because `GET /orgs/oahcom/audit-log` returns 404 on this personal account, the actor is structurally unknowable.

This directory maintains an append-only register of branch-protection change records, paired with `scripts/ci/check_branch_protection_drift.py` and `scripts/ci/check_branch_protection_change_records.py`, to enforce:

1. **Fail-closed on any drift**: both loosened and unrecorded tightened differences fail with exit code `1` on both REST and GraphQL full paths; degraded or insufficient-credential paths preserve exit code `2`.
2. **Append-only immutability**: `PCR-*.yaml` records present on `--base-ref` must not be modified or deleted.
3. **Honest attribution**: historical unattributable incidents must declare `change_type: retrospective_unattributed`, `attribution: unattributable`, `actor: null`, and `changed_at: null`, without fabricating actors or timestamps; `completeness: partial` records must not carry a full `fingerprint`.
4. **Baseline-update coupling**: editing `scripts/ci/baselines/protection-fingerprint.json` must be accompanied by a new `attributable` + `complete` record backed by an existing `AID-*` manifest matching the updated baseline.

## Record Format and Checkers

- Schema specification: [`schema.json`](schema.json)
- Records directory: `records/PCR-YYYY-NNN.yaml`
- Drift checker: `scripts/ci/check_branch_protection_drift.py`
- Register checker: `scripts/ci/check_branch_protection_change_records.py`

## Retrospective Unattributed Records

| Record ID | Change Type | Attribution | Completeness | Reconciliation PR | Summary |
|---|---|---|---|---|---|
| [`PCR-2026-001`](records/PCR-2026-001.yaml) | `retrospective_unattributed` | `unattributable` | `partial` | None | `strict` drifted `true -> false -> true` between 2026-11-28 and 2026-11-30 |
| [`PCR-2026-002`](records/PCR-2026-002.yaml) | `retrospective_unattributed` | `unattributable` | `partial` | `#1795` | Required contexts grew from 16 to 19 without a contemporaneous write record |
| [`PCR-2026-003`](records/PCR-2026-003.yaml) | `retrospective_unattributed` | `unattributable` | `partial` | `#1863` | Required contexts grew from 19 to 22 without a contemporaneous write record |
| [`PCR-2026-004`](records/PCR-2026-004.yaml) | `retrospective_unattributed` | `unattributable` | `partial` | `#1916` | Required contexts grew from 22 to 23 without a contemporaneous write record |
