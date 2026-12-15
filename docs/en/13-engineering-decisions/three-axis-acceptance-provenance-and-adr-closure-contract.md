---
document_metadata:
  steward: "Architecture Governance"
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
- Source revision: 9e62cf67908591fcba2094603ab1c8d60a53683f

- Contract ID: GOV-ACC-001 (tracks Issue `#3428` / `PG4-06`)
- Status: **NORMATIVE — STAGE-2 FOLDED COMPANION TO `PG2-06` (`#4242` SSOT-1 ARBITRATED)**
- Owner: A — Principal Integration / Architecture Governance
- Upstream Authority (Stage-2 Folded via `#4242`): `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}` (`PG2-06`, sole Normative 3-axis state machine with Axis 3 = Proof Depth), `00-governance/schemas/verification-evidence-envelope.schema.yaml` (canonical outer `in-toto v1 + SLSA v1.0 + DSSE-v1` envelope), and `13-engineering-decisions/decision-register.md`.

## 1. Layer-12 Three-Axis 24-State Acceptance Truth Table

Every Layer-12 acceptance gate verdict MUST be expressed as a triple across three orthogonal axes (`2 x 4 x 3 = 24` total states):

- **Axis 1 (Design Maturity)**: `{TO_VALIDATE, DESIGN_FROZEN}`
- **Axis 2 (Execution Verdict)**: `{NOT_RUN, BLOCKED, FAIL, PASS}`
- **Freshness Precondition (folded into `PG2-06` `AV-03`/`AV-06` & `rt_verdict_v2` `FRESH`/`STALE`; `PG2-06` Axis 3 remains Proof Depth `{UNVERIFIED, TESTED, DST_CHECKED, PROVEN}`)**: `{EVIDENCE_MISSING, EVIDENCE_STALE, EVIDENCE_FRESH_VERIFIED}`

The **unique release-pass state** is `(DESIGN_FROZEN, PASS, EVIDENCE_FRESH_VERIFIED)`. All other 23 states MUST fail closed for release promotion. Three anti-laundering invariants are strictly enforced:

1. **VP-1 (Unfrozen Release-Pass Ban)**: `(TO_VALIDATE, PASS, *)` is strictly non-promotable (allowed only as a pre-freeze dev test record in `PG2-06`; MUST fail closed as `BLOCKED`/`BLOCK_RELEASE` at release-promotion validation time).
2. **VP-2 (Stale Evidence Ban)**: `(*, PASS, EVIDENCE_STALE)` MUST fail closed at release gate (`BLOCKED`/`BLOCK_RELEASE` per `PG2-06` `AV-06` & `rt_verdict_v2`, downgrading prior Axis 3 verdict to `UNVERIFIED`).
3. **VP-3 (Zero-Execution Ban)**: If `executed_case_count == 0` or any required test case is skipped, Axis 2 MUST fail closed (`BLOCKED` per `AV-01`/`AV-02`, or `NOT_RUN` only when uninvoked) with freshness `EVIDENCE_MISSING` (never `PASS`).

Four Layer-12 artifact boundaries are strictly separated: `DOC-TEST-001` (normative test catalog), `rt-evidence-ledger.md` (human-auditable evidence register), `scripts/ci/schemas/rt_verdict_v2.schema.json` (machine-readable three-axis verdict schema), and `scripts/ci/rt_verdict_v2.py` + `scripts/ci/rt_gates_provenance.py` (live pure-arch CI verdict & provenance verifiers replacing `#4131` De-Rust-removed `rt_contract.json`/`rt_gates.json`). No artifact MAY overwrite another artifact's authority domain.

## 2. `AcceptanceEvidenceEnvelope` Schema (`aimba.acceptance-envelope.v1`)

Every `EVIDENCE_FRESH_VERIFIED` claim MUST embed the `aimba.acceptance-envelope.v1` predicate payload profile inside the canonical outer `in-toto Statement v1 + SLSA v1.0 + DSSE-v1` envelope (`00-governance/schemas/verification-evidence-envelope.schema.yaml`), carrying:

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
