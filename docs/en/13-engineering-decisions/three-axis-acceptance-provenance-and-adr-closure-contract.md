---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: testing-acceptance
  role: normative-standard
  bilingual_counterpart:
    source: "13-engineering-decisions/three-axis-acceptance-provenance-and-adr-closure-contract.md"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Initial normative contract authored for release/2026-12-10; awaiting owner ratification."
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
    canonical_scope: "Layer-12 three-axis acceptance truth table, provenance envelope, and ADR closure ledger"
    canonical_scope_id: "testing-acceptance/three-axis-provenance-adr-closure"
    canonical_scope_keywords:
      - three-axis-acceptance
      - provenance-envelope
      - adr-closure
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

# Three-Axis Acceptance Provenance and ADR Closure Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [13-engineering-decisions/three-axis-acceptance-provenance-and-adr-closure-contract.md](../../../13-engineering-decisions/three-axis-acceptance-provenance-and-adr-closure-contract.md)
- Source revision: b54a10f50e60f2d3bbeb1bd9e06c6c6656b59083

- Contract ID: GOV-ACC-001 (tracks Issue `#3428` / `PG4-06`)
- Status: **NORMATIVE — ZERO-COLLISION STAGE-1 CONTRACT**
- Owner: A — Principal Integration / Architecture Governance
- Upstream Folding (Stage 2 Deferred): `00-governance/layer-12-testing-and-acceptance-governance.md`, `13-engineering-decisions/decision-register.md`

## 1. Layer-12 Three-Axis 24-State Acceptance Truth Table

Every Layer-12 acceptance gate verdict MUST be expressed as a triple across three orthogonal axes (`2 x 4 x 3 = 24` total states):

- **Axis 1 (Design Maturity)**: `{TO_VALIDATE, DESIGN_FROZEN}`
- **Axis 2 (Execution Verdict)**: `{NOT_RUN, BLOCKED, FAIL, PASS}`
- **Axis 3 (Evidence Freshness)**: `{EVIDENCE_MISSING, EVIDENCE_STALE, EVIDENCE_FRESH_VERIFIED}`

The **unique release-pass state** is `(DESIGN_FROZEN, PASS, EVIDENCE_FRESH_VERIFIED)`. All other 23 states MUST fail closed for release promotion. Three anti-laundering invariants are strictly enforced:

1. **VP-1 (Unfrozen Pass Ban)**: `(TO_VALIDATE, PASS, *)` is ILLEGAL and MUST be rejected at validation time.
2. **VP-2 (Stale Evidence Ban)**: `(*, PASS, EVIDENCE_STALE)` MUST downgrade the effective release status to `FAIL`.
3. **VP-3 (Zero-Execution Ban)**: If `executed_case_count == 0` or all test cases are skipped, Axis 2 MUST be `NOT_RUN` and Axis 3 MUST be `EVIDENCE_MISSING` (never `PASS`).

Four Layer-12 artifact boundaries are strictly separated: `DOC-TEST-001` (normative test catalog), `rt-evidence-ledger.md` (human-auditable evidence register), `rt_contract.json` (machine-readable test contract schema), and `rt_gates.json` (CI gate binding table). No artifact MAY overwrite another artifact's authority domain.

## 2. `AcceptanceEvidenceEnvelope` Schema (`aimba.acceptance-envelope.v1`)

Every `EVIDENCE_FRESH_VERIFIED` claim MUST bind to a signed or content-addressed `AcceptanceEvidenceEnvelope` carrying:

- `schema_version`: literal `"aimba.acceptance-envelope.v1"`
- `envelope_id`: globally unique identifier (`ENV-YYYYMMDD-<uuid8>`)
- `gate_id`: target gate or RT identifier
- `subject_commit_sha`: exact 40-hex commit SHA evaluated
- `evaluated_artifact_digests`: non-empty array of `{path, sha256}` digests
- `case_counts`: `{total, executed, passed, failed, skipped}` with `executed > 0` required for `PASS`
- `hardware_workload_profile`: mandatory `I-22` benchmark/hardware provenance descriptor
- `verifier_identity`: runner or reviewer identity
- `issued_at_utc`: RFC 3339 UTC timestamp

## 3. `decision-register.md` Closure Ledger and Phase-1 Hard Block

Every entry in `13-engineering-decisions/decision-register.md` MUST declare `current_status` from the closed six-value set `{NOT_CREATED, INDEX_ONLY, CANDIDATE, ACCEPTED, WITHDRAWN, SUPERSEDED}` plus boolean `is_blocked`.

Whenever `is_blocked == true` or `current_status` is in `{NOT_CREATED, INDEX_ONLY, CANDIDATE}` for a Phase-1 required decision, the record MUST include four mandatory closure fields:

1. `blocking_release_phase` (e.g., `Phase-1`)
2. `target_adr_path` (canonical target ADR path under `13-engineering-decisions/adr/`)
3. `unblock_precondition` (verifiable exit condition)
4. `escalation_owner` (named human owner)

Any unresolved Phase-1 blocking ADR MUST set Layer-12 Axis 2 to `BLOCKED`, preventing release-ready sign-off until `current_status == ACCEPTED` and `is_blocked == false`.

## 4. Machine-Verifiable Acceptance Gates (`GATE-GOV-ACC-01..06`)

| Gate ID | Verification Rule | Failure Disposition |
| --- | --- | --- |
| `GATE-GOV-ACC-01` | Enforces 3-axis 24-state domain and unique pass `(DESIGN_FROZEN, PASS, EVIDENCE_FRESH_VERIFIED)`. | Hard fail |
| `GATE-GOV-ACC-02` | Blocks VP-1 (`TO_VALIDATE + PASS`) and VP-2 (`EVIDENCE_STALE + PASS`). | Hard fail |
| `GATE-GOV-ACC-03` | Enforces VP-3 (`executed == 0` forces `NOT_RUN` + `EVIDENCE_MISSING`). | Hard fail |
| `GATE-GOV-ACC-04` | Validates `AcceptanceEvidenceEnvelope` v1 required fields including `I-22` `hardware_workload_profile`. | Hard fail |
| `GATE-GOV-ACC-05` | Enforces 6-value ADR `current_status`, `is_blocked`, and 4 closure fields on blocked/unaccepted items. | Hard fail |
| `GATE-GOV-ACC-06` | Maps unresolved Phase-1 blocking ADRs to Axis 2 `BLOCKED` and protects 4-artifact boundaries. | Hard fail |

Invariant boundary: top-level architectural invariants remain strictly frozen at `I-01..I-24`, prohibiting any unregistered 25th invariant ID.
