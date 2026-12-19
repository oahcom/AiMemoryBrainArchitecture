---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
      last_verification_note: "Normative pure-architecture contract for Issue #3339 (SR15-05 end-to-end data-flow latency budgets, timeout propagation, and activation calibration hysteresis); runtime implementation and Owner ratification are tracked separately."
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
    canonical_status: Candidate
    canonical_scope: "SR15-05 end-to-end five-path latency budgets, clock-skew-immune timeout propagation, backpressure/degradation enums, and activation calibration hysteresis contract (Issue #3339)"
    canonical_scope_id: "memory-runtime/end-to-end-dataflow-latency-budget-and-activation-hysteresis"
    canonical_scope_keywords:
      - sr15-05
      - latency-budget
      - timeout-propagation
      - backpressure
      - activation-hysteresis
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/end-to-end-dataflow-latency-budget-and-activation-hysteresis-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/end-to-end-dataflow-latency-budget-and-activation-hysteresis-contract.md"
---

# SR15-05 End-to-End Data-Flow Latency Budget, Timeout Propagation, and Activation Hysteresis Contract

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [Normative source specification](../../../05-memory-runtime/end-to-end-dataflow-latency-budget-and-activation-hysteresis-contract.md)
- Source revision: be372f85d080b5760431ec50cf59e93b3dcdaba2
- Owners: Primary `Owner F` (Memory Runtime); Co-review `Owner A` (System Data Flows), `Owner G`, `Owner H`
- Invariants: `I-09` (observable degradation), `I-14` (explicit failure semantics); references `[SR15-04]` CoDel Server Tier (`10ms/100ms`) and `[SR15-01]` `SNAPSHOT_EXPIRED`
- Scope: Standalone pure-architecture contract closing Issue `#3339` (`SR15-05`) with zero path overlap against in-flight OPEN PRs touching `01-system-architecture/data-flows.md` or `05-memory-runtime/activation-policy-engine.md` (mirror sync and backlinks into those shared files are deferred to Stage 2 after overlapping PRs merge).

## 1. Five-Path Reference Profile Tier-1 Latency Budgets and Timeout Propagation

| Path | Reference Profile Tier-1 SLO (`TO_VALIDATE`) | Backpressure & Scheduling Rule |
|---|---|---|
| `Ingest Commit` | `p99 <= 60ms` | Bounded write admission; emits structured `BackpressureSignal` on overload. |
| `Interactive Recall` | `p99 <= 180ms` | Includes lexical/vector retrieval and rerank; degrades via `DegradationReason`. |
| `Activation Policy Eval` | `p99 <= 25ms` | Evaluates calibrated scorer and hysteresis state per turn. |
| `Forget Fence Propagation` | `p99 <= 500ms` | `P0_SAFETY_SYNC` MUST be exempt from backpressure drops. |
| `Background Compile` | Async non-blocking | Rate-limited by `[SR15-04]` CoDel Server Tier (`10ms/100ms`) and 4-state FSM. |

1. Cross-boundary calls MUST propagate relative `remaining_budget_ms` (gRPC Deadlines model), deduct local elapsed time per hop, and abort immediately when `remaining_budget_ms <= 0`; hops MUST NOT rely on absolute wall-clock deadlines.
2. Clients MUST enforce `retry_budget_ratio <= 0.10` (Google SRE cascading-failure guardrail) and MUST NOT amplify overload during backpressure.
3. Runtime components MUST emit only standard enum values: `BackpressureSignal` (`QUEUE_SOJOURN_EXCEEDED`, `STORAGE_WAL_PRESSURE`, `THERMAL_OR_MEMORY_CAP`, `CONCURRENCY_LIMIT_REACHED`) and `DegradationReason` (`DEADLINE_EXHAUSTED`, `VECTOR_INDEX_L3_FALLBACK`, `CACHE_BYPASS`, `POLICY_CALIBRATION_FALLBACK`, `SNAPSHOT_EXPIRED`, `READ_ONLY_DEGRADED`, `UPSTREAM_CANCELLED`).

## 2. Activation Policy Calibration and Asymmetric Hysteresis Deadband

1. Before promotion, every activation model or scorer MUST publish a `calibration_manifest` validated by offline Temperature Scaling with `ECE <= 0.05` and MUST satisfy the monotonic weight constraint `w_ent_exact > w_ent_fuzzy`.
2. Activation state transitions MUST enforce an asymmetric hysteresis deadband `tau_enter_now - tau_exit_now >= 0.08` and MUST require `2-3` consecutive turns below `tau_exit_now` before exiting `NOW` to `DEFER`.
3. Security revocation and forget signals MUST bypass the hysteresis hold with `0`-turn instant security override and MUST immediately exit `NOW`.

## 3. Falsifiable Load and Chaos CI Gates

| Gate ID | Verification Scenario | Mandatory Assertion |
|---|---|---|
| `Gate-SR15-05-A` | Inject `+-5s` wall-clock skew across multi-hop flow with `remaining_budget_ms = 50ms` | Downstream hops truncate 100% by relative budget unaffected by wall-clock skew; total retries `<= 10%`. |
| `Gate-SR15-05-B` | Replay 100 turns of `tau_enter_now +- 0.03` boundary noise; then inject security revocation | State oscillation flips decrease `>= 80%`; security revocation exits activation in `0` turns (current turn). |
| `Gate-SR15-05-C` | Validate `calibration_manifest` on reference dataset in CI | Merge MUST fail closed if `ECE > 0.05` or `w_ent_exact <= w_ent_fuzzy`. |
