---
document_metadata:
  domain: "memory-compiler"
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
        - "Issue #4877 (WI-DG-03), Parent Umbrella #4871; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch specification aligned with 2026-12-27 #4871 DecisionBackend architecture; runtime implementation and fault-injection verification remain Unverified."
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
    canonical_scope: "Domain 3 Memory Compiler Tier 0 TriageBucket routing, modality pre-classification, zero silent drop, and dual-point ForgetFence/PermissionEpoch re-check (#4877)."
    canonical_scope_id: "memory-compiler/decision-gate-tier0-triage-and-modality"
    canonical_scope_keywords:
      - "memory-compiler"
      - "decision-gate"
      - "triage-bucket"
      - "cm15-03"
      - "sec13-06"
      - "modality-receipt"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Memory Compiler Tier 0 Triage Routing and Modality Pre-Classification Contract (`WI-DG-03` / `#4877`)

## 1. Objective and Architecture Binding

This specification defines the pure-architecture design contract for AIMBA Issue `#4877` (`WI-DG-03`, Owner E, Parent Umbrella `#4871`) in Domain 3 Memory Compiler, aligned with the `2026-12-27` `#4871` `DecisionBackend` architecture and `#4875` `ADR-TEC-011`.

- **Embedding**: Embeds `#4875` `aimba-decision-gate` as the `CM15-03` Tier 0 deterministic/System-1 reinforcement layer for write triage and modality pre-classification.
- **Red lines**: Production write paths must not depend on external public-internet model services. All unverified thresholds are marked `[TO_VALIDATE]`.

| Operational Tier | Backend | Model & Quantization | Network Boundary | Target Hardware / Use |
| :--- | :--- | :--- | :--- | :--- |
| Default zero-GPU prod | `LocalOnnxBackend` | `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` (MIT), ONNX INT8 | Zero-network, in-process | CPU-only / default primary path |
| Optional local AMD GPU | `HttpSystemOneBackend` | `perplexity-ai/pplx-decider-flash-v1.3` (4B), Q8 ~`4.5 GB [TO_VALIDATE]` / Q4 ~`2.8 GB [TO_VALIDATE]`, `llama.cpp`/Ollama | Loopback/LAN only | RX 6600 (8 GB) / RX 6800 XT (16 GB) |
| Shadow / offline only | `oc/jev-1.13-free` | Via `9router` + CF WARP | Strictly banned from prod | Offline replay & calibration only |

## 2. Pre-`Accepted` vs Post-`Accepted` Boundary & Physical Ban on `discard_transient`

- **Pre-`Accepted`**: Queue saturation or unavailable dependency rejects admission and propagates backpressure with `DEPENDENCY_UNAVAILABLE (RETRYABLE_DEPENDENCY_UNAVAILABLE)` and `retry_after_ms [TO_VALIDATE]` (initial probe `250–2000 ms [TO_VALIDATE]`). Emit rejection metrics (`queue_id`, `policy_version`, `retry_after_ms`).
- **Post-`Accepted` (`CM15-03 §2`)**: Silent drop is **STRICTLY FORBIDDEN**. `CRITICAL_OUTCOME` and `INTERACTIVE_EVENT` (and any non-telemetry Post-`Accepted` event) **MUST NOT** be downgraded to `REPLACEABLE_TELEMETRY` or coalesced with telemetry; under overload, timeout, or low VRAM, the **sole** allowed disposition is durable transition to Stage Journal `DEFERRED` (`durable non-drop`).
- Every Post-`Accepted` disposition **MUST** emit an auditable `triage_disposition` receipt with: `event_id`, `bucket`, `queue_id`, `fsm_state`, `disposition_reason`, `policy_version`, `timestamp_utc`.
- **Physical ban on `discard_transient`**: Any config, env var, or downstream call supplying `discard_transient` **MUST** Fail-Closed immediately and emit audit event `DISCARD_TRANSIENT_FORBIDDEN` (never silently ignored).

## 3. Four-Tier `TriageBucket` ↔ `CM15-03` Queues & 7-State Stage Journal FSM

| `TriageBucket` | `CM15-03` Queue | Quota & Idle Borrow Cap | Workload & Behavior |
| :--- | :--- | :--- | :--- |
| `CriticalPreferenceOrGovernance` | `CRITICAL_OUTCOME` | Guaranteed `>= 40%` | Revocation, Forget, factual correction, user hard constraints, key decisions; supports `P0_DIRECT_WRITE`; never downgraded or coalesced |
| `FactExtractionCandidate` | `INTERACTIVE_EVENT` | Guaranteed `>= 35%` | Interactive events & fact extraction routed via Tier 0 `det_confidence` |
| `RawArchiveOnly` | `BULK_IMPORT` | `<= 15%`, idle borrow `<= 30%` | Raw archive bulk import; cannot preempt guaranteed quotas |
| `EphemeralTelemetryCandidate` | `REPLACEABLE_TELEMETRY` | `<= 10%`, idle borrow `<= 15%` | Ephemeral telemetry; **sole legal coalesce queue** (`I-05` guard: allowed only when `lane == REPLACEABLE_TELEMETRY && coalesceable == true && coalesce_key != null`, retaining all `superseded_event_ids[]`) |

(Note: quota percentages and watermarks remain `[TO_VALIDATE]` under load testing.)

**7-State Stage Journal FSM** (aligned with `CM15-03` and `#4459`): **5 non-terminal states** (`QUEUED`, `IN_PROGRESS`, `DEFERRED`, `RETRY_QUEUED`, `DLQ_PARKED`) and **2 terminal states** (`STAGE_COMMITTED`, `SUPPRESSED_QUARANTINED`).
- Allowed transitions (strictly aligned with `CM15-03 §4`; bypassing `IN_PROGRESS` is **FORBIDDEN**):
  - `QUEUED` → `IN_PROGRESS`
  - `IN_PROGRESS` → `STAGE_COMMITTED` | `DEFERRED` | `RETRY_QUEUED` | `DLQ_PARKED` | `SUPPRESSED_QUARANTINED`
  - `DEFERRED` → `QUEUED` (re-entry MUST assign new `AttemptId`/`LeaseId` and synchronously re-check `ForgetFence` + `PermissionEpoch`)
  - `RETRY_QUEUED` → `IN_PROGRESS` (MUST synchronously re-check `ForgetFence` + `PermissionEpoch` before entry)
  - `DLQ_PARKED` → `RETRY_QUEUED` (authorized replay; after `RETRY_QUEUED` → `IN_PROGRESS` dual-point re-check, active `ForgetFence` or `STALE_PERMISSION_EPOCH` converges to `SUPPRESSED_QUARANTINED`)
- Terminal states are **irreversible**. Before closing an Owner D Forget barrier, `SUPPRESSED_QUARANTINED` MUST submit durable no-future-publication proof and obtain Owner D `CompleteProducerWork` / `ProducerWorkTerminalReceipt` terminal acknowledgment (local journal state alone cannot close the D barrier). Illegal transitions Fail-Closed with `ERR_STAGE_JOURNAL_ILLEGAL_TRANSITION`.

## 4. Tier 0 Classification, Escalation & Local VRAM Protection

Inputs undergo `DATA_ONLY` sanitization before Tier 0 classification. Tier 0 produces `det_confidence in [0.0, 1.0]`:

| Tier | Trigger | Model | Min VRAM Headroom | Post-`Accepted` Low-Resource Action |
| :--- | :--- | :--- | :--- | :--- |
| Tier 0 | Default entry | `LocalOnnxBackend` / `HttpSystemOneBackend` | CPU zero / GPU `[TO_VALIDATE]` | Pre-`Accepted` backpressure; Post-`Accepted` `DEFERRED` |
| Tier 1a | `< tau_det` (`0.85 [TO_VALIDATE]`) | Local 3B/4B | `>= 2.0 GiB [TO_VALIDATE]` | No force-load; `DEFERRED` / `RETRY_QUEUED` |
| Tier 1b | `tier1a_confidence < tau_1a` (`0.78 [TO_VALIDATE]`) or `schema_validation_failed` or `ambiguous_entity_conflict` | Local 8B | `>= 2.5 GiB [TO_VALIDATE]` | No force-load; `DEFERRED` / `RETRY_QUEUED` |

On `8 GB` (`RX 6600`) or `12–16 GB` (`RX 6800 XT`) hosts, sample VRAM headroom before escalation. Insufficient VRAM **MUST NEVER** trigger OOM kill; Post-`Accepted` events transition cleanly to `DEFERRED` / `RETRY_QUEUED` with a `triage_disposition` receipt.

## 5. `P0_DIRECT_WRITE`, `SEC13-06` Multimodal Receipt & Dual-Point Re-Check

- **`P0_DIRECT_WRITE`**: Revocation, Forget, factual correction, and user hard constraints bypass Triage directly into `CRITICAL_OUTCOME`, never downgraded or coalesced with `REPLACEABLE_TELEMETRY`.
- **`SEC13-06` `modality_sanitizer_receipt`**: Mandatory for all non-text modalities. Verify (1) trusted signature, (2) expiry window (`[TO_VALIDATE]`), and (3) exact payload digest match. Missing, expired, or tampered receipts trigger **100% Fail-Closed** rejection (Pre-`Accepted`) or `SUPPRESSED_QUARANTINED` (Post-`Accepted`).
- **Dual-Point Synchronous Re-Check** (**Pre-Tier-1** and **Pre-Commit**): Validate `ForgetFence` + `PermissionEpoch`. Strict precedence:
  1. `FORGET_FENCE_BLOCKED`
  2. `STALE_PERMISSION_EPOCH`
  3. `AUTHORITY_UNAVAILABLE_FAIL_CLOSED` (never Fail-Open)

## 6. Environment Variables, Acceptance Gates & Residual Blind Spots

### 6.1 `#4877` Environment Variables
Invalid type, out-of-range value, or banned policy (`discard_transient`) triggers immediate Fail-Closed with `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`.

| Variable | Allowed Value / Type | Default Ref | Fail-Closed Trigger |
| :--- | :--- | :--- | :--- |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` \| `http_systemone` (2-value enum per pending PR `#4904` `ADR-TEC-011`) | `local_onnx` | Unknown enum (no 3rd variant) or prod `oc/jev-1.13-free` |
| `AIMBA_DG_LOCAL_ONNX_MODEL_PATH` | Local read-only path | Bundled `[TO_VALIDATE]` | Missing, digest mismatch, or network fetch |
| `AIMBA_DG_W3_ENABLED` | Bool `bool` | `false` | Non-boolean or invalid Domain 3 switch |
| `AIMBA_DG_HTTP_BASE_URL` | Loopback/LAN HTTP(S) only | `http://127.0.0.1:8080` `[TO_VALIDATE]` | Non-loopback/LAN or public egress URL (external public egress strictly forbidden on prod write path) |
| `AIMBA_DG_TIER0_TAU_DET` (alias: `AIMBA_DG_TAU_DET`) | Float `[0.70, 0.95]` | `0.85 [TO_VALIDATE]` | Missing, `NaN`, out-of-range, or non-numeric |
| `AIMBA_DG_TIER1A_TAU_1A` (alias: `AIMBA_DG_TAU_1A`) | Float `[0.65, 0.90]` | `0.78 [TO_VALIDATE]` | Missing, `NaN`, out-of-range, or `> TAU_DET` |
| `AIMBA_DG_QUEUE_PCT_CRITICAL_MIN` / `AIMBA_DG_QUEUE_PCT_INTERACTIVE_MIN` | Int `>= 40` / `>= 35` | `40` / `35` | Below `CM15-03` guaranteed floor |
| `AIMBA_DG_QUEUE_PCT_BULK_MAX` / `AIMBA_DG_QUEUE_PCT_TELEMETRY_MAX` | Int `<= 15` / `<= 10` | `15` / `10` | Above `CM15-03` saturation cap |
| `AIMBA_DG_VRAM_HEADROOM_TIER1A_GIB` | Float `>= 2.0` | `2.0 [TO_VALIDATE]` | Below `2.0 GiB` floor or `NaN` |
| `AIMBA_DG_VRAM_HEADROOM_TIER1B_GIB` | Float `>= 2.5` | `2.5 [TO_VALIDATE]` | Below `2.5 GiB` floor or `< Tier 1a` |
| `AIMBA_DG_PRE_ACCEPT_RETRY_AFTER_MS` (alias: `AIMBA_DG_RETRY_AFTER_MS`) | Positive int `u64 > 0` (ms) | `250 [TO_VALIDATE]` | `<= 0` or non-integer |
| `AIMBA_DG_DEFERRED_MAX_TTL_MS` / `AIMBA_DG_RETRY_MAX_ATTEMPTS` | `u64 > 0` / `u32 ∈ [1, 5]` | `[TO_VALIDATE]` / `3` | `<= 0` or out-of-range |
| `AIMBA_DG_FORBID_DISCARD_TRANSIENT` (legacy string alias: `AIMBA_DG_DISCARD_POLICY`) | Bool constant `true` (alias allows `defer` only; bans `discard_transient`) | `true` | `false` or `discard_transient` → `DISCARD_TRANSIENT_FORBIDDEN` |
| `AIMBA_DG_REQUIRE_MODALITY_RECEIPT` (alias: `AIMBA_DG_MODALITY_RECEIPT_REQUIRED`) | Bool constant `true` | `true` | `false` fails startup closed |
| `AIMBA_DG_MODALITY_RECEIPT_MAX_AGE_S` | Positive int (s) | `300 [TO_VALIDATE]` | `<= 0` / exceeds policy cap |
| `AIMBA_DG_AUTHORITY_TIMEOUT_MS` | Positive int (ms) | `200 [TO_VALIDATE]` | `<= 0` |
| `AIMBA_DG_POLICY_VERSION` | Non-empty string | `dg-tier0-v1 [TO_VALIDATE]` | Empty string |


#### `ADR-TEC-009` 5-Class Closed Error Mapping

| Domain Error / Event | `ADR-TEC-009` Top-Level Class | Coordination & Action |
| :--- | :--- | :--- |
| `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` | `INVARIANT_FATAL` | Sub-reason aligned with `CM15-03` `ERR_COMPILER_CONFIG_INVALID_FAIL_CLOSED` |
| `ERR_STAGE_JOURNAL_ILLEGAL_TRANSITION` | `INVARIANT_FATAL` | Reject illegal FSM transition; keep prior state |
| `DISCARD_TRANSIENT_FORBIDDEN` | `INVARIANT_FATAL` | Block banned drop policy |
| `FORGET_FENCE_BLOCKED` | `AUTHZ_DENIED` | Highest-priority block; transition to `SUPPRESSED_QUARANTINED` |
| `STALE_PERMISSION_EPOCH` | `AUTHZ_DENIED` | Pre-`Accepted` reject; Post-`Accepted` transitions to terminal `SUPPRESSED_QUARANTINED` per `CM15-03 §4` & `I-13` (isolating staged output and forbidding future publication until Owner D terminal receipt closes the barrier) |
| `AUTHORITY_UNAVAILABLE_FAIL_CLOSED` | `DEPENDENCY_UNAVAILABLE` | Block commit (never Fail-Open) |
| Missing/expired/tampered `modality_sanitizer_receipt` | `VALIDATION_INVALID` / `AUTHZ_DENIED` | Pre-`Accepted` reject; Post-`Accepted` `SUPPRESSED_QUARANTINED` |

### 6.2 Acceptance Gates

| Gate ID | Scope | Pass Criteria | Status |
| :--- | :--- | :--- | :--- |
| `GATE-DG-06` | `CM15-03` zero drop, `discard_transient` ban, isolation | `0%` Post-`Accepted` silent drops; complete `triage_disposition` receipts; 100% Fail-Closed + `DISCARD_TRANSIENT_FORBIDDEN`; zero `P0_DIRECT_WRITE` downgrade/coalesce | `Unverified` |
| `GATE-DG-10` | `SEC13-06` receipt, dual-point re-check, VRAM anti-OOM | 100% reject/quarantine on invalid `modality_sanitizer_receipt`; strict `FORGET_FENCE_BLOCKED > STALE_PERMISSION_EPOCH > AUTHORITY_UNAVAILABLE_FAIL_CLOSED` precedence; `0` OOM kills on RX 6600 / RX 6800 XT | `Unverified` |

### 6.3 Residual Blind Spots
1. `tau_det` (`0.85 [TO_VALIDATE]`) and `tau_1a` (`0.78 [TO_VALIDATE]`) lack Shadow replay calibration across zh-CN/en-US/mixed corpora.
2. VRAM floors (`2.0`/`2.5 GiB [TO_VALIDATE]`) do not yet account for ROCm/Vulkan desktop contention and driver fragmentation.
3. Cross-host clock-skew tolerance for `modality_sanitizer_receipt` expiry is unmeasured `[TO_VALIDATE]`.
4. Prolonged authority outage causes `DEFERRED`/`RETRY_QUEUED` backlog growth requiring coupled storage-quota alerting `[TO_VALIDATE]`.
5. Upstream multimodal sanitizer outage triggers 100% rejection/quarantine of non-text payloads, requiring separate recovery-drill UX evaluation.
