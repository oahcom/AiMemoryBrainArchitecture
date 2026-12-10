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
        - "Issue #3629 (PG6-02): English mirror of Phase-1 read-only operation allowlist, C->H identity crosswalk, and MCP 2026-07-28 negotiation contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3629 (PG6-02); runtime verification remains OPEN/Unverified ([TO_VALIDATE])."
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
    canonical_status: "Non-Canonical"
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
    source: "07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md"
  steward: "Owner C (Primary: Agent Integration), Owner A, Owner E, Owner F, Owner G, Owner H, Owner I"
---

# Phase-1 Read-Only Operation Allowlist, `C -> H` Identity Crosswalk, and MCP `2026-07-28` Negotiation Contract (`PG6-02`)

- Source: [Canonical root contract](../../../07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md)
- Source revision: 543ac9bfcbba47f70d663153e56201cce3211aea
- Chinese counterpart: [Phase-1 只读操作白名单、C->H 身份映射与 MCP 2026-07-28 协商契约](../../zh-CN/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3629` / `PG6-02`; runtime conformance `[TO_VALIDATE]`).

## 1. Purpose, Authority & Non-Overlapping Boundaries

This English reader mirror tracks the canonical Stage-1 specification for Issue `#3629` (`PG6-02`), owned primarily by **Owner C** (Agent Integration) with co-signers **Owner A, E, F, G, H, I**. It closes the audited gaps in `agent-integration-guide.md` (L60/L79/L99/L110/L142-144), `agent-integration-overview.md` (L62/L184-185/L281/L286-287), and `agent-integration-architecture-completion.md` (L327-338, `RT-05`/`RT-06`/`RT-07`/`RT-16`) via deferred Stage-2 back-links.

- **Non-Overlapping Delegation**: 5D `IdempotencyNamespace` -> `PG4-02`; OTel telemetry & quotas -> `PG4-04`; MCP TLS/stdio transport security -> `PG5-01`.
- **Invariants**: Binds strictly to `I-06`, `I-10`, `I-12`, `I-13`, `I-16`, `I-22`, `I-23`, and `I-24`; MUST NOT introduce `I-25` or touch `crates/**`.

## 2. `Phase1ReadOnlyOperationRegistryAndMcpBindingV1`

Only six fail-closed Phase-1 read-only operations are permitted across `C -> H`; unregistered operations reject with `ERR_CH_MAP_UNREGISTERED_OPERATION` (`-32011`):

| Op ID | MCP Surface / URI | RFC 8785 JCS Profile | Semantics |
| --- | --- | --- | --- |
| `CH-OP-001` | `aimba_protocol_probe` | `JCS_NEGOTIATION_V1` | Capability and protocol-version probe (H-owned negotiation). |
| `CH-OP-002` | `aimba_memory_recall` | `JCS_RO_QUERY_V1` | Read-only recall via F-owned query API + I/D authz (never a BMCP Search family). |
| `CH-OP-003` | `aimba://context/v1/{session_scope}/{snapshot_id}` | `JCS_RO_RESOURCE_V1` | Read-only G-owned `ContextVersion` snapshot bound to validated `session_scope`. |
| `CH-OP-004` | `aimba://memory/v1/{namespace}/{memory_id}` | `JCS_RO_RESOURCE_V1` | Read-only D-owned memory entity; payload treated strictly as untrusted data (`I-12`). |
| `CH-OP-005` | `aimba_memory_explain_read` | `JCS_RO_QUERY_V1` | Read-only provenance/lineage explanation query. |
| `CH-OP-006` | `aimba://audit/v1/receipts/{correlation_id}` | `JCS_RO_RESOURCE_V1` | Read-only receipt lookup; receipt visibility does not imply `Applied` (`I-06`, `I-10`). |

- `trust_mcp_readonly_hint_as_authz: false`: MCP `readOnlyHint` is advisory only and MUST NEVER authorize requests.
- `forbidden_phase2_write_patterns`: `["bmcp.memory.write.*", "bmcp.memory.mutate.*", "bmcp.governance.forget.*", "bmcp.compiler.commit.*"]` MUST hard-reject with `ERR_CH_MAP_PHASE1_WRITE_FORBIDDEN` (`-32010`) even if `readOnlyHint: true` is present.
- Every operation requires RFC 8785 JCS canonicalization under its bound signing profile (`JCS_RO_QUERY_V1 | JCS_RO_RESOURCE_V1 | JCS_NEGOTIATION_V1`); mismatch/invalid signature triggers `ERR_CH_MAP_JCS_SIGNATURE_INVALID` (`-32016`).

## 3. `AgentToBmcpIdentityCrosswalkContractV1`

- `AgentRequestId <-> correlation_id` for cross-call logical correlation.
- `AgentAttemptId` maps locally 1:1 to `message_id` and is **FORBIDDEN** as `idempotency_key` or transport retry counter (`-32012` `ERR_CH_MAP_ATTEMPT_ID_MISUSE`, `I-16`).
- `causation_id == sent.message_id` MUST hold for `RT-06` causal-chain auditing (`-32014` `ERR_CH_MAP_IDENTITY_CONFLATION`).
- `forbid_c_fabricate_core_request_id: true`: Owner C MUST NOT fabricate core `request_id` (`-32013` `ERR_CH_MAP_CORE_REQUEST_ID_FABRICATED`).
- W3C `traceparent` / `baggage` are read-only telemetry projections only and MUST NEVER serve as authz or idempotency inputs (`-32014`).
- Claiming `Applied` without an explicit Adapter ACK triggers `-32015` (`ERR_CH_MAP_ACK_FIDELITY_VIOLATION`, `I-06`/`I-10`); ambiguous or cross-tenant scope triggers `-32018` (`ERR_CH_MAP_SCOPE_AMBIGUITY`, `I-13`).

## 4. `ProtocolVersionNegotiationAndEnvIngressContractV1`

- `min_supported_bmcp_version: "1.2.17"` (locked to `C-DEC-008` and `PG6-01`, never relaxed to `"1.0"`).
- Supports MCP `2026-07-28` (stateless `_meta.protocolVersion`, `MCP-Protocol-Version` HTTP header, `-32022` `UnsupportedProtocolVersionError`) and MCP `2025-11-25` (`initialize` handshake).
- `silent_downgrade_allowed: false` (`RT-16`): BMCP `< "1.2.17"` or incompatible MCP versions fail explicitly with `-32022` (`ERR_CH_MAP_UNSUPPORTED_PROTOCOL_VERSION`) or `-32023` (`ERR_CH_MAP_DOWNGRADE_FORBIDDEN`).
- `environment_adapter_ingress_mode` defaults to `RELAY_VIA_AGENT_ADAPTER`. `DIRECT_ATTESTED_READ_ONLY` is permitted only when all four prerequisites hold simultaneously: (1) independent `env_principal_id` authz, (2) Phase-1 read-only allowlist check, (3) independent RFC 8785 JCS signing credential, and (4) single-path anti-duplicate delivery gate (mutually exclusive with `RELAY`). Any violation triggers `-32017` (`ERR_CH_MAP_ENV_INGRESS_UNATTESTED`).

## 5. Standard Error Codes & Falsifiable Acceptance Gates

- **11 JSON-RPC Error Codes**: `ERR_CH_MAP_PHASE1_WRITE_FORBIDDEN` (`-32010`), `ERR_CH_MAP_UNREGISTERED_OPERATION` (`-32011`), `ERR_CH_MAP_ATTEMPT_ID_MISUSE` (`-32012`), `ERR_CH_MAP_CORE_REQUEST_ID_FABRICATED` (`-32013`), `ERR_CH_MAP_IDENTITY_CONFLATION` (`-32014`), `ERR_CH_MAP_ACK_FIDELITY_VIOLATION` (`-32015`), `ERR_CH_MAP_JCS_SIGNATURE_INVALID` (`-32016`), `ERR_CH_MAP_ENV_INGRESS_UNATTESTED` (`-32017`), `ERR_CH_MAP_SCOPE_AMBIGUITY` (`-32018`), `ERR_CH_MAP_UNSUPPORTED_PROTOCOL_VERSION` (`-32022`), `ERR_CH_MAP_DOWNGRADE_FORBIDDEN` (`-32023`).
- **`GATE-PG6-02-01` `[TO_VALIDATE]`**: Unregistered op or Phase-2 write pattern (even with `readOnlyHint: true`) rejects with `-32011` / `-32010`.
- **`GATE-PG6-02-02` `[TO_VALIDATE]`**: `AgentAttemptId == idempotency_key`, fabricated core `request_id`, or broken `causation_id == sent.message_id` triggers `-32012` / `-32013` / `-32014`.
- **`GATE-PG6-02-03` `[TO_VALIDATE]`**: BMCP `< "1.2.17"` or incompatible MCP version returns `-32022` / `-32023` with zero silent downgrade (`RT-16`).
- **`GATE-PG6-02-04` `[TO_VALIDATE]`**: Missing `env_principal_id` or dual `RELAY`+`DIRECT` delivery blocks with `-32017`.
- **`GATE-PG6-02-05` `[TO_VALIDATE]`**: JCS signing-profile mismatch or claiming `Applied` without explicit Adapter ACK triggers `-32016` / `-32015` (`I-10`).
- **`GATE-PG6-02-06`**: Automated CI confirms `docs/en/` and `docs/zh-CN/` parity (`I-23`/`I-24`) and `"1.2.17"` baseline alignment with `PG6-01` and `C-DEC-008`.

## 6. Primary External Standards References

- [MCP Specification 2026-07-28 — Versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)
- [MCP Specification 2025-11-25 — Lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
- [A2A Protocol Specification (Latest)](https://a2a-protocol.org/latest/specification/)
- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)
- [W3C Trace Context Level 2](https://www.w3.org/TR/trace-context-2/)
- [RFC 8785 — JSON Canonicalization Scheme (JCS)](https://datatracker.ietf.org/doc/html/rfc8785)
- [gRPC Status Codes](https://grpc.io/docs/guides/status-codes/)
