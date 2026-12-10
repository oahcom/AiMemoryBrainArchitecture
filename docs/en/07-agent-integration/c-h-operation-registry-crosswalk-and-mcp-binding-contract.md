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
      last_verification_note: "English mirror for Issue #3629 (PG6-02); runtime verification remains OPEN/Unverified."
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

- Source specification: [Canonical root contract](../../../07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md)
- Source revision: 09bdf0107bca0e23b39174869ef04956f086afb6
- Chinese counterpart: [Phase-1 只读操作白名单、C->H 身份映射与 MCP 2026-07-28 协商契约](../../zh-CN/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3629` / `PG6-02`; binds to `I-06`, `I-10`, `I-12`, `I-13`, `I-16`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Phase-1 Allowlist (`CH-OP-001`..`006`) & Identity Crosswalk

- Allows only `CH-OP-001..006` with RFC 8785 JCS signing profiles; `trust_mcp_readonly_hint_as_authz: false`; rejects Phase-2 write patterns (`-32010`).
- Enforces `AgentRequestId <-> correlation_id`, `AgentAttemptId <-> message_id` (never `idempotency_key`), `causation_id == sent.message_id`, `forbid_c_fabricate_core_request_id: true`, and telemetry-only W3C `traceparent`/`baggage`.

## 2. Negotiation, Env Ingress & Gates (`GATE-PG6-02-01`..`06`)

- Locks `min_supported_bmcp_version: "1.2.17"`, MCP `2026-07-28`/`2025-11-25`, `silent_downgrade_allowed: false`, single-path Environment Adapter ingress (`RELAY_VIA_AGENT_ADAPTER` default), 11 `-32010..-32023` error codes, and `GATE-PG6-02-01..06`.
