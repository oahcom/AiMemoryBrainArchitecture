---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3364"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of BMCP operation registry and error crosswalk contract (#3364); aligned with root blob 0c4be1caae1b36c10ee45333b39da9faf74453a5 (pending formal verification)."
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
    source: "08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md"
---

# BMCP Operation Registry, Identity Crosswalk, and Structured Error Contract

## 1. Purpose, Scope, and Ownership

This specification establishes the standalone normative contract for **PG2-01** (`#3364`):

1. A formal **BMCP Operation Registry** (`bmcp.<family>.<action>.v1`) covering all nine logical BMCP families while strictly isolating **Owner F** recall/search operations (`f.recall.*`) outside the BMCP registry.
2. The **C <-> H <-> Idempotency <-> W3C Trace Identity Crosswalk** and five non-negotiable identity iron rules (`R-ID-01` through `R-ID-05`), preserving strict C vs. H identity ownership (`agent-integration-overview.md` §17), binding losslessly to H's `HIdempotencyIdentity` (`h-idempotency-namespace-and-replay-boundary-contract.md` §3.1), and ensuring full decoupling from transport-layer session identifiers under MCP `2026-07-28` (`SEP-2567` / `SEP-2575`).
3. The **Structured Error Crosswalk** combining RFC 9457 problem semantics, reserved JSON-RPC 2.0 application error codes (`-32030`..`-32036`, strictly avoiding `-32020`), and the strict MCP distinction between protocol-level JSON-RPC `error` objects and tool-execution `result.isError: true` structured payloads.
4. Alignment of the `C-DEC-003` five-state `provider_outcome` handoff model (`CANDIDATE`, joint C/H/G adoption pending in `decision-register.md`) with `SideEffectStatus`, `retry_disposition`, Owner G `Applied` transition predicates, and `PG2-04` replay safety under broken MCP Streamable HTTP responses.

### 1.1 Ownership and Review Boundaries

- **Primary Owners**: **Owner C** (Agent Integration) and **Owner H** (BMCP Protocol).
- **Collaborating Confirmers**: **Owner F** (Recall/Search namespace isolation confirmation) and **Owner G** (`Applied` transition predicate and reconciliation gating confirmation).
- **Invariant Budget**: This contract **MUST NOT** introduce a new architecture invariant (strictly **zero** new invariants beyond `I-01..I-24`). All rules bind strictly to existing invariants (`I-01`, `I-10`, `I-11`, `I-13`, `I-16`, `I-18`, `I-20`; document parity governed by `GOV-DOC-001` / `GOV-DOC-002`).
- **Zero-Collision Delivery Boundary**: To avoid concurrent merge collisions with active protocol and governance tracks (`#3184`, `#3187`, `#3060`, `#3366`), cross-links and status updates in `08-bmcp-protocol/protocol-index.md`, `13-engineering-decisions/decision-register.md`, `07-agent-integration/agent-integration-overview.md`, and `07-agent-integration/agent-integration-guide.md` are deferred to post-merge synchronization follow-ups.

## 2. Formal BMCP Operation Registry (`bmcp.<family>.<action>.v1`)

### 2.1 Canonical Operation Naming Grammar

Every normative BMCP operation identifier MUST match the lowercase dot-delimited grammar `^bmcp\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\.v[1-9][0-9]*$`:

- `bmcp` is the fixed protocol prefix reserved exclusively for the nine logical BMCP families defined in `agent-integration-overview.md` §16.2.
- `<family>` MUST be one of the nine canonical family slugs registered in Section 2.2.
- `<action>` MUST be a verb or verb-object `snake_case` action identifier (e.g., `deliver`, `stream`, `handshake`, `advertise`, `submit_turn`) with unambiguous mutation and idempotency semantics.
- `.v<N>` is a positive integer major contract version (`v1` for the initial baseline).

### 2.2 Nine-Family Normative Operation Registry

Each family preserves the family-level disposition in `agent-integration-overview.md` §16.2 while explicitly specifying initiator -> recipient direction per canonical v1 operation:

| # | Logical Family (§16.2) | Family Slug | Canonical v1 Operations (Explicit Initiator -> Recipient Direction) | Mutation Class | Idempotency & Fencing Requirement |
|---|---|---|---|---|---|
| 1 | Telemetry | `telemetry` | `bmcp.telemetry.report_metrics.v1` (`Agent/Adapter -> Brain`), `bmcp.telemetry.report_health.v1` (`Agent/Adapter -> Brain`) | Non-mutating (advisory) | Best-effort deduplication by `message_id`; never advances state |
| 2 | Event Ingress | `event_ingress` | `bmcp.event_ingress.submit_turn.v1` (`Producer/Agent -> Brain`), `bmcp.event_ingress.submit_observation.v1` (`Producer/Agent -> Brain`) | Mutating (durable ingress) | Mandatory `HIdempotencyIdentity` + bound `canonical_payload_sha256` (`I-16`) |
| 3 | Context Snapshot | `context_snapshot` | `bmcp.context_snapshot.deliver.v1` (`Brain -> Adapter`; any reverse-direction `Adapter -> Brain` pull operation is deferred pending an explicit C/G/H owner-approved direction exception) | Fenced inbound delivery | Version-fenced by snapshot epoch (`ContextRef`/`ContextVersion`); safe to retry with same key |
| 4 | Context Delta | `context_delta` | `bmcp.context_delta.stream.v1` (`Brain -> Adapter`), `bmcp.context_delta.apply_patch.v1` (`Brain -> Adapter`) | Monotonic state delta | Strictly ordered by monotonic delta sequence / cursor fence |
| 5 | Delivery | `delivery` | `bmcp.delivery.dispatch_envelope.v1` (`Brain -> Adapter`), `bmcp.delivery.confirm_receipt.v1` (`Adapter -> Brain` transport-receipt callback) | At-least-once delivery | Deduplicated by `HIdempotencyIdentity`; receipt != `Applied` (`I-18`) |
| 6 | Acknowledgement | `acknowledgement` | `bmcp.acknowledgement.ack_delivery.v1` (`Adapter -> Brain`), `bmcp.acknowledgement.nack_delivery.v1` (`Adapter -> Brain`) | State notification | Idempotent per `(delivery_id, ack_type)`; MUST NOT forge Owner G `Applied` |
| 7 | Capability Negotiation | `capability_negotiation` | `bmcp.capability_negotiation.handshake.v1` (`Bidirectional`), `bmcp.capability_negotiation.advertise.v1` (`Bidirectional`) | Control / Negotiation | Stateless-safe under MCP `2026-07-28`; fail closed on incompatible major version |
| 8 | Forget / Revocation | `forget_revocation` | `bmcp.forget_revocation.issue_directive.v1` (`Brain/I -> Adapter`), `bmcp.forget_revocation.confirm_purge.v1` (`Adapter -> Brain/I` purge confirmation) | High-authority mutating | Mandatory authority token, revocation epoch fence, and `HIdempotencyIdentity` (`I-13`, `I-20`) |
| 9 | Administrative Governance | `admin_governance` | `bmcp.admin_governance.rotate_policy.v1` (`I/Control Plane -> Adapter/Gateway`), `bmcp.admin_governance.quarantine_adapter.v1` (`I/Control Plane -> Adapter/Gateway`) | Control-plane mutating | Strict RBAC/policy verification, audit trail, and idempotent policy revision (`I-13`, `I-20`) |

### 2.3 F-Owned Recall / Search Isolation Contract

**Recall / Search is strictly Owner F's domain and is NOT a BMCP family.**

- F-owned recall and evidence-retrieval operations MUST remain outside the nine-family BMCP registry and MUST use the `f.recall.*` namespace (`f.recall.query.v1`, `f.recall.fetch_evidence.v1`).
- Gateways, schema validators, and adapter routers MUST reject any attempt to register, advertise, or invoke `bmcp.recall.*` or alias `f.recall.*` into the BMCP operation registry, returning `-32034` (`BMCP_RECALL_BOUNDARY_VIOLATION`) and failing closed (`I-01`, `I-13`).

## 3. C <-> H <-> Idempotency <-> W3C Trace Identity Crosswalk

### 3.1 Cross-Layer Identity Ownership & Association Mapping

Consistent with `07-agent-integration/agent-integration-overview.md` §17, **C retains its four Agent identifiers and H owns the three protocol identifiers**; no 1:1 C-to-H field conversion or unfrozen wire serialization crosswalk is created by this contract. Because MCP `2026-07-28` (`SEP-2567` / `SEP-2575`) removes transport-level `Mcp-Session-Id` guarantees in stateless Streamable HTTP deployments, all C-local and H-wire identifiers MUST remain strictly decoupled from transport or MCP session headers. This crosswalk strictly separates four layers:

1. **C-local identity retention**: `AgentSessionId`, `AgentTurnId`, `AgentRequestId`, and `AgentAttemptId` are owned and retained locally by Owner C and are NOT unconditionally forced onto the H-owned BMCP wire envelope.
2. **H-owned wire identity**: `message_id`, `correlation_id`, and `causation_id` are H-owned protocol fields carried explicitly on the BMCP wire envelope.
3. **Permitted local diagnostic/trace association**: C-local correlation ledgers MAY associate an `AgentAttemptId` with `0..N` physical H messages (`message_id`) for observability and reconciliation without turning that local trace link into an H wire contract.
4. **Explicitly authorized cross-layer propagation**: Any wire propagation of C-owned fields across the C/H boundary remains unfrozen unless explicitly authorized by a dedicated joint C+H wire schema profile.

| Layer / Owner | Field Name | Scope & Mutability | Required Propagation & Cross-Layer Association |
|---|---|---|---|
| Owner C (4-tuple) | `AgentSessionId` | Logical agent session; immutable across turns within a session | Retained locally by Owner C (propagated on wire only when explicitly authorized by a joint C+H profile); NEVER derived from or invalidated by transport `Mcp-Session-Id` |
| Owner C (4-tuple) | `AgentTurnId` | Single conversational/execution turn within `AgentSessionId`; immutable per turn | Scopes all C requests emitted during a turn; associates with `correlation_id` when turn initiates a workflow |
| Owner C (4-tuple) | `AgentRequestId` | Single logical C intent/action within a turn; **immutable across retries** | Retained by C across retries; associates with (but does not replace or redefine) H's `HIdempotencyIdentity` |
| Owner C (4-tuple) | `AgentAttemptId` | C-side Agent invocation attempt identity; **rotates on every C-side retry** | Retained locally by C (NOT an H transport attempt and NOT an idempotency key); one `AgentAttemptId` MAY locally associate with `0..N` physical H messages (`message_id`) across transport resends or reconciliation probes |
| Owner H (3-tuple) | `message_id` | Globally unique per physical BMCP message/envelope; **rotates on every wire transmission** | Owned by H; distinct per physical wire message and recorded alongside associated `AgentAttemptId` in diagnostics |
| Owner H (3-tuple) | `correlation_id` | End-to-end logical workflow/transaction chain identifier; immutable across hops | Preserved across multi-hop request/response/callback chains; MUST NOT overwrite `causation_id` |
| Owner H (3-tuple) | `causation_id` | Exact `message_id` (or source event ID) of the immediate triggering predecessor | Forms a strict causal DAG; MUST point to the immediate predecessor, never generalized to root `correlation_id` |
| Owner H / E (Idempotency) | `Operation Idempotency Identity` -> `HIdempotencyIdentity` | Lookup tuple `(protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)` **bound to** immutable `canonical_payload_sha256` | Lossless binding to `h-idempotency-namespace-and-replay-boundary-contract.md` §3.1 (`Draft/Candidate/Informative`; not unilaterally ratified as an H wire freeze by this contract; `protocol_domain="bmcp"`, `operation_kind=bmcp.<family>.<action>.v<N>`). Default dedupe scope is `(authority_ref, tenant_or_scope_ref, operation_kind)`; `principal_id` is an I-owned authorization input (`R-ID-04`), not a default dedupe key dimension unless an explicitly reviewed profile adds a stable `agent_authority_ref`. Same lookup tuple with a different `canonical_payload_sha256` MUST fail closed with `-32031` (`I-16`) |
| Observability (`C-DEC-006`) | `traceparent` | W3C Trace Context (`version-trace_id-parent_id-trace_flags`) | Telemetry/observability correlation only; strictly non-authoritative and non-idempotent |

### 3.2 Five Identity Iron Rules (`R-ID-01` through `R-ID-05`)

- **`R-ID-01` (Trace Non-Authority)**: `traceparent` and `trace_id` MUST ONLY be used for distributed observability (`C-DEC-006`) and MUST NOT act as an idempotency key, deduplication token, or authorization/authentication credential.
- **`R-ID-02` (Retry Key Stability & Attempt Rotation)**: Every retry of the same logical operation MUST keep `HIdempotencyIdentity` (plus its bound `canonical_payload_sha256`) and `AgentRequestId` strictly identical while rotating `AgentAttemptId` on each C invocation retry and rotating `message_id` on every physical H wire transmission.
- **`R-ID-03` (Causal Precision)**: `causation_id` MUST strictly reference the immediate triggering predecessor message or event identifier and MUST NOT be conflated with or defaulted to `correlation_id` when intermediate hops exist.
- **`R-ID-04` (Strict Tenant & Principal Isolation)**: Cross-tenant or cross-principal reuse of any C-owned or H-owned identity field (`AgentSessionId`, `AgentTurnId`, `AgentRequestId`, `AgentAttemptId`, `message_id`, `correlation_id`, `causation_id`) or `HIdempotencyIdentity` across unauthorized `(authority_ref, tenant_or_scope_ref, principal_id)` boundaries is strictly forbidden; receivers MUST enforce I-owned scope/principal authorization and reject unauthorized reuse with `-32033` (`I-13`, `I-20`).
- **`R-ID-05` (Fail-Closed Identity Enforcement)**: Any missing, syntactically invalid, mismatched, or conflicting identity field—including submitting an existing `HIdempotencyIdentity` lookup tuple with a different `canonical_payload_sha256` digest—MUST fail closed immediately without mutating state (`I-16`, `I-18`).

## 4. Structured Error Crosswalk (RFC 9457, JSON-RPC 2.0, and MCP Tools)

### 4.1 Normative `bmcp_error` Payload Schema (RFC 9457 Semantics)

Every BMCP error response MUST emit a machine-readable `bmcp_error` object aligned with RFC 9457 Problem Details semantics. Free-text error parsing or heuristic string matching by clients or adapters is strictly forbidden.

| Field | Type | Normative Constraint |
|---|---|---|
| `error_type` | `string` (URN) | Canonical problem type URI/URN: `urn:aimba:bmcp:error:<kebab-slug>` |
| `bmcp_category` | `string` (Enum) | Exact uppercase category code from Section 4.2 |
| `owner` | `string` | Accountable architecture owner (`Owner C`, `Owner D`, `Owner E`, `Owner H`, `Owner F`, `Owner G`, `Owner I`, or explicit composite) |
| `retry_disposition` | `string` (Enum) | Strictly one of `RETRY_SAME_KEY`, `RECONCILE_FIRST`, or `DO_NOT_RETRY` |
| `outcome_certainty` | `string` (Enum) | Strictly one of `PROVEN_NONE`, `PROVEN_COMMITTED` (authoritative durable commit evidence only, never handoff acceptance alone), or `SIDE_EFFECT_UNKNOWN` |
| `sanitized_detail` | `string` | Human-readable diagnostic scrubbed of secrets, tokens, raw PII, and internal stack traces |

### 4.2 JSON-RPC 2.0 Reserved Code Crosswalk (`-32030`..`-32036`)

The JSON-RPC 2.0 application error range **`-32030` through `-32036`** is reserved exclusively for this contract. Code **`-32020`** is reserved exclusively for MCP `2026-07-28` Streamable HTTP Request-Object `HeaderMismatch` (per `08-bmcp-protocol/mcp-transport-and-memory-read-contract.en.md` §2.2.1 / §3.2 and `protocol-baseline-bundle-manifest-and-cross-layer-contract.md` §6, NOT historical schema retirement) and is explicitly excluded from `-32030..-32036` and MUST NOT be overloaded.

| JSON-RPC Code | `bmcp_category` | `error_type` (RFC 9457 URN) | `owner` | `retry_disposition` | `outcome_certainty` | Trigger Condition |
|---|---|---|---|---|---|---|
| `-32030` | `BMCP_IDENTITY_INVALID` | `urn:aimba:bmcp:error:identity-invalid` | `Owner C/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | Missing/malformed C 4-tuple, H 3-tuple, or violation of `R-ID-01`..`R-ID-03`, `R-ID-05` |
| `-32031` | `BMCP_IDEMPOTENCY_CONFLICT` | `urn:aimba:bmcp:error:idempotency-conflict` | `Owner H/E` | `DO_NOT_RETRY` | `PROVEN_NONE` | Same `HIdempotencyIdentity` lookup tuple submitted with a different `canonical_payload_sha256` (`I-16`) |
| `-32032` | `BMCP_CAPABILITY_UNSUPPORTED` | `urn:aimba:bmcp:error:capability-unsupported` | `Owner H` | `DO_NOT_RETRY` | `PROVEN_NONE` | Unregistered operation name, unsupported major version, or unnegotiated capability |
| `-32033` | `BMCP_AUTHORITY_OR_SCOPE_DENIED` | `urn:aimba:bmcp:error:authority-denied` | `Owner I/D/G/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | Unauthorized principal, expired/missing/stale fence or pre-disclosure freshness/authority/restore-fence/coordinator/audit-sink denial, or cross-tenant/cross-principal identity reuse (`R-ID-04`, `I-13`, `I-20`) |
| `-32034` | `BMCP_RECALL_BOUNDARY_VIOLATION` | `urn:aimba:bmcp:error:recall-boundary-violation` | `Owner F/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | Attempt to register or invoke `bmcp.recall.*` or route `f.recall.*` as a BMCP family (`I-01`) |
| `-32035` | `BMCP_TRANSIENT_BACKPRESSURE` | `urn:aimba:bmcp:error:transient-backpressure` | `Owner H/G` | `RETRY_SAME_KEY` | `PROVEN_NONE` | Admission-layer rate limit, queue saturation, or transient admission-lease / storage lock-acquisition overload (`STORAGE_BUSY_RETRYABLE`) before disclosure or commit side effects |
| `-32036` | `BMCP_OUTCOME_INDETERMINATE` | `urn:aimba:bmcp:error:outcome-indeterminate` | `Owner C/H/G` | `RECONCILE_FIRST` | `SIDE_EFFECT_UNKNOWN` | Downstream timeout, broken Streamable HTTP stream, or ambiguous handoff requiring `PG2-04` reconciliation |

### 4.3 MCP Error Channel Separation (Protocol Errors vs. Tool Execution Errors)

Aligned with MCP `2025-11-25` and `2026-07-28` Server Tools specifications, BMCP over MCP MUST preserve the strict separation between **protocol errors** and **tool execution errors**:

1. **Protocol Errors (JSON-RPC `error` object)**: Failures detected at the JSON-RPC / MCP protocol or dispatch boundary (e.g., unknown tool/operation `-32032`, malformed envelope/identity `-32030`, protocol-layer authorization/fence/restore denial `-32033`, or recall boundary violation `-32034`) MUST be returned as a **JSON-RPC `error` object** (`error.code` in `-32030..-32036`, `error.message`, and `error.data.bmcp_error`) and MUST NOT be wrapped as a tool `result`.
2. **Tool Execution Errors (`result.isError: true`)**: Application/domain execution failures occurring inside an invoked MCP tool (e.g., idempotency digest conflict `-32031`, in-tool pre-disclosure stale-fence/snapshot/coordinator/audit-sink denial `-32033`, transient backpressure `-32035`, or indeterminate downstream outcome `-32036`) MUST be returned as a **tool `result` with `isError: true`** carrying the structured `bmcp_error` object inside `structuredContent.bmcp_error` (with MCP `2026-07-28` `resultType` set per the negotiated tool schema when applicable) rather than free-text only. Because Section 4.2 defines a 1:1 bijection between `bmcp_category` and `-32030..-32036`, receivers deterministically recover the numeric application code from `bmcp_category` (and implementations MAY optionally mirror it as `structuredContent.bmcp_error.bmcp_code`).
3. **Programmatic Inspection & Non-Forgery**: Clients and adapters MUST branch solely on `bmcp_error.retry_disposition` and `bmcp_error.outcome_certainty` (never heuristic `content[].text` parsing). Transport-level HTTP `2xx` or MCP `isError: false` confirms only wire-level envelope delivery and MUST NOT forge Owner E `Accepted` or Owner G `Applied` (`I-18`).

## 5. `C-DEC-003` Five-State Handoff & Replay Safety Alignment (`PG2-04`)

### 5.1 Five-State `provider_outcome` Crosswalk (`C-DEC-003` Ratification Contract)

*Status note: `C-DEC-003` remains `CANDIDATE (exact joint adoption OPEN)` in `13-engineering-decisions/decision-register.md` until formal C/H/G joint ratification. This section defines the normative target matrix for that adoption.*

Aligned with `CSubmitOutcome 1.0.1` (`SideEffectStatus` enum: `PROVEN_OCCURRED | PROVEN_NONE | POSSIBLE_OR_UNKNOWN`) and Owner G's exact two-axis consumption contract (`phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` §2), `provider_outcome` and C-owned `SideEffectStatus` MUST be evaluated as a pair—never collapsed into a single label—and kept distinct from BMCP's normalized `outcome_certainty` (`PROVEN_NONE | PROVEN_COMMITTED | SIDE_EFFECT_UNKNOWN`):

| `C-DEC-003` `provider_outcome` | C-Owned `SideEffectStatus` & Evidence Basis | Normalized BMCP `outcome_certainty` | Mandatory `retry_disposition` | Owner G `Applied` Disposition |
|---|---|---|---|---|
| `HANDOFF_ACCEPTED` | `PROVEN_OCCURRED` *(handoff boundary accepted; provider execution remains `EXECUTION_NOT_REPORTED` per `TR1C-POE-MUST-05`)* | `SIDE_EFFECT_UNKNOWN` *(until authoritative provider/E/G commit proof establishes `PROVEN_COMMITTED`)* | `DO_NOT_RETRY` *(await or reconcile downstream execution/E/G evidence)* | **Eligible for complete G predicate evaluation only; NEVER automatic `Applied`**. Requires full I/D/Scope/Environment/Context/session/capability/lineage revalidation and witness proof (`I-10`, `I-18`). |
| `HANDOFF_REJECTED` | `PROVEN_NONE` *(requires authoritative no-handoff proof; `HANDOFF_REJECTED` alone does NOT prove absence of side effects)* | `PROVEN_NONE` | `DO_NOT_RETRY` *(or `RETRY_SAME_KEY` solely when paired with `-32035`)* | **Forbidden** (`FALSE`; retain negative history; no protected reuse). |
| `HANDOFF_REJECTED` | `POSSIBLE_OR_UNKNOWN` *(no authoritative no-handoff proof; treat as unresolved/`IN_DOUBT`)* | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` *(suppress unsafe new Attempts; reconcile same attempt/key)* | **Forbidden** (`FALSE`; suppress until authoritative `PG2-04` reconciliation). |
| `HANDOFF_REJECTED` | `PROVEN_OCCURRED` *(side effect occurred despite rejection; preserve occurred-side-effect fact)* | `SIDE_EFFECT_UNKNOWN` *(never collapse to `PROVEN_NONE` or retry-as-new)* | `RECONCILE_FIRST` *(preserve occurred-side-effect fact; no retry-as-new)* | **Forbidden** (`FALSE`; suppress until authoritative reconciliation). |
| `NOT_INVOKED` | `PROVEN_NONE` *(requires BOTH authoritative no-handoff AND not-invoked pre-egress evidence)* | `PROVEN_NONE` | `RETRY_SAME_KEY` *(later attempt requires fresh gate checks and rotated `AgentAttemptId` & `message_id` under `R-ID-02`)* | **Forbidden** for current attempt (`FALSE`). |
| `UNKNOWN` | `POSSIBLE_OR_UNKNOWN` *(boundary crossing or authoritative outcome cannot be established)* | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` *(preserve same request/attempt/provider key; no retry-as-new)* | **Forbidden** (`PENDING_RECONCILIATION`; suppress until `PG2-04` reconciliation resolves authoritative state). |
| `IN_DOUBT` | `POSSIBLE_OR_UNKNOWN` *(handoff or side effect may have occurred, but authoritative outcome is unavailable)* | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` *(preserve same request/attempt/provider key; **suppress unsafe new Attempts**; no retry-as-new)* | **Forbidden** (`PENDING_RECONCILIATION`; suppress unsafe new Attempts until `PG2-04` reconciliation resolves authoritative state). |

Any contradictory `(provider_outcome, SideEffectStatus)` or evidence combination is `INVALID` when proven; missing or unavailable proof is `UNKNOWN`. Neither C nor G may convert `UNKNOWN`/`IN_DOUBT` into `NOT_INVOKED`, `HANDOFF_REJECTED`, or safe abort.

### 5.2 Replay Safety Iron Law (MCP `2026-07-28` `SEP-2575`)

Under MCP `2026-07-28` (`SEP-2575`), SSE `Last-Event-ID` stream resumability is removed from stateless Streamable HTTP transports. Therefore:

1. **Evidence-Based Classification & No Optimistic Downgrade**: Transport or local failures with affirmative C-owned pre-egress evidence that the Attempt never crossed egress classify as `NOT_INVOKED` (`PROVEN_NONE`). By contrast, any post-egress or indeterminate broken connection, premature EOF, gateway reset, or response timeout during an MCP Streamable HTTP BMCP invocation MUST be classified as `provider_outcome = UNKNOWN` (boundary crossing indeterminate) or `IN_DOUBT` (handoff/side effect may have occurred; suppress unsafe new Attempts) with `outcome_certainty = SIDE_EFFECT_UNKNOWN` and error code `-32036` (`BMCP_OUTCOME_INDETERMINATE`); it MUST NOT be optimistically downgraded to `PROVEN_NONE` or `NOT_INVOKED`.
2. **Mandatory `RECONCILE_FIRST` via `PG2-04`**: Before issuing a new logical request or advancing any terminal state machine, the adapter MUST execute `RECONCILE_FIRST` against the `PG2-04` C-side local ledger and perform dual-side idempotency verification using the original `HIdempotencyIdentity`.
3. **Status-Code Non-Forgery (`I-18`)**: Neither HTTP `2xx`, JSON-RPC `result`, nor MCP `isError: false` may forge Owner E `Accepted` or Owner G `Applied`; only an authoritative durable state proof from the owning subsystem satisfies the G `Applied` transition predicate.

## 6. Falsifiable Acceptance Vectors

Implementations and future conformance suites MUST verify the following falsifiable vectors:

| Vector ID | Scenario | Expected Normative Outcome |
|---|---|---|
| `AV-3364-01` | Register or route `bmcp.recall.query.v1` through the BMCP registry | Rejected fail-closed with JSON-RPC error `-32034` (`BMCP_RECALL_BOUNDARY_VIOLATION`); only `f.recall.query.v1` / `f.recall.fetch_evidence.v1` are valid under Owner F |
| `AV-3364-02` | Submit a mutating `bmcp.event_ingress.submit_turn.v1` using `traceparent` as `idempotency_key` | Rejected fail-closed with `-32030` (`BMCP_IDENTITY_INVALID`) per `R-ID-01` |
| `AV-3364-03` | Retry `bmcp.event_ingress.submit_turn.v1` with identical `HIdempotencyIdentity`, `canonical_payload_sha256`, and `AgentRequestId`, rotated `AgentAttemptId` and `message_id` | Accepted for idempotent replay/deduplication per `R-ID-02` |
| `AV-3364-04` | Reuse an existing `HIdempotencyIdentity` lookup tuple with a modified canonical payload | Rejected fail-closed with `-32031` (`BMCP_IDEMPOTENCY_CONFLICT`) per `R-ID-05` and `I-16` |
| `AV-3364-05` | Reuse any C 4-tuple (`AgentSessionId`, `AgentTurnId`, `AgentRequestId`, `AgentAttemptId`), H 3-tuple (`message_id`, `correlation_id`, `causation_id`), or `HIdempotencyIdentity` across unauthorized tenant/principal scopes | Rejected fail-closed with `-32033` (`BMCP_AUTHORITY_OR_SCOPE_DENIED`) per `R-ID-04` |
| `AV-3364-06` | MCP Streamable HTTP connection drops mid-response without `Last-Event-ID` (`SEP-2575`) | Classified as `UNKNOWN`/`IN_DOUBT` + `SIDE_EFFECT_UNKNOWN` + `-32036` + `RECONCILE_FIRST`; never downgraded to `PROVEN_NONE` |
| `AV-3364-07` | Adapter receives HTTP `200` + MCP `isError: false` on `HANDOFF_ACCEPTED` without Owner G witness proof | Owner G `Applied` remains `FALSE` per `I-18` and Section 5.1 |
| `AV-3364-08` | MCP tool execution fails with `-32035` (`BMCP_TRANSIENT_BACKPRESSURE`) vs. protocol dispatch fails with `-32032` (`BMCP_CAPABILITY_UNSUPPORTED`) | Tool execution error returns `result.isError: true` + `structuredContent.bmcp_error` (`RETRY_SAME_KEY`); protocol dispatch error returns JSON-RPC `error` (`error.code=-32032`, `error.data.bmcp_error`, `DO_NOT_RETRY`); client branches programmatically without plain-text parsing |

## 7. Existing Architecture Invariant Alignment Matrix (Zero New Invariants Beyond `I-01..I-24`)

| Invariant | How This Contract Enforces It |
|---|---|
| `I-01` | Preserves single source of truth for the 9 BMCP families while isolating F-owned `f.recall.*` outside BMCP |
| `I-10` | Keeps context delivery `Applied` strictly gated on explicit Adapter acknowledgement and Owner G witness proof (`context_snapshot`, `context_delta`, `delivery`, and `acknowledgement` families & Section 5.1; never auto-applied on `HANDOFF_ACCEPTED`) |
| `I-11` | Preserves the defined inference-context assembly boundary by separating `context_snapshot`, `context_delta`, `delivery`, and `event_ingress` protocol operations from C-side inference execution and runtime assembly |
| `I-13` / `I-20` | Enforces explicit scope/permission, cross-tenant/cross-principal identity isolation, and valid authority/epoch fences (`I-13`, `R-ID-04`) together with forgetting/retention governance boundaries (`I-20`) before accepting `forget_revocation`, `admin_governance`, or state-mutating operations |
| `I-16` | Binds mutating operations to H's `HIdempotencyIdentity` + immutable `canonical_payload_sha256` (`R-ID-02`, `R-ID-05`, `-32031`) |
| `I-18` | Prohibits transport `2xx`, MCP `isError: false`, or `HANDOFF_ACCEPTED` from forging E `Accepted` or G `Applied` |
| `GOV-DOC-001` / `GOV-DOC-002` | Document governance rules (not architecture invariants) maintaining full EN / zh-CN bilingual semantic parity and exact source revision pointer integrity |

## 8. Normative External References

- MCP `2026-07-28` Specification Changelog (`SEP-2567` / `SEP-2575`): https://modelcontextprotocol.io/specification/2026-07-28/changelog
- MCP `2026-07-28` Server Tools Specification: https://modelcontextprotocol.io/specification/2026-07-28/server/tools
- MCP `2025-11-25` Server Tools Specification: https://modelcontextprotocol.io/specification/2025-11-25/server/tools
- RFC 9457 (Problem Details for HTTP APIs): https://www.rfc-editor.org/info/rfc9457/
- JSON-RPC 2.0 Specification: https://www.jsonrpc.org/specification
- Agent2Agent (A2A) Protocol Specification: https://a2a-protocol.org/latest/specification/
- CloudEvents Specification: https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md
<!-- Aimba-Supersedes-Reconciliation: #4046 (4aacef5c8a50af418d4ca5565c2a06a7b8d02cd8) -->
