---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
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
      last_verification_note: "English mirror for #3147 (PR #3589); verified against root blob 4763d7a57e4d69ccecec395c24a9c47eec533939."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md"
---

- Source: [01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md](../../../01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md)
- Source revision: 09d8216b4b61e5f0993ff8d4f1b4e3493905245d

# Non-Functional Architecture Foundation, Sleep-Time Compilation & 2026 Memory Evaluation Baseline Contract (#3147)

## 1. Scope & Invariants
- **Scope**: Closes the non-functional architecture (NFR), dual-speed Sleep-time compilation, and 2026 memory evaluation baseline gaps identified in `#3147` (linked umbrellas `#1865`, `#1868`, `#1869`; related `#2620`, `#3095`, `#3098`, `#3043`).
- **Invariants**: Enforces `I-01` (single authoritative source), `I-13` (Scope/ACL isolation), `I-16` (idempotency and fail-closed safety), `I-20` (Forget overrides derived representations), `I-22` (reproducible performance/capacity claims), and `I-23`/`I-24` (bilingual parity).

## 2. Non-Functional Architecture Foundation
- **Observability Contract**: Every request and background job MUST propagate `correlation_id`, `causation_id`, and W3C `traceparent` end-to-end, emitting stage latency histograms, queue backlog gauges, write-ahead log / checkpoint lag metrics, and canonical policy rejection reason codes.
- **Schema Migration & Compatibility**: All schema changes MUST be recorded in a versioned migration ledger enforcing forward/backward compatibility rules, online zero-downtime upgrade steps, and fail-closed rollback/downgrade boundaries.
- **Multi-Tenancy & Isolation (`RT-16`)**: Defines the explicit isolation topology progression from Phase 1 co-located single-store to strict multi-tenant isolation, enforcing per-tenant quotas, rate limits, noisy-neighbor protection, and auditable tenant offboarding physical erasure closure.
- **Operational Security & Capacity Baseline**: Mandates TLS/mTLS transport boundaries, liveness/readiness probes, graceful shutdown drain bounds, quantified `RTO`/`RPO` recovery targets, and reproducible `NT-10` benchmark contracts (long-read write-ahead log pressure, T2 physical purge latency, crash recovery).

## 3. Dual-Speed Sleep-Time Compilation & Anti-Defect Guards
- **Hot/Cold Dual-Speed Pipeline**: Splits `04-memory-compiler` into (a) an online low-latency admission hot path and (b) an asynchronous Sleep-time offline consolidation path supporting procedural skill compilation and bilateral conflict-evidence preservation.
- **Normative Anti-Defect Guards**:
  1. **Publish-Gate TOCTOU Guard**: Compilation publish MUST re-validate current `PermissionEpoch` and `ForgetFence` at commit time; reusing admission-time epochs is FORBIDDEN.
  2. **Pre-Recall Scope Filter (`INT-P0-02`)**: Candidate generation MUST apply Scope/ACL and Forget predicates before or inside index scan; recall-then-in-memory-filter is FORBIDDEN.
  3. **Deterministic Batch Activation Budgeting**: Batch activation evaluation MUST sort candidates deterministically by calibrated score before allocating token/slot budgets, preventing unsorted greedy crowding.
- **Runtime Manifest Completeness**: Requires the `05-memory-runtime` normative manifest inventory to account for all 15 runtime contract modules without silent omissions.

## 4. Machine-Checkable Governance & 2026 Memory Evaluation Baseline
- **Authoritative Testing Entry (`12-testing-and-acceptance/`)**: Establishes the normative contract for Model-First architecture checks (declarative architecture graphs + formal invariant verification preventing Vacuous Pass), dual-layer fitness functions, and deterministic simulation testing (DST) for fault injection.
- **Fixed-Judge 2026 Five-Benchmark Suite**: Locks deterministic judge prompts/rubrics (preventing evaluator drift) across: **LoCoMo**, **LongMemEval**, **MemoryAgentBench** (selective forgetting), **Bemula** (anti-resurrection forgetting rate), and **LongMemEval-V2** (ultra-long trajectory evidence).

## 5. Falsifiable Verification Gates (`GATE-NFR-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-NFR-01` | End-to-end observability propagation | `100%` trace/span propagation of `correlation_id`, `causation_id`, `traceparent` and rejection codes. |
| `GATE-NFR-02` | Schema migration & rollback ledger | Forward/backward upgrade and fail-closed rollback pass with zero silent data loss. |
| `GATE-NFR-03` | Multi-tenant isolation & offboarding (`RT-16`) | `0` cross-tenant leakage under quota saturation; offboarding achieves `100%` physical erasure. |
| `GATE-NFR-04` | `NT-10` & `RTO`/`RPO` capacity baseline | Long-read write-ahead log, T2 purge latency, and crash recovery meet declared `RTO`/`RPO` thresholds (`I-22`). |
| `GATE-NFR-05` | Dual-speed compiler anti-defect guards | `0` TOCTOU stale-epoch commits, `0` post-recall filter violations, deterministic score-ordered budgeting. |
| `GATE-NFR-06` | 2026 5-benchmark & DST acceptance | Fixed-judge reproducibility across all 5 suites, zero Vacuous Pass, `100%` EN/zh-CN parity (`I-23`/`I-24`). |
