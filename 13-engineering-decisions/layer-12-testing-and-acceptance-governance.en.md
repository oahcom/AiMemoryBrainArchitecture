---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: architecture-decision-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate Layer-12 testing and acceptance governance contract addressing Issue #3112; awaiting Owner A and domain Owners B-I ratification."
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
    canonical_scope: "Layer-12 testing and acceptance canonical entry, unified verdict state machine, and 01-10 invariant to RT-01..RT-20 traceability"
    canonical_scope_id: null
    canonical_scope_keywords:
      - layer-12
      - testing-acceptance
      - verdict-state-machine
      - rt-01-rt-20
      - invariant-traceability
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "13-engineering-decisions/layer-12-testing-and-acceptance-governance.en.md"
    zh-CN: "13-engineering-decisions/layer-12-testing-and-acceptance-governance.md"
---

# Layer-12 Candidate Architecture Contract: Testing & Acceptance Governance Entry, Unified Verdict State Machine, and Bidirectional 01–10 Invariant Traceability Matrix

- **Issue Reference**: `#3112` (coordinated with parent `#2620`; strictly preserves `0 crates/**` pure-architecture redline)
- **Status**: `Draft` / `Non-Canonical` / `Informative` (candidate pure-architecture governance contract; claims no unexecuted test as `PASS` or `PROVEN`)
- **Audit Baseline**: `origin/release/2026-12-09` (`36b6d6d1f6d469f480019e85dad4ece090461d46`); `rt-evidence-ledger.md` Rust source audit baseline `c9d28bb1faf96c562217fe6f2aa258799a106e40`
- **Governance Coordinator**: Owner A (cross-module acceptance integration); final adjudication per test suite and invariant remains with domain Owners B–I.
- **Chinese Counterpart**: [`layer-12-testing-and-acceptance-governance.md`](layer-12-testing-and-acceptance-governance.md)

## 1. Authoritative Layer-12 Entry and Consolidation of Four Scattered Artifacts

The repository root currently lacks `12-testing-and-acceptance/`, and `NORMATIVE_ROOTS` in `scripts/check_bilingual_docs.py` does not yet register it. Until an authorized governance and CI PR registers `12-testing-and-acceptance/` in `NORMATIVE_ROOTS`, this contract is hosted inside the governed `13-engineering-decisions/` root as the sole candidate Layer-12 governance entry, indexing all four existing acceptance artifacts under one precedence hierarchy without deleting legacy files:

| Artifact Tier | Repository Path | Verified Current Role & Status | Authoritative Positioning Under Unified Entry |
|---|---|---|---|
| **L12-0 Governance Entry** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}` | Candidate `Draft` (this document) | Defines the unified verdict state machine, four-artifact precedence, and 01–10 bidirectional invariant traceability |
| **L12-1 Cross-Module Guide** | `docs/{en,zh-CN}/12-testing-and-acceptance/cross-module-conformance-guide.md` (`DOC-TEST-001`) | `TO_VALIDATE`; previously marked `NO_AUTHORITATIVE_SOURCE` | Anchored to this governed root entry; retains `TC-*` suite ownership and evidence-record schema while forbidding rootless drift |
| **L12-2 RT Evidence Ledger** | `13-engineering-decisions/rt-evidence-ledger.{md,en.md}` | Pinned to `c9d28bb1...`; `PROVEN=1` (`RT-04`), `PARTIAL=19` (incl. `RT-08` pure tautology) | Records independent V3 coverage verdicts for `RT-01..RT-20` and deferred Rust implementation debt |
| **L12-3 Adversarial Matrix** | `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | `Draft` / `Unverified` | Supplies cross-layer fault-injection and adversarial scenarios feeding `DOC-TEST-001` |
| **L12-4 Storage Acceptance Record** | `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | `Draft` / `work-record` | Historical storage evidence-tracking work record; not a current normative approval or live pass claim |

**Root Promotion Path**: After Owner A and Architecture Governance ratify this contract, an independent CI PR registers `12-testing-and-acceptance/` in `NORMATIVE_ROOTS` and converges `DOC-TEST-001` into that canonical root, permanently eliminating its rootless suspension.

## 2. Unified Verdict State Machine Mapping

To eliminate divergence across `DOC-TEST-001` (5-state design/execution model), `rt-evidence-ledger.md` (2-tier coverage model), `rt_contract.json` (3-state coverage-completeness contract), and `rt_gates.json` (gate runner registry), every Layer-12 acceptance record MUST separate three orthogonal axes with deterministic transition rules:

### 2.1 Three-Axis Mapping Table
| Axis | Allowed Values | Source Contract | Semantics and Transition Redlines |
|---|---|---|---|
| **Axis 1: Design Readiness** | `TO_VALIDATE` / `DESIGN_FROZEN` | `DOC-TEST-001` | `TO_VALIDATE` denotes an unratified or unbound test design and MUST NEVER transition directly to `PASS` or `PROVEN` |
| **Axis 2: Execution Result** | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | `DOC-TEST-001` + `rt_gates.json` | `PASS` requires exact 40-char SHA, exact command, deterministic fixture, and `test result: ok.` (or equivalent `verification_kind` artifact); `exit 0` with `0` tests or `SkipTest` MUST fail closed as `FAIL`/`NOT_RUNNABLE` |
| **Axis 3: V3 Coverage Verdict** | `UNVERIFIED` / `PARTIAL` / `PROVEN` | `rt-evidence-ledger.md` + `rt_contract.json` | Promotion to `PROVEN` is permitted ONLY when `Axis 1 == DESIGN_FROZEN`, `Axis 2 == PASS`, and `coverage_complete == true` (zero tautology, zero skipped cases, zero production-path bypass) |

### 2.2 Fail-Closed Integrity Invariants
1. **CI Green != `PROVEN`**: `rt_gates.json` reporting `PASSED` (currently 20/20 runnable commands exiting 0) establishes only Axis 2; whenever `rt_contract.json` records `coverage_complete: false`, Axis 3 MUST remain `PARTIAL` / `UNVERIFIED`.
2. **Exact SHA Pinning and Staleness Invalidation**: Every `PROVEN` or `PASS` claim MUST bind to an exact 40-char `Last verified` SHA; any PR modifying referenced specs, tests, or implementations MUST refresh the corresponding entry or automatically invalidate it to `UNVERIFIED`.
3. **Evidence Redaction**: Test logs and acceptance artifacts MUST obey the Layer-11 Zero-Leakage Redaction Redline (zero credentials or forgotten plaintext).

## 3. Bidirectional Layer 01–10 Core Invariant <-> Layer-12 / `RT-01..RT-20` Traceability Matrix

The matrix below maps core 01–10 architectural invariants to `TC-*` suites and `RT-01..RT-20`, preserving the verified `rt-evidence-ledger.md` baseline (`1/20 PROVEN`, `19/20 PARTIAL`) and defining falsifiable pure-architecture acceptance criteria for every open gap:

| Architectural Domain & Core Invariant | Accountable Owner | Linked `TC` / `RT` | Verified Coverage Baseline | Falsifiable Pure-Architecture Acceptance Criterion (for Deferred Rust / Cross-Layer Closure) |
|---|---|---|---|---|
| **01/10 Single-UoW Atomic Commit & 7-Port Rollback** (`B1`/`FC-01`) | D / A | `TC-04` / `RT-01` | `PARTIAL` (`AdmissionLedgerPort` not yet inside single `ActiveWriteTx`) | Injecting a fault in any Port rolls back all 7 Ports 100% atomically with zero partial commits or unconfirmed durable acknowledgements |
| **02 Domain Identity, Revision Refs & 8-ScopeKind Boundaries** | B / I | `TC-01`, `TC-02` / `RT-02`, `RT-04` | `RT-04: PROVEN`; `RT-02: PARTIAL` | Missing/out-of-scope references or invalid entity links fail closed 100% at domain boundaries |
| **03/09 Cross-Layer Forget Anti-Rollback, Witness & `RESTORE_FENCED`** (`B4`/`FC-05`) | D / I | `TC-05` / `RT-05`, `RT-06`, `RT-12`, `RT-14` | `PARTIAL` (includes `bmcp-server` bypassing `VerifiedReadAuthority`) | Snapshot replay, offline recovery, and concurrent reads expose zero forgotten targets (`exposure == 0`); Witness mismatch keeps scope `NON-READY` |
| **04 Write Admission, Idempotency Namespace & Gap-Free Cursor Handoff** | E / D | `TC-03`, `TC-05` / `RT-03`, `RT-11` | `PARTIAL` | Duplicate events remain strictly idempotent; Owner E carries only Owner D-issued cursors with zero fabricated cursors or out-of-order commits |
| **05 Retrieval Watermarks, Cache Verification & `VerifiedReadAuthority` Gate** (`B3`/`FC-04`) | F / D / I | `TC-05` / `RT-07`, `RT-15`, `RT-16` | `PARTIAL` (missing zero-generation checks & production read-path wiring) | 100% of `bmcp-server` and runtime production reads traverse `VerifiedReadAuthority`; lag above `max_watermark_lag` never serves stale index as canonical fact |
| **06 Context MVCC, History Ordering & Budget/Reconciliation Invariants** | G / C | `TC-05` / `RT-08`, `RT-09`, `RT-10` | `PARTIAL` (`RT-08` pure tautology; `RT-09`/`RT-10` partial tautology) | Replace tautological assertions with real production Stage transitions verifying history ordering, fence-checked CAS commit, and compaction non-resurrection |
| **07/08 Agent Delivery, AppliedAttestation & BMCP/MCP Protocol Gates** | C / H | `TC-03` / `RT-13`, `RT-17`, `RT-18` | `PARTIAL` (includes per-tool `OutputSchema` & `VerifiedReadAuthority` debt) | All 19 message validators, per-tool `OutputSchema`, and 4-layer idempotency tuples pass negative-case injection with zero unchecked-signature passthrough |
| **01/10 Cross-Partition Snapshot Common-Cut, Crate Layering & Concurrency Recovery** (`B2`/`B5`/`FC-02/03/06/07`) | A / D | `TC-05` / `RT-19`, `RT-20` | `PARTIAL` (`RT-20` `nt10.rs` has 3 `ScenarioOutcome::unsupported` cases) | Missing snapshot participant fails closed; all 3 `nt10.rs` scenarios (long-read WAL, T2 physical purge latency, crash recovery) run in full with `0 unsupported` |

## 4. Non-Claims
- This document is a `Draft` / `Non-Canonical` / `Informative` candidate contract; it does not claim human Owner ratification and does not claim `12-testing-and-acceptance/` is registered in `NORMATIVE_ROOTS`.
- This PR strictly observes `0 crates/**`, `0 scripts/ci/**`, and `0 .github/**`, makes zero changes to Rust test code or CI scripts, and does not claim any of the 19 `PARTIAL` RTs has achieved `PROVEN`.
