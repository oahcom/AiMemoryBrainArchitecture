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
      last_verification_note: "Draft/Candidate Stage 1 EN mirror for Issue #3738; Owner acceptance and executable verification remain pending."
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
    canonical_scope: "Normative design contract for scheduler authorization-safe coalescing, reference-counted partial cancellation, and dual re-authorization (Issue #3738 / Wave SR24-02)"
    canonical_scope_id: "memory-runtime/scheduler-coalescing-partial-cancel-reauth"
    canonical_scope_keywords:
      - runtime-scheduler
      - request-coalescing
      - partial-cancellation
      - re-authorization
      - telemetry-hygiene
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md"
---

# Runtime Scheduler Authorization-Safe In-Flight Request Coalescing, Reference-Counted Partial Cancellation & Re-Authorization Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture contract; not final SSOT until merged and accepted by Owners F, D, G, H, and I)
- Source: [Normative source specification](../../../05-memory-runtime/scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md)
- Source revision: 69f061d0d3ea4868dc55fcb49078392dc05f31b9
- Tracking issue: `#3738` (`Wave SR24-02`, Owner F; co-signers D / G / H / I)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `05-memory-runtime/runtime-scheduling.md` are deferred to a follow-up PR. Orthogonal to `SR19-03` (`#3457`), `SR20-04` (`#3471`), and `SR22-04` (`#3527`). Zero modifications to `crates/**`, `scripts/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.

## 1. Purpose, Invariants, and Ownership

This specification closes the field-level contract gaps in `05-memory-runtime/runtime-scheduling.md` (§10 `L104-105`, §12 `L110-111`, §14 `L116-117`, §17 `L125-126`, §22 `L141-142`) by defining: (a) the 8-tuple `coalescing_key_envelope`; (b) reference-counted `in_flight_flight_record` and `waiter_attachment` with `ForgetFence` preemption; and (c) dual `ON_DEQUEUE` / `PRE_RESPONSE_COMMIT` re-authorization checkpoints and telemetry cardinality/log hygiene.

- **Invariants enforced:**
  - `I-12`: Caller-supplied hints and coalesced keys MUST NOT bypass authenticated principal/policy evaluation.
  - `I-13`: Logs, metrics, and error envelopes MUST NOT leak raw Memory/Evidence payloads or unauthorized filtered counts.
  - `I-16`: Only `read_only: true` and `idempotent: true` recall requests MAY coalesce.
  - `I-20`: In-flight `ForgetFence` advancement or revocation MUST preemptively suppress results and lock `cache_write_barrier`.

## 2. `coalescing_key_envelope` (8-Tuple Authorization-Safe Key)

1. The scheduler MUST construct a coalescing key only when `read_only: true` and `idempotent: true`.
2. The key MUST bind all 8 mandatory fields (`principal_id`, `normalized_scope_digest`, `environment_ref`, `permission_epoch`, `forget_fence_generation`, `query_fingerprint`, `config_digest`, `consistency_fence`) via canonical JSON (RFC 8785 semantics) into `coalescing_key_digest`; any missing or unnormalized field MUST fail closed with `SCHED_COALESCING_KEY_INCOMPLETE`.
3. Shared slots MUST NOT mix authorization contexts (`SCHED_COALESCING_CONTEXT_MISMATCH`).
4. `max_waiters_per_flight [TO_VALIDATE]` and `coalescing_join_window_ms [TO_VALIDATE]` bound slot fan-in (`SCHED_COALESCING_WAITER_CAP_EXCEEDED`).

## 3. `in_flight_flight_record` & `waiter_attachment` (Reference-Counted Partial Cancellation & Forget Preemption)

1. Each shared flight slot MUST own an independent `flight_root_token` and atomic `active_waiter_count`.
2. A single waiter cancellation or timeout MUST execute `Waiter Detach` (`DETACHED_CLIENT_CANCELLED`, `SCHED_WAITER_CANCELLED_DETACHED`); while `active_waiter_count > 0`, the scheduler MUST NOT abort shared downstream execution.
3. Only when `active_waiter_count == 0` MUST the scheduler remove the coalescing key and call `flight_root_token.cancel()` (`SCHED_FLIGHT_ABORTED_NO_WAITERS`), preventing late results from populating caches.
4. A newer request MUST NOT silently supersede an active explicit interactive request (`P0`/`P1`).
5. **Forget / Revocation Preemption**: On `ForgetFence` advance or permission revocation, the slot MUST transition immediately to `KILLED_BY_FORGET_OVERRIDE`, detach the key, override graceful drain, return `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` to all waiters, and lock `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE`.

## 4. `reauth_checkpoints` & `telemetry_hygiene`

1. **Checkpoint 1 (`ON_DEQUEUE`)** and **Checkpoint 2 (`PRE_RESPONSE_COMMIT` per-waiter)** MUST re-verify current Owner I `permission_epoch` and Owner D `forget_fence_generation`.
2. If Owner I or Owner D is unreachable, the scheduler MUST fail closed (`SCHED_AUTH_AUTHORITY_UNAVAILABLE`) and MUST NOT fall back to cached or stale authorization.
3. Metric labels MUST be restricted to the low-cardinality enum allowlist (`request_class`, `scope_class`, `outcome_code`, `cancel_reason`, `reauth_checkpoint`, `coalesced_role`); `request_id`, `principal_id`, `session_id`, `scope_ref`, and `coalescing_key_digest` MUST NOT appear in metric labels (trace spans only).
4. Logs and error responses MUST NOT contain raw Memory/Evidence text or `unauthorized_filtered_count`.

## 5. Fail-Closed Error Codes

| Error Code | Typed Outcome | Trigger Condition & Action |
| --- | --- | --- |
| `SCHED_COALESCING_KEY_INCOMPLETE` | `rejected` | Any 8-tuple field missing/unnormalized -> deny coalescing |
| `SCHED_COALESCING_CONTEXT_MISMATCH` | `rejected` | Waiter context mismatches slot 8-tuple -> block sharing & alert |
| `SCHED_COALESCING_WAITER_CAP_EXCEEDED` | `overloaded` | Exceeds `max_waiters_per_flight [TO_VALIDATE]` -> bounded backoff |
| `SCHED_WAITER_CANCELLED_DETACHED` | `cancelled` | Single waiter detached; remaining active waiters continue |
| `SCHED_FLIGHT_ABORTED_NO_WAITERS` | `cancelled` | `active_waiter_count == 0` -> cancel flight tree, forbid cache fill |
| `SCHED_REAUTH_DEQUEUE_DRIFT_DENIED` | `rejected` | Dequeue checkpoint epoch/revocation drift -> deny execution |
| `SCHED_REAUTH_PRE_RESPONSE_DENIED` | `rejected` | Per-waiter pre-response reauth failed -> suppress with zero count leak |
| `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` | `cancelled` | In-flight `ForgetFence` advance -> preempt & lock cache write barrier |
| `SCHED_AUTH_AUTHORITY_UNAVAILABLE` | `unavailable` | Owner I/D unreachable -> fail closed |

## 6. Falsifiable Acceptance Gates (`GATE-SR24-02-01..06`)

- `GATE-SR24-02-01`: 8-tuple cross-principal/cross-context zero-sharing gate (any differing field isolates slot; missing field returns `SCHED_COALESCING_KEY_INCOMPLETE`).
- `GATE-SR24-02-02`: Single-waiter cancellation isolation and zero-waiter abort gate (W1 cancel spares W2/W3; 0 waiters aborts within `[TO_VALIDATE]` SLA with zero late cache fill).
- `GATE-SR24-02-03`: In-flight `ForgetFence` preemption and zero-cache-pollution gate (100% return `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED`; 0 cache writes).
- `GATE-SR24-02-04`: Dual dequeue and pre-response reauth enforcement gate (queued revocation, in-flight revocation, and unreachable Owner I).
- `GATE-SR24-02-05`: Metric cardinality allowlist and zero raw-content / zero unauthorized-count log scan gate (`otel.metric.overflow == 0`).
- `GATE-SR24-02-06`: Bilingual mirror parity and `[TO_VALIDATE]` annotation compliance gate (`I-22`/`I-23`/`I-24`).
