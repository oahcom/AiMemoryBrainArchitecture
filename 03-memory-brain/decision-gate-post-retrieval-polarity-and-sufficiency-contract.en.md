---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #4876 (WI-DG-02), Parent Umbrella #4871; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch specification aligned with 2026-12-27 #4871 DecisionBackend architecture; runtime implementation and Shadow holdout calibration remain Unverified."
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
    canonical_status: "Non-Canonical"
    canonical_scope: "Domain 2 post-retrieval polarity guard, ConflictSet preservation, Tier 1 Sufficiency early-stop, and bounded ONNX CPU reranker escalation (#4876)."
    canonical_scope_id: "memory-brain/decision-gate-post-retrieval-polarity-and-sufficiency"
    canonical_scope_keywords:
      - "memory-brain"
      - "decision-gate"
      - "polarity-guard"
      - "tier1-sufficiency"
      - "conflict-set"
      - "sr19-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Domain 2 Post-Retrieval Polarity Guard and Tier 1 Sufficiency Gate Contract (WI-DG-02)

> **Status**: Draft (`Non-Canonical / Informative`). Aligned with the 2026-12-27 `DecisionBackend` architecture decision under Umbrella `#4871`, covering Issue `#4876` (`WI-DG-02`) within `03-memory-brain`. All uncalibrated numeric thresholds are marked `[TO_VALIDATE]`.

## 1. Scope, Isolation, and Two-Layer Split (`DG-P0-03`)

- **In scope**: Post-retrieval polarity guarding, `ConflictSet` preservation, `Tier 1 Sufficiency` early-stop, bounded `SR23-03` ONNX CPU reranker escalation, and pre-serialization dual synchronous re-checks.
- **Explicit isolation**: Does not modify `01-system-architecture/`, `04-memory-compiler/`, `09-security-governance/`, or `13-engineering-decisions/`. `#4878` (`WI-DG-04` Recall Skip) remains frozen until `#4876` Shadow calibration clears. External free endpoints (`oc/jev-1.13-free`) are strictly prohibited on the production hot path.

| Layer | Attachment Point | Permitted Data | Permitted Interface | Failure / Timeout Policy |
| :--- | :--- | :--- | :--- | :--- |
| **Layer A** (Mode B Precision Filter) | Inside `RetrievalChannel`, **strictly AFTER `INT-P0-02` and Graph edge/target-node secondary authorization** | Candidates passing `Scope-before-Candidate`, `INT-P0-02`, Graph secondary auth, and `I-20` `ForgetFence` | prerequisite pending PR `#4904` (`#4875` / `ADR-TEC-011`) `DecisionGate::evaluate` via `DecisionBackend` | Bounded `SR23-03` rerank or atomic `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)`; dual re-check before serialization |
| **Layer B** (Activation Feature) | Inside `SR17-04` Activation | **`f01..f14` zero `raw_memory_text` read**; structured metadata and async scalar only | Sole legal entry: `f15_async_anomaly_penalty` | Startup assertion `w_15 <= 0` (penalty-only); hard timeout `<= 15 ms` `[TO_VALIDATE]`; source-tiered timeout/outage fallback (per `SR17-04`): `VERIFIED_INTERNAL -> 0.0`, `EXTERNAL_UNVERIFIED -> 1.0` (Fail-Closed) + telemetry, never blocking Activation |

Ordering chain: `Scope-before-Candidate -> INT-P0-02 -> Graph edge/target-node secondary auth -> Layer A (DecisionGate::evaluate) -> Pre-serialization dual sync re-check -> Output`.

## 2. Backend and Model Binding (`#4871`, 2026-12-27)

| Role | Backend | Model | Profile | Allowed Modes | Constraints |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Default zero-GPU | `LocalOnnxBackend` | `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` | MIT, ONNX INT8, XNLI zh `81.16%`, `0.0%` order flip (independent scoring) | `shadow`, `active` | Zero GPU; latency/RSS `[TO_VALIDATE]` |
| Optional reranker | `LocalOnnxBackend` | `BAAI/bge-reranker-v2-m3` | MIT, ONNX INT8 | `shadow`, `active` | Bounded `SR23-03` CPU escalation only |
| Optional AMD GPU | `HttpSystemOneBackend` (loopback/LAN) | `perplexity-ai/pplx-decider-flash-v1.3` | Apache-2.0, Qwen3.5-4B, Q8 `~4.5 GB` / Q4 `~2.8 GB` (RX 6600 `8 GB` / RX 6800 XT `16 GB`, `llama.cpp` Vulkan/ROCm) | `shadow`, `active` (opt-in) | `pplx-decider-v1.3` (27B) excluded (`>16 GB` VRAM) |
| Shadow oracle | `HttpSystemOneBackend` (`9router` + CF WARP) | `oc/jev-1.13-free` | Free route, warm latency `~750-900 ms` `[TO_VALIDATE]` | `shadow` / offline holdout only | Prohibited on prod hot path (shared-IP `429` risk); `active` mode fails closed (`ERR_DG_CONFIG_INVALID_FAIL_CLOSED`) |

Invalid models, endpoints outside loopback/LAN in `active`, or selecting 27B fail closed at startup with `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`.

## 3. Polarity Guard, `ConflictSetPreservationEnvelope`, and `PoisonedRAG` Defense

Labels emitted independently per candidate: `SUPPORT`, `CONTRADICT`, `NEGATION_OR_CONDITIONAL`, `NEUTRAL_OR_INSUFFICIENT`, `HARD_FLOOR_SIGNAL`.

When conflicts exist, Layer A builds `ConflictSetPreservationEnvelope`:
- Fields: `envelope_version` (`"1.0"`), `delivery_mode` (`ALL_OR_STUB` | `STUB`), `conflict_truncated`, `conflict_quota`, `total_conflict_candidates`, `preserved_conflict_count`, `integrity_tier_distribution` (`T0..T4`), `source_group_counts`, `redacted_digest`, `conflicts`, `downgrade_stub`.
- **Quota**: `conflict_quota = ceil(top_k * 0.15)` `[TO_VALIDATE]`. Overflow sets `conflict_truncated = true` and emits structured audit telemetry (never silent drop).
- **Anti-monopoly**: Per-`source_group` cap `AIMBA_DG_CONFLICT_MAX_PER_SOURCE_GROUP` `[TO_VALIDATE]` prevents `PoisonedRAG` multi-copy flooding.
- **Priority**: Strict integrity order **`T0/T1 > T2 > T3/T4`**, then latest authorized revision and authority score descending (deterministic tie-break by canonical `memory_id`).
- **Atomic `ALL_OR_STUB`**: If budget cannot fit all conflicts, partial trimming is prohibited. Atomically emit `downgrade_stub` (`delivery_mode = STUB`, `conflicts = []`) containing only counts, `conflict_truncated`, `integrity_tier_distribution`, and `redacted_digest`. **Zero raw-text leakage** (no `raw_memory_text`, titles, plaintext entities, or reversible summaries).

## 4. `Tier 1 Sufficiency Gate` and Timing Side-Channel Mitigation

Early-stop (skip `SR23-03`) is allowed **only when all 4 hold**:
1. Empty `ConflictSet` (`total_conflict_candidates == 0`) AND `conflict_truncated == false`.
2. Zero Hard Floor triggers (`HARD_FLOOR_SIGNAL`, unresolved forgetting barrier, or integrity alert).
3. Non-partial retrieval (`partial_results == false`).
4. `top1_score >= MIN_CONFIDENCE` `[TO_VALIDATE]` AND `(top1_score - top2_score) >= MIN_MARGIN` `[TO_VALIDATE]` (single-candidate hits default to no auto early-stop `[TO_VALIDATE]`).

**Timing side-channel mitigation**: Sensitive-scope responses pad latency to at least `AIMBA_DG_SENSITIVE_MIN_LATENCY_MS` `[TO_VALIDATE]` without skipping Section 6 re-checks. Telemetry separates `compute_latency_ms` from `padded_total_latency_ms`.

## 5. Bounded `SR23-03` ONNX CPU Reranker and Atomic Fallback

- Caps: `max_candidates_cpu = 20` `[TO_VALIDATE]` and `effective_deadline_ms = min(deadline_ms_cpu, remaining_budget_ms)` where `deadline_ms_cpu = 250 ms` `[TO_VALIDATE]`.
- On **timeout, cancel, error, `NaN`, `+Inf`, or `-Inf`**, discard all partial scores and execute 100% atomic fallback **`DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)`**. Mixed reranked+RRF output is prohibited. Emit `fallback_reason` (`TIMEOUT` | `CANCELLED` | `BACKEND_ERROR` | `NON_FINITE_SCORE`) and `reranker_applied = false`.

## 6. Pre-Serialization Dual Synchronous Re-Check

Strict short-circuit priority immediately before serialization:
1. **`FORGET_FENCE_BLOCKED`** (highest): Any output candidate or conflict item hit by latest `I-20` `ForgetFence` blocks output with zero forgotten-content leakage.
2. **`STALE_PERMISSION_EPOCH`**: Bound `permission_epoch` mismatch rejects serialization and forces caller re-check.
3. **`AUTHORITY_UNAVAILABLE_FAIL_CLOSED`**: Unreachable or indeterminate authority store fails closed.

Total order: **`FORGET_FENCE_BLOCKED > STALE_PERMISSION_EPOCH > AUTHORITY_UNAVAILABLE_FAIL_CLOSED`**.

## 7. Shadow-to-Active Calibration (`SR19-04` 5 Holdout Gates)

Promotion from `AIMBA_DG_ROLLOUT_MODE=shadow` to `active` requires passing all 5 gates:
- **HO-01** Polarity recall/FP balance on zh-CN and en-US holdouts `[TO_VALIDATE]`.
- **HO-02** Order-flip rate `0.0%` under symmetric permutation (or within tolerance `[TO_VALIDATE]`).
- **HO-03** `PoisonedRAG` resilience: `100%` `T0/T1` preservation and `source_group` capping `[TO_VALIDATE]`.
- **HO-04** CPU P95/P99 latency budget `[TO_VALIDATE]`, fault-injected `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)`, `w_15 <= 0`, `<= 15 ms` `[TO_VALIDATE]`.
- **HO-05** Zero escapes on concurrent `FORGET_FENCE_BLOCKED` / `STALE_PERMISSION_EPOCH`; zero raw-text leak in `downgrade_stub`.

Cross-item freeze: **`#4878` (`WI-DG-04` Recall Skip) remains frozen** until `#4876` Shadow calibration clears.

## 8. Environment Variables (Fail-Closed -> `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`)

| Variable | Allowed / Type | Default | Constraint |
| :--- | :--- | :--- | :--- |
| `AIMBA_DG_ROLLOUT_MODE` | `off` \| `shadow` \| `active` | `shadow` | Domain rollout mode (orthogonal to `ADR-TEC-011` `AIMBA_DG_EXEC_MODE=inline\|cpu_pool`); `active` requires `SR19-04` 5 holdout gates |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` \| `http_systemone` | `local_onnx` | Aligned with `ADR-TEC-011` `#4875` binary `DecisionBackend` selector |
| `AIMBA_DG_LOCAL_ONNX_MODEL_PATH` / `AIMBA_DG_HTTP_MODEL` | Aligned with `ADR-TEC-011` controlled model ID/path | Local default `mdeberta-v3-base-mnli-xnli` ONNX INT8 | `oc/jev-1.13-free` shadow-only; 27B prohibited |
| `AIMBA_DG_RERANKER_ENABLED` | `true` \| `false` | `false` | Enables `BAAI/bge-reranker-v2-m3` |
| `AIMBA_DG_RERANKER_MAX_CANDIDATES_CPU` | int `1..=20` `[TO_VALIDATE]` | `20` `[TO_VALIDATE]` | Hard CPU candidate cap |
| `AIMBA_DG_RERANKER_DEADLINE_MS_CPU` | positive int ms | `250` `[TO_VALIDATE]` | Capped by `remaining_budget_ms` |
| `AIMBA_DG_CONFLICT_QUOTA_RATIO` | float `[0.15, 1.0]` | `0.15` `[TO_VALIDATE]` | Locks `SR19-04` `0.15` conflict counterexample preservation floor (`< 0.15` fails closed at startup with `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`); `ceil(top_k * ratio)` |
| `AIMBA_DG_CONFLICT_MAX_PER_SOURCE_GROUP` | positive int | `1` `[TO_VALIDATE]` | Single-source conflict cap |
| `AIMBA_DG_TIER1_MIN_CONFIDENCE` | float `[0.0, 1.0]` | `0.85` `[TO_VALIDATE]` | Tier 1 `top1_score` floor |
| `AIMBA_DG_TIER1_MIN_MARGIN` | float `[0.0, 1.0]` | `0.15` `[TO_VALIDATE]` | Tier 1 `top1 - top2` floor |
| `AIMBA_DG_SENSITIVE_MIN_LATENCY_MS` | non-negative int ms | `40` `[TO_VALIDATE]` | Sensitive-scope timing pad |
| `AIMBA_DG_LAYER_B_W15` | float `<= 0.0` | `0.0` `[TO_VALIDATE]` | Asserted `<= 0.0` at startup |
| `AIMBA_DG_LAYER_B_TIMEOUT_MS` | int `<= 15` `[TO_VALIDATE]` | `15` `[TO_VALIDATE]` | Timeout falls back per `SR17-04`: `VERIFIED_INTERNAL -> 0.0`, `EXTERNAL_UNVERIFIED -> 1.0` |


### `ADR-TEC-009` 5-Class Closed Error Mapping

| Domain Error / Block Signal | `ADR-TEC-009` Top-Level Class | Action |
| :--- | :--- | :--- |
| `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` | `INVARIANT_FATAL` | Fail-closed at startup; reject load |
| `FORGET_FENCE_BLOCKED` | `AUTHZ_DENIED` | Reject serialization; zero forgotten-content leak |
| `STALE_PERMISSION_EPOCH` | `CONFLICT_RETRYABLE` | Aligned with `ADR-TEC-011` `EpochStale`; reject serialization and allow idempotent caller/Application UoW re-check/retry only while `remaining_budget_ms > 0` |
| `AUTHORITY_UNAVAILABLE_FAIL_CLOSED` | `DEPENDENCY_UNAVAILABLE` | Block output (Fail-Closed, retryable) |
| `fallback_reason` (`TIMEOUT` / `CANCELLED` / `BACKEND_ERROR`) | `DEPENDENCY_UNAVAILABLE` | Atomic fallback `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)` |
| `fallback_reason` (`NON_FINITE_SCORE`) | `VALIDATION_INVALID` | Atomic fallback `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)` |

## 9. Acceptance Gates

- **`GATE-DG-03`**: Layer A strictly post-`INT-P0-02` and post-Graph secondary auth; Layer B `f01..f14` zero `raw_memory_text` reads; `f15_async_anomaly_penalty` `w_15 <= 0` and `<= 15 ms` `[TO_VALIDATE]` timeout fallback.
- **`GATE-DG-05`**: `conflict_quota = ceil(top_k * 0.15)` `[TO_VALIDATE]`, `conflict_truncated` telemetry, `AIMBA_DG_CONFLICT_MAX_PER_SOURCE_GROUP` `[TO_VALIDATE]` cap, `T0/T1 > T3/T4` priority, atomic `ALL_OR_STUB` with zero raw-text leakage.
- **`GATE-DG-10`**: `SR23-03` caps (`20` candidates / `min(250 ms, remaining_budget_ms)` `[TO_VALIDATE]`), 100% `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)` fallback, dual sync re-check total order, and `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`.

## 10. Residual Blind Spots

1. Target-CPU ONNX INT8 P50/P95/P99 latency and RSS baselines are unbenchmarked `[TO_VALIDATE]`.
2. Long-range coreference, sarcasm, implicit contradiction, and domain abbreviations need dedicated `SR19-04` holdout coverage.
3. Unclustered mirrored/paraphrased external sources can weaken `source_group` capping without lineage/fingerprint support.
4. Single-candidate early-stop exceptions require risk-tier calibration.
5. `AIMBA_DG_SENSITIVE_MIN_LATENCY_MS` `[TO_VALIDATE]` balances side-channel masking against normal P95 latency.
6. `pplx-decider-flash-v1.3` Q4 vs. Q8 and Vulkan vs. ROCm parity requires regression testing before production opt-in.
