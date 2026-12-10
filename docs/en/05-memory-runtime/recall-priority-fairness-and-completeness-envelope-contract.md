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
      last_verification_note: "Draft/Candidate Stage 1 EN mirror for Issue #3739 aligned to root blob d7dced53094022009f9df019922b6779705fdfb7 (including early-stop marginal-gain decision contract and GATE-SR24-03-07); Owner acceptance and executable verification remain pending."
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
    canonical_scope: "Normative design contract for recall priority P0..P3, DRR fairness, 5-step load shedding, early-stop marginal-gain decisioning, and unified completeness envelope (Issue #3739 / Wave SR24-03)"
    canonical_scope_id: "memory-runtime/recall-priority-fairness-completeness"
    canonical_scope_keywords:
      - recall-priority
      - fair-queueing
      - load-shedding
      - early-stop-marginal-gain
      - completeness-envelope
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md"
---

# Recall Priority Classification (P0..P3), Fair-Queueing Deficit Quantum, Early-Stop Marginal Gain & Truthful Completeness/Omission Envelope Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture contract; not final SSOT until merged and accepted by Owners F, D, G, H, and I)
- Source: [Normative source specification](../../../05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md)
- Source revision: d7dced53094022009f9df019922b6779705fdfb7
- Tracking issue: `#3739` (`Wave SR24-03`, Owner F; co-signers D / G / H / I)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `05-memory-runtime/runtime-scheduling.md` and `05-memory-runtime/runtime-overview.md` are deferred to a follow-up PR. Orthogonal to `SR16-06` (`#3378`), `SR19-04` (`#3458`), `SR20-04` (`#3471`), and `SR22-05` (`#3528`); aligns `completeness_verdict` and lag fields with `SR24-06`. Zero modifications to `crates/**`, `scripts/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.

## 1. Purpose, Invariants, and Ownership

This specification closes the `CANDIDATE`/`OPEN`/`TO_VALIDATE` contract gaps in `05-memory-runtime/runtime-scheduling.md` (§5 `L68-75`, §8 `L92-93`, §9 `L95-102`, §16 `L122-123`, §21 `L137-138`) by defining: (a) Brain-owned `recall_admission_classification` (`P0..P3`) with untrusted urgency clamping; (b) `scheduler_fairness_and_overload_contract` using DRR deficit queueing and a 5-step load-shedding ladder; (c) `early_stop_marginal_gain_contract` for bounded early-stop decisioning; and (d) `completeness_and_omission_envelope` unified with `SR24-06`.

- **Invariants enforced:**
  - `I-06`: Recall admission (`SchedulerLease`) is non-durable (`durability_semantics: NON_DURABLE_READ_ADMISSION`) and MUST NOT be conflated with durable Compiler event acceptance.
  - `I-12`: Caller-supplied `caller_urgency_hint` is untrusted and MUST NOT grant `P0` without an Owner I `p0_eligibility_grant`.
  - `I-13`: Overload responses and `retry_after_ms` MUST NOT disclose cross-tenant IDs, global queue depth, protected scopes, or unauthorized candidate counts.
  - `I-15`: `completeness_verdict` and dual-dimension lag fields (`cursor_lag_commits`, `estimated_lag_ms`) MUST remain strictly typed and consistent with `SR24-06`.
  - `I-20`: High priority MUST NOT relax Scope (`I-13`), `ForgetFence` (`I-20`), or evidence/consistency thresholds.

## 2. `recall_admission_classification` (`P0..P3` & Untrusted Urgency Clamping)

1. Priority classes (`P0` safety/decision-critical, `P1` interactive bounded, `P2` background refresh, `P3` authorized maintenance warmup) are strictly Brain policy-owned.
2. `P0` admission MUST carry a valid Owner I `p0_eligibility_grant`; otherwise the scheduler MUST clamp `effective_class <= P1` and record `downgrade_reason = UNTRUSTED_URGENCY_CLAMPED`.
3. Unauthorized `P3` warmup requests MUST fail closed with `ERR_RT_P3_WARMUP_UNAUTHORIZED`.
4. `security_relaxation_permitted: false` MUST hold unconditionally across all priority classes.

## 3. `scheduler_fairness_and_overload_contract` (DRR Fairness & 5-Step Load-Shedding Ladder)

1. The scheduler MUST maintain DRR deficit queues keyed by `(authenticated_principal, scope_partition_hash)` with `quantum_cost_units [TO_VALIDATE]`, `max_deficit_cap_units [TO_VALIDATE]`, `codel_target_sojourn_ms [TO_VALIDATE]`, and `p0_reserved_capacity_ratio [TO_VALIDATE]`; empty queues MUST reset deficit to zero to prevent credit hoarding.
2. Overload shedding MUST execute in strict 5-step order:
   `STEP_1_SHED_P3_WARMUP -> STEP_2_SHED_P2_BACKGROUND -> STEP_3_COALESCE_KEY_SAFE_REFRESH -> STEP_4_FAIR_SHARE_P1_NOISY_NEIGHBOR_THROTTLE -> STEP_5_TYPED_OVERLOAD_WITH_METADATA_FREE_RETRY_AFTER`.
3. Overload rejections (`ERR_RT_OVERLOADED_SHED`, `ERR_RT_FAIR_SHARE_THROTTLED`) MUST include jittered `retry_after_ms [TO_VALIDATE]` without leaking cross-tenant or global queue metadata.
4. Once `SchedulerLease` is issued, `silent_drop_permitted: false` MUST hold: every admitted request MUST reach an explicit terminal state (`ERR_RT_POST_ADMISSION_ABORTED` on unrecoverable internal fault).

## 4. `early_stop_marginal_gain_contract` (Early-Stop Marginal Gain Decision Contract)

1. Early-stop evaluation (`early_stop_policy`) is bounded by `min_required_channels_completed [TO_VALIDATE]`, `marginal_gain_floor_delta [TO_VALIDATE]`, `consecutive_low_gain_windows [TO_VALIDATE]`, and `stop_eval_overhead_cap_us [TO_VALIDATE]`; the scheduler MUST NOT trigger early stop before all mandatory authoritative channels for the active recall profile have completed or explicitly failed.
2. `early_stop_reason` MUST belong to the closed enum `{NONE_NATURAL_EXHAUSTION, MARGINAL_GAIN_BELOW_FLOOR, BUDGET_EXHAUSTED, DEADLINE_EXCEEDED, CHANNEL_FAULT_FAILOVER_BOUND}`; any unrecognized or omitted reason on a truncated execution MUST fail closed with `ERR_RT_ENVELOPE_INVARIANT_VIOLATION`.
3. Marginal gain computation MUST remain strictly orthogonal to `SR16-06` (`#3378`) retrieval/ranking internals and MUST NOT inspect cross-tenant statistics, suppressed `ForgetFence` (`I-20`) tombstones, or out-of-scope (`I-13`) candidates.
4. Whenever `early_stop_reason != NONE_NATURAL_EXHAUSTION`, the response MUST set `completeness_verdict != COMPLETE` (mapping `MARGINAL_GAIN_BELOW_FLOOR` and `BUDGET_EXHAUSTED` to `PARTIAL_BUDGET`, `DEADLINE_EXCEEDED` to `PARTIAL_DEADLINE`, and `CHANNEL_FAULT_FAILOVER_BOUND` to `PARTIAL_CHANNEL_FAILURE`) and MUST record every skipped or truncated channel in `omitted_channels[]`.
5. High priority (`P0`) MUST NOT disable `early_stop_reason` truthfulness reporting or relax `I-13` / `I-20` filtering during marginal-gain evaluation.

## 5. `completeness_and_omission_envelope` (Unified with `SR24-06`)

1. `completeness_verdict` MUST belong to the closed 6-state enum `{COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`.
2. Fail-closed security or authority failures (`ERR_RT_ADMISSION_AUTH_UNAVAILABLE`, `ERR_RT_FENCE_UNVERIFIABLE`, `ERR_RT_STRICT_WATERMARK_TIMEOUT`) MUST return typed error envelopes and MUST NOT be disguised as `PARTIAL_*`.
3. `top_k_filled_is_not_complete_enforced: true` MUST hold: whenever `omitted_channels[]`, `budget_exhausted_dimensions[]`, or `stale_channel_lags[]` (carrying `required_canonical_fence`, `observed_index_watermark`, `cursor_lag_commits`, `estimated_lag_ms`) is non-empty, or `early_stop_reason` is non-natural, emitting `COMPLETE` MUST fail closed (`ERR_RT_ENVELOPE_INVARIANT_VIOLATION`).

## 6. Fail-Closed Error Codes

| Error Code | Suggested H Mapping | Trigger Condition & Zero-Leak Action |
| --- | --- | --- |
| `ERR_RT_ADMISSION_AUTH_UNAVAILABLE` | `503` | Owner I auth/epoch unreachable -> bounded retry, no policy details |
| `ERR_RT_P3_WARMUP_UNAUTHORIZED` | `403` | Unauthorized `P3` cache warmup -> reject, no hit-rate leak |
| `ERR_RT_OVERLOADED_SHED` | `503` | Shedding Step 1/2/5 -> mandatory `retry_after_ms [TO_VALIDATE]`, zero cross-tenant metadata |
| `ERR_RT_FAIR_SHARE_THROTTLED` | `429` | Step 4 single-principal DRR overrun -> mandatory `retry_after_ms [TO_VALIDATE]` |
| `ERR_RT_POST_ADMISSION_ABORTED` | `503` | Unrecoverable fault after lease issued -> explicit terminal error, zero silent drop |
| `ERR_RT_FENCE_UNVERIFIABLE` | `503` | Cannot verify D/I fence before serialization -> fail-closed block |
| `ERR_RT_STRICT_WATERMARK_TIMEOUT` | `504`/`503` | `STRICT` request watermark lags past deadline -> fail-closed reject |
| `ERR_RT_ENVELOPE_INVARIANT_VIOLATION` | `500` | Attempt to emit `COMPLETE` with non-empty omissions/lags or non-natural `early_stop_reason` -> internal assertion block |

## 7. Falsifiable Acceptance Gates (`GATE-SR24-03-01..07`)

- `GATE-SR24-03-01`: Untrusted `P0` spoofing downgrade and anti-starvation gate (100% clamp on forged `CRITICAL`; zero starvation for valid `P0`).
- `GATE-SR24-03-02`: DRR cross-principal deficit fairness gate (10x noisy neighbor throttled first; compliant principals protected; empty-queue deficit reset).
- `GATE-SR24-03-03`: 5-step overload shedding order and black-box zero-metadata-leakage probe gate.
- `GATE-SR24-03-04`: Post-admission zero-silent-drop chaos gate (100% of leased requests reach an explicit terminal state).
- `GATE-SR24-03-05`: `top-k full != COMPLETE` and unified `CompletenessAndOmissionEnvelope` enum validation gate (aligned with `SR24-06`).
- `GATE-SR24-03-06`: Permission/`ForgetFence` invariance under high priority + bilingual parity gate (`I-20`/`I-22`/`I-23`/`I-24`).
- `GATE-SR24-03-07`: Early-stop marginal-gain decision & truthful omission gate (mandatory authoritative channels cannot be bypassed; `early_stop_reason` adheres to closed enum; `MARGINAL_GAIN_BELOW_FLOOR` never emits `COMPLETE`; zero `I-13`/`I-20` leakage in marginal-gain inputs).
