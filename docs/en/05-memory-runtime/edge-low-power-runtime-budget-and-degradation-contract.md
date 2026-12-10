---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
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
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: edge-low-power-runtime-budget-and-degradation-contract"
    canonical_scope_id: "memory-runtime/edge-low-power-runtime-budget-and-degradation-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "edge-low-power-runtime-budget-and-degradation-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/edge-low-power-runtime-budget-and-degradation-contract.md"
---

# Edge and Low-Power Runtime Budget and Degradation Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/edge-low-power-runtime-budget-and-degradation-contract.md](../../../05-memory-runtime/edge-low-power-runtime-budget-and-degradation-contract.md)
- Source revision: c9dc350065c45858f068366addcbc3c952fe22a9

## 1. Scope and Normative Authority

This normative contract resolves `SR18-05` by establishing three-tier local hardware resource profiles, a four-level OS-signal-driven thermal/memory degradation state machine with anti-flapping hysteresis, and a non-degradable security floor. Planned Stage-2 back-link anchors: `05-memory-runtime/runtime-overview.md` (§Memory Runtime Overview), `05-memory-runtime/runtime-scheduling.md` (§Memory Runtime Scheduling, §7. Candidate and Latency Budgets), and `05-memory-runtime/working-set-and-cache.md` (§Runtime Working Set and Cache, §13. Performance Budget).

## 2. Three-Tier Runtime Resource Profiles (`I-22`)

| Profile (`RuntimeResourceProfile`) | Host Class | RSS Budget (MB) | `security_gate_reserved_mb` | Working Set (MB) | Local Store Page Cache (MB) | MMap Cap (MB) | Max Concurrent Recalls | Candidate Cap |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `EDGE_CONSTRAINED` | 8 GB edge/mobile | `256` | `16` | `16` | `8` | `0` (`<= 32` opt-in) | `2` | `32` |
| `DESKTOP_BALANCED` | 16 GB desktop | `768` | `32` | `48` | `32` | `128` | `6` | `100` |
| `WORKSTATION_FULL` | `>= 32 GB` workstation | `2048` | `64` | `128` | `128` | `512` | `16` | `256` |

## 3. Four-Level Degradation State Machine and OS Signal Bindings

The runtime MUST bind `RuntimeDegradationLevel` transitions to native OS pressure signals: macOS (`ProcessInfo.ThermalState`, `isLowPowerModeEnabled`), Android (ADPF Thermal API, `lmkd`), and Linux (cgroup v2 PSI `memory`/`cpu`/`io`):

1. `L0: NOMINAL`: Full profile budgets enabled; lexical, neural encoder, and reranker paths active.
2. `L1: FAIR_THROTTLED`: Throttle background backfill/compaction and halve non-critical recall concurrency.
3. `L2: SERIOUS_LEXICAL_ONLY`: Release local neural encoder and reranker resident memory within `<= 5s`; serve bounded lexical-only recall.
4. `L3: CRITICAL_READONLY_MINIMAL`: Freeze non-essential cache fills and non-forget writes; serve minimal read-only metadata/lexical path while preserving mandatory forget writes.

### Hysteresis and Anti-Flapping Bounds

- Downgrade confirmation windows: `L0 -> L1` `5s`, `L1 -> L2` `3s`, `L2 -> L3` `0s` (immediate).
- Upgrade recovery soak windows: `L3 -> L2` `180s`, `L2 -> L1` `120s`, `L1 -> L0` `60s`.
- Transition rate cap: `max_transitions_per_10m = 4` (excluding emergency `0s` entry into `L3`).

## 4. Non-Degradable Security Floor (`I-13`, `I-20`)

1. `security_gate_reserved_mb` MUST be exclusively reserved and never reclaimed by caches, embeddings, or query buffers under any degradation level (`L0`-`L3`).
2. `I-13` Scope/`PermissionEpoch` checks, `I-20` `ForgetFence` enforcement, and active Forget writes MUST NEVER be skipped, deferred, or downgraded even in `L3: CRITICAL_READONLY_MINIMAL`.
3. If the security gate cannot allocate or verify within `security_gate_reserved_mb`, the runtime MUST fail closed with `ERR_SECURITY_GATE_UNAVAILABLE`.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR-EDGE-01` | Runtime enforces exact Section 2 memory, concurrency, and candidate caps for `EDGE_CONSTRAINED`, `DESKTOP_BALANCED`, and `WORKSTATION_FULL`. |
| `GATE-SR-EDGE-02` | OS thermal/memory signals (macOS, Android ADPF/`lmkd`, Linux cgroup v2 PSI) map deterministically to `L0`-`L3`. |
| `GATE-SR-EDGE-03` | Transition to `L2: SERIOUS_LEXICAL_ONLY` releases neural encoder and reranker memory within `<= 5s`. |
| `GATE-SR-EDGE-04` | Downgrade windows (`5s`/`3s`/`0s`), upgrade windows (`60s`/`120s`/`180s`), and `max_transitions_per_10m = 4` prevent oscillation. |
| `GATE-SR-EDGE-05` | `security_gate_reserved_mb` remains isolated under OOM/thermal stress; `I-13` Scope/`PermissionEpoch` and `I-20` `ForgetFence`/Forget writes stay 100% enforced in `L3`. |
| `GATE-SR-EDGE-06` | Security gate exhaustion or unavailability fails closed with `ERR_SECURITY_GATE_UNAVAILABLE` and 0 unauthorized reads. |
