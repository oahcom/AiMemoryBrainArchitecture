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
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md"
---

- Source: [05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md](../../../05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md)
- Source revision: 1abc840393019ec103d109b4c2761debd170b920

# Recall Priority Classification (P0..P3), Fair-Queueing Deficit Quantum, Early-Stop Marginal Gain & Truthful Completeness/Omission Envelope Contract (Wave SR24-03)

## 1. Scope, Ownership, Authority Boundaries, Invariants & Non-Overlap

- **Scope**: Closes `#3739` (`Wave SR24-03`) by freezing the field-level Memory Runtime specification for Brain-owned Recall priority classification (`P0..P3`), Weighted Deficit Round-Robin (WDRR) fair-queueing and 5-step overload shedding, deterministic early-stop marginal-gain termination, and the truthful `CompletenessAndOmissionEnvelope`. All uncalibrated numeric thresholds are explicitly tagged `[TO_VALIDATE]` (`I-22`).
- **Owners & Co-Signers**:
  - Primary Owner: `Owner F` (Memory Runtime).
  - Co-Signers: `Owner D` (Canonical Store & sole logical `ForgetFenceGeneration`/`ForgetFenceCursor` issuer), `Owner G` (Context Engine consumer of `CompletenessAndOmissionEnvelope`), `Owner H` (BMCP wire/HTTP error mapping & `Retry-After` transport), and `Owner I` (Identity, Scope, `PermissionEpoch`, `p0_eligibility_grant`, `p0_partial_envelope_authorization_grant`, and `P3` warmup authorization).
- **Typed Authority Boundaries**:
  - `Owner D` is the sole authority for `CanonicalCommitCursor`, `ForgetFenceGeneration`, and `ForgetFenceCursor`.
  - `Owner I` is the sole authority for authenticated principal resolution, Scope resolution, `PermissionEpoch`, revocation, `p0_eligibility_grant`, `p0_partial_envelope_authorization_grant`, and `p3_warmup_authorization_grant`.
  - `Owner F` consumes D/I authority and maintains only runtime-local `IndexWatermark` and `runtime-local invalidation generation`. `Owner G` alone owns `ContextVersion`.
  - Cross-type or cross-authority comparison, conversion, increment, or substitution MUST NOT occur.
- **Zero-Overlap Delegation Boundaries**:
  - `SR16-06 (#3378)`: owns early-stop/query-rewrite sandbox execution and loop guardrails; this contract owns runtime scheduler marginal-gain stopping criteria and truthful completeness reporting.
  - `SR19-04 (#3458)`: owns multi-channel fan-out, graph traversal budgets, and `RRF_V1`/calibrated fusion; this contract consumes `SR19-04` fused scores into its own versioned `[0.0, 1.0]` normalization domain (`SR24_03_FUSED_SCORE_NORM_0_1_V1`) and ingests per-channel budget exhaustion signals into `budget_exhausted_dimensions[]`.
  - `SR20-04 (#3471)`: owns multi-tenant quotas and bulkheads; this contract enforces per-`(authenticated_principal, scope_partition_hash)` WDRR fairness inside admitted Recall capacity.
  - `SR22-05 (#3528)`: owns physical queue isolation between Ingress and Recall; this contract defines logical `P0..P3` admission and fair-queueing within the Recall scheduler and enforces `durability_semantics: NON_DURABLE_READ_ADMISSION`.
- **Cross-Contract Field Unification (`SR24-06`, Concurrent Sibling PR `#3798` — Stage-2 Integration Lock)**: This contract defines the 6-state closed `completeness_verdict` enumeration, dual-dimensional lag fields `cursor_lag_commits` and `estimated_lag_ms`, and `watermark_lag_basis` (`CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS`) (`I-15`) to align with concurrent sibling `SR24-06` (`PR #3798`, not yet merged into `release/2026-12-11` at this Stage-1 commit); cross-file parity is explicitly deferred to Stage-2 integration once `#3798` lands, and `GATE-SR24-03-05` MUST verify both contracts match once both are merged.
- **Linked Invariants**: `I-06`, `I-12`, `I-13`, `I-15`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Stage-2 Back-Pointers (Deferred)**: Minimal index back-links in `05-memory-runtime/runtime-scheduling.md` (§5, §8, §9, §16, §21) and `05-memory-runtime/runtime-overview.md` (`L129`, `L146`, `L316`, `L321`) are intentionally deferred to Stage 2 to avoid merge conflicts with concurrent `05-memory-runtime/` PRs.

## 2. Normative External References & Engineering Benchmarks

- Shreedhar & Varghese, *Efficient Fair Queuing Using Deficit Round-Robin (DRR)* (SIGCOMM 1995 / IEEE/ACM ToN 1996): $O(1)$ per-flow deficit fair-queueing across heterogeneous request costs.
- IETF RFC 8289, *Controlled Delay Active Queue Management (CoDel)*: sojourn-time discrimination between transient bursts and standing queue backlogs.
- IETF RFC 9110, *HTTP Semantics* (§10.2.3 `Retry-After`, §15.6.4 `503 Service Unavailable`) and IETF RFC 6585 (§4 `429 Too Many Requests`).
- Google SRE Book Ch. 21, *Handling Overload*: criticality-tiered load shedding and adaptive client throttling.
- AWS Builders' Library: *Using Load Shedding to Avoid Overload*, *Fairness in Multi-Tenant Systems*, and *Avoiding Insurmountable Queue Backlogs*.

## 3. `recall_admission_classification` (Brain-Owned `P0..P3` & Untrusted Urgency Clamping)

### 3.1 Priority Classes

| Class | Normative Role | Authorization Prerequisite | Overload Protection Tier |
| --- | --- | --- | --- |
| `P0` | Safety-critical or decision-critical explicit Recall | Valid, non-expired, scope-bound Owner I `p0_eligibility_grant` verified against current `PermissionEpoch` and within `p0_max_inflight_per_principal [TO_VALIDATE]` | Protected by `p0_reserved_capacity_ratio [TO_VALIDATE]`; shed only under catastrophic failure |
| `P1` | Interactive bounded Recall | Authenticated principal + valid Scope/Permission (`I-13`) | Fair-shared via WDRR; noisy neighbors throttled at Step 4 before global Step 5 shedding |
| `P2` | Background or proactive refresh | Authenticated principal + valid Scope/Permission (`I-13`) | Shed at Step 2 (`STEP_2_SHED_P2_BACKGROUND`) |
| `P3` | Maintenance-like cache warmup | Explicit separate Owner I `p3_warmup_authorization_grant` | Shed first at Step 1 (`STEP_1_SHED_P3_WARMUP`) |

### 3.2 Admission Classification Schema & Deterministic Classification Decision Function

```yaml
recall_admission_classification:
  request_id: "uuid-v7"
  request_kind: "EXPLICIT_RECALL | BACKGROUND_REFRESH | CACHE_WARMUP"
  authenticated_principal: "opaque-owner-i-principal-id"
  scope_partition_hash: "sha256-normalized-scope-partition"
  caller_urgency_hint: "NONE | LOW | NORMAL | HIGH | CRITICAL"   # Untrusted hint (I-12)
  p0_eligibility_grant: "optional-signed-owner-i-grant"
  p3_warmup_authorization_grant: "optional-signed-owner-i-grant"
  p0_partial_envelope_authorization_grant: "optional-signed-owner-i-grant"
  p0_max_inflight_per_principal: "[TO_VALIDATE]"
  effective_class: "P0 | P1 | P2 | P3"
  downgrade_reason: "NONE | UNTRUSTED_URGENCY_CLAMPED | P0_GRANT_EXPIRED_OR_INVALID | P0_GRANT_SCOPE_MISMATCH | P0_CAP_EXCEEDED"
  security_relaxation_permitted: false                            # Hard invariant (I-13, I-20)
  permission_epoch: "owner-i-permission-epoch"
  forget_fence_generation: "owner-d-forget-fence-generation"
  forget_fence_cursor: "owner-d-forget-fence-cursor"
```

- **Deterministic Ordered Classification Function**: Every admitted request MUST be classified by evaluating the following ordered branches top-to-bottom (first match wins; missing `caller_urgency_hint` defaults to `NONE`; missing or unrecognized `request_kind` defaults to `EXPLICIT_RECALL` with `caller_urgency_hint` clamped to `NORMAL`):
  1. **Branch 1 (`CACHE_WARMUP`)**: If `request_kind == CACHE_WARMUP`, verify `p3_warmup_authorization_grant` via Owner I. If valid -> `effective_class = P3`, `downgrade_reason = NONE`. Otherwise MUST hard-reject with `ERR_RT_P3_WARMUP_UNAUTHORIZED` (`403`) without disclosing cache hit ratios or key existence.
  2. **Branch 2 (`BACKGROUND_REFRESH`)**: If `request_kind == BACKGROUND_REFRESH` -> `effective_class = P2`, `downgrade_reason = NONE`. Any `caller_urgency_hint` (including `CRITICAL`) MUST NOT elevate `BACKGROUND_REFRESH` above `P2`.
  3. **Branch 3 (`EXPLICIT_RECALL` requesting `P0` or `caller_urgency_hint == CRITICAL`)**:
     - If `p0_eligibility_grant` is absent -> MUST clamp to `effective_class = P1`, `downgrade_reason = UNTRUSTED_URGENCY_CLAMPED`.
     - Else if `p0_eligibility_grant` fails Owner I signature/expiry/`PermissionEpoch` validation -> MUST clamp to `effective_class = P1`, `downgrade_reason = P0_GRANT_EXPIRED_OR_INVALID`.
     - Else if `p0_eligibility_grant` scope does not match `scope_partition_hash` -> MUST clamp to `effective_class = P1`, `downgrade_reason = P0_GRANT_SCOPE_MISMATCH`.
     - Else if the principal's active in-flight `P0` count is $\ge$ `p0_max_inflight_per_principal [TO_VALIDATE]` -> MUST clamp to `effective_class = P1`, `downgrade_reason = P0_CAP_EXCEEDED`.
     - Else -> `effective_class = P0`, `downgrade_reason = NONE`.
  4. **Branch 4 (Default `EXPLICIT_RECALL`)**: All other valid `EXPLICIT_RECALL` requests -> `effective_class = P1`, `downgrade_reason = NONE`.
- **Untrusted Urgency Clamping (`I-12`)**: `caller_urgency_hint` MUST be treated strictly as an untrusted hint. Memory text or caller labels MUST NEVER acquire scheduling or policy authority.
- **Auth Fail-Closed**: If Owner I authentication, `PermissionEpoch`, or grant verification is unavailable, admission MUST fail closed with `ERR_RT_ADMISSION_AUTH_UNAVAILABLE` (`503`).
- **Zero Security Relaxation (`I-13`, `I-20`)**: `security_relaxation_permitted` MUST ALWAYS be `false`. Elevating priority to `P0` MUST NEVER bypass or weaken Scope-before-Candidate enforcement, `PermissionEpoch` checks, `ForgetFenceGeneration`/`ForgetFenceCursor` suppression, or evidence/consistency gates; high-impact `P0` classification MAY tighten evidence or consistency requirements, never relax them.

## 4. `scheduler_fairness_and_overload_contract` (WDRR Fair-Queueing & 5-Step Shedding Ladder)

### 4.1 WDRR Flow Accounting, Anti-Starvation Floor, Tie-Breaking & CoDel Sojourn Parameters

```yaml
scheduler_fairness_and_overload_contract:
  flow_key: "(authenticated_principal, scope_partition_hash, effective_class)"
  quantum_cost_units_by_class: { P0: "[TO_VALIDATE]", P1: "[TO_VALIDATE]", P2: "[TO_VALIDATE]", P3: "[TO_VALIDATE]" }
  max_deficit_cap_units_by_class: { P0: "[TO_VALIDATE]", P1: "[TO_VALIDATE]", P2: "[TO_VALIDATE]", P3: "[TO_VALIDATE]" }
  max_single_request_cost_units: "[TO_VALIDATE]"
  service_share_window_rounds: "[TO_VALIDATE]"
  min_service_share_ratio_by_class: { P1: "[TO_VALIDATE]", P2: "[TO_VALIDATE]", P3: "[TO_VALIDATE]" }
  max_starvation_rounds_by_class: { P1: "[TO_VALIDATE]", P2: "[TO_VALIDATE]", P3: "[TO_VALIDATE]" }
  reset_deficit_on_empty: true
  codel_target_sojourn_ms: "[TO_VALIDATE]"
  codel_interval_ms: "[TO_VALIDATE]"
  p0_reserved_capacity_ratio: "[TO_VALIDATE]"
  max_queue_depth_per_class: "[TO_VALIDATE]"
  retry_after_ms: "[TO_VALIDATE]"              # Bounded jitter required; zero cross-tenant metadata
  silent_drop_permitted: false                 # Hard invariant after SchedulerLease issuance
  durability_semantics: "NON_DURABLE_READ_ADMISSION"   # Hard invariant (I-06)
```

- **Weighted DRR (WDRR) Deficit Accounting**: The Recall scheduler MUST maintain per-`(authenticated_principal, scope_partition_hash, effective_class)` WDRR queues with class quanta $Q_c =$ `quantum_cost_units_by_class[c] [TO_VALIDATE]` satisfying strict monotonicity $Q_{P0} \ge Q_{P1} \ge Q_{P2} \ge Q_{P3} > 0$ and per-class deficit caps $D_{\max,c} =$ `max_deficit_cap_units_by_class[c] [TO_VALIDATE]` ($D_{\max,c} \ge Q_c \ge \text{max\_single\_request\_cost\_units}$). On each active service round for queue $q$ of class $c$:
  1. Credit replenishment: $D_q \leftarrow \min(D_q + Q_c, D_{\max,c})$.
  2. Dispatch loop: while queue $q$ is non-empty and head request cost $\text{cost}(r) \le D_q$, dequeue $r$, issue a `SchedulerLease`, and update $D_q \leftarrow D_q - \text{cost}(r)$.
  3. Anti-hoarding reset: whenever queue $q$ becomes empty, its deficit MUST immediately reset to $D_q \leftarrow 0$ (`reset_deficit_on_empty: true`) to prevent idle credit hoarding and subsequent burst starvation of peer principals.
- **Deterministic Service-Share Accounting & Anti-Starvation Floor**: Over a trailing window of $R =$ `service_share_window_rounds [TO_VALIDATE]` ($R \ge 1$) completed scheduling rounds, the observed non-`P0` service share for each non-shed class $c \in \{P1, P2, P3\}$ is defined in IEEE-754 `f64` as $S_c(R) = \frac{C_c(R)}{C_{\text{non-P0}}(R)} \in [0.0, 1.0]$, where $C_c(R)$ is the sum of dispatched $\text{cost}(r)$ for class $c$ in the trailing $R$ rounds and $C_{\text{non-P0}}(R) = \sum_{x \in \{P1, P2, P3\}} C_x(R)$ (evaluated whenever $C_{\text{non-P0}}(R) > 0$ and class $c$ remained non-empty across the trailing window).
  - **Configuration Feasibility**: Configured non-`P0` floors MUST satisfy $\sum_{c \in \{P1, P2, P3\}} \text{min\_service\_share\_ratio\_by\_class}[c] \le 1.0$ (normalized over non-`P0` capacity, while `P0` capacity is protected separately by `p0_reserved_capacity_ratio [TO_VALIDATE]`).
  - **Enforcement Rule**: Whenever aggregate capacity is available and class $c \in \{P1, P2, P3\}$ is not actively shed by §4.2, if a non-empty queue in class $c$ satisfies EITHER strict $S_c(R) < \text{min\_service\_share\_ratio\_by\_class}[c]$ OR consecutive unserviced rounds $\ge$ `max_starvation_rounds_by_class[c] [TO_VALIDATE]`, the scheduler MUST grant class $c$ a guaranteed dispatch slot in the next scheduling round ahead of surplus above-share flows.
  - **Capacity Reconciliation**: When aggregate capacity is insufficient to satisfy all active non-shed class floors simultaneously, the scheduler MUST reconcile guarantees in strict priority order `P0 > P1 > P2 > P3` (preserving higher-class floors first) and engage §4.2 overload shedding in exact order (`STEP_1` -> `STEP_2` -> `STEP_3` -> `STEP_4` -> `STEP_5`).
- **Deterministic Scheduler Tie-Breaking**: When multiple active queues within the same priority class are simultaneously eligible for dispatch, the scheduler MUST order them deterministically by `(round_eligibility_seq ASC, enqueue_monotonic_seq ASC, authenticated_principal ASC, scope_partition_hash ASC, request_id ASC)`; non-deterministic hash-map iteration order is FORBIDDEN.
- **CoDel Standing-Backlog Detection**: Overload transitions MUST use queue sojourn time (`codel_target_sojourn_ms [TO_VALIDATE]` over `codel_interval_ms [TO_VALIDATE]`) rather than instantaneous queue length alone so benign short bursts are distinguished from sustained overload. Sustained overload MUST activate iff the minimum queue sojourn time across a continuous `codel_interval_ms [TO_VALIDATE]` window remains strictly `>` `codel_target_sojourn_ms [TO_VALIDATE]`, and MUST clear once sojourn time remains $\le$ `codel_target_sojourn_ms [TO_VALIDATE]` across a full `codel_interval_ms [TO_VALIDATE]` window.

### 4.2 Strict 5-Step Overload Shedding Ladder

Under sustained pressure, the scheduler MUST apply overload controls in the following exact ordered state machine:

1. `STEP_1_SHED_P3_WARMUP`: Reject or defer all `P3` cache warmup requests with `ERR_RT_OVERLOADED_SHED` (`503`).
2. `STEP_2_SHED_P2_BACKGROUND`: Reject or defer `P2` background/proactive refresh requests with `ERR_RT_OVERLOADED_SHED` (`503`).
3. `STEP_3_COALESCE_KEY_SAFE_REFRESH`: Coalesce identical in-flight refresh work ONLY when all nine key components match exactly: `(authenticated_principal, normalized_scope_set, environment, permission_epoch, forget_fence_generation, forget_fence_cursor, query_fingerprint, retrieval_config_version, required_canonical_fence)`. Coalesced execution MUST NOT mix authorization contexts; cancelling one waiter MUST NOT cancel shared work still needed by other authorized waiters; per-waiter authorization and fence revalidation MUST still run before disclosure (`I-13`, `I-20`).
4. `STEP_4_FAIR_SHARE_P1_NOISY_NEIGHBOR_THROTTLE`: Throttle individual `P1` flows exceeding their WDRR fair share with `ERR_RT_FAIR_SHARE_THROTTLED` (`429`) while preserving compliant `P1` flows and `p0_reserved_capacity_ratio [TO_VALIDATE]`.
5. `STEP_5_TYPED_OVERLOAD_WITH_METADATA_FREE_RETRY_AFTER`: When aggregate interactive capacity remains saturated, reject excess `P1` requests with `ERR_RT_OVERLOADED_SHED` (`503`) carrying jittered `retry_after_ms [TO_VALIDATE]` while preserving `P0` within `p0_reserved_capacity_ratio [TO_VALIDATE]`. `P0` MUST NOT be shed during ordinary Step 5 `P1` saturation; `P0` MAY be shed with `ERR_RT_OVERLOADED_SHED` (`503`) ONLY under catastrophic failure, defined strictly as (a) admitted `P0` demand saturating 100% of `p0_reserved_capacity_ratio [TO_VALIDATE]` AND filling `max_queue_depth_per_class[P0] [TO_VALIDATE]`, or (b) unrecoverable runtime node failure (whereas `Owner I` or `Owner D` unreachability MUST fail closed via `ERR_RT_ADMISSION_AUTH_UNAVAILABLE` or `ERR_RT_FENCE_UNVERIFIABLE`).

### 4.3 Zero-Leakage Overload & Post-Admission Non-Drop Invariants

- **Metadata-Free `Retry-After`**: Every `429` or `503` overload response MUST include a jittered `retry_after_ms [TO_VALIDATE]` and MUST NOT disclose other Principal IDs, exact global queue depth, protected Scope names, or unauthorized candidate counts.
- **Zero Silent Drop After Admission**: Once the scheduler issues a `SchedulerLease` and reports the request admitted, `silent_drop_permitted` MUST be `false`. Every leased request MUST terminate in an explicit outcome (`COMPLETE`, `PARTIAL_*`, `DEGRADED_NON_GPU`, `CANCELLED`, or a typed terminal error such as `ERR_RT_POST_ADMISSION_ABORTED`).
- **Non-Durable Read Admission (`I-06`)**: `durability_semantics` MUST be explicitly fixed to `NON_DURABLE_READ_ADMISSION`. Recall admission is strictly transient execution scheduling and MUST NOT be conflated with durable Event ingestion or Compiler/Canonical commit acceptance.

## 5. `early_stop_marginal_gain_contract` (Deterministic Early-Stop & Cancellation)

```yaml
early_stop_marginal_gain_contract:
  early_stop_reason: "NONE_NATURAL_COMPLETION | DEADLINE_EXPIRED | BUDGET_EXHAUSTED | MARGINAL_GAIN_BELOW_THRESHOLD | SUFFICIENCY_CRITERIA_MET | CALLER_CANCELLED | FENCE_OR_REVOCATION_PREEMPTED"
  score_normalization_domain: "SR24_03_FUSED_SCORE_NORM_0_1_V1"
  utility_precision_mode: "IEEE754_F64_SEQUENTIAL_ORDER"
  min_evaluated_candidates: "[TO_VALIDATE]"
  marginal_gain_window_candidates: "[TO_VALIDATE]"
  min_marginal_gain_threshold: "[TO_VALIDATE]"
  mandatory_channels_completed: "boolean"
  late_result_cache_write_permitted: false
```

- **Cross-Channel Normalization & Closed-Form Utility Calculation**: Marginal gain MUST be computed strictly over deduplicated, authorized, fence-verified candidates projected by `Owner F` from `SR19-04 (#3458)` fused scores (`RRF_V1` or calibrated fusion) into the `SR24-03`-owned versioned `[0.0, 1.0]` domain (`score_normalization_domain: SR24_03_FUSED_SCORE_NORM_0_1_V1`); raw unnormalized per-channel scores (e.g., BM25 vs cosine similarity) MUST NOT be compared directly across channels. Deterministic projection in IEEE-754 `f64`: if `SR19-04` emits a calibrated score already declared in `[0.0, 1.0]`, `Owner F` MUST reject `NaN`/`±inf` and clamp to $[0.0, 1.0]$; if `SR19-04` emits unbounded non-negative `RRF_V1` scores $r_i \ge 0$, `Owner F` MUST apply batch min-max projection $s_i = \frac{r_i - r_{\min}}{r_{\max} - r_{\min}}$ when $r_{\max} > r_{\min}$, $s_i = 1.0$ when $r_{\max} == r_{\min} > 0$, and $s_i = 0.0$ when $r_{\max} == 0$. After applying the deterministic candidate tie-breaker below, each evaluated candidate $i \in \{1, \dots, k\}$ has normalized fused score $s_i \in [0.0, 1.0]$ and deterministic novelty indicator $n_i \in \{0, 1\}$, where $n_i = 1$ iff neither candidate $i$'s canonical `memory_id` nor its `evidence_equivalence_key` has appeared in $\{1, \dots, i-1\}$, and $n_i = 0$ otherwise. Its closed-form utility contribution is $u_i = s_i \cdot n_i \in [0.0, 1.0]$, cumulative utility is $U(0) = 0.0$ and $U(k) = \sum_{i=1}^{k} u_i$ accumulated sequentially in IEEE-754 `f64` (`utility_precision_mode: IEEE754_F64_SEQUENTIAL_ORDER`). Over trailing window $W =$ `marginal_gain_window_candidates [TO_VALIDATE]` ($W \ge 1$), the normalized marginal gain at step $k \ge W$ is $\Delta G(k) = \frac{U(k) - U(k - W)}{W} \in [0.0, 1.0]$.
- **Deterministic Evaluation & Termination Rule**: `MARGINAL_GAIN_BELOW_THRESHOLD` MAY trigger early stop of optional/secondary candidate expansion ONLY when ALL three conditions hold simultaneously: (1) `mandatory_channels_completed == true`, (2) total evaluated candidates $k \ge \max(\text{min\_evaluated\_candidates}, W)$ (`[TO_VALIDATE]`), and (3) strict inequality $\Delta G(k) < \text{min\_marginal\_gain\_threshold}$ (`[TO_VALIDATE]`).
- **Deterministic Boundary & Tie-Breaking Precedence**:
  - **Boundary Rule**: When $\Delta G(k) == \text{min\_marginal\_gain\_threshold}$, early stop MUST NOT trigger (strict `<` inequality only).
  - **Candidate Tie-Breaker**: Equal normalized scores MUST be ordered deterministically by `(normalized_score DESC, canonical_commit_cursor DESC, memory_id ASC)` prior to window evaluation.
  - **Reason Precedence**: When multiple stop conditions coincide at the same checkpoint, `early_stop_reason` MUST resolve deterministically in strict precedence order: `FENCE_OR_REVOCATION_PREEMPTED > CALLER_CANCELLED > DEADLINE_EXPIRED > BUDGET_EXHAUSTED > MARGINAL_GAIN_BELOW_THRESHOLD > SUFFICIENCY_CRITERIA_MET > NONE_NATURAL_COMPLETION`.
- **Mandatory Non-Complete Coupling**: Whenever `early_stop_reason != NONE_NATURAL_COMPLETION`, the response MUST NOT emit `completeness_verdict = COMPLETE`.
- **Cooperative Cancellation & Fence Preemption**: Cancellation MUST propagate cooperatively to all child channel, graph, evidence, and reranking tasks. Late results arriving after deadline or cancellation MUST be discarded and MUST NOT populate Working Set or cache (`late_result_cache_write_permitted: false`) unless independently revalidated under policy. An in-flight `ForgetFence` or `PermissionEpoch` advancement (`FENCE_OR_REVOCATION_PREEMPTED`) MUST override normal cancellation and suppress unverified results immediately (`I-13`, `I-20`).

## 6. `completeness_and_omission_envelope` (Truthful Completeness & Unified `SR24-06` Schema)

```yaml
completeness_and_omission_envelope:
  completeness_verdict: "COMPLETE | PARTIAL_BUDGET | PARTIAL_DEADLINE | PARTIAL_CHANNEL_FAILURE | PARTIAL_STALE_WATERMARK | DEGRADED_NON_GPU"
  top_k_filled_is_not_complete_enforced: true
  allow_p0_partial_envelope: false
  early_stop_reason: "NONE_NATURAL_COMPLETION | DEADLINE_EXPIRED | BUDGET_EXHAUSTED | MARGINAL_GAIN_BELOW_THRESHOLD | SUFFICIENCY_CRITERIA_MET | CALLER_CANCELLED | FENCE_OR_REVOCATION_PREEMPTED"
  required_channels: ["channel_id"]
  executed_channels: ["channel_id"]
  omitted_channels:
    - channel_id: "string"
      omission_reason: "BUDGET_EXHAUSTED | DEADLINE_EXPIRED | CHANNEL_FAILURE | STALE_WATERMARK | GPU_UNAVAILABLE | EARLY_STOP"
  budget_exhausted_dimensions: ["MAX_PARALLEL_CHANNELS | MAX_CANDIDATES | MAX_GRAPH_FANOUT | MAX_CANONICAL_REVALIDATIONS | MAX_EVIDENCE_BYTES | CPU_QUOTA | RAM_QUOTA | WALL_CLOCK"]
  stale_channel_lags:
    - channel_id: "string"
      partition_id: "opaque-partition-id"
      required_canonical_fence: "owner-d-canonical-commit-cursor"
      observed_index_watermark: "owner-f-index-watermark"
      watermark_lag_basis: "CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS"
      cursor_lag_commits: 0
      estimated_lag_ms: 0
```

### 6.1 Priority-Dependent Completeness & Omission Policy

| Effective Class | Default Incomplete Behavior | Permitted `PARTIAL_*` / `DEGRADED_NON_GPU` Semantics |
| --- | --- | --- |
| `P0` | **Fail-Closed**: MUST return `ERR_RT_P0_INCOMPLETE_FAIL_CLOSED` (`503`), `ERR_RT_STRICT_WATERMARK_TIMEOUT`, or `ERR_RT_FENCE_UNVERIFIABLE` whenever any mandatory channel is omitted, budget/deadline expires, or required canonical fence is unmet (`allow_p0_partial_envelope: false` default) | `PARTIAL_*` or `DEGRADED_NON_GPU` is permitted ONLY when `Owner F` verifies a valid, signed, non-expired `Owner I` `p0_partial_envelope_authorization_grant` bound to `(authenticated_principal, scope_partition_hash, permission_epoch)` (untrusted caller flags MUST NOT enable `allow_p0_partial_envelope = true`, `I-12`) AND reports full `omitted_channels[]` / `budget_exhausted_dimensions[]` / `stale_channel_lags[]`; absent/invalid/expired/scope-mismatched grants MUST fail closed with `ERR_RT_P0_INCOMPLETE_FAIL_CLOSED`, and `allow_p0_partial_envelope = true` MUST NEVER relax `STRICT` watermark, `PermissionEpoch`, or `ForgetFence` checks (`I-13`, `I-20`) or emit `COMPLETE` |
| `P1` | Truthful partial envelope permitted once mandatory channel accounting is complete | MAY emit `PARTIAL_*` or `DEGRADED_NON_GPU` with itemized `omitted_channels[]`, `budget_exhausted_dimensions[]`, `stale_channel_lags[]`, and `early_stop_reason`; if zero required channels execute, MUST fail closed with `ERR_RT_POST_ADMISSION_ABORTED` |
| `P2` / `P3` | Truthful partial envelope or overload shed (`STEP_1` / `STEP_2`) | MAY emit `PARTIAL_*` or `DEGRADED_NON_GPU` under resource caps or early stop with full machine-readable omission accounting; MUST NEVER emit `COMPLETE` when any channel or candidate was skipped, pruned, or shed |

### 6.2 Completeness Invariants

- **Closed 6-State Verdict Enumeration (Unified with `SR24-06`)**: `completeness_verdict` MUST take exactly one value from `{COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`. Any fail-closed security, authorization, or canonical-fence failure MUST return a typed fail-closed error envelope and MUST NOT be disguised as `PARTIAL_*` or `DEGRADED_NON_GPU`.
- **Top-k Full Is Not Completeness**: `top_k_filled_is_not_complete_enforced` MUST be `true`. Returning `top_k` candidates MUST NOT by itself permit `COMPLETE`.
- **Strict Non-Complete Invariant**: If ANY of `omitted_channels[]`, `budget_exhausted_dimensions[]`, or `stale_channel_lags[]` is non-empty, OR if any required channel/partition reports `watermark_lag_basis == UNVERIFIED_NON_CONTIGUOUS` (even when `cursor_lag_commits == 0`), OR if `early_stop_reason != NONE_NATURAL_COMPLETION`, emitting `completeness_verdict = COMPLETE` is strictly FORBIDDEN; any violation MUST fail closed internally with `ERR_RT_ENVELOPE_INVARIANT_VIOLATION` (`500`).
- **Dual-Dimensional Lag & Watermark Basis (`I-15`, Unified with `SR24-06`)**: Each stale channel record MUST report both logical commit lag (`cursor_lag_commits`) and wall-clock estimate (`estimated_lag_ms`) alongside typed `required_canonical_fence`, `observed_index_watermark`, and `watermark_lag_basis` (`CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS`). Wall-clock `estimated_lag_ms` MUST NEVER be conflated with or substituted for logical commit ordering, and any required partition with `watermark_lag_basis == UNVERIFIED_NON_CONTIGUOUS` MUST NOT be treated as complete (MUST emit `PARTIAL_STALE_WATERMARK` or fail closed per `STRICT`/`P0` rules).
- **`STRICT` Watermark Fail-Closed**: For requests requiring `STRICT` consistency, if observed index watermarks cannot reach `required_canonical_fence` before deadline, the runtime MUST fail closed with `ERR_RT_STRICT_WATERMARK_TIMEOUT` (`504`/`503`) rather than downgrading silently to `PARTIAL_STALE_WATERMARK`.
- **Pre-Serialization Authority Checkpoint**: Immediately prior to final serialization and `Owner G` handoff, `Owner F` MUST revalidate current `Owner I` `PermissionEpoch` and `Owner D` `ForgetFenceGeneration`/`ForgetFenceCursor`; if either authority is unverifiable, execution MUST fail closed with `ERR_RT_FENCE_UNVERIFIABLE` (`503`).

## 7. Fail-Closed Error Code Catalog

Exact wire/HTTP status mappings remain under `Owner H` authority; the following table defines the normative `Owner F` error identifiers, suggested `Owner H` mappings, and mandatory zero-leakage handling:

| Error Code (`Owner F` Normative Name) | Suggested `Owner H` Mapping | Trigger Condition & Zero-Leakage Handling |
| --- | --- | --- |
| `ERR_RT_ADMISSION_AUTH_UNAVAILABLE` | `503` | `Owner I` authentication or `PermissionEpoch` unreachable -> fail-closed bounded retry, zero policy-detail disclosure |
| `ERR_RT_P3_WARMUP_UNAUTHORIZED` | `403` | Unauthorized `P3` cache warmup request -> hard reject, zero cache hit-rate or key disclosure |
| `ERR_RT_P0_INCOMPLETE_FAIL_CLOSED` | `503` | `P0` request encountered mandatory omission, budget exhaustion, or deadline expiry with `allow_p0_partial_envelope: false` -> fail-closed reject |
| `ERR_RT_OVERLOADED_SHED` | `503` | Overload shedding ladder Step 1, Step 2, or Step 5 triggered -> mandatory jittered `retry_after_ms [TO_VALIDATE]`, zero cross-tenant metadata |
| `ERR_RT_FAIR_SHARE_THROTTLED` | `429` | Overload ladder Step 4 single-Principal WDRR fair-share exceeded -> mandatory jittered `retry_after_ms [TO_VALIDATE]`, zero peer metadata |
| `ERR_RT_POST_ADMISSION_ABORTED` | `503` | Unrecoverable internal error or zero-channel execution after `SchedulerLease` issuance -> explicit terminal error, zero silent drop |
| `ERR_RT_FENCE_UNVERIFIABLE` | `503` | Unable to revalidate `Owner D` `ForgetFence` or `Owner I` `PermissionEpoch` before serialization -> fail-closed block |
| `ERR_RT_STRICT_WATERMARK_TIMEOUT` | `504`/`503` | `STRICT` request deadline expired before watermark caught up to `required_canonical_fence` -> fail-closed reject |
| `ERR_RT_ENVELOPE_INVARIANT_VIOLATION` | `500` | Internal attempt to emit `COMPLETE` while omissions, budget exhaustion, stale lag, or non-natural early stop exist -> internal assertion block |

## 8. Falsifiable CI / Chaos Acceptance Gates

| Gate ID | Verification Target & Falsification Criterion | Linked Invariants |
| --- | --- | --- |
| `GATE-SR24-03-01` | **Deterministic `P0..P3` Classification, Spoofing Clamping & Zero Starvation**: Inject 95% spoofed `CRITICAL` urgency hints without valid Owner I grants, expired/scope-mismatched grants, and `P0` cap-exceeded bursts alongside legitimate granted `P0` requests; MUST deterministically classify per §3.2 (`UNTRUSTED_URGENCY_CLAMPED`, `P0_GRANT_EXPIRED_OR_INVALID`, `P0_GRANT_SCOPE_MISMATCH`, `P0_CAP_EXCEEDED`), reject unauthorized `P3` with `ERR_RT_P3_WARMUP_UNAUTHORIZED`, and guarantee zero starvation of legitimate `P0`. | `I-12`, `I-13` |
| `GATE-SR24-03-02` | **WDRR Cross-Principal Deficit Fairness, Service-Share Ratio Boundary, Anti-Starvation & Tie-Breaking**: Run a 10x noisy-neighbor principal against compliant principals across `P1..P3`; noisy neighbor MUST be throttled first (`ERR_RT_FAIR_SHARE_THROTTLED`), compliant principals MUST preserve WDRR fair share, emptied queues MUST reset deficit to `0`, non-shed lower-priority queues MUST be serviced within `max_starvation_rounds_by_class[c]`, and equal-priority ties MUST resolve identically to §4.1. **Service-share ratio fixture**: with $R = 8$ rounds, unit-cost requests, `p0_reserved_capacity_ratio = 0.125`, and `min_service_share_ratio_by_class = {P1: 0.50, P2: 0.25, P3: 0.125}`, if backlogged non-shed `P2` has $C_{P2}(8) = 1$ out of $C_{\text{non-P0}}(8) = 8$ ($S_{P2}(8) = 0.125 < 0.25$), the scheduler MUST grant `P2` a guaranteed next-round dispatch slot ahead of surplus `P1`; under aggregate deficit, floors MUST reconcile strictly as `P0 > P1 > P2 > P3`. | `I-13`, `I-22` |
| `GATE-SR24-03-03` | **5-Step Overload Ladder & Zero-Leakage Black-Box Probe**: Drive sustained CoDel sojourn pressure across `P0..P3`; shedding MUST execute strictly in order Step 1 -> Step 2 -> Step 3 -> Step 4 -> Step 5, `P0` MUST remain protected within `p0_reserved_capacity_ratio` during Step 5 `P1` saturation (shed only under catastrophic failure), and black-box response inspection MUST prove zero cross-tenant Principal IDs, protected Scope names, global queue depths, or unauthorized counts in `429`/`503` payloads. | `I-13`, `I-22` |
| `GATE-SR24-03-04` | **Post-Admission Zero Silent-Drop & `P0` Fail-Closed Chaos**: Inject downstream channel crashes and budget/deadline exhaustion after `SchedulerLease` issuance; 100% of leased requests MUST reach an explicit terminal outcome with 0% silent drops and `NON_DURABLE_READ_ADMISSION` semantics, and `P0` requests without a valid `Owner I` `p0_partial_envelope_authorization_grant` (including untrusted caller `allow_p0_partial_envelope = true` flags) MUST fail closed with `ERR_RT_P0_INCOMPLETE_FAIL_CLOSED`. | `I-06`, `I-13` |
| `GATE-SR24-03-05` | **Bit-Exact IEEE-754 `f64` Marginal-Gain Numerical Fixtures, `top-k full` != `COMPLETE` & Unified `SR24-06` Envelope Validation**: Using exact dyadic binary64 parameters $W = 4$, `min_evaluated_candidates = 4`, `min_marginal_gain_threshold = 0.0625` ($1/16$), `mandatory_channels_completed = true` in `SR24_03_FUSED_SCORE_NORM_0_1_V1`: (a) **Trigger fixture** — unique candidates ($n_i = 1$) with $s = [0.875, 0.75, 0.50, 0.25, 0.0625, 0.0625, 0.0625, 0.03125]$ give exact binary64 $U(3) = 2.125, U(4) = 2.375, U(7) = 2.5625, \Delta G(7) = 0.109375 \ge 0.0625$ (continue) and $U(8) = 2.59375, \Delta G(8) = (2.59375 - 2.375)/4 = 0.0546875 < 0.0625$, so runtime MUST stop at $k = 8$ with `MARGINAL_GAIN_BELOW_THRESHOLD` and `completeness_verdict != COMPLETE`; (b) **Bit-exact equality boundary fixture** — setting $s_8 = 0.0625$ gives exact binary64 $U(8) = 2.625, \Delta G(8) = (2.625 - 2.375)/4 = 0.0625 == 0.0625$, so runtime MUST NOT stop (strict `<`); (c) **Duplicate novelty fixture** — setting $s_8 = 0.875$ with duplicate `memory_id` of $i = 1$ ($n_8 = 0, u_8 = 0.0$) gives exact binary64 $U(8) = 2.5625, \Delta G(8) = (2.5625 - 2.375)/4 = 0.046875 < 0.0625$, so runtime MUST stop at $k = 8$; (d) **Mandatory-channel & `top-k full` guard** — with `mandatory_channels_completed = false` on fixture (a), early stop MUST NOT trigger; filling `top_k` alongside any omission, budget exhaustion, stale lag (`cursor_lag_commits > 0`), `watermark_lag_basis == UNVERIFIED_NON_CONTIGUOUS` (even with `cursor_lag_commits == 0`), or early stop MUST NEVER emit `COMPLETE` (else `ERR_RT_ENVELOPE_INVARIANT_VIOLATION`), and cross-contract schema validation MUST verify both this contract and `SR24-06` (`PR #3798`, once merged in Stage 2) share identical 6-state `completeness_verdict` enum, `watermark_lag_basis`, and dual-dimensional lag fields. | `I-15`, `I-22` |
| `GATE-SR24-03-06` | **High-Priority / Coalesced Refresh Fence Invariant & Bilingual Parity**: Advance `PermissionEpoch` or `ForgetFenceGeneration` during `P0` execution and `STEP_3_COALESCE_KEY_SAFE_REFRESH`; runtime MUST immediately suppress fenced/revoked items or fail closed (`ERR_RT_FENCE_UNVERIFIABLE`), and CI MUST verify EN/zh-CN semantic, identifier, RFC 2119 token, and `Source revision` parity. | `I-13`, `I-20`, `I-22`, `I-23`, `I-24` |

## 9. Observability & Privacy Boundaries

- Metrics MUST record queue depth, CoDel sojourn time, downgrade counts (`UNTRUSTED_URGENCY_CLAMPED`), WDRR throttling counts, shedding step activations, early-stop reasons, and `completeness_verdict` distributions by coarse priority/reason class only.
- Principal IDs, `request_id`, and `scope_partition_hash` MAY appear in restricted traces only and MUST NOT be used as high-cardinality metric labels.
- Logs, metrics, traces, and error envelopes MUST exclude raw Memory text, raw Evidence payloads, protected Scope names, and unauthorized candidate counts.
