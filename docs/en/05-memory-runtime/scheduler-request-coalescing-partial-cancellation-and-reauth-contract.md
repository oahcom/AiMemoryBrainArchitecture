# Runtime Scheduler Authorization-Safe Request Coalescing, Partial Cancellation, and Re-Authorization Contract (SR24-02)

- Source: [`05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md`](../../../05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md)
- Source revision: 3e29405e1c8e343b541b57b2401d698eb732e9b0

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3738` (`SR24-02`, Owner F; co-sign Owners D/G/H/I).
- **Stage 1 Scope**: Normative standalone contract governing scheduler-layer 8-tuple authorization-safe in-flight coalescing, reference-counted partial waiter cancellation with `ForgetFence` override, dual `ON_DEQUEUE` / `PRE_RESPONSE_COMMIT` re-authorization, and Metric cardinality / zero-side-channel log hygiene.
- **Explicit Non-Overlap**: Delegates cache-layer Singleflight/eviction to `SR19-03 (#3457)`, multi-tenant quotas/bulkheads to `SR20-04 (#3471)`, and pre-fanout budget reservation / 12-16 GB VRAM offload to `SR22-04 (#3527)`. Stage 2 back-links target `05-memory-runtime/runtime-scheduling.md`.
- **Governing Invariants**: `I-12`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated waiter caps, join windows, and abort SLAs are tagged `[TO_VALIDATE]`.

## 2. `coalescing_key_envelope` (8-Tuple Authorization-Safe Key)
1. **Eligibility**: Coalescing is permitted ONLY for `read_only: true` and `idempotent: true` recall requests (`I-16`).
2. **Mandatory 8-Tuple**: `principal_id`, `normalized_scope_digest` (sorted deduplicated SHA-256), `environment_ref`, `permission_epoch`, `forget_fence_generation`, `query_fingerprint`, `config_digest`, `consistency_fence`, canonicalized via RFC 8785 semantics into `coalescing_key_digest`. Any missing/unnormalized field MUST fail closed with `SCHED_COALESCING_KEY_INCOMPLETE`.
3. **Bounds**: `max_waiters_per_flight [TO_VALIDATE]` and `coalescing_join_window_ms [TO_VALIDATE]`.

## 3. `in_flight_flight_record` & `waiter_attachment` (Reference-Counted Cancellation & Forget Override)
1. **Waiter Detach Isolation**: Each shared slot holds an independent `flight_root_token` and atomic `active_waiter_count`. Single waiter cancellation/timeout detaches only that waiter (`DETACHED_CLIENT_CANCELLED`) and MUST NOT abort the shared flight while `active_waiter_count > 0`.
2. **Last-Waiter Cooperative Abort**: Only when `active_waiter_count == 0` does the scheduler remove the key and call `flight_root_token.cancel()`; new requests MUST NEVER silently overwrite active `P0/P1` interactive flights.
3. **Forget / Revocation Preemption**: Any `ForgetFence` advance or revocation transitions the flight to `KILLED_BY_FORGET_OVERRIDE`, evicts the key immediately, suppresses all waiters, and locks `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE` (`I-20`).

## 4. `reauth_checkpoints` & `telemetry_hygiene`
1. **Dual Re-Authorization**: Checkpoint 1 (`ON_DEQUEUE`) and Checkpoint 2 (`PRE_RESPONSE_COMMIT`, per waiter) re-verify live `permission_epoch` and `forget_fence_generation`. Unreachable Owner I/D MUST fail closed (`SCHED_AUTH_AUTHORITY_UNAVAILABLE`).
2. **Cardinality & Zero-Leak Hygiene**: Metric labels are strictly allowlisted to bounded enums (`request_class`, `scope_class`, `outcome_code`, `cancel_reason`, `reauth_checkpoint`, `coalesced_role`). High-cardinality IDs (`request_id`, `principal_id`, `session_id`, `scope_ref`, `coalescing_key_digest`) are Trace-only; logs/errors MUST NEVER emit raw Memory/Evidence text or `unauthorized_filtered_count` (`I-12`, `I-13`).

## 5. Normative Fail-Closed Error Codes
- `SCHED_COALESCING_KEY_INCOMPLETE` (`rejected`): Missing or unnormalized field in the 8-tuple key.
- `SCHED_COALESCING_CONTEXT_MISMATCH` (`rejected`): Waiter context disagrees with slot 8-tuple.
- `SCHED_COALESCING_WAITER_CAP_EXCEEDED` (`overloaded`): Waiters exceed `max_waiters_per_flight [TO_VALIDATE]`.
- `SCHED_WAITER_CANCELLED_DETACHED` (`cancelled`): Individual waiter detached without affecting peers.
- `SCHED_FLIGHT_ABORTED_NO_WAITERS` (`cancelled`): `active_waiter_count == 0` triggered cooperative abort; cache write blocked.
- `SCHED_REAUTH_DEQUEUE_DRIFT_DENIED` (`rejected`): Dequeue re-auth detected revocation/drift.
- `SCHED_REAUTH_PRE_RESPONSE_DENIED` (`rejected`): Per-waiter pre-response re-auth failed; zero count leakage.
- `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` (`cancelled`): In-flight/pre-response `ForgetFence` advance locked cache barrier.
- `SCHED_AUTH_AUTHORITY_UNAVAILABLE` (`unavailable`): Owner I/D authority unreachable -> fail-closed.

## 6. Verification Gates
- `GATE-SR24-02-01`: 8-tuple zero cross-principal/context sharing and `SCHED_COALESCING_KEY_INCOMPLETE` tests.
- `GATE-SR24-02-02`: Single-waiter detach isolation and last-waiter abort (`[TO_VALIDATE]` SLA, zero late cache backfill).
- `GATE-SR24-02-03`: In-flight `ForgetFence` override (`100%` `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED`, `0` cache writes).
- `GATE-SR24-02-04`: Dual `ON_DEQUEUE` / `PRE_RESPONSE_COMMIT` re-auth across queue revocation, in-flight revocation, and Owner I outage.
- `GATE-SR24-02-05`: Metric label allowlist (`otel.metric.overflow == 0`) and zero raw-text / zero `unauthorized_filtered_count` scan.
- `GATE-SR24-02-06`: Bilingual parity and `[TO_VALIDATE]` annotation compliance (`I-22`/`I-23`/`I-24`).
