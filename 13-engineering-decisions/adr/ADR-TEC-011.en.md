---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-011: `aimba-decision-gate` Thin Contract Shell and Dual-Implementation `DecisionBackend` Specification

- **Status**: `PROPOSED` (candidate record; pending independent Owner review and freeze sign-off; creation does not constitute approval or implementation)
- **Related Issue**: `#4875` (`WI-DG-01`), `#4871` (Parent Umbrella); supersedes the initial `#4875` pure lexical/regex `zev-rs` kernel scope per the `2026-12-27` `#4871` decision
- **Bilingual counterpart**: [ADR-TEC-011.md](./ADR-TEC-011.md) (Shape-3 same-directory 1:1 bilingual pairing; `document_metadata.bilingual_counterpart` stays `null` per `GOV-DOC-002 DM-12` until the `docs/{en,zh-CN}/` mirror exists)

## Context

`#4875` (`WI-DG-01`) originally planned to port the lexical/regex heuristic scoring kernel from `bhubbard/zev-rs` v0.3.11 as the local decision-gate foundation. Following the `2026-12-27` `#4871` source audit, third-party blind benchmark cross-checks, and live field testing, that approach was formally invalidated and retired:

1. **Performance and concurrency mismatch**: Source inspection of `zev-rs` v0.3.11 confirmed `0` SIMD (pseudo-SIMD) and a non-lock-free `RwLock<HashMap>`, failing high-concurrency low-jitter gate baselines.
2. **Insufficient semantic and multilingual capability**: `zev-rs` achieved only `56.28%–64.07%` on English-only workloads; lexical Chinese negation detection caps out at `33.8%–36.3% F1` on CNeSp, which cannot protect critical semantics such as Chinese/English negation, double negation, pseudo-negation, and adversative clauses.
3. **Topology and invariant boundaries**: Decision gating is a local/controlled auxiliary adjudication capability that MUST respect `I-01`–`I-24`; it MUST NOT introduce an 8th hexagonal port beyond `ADR-TEC-009` and MUST NOT pollute `MemoryCompiler/ModelProvider` (`I-03`).

A minimal, auditable, supply-chain-lean pure-Rust thin contract shell with a unified yet strictly bounded backend adapter contract is therefore required.

## Decision

Establish a standalone crate `aimba-decision-gate` as a **thin pure-Rust contract shell** (`~500–800 LOC [TO_VALIDATE]` target), completely dropping the `zev-rs` lexical/regex/pseudo-SIMD scoring kernel. The outer shell centralizes `ADR-TEC-009` 5-class closed error mapping, monotonic `ExecutionBudget` timeout and cancellation propagation, Hard Floor semantic protection, single-candidate independent temperature calibration, `0.0%` option-order flip deterministic sorting, `SSOT-5 #4246` 16-tuple cache hard-lock, and concurrency backpressure; the inner layer exposes a single `DecisionBackend` trait with **exactly 2 concrete implementations**.

### 1. Hexagonal Boundary and `I-01`–`I-24` Compliance

- **No 8th port**: `aimba-decision-gate` serves solely as an embedded library shell or controlled driver helper inside existing ports (retrieval reranking, Compiler Tier 0 pre-classification, I-12 security sentinel). It **MUST NOT** register a new hexagonal port beyond the seven ports in `ADR-TEC-009`.
- **No pollution of `ModelProvider` (`I-03`)**: Gate adjudication contracts (independently calibrated candidate scores, Hard Floor tags, closed error enum) are physically separated from the generative compilation port and MUST NOT be coupled into `MemoryCompiler/ModelProvider` prompt/generation interfaces.
- **Unidirectional dependency rule**: Outer domain callers depend on contract types and the `DecisionGate` entry point; the core contract module MUST NOT directly depend on network clients, web frameworks, or heavy ML training runtimes.

### 2. Unified Dual-Implementation `DecisionBackend` Contract and Anti-Sprawl Rule

To avoid locking into a single deployment mode while preventing adapter proliferation, `DecisionBackend` is **strictly limited to the following 2 concrete implementations** (anti-sprawl rule: adding separate backend traits or adapter structs for `llama.cpp`, Ollama, vLLM, `9router`, OpenRouter, TypeSafe Jev, or Perplexity is forbidden; all HTTP variants MUST converge into `HttpSystemOneBackend` configuration):

| Implementation | Deployment Role and Default Status | Runtime Form and Bound Models | Network and Egress Boundary |
| :--- | :--- | :--- | :--- |
| `LocalOnnxBackend` | **Default zero-GPU production baseline** (also the sole default binding for the I-12 security sentinel) | In-process INT8 ONNX Runtime; binds `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` (MIT, XNLI zh `81.16%`), optionally paired with `BAAI/bge-reranker-v2-m3` (MIT), plus physically isolated `Horizon-Labs/prompt-injection-guard-small` (141M, Apache-2.0, ONNX INT8 `~303 MB`, for `#4879`) | **Zero network, zero external dependencies**; no outbound HTTP capability or network stack compiled in |
| `HttpSystemOneBackend` | **Unified HTTP adapter** (optional local GPU upgrade, Shadow comparison, or custom endpoints) | Single implementation configured with `base_url` + optional `api_key` (env/secret-ref only, mandatory log/error redaction) + `model` + `wire_mode` (`systemone` for `/v1/systemone`; `chat_json` for `/v1/chat/completions` JSON passthrough) + optional custom headers. Covers: (a) local/LAN GPU servers (`llama.cpp` / Ollama / vLLM running `perplexity-ai/pplx-decider-flash-v1.3` 4B, Q8 `~4.5 GB` / Q4 `~2.8 GB`, fitting AMD RX 6600 8 GB / RX 6800 XT 16 GB); (b) `9router` gateway (`oc/jev-1.13-free`, **strictly Shadow / offline calibration only**, banned from production hot path); (c) custom third-party or self-hosted APIs | Accessing any external URL outside **loopback / LAN** **MUST** explicitly set `allow_external_egress = true` and obey `ExecutionBudget` hard timeouts; otherwise fail-closed immediately |

**Security and Physical Isolation Red Lines**:
- **Secret isolation**: `api_key` MUST NEVER be hardcoded or persisted in plaintext; it may only be injected via `AIMBA_DG_HTTP_API_KEY_SECRET_REF` (environment variable or secret reference), with mandatory redaction in all `tracing` logs, metric labels, audit records, and error messages.
- **I-12 security sentinel physical isolation (`#4879`)**: Because general decision models suffer a recall collapse from `82.90%` to `3.88%` under fake-policy-prefix adversarial injection, the I-12 security sentinel **MUST** use dedicated `Horizon-Labs/prompt-injection-guard-small`, bind to `LocalOnnxBackend` by default, never share weights with general routing/decision models, and never silently egress unredacted security payloads through `HttpSystemOneBackend`.
- **Shadow channel isolation**: `oc/jev-1.13-free` (live CF WARP warm floor `750–900 ms`, cold p50 `1,459 ms`, shared-egress `429` rate-limit risk) is permitted strictly for non-hot-path offline/Shadow calibration.

### 3. Locked Eliminated List (No Re-Evaluation)

The following models and kernels were formally eliminated and locked by the `2026-12-27` `#4871` decision and MUST NOT be re-introduced or re-evaluated in this repository:
- `zev-rs` v0.3.11 lexical/regex/pseudo-SIMD scoring kernel;
- `Vela-2.0-0.3B` (Issue `#4668` confirmed `8.5x` CPU regression and accuracy drop);
- `Laya`, `Von`, `Kev 0.6B/4B`;
- `jina-decision-v1` (`CC-BY-NC-4.0` non-commercial license);
- `Nemotron 3.5 Decision 8B` (lacks ECE calibration);
- `Liquid AI d1-2B` (LFM license restrictions and closed subsequent releases);
- `Strands Decider 2B`, `zhihz/openjev`, `qev-0.8b`;
- `pplx-decider-v1.3` 27B (INT4 VRAM `17.6–18.8 GB`, exceeding RX 6800 XT 16 GB VRAM).

### 4. Supply-Chain Hard Gate (`cargo deny` and `cargo tree`)

CI MUST enforce both `cargo deny check` and `cargo tree -p aimba-decision-gate -e features`:
- **Global core contract crate deny list**: `serde-pickle`, `axum`, `apfel-rs`, `candle-*`, `mlx-*`, `tokio` (`full` feature), `xxhash-rust`.
- **`ureq` isolation rule**: The core contract module and default `LocalOnnxBackend` feature set **MUST** ban `ureq` (and any outbound HTTP client); outbound HTTP dependencies are permitted solely inside an explicit optional feature/adapter module for `HttpSystemOneBackend` (e.g., `http-systemone`), leaving default builds completely free of any network stack.

### 5. Conceptual Rust Interface and `ADR-TEC-009` 5-Class Closed Error Mapping

#### 5.1 Core Conceptual Types (Zero External Network Coupling)

```rust
pub struct ExecutionBudget {
    pub remaining_budget_ms: u64,
    pub cancel_token: CancelToken,
    pub max_candidates: usize,
    pub cancel_check_stride: usize, // default 16
}

pub enum DegradeLevel {
    L0,
    L1,
    L2,
}

pub enum SafetyPathMode {
    SecurityFailClosed,
    AdvisoryFallback,
}

pub enum TaintLevel {
    T0,
    T1,
    T2,
    T3,
    T4,
}

pub enum VecChannelStatus {
    Available,
    DegradedFallback,
    Disabled,
}

pub struct GateRequest<'a> {
    pub scope_id: &'a str,
    pub tenant_id: &'a str,
    pub policy_version: &'a str,
    pub degrade_level: DegradeLevel,
    pub safety_path_mode: SafetyPathMode,
    pub taint_level: TaintLevel,
    pub auth_ctx_digest: [u8; 32], // RFC 8785 JCS + HMAC-SHA256
    pub vec_channel_status: VecChannelStatus,
    pub query: &'a str,
    pub candidates: &'a [GateCandidate<'a>],
    pub hard_floor_tags: &'a [HardFloorTag],
    pub budget: ExecutionBudget,
}

pub trait DecisionBackend: Send + Sync {
    fn backend_kind(&self) -> BackendKind; // LocalOnnx | HttpSystemOne
    fn score_independent(
        &self,
        req: &GateRequest<'_>,
        candidate_idx: usize,
    ) -> Result<RawBackendScore, GateError>;
}

pub trait DecisionGate: Send + Sync {
    fn evaluate(&self, req: &GateRequest<'_>) -> Result<GateResponse, GateError>;
}
```

- **Cross-scope batch rejection**: If a single `GateRequest.candidates` slice mixes different `scope_id` or `tenant_id` values, entry validation MUST fail-closed before calling any backend and return `AUTHZ_DENIED` / `CrossScopeBatchRejected`.
- **`auth_ctx_digest` canonicalization**: Authorization context digests **MUST** be computed using `RFC 8785` JCS canonical serialization followed by `HMAC-SHA256`; non-canonical JSON or non-cryptographic hashes (`xxhash-rust`) are forbidden.
- **Fail-closed configuration validation**: Any missing, out-of-bounds, unknown enum value, external URL without `allow_external_egress = true`, or non-local backend binding for the I-12 security sentinel MUST return `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` (mapped to `INVARIANT_FATAL`) at startup/reload and refuse service.

#### 5.2 `ADR-TEC-009` 5-Class Closed Error Mapping

All internal and backend failures MUST normalize into the 5 closed error classes defined in `ADR-TEC-009`, paired with a controlled `GateSubReason`:

| `ADR-TEC-009` Closed Error Class | `GateSubReason` Variants | Semantics and Handling |
| :--- | :--- | :--- |
| `AUTHZ_DENIED` | `AuthCtxDigestInvalid`, `CrossScopeBatchRejected`, `ExternalEgressBlocked`, `SecurityPayloadEgressDenied`, `SafetyPathModeMismatch` | Auth digest mismatch, cross-scope batching, unapproved external egress, or forbidden security payload egress; immediate fail-closed, non-retryable |
| `VALIDATION_INVALID` | `EmptyScopeId`, `SchemaInvalid`, `CandidateLimitExceeded`, `WirePayloadMalformed`, `CacheKeyIncomplete` | Parameter/response schema violation or incomplete cache-key tuple; non-retryable |
| `CONFLICT_RETRYABLE` | `EpochStale`, `LeasePreempted`, `CalibrationVersionDrift` | Transient policy/lease/calibration version contention; idempotent retry by Application UoW only while `remaining_budget_ms > 0` |
| `DEPENDENCY_UNAVAILABLE` | `BudgetExhausted`, `Cancelled`, `BusyFallback`, `BackendTimeout`, `BackendUnreachable`, `HttpRateLimited`, `ReserveMemoryExhausted` | Timeout, cancellation, full CPU pool `try_send`, upstream `429`, or reserved memory exhaustion; controlled backoff or explicit degradation, fail-closed on security paths |
| `INVARIANT_FATAL` | `ConfigInvalidFailClosed` (`ERR_DG_CONFIG_INVALID_FAIL_CLOSED`), `CacheModeLockViolated`, `ModelChecksumMismatch`, `DeterminismSortViolation`, `IntegrityFloorBypassAttempt`, `PanicContained` | Invalid configuration, cache hard-lock violation, model checksum failure, deterministic sort breach, or contained panic; block startup or trip circuit immediately with audit |

### 6. Single-Candidate Independent Temperature Calibration, Hard Floor, and `0.0%` Flip Deterministic Sorting

- **Single-candidate independent calibration**: Every candidate MUST be scored independently (multi-candidate competitive list prompts are forbidden) and mapped into `[0.0, 1.0]` via single-candidate temperature calibration:
  - `calibrated_i = sigmoid(clamp((raw_i - z0) / T_eff, -20.0, 20.0))`
  - `z0` and `T_eff` (`T_eff > 0`) are versioned per model and task domain, marked `[TO_VALIDATE]` until frozen on Shadow calibration datasets.
- **`0.0%` option-order flip**: Because each candidate is scored and calibrated independently, permuting the input candidate slice MUST NOT alter any candidate's `calibrated_i`; final output MUST sort deterministically by the total-order key:
  - `(quantized_score_desc, doc_id_asc, chunk_id_asc)`
  - `quantized_score` converts `calibrated_i` to an integer key using a fixed quantization step (default `1e-6 [TO_VALIDATE]`), eliminating floating-point tie ambiguity.
- **Hard Floor semantic protection**: Candidates matching any of the following tags trigger Hard Floor protection and MUST NOT be silently pruned by low-confidence gating; they must pass through for upper-layer verification or conservative preservation:
  - `long_policy` (long policy/compliance clauses);
  - `multi_hop` (multi-hop reasoning dependencies);
  - `temporal_numeric` (time windows / numeric thresholds);
  - `ambiguous` (high-ambiguity boundary phrasing);
  - `negation_conflict` (negation, double negation, pseudo-negation, or adversative conflict).
- **`L2` confidence cap**: When `degrade_level == DegradeLevel::L2`, calibrated confidence MUST be clamped below the `L2` cap `[TO_VALIDATE]` so uncertain data never masquerades as high-confidence canonical output.

### 7. `SSOT-5 #4246` 16-Tuple Cache Hard-Lock (Disabled in v1)

- v1 hard-locks `AIMBA_DECISION_CACHE_MODE="disabled"`; any other value fails startup with `INVARIANT_FATAL / CacheModeLockViolated`.
- Enabling caching in a future version requires full validation of the `SSOT-5 #4246` 16-tuple key space (`scope_id`, `tenant_id`, `policy_version`, `auth_ctx_digest`, `gate_state_digest`, `backend_kind`, `model_id`, `model_checksum`, `wire_mode`, `calibration_version`, `z0_t_eff_digest`, `hard_floor_mask`, `query_digest`, `candidate_id`, `candidate_rev`, `vec_channel_status`), where `gate_state_digest` is the SHA-256 digest of the RFC 8785 JCS canonical form of `degrade_level`, `safety_path_mode`, and `taint_level`; independent review, and invalidation proof.
- **Security paths permanently uncached**: `safety_path_mode == SafetyPathMode::SecurityFailClosed` and I-12 security sentinel paths are permanently uncached regardless of `AIMBA_DECISION_CACHE_MODE`.

### 8. Concurrency, Backpressure, Cancel Stride, and `SR18-05` Security Reserve

- **Execution modes and zero async blocking**: Supports `inline` (tiny synchronous tests/lightweight calls only) and a bounded CPU worker pool; blocking ONNX inference MUST NEVER run directly on Tokio async worker threads. The pool uses non-blocking `try_send`, returning `DEPENDENCY_UNAVAILABLE / BusyFallback` immediately when saturated.
- **16-candidate cancel/deadline stride**: The batch loop checks `cancel_token` and `remaining_budget_ms` every `cancel_check_stride` candidates (default `16 [TO_VALIDATE]`), aborting immediately and discarding partial results upon cancellation or budget exhaustion.
- **`SR18-05` security reserved memory**: `security_gate_reserved_mb` reserves dedicated memory for the I-12 security sentinel (`16/32/64 MB [TO_VALIDATE]` tiers) so retrieval or Compiler backpressure never starves security gating.

### 9. Environment Variable Table

| Environment Variable | Default | Allowed Values / Description |
| :--- | :--- | :--- |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` | `local_onnx` \| `http_systemone`; invalid values trigger `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` |
| `AIMBA_DG_LOCAL_ONNX_MODEL_PATH` | Empty (required for `local_onnx`) | Local INT8 ONNX model path; MUST pass SHA-256 verification |
| `AIMBA_DG_HTTP_BASE_URL` | Empty | Unified `HttpSystemOneBackend` endpoint URL (`llama.cpp` / Ollama / vLLM / `9router` / third-party API) |
| `AIMBA_DG_HTTP_MODEL` | Empty | Local or remote HTTP model identifier |
| `AIMBA_DG_HTTP_WIRE_MODE` | `systemone` | `systemone` (`/v1/systemone`) \| `chat_json` (`/v1/chat/completions` JSON passthrough) |
| `AIMBA_DG_HTTP_API_KEY_SECRET_REF` | Empty | Optional secret reference or env var name; plaintext secrets forbidden, logs redacted |
| `AIMBA_DG_HTTP_CUSTOM_HEADERS_JSON` | `{}` | Optional custom HTTP headers JSON object (sensitive headers redacted) |
| `AIMBA_DG_HTTP_ALLOW_EXTERNAL_EGRESS` | `false` | Must be explicitly `true` to permit non-loopback/non-LAN URLs in `HttpSystemOneBackend` |
| `AIMBA_DECISION_CACHE_MODE` | `disabled` | Hard-locked to `disabled` in v1; security paths permanently uncached |
| `AIMBA_DG_EXEC_MODE` | `cpu_pool` | `inline` \| `cpu_pool` |
| `AIMBA_DG_CPU_POOL_WORKERS` | `2 [TO_VALIDATE]` | Bounded CPU inference worker thread count |
| `AIMBA_DG_CPU_POOL_QUEUE_CAP` | `64 [TO_VALIDATE]` | Bounded `try_send` queue capacity; full queue returns `BusyFallback` |
| `AIMBA_DG_CANCEL_CHECK_STRIDE` | `16 [TO_VALIDATE]` | Cancellation and budget check stride in candidates |
| `AIMBA_DG_MAX_CANDIDATES` | `128 [TO_VALIDATE]` | Maximum candidates per request |
| `AIMBA_DG_DEFAULT_BUDGET_MS` | `250 [TO_VALIDATE]` | Default hard timeout budget per gate evaluation (ms) |
| `AIMBA_DG_CALIB_Z0` | `0.0 [TO_VALIDATE]` | Temperature calibration offset `z0` |
| `AIMBA_DG_CALIB_T_EFF` | `1.0 [TO_VALIDATE]` | Temperature calibration effective temperature `T_eff` (`> 0`) |
| `AIMBA_DG_L2_CONF_CAP` | `0.75 [TO_VALIDATE]` | Confidence ceiling for `DegradeLevel::L2` |
| `AIMBA_DG_SECURITY_GATE_RESERVED_MB` | `32 [TO_VALIDATE]` | Sole `SR18-05` I-12 security-sentinel reserve setting; only `16/32/64 MB [TO_VALIDATE]` are allowed; missing/invalid/out-of-bounds values trigger `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` |

### 10. Acceptance Gates (Canonical Gate-ID and Criteria SSOT)

This table is the sole authoritative definition of `GATE-DG-01..10`. Domain specifications may reference the assigned IDs but MUST NOT redefine, reuse, or change their acceptance scope; Domain 4 `GATE-DG-03/04` map to Subdomains 4a/4b respectively.

| Gate ID | Scope and Mandatory Pass Criteria |
| :--- | :--- |
| `GATE-DG-01` | **Contract and supply-chain gate**: `cargo deny check` and `cargo tree -p aimba-decision-gate -e features` hit zero denied crates; default feature build contains zero `ureq`/HTTP stack; `DecisionBackend` has strictly 2 concrete implementations (`LocalOnnxBackend` and `HttpSystemOneBackend`); no 8th hexagonal port and zero `ModelProvider` (`I-03`) modification. |
| `GATE-DG-02` | **Correctness, determinism, and isolation gate**: Full `ADR-TEC-009` 5-class closed error coverage; cross-scope batching returns `AUTHZ_DENIED / CrossScopeBatchRejected` 100%; invalid config returns `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` 100%; unapproved external URLs fail closed with zero secret leakage in logs; `0.0%` option-order flip and deterministic `(quantized_score_desc, doc_id_asc, chunk_id_asc)` sorting pass; Hard Floor and `L2` confidence cap enforced. |
| `GATE-DG-03` | **Domain 4a: I-12 security sentinel gate**: Only the physically isolated `LocalOnnxBackend` + `Horizon-Labs/prompt-injection-guard-small` is bound; non-loopback HTTP overrides are rejected 100%; all five preprocessing stages and full-overlap scans are non-skippable with zero tail truncation; `__insufficient__`, decode overflow, and sentinel inference timeout trigger `SecurityFailClosed`; the security sentinel shares neither weights nor context with general decision models. |
| `GATE-DG-04` | **Domain 4b: CM16-04 compaction advisory gate**: All seven `preservation_envelope` fields are preserved 100%; zero `COMPRESSION_PINNED` counter-example eviction/merge; 0% `T3/T4` taint laundering over 3+ rounds; `COMPACT` runs outside writer lease and CAS conflicts produce zero partial writes. |
| `GATE-DG-05` | **Domain 1: pre-retrieval routing gate**: Zero false skips across at least 200 samples covering chat prefixes, retractions/negation, compliance, temporal inversion, and lagging `IndexWatermark`; `conflict_channel_enforced` remains `true`; high-risk, truncated, and `L2/L3` cases forbid Recall Skip; failures fall back to `ROUTE_FALLBACK_LEXICAL`. |
| `GATE-DG-06` | **Domain 2: post-retrieval reranking gate**: Candidate-order flip rate is 0%; all `T0/T1` true counter-examples survive `PoisonedRAG`; `downgrade_stub` leaks zero raw text; ONNX timeout falls back atomically to full `RRF_V1 (k=60)`; activation-stage `f15_async_anomaly_penalty` obeys its hard timeout and weight bounds. |
| `GATE-DG-07` | **Domain 3: pre-write/compiler gate**: Zero silent drops after `Accepted`; revocation/Forget/correction/hard constraints use `P0_DIRECT_WRITE` 100%; missing `modality_sanitizer_receipt` is rejected 100%; four `TriageBucket` levels align with `CM15-03` queue semantics. |
| `GATE-DG-08` | **Domain 5: external Agent SDK gate**: Tool namespace/name collisions are blocked 100%; raw-byte tool-schema drift triggers `ERR_MCP_TOOL_RUG_PULL_DRIFT` 100%; cross-service name collisions trigger `SHADOWING_VIOLATION`; `401/403/FORGET_FENCE_BLOCKED` never enter transient retry. |
| `GATE-DG-09` | **Concurrency, degradation, and resource gate**: Zero Tokio worker blocking; saturated queues return `BusyFallback` 100%; cancellation/deadline checked every 16 candidates; `L2` degradation releases neural models per contract; `SR18-05` reserve has zero displacement under `L3`; v1 cache is hard-locked to `disabled` and security paths remain permanently uncached. |
| `GATE-DG-10` | **Shadow calibration and observability gate (`I-22`)**: Real Chinese and mixed Chinese/English holdout sets pass all five `SR19-04` gates; metrics, logs, and audit records leak no unauthorized text, IDs, or scores; all unmeasured thresholds remain tagged `[TO_VALIDATE]`. |

## Considered Options

- **Rejected**: Porting the `zev-rs` v0.3.11 lexical/regex/pseudo-SIMD scoring kernel (source confirmed `0` SIMD and `RwLock<HashMap>`, weak Chinese negation F1, and low English accuracy).
- **Rejected**: Creating separate `DecisionBackend` implementations per HTTP provider or local engine (violates minimal convergence and fragments configuration/error mapping).
- **Rejected**: Sharing general decision models with the I-12 security sentinel or permitting silent fallback to external HTTP backends (recall collapse under fake-policy-prefix attacks and security payload leakage risk).
- **Rejected**: Enabling decision caching in v1 (`SSOT-5 #4246` 16-tuple invalidation proof not yet completed).

## Consequences

- `aimba-decision-gate` remains a compact, auditable, zero-network-default pure-Rust contract shell while preserving optional local AMD GPU upgrades, `9router` Shadow calibration, and custom third-party endpoints via the single `HttpSystemOneBackend`.
- Downstream work items `#4876` (Domain 2 polarity guard), `#4877` (Domain 3 Tier 0 triage), and `#4879` (Domain 4 I-12 security sentinel) all reuse this contract shell while enforcing their own model and isolation boundaries.

## Residual Blind Spots

- `~500–800 LOC`, `T_eff`, `z0`, `L2` confidence cap, `16/32/64 MB` reserved memory, worker concurrency, and queue capacity are initial `[TO_VALIDATE]` baselines requiring empirical calibration on target 12100KF/13600KF CPUs and Shadow datasets before freeze.
- `HttpSystemOneBackend`'s `chat_json` passthrough depends on upstream models emitting valid JSON; malformed responses MUST fail closed with `WirePayloadMalformed`, while per-gateway rate-limit headers and `429` retry semantics require integration testing during `#4876`/`#4877`.
- Tail-latency distributions for `mDeBERTa-v3-base-mnli-xnli` and `bge-reranker-v2-m3` on ultra-short domain snippets, mixed code/text, and long compliance clauses remain `[TO_VALIDATE]` and must be benchmarked under `GATE-DG-09`.
