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
      last_verification_note: "Candidate Layer-12 testing and acceptance governance contract for Issue #3112; awaiting Owner A and Owners B-I ratification."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Layer-12 testing and acceptance entry, three-axis verdict state machine, and 01-10 routing index"
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Layer-12 Candidate Architecture Contract: Testing & Acceptance Governance Entry, Three-Axis Verdict State Machine, and 01–10 Routing Index

- **Issue / Status**: `#3112` (parent `#2620`, `0 crates/**`) | `Draft` / `Non-Canonical` / `Informative` (claims no test as `PASS` or `PROVEN`)
- **Single Source of Truth**: Live `RT-01..RT-20` coverage verdicts, audit baseline SHA, and Rust debt reside exclusively in [`rt-evidence-ledger.en.md`](rt-evidence-ledger.en.md), `scripts/ci/rt_gates.json`, and `scripts/ci/rt_contract.json`; this document omits per-RT status copies and gate commands to prevent dual-source drift.
- **Coordinator / Chinese Counterpart**: Owner A (cross-module integration); final adjudication remains with domain Owners B–I | [`layer-12-testing-and-acceptance-governance.md`](layer-12-testing-and-acceptance-governance.md)

## 1. Authoritative Layer-12 Entry and Four-Asset Precedence Index

Because the repository root does not yet host `12-testing-and-acceptance/` and `NORMATIVE_ROOTS` (`scripts/check_bilingual_docs.py`) does not yet register it, this contract is hosted in `13-engineering-decisions/` as the sole candidate Layer-12 governance entry, unifying four acceptance assets under one precedence hierarchy without deleting historical ledgers:

| Tier | Repository Path | Authoritative Positioning & Boundary |
|---|---|---|
| **L12-0 Governance Entry** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}` | Defines the three-axis verdict state machine, four-asset precedence, and static 01–10 ownership routing (this document) |
| **L12-1 Cross-Module Guide** | `docs/{en,zh-CN}/12-testing-and-acceptance/cross-module-conformance-guide.md` (`DOC-TEST-001`) | Candidate guide pending anchor (metadata currently still declares `NO_AUTHORITATIVE_SOURCE`); proposed to anchor to this entry upon ratification while retaining `TC-*` suite and evidence-schema ownership |
| **L12-2 RT Evidence Ledger** | `13-engineering-decisions/rt-evidence-ledger.{md,en.md}` | Single authoritative ledger for `RT-01..RT-20` coverage verdicts, baseline SHA, and open Rust debt |
| **L12-3 Adversarial Matrix** | `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | Cross-layer fault-injection and adversarial scenario catalog (`Draft`/`Unverified`) feeding `DOC-TEST-001` |
| **L12-4 Storage Acceptance Record** | `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | Historical storage evidence `work-record`; not a normative approval or live pass claim |

After Owner A and Architecture Governance ratify this contract, an independent authorized CI PR will register `12-testing-and-acceptance/` in `NORMATIVE_ROOTS` and converge `DOC-TEST-001`.

## 2. Unified Three-Axis Verdict State Machine & Integrity Invariants

To eliminate divergence across `DOC-TEST-001`, `rt-evidence-ledger.en.md`, `rt_contract.json`, and `rt_gates.json`, this candidate contract defines the target orthogonal three-axis model and fails closed (**Legacy `DOC-TEST-001` Compatibility & Migration**: current `cross-module-conformance-guide.md` still lists `TO_VALIDATE` alongside `NOT_RUN`/`BLOCKED`/`FAIL`/`PASS` as flat result states and defines `NOT_RUN` more broadly; migrating its body is deferred to a separately authorized PR. Until migrated, legacy `DOC-TEST-001` `TO_VALIDATE` maps to Axis 1 `TO_VALIDATE`, and legacy `NOT_RUN` maps fail-closed to Axis 2 `BLOCKED` whenever `check_rt_gates.py` emits `NOT_RUNNABLE`, mapping to `NOT_RUN` only when no run has been invoked for the target SHA):

| Axis | Allowed Values | Source Contract | Adjudication & Promotion Redlines |
|---|---|---|---|
| **Axis 1: Design Readiness** | `TO_VALIDATE` / `DESIGN_FROZEN` | `DOC-TEST-001` | Orthogonal to Axis 2: `TO_VALIDATE` permits Axis 2 to independently record `PASS`, but MUST NEVER permit Axis 3 promotion to `PROVEN`; transition from `TO_VALIDATE` to `DESIGN_FROZEN` requires domain Owner and Architecture Governance approval bound to an exact 40-char spec commit SHA |
| **Axis 2: Execution Result** | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | `DOC-TEST-001` + `rt_gates.json` | Deterministic mapping (current `check_rt_gates.py` -> Axis 2): `PASSED` (exit 0 and all matched cases executed) -> `PASS`; `FAILED` (recorded run failed) -> `FAIL`; `PATH_MISSING` (no candidate test file) -> `BLOCKED`; `NOT_RUNNABLE` (current checker conflates missing matched cases and discovered-but-unexecuted cases, incl. `exit 0` with `0` tests or `SkipTest`, without distinguishing causes) fails closed uniformly -> `BLOCKED`; `NOT_RUN` applies only when no `check_rt_gates.py` execution has been invoked for the target SHA (every non-`PASS` state fails closed with non-zero exit in CI). **Current CI baseline** records `commit_sha` (`UNKNOWN` permitted if Git SHA is unreadable), command, exit `0`, and matched-case execution; **Target Governance** (deferred to a separately authorized CI PR) additionally enforces non-`UNKNOWN` 40-char SHA, deterministic fixtures, and `test result: ok.` verification |
| **Axis 3: V3 Coverage Verdict** | `UNVERIFIED` / `PARTIAL` / `PROVEN` | `rt-evidence-ledger.en.md` (human-readable verdict & debt map) + `rt_contract.json` (machine-verifiable coverage contract; `rt_gates.json` owns test path & case registration only) | Promotion to `PROVEN` is permitted ONLY when `Axis 1 == DESIGN_FROZEN`, `Axis 2 == PASS`, and `coverage_complete == true` (zero tautology, zero skips, zero production-path bypass) |

1. **CI Green != `PROVEN`**: `check_rt_gates.py` reporting `PASSED` establishes only Axis 2; whenever `rt_contract.json` has `coverage_complete: false`, Axis 3 MUST remain `PARTIAL`/`UNVERIFIED`.
2. **40-Char SHA Staleness Rule (Target Governance)**: Every `PASS`/`PROVEN` claim MUST pin an exact 40-char `Last verified` SHA; when a PR modifies referenced specs, tests, or implementations without refreshing it, the entry is semantically stale (`UNVERIFIED`) and MUST NOT be cited as active coverage proof (note: automated CI staleness-downgrade enforcement is not yet implemented in current scripts and is deferred to a future authorized CI PR).
3. **Evidence Redaction**: Acceptance logs and artifacts MUST obey the Layer-11 Zero-Leakage Redaction Redline (zero credentials or forgotten plaintext).

## 3. Static Layer 01–10 <-> Layer-12 Routing Index

The table below delivers **only a static domain-level (Layer 01–10) ownership and `TC-*`/`RT-01..RT-20` routing index** and does NOT claim a per-invariant (`I-01..I-24`) bidirectional coverage matrix; consult `rt-evidence-ledger.en.md`, `rt_contract.json`, and `scripts/ci/rt_gates.json` directly for live `RT-01..RT-20` verdicts, gap details, and runnable gate commands, treating any unmapped invariant fail-closed as `UNMAPPED`/`UNVERIFIED`:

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
- This document is a `Draft` / `Non-Canonical` / `Informative` candidate contract; it does not claim human Owner ratification or registration of `12-testing-and-acceptance/` in `NORMATIVE_ROOTS`.
- This PR strictly observes `0 crates/**`, `0 scripts/ci/**`, and `0 .github/**`, makes zero changes to Rust tests or CI scripts, and claims no `RT` as `PROVEN`, no completed `DOC-TEST-001` body migration, and no per-invariant (`I-01..I-24`) bidirectional coverage matrix.
