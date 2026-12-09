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

MCP 2026-07-28 及后续版本不再要求 `initialize` / `notifications/initialized` 握手作为请求处理前置条件；该版本同时移除 Streamable HTTP 的协议级会话及 `Mcp-Session-Id` 请求头，并采用无状态请求处理；需要跨请求状态时，使用服务端显式签发的 Handle。`Mcp-Session-Id` 仅适用于截至 `2025-11-25` 的旧版 Streamable HTTP 有状态会话。跨 Agent 委派同时面临 `contextId` 混淆与越权风险。

## Decision

对齐 MCP 版本化初始化语义：对于 `2025-11-25` 及以前版本，初始化握手序列 MUST 可在同一持续逻辑会话内完成；对于 `2026-07-28` 及后续版本，请求处理 MUST NOT 要求此前的 `initialize` 请求或 `notifications/initialized` 通知。仅对于截至 `2025-11-25` 的旧版 Streamable HTTP，有状态协议会话 MUST 使用 `Mcp-Session-Id` 关联连续 HTTP 请求与同一逻辑会话；该旧版逻辑会话 MUST NOT 等同于或依赖一条持续开放的物理 TCP 连接。MCP `2026-07-28` 及后续版本的 Streamable HTTP 移除协议级会话与 `Mcp-Session-Id`，按无状态请求处理；需要跨请求状态时使用服务端显式签发的 Handle。并对齐 `server/discover`、`io.modelcontextprotocol/tasks` 与 A2A v1.0.0 跨 Agent 安全边界。

## Considered Options

- **已选**：JSON/Streamable HTTP 对齐 MCP 2026-07-28（`server/discover`、`CacheableResult`、`io.modelcontextprotocol/tasks`、CIMD、服务端签发显式 Handle）+ A2A v1.0.0 跨 Agent 边界（禁止以 `contextId` 作为租户/权限隔离键，强制网关 OAuth/mTLS 与多跳 OBO 链）。
- **否决**：将 MCP `2026-07-28` 及后续版本的无状态 Streamable HTTP 误述为仍保留旧式协议级会话；信任报文中的裸 `contextId` 作为权限边界。

## Consequences

协议层允许请求自包含处理，同时在采用旧式会话机制时保留逻辑会话连续性，并使逻辑会话不依赖单条物理 TCP 连接；支持水平扩展与无状态重入；具体线协议冻结仍归 Owner H 契约管控。

## Assumptions

JSON 为默认规范编码，保留未来独立版本化二进制编码的扩展位；旧式有状态客户端按显式兼容策略隔离。
