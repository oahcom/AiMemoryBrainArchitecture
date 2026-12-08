---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: decision-record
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
    en: null
    zh-CN: null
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
| **Axis 2: Execution Result** | `NOT_RUN` / `BLOCKED` / `FAIL` / `PASS` | `DOC-TEST-001` + `check_rt_gates.py` / `rt_gates.json` | `PASS` requires exact 40-char SHA, exact command, deterministic fixture, and `test result: ok.` (or equivalent `verification_kind` artifact). `scripts/ci/check_rt_gates.py` statuses over `rt_gates.json` entries map deterministically by cause: `FAILED` (non-zero execution failure) and false-green defects (`exit 0` with `0` tests, `SkipTest`, or harness/registration defects) normalize to `FAIL` under the unified Axis 2 model (note: current `check_rt_gates.py` emits `STATE_NOT_RUNNABLE` / exit 4 and blocks CI for zero-test and `SkipTest` cases; finer runner-level classification is deferred to a future authorized CI PR); `PATH_MISSING` (absent planned path/dependency) maps to `BLOCKED`; `NOT_RUNNABLE` maps to `NOT_RUN` (no execution evidence) or `BLOCKED` (missing implementation/dependency). Every non-`PASS` state (including `BLOCKED` and `NOT_RUN`) remains Fail-Closed in CI and MUST NEVER be treated as `PASS` or promoted to `PROVEN` |
| **Axis 3: V3 Coverage Verdict** | `UNVERIFIED` / `PARTIAL` / `PROVEN` | `rt-evidence-ledger.md` + `rt_contract.json` | Promotion to `PROVEN` is permitted ONLY when `Axis 1 == DESIGN_FROZEN`, `Axis 2 == PASS`, and `coverage_complete == true` (zero tautology, zero skipped cases, zero production-path bypass) |

### 2.2 Fail-Closed Integrity Invariants
1. **CI Green != `PROVEN`**: `scripts/ci/check_rt_gates.py` reporting `PASSED` for entries registered in `rt_gates.json` (currently 20/20 runnable commands exiting 0) establishes only Axis 2; whenever `rt_contract.json` records `coverage_complete: false`, Axis 3 MUST remain `PARTIAL` / `UNVERIFIED`.
2. **Exact SHA Pinning and Staleness Invalidation**: Every `PROVEN` or `PASS` claim MUST bind to an exact 40-char `Last verified` SHA; any PR modifying referenced specs, tests, or implementations MUST refresh the corresponding entry or automatically invalidate it to `UNVERIFIED`.
3. **Evidence Redaction**: Test logs and acceptance artifacts MUST obey the Layer-11 Zero-Leakage Redaction Redline (zero credentials or forgotten plaintext).

## 3. Bidirectional Layer 01–10 Core Invariant <-> Layer-12 / `RT-01..RT-20` Traceability Matrix

Aligned verbatim with `scripts/ci/rt_gates.json` and `rt-evidence-ledger.md`, the matrix below maps core 01–10 architectural invariants to `TC-*` suites and all 20 `RT-01..RT-20` requirements (preserving the verified `1/20 PROVEN`, `19/20 PARTIAL` baseline) and defines falsifiable pure-architecture acceptance criteria for every open gap:

| Architectural Domain & Core Invariant | Accountable Owner | Linked `TC` / `RT` | Verified Coverage Baseline | Falsifiable Pure-Architecture Acceptance Criterion (for Deferred Rust / Cross-Layer Closure) |
|---|---|---|---|---|
| **01/03/10 Single-UoW Atomic Commit & 7-Port Rollback** (`B1`/`FC-01`) | D / A | `TC-04` / `RT-01` | `PARTIAL` (`AdmissionLedgerPort` not yet inside single `ActiveWriteTx`) | Injecting a fault in any Port rolls back all 7 Ports 100% atomically with no 2nd connection, nested tx, or unconfirmed durable ack |
| **02/09 Domain Identity, Unchecked-Evidence Rejection & Authz Boundaries** | B / I | `TC-01`, `TC-02`, `TC-10` / `RT-04`, `RT-06` | `RT-04: PROVEN`; `RT-06: PARTIAL` | Evidence structs reject `serde` deserialization and unchecked construction; `PermissionEpoch` advancement invalidates 100% of stale Evidence |
| **03/05/09/10 D-Authority Gating, Concurrent Forget/Read/Index & Cursor Domain Isolation** (`B4`/`FC-05`) | D / F / I | `TC-04`, `TC-05`, `TC-06` / `RT-02`, `RT-03`, `RT-05` | `PARTIAL` (includes `bmcp-server` bypassing `VerifiedReadAuthority`) | FTS writes remain gated by D Authority; concurrent Forget/Read/Index fails closed with zero split-brain; four cursor/epoch domains reject cross-tenant replay |
| **03/09/10 Online T1 Forget, T2 Long-Reader Maintenance Retry & WAL/Backup Purge Audit** (`B4`/`FC-05`) | D / I | `TC-06` / `RT-12`, `RT-13`, `RT-14` | `PARTIAL` | Online T1 Forget completes without waiting for `VACUUM`/global close; T2 maintenance retries cleanly when blocked by long-running readers; WAL/SHM/Journal/Backup purge state is independently auditable with `exposure == 0` |
| **05 Retrieval Watermark Conversion & Cross-Tenant Unauthorized Denial** (`B3`/`FC-04`) | F / H / I | `TC-07`, `TC-02` / `RT-07`, `RT-16` | `PARTIAL` (missing `RT-07` zero-generation checks & production read-path wiring) | `IndexWatermark -> DerivedIndexWatermark` single auditable conversion preserves gaps/unknowns; unauthorized cross-tenant search/read fails closed 100% |
| **06 Context Multi-Turn Ordering, Thinking Isolation, Cache Parity & Tail Rotation** | G / C | `TC-08` / `RT-08`, `RT-09`, `RT-10`, `RT-11` | `PARTIAL` (`RT-08` pure tautology; `RT-09`/`RT-10` partial tautology) | Replace tautologies with real production Stage transitions: history ordering intact, Host Thinking isolated, `High-Cache`/`Balanced`/`Low-Cache` satisfy 5 semantic-equivalence invariants, tail rotation preserves whole `ConversationTurn`s (`ToolCall`/`ToolResult`) |
| **07/08/09 BMCP Transport Identity, Untrusted Taint Propagation & Schema/Authz Parity** | H / I / F / G | `TC-02`, `TC-09`, `TC-11` / `RT-15`, `RT-17`, `RT-18` | `PARTIAL` (includes per-tool `OutputSchema` & `VerifiedReadAuthority` debt) | Reject untrusted `params.principal_id` and bind to `TransportContext`; `Untrusted` Taint persists across Search/Read/Compression/Projection; `Schema<->Dispatch<->Authz` and `OutputSchema<->Return` pass full negative-case parity |
| **04 Event Admission, Idempotency Namespace & Durable Compile Intent** | E | `TC-03` (standalone `DOC-TEST-001` suite; no `RT` ID) | `TO_VALIDATE` / `UNVERIFIED` (not covered by `RT-01..RT-20`) | No `Accepted` receipt before Event and recoverable compile intent are durable; duplicate delivery is idempotent; same key with different payload digest returns conflict; worker crash/lease expiry/DLQ replay produces zero duplicate canonical effects |
| **01/04 Compiler Storage Layering Decoupling** | A / E | Independent CI/layering gate (no dedicated `TC`) / `RT-19` | `PARTIAL` | `memory-compiler` removes `rusqlite` and `default = ["sqlite"]`, passing compile and dependency-graph checks 100% |
| **01/10 14-Crate (+ `brain-bench`) Dependency Graph, Cross-Partition Snapshot Common-Cut & Concurrency Stress Convergence** (`B2`/`B5`/`FC-02/03/06/07`) | A / D | `TC-12` + Independent 14-crate graph gate / `RT-20` | `PARTIAL` (`RT-20` `nt10.rs` has 3 `ScenarioOutcome::unsupported` cases) | Full 14-crate and `brain-bench` workspace membership, benchmark manifest/targets, and runnable concurrency benchmark checks pass in full; missing snapshot participant fails closed; all 3 `nt10.rs` scenarios (long-read WAL, T2 purge latency, crash recovery) execute in full with `0 unsupported` |

## 4. Non-Claims
- This document is a `Draft` / `Non-Canonical` / `Informative` candidate contract; it does not claim human Owner ratification and does not claim `12-testing-and-acceptance/` is registered in `NORMATIVE_ROOTS`.
- This PR strictly observes `0 crates/**`, `0 scripts/ci/**`, and `0 .github/**`, makes zero changes to Rust test code or CI scripts, and does not claim any of the 19 `PARTIAL` RTs has achieved `PROVEN`.
