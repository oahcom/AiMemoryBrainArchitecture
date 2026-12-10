# Cross-Component 7-Axis Failure Isolation, Push-First/Bounded-Pull Telemetry, and A-DEV-01 Boundary Conformance Contract (CM19-06)

- Source: [`01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md`](../../../01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md)
- Source revision: ed4848233a01312bbdfcbe77869c37ad381685f1

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3766` (`CM19-06`, Owner A; co-sign Owners C/D/E/F/G/H/I).
- **Stage 1 Scope**: Formalizes `system-boundaries.md §6` (`SB-03`) Push-First + bounded Pull/Heartbeat telemetry liveness, `§9` 7-axis failure isolation & non-fabrication matrix, and `§10` + `A-DEV-01` declarative boundary acceptance vectors (`BA-01..BA-09`).
- **Explicit Non-Overlap**: Does not duplicate `CM16-05` (`#3494`), `CM16-06` (`#3495`), or `CM18-06` (`#3661`). Stage 2 back-links update `01-system-architecture/system-boundaries.md`, `01-system-architecture/system-overview.md`, and `01-system-architecture/component-interactions.md`.
- **Governing Invariants**: `I-01`, `I-03`, `I-06`, `I-07`, `I-10`, `I-12`, `I-13`, `I-15`, `I-16`, `I-17`, `I-18`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All pull rate, burst, backoff, heartbeat interval/timeout, and max payload byte ceilings are tagged `[TO_VALIDATE]` (`I-22`).

## 2. `BoundedTelemetryPushPullLivenessContract` (Closing `§6` & `SB-03`)
1. **Push-First & Strictly Bounded Secondary Pull**:
   - Primary channel is `push_first`; secondary `bounded_pull_and_heartbeat` is restricted to `liveness_probe`, `sequence_gap_reconciliation`, and `reconnect_applied_version_sync` under `max_pull_rate_per_min [TO_VALIDATE]`, `pull_burst_limit [TO_VALIDATE]`, `heartbeat_timeout_ms [TO_VALIDATE]`, and `max_pull_payload_bytes [TO_VALIDATE]`.
2. **Allowlist & Anti-Introspection Denylist**:
   - Enforces explicit `allowed_pull_fields[]` and `forbidden_introspection_fields[]` (`hidden_chain_of_thought`, `raw_reasoning_tokens`, `private_agent_heap`, `raw_model_kv_cache`, `secret_credentials_or_tokens`). Any unauthorized field request fails closed immediately (`ERR_CM19_06_INTROSPECTION_FORBIDDEN`).
3. **Monotonic Stream Sequencing**:
   - Strictly monotonic `stream_seq`: out-of-order stale packets are tagged `OUT_OF_ORDER_IGNORED` (never overwriting newer state), gaps are tagged `GAP_INCOMPLETE`, and timeouts expose `HEARTBEAT_STALE` / `ENVIRONMENT_OBSERVATION_STALE`.

## 3. `SevenAxisFailureIsolationMatrixContract` (Closing `§9`)
- Covers all 7 failure axes (`AXIS-01-LLM`, `AXIS-02-COMPILER`, `AXIS-03-INDEX-CACHE`, `AXIS-04-AGENT-ADAPTER`, `AXIS-05-ENV-ADAPTER`, `AXIS-06-SKILL-LIBRARY`, `AXIS-07-GOVERNANCE`) with explicit `owner`, `allowed_degradation`, `forbidden_cascade`, `non_fabrication_invariant`, and `fail_closed_mandatory`:
  - `AXIS-01-LLM` / `AXIS-02-COMPILER`: synchronous Event Ingress persistence MUST remain 100% unblocked with zero accepted-event loss.
  - `AXIS-03-INDEX-CACHE`: fail-closed mandatory whenever lagging behind `ForgetFence` or `PermissionEpoch`.
  - `AXIS-04-AGENT-ADAPTER` / `AXIS-05-ENV-ADAPTER`: disconnect exposes `ENVIRONMENT_OBSERVATION_STALE` with zero fabricated fresh state; `live_freshness_required=true` fails closed with `ERR_CM19_06_ENV_STATE_STALE`.
  - `AXIS-06-SKILL-LIBRARY`: outage MUST NOT cascade to Canonical Read/Write or Retrieval (`I-01`/`I-03`).
  - `AXIS-07-GOVERNANCE`: `fail_closed_mandatory: true`, `allowed_degradation: []` (`ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`).

## 4. `BoundaryAcceptanceAndADEV01ConformanceContract` (`BA-01..BA-09`)
- Declarative positive/negative conformance vectors `BA-01..BA-09` map 1-to-1 to `system-boundaries.md §10 #1–#9` (direct Canonical write denial, no prospective-to-outcome promotion, `I-12` data non-elevation, multi-environment isolation, Context edits non-mutating Canonical, explicit `Applied` ACK, Skill non-execution boundary, Governance fail-closed, and LLM/Compiler non-blocking Event persistence), closing the specification-layer `A-DEV-01` responsibility matrix across Owners `A–I` (physical module symbol mapping remains tracked under `A-OPEN-01`).

## 5. Fail-Closed Error Codes and Falsifiable Gates
- **Error Codes**: `ERR_CM19_06_INTROSPECTION_FORBIDDEN`, `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`, `ERR_CM19_06_ENV_STATE_STALE`, `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED`, `ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED`, `ERR_CM19_06_UNTRUSTED_DATA_ELEVATION`, `ERR_CM19_06_ENV_ISOLATION_VIOLATION`, `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`.
- **Gates**:
  - `GATE-CM19-06-01`: Denylisted/non-allowlisted pull fields or `max_pull_rate_per_min` breaches 100% fail closed with audit logging.
  - `GATE-CM19-06-02`: Chaos outage of LLM & Memory Compiler leaves synchronous Event Ingress persistence 100% unblocked with zero accepted-event loss.
  - `GATE-CM19-06-03`: Environment Adapter outage beyond `heartbeat_timeout_ms` exposes `ENVIRONMENT_OBSERVATION_STALE` 100% with zero fabricated state; `live_freshness_required=true` returns `ERR_CM19_06_ENV_STATE_STALE` 100%.
  - `GATE-CM19-06-04`: Skill Library outage leaves Canonical Read/Write & Retrieval 100% available with zero auto-execution; Governance outage fails closed 100% on protected operations.
  - `GATE-CM19-06-05`: All 9 `BA-01..BA-09` positive/negative vectors pass 100% with zero Owner `A–I` mapping drift.
  - `GATE-CM19-06-06`: Bilingual `docs/{en,zh-CN}/` mirror parity (`I-23`/`I-24`) and `[TO_VALIDATE]` rate/heartbeat bounds (`I-22`).
