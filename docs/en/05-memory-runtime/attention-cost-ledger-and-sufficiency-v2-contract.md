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
        - "Issue #3201 Part B (COG-20261209-05: Runtime Attention-Cost Ledger GATE-AC-01/02, SufficiencyReport v2 GATE-MC-01)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract convergence for #3201 Part B on release/2026-12-11; downstream Rust implementation and conformance tests remain unexecuted."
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
    canonical_scope: "Runtime convergence SSOT for Owner F runtime attention-cost ledger and SufficiencyReport v2 read-only metacognitive contract (#3201 Part B)"
    canonical_scope_id: "memory-runtime/attention-cost-ledger-sufficiency-v2"
    canonical_scope_keywords:
      - "attention-cost-ledger"
      - "sufficiency-report-v2"
      - "metacognitive-readonly"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md"
---
# Runtime Attention-Cost Ledger and SufficiencyReport v2 Contract
- Source: [Normative source specification](../../../05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md)
- Source revision: cf7384df31e5854f52c3f044e4dffcc1f9ca3589
> **Pure-Architecture Convergence SSOT (`05-memory-runtime`, Owner F, Part B of `#3201` / `COG-20261209-05`).** Converges the Owner F Runtime Attention-Cost Ledger (§2, `GATE-AC-01`, `GATE-AC-02`) and `SufficiencyReport` v2 (`GATE-MC-01`) on `release/2026-12-11`. Docs-only contract: zero changes to `crates/**`, `scripts/ci/**`, or `.github/workflows/**`.
## 1. Authority Boundaries and Metacognitive Non-Overreach (`#3201` Part B)
- **Owner F (`05-memory-runtime`)** owns runtime attention-cost ledger accounting and runtime-side sufficiency projection; **Owner G (`06-memory-context`)** owns `ContextVersion` and `context-budget-and-sufficiency.md`; **Owner D (`03-memory-brain`)** owns `ForgetFenceGeneration` and Canonical Claims; **Owner I (`09-security-governance`)** owns `PermissionEpoch` and external-action authorization. Linked invariants: `I-05`, `I-07`, `I-14`, `I-20`, `I-23`, `I-24`.
- **Metacognitive Non-Overreach & Split Scope:** `SufficiencyReport` v2 outputs are strictly **read-only and advisory** and **MUST NOT** mutate Claims, promote facts, override D/I authority, or authorize external actions. Part B pairs with Part A (`preflight-matrix-and-stage0-transition-gate-contract.md`); full `#3201` closure requires Phase-B cross-document sync (`GATE-AC-02`) and downstream executable acceptance (`NOT RUN`).
## 2. Runtime Attention-Cost Ledger (`#3201` / `GATE-AC-01`, `GATE-AC-02`)
This section defines the Owner F normative runtime attention-cost ledger contract for memory-runtime transitions and actions, synchronized with `01-system-architecture/ATTENTION-COST-001.{en,zh-CN}.md` §2.6 (preserving EN/ZH semantic parity):
### 2.1 Mandatory Per-Transition / Per-Action Accounting Fields
Every admitted or rejected runtime transition/action **MUST** emit a structured §2 ledger record containing:
- `entry_id`, `timestamp_utc`, `session_id`, `task_id`, `transition_key`;
- `action_risk_class` (Part A §2.1) and `adapter_tier` (Part A §2.1);
- `gate_class` (Part A §3.1) and `backoff_layer` (Part A §3.2) for explicit attribution;
- `budget_unit`: literal `"attention_budget_units"` (canonical integer unit for all window-budget accounting);
- `compute_units` (uint64), `token_budget_spent` (uint64), `latency_ms` (uint64) (raw telemetry dimensions);
- `cost_policy_version` (`string`, or `null` strictly on `REJECTED_UNACCOUNTED` when the session cost policy is missing, unfrozen, or invalid): immutable non-empty UTF-8 config version ID of the active **Owner F Runtime Cost Policy Config** frozen per session (required non-empty for all `RESERVED_IN_FLIGHT`, `ACCOUNTED`, and `REJECTED_OVER_BUDGET` records; missing, negative, non-finite, all-zero, or out-of-range weights fail closed with `UNACCOUNTED_TRANSITION_REJECTED`). Default weights and permitted integer basis-point bounds (`10000 bp = 1.0`, at least one weight `> 0`): `w_compute_bp` default `10000` (`[1, 1000000]`), `w_token_bp` default `10000` (`[1, 1000000]`), `w_latency_bp` default `100` (`[0, 1000000]`);
- `estimated_cost` (`uint64` in `attention_budget_units`, or `null` strictly on `REJECTED_UNACCOUNTED` when valid server-authoritative cost inputs, policy weights, or non-overflowing arithmetic are unavailable): server-authoritative pre-admission upper-bound cost required non-null for all `RESERVED_IN_FLIGHT`, `ACCOUNTED`, and `REJECTED_OVER_BUDGET` records, computed exclusively by Owner F runtime from the frozen session weight triple `(w_compute_bp, w_token_bp, w_latency_bp)` using exact wide-integer (`uint128`) intermediate arithmetic with **zero intermediate saturation**: `raw_u128 = u128(compute_units_est) * u128(w_compute_bp) + u128(tokens_est) * u128(w_token_bp) + u128(latency_ms_est) * u128(w_latency_bp)` and `estimated_cost = ceil_div_u128(raw_u128, 10000)` (rounding strictly upward so cost is never underestimated; if required inputs/weights are missing or invalid, `raw_u128` overflows `uint128`, or `estimated_cost > uint64::MAX`, runtime **MUST** emit a `REJECTED_UNACCOUNTED` rejection ledger record with `estimated_cost = null`, `actual_cost = null`, and zero window-budget mutation, rejecting fail-closed with `UNACCOUNTED_TRANSITION_REJECTED`; client-supplied cost values **MUST** be ignored);
- `actual_cost` (`uint64` in `attention_budget_units`, or `null` strictly while `RESERVED_IN_FLIGHT` or on pre-admission `REJECTED_*`): server-authoritative committed cost required upon terminal settlement, computed deterministically from metered actual telemetry `(compute_units, token_budget_spent, latency_ms)` using the **exact same frozen session weight triple** `(w_compute_bp, w_token_bp, w_latency_bp)`: `actual_raw_u128 = u128(compute_units) * u128(w_compute_bp) + u128(token_budget_spent) * u128(w_token_bp) + u128(latency_ms) * u128(w_latency_bp)` and `actual_cost = ceil_div_u128(actual_raw_u128, 10000)` (if `actual_raw_u128` overflows `uint128` or `actual_cost > uint64::MAX`, runtime **MUST** reject fail-closed with `UNACCOUNTED_TRANSITION_REJECTED` with zero partial ledger mutation; client-supplied actual cost values **MUST** be ignored);
- `window_budget_ceiling` (uint64), `window_budget_spent` (uint64, cumulative committed actual cost within reservations plus active-reserved `attention_budget_units` in the current window), `window_overrun_debt` (`uint128`, strictly monotonic, non-decreasing, non-releasable exact overrun debt in `attention_budget_units` accrued via `checked_add_u128` whenever a non-preemptible step finishes with `actual_cost > reserved_total`; preserved immutably in closed historical windows after rollover while each new window starts at `0`), and `window_budget_remaining` (`uint64`, computed from exact `uint128` total `total_used_u128 = u128(window_budget_spent) + window_overrun_debt` as `0` whenever `total_used_u128 >= u128(window_budget_ceiling)`, else `u64(u128(window_budget_ceiling) - total_used_u128)`), satisfying `window_budget_spent <= window_budget_ceiling`;
- `accounting_status`: `RESERVED_IN_FLIGHT` | `ACCOUNTED` | `REJECTED_OVER_BUDGET` | `REJECTED_UNACCOUNTED`.
### 2.2 Fail-Closed Budget and Attribution Rules
1. **Zero Unaccounted Transitions & Missing Cost Fail-Closed:** Any transition lacking a valid §2 ledger entry, missing attribution to `(gate_class, backoff_layer)`, or lacking valid server-authoritative cost inputs / policy weights (including missing, negative, non-finite, or overflowing operands) **MUST** be rejected fail-closed with `UNACCOUNTED_TRANSITION_REJECTED`, emitting a `REJECTED_UNACCOUNTED` rejection ledger record with `estimated_cost = null` (whenever valid estimation cannot be computed), `cost_policy_version = null` (whenever the session policy config itself is missing/invalid), `actual_cost = null`, and zero mutation to `window_budget_spent` or `window_overrun_debt`.
2. **Bounded Budget Enforcement, Atomic Reservation & Monotonic Overrun Debt:** Every reservation has an immutable `(reservation_id, origin_window_id)` (`window_id = (window_start_utc, window_seq)`), maintains an immutable per-window slice ledger `reserved_slices: OrderedMap<window_id, uint64>` (`reserved_current = reserved_slices.get(current_window_id).unwrap_or(0)`, `reserved_prior_u128 = sum_{w < current_window_id} u128(reserved_slices[w])`), aggregates total reservation in exact `uint128` (`reserved_total_u128 = reserved_prior_u128 + u128(reserved_current)`, with **zero silent wrap/saturation**; if any admission or top-up would cause `reserved_total_u128 > uint64::MAX` or `checked_add` overflow on `reserved_current`/`window_budget_spent`, runtime **MUST** reject fail-closed with `UNACCOUNTED_TRANSITION_REJECTED` with zero partial slice mutation; otherwise `reserved_total: uint64 = u64(reserved_total_u128)`), and is settled at most once (duplicate terminal settlement is a strict idempotent no-op leaving every window's ledger unchanged). Admission **MUST** atomically check `checked_add_u128(checked_add_u128(u128(window_budget_spent), window_overrun_debt), u128(estimated_cost)) <= u128(window_budget_ceiling)` (via CAS or serialized window lock; any `uint128` overflow or excess **MUST** reject fail-closed with `ATTENTION_BUDGET_EXCEEDED` before slow-path retrieval/model execution; exact boundary `== window_budget_ceiling` is admitted), initializing `reserved_slices = {current_window_id: estimated_cost}` and `window_budget_spent' = window_budget_spent + estimated_cost`. Execution **MUST NOT** unconditionally exceed `reserved_total`: before any step requiring `needed_cost > reserved_total`, runtime **MUST** atomically reserve `delta = needed_cost - reserved_total` against `current_window_id` under both the `reserved_total_u128 <= uint64::MAX` aggregation check (`UNACCOUNTED_TRANSITION_REJECTED` on overflow) and the overflow-checked ceiling rule (`ATTENTION_BUDGET_EXCEEDED` if headroom is insufficient), updating `window_budget_spent' = window_budget_spent + delta` and `reserved_slices[current_window_id] += delta`. On window rollover (`W_k -> W_{k+1}`), `reserved_slices[W_k]` freezes as an **immutable closed-window slice** (contributing to `reserved_prior_u128`), and `reserved_slices[W_{k+1}]` starts at `0`. **Closed-Window Non-Refundable Finality:** once a window `w < current_window_id` closes, its ledger is immutable (`window_budget_spent(w)` is never retroactively decremented); closed-window slices still cover `actual_cost` within `reserved_total` to prevent double-charging in `current_window_id`, while any unconsumed portion of closed-window slices upon normal completion or pre-execution abort is explicitly classified as non-refundable `forfeited_closed_reservation(w)`. Terminal settlement transitions are strictly deterministic and preserve exact `uint128` per-window conservation across every window `w` (`u128(window_budget_spent(w)) + window_overrun_debt(w) == total_committed_actual_u128(w) + total_forfeited_closed_reservation_u128(w) + total_active_reserved_u128(w)`, where `total_forfeited_closed_reservation_u128(w) == 0` while `w` is open and closed windows retain immutable `window_budget_spent(w)` and `window_overrun_debt(w)`) without saturation loss, double-charging, or underflow: (a) on completion with `actual_cost <= reserved_total`, runtime allocates `actual_cost` deterministically in **ascending `window_id` FIFO order** across `reserved_slices` (`remaining = actual_cost`; for each `w` ascending, `alloc(w) = min(remaining, reserved_slices[w])`, `remaining -= alloc(w)`, adding `alloc(w)` to `total_committed_actual_u128(w)`): each closed window `w < current_window_id` records `forfeited(w) = reserved_slices[w] - alloc(w)` into `total_forfeited_closed_reservation_u128(w)` (without mutating closed-window `window_budget_spent(w)` or `window_overrun_debt(w)`), and `current_window_id` atomically releases strictly `release_current = reserved_current - alloc(current_window_id) == min(reserved_total - actual_cost, reserved_current)` from `current_window.window_budget_spent` (`window_budget_spent' = window_budget_spent - release_current`, leaving `window_overrun_debt` unchanged); (b) on pre-execution abort, runtime atomically releases strictly `reserved_current` from `current_window.window_budget_spent` (`0` if aborted after rollover with no current-window slice), classifies all closed-window slices `reserved_slices[w]` (`w < current_window_id`) as non-refundable `forfeited_closed_reservation` in their respective closed windows, and leaves `window_overrun_debt` unchanged; (c) if a non-preemptible metered step finishes with `actual_cost > reserved_total`, all slices in `reserved_slices` remain committed in their respective windows and **only the uncovered excess** `excess = actual_cost - reserved_total` is atomically charged via `checked_add_u128` to `current_window.window_overrun_debt` (if `checked_add_u128` overflows `uint128`, runtime **MUST** reject fail-closed with `UNACCOUNTED_TRANSITION_REJECTED`, apply zero partial mutation, and halt further window admissions), emitting `OVERRUN_DEBT_RECORDED` carrying `origin_window_id`. Because `window_budget_remaining` is always recomputed from exact `uint128` `u128(window_budget_spent) + window_overrun_debt` against `u128(window_budget_ceiling)`, releasing `release_current` never launders overrun debt and increases `window_budget_remaining` only if total committed + active-reserved + monotonic overrun debt falls strictly below `window_budget_ceiling`.
3. **Cross-Document Consistency (`GATE-AC-02`, Phase-A Definition / Phase-B Sync):** This contract locks the authoritative vocabulary (`action_risk_class`, `adapter_tier`, `enforcement_guarantee`, and §2 / `ATTENTION-COST-001` §2.6 ledger field names). Phase-B cross-doc sync has landed across `01-system-architecture/{ATTENTION-COST-001.{en,zh-CN},data-flows,component-interactions,system-overview}.md`, `05-memory-runtime/{preflight-matrix-and-stage0-transition-gate-contract,activation-policy-engine}.md`, `06-memory-context/context-budget-and-sufficiency.md`, and `07-agent-integration/adapter-capability-tiers.{md,zh-CN.md}` (+ maintained bilingual mirrors).
---
## 3. `SufficiencyReport` v2 Read-Only Metacognitive Contract (`#3201` / `GATE-MC-01`)
`SufficiencyReport` v2 (`schema_version: "2.0"`) extends `06-memory-context/context-budget-and-sufficiency.md` §6 / §9.4 with a shared read-only `metacognitive_signals` block produced by Runtime/Context collaboration.
### 3.1 Versioned Schema Structure
- `schema_version`: literal `"2.0"`
- `context_version_ref`, `requirement_profile_version`, `watermark_vector[]` (four-axis per-partition watermarks)
- `sufficiency_outcome`: `SUFFICIENT` | `CONDITIONALLY_SUFFICIENT` | `INSUFFICIENT` | `UNKNOWN`
- `metacognitive_signals`:
  - `gap_taxonomy[]`: array of typed gap descriptors (`gap_class`, `severity`, `detection_evidence`, `affected_dimension`, `policy_safe_summary`)
  - `parametric_confabulation_risk`: `{ score_bp: 0..=10000, normalized_score: 0.0..=1.0, band: LOW | MODERATE | HIGH | CRITICAL, uncertainty_state: MEASURED | INDETERMINATE }`
  - `advisory_epistemic_posture`: `GROUNDED_SUFFICIENT` | `GROUNDED_WITH_GAPS` | `CONTESTED_UNCERTAIN` | `INSUFFICIENT_ABSTAIN` | `UNKNOWN_FAIL_CLOSED`
  - `read_only_attestation`: literal `true` (enforces non-mutation / non-authorization invariant)
### 3.2 Seven Named `gap_taxonomy[]` Classes and Detection Evidence

| # | Gap Class | Mandatory Detection Evidence |
|---|---|---|
| 1 | `COVERAGE_OMISSION` | Required task/profile dimension absent from `WORKING_SET_RETURNED`. |
| 2 | `FRESHNESS_LAG` | One or more four-axis watermark components lag the requested freshness floor. |
| 3 | `FENCE_OR_AUTH_SUPPRESSION` | Policy-safe non-leaking indicator that D ForgetFence or I `PermissionEpoch` constrained visibility (MUST NOT disclose suppressed IDs, counts, or scores). |
| 4 | `CONFLICT_UNRESOLVED` | Two or more active Claims in scope carry unresolved contradiction markers. |
| 5 | `PROVENANCE_INCOMPLETE` | Missing, broken, or unverified canonical source/evidence lineage reference. |
| 6 | `CAPACITY_TRUNCATION` | Budget vector limit or `max_scan_docs` boundary prevented exhaustive evaluation. |
| 7 | `ENVIRONMENT_OR_SCOPE_MISMATCH` | Missing, stale, or mismatched `EnvironmentRef` / Scope binding. |

### 3.3 `parametric_confabulation_risk` Bands and Fail-Closed Uncertainty
- **Canonical Score & Bands:** `score_bp` (`0..=10000` integer basis points) is the canonical source of truth; `normalized_score` **MUST** equal `score_bp / 10000.0` (exact 4-decimal representation; any mismatch between `score_bp`, `normalized_score`, and `band` fails closed as `UNKNOWN_FAIL_CLOSED`). Bands: `LOW` (`[0.00, 0.25)` / `0..2499 bp`), `MODERATE` (`[0.25, 0.50)` / `2500..4999 bp`), `HIGH` (`[0.50, 0.75)` / `5000..7499 bp`), `CRITICAL` (`[0.75, 1.00]` / `7500..10000 bp`).
- **Fail-Closed Uncertainty:** If required inputs are missing or `uncertainty_state == INDETERMINATE`, runtime **MUST** emit `band = CRITICAL` (never defaulting to `0.0` / `LOW`) and set `advisory_epistemic_posture = UNKNOWN_FAIL_CLOSED`.
### 3.4 Read-Only Non-Overreach Invariant (`I-05, I-07, I-14, I-20, I-23, I-24`)
`SufficiencyReport` v2 and `advisory_epistemic_posture` **MUST NOT**:
1. mutate, retract, or create any Canonical Claim or MemoryVersion;
2. promote reported/inferred claims into verified facts;
3. override Owner D ForgetFence/lifecycle or Owner I `PermissionEpoch` authority;
4. authorize or execute any external action (action authorization belongs exclusively to preflight + Owner I policy).
---
## 4. Falsifiable Verification Matrix (`GATE-AC-01`, `GATE-AC-02`, `GATE-MC-01`)
> **Execution Status (`Phase-A Docs-Only`):** Executable tests for `GATE-AC-01`, `GATE-AC-02`, and `GATE-MC-01` are **`NOT RUN`** here and remain mandatory downstream acceptance gates before closing `#3201`.

| Vector / Gate ID | Scenario / Input | Expected Deterministic Outcome |
|---|---|---|
| `GATE-AC-01` | Budget boundary (`== ceiling` vs `+1`), concurrent reservation/top-up race, multi-window rollover (`reserved_slices`) + `reserved_total_u128 > uint64::MAX` overflow + exact/`actual_cost < reserved_prior_u128`/overrun/post-rollover-abort/duplicate settlement, missing/overflowing `uint128`/`uint64` cost input, or unaccounted transition | Exact-ceiling admission succeeds once; `+1`, losing concurrent racer, or insufficient top-up headroom fails closed with `ATTENTION_BUDGET_EXCEEDED`; missing/invalid cost inputs, missing attribution, or `reserved_total_u128 > uint64::MAX` aggregation overflow fail closed with `UNACCOUNTED_TRANSITION_REJECTED` (zero partial mutation); post-rollover abort releases only `reserved_current` and records closed-window slices as non-refundable `forfeited_closed_reservation`; normal settlement across >=2 closed windows (`W1 < W2 < W3`) with `actual_cost < reserved_prior_u128` allocates `actual_cost` in deterministic ascending `window_id` FIFO order (`alloc(w)` -> `total_committed_actual_u128(w)`, `reserved_slices[w] - alloc(w)` -> `total_forfeited_closed_reservation_u128(w)` for closed `w`) and releases `reserved_current`; non-preemptible overrun charges only `actual_cost - reserved_total` to exact `uint128` monotonic `window_overrun_debt` via `checked_add_u128` (preserving exact conservation across `uint64::MAX` boundary and failing closed with `UNACCOUNTED_TRANSITION_REJECTED` + zero partial mutation on `uint128` overflow, while preserving historical closed-window debt immutably); duplicate terminal settlement is a no-op leaving every window's ledger unchanged; exact `uint128` per-window conservation (`u128(window_budget_spent) + window_overrun_debt == total_committed_actual_u128 + total_forfeited_closed_reservation_u128 + total_active_reserved_u128`) holds with zero saturation loss, zero double-charging, and complete §2 ledger fields. |
| `GATE-AC-02` | Phase-A vocabulary lock & Phase-B cross-doc sync check (`SYNCED` — `ATTENTION-COST-001` §2.6 + `data-flows` / `component-interactions` / `system-overview` + `preflight-matrix` / `activation-policy-engine` / `context-budget-and-sufficiency` / `adapter-capability-tiers` + bilingual mirrors) | Enforces identical canonical risk/tier/guarantee/§2.6 ledger vocabulary across all in-scope architecture, runtime, context, and adapter documents (+ maintained EN/ZH-CN mirrors). |
| `GATE-MC-01` | `SufficiencyReport` v2 generation with missing evidence / mutation attempt | Validates all 7 `gap_taxonomy[]` classes, `[0.0, 1.0]` confabulation risk (indeterminate -> `CRITICAL`), `read_only_attestation == true`, and rejects any Claim mutation or external action authorization. |
