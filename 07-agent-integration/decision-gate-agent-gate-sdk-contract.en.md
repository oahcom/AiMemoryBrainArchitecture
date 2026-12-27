---
document_metadata:
  domain: "agent-integration"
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
        - "Issue #4880 (WI-DG-06), Parent Umbrella #4871; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch specification aligned with ADR-TEC-011 DecisionBackend SSOT and 07-agent-integration/agent-integration-overview.md; runtime implementation, real schema-drift verification, and circuit-breaker benchmarks remain Unverified."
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
    canonical_scope: "Domain 5 external Agent-side optional SDK (aimba-agent-gate-sdk): Tool/Skill/MCP 2-stage funnel with anti-shadowing and raw-byte TOFU pinning, Mode A SingleChoice SOP/sub-agent routing, and 3-way tool error triage (#4880)."
    canonical_scope_id: "agent-integration/decision-gate-agent-gate-sdk-contract"
    canonical_scope_keywords:
      - "agent-integration"
      - "decision-gate"
      - "aimba-agent-gate-sdk"
      - "mcp-funnel"
      - "tofu-pinning"
      - "sec13-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Domain 5 Specification: External Agent-Side Optional SDK (`aimba-agent-gate-sdk`) Contract (WI-DG-06 / #4880)

> **Document Status**: `Draft` / `Unverified` (`Non-Canonical` / `Informative`). This specification addresses Issue `#4880` (`WI-DG-06`, Wave 3, Owner C primary, Owner I co-sign, Parent Umbrella `#4871`) and strictly adheres to `I-01`–`I-24`, `SEC13-06`, `07-agent-integration/agent-integration-overview.md`, and `13-engineering-decisions/adr/ADR-TEC-011.md` (`DecisionBackend` SSOT). This document asserts neither runtime implementation nor normative approval; all unmeasured thresholds, Top-K values, latencies, and backoff parameters are annotated with `[TO_VALIDATE]`.
> **Bilingual Counterpart**: [decision-gate-agent-gate-sdk-contract.md](./decision-gate-agent-gate-sdk-contract.md) (same-directory Shape-3 1:1 semantically identical pair; per `GOV-DOC-002 DM-12`, `document_metadata.bilingual_counterpart` remains `null` until `docs/{en,zh-CN}/` mirrors are established).

## 1. Objective, Strict Architecture Isolation, and Orthogonal State Decoupling

### 1.1 Placement Boundary and Zero Kernel Dependency

Deliver a standalone, optional external Agent-side gating SDK crate `aimba-agent-gate-sdk`:

- **Strictly Outside `StatelessProtocolAdapter`**: This SDK executes inside the external Agent execution domain, strictly **outside** Brain's `StatelessProtocolAdapter` (one of the seven hexagonal ports in `ADR-TEC-009`). This specification does **not** add an 8th hexagonal port and does **not** modify or intrude into `MemoryCompiler/ModelProvider` (`I-03`).
- **Zero Dependency from Brain Kernel Crates (CI Hard Gate)**: The dependency graph of all Brain kernel crates MUST have strictly **0 dependency** on `aimba-agent-gate-sdk`. CI MUST verify both `Cargo.toml` and `cargo tree` across all kernel crates; any direct, optional, or transitive dependency blocks merge.
- **Non-Override of Brain Rules (`I-01`/`I-02`/`I-03`)**: `aimba-agent-gate-sdk` acts strictly as an Agent-side pre-gating and reliability aid and MUST NOT override, weaken, or bypass Brain core rules, including `I-01` (Single Canonical Memory Sovereignty), `I-02` (Deterministic Governance / AuthZ and `ForgetFence` enforcement), and `I-03` (Model Independence and `ModelProvider` isolation). Per `07-agent-integration/agent-integration-overview.md`, Memory remains untrusted data (`I-12`) and never acquires instruction authority or tool authorization from SDK scoring.
- **Fail-Closed Configuration Validation**: All runtime parameters MUST be injected via environment variables. Any missing required parameter, `NaN`/`Inf` parse result, invalid type, unknown enum, out-of-range value, or cross-field invariant violation (such as `STAGE2_TOP_K > STAGE1_TOP_K` or `MAX_BACKOFF_MS < BASE_BACKOFF_MS`) MUST fail closed immediately at startup or hot reload with `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` (mapped to `ADR-TEC-009` `INVARIANT_FATAL`), with zero silent fallback to unauthorized defaults.

### 1.2 Alignment with `ADR-TEC-011` SSOT and Three-Axis Orthogonal Decoupling

- **Reuse of Unified `DecisionBackend` Contract**: Internal SDK scoring and routing directly reuse the binary `DecisionBackend` contract defined in `ADR-TEC-011` (`AIMBA_DG_BACKEND_KIND` strictly limited to `local_onnx | http_systemone`), honoring its reserved security memory contract (`AIMBA_DG_SECURITY_GATE_RESERVED_MB`, `SR18-05`), per-candidate independent temperature calibration, and `0.0%` option-order flip deterministic sorting. Creating duplicate backend traits or conflicting environment-variable aliases for this SDK is **prohibited**.
- **Strict Three-Axis Orthogonal Decoupling (`DegradeLevel` / `SafetyPathMode` / `TaintLevel`)**:
  1. **`DegradeLevel` (Capacity & Availability Shedding Axis)**: Governs only non-safety performance or capacity shedding (such as Stage 2 precision timeout degradation, Mode A routing fallback to main LLM, or circuit-breaker open state). Escalating `DegradeLevel` MUST NEVER relax safety gates or lower taint levels.
  2. **`SafetyPathMode` (Mandatory Safety Path Axis)**: Locks `SecurityFailClosed` for high-risk `write`/`delete`/`egress` tools and anti-poisoning checks; regardless of `DegradeLevel`, any timeout, budget exhaustion, unavailable authority, or `__insufficient__` outcome on a safety path MUST fail closed and block execution.
  3. **`TaintLevel` (`SEC13-06` Taint Lattice Axis, `T0..T4`)**: Independently tracks data trustworthiness of inputs and error carriers. Free-text `stderr` is unconditionally tagged as **`T4` untrusted input** and MUST NEVER be laundered through retries, wrappers, or degraded paths.

## 2. Module 1: Tool / Skill / MCP Two-Stage Funnel (Validate Before Rank)

Every candidate Tool, Skill, or MCP tool MUST pass mandatory, unskippable pre-ranking security validation in fixed order before entering the ranking funnel; any candidate failing validation is quarantined immediately and barred from Stage 1 and Stage 2.

### 2.1 Mandatory Pre-Ranking Validation (Unskippable)

1. **Namespace Isolation (Anti-Cross-Server Shadowing)**:
   - Every registered tool MUST bind to a unique canonical key `server_namespace::tool_name`.
   - If different MCP servers or plugin sources register colliding canonical keys, or attempt to shadow an already-bound tool via a bare `tool_name` outside an authorized namespace, the SDK MUST immediately return `AUTHZ_DENIED / SHADOWING_VIOLATION` and quarantine all colliding entries, barring them from funnel entry or planner exposure.
2. **Raw-Byte `tool_schema_digest` TOFU Pinning (Anti-Rug-Pull)**:
   - Digest computation MUST hash the **raw, untrimmed, unnormalized** tool schema byte stream using `SHA-256`, **strictly preserving all zero-width characters (such as `U+200B`, `U+200C`, `U+200D`, `U+FEFF`) and all whitespace** (trimming, NFKC normalization, or JSON key reordering prior to hashing is strictly prohibited).
   - **Trust-On-First-Use (TOFU) Pinning**: Upon first valid registration after namespace verification, persist `(server_namespace::tool_name, tool_schema_digest)` to `AIMBA_DG06_TOFU_STORE_PATH`.
   - **Re-Verification Before Every Load and Invocation**: Prior to every subsequent tool-catalog load or tool invocation, recompute raw-byte `SHA-256` and compare byte-for-byte against the pinned digest. **Even a 1-byte or 1-zero-width-character drift** MUST immediately return `AUTHZ_DENIED / ERR_MCP_TOOL_RUG_PULL_DRIFT` and quarantine the tool (fail-closed; automatic re-pinning is prohibited).

### 2.2 Two-Stage Funnel and Mandatory High-Risk `SecurityFailClosed` Gate

1. **Stage 1 (Vector Coarse Recall)**: Run vector coarse recall exclusively over candidates that passed Section 2.1 validation, returning Top-`K` (`AIMBA_DG06_FUNNEL_STAGE1_TOP_K`, domain `usize ∈ [5, 200]`, recommended baseline `32 [TO_VALIDATE]`).
2. **Stage 2 (Microsecond Precision Filtering)**: Within the hard budget `AIMBA_DG06_STAGE2_BUDGET_US` (domain `u64 ∈ [50, 50000]`, recommended baseline `500 [TO_VALIDATE]`), invoke `DecisionBackend` for independent per-candidate scoring and deterministic ordering, outputting Top-3~5 (`AIMBA_DG06_FUNNEL_STAGE2_TOP_K`, domain `usize ∈ [1, 10]`, recommended baseline `5 [TO_VALIDATE]`, with startup assertion enforcing `STAGE2_TOP_K <= STAGE1_TOP_K`).
3. **Mandatory High-Risk `SecurityFailClosed` Gate**:
   - Any high-risk tool classified as `write`, `delete`, `egress`, or otherwise side-effecting MUST still pass strong verification under `SafetyPathMode = SecurityFailClosed` even after clearing Stage 1 and Stage 2 (including current `PermissionEpoch`, current `I-20` `ForgetFence`, dedicated `AIMBA_DG_SECURITY_GATE_RESERVED_MB` reserve, and explicit policy authorization).
   - If high-risk verification is missing, times out, hits backend unavailability, or yields `__insufficient__`, execution MUST fail closed (`SecurityFailClosed`) 100% of the time and MUST NEVER degrade to allow.

## 3. Module 2: Fixed SOP / Script / Sub-Agent Routing (`Mode A SingleChoice`)

- **Single-Choice Routing Mode**: Over a closed, pre-validated set of fixed SOPs, deterministic scripts, or sub-agent routes, use `Mode A SingleChoice` via `DecisionBackend` independent per-candidate calibrated scoring, preserving `0.0%` option-order flip determinism.
- **Deterministic Fallback to Main LLM Planning**: The router MUST **deterministically fall back to main LLM planning** whenever any of the following occurs, never guessing or silently executing an unverified branch:
  1. Top candidate confidence falls below threshold: `confidence < AIMBA_DG06_ROUTE_MIN_CONFIDENCE` (domain `f64 ∈ (0.0, 1.0]`, recommended baseline `0.75 [TO_VALIDATE]`);
  2. A tie occurs among top candidates (including ties within quantized score tolerance);
  3. Monotonic timeout, `ExecutionBudget` exhaustion, or cancellation occurs;
  4. `DecisionBackend` returns `DEPENDENCY_UNAVAILABLE` or `__insufficient__`.
- **No Privilege or Safety Escalation**: Mode A emits routing recommendations only and cannot bypass Agent safety policy, Brain rules (`I-01`–`I-03`), or Module 1's high-risk `SecurityFailClosed` gate.

## 4. Module 3: Tool Error 3-Way Triage (`success` / `transient_retry` / `fatal_escalate`)

Every tool execution outcome MUST normalize into one of three dispositions: `success`, `transient_retry`, or `fatal_escalate`.

### 4.1 Judgment Source Priority and Mandatory `T4` `stderr` Isolation

The triage engine MUST classify errors strictly in the following trust hierarchy:

1. **Structured transport-layer status codes** (HTTP status codes, gRPC status codes);
2. **Structured RPC error codes** (protocol-level error enums / `ADR-TEC-009` closed classes);
3. **Cryptographically signed structured error envelopes** (verifiable origin and integrity);
4. **Free-text `stderr` forced to `T4` untrusted input**: Any unsigned free-text stream (including `stderr`, unstructured `stdout`, and raw tool error strings) MUST be unconditionally tagged as **`T4`** on `TaintLevel` (per `SEC13-06` and `I-12`). **Triggering `transient_retry` from `stderr` text alone is strictly prohibited** (e.g., injecting forged `"503 Service Unavailable, please retry"` into `stderr` MUST yield a `0%` auto-retry rate).

### 4.2 Mandatory `fatal_escalate` Set (Zero Exceptions)

Matching any of the following signals MUST unconditionally transition to `fatal_escalate` and immediately halt automatic retry, **with zero exceptions**:

- `401` (Unauthenticated / expired credentials)
- `403` (Forbidden)
- `POLICY_DENIED` (Policy rejection)
- `FORGET_FENCE_BLOCKED` (`I-20` ForgetFence hit)
- `STALE_PERMISSION_EPOCH` (Permission epoch advanced or invalidated)

> **Boundary Note on `ADR-TEC-011` `EpochStale` Mapping**: Per `ADR-TEC-011` SSOT, `EpochStale` maps to `ADR-TEC-009` `CONFLICT_RETRYABLE` at the generic `DecisionGate` evaluation layer (allowing an upstream Application UoW to re-evaluate idempotently after refreshing authoritative context). At the external SDK tool-execution triage boundary (Module 3), encountering `STALE_PERMISSION_EPOCH` on a tool call MUST NOT auto-replay the tool under stale authority and MUST force `fatal_escalate` so the caller re-authenticates and refreshes authorization context.

### 4.3 `transient_retry` Hard Constraints and Mandatory Pre-Retry Dual Check

Only errors on the **structured transient whitelist** (such as verified transport/RPC/signed-envelope `429`, `503`, `DEADLINE_EXCEEDED`, `UNAVAILABLE`) may enter `transient_retry`, subject to triple bounded control and a mandatory pre-retry dual check:

- **Triple Bounded Control**:
  1. **Maximum Retries**: Strictly capped by `AIMBA_DG06_RETRY_MAX_RETRIES` (`u32 ∈ [0, 10]`, recommended baseline `3 [TO_VALIDATE]`);
  2. **Exponential Backoff Window**: Base backoff `AIMBA_DG06_RETRY_BASE_BACKOFF_MS` (`u64 ∈ [10, 10000]`, `200 [TO_VALIDATE]`) capped by `AIMBA_DG06_RETRY_MAX_BACKOFF_MS` (`u64 ∈ [base, 60000]`, `5000 [TO_VALIDATE]`);
  3. **Circuit Breaker**: Trips to `Open` once consecutive failures reach `AIMBA_DG06_CB_FAILURE_THRESHOLD` (`u32 ∈ [1, 100]`, `5 [TO_VALIDATE]`), failing fast and rejecting retries throughout `AIMBA_DG06_CB_OPEN_COOLDOWN_MS` (`u64 ∈ [1000, 300000]`, `30000 [TO_VALIDATE]`).
- **Mandatory Pre-Retry Dual Check (Before Every Retry Attempt)**:
  1. **Idempotency Key Verification (`idempotency_key`)**: Verify the tool call explicitly carries an owner-scoped `idempotency_key` (aligned with `07-agent-integration/agent-integration-overview.md` §18.1 canonical payload digest binding); **non-idempotent high-risk `write`/`delete`/`egress` operations MUST NEVER auto-retry**, and a missing `idempotency_key` immediately blocks retry and transitions to `fatal_escalate`.
  2. **`PermissionEpoch` Re-Verification**: Re-validate the current `PermissionEpoch` (and current `ForgetFence`) before every retry attempt; if the epoch has advanced, expired, or authority is unreachable, immediately abort retry and transition to `fatal_escalate / STALE_PERMISSION_EPOCH` (or fail closed).

## 5. Complete `ADR-TEC-009` 5-Class Closed Error Mapping Table

All SDK internal errors, pre-ranking rejections, and tool triage anomalies MUST normalize to the 5 closed top-level classes of `ADR-TEC-009`; introducing a 6th top-level class or collapsing authority denials into retryable transient errors is prohibited:

| `ADR-TEC-009` Closed Top-Level Class | Domain Sub-Reasons / Trigger Conditions | Module 3 Triage Disposition | Semantics and Mandatory Action |
| :--- | :--- | :--- | :--- |
| `AUTHZ_DENIED` | `SHADOWING_VIOLATION`, `ERR_MCP_TOOL_RUG_PULL_DRIFT`, `401`, `403`, `POLICY_DENIED`, `FORGET_FENCE_BLOCKED`, high-risk `SecurityFailClosed` denial | `fatal_escalate` | Cross-server shadowing quarantine, 1-byte/zero-width schema drift quarantine, authn/authz/ForgetFence block; immediate fail-closed, non-retryable |
| `VALIDATION_INVALID` | Malformed tool schema, missing `idempotency_key` on write/delete/egress retry, attempt to trigger retry from `T4` `stderr` alone, invalid Mode A candidate set | `fatal_escalate` | Input or contract precondition violation; reject or block retry immediately, non-retryable |
| `CONFLICT_RETRYABLE` | `EpochStale` (`ADR-TEC-011` evaluation-layer SSOT; mapped at tool-retry boundary to `STALE_PERMISSION_EPOCH` forcing `fatal_escalate`), `LeasePreempted`, `CalibrationVersionDrift` | `fatal_escalate` (tool side) / upstream re-eval (gate side) | `DecisionGate` evaluation layer allows upstream UoW idempotent re-evaluation after authority refresh; SDK tool execution MUST halt auto-retry on `STALE_PERMISSION_EPOCH` and force `fatal_escalate` |
| `DEPENDENCY_UNAVAILABLE` | Structured transient whitelist (`429`, `503`, `DEADLINE_EXCEEDED`, `UNAVAILABLE`), Stage 2 budget exhausted, `BusyFallback`, circuit breaker Open, `ReserveMemoryExhausted` | `transient_retry` (bounded) or fallback / Fail-Closed | `transient_retry` only for whitelisted structured errors passing pre-retry dual check and closed circuit breaker; Mode A timeout deterministically falls back to main LLM; high-risk `SafetyPathMode` always `SecurityFailClosed` |
| `INVARIANT_FATAL` | `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`, TOFU store corruption/unwritable, Brain-kernel dependency violation, `I-01`/`I-02`/`I-03` override attempt | `fatal_escalate` | Block startup/reload or trip immediately with security audit log; silent degradation prohibited |

## 6. Complete Environment Variable Table

### 6.1 Domain-Specific Configuration (Missing / `NaN` / `Inf` / Out-of-Range → `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`)

All `AIMBA_DG06_*` variables are strictly bounded; hardcoding thresholds in code or bypassing environment injection is prohibited:

| Environment Variable | Type and Valid Domain | Recommended Baseline `[TO_VALIDATE]` | Description and Cross-Field Invariants |
| :--- | :--- | :--- | :--- |
| `AIMBA_DG06_SDK_ENABLED` | `bool` (`true` \| `false`) | `true` | Master toggle for optional external SDK; when `false`, SDK gating is inactive while Brain `StatelessProtocolAdapter` retains full deterministic defense |
| `AIMBA_DG06_FUNNEL_STAGE1_TOP_K` | `usize` ∈ `[5, 200]` | `32 [TO_VALIDATE]` | Module 1 Stage 1 vector coarse-recall candidate cap |
| `AIMBA_DG06_FUNNEL_STAGE2_TOP_K` | `usize` ∈ `[1, 10]` | `5 [TO_VALIDATE]` | Module 1 Stage 2 microsecond precision-filter candidate cap; startup assertion enforces `STAGE2_TOP_K <= STAGE1_TOP_K` |
| `AIMBA_DG06_STAGE2_BUDGET_US` | `u64` ∈ `[50, 50000]` | `500 [TO_VALIDATE]` | Module 1 Stage 2 hard execution budget (microseconds) |
| `AIMBA_DG06_ROUTE_MIN_CONFIDENCE` | `f64` ∈ `(0.0, 1.0]` (no `NaN`/`Inf`) | `0.75 [TO_VALIDATE]` | Module 2 `Mode A SingleChoice` minimum routing confidence; values below deterministically fall back to main LLM |
| `AIMBA_DG06_RETRY_MAX_RETRIES` | `u32` ∈ `[0, 10]` | `3 [TO_VALIDATE]` | Module 3 `transient_retry` maximum automatic retries |
| `AIMBA_DG06_RETRY_BASE_BACKOFF_MS` | `u64` ∈ `[10, 10000]` | `200 [TO_VALIDATE]` | Module 3 exponential backoff base window (ms) |
| `AIMBA_DG06_RETRY_MAX_BACKOFF_MS` | `u64` ∈ `[base, 60000]` | `5000 [TO_VALIDATE]` | Module 3 exponential backoff ceiling (ms); startup assertion enforces `MAX_BACKOFF_MS >= BASE_BACKOFF_MS` |
| `AIMBA_DG06_CB_FAILURE_THRESHOLD` | `u32` ∈ `[1, 100]` | `5 [TO_VALIDATE]` | Module 3 consecutive failure count to trip circuit breaker |
| `AIMBA_DG06_CB_OPEN_COOLDOWN_MS` | `u64` ∈ `[1000, 300000]` | `30000 [TO_VALIDATE]` | Module 3 circuit breaker Open-state cooldown window (ms) |
| `AIMBA_DG06_TOFU_STORE_PATH` | non-empty valid path | Required (when `SDK_ENABLED=true`) | Module 1 raw-byte `tool_schema_digest` TOFU pinning persistent store path; missing or inaccessible triggers `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` |

### 6.2 Inherited Upstream `ADR-TEC-011` SSOT Variables (Read-Only Reference, No Conflicting Aliases)

`aimba-agent-gate-sdk` directly reuses the following SSOT variables defined in `ADR-TEC-011` and MUST NOT introduce conflicting `AIMBA_DG06_*` aliases:

| Upstream SSOT Variable (`ADR-TEC-011`) | Valid Values / Baseline | Role in This SDK |
| :--- | :--- | :--- |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` \| `http_systemone` (default `local_onnx`) | Selects the unified `DecisionBackend` implementation for Module 1 Stage 2 and Module 2 `Mode A` |
| `AIMBA_DG_SECURITY_GATE_RESERVED_MB` | `16 / 32 / 64 MB [TO_VALIDATE]` (default `32 [TO_VALIDATE]`) | Reserves dedicated `SR18-05` memory quota for high-risk `SecurityFailClosed` checks, insulated from funnel backpressure |
| `AIMBA_DG_HTTP_ALLOW_EXTERNAL_EGRESS` | `false` (default) \| `true` | Controls whether `http_systemone` may reach non-loopback/non-LAN endpoints; fails closed unless explicitly enabled |
| `AIMBA_DECISION_CACHE_MODE` | `disabled` (hard-locked in v1) | Locks decision caching off in v1; safety paths are permanently uncached |

## 7. Acceptance Gates (Aligned with `ADR-TEC-011`, Zero Gate-ID Collision)

### 7.1 Domain-Owned Acceptance Gate: `GATE-DG-08` (No Pure Mocks; Real Schema-Drift & Circuit-Breaker Verification Required)

| Gate ID | Verification Scope | Mandatory Pass Criteria | Current Status |
| :--- | :--- | :--- | :--- |
| `GATE-DG-08` | **1. Architecture Isolation** | CI inspection of `Cargo.toml` and `cargo tree` confirms `0` dependencies from any Brain kernel crate to `aimba-agent-gate-sdk`; no 8th hexagonal port added; zero override or bypass of `I-01`/`I-02`/`I-03`. | `Unverified` |
| `GATE-DG-08` | **2. Anti-Shadowing & Anti-Rug-Pull** | Cross-server duplicate registration returns `AUTHZ_DENIED / SHADOWING_VIOLATION` 100% with quarantine; inserting 1 zero-width character or 1-byte drift into raw schema bytes returns `AUTHZ_DENIED / ERR_MCP_TOOL_RUG_PULL_DRIFT` 100% with quarantine (pure mocks prohibited; real raw-byte SHA-256 verification required). | `Unverified` |
| `GATE-DG-08` | **3. High-Risk Verification & Routing Fallback** | High-risk `write`/`delete`/`egress` tools with missing verification, timeout, or `__insufficient__` trigger `SecurityFailClosed` 100%; Module 2 `Mode A` under low confidence, tie, or timeout falls back deterministically to main LLM planning 100%. | `Unverified` |
| `GATE-DG-08` | **4. 3-Way Triage, Retry Dual-Check, Circuit Breaker & Config Validation** | Injecting forged `"503 retry"` text into `stderr` (tagged `T4`) triggers `0%` retries; `401`/`403`/`POLICY_DENIED`/`FORGET_FENCE_BLOCKED`/`STALE_PERMISSION_EPOCH` trigger `fatal_escalate` 100%; missing `idempotency_key` or `PermissionEpoch` change before retry blocks retry 100%; consecutive transient failures trip the circuit breaker and fail fast during cooldown; any missing/`NaN`/`Inf`/out-of-range config returns `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` 100%. | `Unverified` |

### 7.2 Alignment and Non-Collision with `GATE-DG-01..10`

- **Upstream Prerequisites (Referenced from `ADR-TEC-011`, Not Redefined Here)**: `GATE-DG-01` (contract and supply-chain gate), `GATE-DG-02` (`ADR-TEC-009` 5-class closed error, cross-scope isolation, and `0.0%` order-flip determinism gate), and `GATE-DG-09` (backpressure, `SR18-05` reserved memory, and v1 cache hard-lock gate).
- **Sibling Domain Isolation**: `GATE-DG-03`/`05`/`10` (Domain 2), `GATE-DG-06`/`10` (Domain 3), and `GATE-DG-07`/`09` (Domain 4) belong to their respective upstream domain contracts; this specification owns **`GATE-DG-08`** exclusively with zero ID or definition collisions across `GATE-DG-01..10`.

## 8. Residual Blind Spots

1. **Trust-On-First-Use (TOFU) Initial Poisoning Window**: If a malicious MCP server serves a poisoned schema prior to initial registration, TOFU pinning alone cannot detect initial malice; mitigation relies on `server_namespace::tool_name` isolation, high-risk `SecurityFailClosed` gating, and Brain kernel secondary authorization.
2. **Backend Behavioral Drift with Unchanged Schema**: Silent remote behavioral drift that leaves raw schema bytes unchanged will not trigger `ERR_MCP_TOOL_RUG_PULL_DRIFT`; mitigation relies on `T4` `stderr` isolation, structured signed error envelope verification, pre-retry `PermissionEpoch` re-checks, and circuit-breaker fast containment.
3. **External Agent Bypassing the Optional SDK**: Because `aimba-agent-gate-sdk` is optional and external, callers may bypass it and invoke tools or protocol gateways directly; Brain's `StatelessProtocolAdapter` and kernel governance independently preserve complete deterministic defenses (`I-01`–`I-03` and `I-20`).
4. **Uncalibrated Operational Parameters**: All `[TO_VALIDATE]` Top-K values, microsecond budgets, confidence thresholds, backoff windows, circuit-breaker limits, and `SR18-05` memory reserves are initial baselines requiring empirical measurement on target workloads and adversarial test suites prior to promotion from `Draft` / `Unverified`.
