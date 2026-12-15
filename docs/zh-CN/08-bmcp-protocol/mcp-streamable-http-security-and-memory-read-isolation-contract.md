---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3475"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Proposed normative text pending owner ratification."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

- Source: [规范源文档](../../../08-bmcp-protocol/mcp-streamable-http-security-and-memory-read-isolation-contract.md)
- Source revision: 970522f9abd7031c6e821cddb554edcefa295c4b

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
| 门禁 5 — 协议头 | 对齐 `08-bmcp-protocol/mcp-transport-and-memory-read-contract.en.md` §2.2.1：**（a）HTTP 内容协商（同时适用于 Request 与 Notification）**：`Content-Type: application/json` 及 `Accept`（同时含 `application/json` 与 `text/event-stream`）；**（b）JSON-RPC 分类与结构校验**：在元数据头校验前优先完成 JSON 解析（`-32700`）与 Request/Notification/禁止消息类型判定（`-32600 Invalid Request`）；**（c）3 项 Request Object 标准元数据头（仅限 Request Object）**：`MCP-Protocol-Version` == `_meta["io.modelcontextprotocol/protocolVersion"]`、`Mcp-Method` == `method`，以及 `tools/call`、`prompts/get`、`resources/read` 的 `Mcp-Name` == `params.name`/`params.uri`（若为 Base64 哨兵编码须先解码）。 | 解析与结构错误判定优先（`-32700` / `-32600 Invalid Request`）；HTTP 内容协商失败返回 HTTP 错误状态（`415`/`406`/`400`，Notification POST 可返回空体或无 `id` 错误对象，绝不触发 `-32020`）；Request Object 元数据头缺失/畸形/不一致返回 HTTP `400` + `-32020 HeaderMismatch`（Notification 省略此 3 头绝不得（MUST NOT）触发 `-32020`，合法接收返回 HTTP `202 Accepted`） |
| 门禁 6 — 会话绑定（按 MCP 版本分支，`#4246`） | **仅限历史有状态 MCP `<= 2025-11-25`**：`Mcp-Session-Id`（`>= 128-bit` CSPRNG，可见 ASCII `0x21..0x7E`）与 `(principal_id, tenant_or_scope_ref, agent_id)` 密码学绑定。**无状态 MCP `>= 2026-07-28`（`SEP-2575`，见 `mcp-transport-and-memory-read-contract.en.md` §2.2.2）**：严禁（MUST NOT）强制要求 `Mcp-Session-Id`，改由门禁 4 OAuth 2.1 与无状态 `server/discover` 及不透明句柄按请求绑定隔离上下文。 | `<= 2025-11-25`：HTTP `401` / `403`；`>= 2026-07-28`：豁免会话头要求（伪造身份由门禁 4 拒收） |

## 3. 多代理 `isolation_envelope` 与 SSE 续传
- **正交隔离信封与可信认证上下文绑定（`I-13`）**：每次请求与流均携带不可变 `isolation_envelope`：`{ principal_id, tenant_or_scope_ref, agent_id, task_id, env_id, session_id, i_permission_epoch, authoritative_forget_fence_generation }`。`isolation_envelope` 的主体与作用域字段必须（MUST）唯一源自可信传输/OAuth 2.1/会话认证上下文（门禁 4 与门禁 6）；严禁（MUST NOT）由 JSON-RPC `params`/`_meta` 伪造或覆盖主体、租户或 scope，且派发前必须（MUST）校验其与实际授权上下文的一致性，不一致即故障闭锁拒收（`I-13`）。**会话字段语义分离（`#4246`）**：`isolation_envelope.session_id` 表示本地逻辑 `AgentSessionId`/请求级关联上下文——在历史有状态 MCP `<= 2025-11-25` 中必须绑定门禁 6 `Mcp-Session-Id` 与门禁 4 身份，而在无状态 MCP `>= 2026-07-28`（`SEP-2575`）中必须严格由门禁 4 OAuth 2.1 声明与签名不透明句柄导出，严禁要求传输层 `Mcp-Session-Id` 或变相重新引入服务端隐式传输会话状态。
- **严禁混同**：`i_permission_epoch`（Owner I）与 `authoritative_forget_fence_generation`（Owner D）严格正交，绝不得（MUST NOT）合并、互相替代或相互推导。
- **按 MCP 版本分支的断连/SSE 恢复（`#4246`）**：**（a）仅限历史有状态 MCP `<= 2025-11-25`**：通过 `Last-Event-ID` 续传 SSE 流时必须（MUST）校验 `i_permission_epoch` 与 `authoritative_forget_fence_generation`；任一计数器推进必须（MUST）故障闭锁返回 HTTP `410 Gone` + `RESYNC_REQUIRED`，且进行中的活跃流必须（MUST）立即中断。**（b）无状态 MCP `>= 2026-07-28`（`SEP-2575`，`mcp-transport-and-memory-read-contract.en.md` §2.2.2）**：严禁（MUST NOT）要求 `Last-Event-ID`；流断连或结果不确定时必须通过显式不透明句柄与幂等对账恢复（`-32036` `BMCP_OUTCOME_INDETERMINATE` / `RECONCILE_FIRST`），且活跃流遇纪元或栅栏推进仍须故障闭锁中断。

## 4. `MemoryReadPort` 分页与非可信数据边界
- **HMAC 密封键集游标**：分页游标必须（MUST）为绑定 `(envelope_hash, snapshot_id, i_permission_epoch, authoritative_forget_fence_generation)` 的不透明 HMAC 密封令牌；篡改、跨信封或过期纪元游标必须（MUST）故障闭锁拒收。
- **硬负载上限（`I-22`）**：单页 `MAX_PAGE_SIZE = 100` 条；单响应 `MAX_PAYLOAD_BYTES = 1048576`（1 MiB）。
- **强制非指令元数据（`I-10`、`I-12`、`I-18`）**：所有 `MemoryReadPort` 响应必须（MUST）显式输出 `data_trust_class: "UNTRUSTED_MEMORY_DATA"`、`instruction_authority: "NONE"` 与 `bmcp_applied: false`。

## 5. 可证伪验证门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-PG5-01-01` | 非回环明文 HTTP、非白名单 `Host` 或失配 `Origin` 被阻断（`403`/拒连）且实证 `0` 次分发。 |
| `GATE-PG5-01-02` | 缺失/无效 OAuth 2.1 Bearer、RFC 8707 `aud` 不符、URL 查询令牌或上游令牌透传返回 `401`/`403` 且 `0` 次分发。 |
| `GATE-PG5-01-03` | 内容协商失败（`Content-Type`、`Accept`）在 HTTP 传输层拒绝 Request 与 Notification（Notification 绝不返回 `-32020`）；`-32700`/`-32600` 判定优先于元数据头校验；Request Object 标准元数据头（`MCP-Protocol-Version`、`Mcp-Method`、`Mcp-Name`）缺失/失配返回 HTTP `400` + `-32020 HeaderMismatch` 而省略它们的 Notification 绝不触发 `-32020`；历史 `<= 2025-11-25` 拒收弱熵（`<128-bit`）、非 `0x21..0x7E` 或跨代理 `Mcp-Session-Id`，而 `>= 2026-07-28`（`SEP-2575`）省略 `Mcp-Session-Id` 的无状态请求绝不得在门禁 6 被拒收。 |
| `GATE-PG5-01-04` | `isolation_envelope` 完整保留 8 字段且 `i_permission_epoch` 与 `authoritative_forget_fence_generation` 严格正交；跨代理/跨任务缓存或会话复用被拒收（`I-23`）。 |
| `GATE-PG5-01-05` | 历史 `<= 2025-11-25` 下任一推进 `i_permission_epoch` 或 `authoritative_forget_fence_generation` 均使 SSE `Last-Event-ID` 续传返回 HTTP `410 Gone` + `RESYNC_REQUIRED` 并立即中断活跃流；`>= 2026-07-28`（`SEP-2575`）不要求 `Last-Event-ID`，断连或纪元/栅栏推进时中断活跃流并强制通过不透明句柄执行 `-32036` `RECONCILE_FIRST`。 |
| `GATE-PG5-01-06` | `MemoryReadPort` 拒收伪造/过期 HMAC 游标，强制 `MAX_PAGE_SIZE = 100` 与 `MAX_PAYLOAD_BYTES = 1048576`，且恒定输出 `data_trust_class: "UNTRUSTED_MEMORY_DATA"`、`instruction_authority: "NONE"`、`bmcp_applied: false`。 |
