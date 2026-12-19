---
document_metadata:
  domain: "agent-integration"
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
        - "Issue #3629 (PG6-02): Phase1ReadOnlyOperationRegistryAndMcpBindingV1, AgentToBmcpIdentityCrosswalkContractV1, and ProtocolVersionNegotiationAndEnvIngressContractV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Architecture Stage-1 normative contract resolving Issue #3629 (PG6-02); runtime conformance and performance benchmarks remain OPEN/Unverified ([TO_VALIDATE])."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "Fail-closed Phase-1 read-only operation allowlist (CH-OP-001..006), non-conflating C->H identity crosswalk, and MCP 2026-07-28/2025-11-25 negotiation anchored to BMCP 1.2.17"
    canonical_scope_id: "agent-integration/c-h-operation-registry-crosswalk-mcp-binding"
    canonical_scope_keywords:
      - "phase1-readonly-allowlist"
      - "c-h-identity-crosswalk"
      - "mcp-2026-07-28"
      - "pg6-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md"
  steward: "Architecture Governance"
---
# Phase-1 Read-Only Operation Allowlist, `C -> H` Identity Crosswalk, and MCP `2026-07-28` Negotiation Contract (`PG6-02`)
> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3629` / `PG6-02`; runtime conformance `[TO_VALIDATE]`) > **Primary Owner**: **Owner C** (Agent Integration); **Co-Signers**: Owner A, Owner E, Owner F, Owner G, Owner H, Owner I.
## 1. Purpose, Authority & Non-Overlapping Boundaries
This contract closes three normative gaps audited across `07-agent-integration/agent-integration-guide.md` (L60, L79, L99, L110, L142-144), `07-agent-integration/agent-integration-overview.md` (L62, L184-185, L281, L286-287), and `07-agent-integration/agent-integration-architecture-completion.md` (L327-338, `RT-05`/`RT-06`/`RT-07`/`RT-16`):
- Establishing a fail-closed Phase-1 read-only operation allowlist (`CH-OP-001`..`CH-OP-006`) at the `C -> H` boundary that never trusts MCP `readOnlyHint` as authorization and hard-rejects Phase-2 write/mutation/forget/compiler-commit patterns.; Defining a strict, non-conflating identity crosswalk between Owner C Agent identifiers, Owner H BMCP envelope identifiers, and W3C telemetry headers.; Anchoring protocol version negotiation across MCP `2026-07-28` and `2025-11-25` to `min_supported_bmcp_version: "1.2.17"` (Phase-1 DECIDED BMCP artifact revision baseline aligned with `C-DEC-008` and `PG6-01`, never relaxed to `"1.0"`) with zero silent downgrade (`RT-16`), and governing Environment Adapter ingress against dual-path duplicate delivery.
**Two-Stage Delivery & Non-Overlapping Delegation**:
- **Stage 1 (this document)**: Standalone zero-collision canonical contract plus 1:1 EN and zh-CN mirrors; zero `crates/**` changes and zero physical source-line bindings.; **Stage 2 (deferred)**: Minimal back-links from `agent-integration-guide.md`, `agent-integration-overview.md`, and `agent-integration-architecture-completion.md` after overlapping PRs merge.; **Delegated Boundaries**: canonical 6-tuple `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` (`#3324` / `#4244` SSOT) is delegated to `PG4-02`; OTel telemetry and quota accounting are delegated to `PG4-04`; MCP TLS/stdio transport security and key-management trust roots are delegated to `PG5-01`.; **Invariant Scope**: Strictly binds to `I-06`, `I-10`, `I-12`, `I-13`, `I-16`, `I-22` (no unmeasured latency/throughput claims; any future runtime benchmark requires reproducible measurement on declared hardware, data, and workload), `I-23`, and `I-24`. This contract **MUST NOT** introduce new invariants beyond `I-01..I-24` or prematurely declare runtime conformance.
## 2. `Phase1ReadOnlyOperationRegistryAndMcpBindingV1`
### 2.1 Fail-Closed Phase-1 Allowlist (`CH-OP-001`..`CH-OP-006`)
Only the six registered Phase-1 read-only operations below are permitted across the `C -> H` boundary. Every unregistered operation MUST fail closed with `ERR_CH_MAP_UNREGISTERED_OPERATION` (`-32011`).
| Op ID | MCP Surface / URI | Kind | RFC 8785 JCS Signing Profile | Authority Delegation & Read Semantics |
| --- | --- | --- | --- | --- |
| `CH-OP-001` | `aimba_protocol_probe` | MCP Tool | `JCS_NEGOTIATION_V1` | Capability and protocol-version probe delegated to H negotiation contract; no state mutation. |
| `CH-OP-002` | `aimba_memory_recall` | MCP Tool | `JCS_RO_QUERY_V1` | Read-only recall routed through F-owned query API with I/D authorization; MUST NOT invent a BMCP Search family. |
| `CH-OP-003` | `aimba://context/v1/{session_scope}/{snapshot_id}` | MCP Resource | `JCS_RO_RESOURCE_V1` | Read-only access to G-owned immutable `ContextVersion` snapshot bound to validated `session_scope`. |
| `CH-OP-004` | `aimba://memory/v1/{namespace}/{memory_id}` | MCP Resource | `JCS_RO_RESOURCE_V1` | Read-only access to D-owned memory entity under validated `namespace`; returned payload is untrusted data (`I-12`). |
| `CH-OP-005` | `aimba_memory_explain_read` | MCP Tool | `JCS_RO_QUERY_V1` | Read-only lineage/provenance explanation query; zero mutation or cache-write side effects. |
| `CH-OP-006` | `aimba://audit/v1/receipts/{correlation_id}` | MCP Resource | `JCS_RO_RESOURCE_V1` | Read-only receipt lookup scoped to caller principal; receipt visibility does not imply `Applied` (`I-06`, `I-10`). |
### 2.2 Schema Fields & Hard Prohibitions
- [yaml] `contract: Phase1ReadOnlyOperationRegistryAndMcpBindingV1 | schema_version: "1.0.0" | default_disposition: "FAIL_CLOSED_DENY" | trust_mcp_readonly_hint_as_authz: false | allowed_operations: | - CH-OP-001 | - CH-OP-002 | - CH-OP-003 | - CH-OP-004 | - CH-OP-005 | - CH-OP-006 | forbidden_phase2_write_patterns: | - "bmcp.memory.write.*" | - "bmcp.memory.mutate.*" | - "bmcp.governance.forget.*" | - "bmcp.compiler.commit.*" | jcs_canonicalization: "RFC8785" | allowed_jcs_profiles: | - "JCS_RO_QUERY_V1" | - "JCS_RO_RESOURCE_V1" | - "JCS_NEGOTIATION_V1"`
- **MCP `readOnlyHint` Prohibition**: `trust_mcp_readonly_hint_as_authz` is permanently `false`. Client-supplied or server-advertised `readOnlyHint: true` annotations are advisory metadata only and MUST NOT bypass registry lookup, Phase-2 pattern denial, or Owner I authorization (`I-13`).; **Phase-2 Write Pattern Hard Rejection**: Any request matching `forbidden_phase2_write_patterns` (`bmcp.memory.write.*`, `bmcp.memory.mutate.*`, `bmcp.governance.forget.*`, `bmcp.compiler.commit.*`) MUST be rejected immediately at the `C -> H` boundary with `ERR_CH_MAP_PHASE1_WRITE_FORBIDDEN` (`-32010`), even if `readOnlyHint: true` is present.; **Untrusted Memory Data (`I-12`)**: All memory contents returned by `CH-OP-002`..`CH-OP-006` MUST be treated strictly as untrusted data and MUST NOT be elevated into policy, authorization, or control-plane instructions.
### 2.3 RFC 8785 JCS Signing Profile Specification
Each request across `C -> H` MUST be canonicalized via RFC 8785 JCS and signed under the exact profile bound to its `Op ID`. Cryptographic key issuance, rotation, and transport trust roots are delegated to Owner I and `PG5-01`; allowed asymmetric signature algorithms are `Ed25519` (64-byte raw signature) or `ECDSA-P256-SHA256` (IEEE P1363 64-byte `r||s` raw signature) bound to a verified `kid` owned by `principal_id` (or `env_principal_id` in direct ingress). Required fields MUST NOT be `null` and absent optional fields MUST be omitted (never serialized as `null`) prior to RFC 8785 JCS UTF-8 serialization; the detached envelope `jcs_sig_v1` carries `{profile, alg, kid, signature_b64u}` using unpadded RFC 4648 §5 `base64url`.
| Signing Profile | Canonicalized Input Field Scope (RFC 8785 JCS) | Key Trust & Anti-Replay Constraints |
| --- | --- | --- |
| `JCS_NEGOTIATION_V1` | `op_id`, `mcp_profile`, `bmcp_artifact_version`, `principal_id`, `correlation_id`, `message_id`, `issued_at_utc`, `nonce` | `kid` bound to caller `principal_id`; single-use `nonce` + bounded clock-skew window; mismatch -> `-32016`. |
| `JCS_RO_QUERY_V1` | `op_id`, `tool_name`, `principal_id`, `scope`, `correlation_id`, `message_id`, `params_sha256`, `issued_at_utc`, `nonce` | `kid` bound to caller `principal_id`; per-transmission `message_id` non-reuse (locally associated `1:0..N` with `AgentAttemptId`) + `nonce` replay window; mismatch -> `-32016`. |
| `JCS_RO_RESOURCE_V1` | `op_id`, `resource_uri`, `principal_id`, `scope`, `correlation_id`, `message_id`, `issued_at_utc`, `nonce` | `kid` bound to caller `principal_id` or `env_principal_id`; exact URI/scope binding + `nonce` replay window; mismatch -> `-32016`. |
## 3. `AgentToBmcpIdentityCrosswalkContractV1`
### 3.1 Non-Conflating Identity Mapping Table
| Source Field (Owner C / External) | Target Field (Owner H / Telemetry) | Normative Rule | Violation Error Code |
| --- | --- | --- | --- |
| `AgentRequestId` | `correlation_id` | Bidirectional 1:1 logical correlation across an agent request lifecycle. | `ERR_CH_MAP_IDENTITY_CONFLATION` (`-32014`) |
| `AgentAttemptId` | `message_id` (local `1:0..N` diagnostic association) | Local `1:0..N` diagnostic association (aligned with `PG2-01` §3.1): `AgentAttemptId` rotates per C-side retry and may associate with `0..N` physical wire `message_id`s across transport resends/probes (not a forced 1:1 wire mapping). **FORBIDDEN** as `idempotency_key` (delegated to `PG4-02`) or transport-layer retry counter (`I-16`). | `ERR_CH_MAP_ATTEMPT_ID_MISUSE` (`-32012`) |
| `sent.message_id` | `causation_id` | Every response/ACK/follow-up MUST preserve `causation_id == sent.message_id` to satisfy `RT-06` causal-chain audit. | `ERR_CH_MAP_IDENTITY_CONFLATION` (`-32014`) |
| Core `request_id` | *(Owner H / Core only)* | `forbid_c_fabricate_core_request_id: true`. Owner C MUST NOT invent, synthesize, or overwrite a core `request_id`. | `ERR_CH_MAP_CORE_REQUEST_ID_FABRICATED` (`-32013`) |
| W3C `traceparent` / `baggage` | Read-only telemetry projection | Read-only observability projection only (OTel contract delegated to `PG4-04`). **FORBIDDEN** as security, authorization, scope, or idempotency input. | `ERR_CH_MAP_IDENTITY_CONFLATION` (`-32014`) |
### 3.2 Ack Fidelity & Scope Isolation Rules
- **Ack Truthfulness (`I-06`, `I-10`, `RT-06`, `RT-20`)**: Pending actions, MCP `2xx` responses, queue acceptance, or H transport ACKs are NOT verified outcomes and MUST NOT be reported as `Applied`. Only an explicit, schema-valid Adapter ACK referencing `causation_id == sent.message_id` may transition state to `Applied`; premature `Applied` claims MUST fail with `ERR_CH_MAP_ACK_FIDELITY_VIOLATION` (`-32015`).; **Scope Disambiguation (`I-13`, `RT-18`)**: Every request MUST carry an unambiguous, caller-bound principal and scope (`session_scope` / `namespace`). Missing, conflicting, or cross-tenant scope claims MUST reject with `ERR_CH_MAP_SCOPE_AMBIGUITY` (`-32018`).
## 4. `ProtocolVersionNegotiationAndEnvIngressContractV1`
### 4.1 Protocol Version Negotiation & Zero Silent Downgrade (`RT-16`)
- [yaml] `contract: ProtocolVersionNegotiationAndEnvIngressContractV1 | schema_version: "1.0.0" | min_supported_bmcp_version: "1.2.17" | bmcp_version_axis: "PHASE1_DECIDED_ARTIFACT_REVISION" | silent_downgrade_allowed: false | mcp_protocol_profiles: | - version: "2026-07-28" | mode: "STATELESS_HEADER_AND_META" | version_carriers: ["params._meta[\"io.modelcontextprotocol/protocolVersion\"]", "HTTP:MCP-Protocol-Version"] | northbound_mismatch_behavior: "MCP JSON-RPC -32022 (UnsupportedProtocolVersionError)" | - version: "2025-11-25" | mode: "STATEFUL_INITIALIZE_HANDSHAKE" | version_carriers: ["initialize.params.protocolVersion"] | northbound_mismatch_behavior: "MCP initialize supported-version negotiation or JSON-RPC -32602 (Invalid Params); no -32022 on 2025-11-25 wire" | environment_adapter_ingress_mode: "RELAY_VIA_AGENT_ADAPTER" | allowed_env_ingress_modes: | - "RELAY_VIA_AGENT_ADAPTER" | - "DIRECT_ATTESTED_READ_ONLY" | dual_path_delivery_allowed: false`
- **BMCP Baseline Lock vs. MCP Wire Axis**: `min_supported_bmcp_version` is strictly locked to `"1.2.17"` as the Phase-1 DECIDED BMCP artifact revision baseline aligned with `C-DEC-008` and `PG6-01` (never relaxed to `"1.0"`). This lock is distinct from northbound MCP wire protocol versions and does not alter `08-bmcp-protocol/protocol-index.md` (`canonical current version: NOT DECLARED`). Any peer offering BMCP artifact revision `< "1.2.17"` MUST be rejected on the C→H internal adapter boundary with `ERR_CH_MAP_UNSUPPORTED_PROTOCOL_VERSION` (`-32022`).; **MCP Dual-Profile Wire Semantics**:; **MCP `2026-07-28`**: Carries protocol version via stateless `params._meta["io.modelcontextprotocol/protocolVersion"]` and HTTP `MCP-Protocol-Version` header (whose values MUST match); unsupported MCP versions fail explicitly on the wire with MCP-assigned `-32022` (`UnsupportedProtocolVersionError`).; **MCP `2025-11-25`**: Negotiates protocol version via the `initialize` lifecycle handshake; per MCP `2025-11-25` Lifecycle specification, the server returns its supported protocol version or rejects invalid/unacceptable negotiation with JSON-RPC `-32602` (never emitting 2026-specific `-32022` on a `2025-11-25` wire response).; **No Silent Downgrade (`RT-16`)**: `silent_downgrade_allowed: false`. Any attempt to silently fall back from `2026-07-28` to an unnegotiated older profile or from BMCP `>= 1.2.17` to a legacy revision MUST fail closed on the internal C→H adapter boundary with `ERR_CH_MAP_DOWNGRADE_FORBIDDEN` (`-32023`, carrying `data.aimba_error_code: "ERR_CH_MAP_DOWNGRADE_FORBIDDEN"`). Because MCP `2026-07-28` reserves `-32020..-32099` for MCP specification codes, `-32023` is strictly an internal C→H adapter error code and MUST NOT be misrepresented as an MCP-specification-assigned wire code.
### 4.2 Environment Adapter Ingress & Anti-Duplicate Delivery
- **Default Mode**: `environment_adapter_ingress_mode` defaults to `RELAY_VIA_AGENT_ADAPTER`.; **Restricted Direct Mode (`DIRECT_ATTESTED_READ_ONLY`)**: Permitted **only** when ALL four prerequisites hold simultaneously:; **Independent Principal Attestation**: Caller authenticates with an independent `env_principal_id` validated by Owner I.; **Phase-1 Read-Only Allowlist Enforcement**: Operation is strictly within `CH-OP-001`..`CH-OP-006` with zero Phase-2 write patterns.; **Independent Signing Credential**: Payload is signed with an independent RFC 8785 JCS credential bound to `env_principal_id`.; **Single-Path Anti-Duplicate Delivery Gate**: Active route is mutually exclusive with `RELAY_VIA_AGENT_ADAPTER` for the same `correlation_id` / `AgentRequestId`.; **Hard Rejection**: Missing `env_principal_id`, unattested direct ingress, or concurrent `RELAY` + `DIRECT` delivery MUST be blocked immediately with `ERR_CH_MAP_ENV_INGRESS_UNATTESTED` (`-32017`).
## 5. Application-Defined JSON-RPC 2.0 Error Code Mapping
JSON-RPC 2.0 defines `-32000..-32099` as the implementation-defined server-error range; MCP `2026-07-28` additionally reserves `-32020..-32099` on the northbound MCP wire (with `-32022` assigned to `UnsupportedProtocolVersionError`). The 11 codes below define the C→H adapter error mapping with explicit wire-scope separation:
| Error Code | JSON-RPC Code | Layer / Wire Scope | Retryable | Normative Trigger | Bound Invariants / RT |
| --- | --- | --- | --- | --- | --- |
| `ERR_CH_MAP_PHASE1_WRITE_FORBIDDEN` | `-32010` | C→H App Error | No | Request matches `forbidden_phase2_write_patterns` (even with `readOnlyHint: true`). | `I-13` |
| `ERR_CH_MAP_UNREGISTERED_OPERATION` | `-32011` | C→H App Error | No | Operation is outside `CH-OP-001`..`CH-OP-006` allowlist. | `I-13`, `RT-17` |
| `ERR_CH_MAP_ATTEMPT_ID_MISUSE` | `-32012` | C→H App Error | No | `AgentAttemptId` used as `idempotency_key` or transport retry counter. | `I-16` |
| `ERR_CH_MAP_CORE_REQUEST_ID_FABRICATED` | `-32013` | C→H App Error | No | Owner C fabricates or overwrites a core `request_id`. | `I-16`, `RT-05` |
| `ERR_CH_MAP_IDENTITY_CONFLATION` | `-32014` | C→H App Error | No | Broken `causation_id == sent.message_id`, conflated IDs, or `traceparent`/`baggage` used for authz/idempotency. | `I-13`, `I-16`, `RT-06` |
| `ERR_CH_MAP_ACK_FIDELITY_VIOLATION` | `-32015` | C→H App Error | No | Claiming `Applied` without explicit Adapter ACK or conflating MCP/transport ACK with `Applied`. | `I-06`, `I-10`, `RT-20` |
| `ERR_CH_MAP_JCS_SIGNATURE_INVALID` | `-32016` | C→H App Error | No | RFC 8785 JCS signing profile mismatch, invalid signature, or replay violation. | `I-12`, `I-13` |
| `ERR_CH_MAP_ENV_INGRESS_UNATTESTED` | `-32017` | C→H App Error | No | Direct Environment Adapter ingress missing any of the 4 prerequisites or dual `RELAY`+`DIRECT` delivery. | `I-13`, `I-16` |
| `ERR_CH_MAP_SCOPE_AMBIGUITY` | `-32018` | C→H App Error | No | Missing, ambiguous, or cross-tenant `session_scope` / `namespace`. | `I-13`, `RT-18` |
| `ERR_CH_MAP_UNSUPPORTED_PROTOCOL_VERSION` | `-32022` | MCP `2026-07-28` wire (`UnsupportedProtocolVersionError`) & C→H internal BMCP `< 1.2.17` error | No | Unsupported MCP `2026-07-28` version or BMCP artifact revision `< "1.2.17"` (MCP `2025-11-25` wire uses `initialize` negotiation / `-32602`). | `I-13`, `RT-16` |
| `ERR_CH_MAP_DOWNGRADE_FORBIDDEN` | `-32023` | C→H Internal Adapter Error (non-MCP-wire) | No | Attempted silent protocol downgrade across MCP or BMCP versions (`RT-16`). | `I-13`, `RT-16` |
## 6. Falsifiable Acceptance Gates (`GATE-PG6-02-01`..`06`)
All runtime execution vectors and any future performance measurements (`I-22`) carry `[TO_VALIDATE]` status until verified by executable conformance suites:
- **`GATE-PG6-02-01` (Phase-1 Allowlist & Write Pattern Hard Block) `[TO_VALIDATE]`**: Submitting any unregistered operation or `bmcp.memory.write.*` / `bmcp.governance.forget.*` (even with `readOnlyHint: true`) MUST reject with `-32011` / `-32010`.; **`GATE-PG6-02-02` (Cross-Layer Identity Non-Conflation) `[TO_VALIDATE]`**: Injecting `AgentAttemptId == idempotency_key`, a fabricated core `request_id`, or broken `causation_id == sent.message_id` MUST trigger `-32012` / `-32013` / `-32014`.; **`GATE-PG6-02-03` (Protocol Version Negotiation & No Silent Downgrade `RT-16`) `[TO_VALIDATE]`**: Injecting BMCP `< "1.2.17"` or an incompatible MCP version MUST fail explicitly (`-32022` / `-32023` on C→H internal & MCP `2026-07-28`; `initialize` negotiation / `-32602` on MCP `2025-11-25`) with zero silent downgrade.; **`GATE-PG6-02-04` (Environment Adapter Ingress Attestation & Anti-Duplicate Gate) `[TO_VALIDATE]`**: Omitting independent `env_principal_id` or triggering concurrent `RELAY` + `DIRECT` delivery MUST block with `-32017`.; **`GATE-PG6-02-05` (JCS Signing Profile & Ack Fidelity `I-10`) `[TO_VALIDATE]`**: A JCS signing-profile mismatch or claiming `Applied` without explicit Adapter ACK MUST trigger `-32016` / `-32015`.; **`GATE-PG6-02-06` (Bilingual Parity & Cross-Layer Version Baseline `I-23`/`I-24`)**: Automated CI verification confirms `docs/en/` and `docs/zh-CN/` mirrors pin to the exact canonical Git blob SHA and lock `min_supported_bmcp_version: "1.2.17"` in alignment with `PG6-01` and `C-DEC-008`.
## 7. Primary External Standards References
- [MCP Specification 2026-07-28 — Versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning); [MCP Specification 2025-11-25 — Lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle); [A2A Protocol Specification (Latest)](https://a2a-protocol.org/latest/specification/); [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification); [W3C Trace Context Level 2](https://www.w3.org/TR/trace-context-2/); [RFC 8785 — JSON Canonicalization Scheme (JCS)](https://datatracker.ietf.org/doc/html/rfc8785); [gRPC Status Codes](https://grpc.io/docs/guides/status-codes/)
