---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "PG2-06 (#3369) convergence over #3112: elevated normative_status to Normative to eliminate DOC-TEST-001 authority inversion, converged 3 orthogonal axes (Axis 3 -> UNVERIFIED/TESTED/DST_CHECKED/PROVEN), bound AV-01..AV-06 anti-vacuous redlines to verification-evidence-envelope.schema.yaml and formal/DST contract; awaiting Owner A and Owners B-I ratification."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Layer-12 testing and acceptance entry, three-axis verdict state machine, and 01-10 routing index"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Layer-12 Candidate Architecture Contract: Testing & Acceptance Governance Entry, Three-Axis Verdict State Machine, and 01–10 Routing Index

- **Issue / Status**: `#3369` (`PG2-06`, extending `#3112` / parent `#2620`, `0 crates/**`) | `Draft` / `Non-Canonical` / `Normative` (resolves prior `Informative` vs `DOC-TEST-001` `Normative` authority inversion; claims no test as `PASS` or `PROVEN`)
- **Single Source of Truth**: Live `RT-01..RT-20` coverage verdicts, audit baseline SHA, and gate adjudication reside exclusively in [`rt-evidence-ledger.en.md`](rt-evidence-ledger.en.md), [`scripts/ci/rt_verdict_v2.py`](../scripts/ci/rt_verdict_v2.py), [`scripts/ci/schemas/rt_verdict_v2.schema.json`](../scripts/ci/schemas/rt_verdict_v2.schema.json), and [`scripts/ci/rt_gates_provenance.py`](../scripts/ci/rt_gates_provenance.py) (replacing `scripts/ci/rt_gates.json`, `scripts/ci/rt_contract.json`, and `scripts/ci/check_rt_gates.py` retired in `#4131` De-Rust); this document omits per-RT status copies and gate commands to prevent dual-source drift.
- **Evidence Schema & Formal/DST Contract**: [`verification-evidence-envelope.schema.yaml`](../00-governance/schemas/verification-evidence-envelope.schema.yaml) | [`core-invariants-formal-verification-and-dst-contract.md`](core-invariants-formal-verification-and-dst-contract.md)
- **Coordinator / Chinese Counterpart**: Owner A (cross-module integration); final adjudication remains with domain Owners B–I | [`layer-12-testing-and-acceptance-governance.md`](layer-12-testing-and-acceptance-governance.md)

## 1. Authoritative Layer-12 Entry and Four-Asset Precedence Index

Under `#4242` SSOT-1 arbitration, `12-testing-and-acceptance/` is established and registered in `scripts/bilingual_config.py` (`NORMATIVE_ROOTS`) and `00-governance/document-scope-registry.yaml`. Together with [`12-testing-and-acceptance/README.md`](../12-testing-and-acceptance/README.md) (`DOC-TEST-000`), this ADR serves as the **sole Normative Layer-12 Governance Entry** unifying `PG2-06` (`#3369`), `GOV-ACC-001` (`#3428`), `DOC-TEST-001`, and `rt_verdict_v2` under one precedence hierarchy without deleting historical ledgers:

| Tier | Repository Path | Authoritative Positioning & Boundary |
|---|---|---|
| **L12-0 Canonical Root Index** | `12-testing-and-acceptance/README.md` (`DOC-TEST-000`) and mirrors `docs/en/12-testing-and-acceptance/README.md`, `docs/zh-CN/12-testing-and-acceptance/README.md` | Authoritative Layer-12 root entry point and asset precedence map |
| **L12-1 Cross-Module Guide** | `12-testing-and-acceptance/cross-module-conformance-guide.md` (`DOC-TEST-001`) and bilingual mirrors | Authoritative Layer-12 root for the unified Three-Axis Verdict State Machine, deterministic mapping (§1.2), `AV-01..AV-06` redlines, `TC-01..TC-12` suites, and PASS evidence fields |
| **L12-2 Bidirectional Invariant Matrix** | `12-testing-and-acceptance/invariant-coverage-matrix.md` (`DOC-TEST-002`) and bilingual mirrors | Authoritative Layer-12 root for `I-01..I-24` <-> `TC-01..TC-12` <-> `RT-01..RT-20` bidirectional traceability |
| **L12-3 Governance ADR & Evidence Schemas** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}`, `00-governance/schemas/verification-evidence-envelope.schema.yaml`, `13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.{md,zh-CN.md}` | Engineering decision record (this document), `in-toto`/`SLSA` + `DSSE-v1` evidence envelope schema, and dual-key `TLA+`/`Quint` + DST proof contract |
| **L12-4 Live RT Evidence Ledger & Verdict v2** | `13-engineering-decisions/rt-evidence-ledger.{md,en.md}`, `scripts/ci/rt_verdict_v2.py`, `scripts/ci/schemas/rt_verdict_v2.schema.json`, `scripts/ci/rt_gates_provenance.py` | Single authoritative source for live `RT-01..RT-20` verdicts, baseline SHAs, and fail-closed three-axis CI checks (replacing `rt_contract.json`, `rt_gates.json`, and `check_rt_gates.py` retired in `#4131` De-Rust) |
| **L12-5 Adversarial Matrix** | `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | Cross-layer fault-injection and adversarial scenario catalog (`Draft`/`Unverified`) feeding `DOC-TEST-001` |
| **L12-6 Storage Acceptance Record** | `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | Historical storage evidence `work-record`; not a normative approval or live pass claim |

### 1.1 Eliminating `DOC-TEST-001` Authority Inversion and Three-Stage Migration Path

Previously, this governance entry carried `normative_status: Informative` while downstream `DOC-TEST-001` carried `Normative` (with `NO_AUTHORITATIVE_SOURCE`), creating an authority inversion. All three convergence stages are now complete at the specification layer:
1. **Stage 1 (completed)**: Elevated this ADR to `normative_status: Normative` (keeping `Draft`/`Non-Canonical` pending ratification), converged the three orthogonal axes, bound `AV-01..AV-06` anti-vacuous redlines to `verification-evidence-envelope.schema.yaml`, and landed the companion Python DSSE/JCS validator, unit tests, and CI gate wiring.
2. **Stage 2 (completed)**: `12-testing-and-acceptance/` is registered in `NORMATIVE_ROOTS` and `00-governance/document-scope-registry.yaml`, with `DOC-TEST-000` (`12-testing-and-acceptance/README.md`) established as the canonical root, retiring `NO_AUTHORITATIVE_SOURCE`.
3. **Stage 3 (completed in specification)**: `DOC-TEST-001` v1.2 body enumerations are migrated to the unified Three-Axis Verdict State Machine and deterministic `rt_verdict_v2` mapping (`DOC-TEST-001` §1.1–§1.2), backed by `rt_verdict_v2.py` and `verification-evidence-envelope.schema.yaml`.

## 2. Unified Three-Axis Verdict State Machine & Integrity Invariants

Under `#4242` SSOT-1 arbitration across `PG2-06`, `GOV-ACC-001` (`three-axis-acceptance-provenance-and-adr-closure-contract.md`), `DOC-TEST-001`, and `scripts/ci/rt_verdict_v2.py` (`scripts/ci/schemas/rt_verdict_v2.schema.json`), this contract defines the **sole Normative orthogonal three-axis verdict model** and fails closed (**`GOV-ACC-001` Reconciliation**: `Axis 3` is strictly **Proof Depth** `{UNVERIFIED, TESTED, DST_CHECKED, PROVEN}`; `GOV-ACC-001`'s Evidence Freshness `{EVIDENCE_MISSING, EVIDENCE_STALE, EVIDENCE_FRESH_VERIFIED}` / `rt_verdict_v2` `{FRESH, STALE}` is folded as the mandatory `AV-03`/`AV-06` freshness precondition; pre-freeze `(TO_VALIDATE, PASS, TESTED|DST_CHECKED)` is allowed strictly as a non-promotable development test record, while release promotion enforces `VP-1`/`VP-2`/`VP-3` fail-closed to `BLOCKED`/`BLOCK_RELEASE` so `(DESIGN_FROZEN, PASS, PROVEN)` with `FRESH` evidence is the unique release-pass state; `GOV-ACC-001`'s `aimba.acceptance-envelope.v1` fields—including `I-22` `hardware_workload_profile`—are folded as the inner predicate profile inside `00-governance/schemas/verification-evidence-envelope.schema.yaml` `in-toto v1 + SLSA v1.0 + DSSE-v1`; for the deterministic cell-by-cell mapping across legacy states, `rt_verdict_v2.schema.json`, and `verification-evidence-envelope.schema.yaml`, see [`12-testing-and-acceptance/cross-module-conformance-guide.md`](../12-testing-and-acceptance/cross-module-conformance-guide.md) §1.2):

| Axis | Allowed Values | Source Contract | Adjudication & Promotion Redlines |
|---|---|---|---|
| **Axis 1: Design Readiness** | `TO_VALIDATE` / `DESIGN_FROZEN` | `DOC-TEST-001` | Orthogonal to Axis 2: `TO_VALIDATE` permits Axis 2 to independently record `PASS`, but MUST NEVER permit Axis 3 promotion to `PROVEN`; transition from `TO_VALIDATE` to `DESIGN_FROZEN` requires domain Owner and Architecture Governance approval bound to an exact 40-char spec commit SHA |
| **Axis 2: Execution & Evidence Integrity** | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | `DOC-TEST-001` + `rt_verdict_v2.schema.json` + `verification-evidence-envelope.schema.yaml` | Deterministic mapping: `claim_status == VERIFIED` AND `evidence_freshness == FRESH` AND `gate_action == PASS` (`exit_code == 0`, `AV-01..AV-06` all pass) -> `PASS`; `claim_status == FALSIFIED` (`gate_action == FAIL`, `exit_code == 1`) -> `FAIL`; `claim_status == UNVERIFIED` with execution/provenance gaps (or `evidence_freshness == STALE` / `gate_action == BLOCK_RELEASE` / `exit_code == 2` / any `AV-01..AV-06` violation) **MUST fail closed to `BLOCKED`**; `NOT_RUN` applies only when no execution has been invoked for the target SHA |
| **Axis 3: Proof Depth** | `UNVERIFIED` / `TESTED` / `DST_CHECKED` / `PROVEN` | `rt-evidence-ledger.en.md` + `rt_verdict_v2.schema.json` + `core-invariants-formal-verification-and-dst-contract.md` | **Transitional Mapping**: legacy `PARTIAL` in existing ledgers maps to `TESTED` (unit/integration tests only, without DST or formal proof). **Dual-Key Redline**: regular tests alone cap at `TESTED`; DST alone caps at `DST_CHECKED`; promotion to `PROVEN` is permitted ONLY when `Axis 1 == DESIGN_FROZEN`, `Axis 2 == PASS` (`AV-01..AV-06` all true), `rt_verdict_v2` is `VERIFIED + FRESH + PASS (exit_code=0)`, AND both zero-counterexample `TLA+`/`Quint` formal proof and zero-violation DST evidence exist |

1. **CI Green != `PROVEN`**: `rt_verdict_v2.py` reporting `gate_action=PASS` establishes only `VERIFIED + FRESH` ledger/gate status; whenever `Axis 1 != DESIGN_FROZEN` or dual-key formal + DST evidence is absent, Axis 3 MUST remain `UNVERIFIED`/`TESTED`/`DST_CHECKED`.
2. **40-Char SHA Staleness Rule (`AV-03` / `AV-06`)**: Every `PASS`/`PROVEN` claim MUST pin exact 40-char `subject_commit_sha` and `spec_commit_sha`; when a PR modifies referenced specs, tests, or implementations without refreshing them, the entry is forcibly invalidated and downgraded to `UNVERIFIED` (note: automated CI staleness-downgrade enforcement is deferred to a future authorized CI PR).
3. **Evidence Redaction**: Acceptance logs and evidence envelopes MUST obey the Layer-11 Zero-Leakage Redaction Redline (`redaction_verified: true`), with zero credentials or forgotten plaintext.

### 2.1 Six Anti-Vacuous-Pass Redlines (`AV-01..AV-06`)

The six redlines below map 1:1 to `anti_vacuous_checks` in [`verification-evidence-envelope.schema.yaml`](../00-governance/schemas/verification-evidence-envelope.schema.yaml); **any single violation fails closed, forcing Axis 2 to `BLOCKED` and forbidding Axis 3 promotion**:

| Redline ID | Forbidden Vacuous-Pass Pattern | Machine-Verifiable Field Constraint (`verification-evidence-envelope.schema.yaml`) | Violation Verdict |
|---|---|---|---|
| **AV-01** | Forbids 0-test exit-0 pass | `AV-01_nonzero_executed_tests == true` and `executed_test_count >= 1` | Fail-Closed -> `BLOCKED` |
| **AV-02** | Forbids `SkipTest`, conditional skip, or `#[ignore]` as pass | `AV-02_zero_skipped_tests == true` and `skipped_test_count == 0` | Fail-Closed -> `BLOCKED` |
| **AV-03** | Forbids `UNKNOWN`, abbreviated SHA, or branch names in place of exact commit SHA | `AV-03_exact_40hex_commit_sha == true` and `subject_commit_sha` matches `^[0-9a-f]{40}$` | Fail-Closed -> `BLOCKED` |
| **AV-04** | Forbids 0-assertion tests; mandates negative test cases and Stateright-style `sometimes` reachability witnesses | `AV-04_assertions_negative_and_reachability_witnesses == true` and `assertion_count >= 1`, `negative_witness_count >= 1`, `reachability_witness_count >= 1` | Fail-Closed -> `BLOCKED` |
| **AV-05** | Forbids production-boundary bypass or mocking out core invariant checks | `AV-05_no_production_boundary_bypass == true` and `production_boundary_bypass_detected == false` | Fail-Closed -> `BLOCKED` |
| **AV-06** | Forbids reusing historical evidence bound to a stale `spec_commit_sha` | `AV-06_spec_commit_sha_fresh == true` and `spec_sha_fresh == true` | Fail-Closed -> `BLOCKED` (prior verdict downgraded to `UNVERIFIED`) |

## 3. Static Layer 01–10 <-> Layer-12 Routing Index

The table below delivers **only a static domain-level (Layer 01–10) ownership and `TC-*`/`RT-01..RT-20` routing index**; for the per-invariant (`I-01..I-24`) bidirectional coverage matrix see [`12-testing-and-acceptance/invariant-coverage-matrix.md`](../12-testing-and-acceptance/invariant-coverage-matrix.md) (`DOC-TEST-002`), and consult `rt-evidence-ledger.en.md`, `scripts/ci/rt_verdict_v2.py`, and `scripts/ci/schemas/rt_verdict_v2.schema.json` directly for live `RT-01..RT-20` verdicts, treating any unmapped invariant fail-closed as `UNMAPPED`/`UNVERIFIED`:

| Architectural Domain (Layer 01–10) | Owner | Linked `TC` | Linked `RT` / Authoritative Gate |
|---|---|---|---|
| **01/03/10** Single-UoW Atomic Commit & 7-Port Rollback (`B1`/`FC-01`) | D / A | `TC-04` | `RT-01` |
| **02/09** Domain Identity, Unchecked-Evidence Rejection & Authz Boundaries | B / I | `TC-01`, `TC-02`, `TC-10` | `RT-04`, `RT-06` |
| **03/05/09/10** D-Authority Gating, Concurrent Forget/Read/Index, Cursor Isolation & T1/T2/WAL Purge (`B4`/`FC-05`) | D / F / I | `TC-04`, `TC-05`, `TC-06` | `RT-02`, `RT-03`, `RT-05`, `RT-12..RT-14` |
| **04** Event Admission, Idempotency Namespace & Durable Compile Intent | E | `TC-03` | No `RT-*` (standalone `DOC-TEST-001` suite; needs durability/idempotency/DLQ gate) |
| **05** Retrieval Watermark Conversion & Cross-Tenant Unauthorized Denial (`B3`/`FC-04`) | F / H / I | `TC-07`, `TC-02` | `RT-07`, `RT-16` |
| **06** Multi-Turn Ordering, Thinking Isolation, Cache Parity & Tail Rotation | G / C | `TC-08` | `RT-08..RT-11` |
| **07/08/09** BMCP Transport Identity, Untrusted Taint Propagation & Schema/Authz Parity | H / I / F / G | `TC-02`, `TC-09`, `TC-11` | `RT-15`, `RT-17`, `RT-18` |
| **01/04/10** Compiler Storage Decoupling & 14-Crate (+`brain-bench`) Graph/Stress Convergence (`B2`/`B5`/`FC-02/03/06/07`) | A / D / E | `TC-12` + layering/graph gates | `RT-19`, `RT-20` + `crate-layering` |

## 4. Non-Claims
- This document is a `Draft` / `Non-Canonical` / `Normative` governance ADR; it does not claim human Owner ratification. `12-testing-and-acceptance/` (`DOC-TEST-000` / `DOC-TEST-001` / `DOC-TEST-002`) is registered in `NORMATIVE_ROOTS` and `00-governance/document-scope-registry.yaml`.
- This contract revision strictly observes `0 crates/**`, `0 benchmarks/**`, `0 *.rs`, and `0 Cargo.*`, makes zero changes to Rust production or test code (landing only the companion CI validator, unit tests, and reachability wiring for `verification-evidence-envelope.schema.yaml`), and claims no `RT` as `PROVEN` and no test suite as `PASS`.
