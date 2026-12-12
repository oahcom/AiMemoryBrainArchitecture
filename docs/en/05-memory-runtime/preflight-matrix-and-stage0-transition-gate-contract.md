---
document_metadata:
  steward: "Owner F (Memory Runtime)"
  domain: "memory-runtime"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3201 Part A (COG-20261209-05: 4x3 preflight matrix GATE-PF-01, Stage-0 transition throttling GATE-PF-02)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract convergence for #3201 Part A on release/2026-12-11; downstream Rust implementation and conformance tests remain unexecuted."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Runtime convergence SSOT for orthogonal 4x3 preflight decision matrix and Stage-0 zero-LLM transition throttling gate (#3201 Part A)"
    canonical_scope_id: "memory-runtime/preflight-matrix-stage0-transition-gate"
    canonical_scope_keywords:
      - "preflight-matrix"
      - "transition-throttling"
      - "stage0-gate"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md"
---
# Orthogonal 4×3 Preflight Decision Matrix and Stage-0 Transition Gate Contract
- Source: [Normative source specification](../../../05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md)
- Source revision: be10746f6f3faf6e9532edf4908ce496d6334ca5
> **Pure-Architecture Convergence SSOT (`05-memory-runtime`, Owner F, Part A of `#3201` / `COG-20261209-05`).** Converges `GATE-PF-01` and `GATE-PF-02` on `release/2026-12-11`. Docs-only contract: zero changes to `crates/**`, `scripts/ci/**`, or `.github/workflows/**`.
## 1. Authority Boundaries and Phase Scope (`#3201` Part A)
- **Owner F (`05-memory-runtime`)** owns runtime preflight enforcement and Stage-0 transition throttling; **Owner D (`03-memory-brain`)** owns `ForgetFenceGeneration`; **Owner I (`09-security-governance`)** owns `PermissionEpoch` and explicit policy/external-action authorization; **Owner H (`07-agent-integration` / `08-bmcp-protocol`)** owns Adapter capability tier attestation (`adapter-capability-tiers.md`). Linked invariants: `I-05`, `I-07`, `I-14`, `I-20`, `I-23`, `I-24`.
- **Split & Phase Scope:** Part A of `#3201` covers §2 (`GATE-PF-01`) and §3 (`GATE-PF-02`); paired Part B (`05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`) covers `ATTENTION-COST-001` §2.6 (`GATE-AC-01`) and read-only `SufficiencyReport` v2 (`GATE-MC-01`). Phase-B cross-document consistency sync (`GATE-AC-02`) is converged across `01-system-architecture/{ATTENTION-COST-001.{en,zh-CN},data-flows,component-interactions,system-overview}.md`, `05-memory-runtime/activation-policy-engine.md`, `06-memory-context/context-budget-and-sufficiency.md`, and `07-agent-integration/adapter-capability-tiers.{md,zh-CN.md}` (+ maintained bilingual mirrors); downstream executable acceptance (`NOT RUN`) remains mandatory before closing `#3201`.
## 2. Orthogonal 4×3 Preflight Decision Matrix (`#3201` / `GATE-PF-01`)
Action risk and Adapter capability tier are **strictly orthogonal axes**. No default-allow behavior is permitted when `action_risk_class`, `adapter_tier`, capability evidence, or `enforcement_guarantee` is missing, malformed, or unknown.
### 2.1 Independent Axes
- **`action_risk_class` (4 values):** `Read-Only-Internal`, `Reversible-Local`, `Policy-Sensitive`, `Irreversible-External`.
- **`adapter_tier` (3 values + bypassed sub-state):** `Tier-1` (Full inference boundary), `Tier-2` (`controlled_hook` vs. `bypassed`), `Tier-3` (Events and Active Recall).
- **`enforcement_guarantee` (closed enum):** `FULL_BOUNDARY`, `CONTROLLED_HOOK_ONLY`, `ADVISORY_ONLY`, `NONE`.
### 2.2 Exhaustive 12-Cell + Bypass/Unknown Preflight Matrix

| `action_risk_class` | `adapter_tier` | Required Preflight Checks | Permitted Execution | `enforcement_guarantee` | Fail-Closed Result on Failure / Prohibition |
|---|---|---|---|---|---|
| `Read-Only-Internal` | `Tier-1` | Scope + `PermissionEpoch` + `ForgetFence` | Allow with full boundary attestation | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Read-Only-Internal` | `Tier-2` (`controlled_hook`) | Scope + `PermissionEpoch` + `ForgetFence` + hook attestation | Allow on controlled hook | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Read-Only-Internal` | `Tier-3` | Scope + `PermissionEpoch` + `ForgetFence` | Allow as data-only Active Recall response | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-1` | Scope + `PermissionEpoch` + `ForgetFence` + rollback handle | Allow with full boundary attestation | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-2` (`controlled_hook`) | Scope + `PermissionEpoch` + `ForgetFence` + hook attestation + rollback handle | Allow on controlled hook only | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED` (if hook unverified) / `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-3` | Scope + `PermissionEpoch` + `ForgetFence` | Allow advisory proposal only (no proactive mutation) | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Policy-Sensitive` | `Tier-1` | Scope + I explicit policy grant + `PermissionEpoch` + `ForgetFence` + boundary attestation | Allow strictly inside attested Tier-1 boundary | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Policy-Sensitive` | `Tier-2` (`controlled_hook`) | Scope + I explicit policy grant + `PermissionEpoch` + `ForgetFence` + verified non-bypassed hook proof | Allow strictly when non-bypassed hook proof is verified | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED` (if bypassed or proof missing) / `FAIL_CLOSED_POLICY_DENIED` (Scope, I grant, or `PermissionEpoch` failure) / `STALE_FENCE` (`ForgetFence` stale or unverifiable) |
| `Policy-Sensitive` | `Tier-3` | Reject unconditionally at preflight | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Irreversible-External` | `Tier-1` | Scope + I explicit authorization + `PermissionEpoch` + `ForgetFence` + idempotency key + full boundary attestation | Allow strictly inside attested Tier-1 boundary | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Irreversible-External` | `Tier-2` (`controlled_hook`) | Scope + I explicit authorization + `PermissionEpoch` + `ForgetFence` + idempotency key + verified non-bypassed hook proof | Allow strictly when non-bypassed hook proof is verified | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED` (if bypassed or proof missing) / `FAIL_CLOSED_POLICY_DENIED` (Scope, I authorization, `PermissionEpoch`, or idempotency key failure) / `STALE_FENCE` (`ForgetFence` stale or unverifiable) |
| `Irreversible-External` | `Tier-3` | Reject unconditionally at preflight | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Read-Only-Internal` | `Tier-2` (`bypassed`) | Scope + `PermissionEpoch` + `ForgetFence` + bypass detection | Allow as advisory/data-only read (no hook-enforced boundary) | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-2` (`bypassed`) | Detect bypass or missing hook coverage proof | **PROHIBITED** (no unverified local mutation on bypassed hook) | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Policy-Sensitive` or `Irreversible-External` | `Tier-2` (`bypassed`) | Detect bypass or missing hook coverage proof | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| Any (or `Unknown`) | `Unknown` / missing capability or guarantee | Fail-closed capability verification | **PROHIBITED** (zero default-allow) | `NONE` | `FAIL_CLOSED_UNKNOWN_CAPABILITY` |

## 3. Stage-0 Zero-LLM Five-Class Transition Gate and Backoff Ledger (`#3201` / `GATE-PF-02`)
Before invoking any LLM or expensive retrieval/planning work, every runtime state transition **MUST** pass through the deterministic **Stage-0 Zero-LLM Transition Gate** (`0` LLM calls permitted in Stage 0).
### 3.1 Five Deterministic State-Transition Classes

| Class | Deterministic Eligibility Rule | LLM Invocation | Required Action |
|---|---|---|---|
| `NO_OP_EQUIVALENT` | `requested_state_digest == prior_state_digest` under unchanged Owner D `ForgetFenceGeneration` and unchanged Owner I `PermissionEpoch` (separate typed namespaces) | `0` (Forbidden) | Drop idempotently; record `DECISION_DROPPED_NOOP`. |
| `FAST_PATH_DETERMINISTIC` | Mechanical/metadata transition (e.g., cache eviction, heartbeat, watermark cursor update) with all hard gates satisfied | `0` (Forbidden) | Execute deterministically without slow-path budget. |
| `BOUNDED_THROTTLED` | Transition is valid in principle but key is currently inside an active `rejection_backoff` or `slow_path_band` cooldown window | `0` (Forbidden) | Defer/reject with deterministic `next_eligible_utc`; return `TRANSITION_THROTTLED`. |
| `SLOW_PATH_ELIGIBLE` | Material state delta passing hard gates, not retired, not in rejection backoff, and `slow_path_band` token available | Permitted downstream only | Admit to bounded slow path; charge `ATTENTION-COST-001` §2.6 ledger. |
| `HARD_REJECT_TERMINAL` | Violates `one_shot_retirement`, 4×3 preflight, Fence/Permission invariant, or malformed state | `0` (Forbidden) | Reject fail-closed; update ledger; return `TRANSITION_HARD_REJECTED`. |

### 3.2 Three Explicit Backoff Layers and Deterministic Configuration
**Configuration Authority (Owner F Runtime Policy Config):** Backoff parameters are frozen per session in an immutable Owner F runtime policy snapshot. Missing, malformed, or out-of-range values **MUST** fail closed as `HARD_REJECT_TERMINAL` (`reason_code: INVALID_THROTTLE_CONFIG`):
- `base_backoff_ms`: default `500`, bounds `[100, 10000]`
- `max_backoff_ms`: default `60000`, bounds `[base_backoff_ms, 300000]`
- `expiry_ttl_ms`: default `300000`, bounds `[max_backoff_ms, 3600000]`
- `window_duration_ms`: default `60000`, bounds `[1000, 3600000]`
- `max_slow_path_per_window`: default `4`, bounds `[1, 64]`
- `max_concurrent_slow_path`: default `1`, bounds `[1, 8]`
- `slow_path_lease_ttl_ms`: default `30000`, bounds `[1000, 300000]`

1. **`one_shot_retirement`:** Permanently retires a non-repeatable session-global transition key `retirement_key = (tenant_id, session_id, transition_key)` across all `task_id`s via a durable, authoritative `SessionOneShotRetirementRecord` store (while `TransitionThrottlingLedger` remains the per-task audit and throttling record keyed by `ledger_key = (tenant_id, session_id, task_id, transition_key)`). Before admitting any non-repeatable transition, Stage-0 **MUST** execute an atomic session-scope claim/check-and-set (unique-key insert or `CAS` on `retirement_version` at the session linearization point) against `SessionOneShotRetirementRecord(tenant_id, session_id, transition_key)`. If an active (`CLAIMED_IN_FLIGHT` or `RETIRED`) record exists or another concurrent task wins the atomic claim, the losing or subsequent attempt **MUST** classify as `HARD_REJECT_TERMINAL` (`reason_code: ONE_SHOT_TRANSITION_RETIRED`, `next_eligible_utc = null`) with zero downstream execution; if the global retirement store is unavailable or unverifiable, Stage-0 **MUST** fail closed as `HARD_REJECT_TERMINAL` (`reason_code: ONE_SHOT_RETIREMENT_STORE_UNAVAILABLE`). Per `03-memory-brain/forget-fence-operation-and-publication-gate.md` and `09-security-governance/principal-actor-and-authorization-contract.md`, `PermissionEpoch` (Owner I) and `ForgetFenceGeneration` (Owner D) are separate typed namespaces and **MUST NEVER** be combined into a scalar, numerically compared against each other, or substituted.
2. **`rejection_backoff`:** All Stage-0 timestamps (`evaluated_at_utc`, `last_rejection_utc`, `window_start_utc`, `next_eligible_utc`) are UTC RFC-3339 millisecond-precision instants mapped bijectively to integer **Unix epoch milliseconds (`int64`, UTC epoch `1970-01-01T00:00:00.000Z`)** for all arithmetic (`to_epoch_ms` / `from_epoch_ms`); `attempt_count`, `consecutive_rejections`, and `slow_path_window_count` increment via `saturating_add(1)` (never wrapping to `0`). Applies overflow-safe saturating exponential cooldown on consecutive rejections (`consecutive_rejections >= 1`): `shift = min(consecutive_rejections - 1, 31)`, `backoff_ms = u64(min(u128(max_backoff_ms), u128(base_backoff_ms) << shift))`, and `next_eligible_utc = from_epoch_ms(to_epoch_ms(last_rejection_utc) + backoff_ms)`. Attempts with `to_epoch_ms(evaluated_at_utc) < to_epoch_ms(next_eligible_utc)` **MUST** classify as `BOUNDED_THROTTLED` with zero LLM calls.
3. **`slow_path_band`:** Enforces a deterministic tumbling-window admission cap (`max_slow_path_per_window` and `max_concurrent_slow_path`) per `(session_id, task_id, window_duration_ms)` where `window_start_ms = (to_epoch_ms(evaluated_at_utc) // window_duration_ms) * window_duration_ms` (integer floor division) and `window_start_utc = from_epoch_ms(window_start_ms)`. Window-cap overflow sets `next_eligible_utc = from_epoch_ms(window_start_ms + window_duration_ms)`; concurrency-cap overflow sets `next_eligible_utc = from_epoch_ms(to_epoch_ms(evaluated_at_utc) + base_backoff_ms)`. Concurrency admission **MUST** execute through a single linearization point (serialized scope lock or atomic CAS) per `(session_id, task_id, window_duration_ms)` that atomically acquires a bounded slot reservation carrying a scope-monotonic `lease_fencing_token` (`uint64`) (`reservation_id`, `owner_worker_id`, `lease_fencing_token`, `acquired_at_utc`, `lease_expires_utc = from_epoch_ms(to_epoch_ms(acquired_at_utc) + slow_path_lease_ttl_ms)`), allows ownership-checked renewal only while unexpired (`to_epoch_ms(evaluated_at_utc) < to_epoch_ms(lease_expires_utc)`) with matching `(reservation_id, owner_worker_id, lease_fencing_token)`, enforces ownership-checked idempotent release without counter underflow, and atomically reclaims expired crash/abandoned-worker leases when `to_epoch_ms(evaluated_at_utc) >= to_epoch_ms(lease_expires_utc)` (invalidating the reclaimed `lease_fencing_token`, signalling cooperative cancellation to the timed-out worker, and emitting `SLOW_PATH_LEASE_RECLAIMED`). Every downstream slow-path dispatch and terminal commit **MUST** validate the active, unexpired `(reservation_id, owner_worker_id, lease_fencing_token)` at the linearization point; any resumed or stale worker presenting a reclaimed, expired, or superseded `lease_fencing_token` **MUST** fail closed with `STALE_SLOW_PATH_LEASE_REJECTED` with zero downstream side effects or counter mutation. Overflow attempts **MUST** classify as `BOUNDED_THROTTLED` (or fail closed with `ATTENTION_BUDGET_EXCEEDED` when budget ceiling is reached).
### 3.3 Transition Throttling Ledger Schema and Deterministic Expiry/Reset
Every Stage-0 evaluation **MUST** record or update a `TransitionThrottlingLedger` entry with required fields:
- `ledger_key`: canonical tuple `(tenant_id, session_id, task_id, transition_key)`; `prior_state` / `requested_state`: typed state enums + canonical digests
- `transition_class`: one of the 5 classes in §3.1; `reason_code`: deterministic `SCREAMING_SNAKE_CASE` code
- `attempt_count` (uint64), `consecutive_rejections` (uint32), `slow_path_window_count` (uint32), `active_slow_path_count` (uint32), `active_reservations[]` (`reservation_id`, `owner_worker_id`, `lease_fencing_token`, `acquired_at_utc`, `lease_expires_utc`), `last_reclaimed_fencing_token` (uint64); `window_start_utc` (RFC-3339), `window_duration_ms` (uint64), `last_rejection_utc` (RFC-3339 or `null`), `next_eligible_utc` (RFC-3339 or `null`)
- `decision`: `ADMIT_FAST` | `ADMIT_SLOW` | `DROP_NOOP` | `THROTTLE_DEFER` | `REJECT_TERMINAL`; `backoff_layer`: `NONE` | `ONE_SHOT_RETIREMENT` | `REJECTION_BACKOFF` | `SLOW_PATH_BAND`
- `retirement_trigger`: `POLICY_AUTH` | `FORGET_FENCE` | `TERMINAL_RULE` | `ONE_SHOT_COMPLETED` | `null`; `retired_at_permission_epoch`: Owner I `PermissionEpoch` or `null` (required iff `POLICY_AUTH`); `retired_at_forget_fence_generation`: Owner D `ForgetFenceGeneration` or `null` (required iff `FORGET_FENCE`); `audit_provenance_ref`: immutable request/trace correlation ID
- Durable authoritative `SessionOneShotRetirementRecord` (unique key `retirement_key = (tenant_id, session_id, transition_key)`): `state` (`CLAIMED_IN_FLIGHT` | `RETIRED` | `CLEARED`), `retirement_version` (`uint64`, monotonic CAS version), `claimed_by_task_id`, `retirement_trigger` (`POLICY_AUTH` | `FORGET_FENCE` | `TERMINAL_RULE` | `ONE_SHOT_COMPLETED`), `retired_at_permission_epoch` (Owner I `PermissionEpoch` or `null`, required iff `POLICY_AUTH`), `retired_at_forget_fence_generation` (Owner D `ForgetFenceGeneration` or `null`, required iff `FORGET_FENCE`), `retired_at_utc` (RFC-3339), `cleared_at_utc` (RFC-3339 or `null`), `clearance_audit_ref` (immutable receipt ID or `null`)
**Deterministic Expiry & Reset Rules:**
- `rejection_backoff` resets `consecutive_rejections = 0` and `last_rejection_utc = null` only upon a verified `ADMIT_FAST`/`ADMIT_SLOW` success or when `to_epoch_ms(evaluated_at_utc) >= to_epoch_ms(last_rejection_utc) + expiry_ttl_ms` without an intervening rejection.
- `slow_path_band` resets `slow_path_window_count = 0` deterministically when `to_epoch_ms(evaluated_at_utc) >= to_epoch_ms(window_start_utc) + window_duration_ms` and advances `window_start_utc = from_epoch_ms((to_epoch_ms(evaluated_at_utc) // window_duration_ms) * window_duration_ms)`.
- `one_shot_retirement` **MUST NOT** expire by wall-clock TTL alone and an unrelated epoch advance **MUST NOT** clear retirement. Clearance **MUST** atomically update `SessionOneShotRetirementRecord` via `CAS` on `retirement_version` (`state -> CLEARED`, recording `cleared_at_utc` and `clearance_audit_ref`) and emit a corresponding per-task audit entry in `TransitionThrottlingLedger`, strictly under the matching authority predicate for `retirement_trigger`: (a) `POLICY_AUTH` clears only when Owner I attests `current_permission_epoch` strictly supersedes `retired_at_permission_epoch` within the affected Owner I policy domain; (b) `FORGET_FENCE` clears only when Owner D attests `current_forget_fence_generation > retired_at_forget_fence_generation` within Owner D's fence namespace; (c) `TERMINAL_RULE` / `ONE_SHOT_COMPLETED` (or override of (a)/(b)) clears only via an **Owner I-authenticated operator reset** validated against the exact `(tenant_id, ScopeRef)` of `retirement_key` with an immutable audit receipt (`clearance_audit_ref` / `audit_provenance_ref`, authenticated principal ID, reason) per `I-13`; unauthenticated, unscoped, or unaudited resets fail closed as `HARD_REJECT_TERMINAL`. Cross-namespace epoch comparison is strictly forbidden.
## 4. Falsifiable Verification Matrix (`GATE-PF-01`, `GATE-PF-02`)
> **Execution Status (`Phase-A Docs-Only`):** Executable tests for `GATE-PF-01` and `GATE-PF-02` are **`NOT RUN`** here and remain mandatory downstream acceptance gates before closing `#3201`.

| Vector / Gate ID | Scenario / Input | Expected Deterministic Outcome |
|---|---|---|
| `GATE-PF-01` | All 12 `(action_risk_class x adapter_tier)` cells + bypassed Tier-2 + unknown capability | Exhaustive matrix match; Tier-3 & bypassed Tier-2 return `FAIL_CLOSED_UNSUPPORTED` / `NONE` for `Policy-Sensitive` and `Irreversible-External`; bypassed Tier-2 also returns `FAIL_CLOSED_UNSUPPORTED` / `NONE` for `Reversible-Local` and `ADVISORY_ONLY` for `Read-Only-Internal`; Tier-2 `controlled_hook` `Policy-Sensitive`/`Irreversible-External` distinguish capability/hook failure (`FAIL_CLOSED_UNSUPPORTED`), policy/scope/epoch/idempotency denial (`FAIL_CLOSED_POLICY_DENIED`), and stale/unverifiable fence (`STALE_FENCE`), with all three blocking execution; unknown fails closed with `FAIL_CLOSED_UNKNOWN_CAPABILITY`. |
| `GATE-PF-02` | Repeated transitions across 5 Stage-0 classes, sequential & concurrent cross-task one-shot attempts, and 3 backoff layers | `0` LLM calls in Stage 0; `one_shot_retirement` enforces atomic session-global `SessionOneShotRetirementRecord` CAS (at most one concurrent or sequential task claims `(tenant_id, session_id, transition_key)`, losing/subsequent tasks fail closed with `ONE_SHOT_TRANSITION_RETIRED`, unavailable store fails closed, and only authority-predicate or Owner I-authenticated CAS clearance unlocks reuse); `rejection_backoff` enforces exponential cooldown; `slow_path_band` caps window/concurrency admissions, reclaims expired leases (`SLOW_PATH_LEASE_RECLAIMED`), validates ownership-checked renewal/cancellation, and rejects resumed stale workers fail-closed (`STALE_SLOW_PATH_LEASE_REJECTED`). |
