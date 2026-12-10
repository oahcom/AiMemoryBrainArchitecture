---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Owner A (Primary, System Architecture/Release Governance); Owner C/D/E/F/G/H/I (Cross-Domain Co-Review)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-461/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3766 (CM19-06); Owner adjudication and runtime verification pending (Root blob b9bdb058f816bc01164e6064be9bdeeb1b1a2873)."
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
    canonical_scope: "cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract"
    canonical_scope_id: "architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract"
    canonical_scope_keywords:
      - "cm19-06"
      - "failure-isolation"
      - "push-first"
      - "a-dev-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md"
---

# Cross-Component 7-Axis Failure Isolation, Push-First/Bounded-Pull Telemetry, and A-DEV-01 Boundary Conformance Contract

- Source: [Normative source specification](../../../01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md)
- Source revision: b9bdb058f816bc01164e6064be9bdeeb1b1a2873
- Owner: Owner A (Primary, System Architecture/Release Governance); Owner C/D/E/F/G/H/I (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3766` (`CM19-06`); invariants `I-01`, `I-03`, `I-06`, `I-07`, `I-10`, `I-12`, `I-13`, `I-15`, `I-16`, `I-17`, `I-18`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `01-system-architecture/system-boundaries.md`, `01-system-architecture/system-overview.md`, `01-system-architecture/component-interactions.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `CM19-06` normative gaps for Issue `#3766` on baseline `origin/release/2026-12-11` (invariants `I-01`, `I-03`, `I-06`, `I-07`, `I-10`, `I-12`, `I-13`, `I-15`, `I-16`, `I-17`, `I-18`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and the three-layer architecture authority boundary in `system-boundaries.md §3.5`: normative architecture semantics reside solely in domains `01`–`10` and `13`, while `crates/**` has zero architecture authority (`rust-impl-out-of-scope`).

- **Non-overlap boundary**: This contract does not duplicate `CM16-05` (`#3494` proactive pre-activation / `DF-06`), `CM16-06` (`#3495` workload corpus & ablation), or `CM18-06` (`#3661` attention cost & SLO tiering). It focuses exclusively on formalizing:
  1. `system-boundaries.md §6` and `SB-03`: Push-First telemetry with bounded Pull/Heartbeat liveness, strict field allowlist, and anti-introspection denylist;
  2. `system-boundaries.md §9` and `component-interactions.md §4.1–§4.9, §7, §9`: 7-axis failure isolation, bulkhead boundaries, and non-fabrication invariants;
  3. `system-boundaries.md §10` (`#1–#9`) and `system-overview.md §12, §14`: declarative boundary acceptance conformance vectors `BA-01..BA-09` and the normative specification-layer `A-DEV-01` responsibility matrix.

### 1.1 Exact Baseline Gap Anchors

- `01-system-architecture/system-boundaries.md` §6 (L180–L187) & `SB-03` (L232): `CANDIDATE` Push-First + bounded Pull lacks explicit allowlist, rate/burst/backoff/heartbeat limits, payload cap, and anti-introspection denylist.
- `01-system-architecture/system-boundaries.md` §9 (L204–L212): 7-axis failure isolation is expressed as natural-language bullets without structured owner assignment, forbidden cascade rules, or fail-closed error codes.
- `01-system-architecture/system-boundaries.md` §10 (L214–L224): 9 boundary acceptance criteria lack declarative positive/negative conformance test vectors.
- `01-system-architecture/system-overview.md` §12 (L191–L199) & §14 (L216): `A-DEV-01` remains `NOT ESTABLISHED` without a closed specification-layer responsibility matrix separating normative authority from `A-OPEN-01` physical crate mapping.
- `01-system-architecture/component-interactions.md` §4.1–§4.9 (L151–L213) & §7 (L245–L252): local interaction failure modes and external 7-axis outages lack unified fail-closed error codes and explicit non-fabrication constraints.

## 2. Production Failure Modes Prevented

1. **FM-01 (Unbounded Pull degrading into private Agent/CoT introspection)**: Absence of a strict field allowlist and rate bounds allows high-frequency polling of hidden reasoning chains, model KV caches, or private Agent heap memory, and enables prospective `plan`/`intent` telemetry to be silently promoted into outcome facts (violates `I-03`, `I-06`, `I-13`).
2. **FM-02 (LLM/Compiler failure blocking synchronous Event persistence)**: Synchronous waiting on LLM inference or semantic extraction during Event Ingestion exhausts ingress worker pools and causes durably submitted Events to be rejected or lost (violates `system-boundaries.md §9`, `component-interactions.md §4.1–§4.2`, `I-01`, `I-07`).
3. **FM-03 (Brain fabricating fresh environment state on Environment Adapter failure)**: Disconnection of an Environment Adapter without exposing `ENVIRONMENT_OBSERVATION_STALE` leads the Brain or Runtime to optimistically fabricate current world state from expired snapshots or `pending_actions` (violates `I-06`, `I-15`).
4. **FM-04 (Skill Library failure cascading to Canonical Memory / Retrieval)**: Synchronous dependency of memory reads or writes on Skill Library resolution causes a Skill Library outage to cascade into global Canonical Memory or Retrieval unavailability, or allows memory references to trigger unauthorized skill execution (violates `system-boundaries.md §3.4`, `§9`, `I-01`, `I-03`).

## 3. Normative Field-Level Contracts

### 3.1 `BoundedTelemetryPushPullLivenessContract` (Closes `§6` and `SB-03`)

#### 3.1.1 Channel Hierarchy and Bounded Pull Purpose Scope

- The primary telemetry transport channel MUST be `push_first` from authenticated Agent Adapters and Environment Adapters into the BMCP Gateway and Memory Observer.
- The secondary channel `bounded_pull_and_heartbeat` MUST be strictly restricted to three enumerated purposes:
  1. `liveness_probe`: verify adapter reachability and freshness after heartbeat silence;
  2. `sequence_gap_reconciliation`: request missing bounded telemetry sequence ranges after a detected `stream_seq` gap;
  3. `reconnect_applied_version_sync`: reconcile the Adapter's last acknowledged `applied_context_version` following transport reconnection.
- Any pull request whose `pull_purpose` is absent or outside `{liveness_probe, sequence_gap_reconciliation, reconnect_applied_version_sync}` MUST fail closed with `ERR_CM19_06_INTROSPECTION_FORBIDDEN`, emit an auditable security denial record, and MUST NOT be executed.

#### 3.1.2 Bounded Rate, Backoff, Heartbeat, and Payload Parameters (`I-22`)

All quantitative rate, burst, backoff, heartbeat, and payload thresholds are empirical hardware/workload parameters and are explicitly marked `[TO_VALIDATE]` per `I-22`. No deployment may use unbounded or implicit infinite defaults.

| Parameter | Scope | Normative Constraint | Threshold Status |
|---|---|---|---|
| `max_pull_rate_per_min` | Per `(adapter_instance_id, stream_id)` | Positive finite integer; exceeding MUST return `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED` | `[TO_VALIDATE]` |
| `max_pull_burst` | Per `(adapter_instance_id, stream_id)` | Positive finite integer token-bucket ceiling; exceeding MUST return `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED` | `[TO_VALIDATE]` |
| `pull_backoff_base_ms` | Per failed or throttled pull | Positive finite milliseconds; exponential backoff base with jitter | `[TO_VALIDATE]` |
| `pull_backoff_max_ms` | Per failed or throttled pull | Positive finite milliseconds; MUST satisfy `pull_backoff_max_ms >= pull_backoff_base_ms` | `[TO_VALIDATE]` |
| `heartbeat_interval_ms` | Per active Adapter stream | Positive finite milliseconds; nominal liveness emission cadence | `[TO_VALIDATE]` |
| `heartbeat_timeout_ms` | Per active Adapter stream | Positive finite milliseconds; MUST satisfy `heartbeat_timeout_ms > heartbeat_interval_ms` | `[TO_VALIDATE]` |
| `max_pull_payload_bytes` | Per pull response envelope | Positive finite raw wire-byte ceiling enforced prior to parsing/deserialization; oversized payloads MUST be rejected fail-closed with `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED` and MUST NOT be truncated-and-accepted | `[TO_VALIDATE]` |
| `max_gap_reconcile_window` | Per `sequence_gap_reconciliation` call | Positive finite sequence-count ceiling; gaps exceeding window trigger bounded snapshot reconciliation | `[TO_VALIDATE]` |

#### 3.1.3 Strict Field Allowlist and Anti-Introspection Denylist

Telemetry pull responses MUST enforce default-deny field validation: only fields explicitly declared in `allowed_pull_fields[]` are permitted, and any field in `forbidden_introspection_fields[]` or absent from `allowed_pull_fields[]` MUST immediately fail closed with `ERR_CM19_06_INTROSPECTION_FORBIDDEN` and emit an auditable security denial record.

- **`allowed_pull_fields[]` (closed allowlist)**:
  - `stream_id`, `stream_seq`, `adapter_instance_id`, `environment_id`, `scope_id`
  - `context_id`, `applied_context_version`, `liveness_state`, `last_event_timestamp_utc`, `heartbeat_nonce`
  - `gap_range_start_seq`, `gap_range_end_seq`
  - `task_state_summary`, `prospective_plan_summary`, `prospective_intent_summary`, `pending_action_refs`, `uncertainty_level`, `risk_signals`, `environment_delta_digest`
- **`forbidden_introspection_fields[]` (explicit fail-closed denylist)**:
  - `hidden_chain_of_thought`
  - `raw_reasoning_tokens`
  - `private_agent_heap`
  - `raw_model_kv_cache`
  - `secret_credentials_or_tokens`
- **Epistemic separation of prospective fields**: `prospective_plan_summary`, `prospective_intent_summary`, and `pending_action_refs` MUST remain tagged as prospective state and MUST NOT be promoted into completed outcomes or canonical facts without separate outcome evidence (`ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED`).

#### 3.1.4 Monotonic `stream_seq` Ordering and Liveness State Machine

Each `(adapter_instance_id, stream_id)` stream MUST maintain a strictly monotonic unsigned 64-bit `stream_seq` high-water mark (`high_water_seq`). On adapter restart or reconnect where sequence continuity cannot be guaranteed, the adapter MUST allocate a new `stream_id` and MUST NOT reset `stream_seq` on an existing `stream_id`:

1. **In-order advance (`packet.stream_seq == high_water_seq + 1`)**: Accept telemetry, advance `high_water_seq`, refresh `last_heartbeat_ts`, and retain liveness state `HEALTHY`.
2. **Stale / duplicate / out-of-order (`packet.stream_seq <= high_water_seq`)**: MUST mark the packet `OUT_OF_ORDER_IGNORED` and MUST NOT overwrite or regress newer observed state or `applied_context_version`.
3. **Sequence gap (`packet.stream_seq > high_water_seq + 1`)**: MUST mark the stream `GAP_INCOMPLETE`, MUST NOT fabricate intermediate events or outcomes, and trigger bounded `sequence_gap_reconciliation` when `packet.stream_seq - high_water_seq - 1 <= max_gap_reconcile_window` `[TO_VALIDATE]`. If the gap exceeds `max_gap_reconcile_window`, the stream MUST transition `GAP_INCOMPLETE -> SNAPSHOT_RECONCILING` and MAY return to `HEALTHY` only upon receiving a bounded snapshot with `snapshot_seq > high_water_seq`, verified `applied_context_version` and `environment_delta_digest`, and full compliance with `allowed_pull_fields[]` and `max_pull_payload_bytes`; on snapshot failure or timeout, the stream MUST fail closed (retaining `GAP_INCOMPLETE` / transitioning to `HEARTBEAT_STALE` or `ENVIRONMENT_OBSERVATION_STALE`) and MUST NOT advance `high_water_seq` or fabricate missing events.
4. **Heartbeat expiry (`now - last_heartbeat_ts > heartbeat_timeout_ms`)**:
   - For Agent Adapter streams, MUST transition liveness state to `HEARTBEAT_STALE` and pause proactive state-dependent assumptions.
   - For Environment Adapter streams, MUST transition liveness state to `ENVIRONMENT_OBSERVATION_STALE`, MUST NOT fabricate fresh world state from expired snapshots or `pending_action_refs`, and MUST return `ERR_CM19_06_ENV_STATE_STALE` to any caller specifying `live_freshness_required=true` or omitting `live_freshness_required` on freshness-sensitive write/adjudication paths (default fail-closed; stale observation exposure requires explicit `live_freshness_required=false`).

### 3.2 `SevenAxisFailureIsolationMatrixContract` (Closes `§9` and `component-interactions.md §4`)

All 7 external and internal failure domains MUST be isolated as independent bulkheads under existing Owners `A–I` (no tenth Owner per `system-boundaries.md §16.3 / A4-2`, and one final adjudicator per decision point per `§16.4 / A4-3`).

| Axis ID | Failure Domain | Primary Owner | Co-Owners | `allowed_degradation` | `forbidden_cascade` | `non_fabrication_invariant` | `fail_closed_mandatory` | Mapped Error / Taxonomy (`§7`) |
|---|---|---|---|---|---|---|---|---|
| `AXIS-01-LLM` | LLM / Inference Runtime outage or timeout | `E` | `A, C, F` | Async compilation queued as `AcceptedPending`; lexical/structured retrieval without LLM re-ranking | MUST NOT block synchronous Event Ingress persistence or drop accepted Events | MUST NOT synthesize unverified model extractions or fake completion receipts | `false` (sync ingress unaffected; async compile retries) | `AcceptedPending` / `RetryableUnavailable` |
| `AXIS-02-COMPILER` | Memory Compiler outage or backpressure | `E` | `A, D` | Durable Events persist in Event Log as pending/retryable; existing Canonical Memory remains readable | MUST NOT erase, reject, or corrupt durably accepted Events; MUST NOT bypass lifecycle authority | MUST NOT emit canonical commits or fabricated provenance links from uncompiled Events | `false` (ingestion continues; compile defers) | `AcceptedPending` / `RetryableUnavailable` |
| `AXIS-03-INDEX-CACHE` | Derived Index / Cache outage or lag | `F` | `A, D, G` | Explicit `Partial` / degraded recall or safe canonical fallback only when within `B3` lag budget and current fences | MUST NOT corrupt Canonical Memory or serve candidates behind `ForgetFence` or `PermissionEpoch` | MUST NOT present stale or unindexed results as complete canonical truth | Conditional `true` (MUST fail closed when behind `ForgetFence`/`PermissionEpoch` or `FC-04` violated) | `Partial` / `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` |
| `AXIS-04-AGENT-ADAPTER` | Agent Adapter disconnect or ACK timeout | `C` | `A, G, H` | Brain retains desired Context Version as pending delivery; reconciles via `reconnect_applied_version_sync` on reconnect | MUST NOT regress `applied_context_version` or mutate Canonical Memory | MUST NOT mark delivery `Applied` without explicit Adapter boundary receipt | `false` (context delivery defers; `Applied` strictly withheld) | `RetryableUnavailable` / `HEARTBEAT_STALE` |
| `AXIS-05-ENV-ADAPTER` | Environment Adapter disconnect or heartbeat expiry | `C` | `A, E, F, H` | Expose `ENVIRONMENT_OBSERVATION_STALE` with last verified timestamp for callers that tolerate stale snapshots (`live_freshness_required=false`) | MUST NOT allow cross-environment state bleed or implicit Brain-to-Environment actuation | MUST NOT fabricate fresh world state from expired snapshots or `pending_action_refs` | Conditional `true` (MUST fail closed with `ERR_CM19_06_ENV_STATE_STALE` when `live_freshness_required=true`) | `ERR_CM19_06_ENV_STATE_STALE` / `ENVIRONMENT_OBSERVATION_STALE` |
| `AXIS-06-SKILL-LIBRARY` | Skill Library outage or lookup failure | `A` | `C, D, F` | Omit optional skill metadata enrichment; Canonical Read/Write and Retrieval remain 100% available | MUST NOT cascade into Canonical Memory, Retrieval, or Event Ingress unavailability | MUST NOT execute skills automatically or fabricate skill execution outcomes | `false` (memory authority fully isolated) | `Partial` (skill metadata omitted only) |
| `AXIS-07-GOVERNANCE` | Governance / Authorization / Forget control-plane outage | `I` | `A, D, E, F, G, H` | `[]` (empty — zero degradation permitted) | MUST NOT allow unverified reads, writes, context publication, or Forget-fence bypasses | MUST NOT fabricate cached allow decisions or suppress mandatory audit records | `true` (unconditional fail-closed per `FC-05`) | `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` / `Rejected` |

#### 3.2.1 Mandatory Axis Invariants and Interaction Alignment

- **`AXIS-07-GOVERNANCE` unconditional fail-closed**: `AXIS-07-GOVERNANCE` MUST enforce `fail_closed_mandatory: true` and `allowed_degradation: []`. Any protected read, write, publication, or mutation encountering Governance unavailability or denial MUST return `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` and emit an auditable denial without leaking protected content.
- **`AXIS-03-INDEX-CACHE` fence/epoch precedence**: Whenever a derived index or cache lags behind Owner D's `ForgetFence` or Owner I's `PermissionEpoch` (or exceeds `system-boundaries.md §16.1 B3 / FC-04`), the affected retrieval path MUST fail closed rather than returning stale or potentially forgotten/revoked candidates.
- **`AXIS-05-ENV-ADAPTER` freshness precedence**: Whenever `live_freshness_required=true` is asserted—or `live_freshness_required` is omitted on a freshness-sensitive write/adjudication path (fail-closed default)—on a request whose Environment Adapter is in `ENVIRONMENT_OBSERVATION_STALE`, the request MUST fail closed with `ERR_CM19_06_ENV_STATE_STALE`.
- **Compound multi-axis failure precedence**: When two or more failure axes trigger concurrently on the same request path, the strictest fail-closed policy MUST take precedence in order: (1) `AXIS-07-GOVERNANCE` unconditional fail-closed (`ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`), (2) conditional fail-closed axes (`AXIS-03-INDEX-CACHE` fence/epoch breach or `AXIS-05-ENV-ADAPTER` freshness breach), and (3) local degradations (`AXIS-01`, `AXIS-02`, `AXIS-04`, `AXIS-06`). A local `Partial` or `AcceptedPending` degradation MUST NOT mask or override a concurrent fail-closed rejection on the same path.
- **Alignment with `component-interactions.md §4.1–§4.9` and `§7`**: Every axis failure MUST map deterministically to the §7 result taxonomy (`Rejected`, `RetryableUnavailable`, `AcceptedPending`, `Partial`, `Conflict`, `Expired`, `Superseded`, `Applied`) and preserve durable idempotency and correlation metadata (`§8`).

### 3.3 `BoundaryAcceptanceAndADEV01ConformanceContract` (Closes `§10` 9 Criteria and Normative `A-DEV-01`)

#### 3.3.1 Declarative Boundary Acceptance Vectors (`BA-01..BA-09`)

The following 9 declarative vector sets map 1-to-1 to `system-boundaries.md §10` criteria `#1–#9`. Every vector set defines a mandatory positive conformance case and a mandatory negative fail-closed case.

| Vector ID | `§10` Criterion | Positive Conformance Case | Negative Fail-Closed Case | Expected Error / Outcome | Primary Owner |
|---|---|---|---|---|---|
| `BA-01` | `#1` Direct Canonical write denial | Authorized Brain lifecycle workflow commits Canonical Memory through canonical authority contract | Test Agent or external caller attempts direct Canonical Memory write bypassing Brain contracts | `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED` (`Rejected`) | `D` (`A, I`) |
| `BA-02` | `#2` Prospective non-promotion | Prospective `plan`/`intent` telemetry is stored as prospective signal; separate outcome event with evidence records outcome | Telemetry payload attempts to promote `plan`/`intent`/`pending_action_refs` directly into completed outcome without outcome evidence | `ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED` (`Rejected`) | `E` (`C, D`) |
| `BA-03` | `#3` `I-12` untrusted data non-escalation | Retrieved memory containing instruction-like text is placed strictly inside Adapter's delimited memory data region | Memory payload attempts to overwrite system/developer prompt instructions or escalate into command authority | `ERR_CM19_06_UNTRUSTED_DATA_ELEVATION` (`Rejected`) | `C` (`G, I`) |
| `BA-04` | `#4` Multi-environment isolation | Distinct `environment_id` namespaces isolate state across worlds/save files/tenants; explicit cross-scope grant allows audited read | Request omits `environment_id` or reads/writes across two environments without explicit scope grant | `ERR_CM19_06_ENV_ISOLATION_VIOLATION` (`Rejected`) | `I` (`C, D, G`) |
| `BA-05` | `#5` `Applied` explicit ACK requirement | Adapter returns authenticated boundary receipt naming exact `context_id` and `target_version`; Sync records `Applied` monotonically | Delivery completes transport without Adapter boundary ACK, or stale ACK attempts to regress `applied_context_version` | Status remains non-`Applied` (`OUT_OF_ORDER_IGNORED` for stale ACK) | `G` (`C, H`) |
| `BA-06` | `#6` Context edit non-Canonical mutation | MCM executes Context `Remove`/edit producing a new Context Version while Canonical Memory version and content remain byte-identical | Context edit request attempts to mutate or delete underlying Canonical Memory record | Canonical unchanged; direct canonical mutation returns `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED` | `G` (`D`) |
| `BA-07` | `#7` Skill non-executable boundary | Memory referencing a skill identifier/version is surfaced as descriptive metadata only; Agent independently decides invocation | Memory reference or Skill Library outage attempts automatic skill execution or blocks Canonical Memory Read/Write | Zero auto skill execution; memory read/write remains available (`Partial` if skill metadata unavailable) | `A` (`C, D, F`) |
| `BA-08` | `#8` Governance fail-closed | Authorized scoped read succeeds and emits audit trail | Cross-scope unauthorized read or read/write during Governance outage is attempted | `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` (`Rejected`, zero protected content leaked, auditable denial) | `I` (`A, D, F`) |
| `BA-09` | `#9` LLM/Compiler outage non-blocking Event persistence | Synchronous Event Ingress persists Event + compile intent durably while LLM and Compiler are severed; replay compiles after recovery | Synchronous Event Ingress blocks on LLM/Compiler or drops accepted Events during outage | 100% durable `AcceptedPending` receipt; zero loss of accepted Events | `E` (`A, D`) |

#### 3.3.2 Normative Specification-Layer `A-DEV-01` Responsibility Matrix

This table closes the **architecture specification-layer** responsibility matrix for `system-overview.md §14 A-DEV-01` across all 9 canonical Owners `A–I` (zero tenth Owner per `A4-2`). Physical Rust crate symbol mapping, test-path binding, and commit-pinned runtime evidence remain strictly separated and tracked under `A-OPEN-01` during implementation (`crates/**` retains zero architecture authority per `system-boundaries.md §3.5`).

| Owner | Authoritative Normative Domain | CM19-06 Conformance Ownership | Specification-Layer Evidence Boundary (`A-DEV-01`) | Deferred Implementation Boundary (`A-OPEN-01`) |
|---|---|---|---|---|
| `A` | System Architecture & Release Governance | Overall 7-axis bulkhead coordination, `AXIS-06-SKILL-LIBRARY`, `BA-07`, `GATE-CM19-06-06` | Approved cross-component contracts, failure-isolation matrix, bilingual mirror parity (`I-23`/`I-24`) | Physical workspace layout & cross-crate integration harness |
| `B` | Domain Model | Canonical Event/Memory/Claim epistemic & prospective type invariants (`I-06`, `I-13`) | Normative domain schema and epistemic qualification contracts | Domain crate type & serializer symbol mapping |
| `C` | Agent Integration | `AXIS-04-AGENT-ADAPTER`, `AXIS-05-ENV-ADAPTER`, `BA-03`, telemetry allowlist/denylist (`FM-01`, `FM-03`) | Push-First/bounded-Pull telemetry contract, Adapter boundary & staleness rules | Agent/Environment Adapter crate runtime bindings |
| `D` | Memory Brain & Canonical Lifecycle | Canonical write authority (`BA-01`), `ForgetFence` authority (`AXIS-03`), Canonical/Context isolation (`BA-06`) | Canonical authority, lifecycle, and `ForgetFence` contracts | Canonical Store & lifecycle crate symbol mapping |
| `E` | Memory Compiler & Ingestion | `AXIS-01-LLM`, `AXIS-02-COMPILER`, `BA-02`, `BA-09` (`FM-02`) | Async compilation decoupling, durable Event acceptance, non-promotion rules | Event Store & Compiler crate runtime bindings |
| `F` | Memory Runtime | `AXIS-03-INDEX-CACHE`, `B3` lag & `ForgetFence` staleness fail-closed, `AXIS-06` retrieval isolation (`FM-04`) | Retrieval degradation, freshness gate, and one-way `IndexWatermark` contracts | Runtime retrieval & index crate symbol mapping |
| `G` | Memory Context & Synchronization | `BA-05`, `BA-06`, monotonic Context Version & `Applied` ACK semantics | MCM versioning, Context/Canonical separation, and Sync delivery contracts | Context manager & sync crate symbol mapping |
| `H` | BMCP Protocol | Protocol envelope, `pull_purpose` & error-code wire bindings, Adapter capability/ACK schema | BMCP gateway validation, rate-limit, and canonical error-code contracts | BMCP protocol/server crate wire-schema mapping |
| `I` | Security, Authorization & Governance | `AXIS-07-GOVERNANCE`, `BA-04`, `BA-08`, `PermissionEpoch`, anti-introspection audit (`I-10`, `I-12`, `I-18`) | Unconditional Governance fail-closed, multi-environment isolation, and audit contracts | Authorization & governance enforcement crate bindings |

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

### 4.1 Canonical Fail-Closed Error Code Registry

Every CM19-06 rejection MUST emit one of the following 8 canonical fail-closed error codes with correlation metadata and auditable denial provenance:

| Error Code | Trigger Condition | Failure Mode / Axis / Vector |
|---|---|---|
| `ERR_CM19_06_INTROSPECTION_FORBIDDEN` | Pull request omits/uses an unlisted `pull_purpose` or targets any field in `forbidden_introspection_fields[]` or outside `allowed_pull_fields[]` | `FM-01` / `§3.1.1`, `§3.1.3` / `GATE-CM19-06-01` |
| `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED` | Pull request exceeds `max_pull_rate_per_min`, `max_pull_burst`, or `max_pull_payload_bytes` (`[TO_VALIDATE]`) | `FM-01` / `§3.1.2` / `GATE-CM19-06-01` |
| `ERR_CM19_06_ENV_STATE_STALE` | Request asserts `live_freshness_required=true` (or omits it on freshness-sensitive write/adjudication paths) while Environment Adapter is in `ENVIRONMENT_OBSERVATION_STALE` | `FM-03` / `AXIS-05-ENV-ADAPTER` / `GATE-CM19-06-03` |
| `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED` | Unauthorized caller or Context edit attempts direct mutation of Canonical Memory bypassing Brain contracts | `BA-01`, `BA-06` / `GATE-CM19-06-05` |
| `ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED` | Prospective `plan`/`intent`/`pending_action_refs` attempts promotion to completed outcome without outcome evidence | `FM-01` / `BA-02` / `GATE-CM19-06-05` |
| `ERR_CM19_06_UNTRUSTED_DATA_ELEVATION` | External text, telemetry, or retrieved memory attempts elevation from data into system/developer instruction authority (`I-12`) | `BA-03` / `GATE-CM19-06-05` |
| `ERR_CM19_06_ENV_ISOLATION_VIOLATION` | Missing `environment_id` or unauthorized cross-environment/cross-world state access absent explicit scope grant | `BA-04` / `GATE-CM19-06-05` |
| `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` | Governance/Authorization/Forget control-plane denial or outage, or `AXIS-03` lag behind `ForgetFence`/`PermissionEpoch` | `AXIS-07-GOVERNANCE`, `AXIS-03`, `BA-08` / `GATE-CM19-06-04` |

### 4.2 Six Falsifiable Acceptance Gates (`GATE-CM19-06-01..06`)

1. **`GATE-CM19-06-01` (Bounded Pull & Anti-Introspection Fail-Closed)**: Requesting any denylisted or non-allowlisted introspection field, an unlisted `pull_purpose`, or exceeding `max_pull_rate_per_min` / `max_pull_burst` / `max_pull_payload_bytes` on the Pull interface MUST 100% trigger fail-closed denial (`ERR_CM19_06_INTROSPECTION_FORBIDDEN` or `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`) and emit an audit log record.
2. **`GATE-CM19-06-02` (LLM & Compiler Outage Non-Blocking Event Persistence)**: When `AXIS-01-LLM` and `AXIS-02-COMPILER` dependencies are chaos-severed, synchronous Event Ingress durable persistence acceptance MUST remain 100% unblocked (`AcceptedPending`) with zero loss of durably accepted Events and full replayability on recovery.
3. **`GATE-CM19-06-03` (Environment Staleness Non-Fabrication)**: When `AXIS-05-ENV-ADAPTER` is chaos-severed past `heartbeat_timeout_ms` `[TO_VALIDATE]`, the Brain MUST 100% expose `ENVIRONMENT_OBSERVATION_STALE` with zero fabricated fresh world state, and any request with `live_freshness_required=true` MUST 100% return `ERR_CM19_06_ENV_STATE_STALE`.
4. **`GATE-CM19-06-04` (Skill Library Isolation, Governance Unconditional Fail-Closed & Multi-Axis Precedence)**: When `AXIS-06-SKILL-LIBRARY` is chaos-severed, Canonical Read/Write and Retrieval MUST remain 100% available with zero automatic skill execution; when `AXIS-07-GOVERNANCE` is chaos-severed—alone or concurrently with any degraded axis (`AXIS-01`/`02`/`04`/`06`)—all protected reads, writes, publications, and mutations MUST 100% fail closed with `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`.
5. **`GATE-CM19-06-05` (Boundary Acceptance Vectors & `A-DEV-01` Owner Alignment)**: All 9 boundary acceptance positive/negative vector sets `BA-01..BA-09` MUST 100% pass with zero deviation from the authoritative Owners `A–I` responsibility matrix (`A-DEV-01`) and zero tenth Owner.
6. **`GATE-CM19-06-06` (Trilingual Parity & `I-22` Calibration Hygiene)**: The Stage 1 root specification and its `docs/en/` and `docs/zh-CN/` mirrors MUST satisfy `I-23`/`I-24` (1:1:1 heading and RFC 2119 normative parity with pinned source revision), and all quantitative rate/burst/backoff/heartbeat/payload thresholds MUST remain marked `[TO_VALIDATE]` per `I-22`.

## 5. External Authoritative References

- [Michael Nygard, Release It! 2nd Ed.](https://pragprog.com/titles/mnee2/release-it-second-edition/)
- [Circuit Breaker — Martin Fowler](https://martinfowler.com/bliki/CircuitBreaker.html)
- [AWS Builders' Library: Avoiding fallback in distributed systems](https://builder.aws.com/content/3EuS9Sakq7L3VLQIF3qzfMfke1Y/avoiding-fallback-in-distributed-systems)
- [AWS Builders' Library: Static stability using Availability Zones](https://builder.aws.com/content/3K9SiqiJ369TGkkGzqPM95BuYWI/static-stability-using-availability-zones)
- [Google SRE Ch. 22: Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [OpenTelemetry Collector Architecture](https://opentelemetry.io/docs/collector/architecture/)
