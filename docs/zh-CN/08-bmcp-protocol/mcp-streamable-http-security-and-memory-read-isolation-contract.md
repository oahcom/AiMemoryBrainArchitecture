---
title: MCP Streamable HTTP 安全与多代理 MemoryReadPort 隔离契约
status: Active
owner: Owner H
version: 1.0.0
last_updated: 2026-12-10
domain: protocol
role: normative-standard
lifecycle:
  archival:
    archived_date: null
    archival_reason: null
    archival_reference: null
authority:
  canonical_status: Non-Canonical
  canonical_conflict_status: None
  normative_status: Normative
bilingual_counterpart:
  source: 08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md
  en: docs/en/08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md
  zh-CN: docs/zh-CN/08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md
---

- Source: [规范源文档](../../../08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md)
- Source revision: 15a77d7d7a7fa89b9cc9c8771de058f10f999a45

# MCP Streamable HTTP 安全与多代理 MemoryReadPort 隔离契约（PG5-01）

## 1. 范围、收口目标与归属
- **收口目标**：补齐 `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`（§2.1–§2.3、§3.1）中的 Streamable HTTP 传输安全、多代理隔离、SSE 断点续传与 `MemoryReadPort` 分页契约，独立成文零碰撞。
- **责任归属**：**Owner H**（主责）、**Owner C**（准入与资源上限）、**Owner I**（权限纪元与租户/作用域隔离）。
- **锚定不变量**：`I-03`（有界读面）、`I-10`（只读零变更）、`I-12`（记忆即非可信数据）、`I-13`（故障闭锁作用域与权限隔离）、`I-16`（确定性状态）、`I-18`（BMCP 写路径隔离）、`I-22`（有界负载）、`I-23`（严格多代理隔离）、`I-24`（纯协议层，零物理代码绑定）。

## 2. 六门禁预分发安全矩阵
每个 Streamable HTTP 请求在进入 JSON-RPC 分发前必须（MUST）依次通过全部 6 道门禁：

| 门禁 | 规范要求 | 失败处置 |
| :--- | :--- | :--- |
| 门禁 1 — 传输层 | 强制 TLS 1.3（仅 `127.0.0.1` / `::1` 本地回环豁免）。 | 拒绝连接 / HTTP `426` |
| 门禁 2 — `Host` | 与配置的 `Host` 白名单精确匹配。 | HTTP `403 Forbidden` |
| 门禁 3 — `Origin` | 与 `Origin` 白名单精确匹配（防 DNS 重绑定攻击）。 | HTTP `403 Forbidden` |
| 门禁 4 — 鉴权 | 每请求校验 `Authorization: Bearer` OAuth 2.1 及 RFC 8707 `aud` 精确匹配；严禁查询参数令牌与上游令牌透传。 | HTTP `401` / `403` |
| 门禁 5 — 协议头 | 无状态校验 MCP `2026-07-28` 派发前头体一致性（对齐 `mcp-transport-and-memory-read-contract.md` §2.2.1）：`Content-Type: application/json`、`Accept`（同时含 `application/json` 与 `text/event-stream`），且对 Request Object 校验 `MCP-Protocol-Version` == `_meta["io.modelcontextprotocol/protocolVersion"]`、`Mcp-Method` == `method`，以及 `tools/call`、`prompts/get`、`resources/read` 的 `Mcp-Name` == `params.name`/`params.uri`（若为 Base64 哨兵编码须先解码）。 | Request 头缺失/畸形/头体不一致返回 HTTP `400` + JSON-RPC `-32020 HeaderMismatch`（Notification 不触发）；畸形 JSON-RPC 信封返回 `-32600 Invalid Request` |
| 门禁 6 — 会话绑定 | `Mcp-Session-Id`（`>= 128-bit` CSPRNG，可见 ASCII `0x21..0x7E`）与 `(principal_id, tenant_or_scope_ref, agent_id)` 密码学绑定。 | HTTP `401` / `403` |

## 3. 多代理 `isolation_envelope` 与 SSE 续传
- **正交隔离信封**：每次请求与流均携带不可变 `isolation_envelope`：`{ principal_id, tenant_or_scope_ref, agent_id, task_id, env_id, session_id, i_permission_epoch, authoritative_forget_fence_generation }`。
- **严禁混同**：`i_permission_epoch`（Owner I）与 `authoritative_forget_fence_generation`（Owner D）严格正交，绝不得（MUST NEVER）合并、互相替代或相互推导。
- **SSE `Last-Event-ID` 闭锁续传**：通过 `Last-Event-ID` 续传 SSE 流时必须（MUST）校验 `i_permission_epoch` 与 `authoritative_forget_fence_generation`；任一计数器推进必须（MUST）故障闭锁返回 HTTP `410 Gone` + `RESYNC_REQUIRED`，且进行中的活跃流必须（MUST）立即中断。

## 4. `MemoryReadPort` 分页与非可信数据边界
- **HMAC 密封键集游标**：分页游标必须（MUST）为绑定 `(envelope_hash, snapshot_id, i_permission_epoch, authoritative_forget_fence_generation)` 的不透明 HMAC 密封令牌；篡改、跨信封或过期纪元游标必须（MUST）故障闭锁拒收。
- **硬负载上限（`I-22`）**：单页 `MAX_PAGE_SIZE = 100` 条；单响应 `MAX_PAYLOAD_BYTES = 1048576`（1 MiB）。
- **强制非指令元数据（`I-10`、`I-12`、`I-18`）**：所有 `MemoryReadPort` 响应必须（MUST）显式输出 `data_trust_class: "UNTRUSTED_MEMORY_DATA"`、`instruction_authority: "NONE"` 与 `bmcp_applied: false`。

## 5. 可证伪验证门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-PG5-01-01` | 非回环明文 HTTP、非白名单 `Host` 或失配 `Origin` 被阻断（`403`/拒连）且实证 `0` 次分发。 |
| `GATE-PG5-01-02` | 缺失/无效 OAuth 2.1 Bearer、RFC 8707 `aud` 不符、URL 查询令牌或上游令牌透传返回 `401`/`403` 且 `0` 次分发。 |
| `GATE-PG5-01-03` | 缺失或失配的 MCP `2026-07-28` Request 协议头（`MCP-Protocol-Version`、`Mcp-Method`、`Mcp-Name`、`Content-Type`、`Accept`）在派发前返回 `-32020 HeaderMismatch`，畸形 JSON-RPC 信封返回 `-32600 Invalid Request`；弱熵（`<128-bit`）、非 `0x21..0x7E` 或跨代理 `Mcp-Session-Id` 被拒收。 |
| `GATE-PG5-01-04` | `isolation_envelope` 完整保留 8 字段且 `i_permission_epoch` 与 `authoritative_forget_fence_generation` 严格正交；跨代理/跨任务缓存或会话复用被拒收（`I-23`）。 |
| `GATE-PG5-01-05` | 任一推进 `i_permission_epoch` 或 `authoritative_forget_fence_generation` 均使 SSE `Last-Event-ID` 续传返回 HTTP `410 Gone` + `RESYNC_REQUIRED`，并立即中断活跃流。 |
| `GATE-PG5-01-06` | `MemoryReadPort` 拒收伪造/过期 HMAC 游标，强制 `MAX_PAGE_SIZE = 100` 与 `MAX_PAYLOAD_BYTES = 1048576`，且恒定输出 `data_trust_class: "UNTRUSTED_MEMORY_DATA"`、`instruction_authority: "NONE"`、`bmcp_applied: false`。 |
