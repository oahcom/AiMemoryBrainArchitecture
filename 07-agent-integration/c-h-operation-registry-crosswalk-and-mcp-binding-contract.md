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
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3629 (PG6-02); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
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
  steward: "Owner C (Primary: Agent Integration), Owner A, Owner E, Owner F, Owner G, Owner H, Owner I"
---

# Phase-1 Read-Only Operation Allowlist, `C -> H` Identity Crosswalk, and MCP `2026-07-28` Negotiation Contract (`PG6-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3629` / `PG6-02`)
> **Authority & Boundaries**: Complements `07-agent-integration/agent-integration-guide.md`, `07-agent-integration/agent-integration-overview.md`, and `07-agent-integration/agent-integration-architecture-completion.md` (`RT-05/06/07/16`) via deferred Stage-2 back-links. Aligns strictly with `C-DEC-008` and `PG6-01` (`min_supported_bmcp_version: "1.2.17"`). Non-overlapping delegation: 5D `IdempotencyNamespace` (`PG4-02`), OTel telemetry & quotas (`PG4-04`), MCP TLS/stdio transport (`PG5-01`). Strictly binds to `I-06`, `I-10`, `I-12`, `I-13`, `I-16`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `Phase1ReadOnlyOperationRegistryAndMcpBindingV1`

- **Fail-Closed Allowlist (`CH-OP-001`..`006`)**:
  1. `CH-OP-001`: `aimba_protocol_probe` (`JCS_NEGOTIATION_V1`)
  2. `CH-OP-002`: `aimba_memory_recall` (`JCS_RO_QUERY_V1`)
  3. `CH-OP-003`: `aimba://context/v1/{session_scope}/{snapshot_id}` (`JCS_RO_RESOURCE_V1`)
  4. `CH-OP-004`: `aimba://memory/v1/{namespace}/{memory_id}` (`JCS_RO_RESOURCE_V1`)
  5. `CH-OP-005`: `aimba_memory_explain_read` (`JCS_RO_QUERY_V1`)
  6. `CH-OP-006`: `aimba://audit/v1/receipts/{correlation_id}` (`JCS_RO_RESOURCE_V1`)
- **Hard Prohibitions**: `trust_mcp_readonly_hint_as_authz: false`; `forbidden_phase2_write_patterns: ["bmcp.memory.write.*", "bmcp.memory.mutate.*", "bmcp.governance.forget.*", "bmcp.compiler.commit.*"]` reject with `ERR_CH_MAP_PHASE1_WRITE_FORBIDDEN` (`-32010`).

## 2. `AgentToBmcpIdentityCrosswalkContractV1` & `ProtocolVersionNegotiationAndEnvIngressContractV1`

- **Non-Conflating Crosswalk**: `AgentRequestId <-> correlation_id`; `AgentAttemptId` maps 1:1 to `message_id` (NEVER `idempotency_key` or transport retry count); `causation_id == sent.message_id` (`RT-06`); `forbid_c_fabricate_core_request_id: true`; W3C `traceparent`/`baggage` are read-only telemetry projections only.
- **Version Negotiation & Env Ingress**: `min_supported_bmcp_version: "1.2.17"`; supports MCP `2026-07-28` (`_meta.protocolVersion`, `MCP-Protocol-Version`, `-32022`) and `2025-11-25` (`initialize`); `silent_downgrade_allowed: false` (`RT-16`); `environment_adapter_ingress_mode` defaults to `RELAY_VIA_AGENT_ADAPTER` (`DIRECT_ATTESTED_READ_ONLY` only with `env_principal_id`, read-only allowlist, independent signature, and single-path anti-duplicate gate).
- **11 Error Codes (JSON-RPC)**: `ERR_CH_MAP_PHASE1_WRITE_FORBIDDEN` (`-32010`), `ERR_CH_MAP_UNREGISTERED_OPERATION` (`-32011`), `ERR_CH_MAP_ATTEMPT_ID_MISUSE` (`-32012`), `ERR_CH_MAP_CORE_REQUEST_ID_FABRICATED` (`-32013`), `ERR_CH_MAP_IDENTITY_CONFLATION` (`-32014`), `ERR_CH_MAP_ACK_FIDELITY_VIOLATION` (`-32015`), `ERR_CH_MAP_JCS_SIGNATURE_INVALID` (`-32016`), `ERR_CH_MAP_ENV_INGRESS_UNATTESTED` (`-32017`), `ERR_CH_MAP_SCOPE_AMBIGUITY` (`-32018`), `ERR_CH_MAP_UNSUPPORTED_PROTOCOL_VERSION` (`-32022`), `ERR_CH_MAP_DOWNGRADE_FORBIDDEN` (`-32023`).

## 3. Falsifiable Acceptance Gates (`GATE-PG6-02-01`..`06`)

- `GATE-PG6-02-01`: Unregistered op or Phase-2 write pattern (even with `readOnlyHint: true`) rejects with `-32011` / `-32010`.
- `GATE-PG6-02-02`: `AgentAttemptId == idempotency_key`, fabricated core `request_id`, or broken `causation_id` triggers `-32012` / `-32013` / `-32014`.
- `GATE-PG6-02-03`: BMCP `< "1.2.17"` or incompatible MCP version returns `-32022` / `-32023` with zero silent downgrade (`RT-16`).
- `GATE-PG6-02-04`: Missing `env_principal_id` or dual `RELAY`+`DIRECT` delivery blocks with `-32017`.
- `GATE-PG6-02-05`: JCS profile mismatch or claiming `Applied` without explicit Adapter ack triggers `-32016` / `-32015` (`I-10`).
- `GATE-PG6-02-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) and `"1.2.17"` alignment with `PG6-01` / `C-DEC-008`.
