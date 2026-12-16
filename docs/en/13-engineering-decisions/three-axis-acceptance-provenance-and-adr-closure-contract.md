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
      last_verification_note: "Stage-2 folded companion contract arbitrated under #4242 (SSOT-1) for release/2026-12-15; awaiting owner ratification."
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
    canonical_scope: "Layer-12 freshness precondition, acceptance provenance envelope profile, and ADR closure ledger (folded into PG2-06)"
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
- Source revision: 5e46e29e72ad3cdb65820e7f38e32cb7cd436c6f

- Contract ID: GOV-ACC-001 (tracks Issue `#3428` / `PG4-06`)
- Status: **NORMATIVE — STAGE-2 FOLDED COMPANION TO `PG2-06` (`#4242` SSOT-1 ARBITRATED)**
- Owner: A — Principal Integration / Architecture Governance
- Upstream Authority (Stage-2 Folded via `#4242`): `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}` (`PG2-06`, sole Normative Layer-12 3-axis state machine with Axis 3 = Proof Depth), `00-governance/schemas/verification-evidence-envelope.schema.yaml` (canonical outer `in-toto v1 + SLSA v1.0 + DSSE-v1` envelope carrying `layer12_evidence.acceptance_envelope`), and `13-engineering-decisions/decision-register.md`.

## 1. Layer-12 Freshness Precondition and Anti-Laundering Guards (Folded into `PG2-06`)

`PG2-06` (`13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}`) is the **sole Normative Layer-12 three-axis state machine**:

- **Axis 1 (Design Maturity / Spec Readiness)**: `{TO_VALIDATE, DESIGN_FROZEN}`
- **Axis 2 (Execution & Evidence Integrity)**: `{NOT_RUN, BLOCKED, FAIL, PASS}`
- **Axis 3 (Proof Depth)**: `{UNVERIFIED, TESTED, DST_CHECKED, PROVEN}`

This companion contract does **not** define a separate 3rd axis or an independent 24-state truth table. Instead, **Evidence Freshness** (`{EVIDENCE_MISSING, EVIDENCE_STALE, EVIDENCE_FRESH_VERIFIED}`) is a mandatory **precondition** governing `Axis 2 == PASS` and `Axis 3` promotion, with a unique 1-to-1 mapping to `PG2-06` `AV-01..AV-06` and `scripts/ci/rt_verdict_v2.py` (`{FRESH, STALE}`):

| Freshness Precondition | `rt_verdict_v2` / `AV-01..AV-06` Mapping | Fail-Closed Effect on `PG2-06` Axes |
| --- | --- | --- |
| `EVIDENCE_FRESH_VERIFIED` | `FRESH` (`AV-01..AV-06 == true`, `spec_sha_fresh == true`, valid `acceptance_envelope`) | Satisfies freshness precondition for `Axis 2 == PASS` and `Axis 3` promotion |
| `EVIDENCE_STALE` | `STALE` (`AV-06 == false` or `spec_sha_fresh == false`) | Forces release gate `BLOCKED`/`BLOCK_RELEASE` and downgrades `Axis 3` to `UNVERIFIED` |
| `EVIDENCE_MISSING` | Uninvoked or missing/vacuous evidence (`AV-01`, `AV-02`, or `AV-03 == false`) | Forces `Axis 2 == BLOCKED` (`NOT_RUN` only when uninvoked) and `Axis 3 == UNVERIFIED` |

The **unique release-pass state** is `PG2-06` `(DESIGN_FROZEN, PASS, PROVEN)` accompanied by freshness precondition `EVIDENCE_FRESH_VERIFIED` (`AV-01..AV-06 == true`, `rt_verdict_v2 == FRESH`). All other states MUST fail closed for release promotion. Three anti-laundering invariants are strictly enforced:

1. **VP-1 (Unfrozen Release-Pass Ban)**: Pre-freeze `(TO_VALIDATE, PASS, TESTED|DST_CHECKED)` is permitted strictly as a non-promotable development test record in `PG2-06`; release promotion MUST fail closed (`BLOCKED`/`BLOCK_RELEASE`) and `Axis 3 == PROVEN` requires `Axis 1 == DESIGN_FROZEN`.
2. **VP-2 (Stale Evidence Ban)**: Any `PASS` claim with `EVIDENCE_STALE` (`AV-06 == false` / `rt_verdict_v2 == STALE`) MUST fail closed at the release gate (`BLOCKED`/`BLOCK_RELEASE`) and downgrade `Axis 3` to `UNVERIFIED`.
3. **VP-3 (Zero-Execution & Skip Ban)**: If `executed_case_count == 0` or any required test case is skipped (`AV-01 == false` or `AV-02 == false`), Axis 2 MUST fail closed to `BLOCKED` (`NOT_RUN` applies only when no execution has been invoked for the target SHA) with freshness `EVIDENCE_MISSING` and `Axis 3 == UNVERIFIED` (never `PASS`).

Four Layer-12 artifact boundaries are strictly separated: `DOC-TEST-001` (normative test catalog), `rt-evidence-ledger.md` (human-auditable evidence register), `scripts/ci/schemas/rt_verdict_v2.schema.json` (machine-readable three-axis verdict schema), and `scripts/ci/rt_verdict_v2.py` + `scripts/ci/rt_gates_provenance.py` (live pure-arch CI verdict & provenance verifiers replacing `#4131` De-Rust-removed `rt_contract.json`/`rt_gates.json`). No artifact MAY overwrite another artifact's authority domain.

## 2. `AcceptanceEvidenceEnvelope` Schema (`aimba.acceptance-envelope.v1`)

Every `Axis 2 == PASS` / `EVIDENCE_FRESH_VERIFIED` claim MUST populate `statement.predicate.layer12_evidence.acceptance_envelope` inside the canonical outer `in-toto Statement v1 + SLSA v1.0 + DSSE-v1` schema (`00-governance/schemas/verification-evidence-envelope.schema.yaml`, `additionalProperties: false`), carrying:

- `schema_version`: literal `"aimba.acceptance-envelope.v1"`
- `envelope_id`: globally unique identifier (`ENV-YYYYMMDD-<uuid8>`, pattern `^ENV-[0-9]{8}-[0-9a-f]{8}$`)
- `gate_id`: target gate or RT identifier
- `subject_commit_sha`: exact 40-hex commit SHA evaluated
- `evaluated_artifact_digests`: non-empty array of `{path, sha256}` digests
- `case_counts`: `{total, executed, passed, failed, skipped}` with `executed >= 1`, `failed == 0`, and `skipped == 0` required for `PASS`
- `hardware_workload_profile`: mandatory `I-22` benchmark/hardware provenance object (`{profile_id, hardware_spec, workload_spec}`)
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
| `GATE-GOV-ACC-01` | Enforces `PG2-06` 3-axis domain (`Design Maturity x Execution Integrity x Proof Depth`) and unique release pass `(DESIGN_FROZEN, PASS, PROVEN)` with `EVIDENCE_FRESH_VERIFIED` (`AV-01..AV-06 == true`, `rt_verdict_v2 == FRESH`). | Hard fail |
| `GATE-GOV-ACC-02` | Blocks VP-1 (forbids release promotion of `TO_VALIDATE + PASS` and forbids `PROVEN` under `TO_VALIDATE`) and VP-2 (`EVIDENCE_STALE` / `AV-06 == false` forces `BLOCKED`/`BLOCK_RELEASE` and Axis 3 `UNVERIFIED`). | Hard fail |
| `GATE-GOV-ACC-03` | Enforces VP-3 (`executed == 0` or any skipped required case forces Axis 2 `BLOCKED` per `AV-01`/`AV-02`, with `NOT_RUN` only when uninvoked, freshness `EVIDENCE_MISSING`, and Axis 3 `UNVERIFIED`). | Hard fail |
| `GATE-GOV-ACC-04` | Validates `layer12_evidence.acceptance_envelope` (`aimba.acceptance-envelope.v1`) in `00-governance/schemas/verification-evidence-envelope.schema.yaml`, including `I-22` `hardware_workload_profile`, 40-hex `subject_commit_sha`, non-empty `evaluated_artifact_digests`, and `case_counts`. | Hard fail |
| `GATE-GOV-ACC-05` | Enforces 6-value ADR `current_status`, `is_blocked`, and 4 closure fields on blocked/unaccepted items. | Hard fail |
| `GATE-GOV-ACC-06` | Maps unresolved Phase-1 blocking ADRs to Axis 2 `BLOCKED` and protects 4-artifact boundaries. | Hard fail |

Invariant boundary: top-level architectural invariants remain strictly frozen at `I-01..I-24`, prohibiting any unregistered 25th invariant ID.
