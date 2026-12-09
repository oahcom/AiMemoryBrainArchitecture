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

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

MCP 版本升级改变初始化与 Streamable HTTP 会话语义；旧版兼容和跨 Agent 委派需要明确的身份、会话与授权边界。

## Decision

协议规则按版本区分：`2025-11-25` 及以前版本 MUST 在同一持续逻辑会话内完成初始化握手；`2026-07-28` 及以后版本 MUST NOT 要求此前的 `initialize` 或 `notifications/initialized`。仅旧版 Streamable HTTP 使用 `Mcp-Session-Id` 关联连续 HTTP 请求，逻辑会话 MUST NOT 依赖持续开放的 TCP 连接；新版无协议级会话，需要跨请求状态时仅使用服务端签发的 Handle。对齐 `server/discover`、`CacheableResult`、`io.modelcontextprotocol/tasks`、CIMD 与 A2A v1.0.0；`contextId` 不得作为租户/权限键，跨 Agent 委派须经网关 OAuth/mTLS 与多跳 OBO 链。

## Considered Options

- **否决**：将 MCP `2026-07-28` 及后续版本的无状态 Streamable HTTP 误述为仍保留旧式协议级会话；信任报文中的裸 `contextId` 作为权限边界。

## Consequences

协议层允许请求自包含处理，同时在采用旧式会话机制时保留逻辑会话连续性，并使逻辑会话不依赖单条物理 TCP 连接；支持水平扩展与无状态重入；具体线协议冻结仍归 Owner H 契约管控。

## Assumptions

JSON 为默认规范编码，保留未来独立版本化二进制编码的扩展位；旧式有状态客户端按显式兼容策略隔离。
