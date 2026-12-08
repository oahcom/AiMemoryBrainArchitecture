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

# ADR-TEC-007：BMCP 编码、传输与跨 Agent 边界

- **Status**：`PROPOSED`（候选 2026 选型基线，待对应 Owner 独立评审与冻结签批；本文创建不等于已批准或已实现）
- **Related Issue**：`#3142`（关联 `#1865`、`13-engineering-decisions/decision-register.md` §6）

## Context

MCP 2026-07-28 已移除旧式协议级有状态会话与 `initialize` 握手，转向彻底无状态化与显式 Handle；跨 Agent 委派同时面临 `contextId` 混淆与越权风险。

## Decision

对齐 MCP 2026-07-28 无状态规范（Streamable HTTP + `server/discover` + `io.modelcontextprotocol/tasks` + 显式 Handle）与 A2A v1.0.0 跨 Agent 安全边界。

## Considered Options

- **已选**：JSON/Streamable HTTP 对齐 MCP 2026-07-28（`server/discover`、`CacheableResult`、`io.modelcontextprotocol/tasks`、CIMD、服务端签发显式 Handle）+ A2A v1.0.0 跨 Agent 边界（禁止以 `contextId` 作为租户/权限隔离键，强制网关 OAuth/mTLS 与多跳 OBO 链）。
- **否决**：继续新建依赖长连接有状态 `Mcp-Session-Id` 的协议扩展；信任报文中的裸 `contextId` 作为权限边界。

## Consequences

协议层彻底解耦物理连接与逻辑状态，支持水平扩展与无状态重入；具体线协议冻结仍归 Owner H 契约管控。

## Assumptions

JSON 为默认规范编码，保留未来独立版本化二进制编码的扩展位；旧式有状态客户端按显式兼容策略隔离。
