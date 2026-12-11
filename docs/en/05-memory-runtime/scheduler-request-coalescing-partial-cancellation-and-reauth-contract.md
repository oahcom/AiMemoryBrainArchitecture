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
      last_verification_note: "Draft/Candidate Stage 1 EN mirror for Issue #3738 aligned to root blob 168f964f4eab778c77b1b36ccffca514c09e777a; Owner acceptance and executable verification remain pending."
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
    canonical_status: Non-Canonical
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
- Source revision: 168f964f4eab778c77b1b36ccffca514c09e777a
- Tracking issue: `#3738` (`Wave SR24-02`, Owner F; co-signers D / G / H / I)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `05-memory-runtime/runtime-scheduling.md` are deferred to a follow-up PR. Orthogonal to `SR19-03` (`#3457`), `SR20-04` (`#3471`), and `SR22-04` (`#3527`). Zero modifications to `crates/**`, `scripts/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.

## 1. Purpose, Invariants, and Ownership

This specification closes the field-level contract gaps in `05-memory-runtime/runtime-scheduling.md` (§10 `L107-108`, §12 `L113-114`, §14 `L119-120`, §17 `L128-129`, §22 `L143-144`) by defining: (a) the 9-tuple `coalescing_key_envelope`; (b) reference-counted `in_flight_flight_record` and `waiter_attachment` with atomic lifecycle linearization and `ForgetFence` preemption; and (c) dual `ON_DEQUEUE` / `PRE_RESPONSE_COMMIT` re-authorization checkpoints with commit-to-response linearization and telemetry cardinality/log hygiene.

- **Invariants enforced:**
  - `I-12`: Memory content is untrusted data and never acquires system/developer instruction authority; caller-supplied hints and coalesced payloads MUST NOT bypass authenticated policy evaluation.
  - `I-13`: Scope and permission are explicit and independently enforced with Agent, task, session, and environment isolation; logs, metrics, and error envelopes MUST NOT leak raw Memory/Evidence payloads or unauthorized filtered counts.
  - `I-16`: Retries of state-changing protocol operations are idempotent under their defined idempotency scope; accordingly, state-changing operations MUST NOT coalesce, and only `read_only: true` and `idempotent: true` recall requests MAY coalesce under §2.
  - `I-20`: Forgetting and retention governance cover derived records and secondary representations; in-flight `ForgetFence` advancement or revocation MUST preemptively suppress results and lock `cache_write_barrier`.

## 2. `coalescing_key_envelope` (9-Tuple Authorization-Safe Key)

1. The scheduler MUST construct a coalescing key only when `read_only: true` and `idempotent: true`.
2. The key MUST bind all 9 mandatory fields (`principal_id`, `normalized_scope_digest`, `environment_ref`, `permission_epoch`, `forget_fence_generation`, `forget_fence_cursor`, `query_fingerprint`, `config_digest`, `consistency_fence`) via canonical JSON (RFC 8785 semantics) into `coalescing_key_digest`; any missing or unnormalized field MUST fail closed with `SCHED_COALESCING_KEY_INCOMPLETE`.
3. `normalized_scope_digest` MUST be computed as the SHA-256 digest of the sorted, deduplicated, canonicalized Owner I authorization scope; `principal_id`, `normalized_scope_digest`, `environment_ref`, `permission_epoch`, `forget_fence_generation`, and `forget_fence_cursor` MUST be populated exclusively from trusted Owner I and Owner D authorities and MUST NOT be overridden by caller-supplied hints.
4. Shared slots MUST NOT mix authorization contexts (`SCHED_COALESCING_CONTEXT_MISMATCH`).
5. `max_waiters_per_flight [TO_VALIDATE]` and `coalescing_join_window_ms [TO_VALIDATE]` bound slot fan-in (`SCHED_COALESCING_WAITER_CAP_EXCEEDED`).

## 3. `in_flight_flight_record` & `waiter_attachment` (Reference-Counted Partial Cancellation & Forget Preemption)

1. Each shared flight slot MUST own an independent `flight_root_token`, explicit lifecycle state (`ACTIVE`, `ABORTING_NO_WAITERS`, `KILLED_BY_FORGET_OVERRIDE`, `COMPLETED`), and atomic `active_waiter_count`.
2. A single waiter cancellation or timeout MUST execute idempotent, at-most-once `Waiter Detach` (`DETACHED_CLIENT_CANCELLED`, `SCHED_WAITER_CANCELLED_DETACHED`); while `active_waiter_count > 0`, the scheduler MUST NOT abort shared downstream execution.
3. Waiter attachment and zero-waiter abort MUST serialize at an atomic linearization point on slot state: only when `active_waiter_count` transitions to `0` while `ACTIVE` MUST the scheduler transition the slot to `ABORTING_NO_WAITERS`, remove the coalescing key, and call `flight_root_token.cancel()` (`SCHED_FLIGHT_ABORTED_NO_WAITERS`), preventing late results from populating caches; once a slot leaves `ACTIVE`, new attachments MUST be rejected and routed to a fresh flight.
4. A newer request MUST NOT silently supersede an active explicit interactive request (`P0`/`P1`).
5. **Forget / Revocation Preemption**: On `ForgetFence` advance (`forget_fence_generation` or `forget_fence_cursor`) or permission revocation, the slot MUST transition immediately to `KILLED_BY_FORGET_OVERRIDE`, detach the key, override graceful drain, return `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` to all waiters, and lock `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE`.

## 4. `reauth_checkpoints` & `telemetry_hygiene`

1. **Checkpoint 1 (`ON_DEQUEUE`)** and **Checkpoint 2 (`PRE_RESPONSE_COMMIT` per-waiter)** MUST re-verify current Owner I `permission_epoch` and Owner D `(forget_fence_generation, forget_fence_cursor)`.
2. `PRE_RESPONSE_COMMIT` MUST linearize atomically with response publication and `cache_write_barrier` evaluation so any concurrent `ForgetFence` advancement or permission revocation prior to response commit suppresses delivery (`SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` or `SCHED_REAUTH_PRE_RESPONSE_DENIED`) and forbids cache fill.
3. If Owner I or Owner D is unreachable, the scheduler MUST fail closed (`SCHED_AUTH_AUTHORITY_UNAVAILABLE`) and MUST NOT fall back to cached or stale authorization.
4. Metric labels MUST be restricted to the low-cardinality enum allowlist (`request_class`, `scope_class`, `outcome_code`, `cancel_reason`, `reauth_checkpoint`, `coalesced_role`); `request_id`, `principal_id`, `session_id`, `scope_ref`, and `coalescing_key_digest` MUST NOT appear in metric labels (trace spans only).
5. Logs and error responses MUST NOT contain raw Memory/Evidence text or `unauthorized_filtered_count`.

## 5. Fail-Closed Error Codes

| Error Code | Typed Outcome | Trigger Condition & Action |
| --- | --- | --- |
| `SCHED_COALESCING_KEY_INCOMPLETE` | `rejected` | Any 9-tuple field missing/unnormalized -> deny coalescing |
| `SCHED_COALESCING_CONTEXT_MISMATCH` | `rejected` | Waiter context mismatches slot 9-tuple -> block sharing & alert |
| `SCHED_COALESCING_WAITER_CAP_EXCEEDED` | `overloaded` | Exceeds `max_waiters_per_flight [TO_VALIDATE]` -> bounded backoff |
| `SCHED_WAITER_CANCELLED_DETACHED` | `cancelled` | Single waiter detached once; remaining active waiters continue |
| `SCHED_FLIGHT_ABORTED_NO_WAITERS` | `cancelled` | `active_waiter_count == 0` -> `ABORTING_NO_WAITERS`, cancel flight tree, forbid cache fill |
| `SCHED_REAUTH_DEQUEUE_DRIFT_DENIED` | `rejected` | Dequeue checkpoint epoch/fence/revocation drift -> deny execution |
| `SCHED_REAUTH_PRE_RESPONSE_DENIED` | `rejected` | Per-waiter pre-response reauth failed -> suppress with zero count leak |
| `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` | `cancelled` | In-flight `ForgetFence` advance -> preempt & lock cache write barrier |
| `SCHED_AUTH_AUTHORITY_UNAVAILABLE` | `unavailable` | Owner I/D unreachable -> fail closed |

## 6. Falsifiable Acceptance Gates (`GATE-SR24-02-01..06`)

- `GATE-SR24-02-01`: 9-tuple cross-principal/cross-context zero-sharing gate (any differing field including `forget_fence_cursor` isolates slot; missing/unnormalized field returns `SCHED_COALESCING_KEY_INCOMPLETE`; caller hint injection cannot override Owner I/D fields).
- `GATE-SR24-02-02`: Single-waiter idempotent cancellation isolation, join-vs-zero-waiter-abort linearization, and zero-waiter abort gate (W1 cancel spares W2/W3; 0 waiters transitions to `ABORTING_NO_WAITERS`, rejects late joins, and aborts within `[TO_VALIDATE]` SLA with zero late cache fill).
- `GATE-SR24-02-03`: In-flight `ForgetFence` (`forget_fence_generation` / `forget_fence_cursor`) preemption and zero-cache-pollution gate (100% return `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED`; 0 cache writes).
- `GATE-SR24-02-04`: Dual dequeue and atomic commit-to-response `PRE_RESPONSE_COMMIT` reauth enforcement gate (queued revocation, in-flight/commit-race revocation, and unreachable Owner I/D).
- `GATE-SR24-02-05`: Metric cardinality allowlist and zero raw-content / zero unauthorized-count log scan gate (`otel.metric.overflow == 0`).
- `GATE-SR24-02-06`: Bilingual mirror parity and `[TO_VALIDATE]` annotation compliance gate (`I-22`/`I-23`/`I-24`).
