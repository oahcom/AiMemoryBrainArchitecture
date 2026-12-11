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
      last_verification_note: "English mirror of BMCP operation registry and error crosswalk contract (#3364); verified against root blob 3de89ca5322b713a1704d248230648182895f496."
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
- Source: [Normative source specification](../../../08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md)
- Source revision: 2e50ec5a77a3356844c94c474f7021bb620e096f
- Chinese counterpart: [BMCP 操作注册表、身份映射与结构化错误契约](../../zh-CN/08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md)
## 1. Purpose, Scope, and Ownership
This specification establishes the standalone normative contract for **PG2-01** (`#3364`):
1. A formal **BMCP Operation Registry** (`bmcp.<family>.<action>.v1`) covering all nine logical BMCP families while strictly isolating **Owner F** recall/search operations (`f.recall.*`) outside the BMCP registry. 2. The **C <-> H <-> Idempotency <-> W3C Trace Identity Crosswalk** and five non-negotiable identity iron rules (`R-ID-01` through `R-ID-05`), ensuring full decoupling from transport-layer session identifiers under MCP `2026-07-28` (`SEP-2567` / `SEP-2575`). 3. The **Structured Error Crosswalk** combining RFC 9457 problem semantics, reserved JSON-RPC 2.0 application error codes (`-32030`..`-32036`, strictly avoiding `-32020`), and MCP tool structured error payloads (`isError: true`). 4. Alignment of the `C-DEC-003` five-state `provider_outcome` handoff model with `SideEffectStatus`, `retry_disposition`, Owner G `Applied` transition predicates, and `PG2-04` replay safety under broken MCP Streamable HTTP responses.
- **1.1 Ownership and Review Boundaries**: **Primary Owners**: **Owner C** (Agent Integration) and **Owner H** (BMCP Protocol).; **Collaborating Confirmers**: **Owner F** (Recall/Search namespace isolation confirmation) and **Owner G** (`Applied` transition predicate and reconciliation gating confirmation).; **Invariant Budget**: This contract **MUST NOT** introduce a new architecture invariant (strictly **zero** new invariants beyond `I-01..I-24`). All rules bind strictly to the existing 24 architecture invariants (`I-01` through `I-24`), specifically `I-01`, `I-13`, `I-16`, `I-18`, and `I-20` (with document parity governed by `GOV-DOC-001` / `GOV-DOC-002`).; **Zero-Collision Delivery Boundary**: To avoid concurrent merge collisions with active protocol and governance tracks (`#3184`, `#3187`, `#3060`, `#3366`), cross-links from `08-bmcp-protocol/protocol-index.md`, `13-engineering-decisions/decision-register.md`, `07-agent-integration/agent-integration-overview.md`, and `07-agent-integration/agent-integration-guide.md` are intentionally deferred to a post-merge index synchronization follow-up.
## 2. Formal BMCP Operation Registry (`bmcp.<family>.<action>.v1`)
**2.1 Canonical Operation Naming Grammar**: Every normative BMCP operation identifier MUST match the following lowercase dot-delimited grammar: `^bmcp\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\.v[1-9][0-9]*$`
- `bmcp` is the fixed protocol prefix reserved exclusively for the nine logical BMCP families defined in `agent-integration-overview.md` §16.2.; `<family>` MUST be one of the nine canonical family slugs registered in Section 2.2.; `<action>` MUST be a verb-object snake_case action identifier with unambiguous mutation and idempotency semantics.; `.v<N>` is a positive integer major contract version (`v1` for the initial baseline).
### 2.2 Nine-Family Normative Operation Registry
| # | Logical Family (§16.2) | Family Slug | Direction | Canonical v1 Operations | Mutation Class | Idempotency & Fencing Requirement |
|---|---|---|---|---|---|---|
| 1 | Telemetry | `telemetry` | `Agent/Adapter -> Brain` | `bmcp.telemetry.report_metrics.v1`, `bmcp.telemetry.report_health.v1` | Non-mutating (advisory) | Best-effort deduplication by `message_id`; never advances state |
| 2 | Event Ingress | `event_ingress` | `Producer/Agent -> Brain` | `bmcp.event_ingress.submit_turn.v1`, `bmcp.event_ingress.submit_observation.v1` | Mutating (durable ingress) | Mandatory `Operation Idempotency Identity` + canonical payload SHA-256 digest (`I-16`) |
| 3 | Context Snapshot | `context_snapshot` | `Brain -> Adapter` | `bmcp.context_snapshot.fetch.v1`, `bmcp.context_snapshot.deliver.v1` | Read / Fenced delivery | Version-fenced by snapshot epoch; safe to retry with same key |
| 4 | Context Delta | `context_delta` | `Brain -> Adapter` | `bmcp.context_delta.stream.v1`, `bmcp.context_delta.apply_patch.v1` | Monotonic state delta | Strictly ordered by monotonic delta sequence / cursor fence |
| 5 | Delivery | `delivery` | `Brain -> Adapter` | `bmcp.delivery.dispatch_envelope.v1`, `bmcp.delivery.confirm_receipt.v1` | At-least-once delivery | Deduplicated by `Operation Idempotency Identity`; receipt != `Applied` (`I-18`) |
| 6 | Acknowledgement | `acknowledgement` | `Adapter -> Brain` | `bmcp.acknowledgement.ack_delivery.v1`, `bmcp.acknowledgement.nack_delivery.v1` | State notification | Idempotent per `(delivery_id, ack_type)`; MUST NOT forge Owner G `Applied` |
| 7 | Capability Negotiation | `capability_negotiation` | `Bidirectional` | `bmcp.capability_negotiation.handshake.v1`, `bmcp.capability_negotiation.advertise.v1` | Control / Negotiation | Stateless-safe under MCP `2026-07-28`; fail closed on incompatible major version |
| 8 | Forget / Revocation | `forget_revocation` | `Brain/I -> Adapter` (and authorized control requests) | `bmcp.forget_revocation.issue_directive.v1`, `bmcp.forget_revocation.confirm_purge.v1` | High-authority mutating | Mandatory authority token, revocation epoch fence, and `Operation Idempotency Identity` (`I-13`, `I-20`) |
| 9 | Administrative Governance | `admin_governance` | `I/Control Plane -> Adapter/Gateway` | `bmcp.admin_governance.rotate_policy.v1`, `bmcp.admin_governance.quarantine_adapter.v1` | Control-plane mutating | Strict RBAC/policy verification, audit trail, and idempotent policy revision (`I-13`, `I-20`) |
**2.3 F-Owned Recall / Search Isolation Contract**: **Recall / Search is strictly Owner F's domain and is NOT a BMCP family.**
- F-owned recall and evidence-retrieval operations MUST remain outside the nine-family BMCP registry and MUST use the `f.recall.*` namespace — `f.recall.query.v1` — `f.recall.fetch_evidence.v1`; Gateways, schema validators, and adapter routers MUST reject any attempt to register, advertise, or invoke `bmcp.recall.*` or alias `f.recall.*` into the BMCP operation registry, returning `-32034` (`BMCP_RECALL_BOUNDARY_VIOLATION`) and failing closed (`I-01`, `I-13`).
## 3. C <-> H <-> Idempotency <-> W3C Trace Identity Crosswalk
**3.1 Cross-Layer Identity Mapping**: All C-owned and H-owned identities are **application-layer contract fields** carried explicitly inside the BMCP envelope. Because MCP `2026-07-28` (`SEP-2567` / `SEP-2575`) removes transport-level `Mcp-Session-Id` guarantees in stateless Streamable HTTP deployments, `AgentSessionId` and all other C/H identifiers MUST remain strictly decoupled from transport or MCP session headers.
| Layer / Owner | Field Name | Scope & Mutability | Required Propagation & Cross-Layer Binding |
|---|---|---|---|
| Owner C (4-tuple) | `AgentSessionId` | Logical agent session; immutable across turns within a session | Carried explicitly in BMCP envelope; NEVER derived from or invalidated by transport `Mcp-Session-Id` |
| Owner C (4-tuple) | `AgentTurnId` | Single conversational/execution turn within `AgentSessionId`; immutable per turn | Scopes all requests emitted during a turn; binds to `correlation_id` when turn initiates a workflow |
| Owner C (4-tuple) | `AgentRequestId` | Single logical intent/action within a turn; **immutable across retries** | 1:1 logical counterpart to `Operation Idempotency Identity` for C-originated requests |
| Owner C (4-tuple) | `AgentAttemptId` | Single transmission/execution attempt of `AgentRequestId`; **rotates on every retry** | Maps 1:1 to H-layer `message_id` for each physical wire attempt |
| Owner H (3-tuple) | `message_id` | Globally unique per physical BMCP message/envelope; **rotates on every retry** | Distinct per wire attempt; paired with `AgentAttemptId` for transport diagnostics and dedup logs |
| Owner H (3-tuple) | `correlation_id` | End-to-end logical workflow/transaction chain identifier; immutable across hops | Preserved across multi-hop request/response/callback chains; MUST NOT overwrite `causation_id` |
| Owner H (3-tuple) | `causation_id` | Exact `message_id` (or source event ID) of the immediate triggering predecessor | Forms a strict causal DAG; MUST point to the immediate predecessor, never generalized to root `correlation_id` |
| Owner H / E (Idempotency) | `Operation Idempotency Identity` | Owner-scoped tuple `(tenant_id, principal_id, operation_name, idempotency_key, canonical_payload_sha256)` | **Immutable across retries** of the same logical operation; digest mismatch MUST fail closed with `-32031` (`I-16`) |
| Observability (`C-DEC-006`) | `traceparent` | W3C Trace Context (`version-trace_id-parent_id-trace_flags`) | Telemetry/observability correlation only; strictly non-authoritative and non-idempotent |
- **3.2 Five Identity Iron Rules (`R-ID-01` through `R-ID-05`)**: **`R-ID-01` (Trace Non-Authority)**: `traceparent` and `trace_id` MUST ONLY be used for distributed observability (`C-DEC-006`) and MUST NOT act as an idempotency key, deduplication token, or authorization/authentication credential.; **`R-ID-02` (Retry Key Stability & Attempt Rotation)**: Every retry of the same logical operation MUST keep `Operation Idempotency Identity` and `AgentRequestId` strictly identical (including canonical payload digest) while rotating both `AgentAttemptId` and `message_id` to fresh unique values.; **`R-ID-03` (Causal Precision)**: `causation_id` MUST strictly reference the immediate triggering predecessor message or event identifier and MUST NOT be conflated with or defaulted to `correlation_id` when intermediate hops exist.; **`R-ID-04` (Strict Tenant & Principal Isolation)**: Cross-tenant or cross-principal reuse of any C-owned or H-owned identity field (`AgentSessionId`, `AgentRequestId`, `Operation Idempotency Identity`, `message_id`, `correlation_id`) is strictly forbidden; receivers MUST scope lookups by `(tenant_id, principal_id)` and reject collisions with `-32033` (`I-13`, `I-20`).; **`R-ID-05` (Fail-Closed Identity Enforcement)**: Any missing, syntactically invalid, mismatched, or conflicting identity field—including reusing an `idempotency_key` with a different canonical payload SHA-256 digest—MUST fail closed immediately without mutating state (`I-16`, `I-18`).
## 4. Structured Error Crosswalk (RFC 9457, JSON-RPC 2.0, and MCP Tools)
**4.1 Normative `bmcp_error` Payload Schema (RFC 9457 Semantics)**: Every BMCP error response MUST emit a machine-readable `bmcp_error` object aligned with RFC 9457 Problem Details semantics. Free-text error parsing or heuristic string matching by clients or adapters is strictly forbidden.
- `error_type` | `string` (URN) | Canonical problem type URI/URN: `urn:aimba:bmcp:error:<kebab-slug>` ;; `bmcp_category` | `string` (Enum) | Exact uppercase category code from Section 4.2; `owner` | `string` | Accountable architecture owner (`Owner C`, `Owner H`, `Owner F`, `Owner G`, `Owner I`, or explicit composite) ;; `retry_disposition` | `string` (Enum) | Strictly one of `RETRY_SAME_KEY`, `RECONCILE_FIRST`, or `DO_NOT_RETRY`; `outcome_certainty` | `string` (Enum) | Strictly one of `PROVEN_NONE`, `PROVEN_COMMITTED`, or `SIDE_EFFECT_UNKNOWN` ;; `sanitized_detail` | `string` | Human-readable diagnostic scrubbed of secrets, tokens, raw PII, and internal stack traces
**4.2 JSON-RPC 2.0 Reserved Code Crosswalk (`-32030`..`-32036`)**: The JSON-RPC 2.0 application error range **`-32030` through `-32036`** is reserved exclusively for this contract. Code **`-32020`** (reserved for historical schema retirement governance under `#3184`) is explicitly excluded and MUST NOT be overloaded.
| JSON-RPC Code | `bmcp_category` | `error_type` (RFC 9457 URN) | `owner` | `retry_disposition` | `outcome_certainty` | Trigger Condition |
|---|---|---|---|---|---|---|
| `-32030` | `BMCP_IDENTITY_INVALID` | `urn:aimba:bmcp:error:identity-invalid` | `Owner C/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | Missing/malformed C 4-tuple, H 3-tuple, or violation of `R-ID-01`..`R-ID-03`, `R-ID-05` |
| `-32031` | `BMCP_IDEMPOTENCY_CONFLICT` | `urn:aimba:bmcp:error:idempotency-conflict` | `Owner H/E` | `DO_NOT_RETRY` | `PROVEN_NONE` | Same `idempotency_key` submitted with a different canonical payload SHA-256 digest (`I-16`) |
| `-32032` | `BMCP_CAPABILITY_UNSUPPORTED` | `urn:aimba:bmcp:error:capability-unsupported` | `Owner H` | `DO_NOT_RETRY` | `PROVEN_NONE` | Unregistered operation name, unsupported major version, or unnegotiated capability |
| `-32033` | `BMCP_AUTHORITY_OR_SCOPE_DENIED` | `urn:aimba:bmcp:error:authority-denied` | `Owner I/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | Unauthorized principal, expired/missing fence, or cross-tenant identity reuse (`R-ID-04`, `I-13`, `I-20`) |
| `-32034` | `BMCP_RECALL_BOUNDARY_VIOLATION` | `urn:aimba:bmcp:error:recall-boundary-violation` | `Owner F/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | Attempt to register or invoke `bmcp.recall.*` or route `f.recall.*` as a BMCP family (`I-01`) |
| `-32035` | `BMCP_TRANSIENT_BACKPRESSURE` | `urn:aimba:bmcp:error:transient-backpressure` | `Owner H` | `RETRY_SAME_KEY` | `PROVEN_NONE` | Admission-layer rate limit, queue saturation, or transient overload before commit side effects |
| `-32036` | `BMCP_OUTCOME_INDETERMINATE` | `urn:aimba:bmcp:error:outcome-indeterminate` | `Owner C/H/G` | `RECONCILE_FIRST` | `SIDE_EFFECT_UNKNOWN` | Downstream timeout, broken Streamable HTTP stream, or ambiguous handoff requiring `PG2-04` reconciliation |
**4.3 MCP Tool Error Binding (`isError: true`)**: When BMCP operations are exposed over MCP Tools (aligned with MCP `2025-11-25` and `2026-07-28` server tool specifications):
1. Protocol/application failures MUST set `isError: true` on the tool result AND include the structured `bmcp_error` object inside the structured error payload (`structuredContent.bmcp_error` or JSON-RPC `error.data.bmcp_error`). 2. Clients and adapters MUST inspect `bmcp_error.retry_disposition` and `bmcp_error.outcome_certainty` programmatically; inferring retryability or commit status from plain-text `content[].text` strings is strictly forbidden. 3. Transport-level HTTP `2xx` or MCP `isError: false` confirms only wire-level envelope delivery and MUST NOT be treated as proof of Owner E `Accepted` or Owner G `Applied` (`I-18`).
## 5. `C-DEC-003` Five-State Handoff & Replay Safety Alignment (`PG2-04`)
**5.1 Five-State `provider_outcome` Crosswalk**: Consistent with `C-DEC-003`, every C-to-H handoff MUST resolve to one of the five canonical `provider_outcome` states and obey the exact state-transition predicates below:
| `C-DEC-003` `provider_outcome` | `outcome_certainty` (`SideEffectStatus`) | Mandatory `retry_disposition` | Owner G `Applied` Transition Predicate |
|---|---|---|---|
| `HANDOFF_ACCEPTED` | `PROVEN_COMMITTED` *(handoff boundary only)* | `DO_NOT_RETRY` | **NOT automatically `Applied`**. Owner G `Applied` remains `FALSE` until authoritative E/G durable commit and witness verification complete (`I-18`). |
| `HANDOFF_REJECTED` | `PROVEN_NONE` | `DO_NOT_RETRY` *(or `RETRY_SAME_KEY` solely when paired with `-32035`)* | `FALSE` (non-applied; safe to surface deterministic failure or retry same key if `-32035`). |
| `NOT_INVOKED` | `PROVEN_NONE` | `RETRY_SAME_KEY` *(rotate `AgentAttemptId` & `message_id`)* | `FALSE` (remote side effect guaranteed absent; safe to retry under `R-ID-02`). |
| `UNKNOWN` | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` | **BLOCKED (`PENDING_RECONCILIATION`)**. Owner G MUST NOT transition to `Applied` or terminal failure until `PG2-04` reconciliation resolves authoritative state. |
| `IN_DOUBT` | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` | **BLOCKED (`PENDING_RECONCILIATION`)**. Owner G MUST NOT transition to `Applied` or terminal failure until `PG2-04` reconciliation resolves authoritative state. |
**5.2 Replay Safety Iron Law (MCP `2026-07-28` `SEP-2575`)**: Under MCP `2026-07-28` (`SEP-2575`), SSE `Last-Event-ID` stream resumability is removed from stateless Streamable HTTP transports. Therefore:
1. **No Optimistic Downgrade to `PROVEN_NONE`**: Any broken connection, premature EOF, gateway reset, or response timeout during an MCP Streamable HTTP BMCP invocation MUST be classified as `provider_outcome = UNKNOWN` or `IN_DOUBT` with `outcome_certainty = SIDE_EFFECT_UNKNOWN` and error code `-32036` (`BMCP_OUTCOME_INDETERMINATE`). It MUST NOT be classified as `PROVEN_NONE` or `NOT_INVOKED`. 2. **Mandatory `RECONCILE_FIRST` via `PG2-04`**: Before issuing a new logical request or advancing any terminal state machine, the adapter MUST execute `RECONCILE_FIRST` against the `PG2-04` C-side local ledger and perform dual-side idempotency verification using the original `Operation Idempotency Identity`. 3. **Status-Code Non-Forgery (`I-18`)**: Neither HTTP `2xx`, JSON-RPC `result`, nor MCP `isError: false` may forge Owner E `Accepted` or Owner G `Applied`. Only an authoritative durable state proof from the owning subsystem satisfies the G `Applied` transition predicate.
## 6. Falsifiable Acceptance Vectors
Implementations and future conformance suites MUST verify the following falsifiable vectors:
- `AV-3364-01` | Register or route `bmcp.recall.query.v1` through the BMCP registry | Rejected fail-closed with `-32034` (`BMCP_RECALL_BOUNDARY_VIOLATION`); only `f.recall.query.v1` / `f.recall.fetch_evidence.v1` are valid under Owner F ;; `AV-3364-02` | Submit a mutating `bmcp.event_ingress.submit_turn.v1` using `traceparent` as `idempotency_key` | Rejected fail-closed with `-32030` (`BMCP_IDENTITY_INVALID`) per `R-ID-01`; `AV-3364-03` | Retry `bmcp.event_ingress.submit_turn.v1` with identical `Operation Idempotency Identity` and `AgentRequestId`, rotated `AgentAttemptId` and `message_id`, and identical payload digest | Accepted for idempotent replay/deduplication per `R-ID-02` ;; `AV-3364-04` | Reuse an existing `idempotency_key` with a modified canonical payload | Rejected fail-closed with `-32031` (`BMCP_IDEMPOTENCY_CONFLICT`) per `R-ID-05` and `I-16`; `AV-3364-05` | Reuse `AgentSessionId` or `Operation Idempotency Identity` across two distinct `tenant_id` values | Rejected fail-closed with `-32033` (`BMCP_AUTHORITY_OR_SCOPE_DENIED`) per `R-ID-04` ;; `AV-3364-06` | MCP Streamable HTTP connection drops mid-response without `Last-Event-ID` (`SEP-2575`) | Classified as `UNKNOWN`/`IN_DOUBT` + `SIDE_EFFECT_UNKNOWN` + `-32036` + `RECONCILE_FIRST`; never downgraded to `PROVEN_NONE`; `AV-3364-07` | Adapter receives HTTP `200` + MCP `isError: false` on `HANDOFF_ACCEPTED` without Owner G witness proof | Owner G `Applied` remains `FALSE` per `I-18` and Section 5.1 ;; `AV-3364-08` | MCP tool error returned with `isError: true` and structured `bmcp_error` (`-32035`) | Client branches solely on `bmcp_error.retry_disposition == RETRY_SAME_KEY` without plain-text parsing
## 7. Existing Architecture Invariant Alignment Matrix (Zero New Invariants Beyond `I-01..I-24`)
- `I-01` | Preserves single source of truth for the 9 BMCP families while isolating F-owned `f.recall.*` outside BMCP ;; `I-13` / `I-20` | Enforces explicit scope/permission, cross-tenant identity isolation, and valid authority/epoch fences (`I-13`, `R-ID-04`) together with forgetting/retention governance boundaries (`I-20`) before accepting `forget_revocation`, `admin_governance`, or state-mutating operations; `I-16` | Binds mutating operations to owner-scoped `Operation Idempotency Identity` + canonical payload SHA-256 digest (`R-ID-02`, `R-ID-05`, `-32031`) ;; `I-18` | Prohibits transport `2xx`, MCP `isError: false`, or `HANDOFF_ACCEPTED` from forging E `Accepted` or G `Applied`; `GOV-DOC-001` / `GOV-DOC-002` | Document governance rules (not architecture invariants) maintaining full EN / zh-CN bilingual semantic parity and exact source revision pointer integrity
## 8. Normative External References
- MCP `2026-07-28` Specification Changelog (`SEP-2567` / `SEP-2575`): https://modelcontextprotocol.io/specification/2026-07-28/changelog; MCP `2026-07-28` Server Tools Specification: https://modelcontextprotocol.io/specification/2026-07-28/server/tools; MCP `2025-11-25` Server Tools Specification: https://modelcontextprotocol.io/specification/2025-11-25/server/tools; RFC 9457 (Problem Details for HTTP APIs): https://www.rfc-editor.org/info/rfc9457/; JSON-RPC 2.0 Specification: https://www.jsonrpc.org/specification; Agent2Agent (A2A) Protocol Specification: https://a2a-protocol.org/latest/specification/; CloudEvents Specification: https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md
