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
- **Secret isolation (4-layer `SecretRef` hard boundary)**: `api_key` MUST NEVER be hardcoded or persisted in plaintext; it may only be injected via `AIMBA_DG_HTTP_API_KEY_SECRET_REF`. Persisted config DTOs (`SecretRef { scheme, target }`) allowlist only `env://` (prefix-allowlisted) and `file://` (absolute path, `0600`, no symlink traversal), with custom `Deserialize` rejecting raw key literals and unknown prefixes. Runtime-resolved secrets (`ResolvedSecret`) are physically decoupled from config DTOs, **MUST NOT** implement `serde::Serialize`, and always format as `"[REDACTED]"` in `Debug`/`Display` (one-way redaction, non-round-trippable), ensuring zero plaintext leakage in `tracing` logs, metric labels, audit records, and error messages.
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
- **`ureq` isolation & no-hand-rolled-HTTP rule**: The core contract module and default `LocalOnnxBackend` feature set **MUST** ban `ureq` (and any outbound HTTP client), keeping default builds completely free of any network stack. The explicit optional feature `http-systemone` (`HttpSystemOneBackend`) **MUST** reuse a mature lightweight synchronous HTTP/1.1 client (preferred: trimmed `ureq` v3 with `default-features = false, features = ["json"]`; standalone S4 benchmark on `vm-43-ubuntu` with `rustc 1.100.0`: **`+305 KB` stripped / `20` dep-tree lines / `20.32s` cold release compile** without TLS) and **MUST NOT** hand-roll raw `std::net::TcpStream` HTTP/1.1 codecs, chunked decoders, or keep-alive state machines. For HTTPS, enable `rustls`/`ring` or `native-tls` as needed and explicitly disable automatic 3xx redirects (SSRF and credential-leak prevention).

### 5. Conceptual Rust Interface and `ADR-TEC-009` 5-Class Closed Error Mapping

#### 5.1 Core Conceptual Types (Zero External Network Coupling)

```rust
pub struct ExecutionBudget {
    pub remaining_budget_ms: u64,
    pub cancel_token: CancelToken,
    pub max_candidates: usize,
    pub cancel_check_stride: usize, // default 16
}

/// SR18-05 capacity/availability degradation axis (never relaxes SafetyPathMode or TaintLevel)
pub enum DegradeLevel {
    L0Normal,
    L1Degraded,
    L2UncertainCapped,
    L3SecurityOnly,
}

/// Mandatory safety-path axis (SecurityFailClosed is permanently uncached and always fails closed)
pub enum SafetyPathMode {
    Standard,
    SecurityFailClosed,
}

/// SEC13-06 Biba/Denning integrity/taint lattice axis (T0 canonical .. T4 untrusted; monotonic supremum)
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
- **Strict three-axis orthogonal decoupling (`DegradeLevel` / `SafetyPathMode` / `TaintLevel`)**: `SR18-05` degradation state (`L0..L3`), mandatory safety-path mode (`Standard` / `SecurityFailClosed`), and `SEC13-06` taint level (`T0..T4`) MUST be carried as three independent orthogonal fields rather than aliased into a single mutually exclusive enum; escalating `DegradeLevel` MUST NEVER relax `SafetyPathMode` or downgrade `TaintLevel`.
- **`auth_ctx_digest` canonicalization**: Authorization context digests **MUST** be computed using `RFC 8785` JCS canonical serialization followed by `HMAC-SHA256`; non-canonical JSON or non-cryptographic hashes (`xxhash-rust`) are forbidden.
- **Fail-closed configuration validation**: Any missing, out-of-bounds, unknown enum value, external URL without `allow_external_egress = true`, or non-local backend binding for the I-12 security sentinel MUST return `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` (mapped to `INVARIANT_FATAL`) at startup/reload and refuse service.

#### 5.2 `ADR-TEC-009` 5-Class Closed Error Mapping

All internal and backend failures MUST normalize into the 5 closed error classes defined in `ADR-TEC-009`, paired with a controlled `GateSubReason`:

| `ADR-TEC-009` Closed Error Class | `GateSubReason` Variants | Semantics and Handling |
| :--- | :--- | :--- |
| `AUTHZ_DENIED` | `AuthCtxDigestInvalid`, `CrossScopeBatchRejected`, `ExternalEgressBlocked`, `SecurityPayloadEgressDenied`, `SafetyPathViolation`, `TaintDowngradeRejected` | Auth digest mismatch, cross-scope batching, unapproved external egress, forbidden security payload egress, safety-path violation, or illegal taint downgrade; immediate fail-closed, non-retryable |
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
- **`L2` confidence cap**: When `degrade_level == DegradeLevel::L2UncertainCapped`, calibrated confidence MUST be clamped below the `L2` cap `[TO_VALIDATE]` so degraded output never masquerades as high-confidence canonical output; `DegradeLevel` transitions MUST NEVER relax `SafetyPathMode` or downgrade `TaintLevel` (`T0..T4`).

### 7. `SSOT-5 #4246` 16-Tuple Cache Hard-Lock (Disabled in v1)

- v1 hard-locks `AIMBA_DECISION_CACHE_MODE="disabled"`; any other value fails startup with `INVARIANT_FATAL / CacheModeLockViolated`.
- Enabling caching in a future version requires full validation of the `SSOT-5 #4246` 16-tuple key space (`scope_id`, `tenant_id`, `policy_version`, `auth_ctx_digest`, composite `(taint_level, degrade_level)` integrity/degradation dimension, `backend_kind`, `model_id`, `model_checksum`, `wire_mode`, `calibration_version`, `z0_t_eff_digest`, `hard_floor_mask`, `query_digest`, `candidate_id`, `candidate_rev`, `vec_channel_status`), independent review, and invalidation proof.
- **Security paths permanently uncached**: `safety_path_mode == SafetyPathMode::SecurityFailClosed` and I-12 security sentinel paths are permanently uncached regardless of `AIMBA_DECISION_CACHE_MODE`.

### 8. Concurrency, Backpressure, Cancel Stride, and `SR18-05` Security Reserve

- **Execution modes and zero async blocking**: Supports `inline` (tiny synchronous tests/lightweight calls only) and a bounded CPU worker pool; blocking ONNX inference MUST NEVER run directly on Tokio async worker threads. The pool uses non-blocking `try_send`, returning `DEPENDENCY_UNAVAILABLE / BusyFallback` immediately when saturated.
- **16-candidate cancel/deadline stride**: The batch loop checks `cancel_token` and `remaining_budget_ms` every `cancel_check_stride` candidates (default `16 [TO_VALIDATE]`), aborting immediately and discarding partial results upon cancellation or budget exhaustion.
- **`SR18-05` security reserved memory**: Configured via the single canonical cross-domain env var `AIMBA_DG_SECURITY_GATE_RESERVED_MB` (mapped to `security_gate_reserved_mb`, `16/32/64 MB [TO_VALIDATE]` tiers) to reserve dedicated memory for the I-12 security sentinel; under `DegradeLevel::L3SecurityOnly` pressure, non-security advisory paths (such as Domain 4b) shed first so retrieval or Compiler backpressure never starves security gating.

### 9. Environment Variable Table

| Environment Variable | Default | Allowed Values / Description |
| :--- | :--- | :--- |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` | `local_onnx` \| `http_systemone`; invalid values trigger `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` |
| `AIMBA_DG_LOCAL_ONNX_MODEL_PATH` | Empty (required for `local_onnx`) | Local INT8 ONNX model path; MUST pass SHA-256 verification |
| `AIMBA_DG_HTTP_BASE_URL` | Empty | `HttpSystemOneBackend` **service root URL (MUST NOT include trailing `/v1`)**; startup validation strips all trailing `/` (`trim_end_matches('/')`) and rejects trailing `/v1` with `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`; request path is fixed as `{base}/v1/systemone` or `{base}/v1/chat/completions` per `wire_mode` |
| `AIMBA_DG_HTTP_MODEL` | Empty | Local or remote HTTP model identifier |
| `AIMBA_DG_HTTP_WIRE_MODE` | `systemone` | `systemone` (`/v1/systemone`) \| `chat_json` (`/v1/chat/completions` JSON passthrough) |
| `AIMBA_DG_HTTP_API_KEY_SECRET_REF` | Empty | Optional `SecretRef` (allowlisted `env://` prefix or `file://` absolute path/`0600`/no symlink traversal only); rejects plaintext keys and unprefixed bare env var names, mandatory log redaction |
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
| `AIMBA_DG_L2_CONF_CAP` | `0.75 [TO_VALIDATE]` | Confidence ceiling under `DegradeLevel::L2UncertainCapped` |
| `AIMBA_DG_SECURITY_GATE_RESERVED_MB` | `32 [TO_VALIDATE]` | `SR18-05` `L3` reserved memory for I-12 security sentinel (`16/32/64 MB [TO_VALIDATE]`); single canonical cross-domain env var (per-domain aliases forbidden; missing/invalid triggers `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`) |

### 10. Acceptance Gates

| Gate ID | Scope and Mandatory Pass Criteria |
| :--- | :--- |
| `GATE-DG-01` | **Contract and supply-chain gate (`LocalOnnxBackend` split into M1/M2)**: `cargo deny check` and `cargo tree -p aimba-decision-gate -e features` hit zero denied crates; default feature build contains zero `ureq`/HTTP stack, while optional `http-systemone` reuses a mature lightweight sync HTTP client (no hand-rolled raw TCP HTTP/1.1 state machine); `DecisionBackend` has strictly 2 concrete implementations (`LocalOnnxBackend` and `HttpSystemOneBackend`); no 8th hexagonal port and zero `ModelProvider` (`I-03`) modification. **M1** validates the thin contract shell only; **M2** MUST load real INT8 `.onnx` + SHA-256 and record measured P50/P99 & RSS before clearing `stub / unverified`. |
| `GATE-DG-02` | **Correctness, determinism, and isolation gate**: Full `ADR-TEC-009` 5-class closed error coverage; cross-scope batching returns `AUTHZ_DENIED / CrossScopeBatchRejected` 100%; invalid config returns `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` 100%; unapproved external URLs fail closed with zero secret leakage in logs; `0.0%` option-order flip and deterministic `(quantized_score_desc, doc_id_asc, chunk_id_asc)` sorting pass; Hard Floor and `L2` cap enforced. |
| `GATE-DG-09` | **Concurrency, backpressure, degradation, and cache hard-lock gate (sole canonical definition)**: Zero Tokio async worker blocking; saturated pool returns `BusyFallback` 100%; 16-candidate cancel/deadline stride verified; in-flight revocation/Forget pass-through `= 0%`; `L2 <= 5s` neural model release; under `SR18-05` `L3` pressure non-security advisory paths (e.g., Domain 4b) shed first with zero crowding of `AIMBA_DG_SECURITY_GATE_RESERVED_MB`; `AIMBA_DECISION_CACHE_MODE` locked to `disabled` in v1 with `SafetyPathMode::SecurityFailClosed` paths permanently uncached. |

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
- `vm-43-ubuntu` live baseline (`2026-12-28` measured): 4 vCPU `AMD EPYC 7K62` (`AVX2` only, no `AVX-512`/`VNNI`), `3.6 GiB RAM` (`~1.1 GiB` available), no GPU; dual INT8 model residency faces tight memory headroom and requires prioritized **S1/S2** validation on this node tier (fallback: keep only `prompt-injection-guard-small` resident and lazy-load `mDeBERTa` or route to `HttpSystemOneBackend`).
