# Recall Priority Classification, DRR Fair Queueing, and Truthful Completeness/Omission Envelope Contract (SR24-03)

- Source: [`05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md`](../../../05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md)
- Source revision: 1e53eaef33627b093d89a91bec3415ae22de8e92

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3739` (`SR24-03`, Owner F; co-sign Owners D/G/H/I).
- **Stage 1 Scope**: Normative standalone contract for Brain-exclusive `P0..P3` admission classification, Deficit Round-Robin (DRR) fair queueing with a 5-step overload shedding ladder, post-admission zero silent drop, and the truthful `CompletenessAndOmissionEnvelope`.
- **Explicit Non-Overlap & Cross-Contract Unification**: Delegates early-stop/query rewrite sandbox to `SR16-06 (#3378)`, fanout/graph/RRF to `SR19-04 (#3458)`, tenant bulkheads to `SR20-04 (#3471)`, and Ingress/Recall physical queue isolation to `SR22-05 (#3528)`. Shares the exact 6-state `completeness_verdict` enum and dual-lag fields (`cursor_lag_commits`, `estimated_lag_ms`) with `SR24-06 (#3742)`. Stage 2 back-links target `runtime-scheduling.md` and `runtime-overview.md`.
- **Governing Invariants**: `I-06`, `I-12`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated DRR quanta, CoDel sojourn targets, reserved capacity ratios, and `retry_after_ms` values are tagged `[TO_VALIDATE]`.

## 2. `recall_admission_classification` (Brain-Exclusive `P0..P3`)
1. **Untrusted Urgency Clamping**: `caller_urgency_hint` is untrusted (`I-12`). `P0` requires a valid Owner I `p0_eligibility_grant`; otherwise the scheduler MUST clamp to `effective_class <= P1` with `downgrade_reason = UNTRUSTED_URGENCY_CLAMPED`.
2. **Zero Security Relaxation**: `security_relaxation_permitted: false` — higher priority MUST NEVER weaken Scope (`I-13`), `ForgetFence` (`I-20`), or evidence/consistency gates.

## 3. `scheduler_fairness_and_overload_contract` (DRR & 5-Step Ladder)
1. **DRR Fair Queueing**: Maintained per `(authenticated_principal, scope_partition_hash)` with `quantum_cost_units [TO_VALIDATE]`, `max_deficit_cap_units [TO_VALIDATE]`, `codel_target_sojourn_ms [TO_VALIDATE]`, and `p0_reserved_capacity_ratio [TO_VALIDATE]`; deficit resets to `0` on empty queue.
2. **5-Step Shedding Order**: `STEP_1_SHED_P3_WARMUP -> STEP_2_SHED_P2_BACKGROUND -> STEP_3_COALESCE_KEY_SAFE_REFRESH -> STEP_4_FAIR_SHARE_P1_NOISY_NEIGHBOR_THROTTLE -> STEP_5_TYPED_OVERLOAD_WITH_METADATA_FREE_RETRY_AFTER`.
3. **Zero-Leak Retry & Non-Durable Admission**: Overload replies include jittered `retry_after_ms [TO_VALIDATE]` with zero cross-tenant principal/scope/global-queue-depth leakage. Once a `SchedulerLease` is issued, `silent_drop_permitted: false` and `durability_semantics: NON_DURABLE_READ_ADMISSION` (`I-06`).

## 4. `completeness_and_omission_envelope` (Unified with `SR24-06`)
1. **Closed 6-State Verdict**: `completeness_verdict` MUST be in `{COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`. Fail-closed security/authority faults return typed error envelopes, never `PARTIAL_*`.
2. **Anti-False-Complete Rule**: `top_k_filled_is_not_complete_enforced: true`. Whenever `omitted_channels[]`, `budget_exhausted_dimensions[]`, or `stale_channel_lags[]` (`required_canonical_fence`, `observed_index_watermark`, `cursor_lag_commits`, `estimated_lag_ms`) is non-empty, or `early_stop_reason` is non-natural, emitting `COMPLETE` is forbidden.

## 5. Normative Fail-Closed Error Codes
- `ERR_RT_ADMISSION_AUTH_UNAVAILABLE` (`503`): Owner I auth/epoch unreachable -> bounded retry, zero policy leak.
- `ERR_RT_P3_WARMUP_UNAUTHORIZED` (`403`): Unauthorized `P3` cache warmup -> reject, zero hit-rate leak.
- `ERR_RT_OVERLOADED_SHED` (`503`): Shed at Step 1/2/5 -> mandatory `retry_after_ms [TO_VALIDATE]`, zero cross-tenant metadata.
- `ERR_RT_FAIR_SHARE_THROTTLED` (`429`): Single principal exceeded DRR share (Step 4) -> mandatory `retry_after_ms [TO_VALIDATE]`.
- `ERR_RT_POST_ADMISSION_ABORTED` (`503`): Unrecoverable post-lease failure -> explicit terminal error, zero silent drop.
- `ERR_RT_FENCE_UNVERIFIABLE` (`503`): D/I fence unverifiable prior to serialization -> fail-closed.
- `ERR_RT_STRICT_WATERMARK_TIMEOUT` (`504`/`503`): `STRICT` request missed watermark deadline -> fail-closed.
- `ERR_RT_ENVELOPE_INVARIANT_VIOLATION` (`500`): Attempt to emit `COMPLETE` while omissions or lag exist.

## 6. Verification Gates
- `GATE-SR24-03-01`: Forged `P0` clamping (`100%` clamped) and legitimate `P0` zero-starvation tests.
- `GATE-SR24-03-02`: DRR fairness (10x noisy neighbor throttled first; deficit zeroed when empty).
- `GATE-SR24-03-03`: 5-step overload shedding order and black-box zero-metadata-leak probes.
- `GATE-SR24-03-04`: Post-admission zero silent-drop chaos tests (`100%` leased requests reach explicit terminal state).
- `GATE-SR24-03-05`: `top-k full != COMPLETE` and unified `CompletenessAndOmissionEnvelope` parity with `SR24-06`.
- `GATE-SR24-03-06`: Security/`ForgetFence` non-relaxation and bilingual parity (`I-20`/`I-22`/`I-23`/`I-24`).
