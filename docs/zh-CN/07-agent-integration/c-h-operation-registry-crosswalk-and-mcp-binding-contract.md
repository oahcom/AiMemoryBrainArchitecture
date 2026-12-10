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
        - "Issue #3629 (PG6-02)：Phase-1 只读操作白名单、C->H 身份映射与 MCP 2026-07-28 协商契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3629（PG6-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "Phase-1 只读白名单（CH-OP-001..006）、C->H 不可混用身份映射及锚定 BMCP 1.2.17 的 MCP 2026-07-28/2025-11-25 协商契约"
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
    en: "docs/en/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md"
    zh-CN: null
  steward: "Owner C（主责：Agent 集成）、Owner A、Owner E、Owner F、Owner G、Owner H、Owner I"
---

# Phase-1 只读操作白名单、`C -> H` 身份映射与 MCP `2026-07-28` 协商契约（`PG6-02`）

- 源规范：[根级完整规范文档](../../../07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md)
- 源文件版本：09bdf0107bca0e23b39174869ef04956f086afb6
- 英文对应：[Phase-1 Read-Only Operation Allowlist, C -> H Identity Crosswalk, and MCP 2026-07-28 Negotiation Contract](../../en/07-agent-integration/c-h-operation-registry-crosswalk-and-mcp-binding-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3629` / `PG6-02` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-06`、`I-10`、`I-12`、`I-13`、`I-16`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. Phase-1 只读白名单（`CH-OP-001`..`006`）与身份不可混用映射

- 仅允许 `CH-OP-001..006` 及对应 RFC 8785 JCS 签名档；`trust_mcp_readonly_hint_as_authz: false`；硬拒 Phase-2 写/遗忘/编译模式（`-32010`）。
- 强制 `AgentRequestId <-> correlation_id`、`AgentAttemptId <-> message_id`（禁作 `idempotency_key`）、`causation_id == sent.message_id`、`forbid_c_fabricate_core_request_id: true`，W3C `traceparent`/`baggage` 仅作只读遥测。

## 2. 版本协商、环境适配器入口与门禁（`GATE-PG6-02-01`..`06`）

- 锁定 `min_supported_bmcp_version: "1.2.17"`、MCP `2026-07-28`/`2025-11-25`、`silent_downgrade_allowed: false`、默认 `RELAY_VIA_AGENT_ADAPTER` 防双路重投、11 项 `-32010..-32023` 错误码及 `GATE-PG6-02-01..06`。
