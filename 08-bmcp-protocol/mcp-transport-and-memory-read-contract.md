---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "NOT_ASSERTED — no Owner act or delegated authorization"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #1873"
        - "Issue #874"
        - "Issue #3122"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Promoted to Normative SSOT under Issue #3122 (Under-Review). No Owner approval or independent runtime conformance verdict is asserted."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "MCP transport interoperability"
      - "JSON-RPC error classification"
      - "MemoryReadPort authentication"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

# BMCP MCP 传输、JSON-RPC 错误及 MemoryReadPort 认证读取契约

## 1. 范围与效力

本文件定义 MCP 服务端的标准 MCP 会话、JSON-RPC 2.0 错误处理以及 MemoryReadPort 认证读取在 MCP 工具调用边界上的协议义务。MCP 与 BMCP 是不同层次：MCP 面向 Agent Host/Client 与工具或资源服务器之间的标准化交互，负责 MCP Server 生命周期、方法、工具/资源暴露、MCP 请求/响应及协议错误；BMCP 面向 Agent Adapter/Runtime 与 Memory Brain，负责 Memory-control 消息语义和版本化 BMCP 契约。

Agent Integration (C) 负责 Agent-facing 兼容、MCP 分派映射、请求关联、校验和响应映射，不拥有 H 的 wire contract。MCP Server Runtime 负责 listener/process 生命周期及 MCP 协议处理，不拥有 canonical memory semantics。Protocol Gateway / BMCP (H) 负责经过认证的协议 envelope、版本/能力协商、wire schemas、transport、ACK 编码及校验，不解释语义真值，也不拥有 memory。MCP 工具调用可映射为内部类型化操作，但本身不是 BMCP 消息；只有明确跨越已接受 BMCP adapter boundary 的操作才使用 H 定义的 BMCP wire/transport。MCP 成功不代表 BMCP 接受、投递、ACK 或 Applied。BMCP 不取代 I authorization、D lifecycle/Forget 或 G Context authority。

以下领域仍处于 OPEN 状态，且明确属于本文件的 OUT OF SCOPE：多 Agent 共享、Provider capability profile、完整的跨 Agent provenance 与 delegation 协议（如委派令牌签发、Agent 发现与溯源图语义）、portable export/import，以及迁移兼容矩阵。本文件不定义、不裁决，也不声称已收敛上述任何领域；这些领域的需求与处置仍有待单独规范和审查。仅在本文件的 MCP/网关安全边界内，第 4.4 节规定跨 Agent 请求抵达网关时的最小 Fail-Closed 入口护栏。

本文件不定义 Rust 实现，不指定具体函数、线程模型、锁策略、数据库实现或网络库。

本文件中的 MUST、MUST NOT、SHALL 和 SHALL NOT 按 RFC 2119 表示规范义务。

本文件已按 Issue #3122 晋升为 `Normative`（当前 `decision_status: Under-Review`、`Non-Canonical`、`Unverified`），不代表 Owner 已签署批准或运行时实现已验证。

### 1.1 逻辑 `bmcp://` URI 语法与 MCP Streamable HTTP 传输 SSOT 边界

`08-bmcp-protocol/` 是逻辑 `bmcp://` URI 语法与 MCP Streamable HTTP 传输边界的唯一规范性权威（Sole Normative SSOT）：

- **逻辑 URI 语法：** 逻辑 BMCP 资源标识采用 `bmcp://<authority>/<namespace>/<resource_path>[?<query>]` 形式，仅用于跨层逻辑资源寻址与协议引用；实现 MUST NOT 凭逻辑 `bmcp://` URI 推断未声明的默认端口、TLS 配置、二进制线帧或底层传输句柄。
- **MCP Streamable HTTP 传输边界：** Phase 1 对外标准传输严格限定于本文件定义的 MCP Streamable HTTP / JSON-RPC 2.0 边界；任何面向 `bmcp://` 的二进制线帧编解码（binary wire framing）及专用客户端/服务端传输处理器均明确延期至 Phase 2，且与 `#3117` 信任链边界完全兼容。

## 2. MCP 传输与会话边界

### 2.1 多消息会话与版本化初始化

对于 MCP 协议版本 `2025-11-25` 及以前的版本，一个 MCP 会话 MUST 支持在同一逻辑会话内顺序交换多条独立 JSON-RPC 消息。服务端 MUST NOT 将一个传输连接等同于一条 JSON-RPC 消息。

对于 MCP 协议版本 `2025-11-25` 及以前的版本，以下初始化握手及工具调用序列 MUST 能在同一持续逻辑会话内完成：

1. `initialize`
2. `notifications/initialized`
3. `tools/list`
4. `tools/call`

此握手序列仅适用于 MCP 协议版本 `2025-11-25` 及以前的版本。MUST NOT 将其作为 MCP 协议版本 `2026-07-28` 及后续版本的前置条件。对于 `2026-07-28` 及后续版本，每个请求 MUST 能作为自包含的协议请求独立处理；请求处理 MUST NOT 要求此前已发送 `initialize` 请求或 `notifications/initialized` 通知。客户端 MAY 在未发送这两条握手消息的情况下发送其他有效的 `tools/list` 或 `tools/call` 请求，但该请求自身仍须满足认证、授权和方法级校验要求。

每条消息 MUST 独立完成帧识别、JSON 解析、JSON-RPC 分类和对应的响应处理。

对于定义了持续逻辑会话的协议版本，一条消息的结束 MUST NOT 被解释为整个会话的结束。逻辑会话的连续性 MUST 由适用的传输方式和协议版本决定，不得假定其取决于某一条物理 TCP 连接的存续时间。

### 2.2 帧定界

对于 stdio 传输：

- 单条 stdio 传输连接 MUST 承载顺序消息流；每条消息均以其末尾的 LF 换行符定界。
- 每条消息 MUST 为一个完整 UTF-8 JSON-RPC JSON 文本。
- 每条消息 MUST 以 LF 换行符结束。
- 一个换行定界帧 MUST 仅对应一条 JSON-RPC 消息。
- 同一输入流 MUST 允许连续承载多条消息。
- 接收方 MUST 逐帧解析，MUST NOT 将整个连接内容当作一个 JSON 文档。
- JSON 字符串中的换行 MUST 使用 JSON 转义表示，MUST NOT 形成未转义的物理换行。
- 空帧 MUST 作为独立的解析失败处理，不得直接当作正常 EOF 丢弃。
- 对于 MCP `2025-03-26`，一个 stdio 帧 MAY 包含一条 JSON-RPC Request、Notification 或 Response；也 MAY 包含由一个或多个 Request 和/或 Notification 组成的 JSON-RPC batch。接收方 MUST 将该数组作为一个 batch 消息，按该版本适用的 JSON-RPC batch 语义处理；MUST 为其中的 Request 生成对应响应，且 MUST NOT 为其中的 Notification 生成响应。
- 自 MCP `2025-06-18` 起，每个 stdio 帧 MUST 恰好包含一条 JSON-RPC Request、Notification 或 Response；MUST NOT 包含 JSON-RPC batch 数组。

对于 Streamable HTTP 传输：

- 对于 MCP `2025-03-26`，HTTP `POST` 请求体 MAY 包含一条 JSON-RPC request、notification 或 response；也 MAY 包含由一个或多个 request 和/或 notification 组成的数组，或由一个或多个 response 组成的数组。接收方 MUST 按该协议版本适用的 JSON-RPC batch 语义处理允许的数组。
- 对于 MCP `2025-03-26`，仅含 Response Object 的合法数组，以及不含 Request Object 的合法 Notification Object / Response Object 数组，服务端 MUST 在接受后返回 HTTP `202 Accepted` 和空响应体；MUST NOT 为其中的 Response Object 或 Notification Object 生成 JSON-RPC response。若服务端不能接受该数组，MUST 返回 HTTP error status，MUST NOT 将其伪装为成功接收。包含一个或多个 Request Object 的合法数组 MUST 按该版本适用的 JSON-RPC batch 语义处理；服务端 MUST 仅为其中的 Request Object 生成对应响应，MUST NOT 为 Notification Object 生成响应，并 MUST 通过该 HTTP 交互允许的响应模式返回这些响应。
- 自 MCP `2025-06-18` 起，每个 HTTP `POST` 请求体 MUST 恰好包含一条适用于所协商 MCP 协议版本的 JSON-RPC 消息；JSON-RPC batch（批量数组）MUST NOT 作为 Streamable HTTP `POST` 的合法消息集合。对于 MCP `2025-11-25`，该单条消息 MAY 为 request、notification 或 response。对于 MCP `2026-07-28` 及后续版本，客户端发出的 `POST` 请求体 MUST 恰好包含一条 request 或 notification，MUST NOT 包含 response 或 JSON-RPC batch。HTTP 响应边界 MUST 独立遵守。
- 对于使用旧版会话机制的有状态 Streamable HTTP 会话，MUST 使用 `Mcp-Session-Id` 将连续的 HTTP 请求关联到同一逻辑会话。
- `Mcp-Session-Id` 标识的逻辑会话 MUST NOT 等同于或依赖于一条持续开放的物理 TCP 连接。不同 HTTP 请求 MAY 使用不同底层连接，同时引用同一逻辑会话。
- 无状态 Streamable HTTP 交互 MUST 按各自请求/响应边界处理，不得凭空增加持久连接要求。

### 2.2.1 现代 Streamable HTTP 请求元数据（MCP `2026-07-28` 及后续版本）

对于 MCP `2026-07-28` 及后续版本，以下标准请求元数据的存在性及请求体一致性验证仅适用于客户端发送的 Streamable HTTP `POST` Request Object：

- `MCP-Protocol-Version` MUST 存在，其值 MUST 与请求体 `_meta` 中 `io.modelcontextprotocol/protocolVersion` 的值完全一致。
- `Mcp-Method` MUST 存在，其值 MUST 与 JSON-RPC Request Object 顶层 `method` 的值完全一致。
- 对于 `tools/call`、`prompts/get` 和 `resources/read` Request Object，`Mcp-Name` MUST 存在；其值 MUST 分别与请求体 `params.name` 或 `params.uri` 的适用值一致。其他方法 MUST NOT 仅因缺少该方法不要求的 `Mcp-Name` 而被判定为请求头缺失。

HTTP `POST` 请求 MUST 使用 `Content-Type: application/json`，并且 `Accept` MUST 同时列出 `application/json` 和 `text/event-stream`。上述 HTTP 内容协商要求适用于 Request Object 和 Notification Object。

HTTP header 字段名比较 MUST 不区分大小写；适用的标准请求元数据 header 值比较 MUST 区分大小写。若 Request Object 的 `Mcp-Name` 使用协议规定的 Base64 sentinel 编码，服务端 MUST 先解码，再与对应请求体值比较。

服务端 MUST 在 Request Object 的方法分派或操作执行之前，验证所有适用的必需标准请求元数据 header 及其对应请求体值。任何适用的必需标准请求元数据 header 缺失、格式错误或与对应请求体值不一致时，服务端 MUST 拒绝该 Request Object，MUST NOT 依据请求头或请求体中的任一不一致值继续分派。

对于上述 Request Object 请求头验证失败，服务端 MUST 返回 HTTP `400 Bad Request`，并 MUST 包含 JSON-RPC error response，其错误码 MUST 为 `-32020`，名称为 `HeaderMismatch`。该错误响应的 `id` MUST 遵循第 3.2 节的请求 ID 规则。`-32020` 是现代 Streamable HTTP Request Object 元数据验证错误，MUST NOT 替代 JSON-RPC 解析、请求信封、方法、参数或服务端执行错误。

对于 Notification Object，本版本的 Streamable HTTP 规范未定义 `MCP-Protocol-Version`、`Mcp-Method` 或 `Mcp-Name` 的必需性及其请求头/请求体一致性验证要求。服务端 MUST NOT 仅因 Notification Object 缺少上述任一标准请求元数据 header，或无法执行上述 header/请求体一致性比较，而将该通知判定为 `HeaderMismatch` 或要求返回 `-32020`。如果服务端接受该 notification POST，MUST 返回 HTTP `202 Accepted` 且不得包含响应体。如果服务端无法接受该 notification POST，MUST 返回 HTTP error status；响应体 MAY 为空，也 MAY 包含一个不带 `id` 的 JSON-RPC error object。该可选错误对象是 HTTP notification POST 拒绝的传输层错误载荷，不是对 notification 的 JSON-RPC response。服务端 MUST NOT 将 `-32020` 作为此类 notification 拒绝的强制响应。

每种传输绑定 MUST 定义自身的消息边界、顺序和适用的会话生命周期。接收方 MUST NOT 将 stdio 换行帧定界套用于 HTTP 消息，也不得强加跨传输共用的单一物理持久连接前提。

### 2.2.2 MCP `2026-07-28` 无状态 Handle、`tasks`、CIMD 与 OTel `_meta` 契约（Issue #3145）

在 MCP `2026-07-28` 及后续版本（SEP-2567 / SEP-2575 / SEP-2663 / SEP-414）既有自包含请求元数据（§2.2.1）与免握手执行（§2.3）基础上，服务端与网关 MUST 执行彻底无状态请求模型：

1. **无状态发现与禁用会话头**：服务端 MUST NOT 要求 `Mcp-Session-Id` 或连接级会话状态；能力发现 MUST 通过无状态 `server/discover` 暴露。
2. **不透明 Handle 与 `CacheableResult`**：跨轮游标（`commit_watermark`、`context_cursor`、`working_set_handle`）及分页令牌 MUST 为服务端签发且带完整性保护的不透明 Handle。可缓存只读响应 MUST 使用 `CacheableResult`，显式携带非负有限整数 `ttlMs`（`0` 表示立即过期/不缓存）与 `cacheScope`（`private` / `public`，已认证记忆读默认为 `private`）。
3. **异步长任务（`io.modelcontextprotocol/tasks`，SEP-2663）**：针对支持任务增强的 `tools/call` 请求（服务端 MUST NOT 对不支持任务增强的请求类型返回 `CreateTaskResult`），离线巩固、批量回放及耗时编排 MUST 通过每请求能力（per-request capabilities）协商 `io.modelcontextprotocol/tasks`（客户端未声明支持时须 Fail-Closed，不得返回未协商的任务 Handle），返回以 `resultType: "task"` 判别且携带高熵服务端生成 `taskId` 的 `CreateTaskResult`，并在每次 `tasks/get`、`tasks/update` 与 `tasks/cancel` 请求中强制校验调用方认证与授权（不得将 `taskId` 视为持有者凭证），且 MUST NOT 长期挂起 HTTP/TCP 连接。
4. **CIMD 认证替代 DCR**：外部客户端注册与认证发现 MUST 采用 Client ID Metadata Document（CIMD）并弃用 DCR；未验证元数据、TLS 或签名失败时 MUST Fail-Closed 拒绝。
5. **OpenTelemetry `_meta`（SEP-414）**：请求 `_meta` 中的 W3C `traceparent` 与 `tracestate` MUST 透传并绑定审计日志，且 MUST NOT 参与权限判定或租户路由。

### 2.2.3 Streamable HTTP Origin/Host 校验、stdio 白名单与 OAuth/配置防漂移硬化（SEC12-06 / Issue #3334）

1. **Origin/Host 与 DNS Rebinding 防护（`CVE-2025-49596`）**：
   - **端点绑定与 `Host` 白名单**：本地 Streamable HTTP 端点 MUST 严格绑定至环回接口（`127.0.0.1` / `::1`），并强制校验精确环回 `Host` 白名单（`127.0.0.1`、`[::1]`、`localhost`，含显式端口或归一化默认端口）。网关 Streamable HTTP 端点 MUST 强制校验部署显式配置的精确 `Host` 白名单。禁止通配符（`*`）、后缀/子域模糊匹配、缺失/空 `Host` 及重复 `Host` 头。
   - **`Origin` 白名单**：当请求携带 `Origin` 头时，端点 MUST 按规范化 `(scheme, host, port)` 三元组与显式精确 `Origin` 白名单比对（禁止通配符 `*`、`null` 源及前缀/后缀模糊匹配）。未携带 `Origin` 头的请求仅在非浏览器客户端且端点策略显式允许时 MAY 放行，否则 MUST Fail-Closed 拒绝。
   - **Streamable HTTP 失败语义**：缺失、畸形或重复的 `Host` 头 MUST Fail-Closed 返回 HTTP `400 Bad Request`；白名单不匹配（跨源、未授权 `Host` 或 DNS Rebinding 企图）MUST Fail-Closed 返回 HTTP `403 Forbidden`。被拒绝请求 MUST NOT 执行任何 MCP 处理器、建立会话或泄露白名单配置，且 MUST 记录安全审计事件。
   - **stdio 传输命令白名单与失败语义**：stdio 传输 MUST 将子进程启动限制在显式精确白名单内（经符号链接规范化解析后的绝对可执行文件路径）并校验显式参数数组（`argv`），且 MUST NOT 通过 Shell 包装器（`sh -c`、`cmd.exe /c` 或等价方式）启动。任何未在白名单中的可执行文件、符号链接逃逸或非法参数数组 MUST Fail-Closed 且零子进程启动（zero spawn），返回结构化拒绝错误并记录安全审计事件。
2. **外部 OAuth 元数据与 CIMD URL 约束（`CVE-2025-6514`）**：
   - **协议、RFC 3986 语法与无 Shell 执行**：CIMD 与外部 OAuth 元数据发现 URL MUST 仅使用 `https://` 协议，并 MUST 严格解析为带有非空主机的合法 RFC 3986 绝对 URI。合法的 RFC 3986 查询与路径语法（包括 `?`、`&`、`=`、`%XX` 百分号编码及标准 unreserved/sub-delim 字符）MUST 予以放行，不得使用一刀切的 Shell 元字符黑名单误杀。控制字符（`0x00–0x1F`、`0x7F`）、ASCII 空白字符（`CR`/`LF`/`TAB`/空格）、嵌入 NUL 字节、畸形百分号编码及 `userinfo`（`user:pass@`）凭据段 MUST 拒绝。元数据发现与认证流程 MUST 将解析后的 URL 直接传入结构化 HTTP 客户端 API，且 MUST NEVER 经由命令 Shell 传递或拼接执行。
   - **白名单、防 SSRF 与失败语义**：解析后的目标主机 MUST 命中已配置的 OAuth/CIMD 签发方主机白名单（精确主机或显式配置的域名策略，禁止 `*` 通配符），且 MUST NOT 解析至环回、链路本地、RFC 1918/ULA 私有或未指定 IP 网段（包括 HTTP 重定向目标）。任何 URL 校验失败、非白名单主机、命中 SSRF、TLS/签名校验失败或非法重定向 MUST 立即 Fail-Closed——中止元数据发现与令牌签发且不缓存未验证元数据，并记录安全审计事件。
3. **工作区配置防静默漂移（`CVE-2025-54135` / `54136` / `61590`）**：
   - **清单摘要校验与失败语义**：在工具/服务端注册或热重载前，运行时 MUST 计算 `.mcp.json` 及受管工作区工具配置文件的 SHA-256 摘要，并与已签名/已审批清单中的预期值精确比对。任何缺失审批清单、文件不可读/格式畸形或 SHA-256 不一致均 MUST Fail-Closed——阻断工具/服务端加载，不得静默回退至未校验或旧版本配置，并记录安全审计事件。

   > **验证边界说明（契约前置门禁阶段）**：当前仓库尚未包含 BMCP Rust/生产传输运行时实现（无 `crates/` 实现代码）；`scripts/ci/test_bmcp_transport_security_controls.py` 仅为 `SPEC-DEFINED` 契约参考守卫与双语一致性单测，不冒充生产运行时，实际生产端点强制执行依赖后续 Rust/runtime 实现落地。

### 2.3 初始化通知与版本范围

对于 MCP 协议版本 `2025-11-25` 及以前的版本，在 `initialize` 交互成功后，`notifications/initialized` 是用于表示初始化完成的 JSON-RPC notification。

服务端 MUST NOT 对其返回 JSON-RPC response。

服务端 MUST NOT 将 JSON-RPC error response 作为对该 notification 的响应；但现代 Streamable HTTP notification POST 无法接受时，服务端 MAY 按第 2.2.1 节在 HTTP error response body 中提供不带 `id` 的 JSON-RPC error object。

服务端 MUST NOT 将该通知解释为普通请求，也不得为其合成 `id: null` 响应。

上述 notification 无响应语义适用于所有 JSON-RPC notification，而不只适用于 `notifications/initialized`；现代 Streamable HTTP notification POST 被拒绝时，第 2.2.1 节允许的、不带 `id` 的 HTTP 错误载荷不构成对 notification 的 JSON-RPC response。

成功接收该通知后，服务端 MUST 继续保持逻辑会话可用，以便接收后续 `tools/list` 和 `tools/call` 消息。

依据第 2.1 节，MCP `2026-07-28`+ 请求无需握手即可自包含处理；如仍收到 `notifications/initialized` 通知，该消息继续受 JSON-RPC notification 语义约束，MUST NOT 返回响应。

## 3. JSON-RPC 解析与错误分类

### 3.1 基本判定顺序

JSON-RPC 消息处理 MUST 按以下顺序执行：

1. 消息帧识别及 JSON 文本解析。
2. 根据协商的 MCP 协议版本和传输规则，将解析后的值分类为 JSON-RPC Request Object、Notification Object 或 Response Object。
3. 验证已分类消息的结构，并强制执行该传输方式允许的消息类型。
4. 对合法的 Request Object 或 Notification Object 进行方法名称识别。
5. 方法参数验证。
6. 方法执行及服务端运行错误处理。

Request Object 具有合法的 JSON-RPC 2.0 请求信封结构且包含 `id`；Notification Object 具有合法的请求信封结构但不包含 `id`；Response Object 具有合法的 JSON-RPC 2.0 响应信封结构，包含 `id`，且恰好包含 `result` 或 `error` 之一。MUST 先区分这些消息类别，再执行 Request Object 验证或方法分派。

对于 MCP `2025-03-26` Streamable HTTP 中允许的 JSON-RPC batch 数组，接收方 MUST 将其作为 batch 按该版本适用的 JSON-RPC 规则处理，MUST NOT 将整个数组误分类为单个 Request Object、Notification Object 或 Response Object。自 MCP `2025-06-18` 起，Streamable HTTP `POST` 中的 JSON-RPC batch 数组不被允许，MUST 按 `-32600 Invalid Request` 拒绝。

对于 MCP `2025-03-26` Streamable HTTP，合法的 Response-Object-only 数组，以及不含 Request Object 的 Notification Object / Response Object 数组，在服务端接受后 MUST 获得 HTTP `202 Accepted` 和空响应体；服务端 MUST NOT 为其中的 Response Object 或 Notification Object 生成 JSON-RPC response。不能接受该数组时，服务端 MUST 返回 HTTP error status。包含 Request Object 的合法数组 MUST 按 JSON-RPC batch 语义处理，并且只为其中的 Request Object 生成响应；Notification Object MUST 保持无响应语义。

对于 MCP `2025-11-25` Streamable HTTP，客户端发起的 HTTP `POST` 请求体允许包含合法的 Response Object。服务端 MUST 接受该响应并将其与对应的服务端发起请求关联，同时返回 HTTP `202 Accepted`；MUST NOT 将该响应作为新请求处理，也不得针对该响应生成 JSON-RPC response。HTTP `POST` 中收到的合法 Notification Object 同样 MUST 获得 HTTP `202 Accepted`，且 MUST NOT 获得 JSON-RPC response。HTTP `202 Accepted` 是传输层确认，不是 JSON-RPC 消息。

对于 MCP `2026-07-28` 及后续版本，客户端发起的 Streamable HTTP `POST` MUST NOT 包含 Response Object；此类不允许的消息 MUST 按第 3.4 节规定拒绝。合法 Request Object 继续进入方法识别、参数验证和执行阶段。合法 Notification Object 继续进入通知处理，且 MUST NOT 产生作为该 notification 的 JSON-RPC response；现代 Streamable HTTP notification POST 被拒绝时，仅可按第 2.2.1 节返回 HTTP error status，并可选择附带该节允许的不带 `id` 的错误载荷。

格式错误的 JSON-RPC 结构，以及协商的协议版本或传输方式不允许的消息类型，MUST 分类为 `-32600 Invalid Request`。对于可有效识别为 notification 的输入，MUST 遵守通知无响应语义。后一阶段 MUST NOT 覆盖前一阶段已经确定的错误类别。

### 3.2 错误码分工

| 错误码 | 名称 | 触发条件 | 响应要求 |
|---|---|---|---|
| `-32700` | Parse error | JSON 文本无法解析，包含空消息帧 | `id` MUST 为 `null`；JSON 解析失败，无法从输入中提取请求 ID |
| `-32600` | Invalid Request | JSON 合法，但消息作为 JSON-RPC 消息结构无效，或其消息类型不受协商的协议版本或传输方式允许，包括现代 Streamable HTTP `POST` 中不允许的 Response Object | 按 JSON-RPC 2.0 第 5 节回显可可靠识别的有效请求 `id`；否则响应 `id` MUST 为 `null` |
| `-32601` | Method not found | 请求信封合法，但方法不存在 | 返回 Method not found |
| `-32602` | Invalid params | 方法存在，但请求参数不符合方法契约 | 返回 Invalid params |
| `-32000` | Server error | 请求已通过协议及参数验证，但服务端执行失败 | 返回服务端错误 |
| `-32020` | HeaderMismatch | 现代 Streamable HTTP Request Object 的适用必需标准请求头缺失、格式错误，或与对应请求体值不一致 | MUST 返回 HTTP `400 Bad Request` 和 JSON-RPC error response；响应 `id` 遵循本节请求 ID 规则 |

对于响应 `id` 处理，服务端 MUST 在信封验证之前，按以下确定性规则分类原始顶层 JSON 值；该分类独立于 `jsonrpc` 版本字段、`method` 的类型、`params` 的类型以及其他任何信封成员的合法性：顶层值不是 JSON Object（包括 Array、String、Number、Boolean 或 `null`）时，不是候选 Request Object；JSON Object 含有 `result` 成员或 `error` 成员时，是 Response Object，其 `id` MUST NOT 被视为请求 `id`；否则，JSON Object 含有 `method` 成员或 `id` 成员时，是候选 Request Object；其他 JSON Object 均不是候选 Request Object。对于候选 Request Object 的 `-32600` 响应，当且仅当原始对象恰好含有一个顶层 `id` 成员，且其值为 JSON String、Number 或 `null` 时，服务端 MUST 原样回显该顶层 `id`，保持其类型和值不变；否则，响应 `id` MUST 为 JSON `null`。后续信封验证失败，包括缺失或错误的 `jsonrpc` 版本字段、非 String 类型的 `method`，或既非 Object 也非 Array 的 `params` 值，MUST NOT 改变候选 Request Object 的识别结论或响应 `id` 义务：因此，可提取的有效 `id` 与 `-32600 Invalid Request` MUST 同时成立。顶层 Response Object 或任何非对象顶层值的 `id` MUST NOT 被重新解释为请求 `id`。

对于上述规则所识别的候选 Request Object 所产生的 JSON-RPC error response，其响应对象的 `id` MUST 遵循 JSON-RPC 2.0 第 5 节：仅当能够从原请求顶层对象中可靠识别有效 `id` 成员时，才 MUST 原样回显该值（String、Number 或 Null），不得转换其类型或值；若无法可靠识别有效请求 `id`，响应 `id` MUST 为 JSON `null`。服务端 MUST NOT 从嵌套字段、非对象值或含糊/重复的 `id` 成员推断请求 ID。此响应 `id` 规则独立于错误码分类，MUST NOT 改变错误码分类结果。Notification Object MUST 遵守 notification 无响应语义，且 MUST NOT 产生作为该 notification 的 JSON-RPC response；但现代 Streamable HTTP notification POST 被拒绝时，第 2.2.1 节明确允许的、不带 `id` 的可选 HTTP 错误载荷不属于对 notification 的 JSON-RPC response。

### 3.3 Parse error 的强制语义

当一条消息无法解析为合法 JSON 文本时，服务端 MUST 返回 JSON-RPC 2.0 错误响应：

- `code` MUST 为 `-32700`。
- `message` MUST 为 `Parse error`。
- `id` MUST 始终为 `null`，因为 JSON 解析失败的输入无法确定请求 ID。

无论不可解析输入的片段中是否看似包含 ID，`-32700` 响应的 `id` MUST 为 `null`。

服务端 MUST NOT 仅关闭连接、静默丢弃消息或以无响应 EOF 代替该错误响应。

空消息帧 MUST 适用同一解析失败语义。

### 3.4 合法 JSON 与协议结构错误的区分

JSON 解析成功本身并不能证明解析结果是有效的 JSON-RPC Request Object。接收方 MUST 先区分 Request Object、Notification Object 和 Response Object，再依据协商的 MCP 版本及传输规则执行请求信封验证或方法分派。

对于 MCP `2025-11-25` Streamable HTTP，客户端发起的 `POST` 请求体中结构合法的 Response Object 属于允许的消息，并非无效的 Request Object。服务端 MUST 接受该消息，将其与对应的服务端发起请求关联，并返回 HTTP `202 Accepted`，不得生成 JSON-RPC response。结构合法的 Notification Object 同样以 HTTP `202 Accepted` 接受，且 MUST NOT 获得 JSON-RPC response。这些 HTTP 确认不会改变 JSON-RPC 消息语义。对于 MCP `2026-07-28` 及后续版本，客户端发起的 Streamable HTTP `POST` 中不允许出现 Response Object，MUST 将其作为 `-32600 Invalid Request` 拒绝。

任何 JSON 合法但作为 JSON-RPC 消息格式错误，或其消息类型不受协商的协议版本或传输方式允许的值，MUST 分类为 `-32600`，不得分类为 `-32700`、`-32601`、`-32602` 或 `-32000`。例如：顶层值不是对象；缺失或错误的 `jsonrpc: "2.0"`；被声明为 Request Object 或 Notification Object 的消息缺少 `method` 或其类型不是 String；存在但类型既不是 Object 也不是 Array 的 `params`；以及缺少有效 `id` 或未恰好包含 `result`、`error` 之一的 Response Object。合法且允许的 Response Object MUST NOT 仅因其不是 Request Object 而被拒绝。合法 Notification Object MUST 保持 notification 无响应语义；现代 Streamable HTTP notification POST 被拒绝时，第 2.2.1 节允许的、不带 `id` 的可选 HTTP 错误载荷不构成对 notification 的 JSON-RPC response。格式错误或不允许的消息 MUST NOT 被分派为方法调用。适用 JSON-RPC 错误响应时，其 `id` MUST 遵循第 3.2 节的唯一权威定义。

错误码分类 MUST 仅依据第 3.1 节规定的消息分类、传输/版本许可及结构验证阶段决定；`id` 的存在、有效性或可提取性 MUST NOT 改变错误码分类。对任何产生 error response 的请求，`id` 回显或置为 `null` 均 MUST 严格遵循第 3.2 节所述 JSON-RPC 2.0 第 5 节规则。

`-32700` Parse error 响应的 `id` MUST 为 `null`，具体要求见第 3.3 节。

合法 JSON-RPC 信封中出现未知方法 MUST 分类为 `-32601`。

合法方法对应的参数结构或类型不符合方法契约 MUST 分类为 `-32602`。

服务端执行阶段发生的错误 MUST NOT 被伪装成 JSON 解析错误或方法参数错误。

### 3.5 错误码不可互换性

上述五类 JSON-RPC 核心错误码 MUST 保持各自独立的协议语义。`-32020` 是独立的现代 Streamable HTTP 请求元数据验证错误，不属于这五类 JSON-RPC 核心错误。

服务端 MUST NOT：

- 将合法 JSON 的结构错误标记为 `-32700`。
- 将未知方法标记为 `-32602`。
- 将参数错误标记为 `-32601`。
- 将 JSON 解析错误标记为 `-32600`。
- 将服务端执行失败伪装成 `-32602`。
- 使用 `-32000` 代替可以明确识别的解析、信封、方法或参数错误。
- 将请求头与请求体的现代 Streamable HTTP 元数据不匹配标记为 `-32000` 或 `-32600`，而不是 `-32020`。
- 将 `-32020` 用于现代 Streamable HTTP 请求元数据不匹配之外的错误。
- 仅因现代 Streamable HTTP Notification Object 缺少 `MCP-Protocol-Version`、`Mcp-Method` 或 `Mcp-Name`，或未执行这些 header 的请求头/请求体一致性比较，就将该 notification 判定为 `HeaderMismatch` 或要求返回 `-32020`。
- 将现代 Streamable HTTP notification POST 的拒绝处理为必须包含 JSON-RPC error response；此类拒绝 MUST 遵守第 2.2.1 节规定的 HTTP error status 及可选、不带 `id` 的错误载荷语义。

合法 Notification Object MUST 保持 notification 无响应语义；现代 Streamable HTTP notification POST 被拒绝时，第 2.2.1 节允许的、不带 `id` 的可选 HTTP 错误载荷不构成对 notification 的 JSON-RPC response。

## 3.6 `UnsupportedProtocolVersionError` 协议版本协商错误契约

协议版本协商 MUST 严格区分 `08-bmcp-protocol/protocol-index.md`（`BMCP-1.2.17-BASELINE-STATUS-01`）与 `08-bmcp-protocol/version-release-policy.yaml` 中定义的三个独立版本轴：

1. **MCP 线协议版本（`MCP-Protocol-Version`）**：在北向 MCP 传输层协商（如第 2.2.1 节所述的 `2026-07-28` / `2025-11-25`）。不受支持的 MCP 线协议版本 MUST Fail-Closed 拒绝（MCP `2026-07-28` 返回 `-32022` `UnsupportedProtocolVersionError`；MCP `2025-11-25` 按 `initialize` / `-32602` 处理）。
2. **BMCP Schema 构件修订版本（`schema_artifact_revision`）**：由 `08-bmcp-protocol/version-release-policy.yaml` 治理。仅处于 `ACTIVE` 生命周期态且允许接纳新请求的 `DECIDED` 构件（即唯一的 Phase 1 `DECIDED` 基线 `bmcp.coc-jf10-unified-1.2.17`，`schema_artifact_revision = "1.2.17"`，`lifecycle_state: ACTIVE`）允许放行；`DRAFT`、`CANDIDATE`（含 Phase-2 `1.3.0` 候选特性）、无有效授权的 `DEPRECATED`、`RETIRED` 与 `SUPERSEDED` 构件版本 MUST Fail-Closed 拒绝并返回 `UnsupportedProtocolVersionError`。`canonical_current_declaration.status = UNDECLARED`（`NOT DECLARED`）MUST NOT 被解释为否定 `ACTIVE` Phase 1 基线 `"1.2.17"` 的有效性。
3. **BMCP 信封线族语法版本（`schema_version`）**：`schema_version = "1.3.0"`（即 `08-bmcp-protocol/validators/canonical_validator.py` 中的 `WIRE_SCHEMA_VERSION = "1.3.0"`）仅标识信封线族语法版本，MUST NOT 与 Phase-2 `1.3.0` `CANDIDATE` 协议特性混淆，亦 MUST NOT 在与 `schema_artifact_revision = "1.2.17"` 配对时被误判为 `CANDIDATE` 而拒绝。

当客户端在所协商版本轴上请求不受支持的版本（或请求处于非激活生命周期态的 BMCP 构件版本）时，网关与服务端 MUST Fail-Closed 拒绝请求，并在错误载荷中返回结构化的 `UnsupportedProtocolVersionError`：

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "required": ["error_code", "requested_version", "supported_versions", "negotiation_hint"],
  "properties": {
    "error_code": { "const": "UNSUPPORTED_PROTOCOL_VERSION" },
    "requested_version": { "type": "string", "minLength": 1 },
    "supported_versions": {
      "type": "array",
      "minItems": 1,
      "items": { "type": "string", "minLength": 1 }
    },
    "negotiation_hint": { "type": "string", "minLength": 1 }
  }
}
```

- `error_code` MUST 固定为 `"UNSUPPORTED_PROTOCOL_VERSION"`。
- `requested_version` MUST 原样回显客户端在所协商版本轴上请求的版本标识。
- `supported_versions` MUST 仅列出同一协商版本轴上当前允许接纳新请求的版本数组（MCP 传输协商对应受支持的 MCP 线协议版本，BMCP 构件协商对应策略中处于 `ACTIVE` 状态的 `schema_artifact_revision`，如 `"1.2.17"`——严禁跨轴混用，严禁包含 `CANDIDATE` / Phase-2 `1.3.0` / `DEPRECATED` / `RETIRED` / `SUPERSEDED` 版本，且不得声称 `canonical_current_declaration` 已声明）。
- `negotiation_hint` MUST 提供非空的机器/人工可读协商提示，且 MUST NOT 泄露未公开内部拓扑或密钥状态。

## 4. MemoryReadPort 认证读取边界

### 4.1 身份来源

MemoryReadPort 调用者身份 MUST 来自可信传输层认证上下文。

可信身份 MUST 至少包括：

- authenticated principal；
- authenticated tenant；
- 与该 principal 对应的授权上下文。

上述身份 MUST 由受信任的传输认证边界建立。

JSON-RPC 参数 MUST NOT 作为调用者身份来源。

JSON-RPC 参数 MUST NOT 覆盖、替换或提升传输认证所建立的 principal 或 tenant。

请求参数中即使包含 `principal_id`、`tenant_id`、`user_id` 或类似字段，也 MUST NOT 将这些字段解释为可信调用者身份。

MemoryReadPort MUST 仅接受由受信任的认证边界提供的身份上下文。

### 4.2 未认证调用者

未认证调用者 MUST 在 MemoryReadPort 调用之前被拒绝。

未认证调用者 MUST NOT 触发任何 MemoryReadPort 读取。

未认证调用者 MUST NOT 通过请求参数提供的身份字段获得读取权限。

协议可见层 MUST 返回非成功工具结果：

- `isError: true`
- 错误类型：`Unauthenticated`

未认证与已认证但无读取授权是两个不同状态。

未认证 MUST NOT 被转换为匿名读取，也不得伪装成 `NotFound`。

### 4.3 已认证但未授权调用者

已认证调用者若不满足读取所需的 principal class、scope 或 capability，MUST 被拒绝。

此类拒绝 MUST 返回非成功工具结果：

- `isError: true`
- 错误类型：`Unauthorized`

该拒绝 MUST 发生在受保护数据读取之前。

协议 MUST NOT 向未获授权的调用者泄露受保护内容、资源存在性或内部存储诊断。

### 4.4 A2A v1.0.0 跨 Agent 安全红线（`contextId` 与多跳 OBO 链）

仅作为 Fail-Closed 网关/MCP 入口护栏（不裁决完整 A2A 委派或溯源协议，相关完整协议按第 1 节仍属 OPEN/OUT OF SCOPE），服务端与网关在接收跨 Agent 请求时（防范 `A2ABreak` 类攻击）MUST 强制执行：

1. **禁止将 `contextId` 用作隔离键**：`contextId` 属于会话上下文分组与关联标识（遵循 A2A v1.0.0），MUST NOT 替代主体认证、租户隔离、资源所有权或 Scope 授权；仅凭 `contextId` 发起的访问请求 MUST 在网关入口到达存储/运行时前 Fail-Closed 拒绝。
2. **网关侧 OAuth / mTLS 所有权校验**：每次跨 Agent 请求 MUST 在网关线性化入口独立验证调用方 OAuth/mTLS 对目标资源、租户及 `contextId` 的所有权；校验不可用或结果不确定时 MUST Default-Deny。
3. **委派请求的 Fail-Closed 入口校验**：任何声称具备委派或多跳授权的跨 Agent 请求，若缺少由外部治理、可验证且证明有效权限未放大的委派证据，MUST 在网关入口 Fail-Closed 拒绝；本文件不定义委派令牌 Schema、签发流程或溯源图语义（按第 1 节仍属 OPEN/OUT OF SCOPE）。
   - **PG1-04 委派令牌密码学锚点**：当入口校验外部治理的委派令牌签名时，网关 MUST 仅接受基于 `RFC 8785`（JSON Canonicalization Scheme, JCS）规范化载荷的 `Ed25519` 或 `EcdsaP256Fixed` 签名，并在未声明算法、算法降级或 JCS 规范化不一致时 Fail-Closed 拒绝。

### 4.5 MemoryReadPort 非规范 Partial-Scope Projection 响应隔离契约（#1191 Option C / Issue #3101）

依据 `09-security-governance/scope-and-revocation-policy.md` §15.1 与 `09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md`，当 `MemoryReadPort` 返回部分作用域投影（`#1128` Option B / `#1191` Option C）时，响应契约 MUST 显式区分非规范投影与规范 `MemoryVersion`：

1. **强制响应判别字段**：每个携带部分作用域投影的 `MemoryReadPort` 响应 MUST 显式设置 `projection_mode: "PARTIAL_SCOPE_PROJECTION"`、`is_canonical_memory_version: false` 以及 `aggregate_derivation_policy: "DERIVED_FROM_AUTHORIZED_CLAIMS_ONLY"`。
2. **权威成员集与衍生边界（`#1191` Option C）**：`claim_revision_refs` 为唯一权威成员集合；`entity_refs`、`relation_refs`、`source_refs` 与 `provenance_refs` MUST 仅从 I 授权可见的 `ClaimRevision` 子集确定性衍生，MUST NOT 复制规范 `MemoryVersion` 引用数组或预计算聚合摘要。
3. **下游非规范禁止复用意图**：调用方与下游 Context 组装器 MUST NOT 将 `is_canonical_memory_version: false` 的响应视为完整规范 `MemoryVersion`，亦 MUST NOT 将其标识复用作规范缓存键。
4. **Fail-Closed 拒绝与协议映射透传**：部分作用域投影响应缺少上述元数据或元数据自相矛盾时，MUST 以 `NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION` fail-closed 拒绝（按 §5.2 映射为 MCP 工具结果 `IntegrityFailure` + `structured_reason: "NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION"`）；若已授权 `ClaimRevision` 子集为空或授权处于 `Unknown` / `RevocationPending`，MUST 按安全治理边界（I）依据 `09-security-governance/scope-and-revocation-policy.md` §15.1 作出的确定性防探测决策 fail-closed（零部分载荷），并按 §5.1–§5.2 确定性透传为 MCP 工具结果（`isError: true`，禁止转为 JSON-RPC `error`）：`RESOURCE_NOT_FOUND` 映射为 `NotFound`（`structured_reason: "RESOURCE_NOT_FOUND"`），`SCOPE_PROJECTION_DENIED` 映射为 `Unauthorized`（`structured_reason: "SCOPE_PROJECTION_DENIED"`）；协议层 MUST NOT 将防探测 `RESOURCE_NOT_FOUND` 覆盖为 `Unauthorized` 或 `SCOPE_PROJECTION_DENIED`。

## 5. MemoryReadPort 六类错误的协议可见映射

### 5.1 统一规则

MemoryReadPort 返回给 MCP-facing adapter 的以下六种类型化错误，其协议可见映射属于 MCP 工具执行边界，由 MCP Server Runtime / Agent Integration (C) 负责；这些错误不是 BMCP 消息，也不是 H 所拥有的 wire-contract 错误：

- `Unknown`
- `Unavailable`
- `InvalidRequest`
- `Unauthorized`
- `NotFound`
- `IntegrityFailure`

六种错误 MUST 全部表现为 MCP 工具结果。

六种错误 MUST 使用 `isError: true`。

六种错误 MUST 保留各自稳定、可机器识别的错误类型。

六种错误 MUST NOT 被转换为 JSON-RPC `error` 对象。

六种错误均 MUST 终止当前读取操作，且 MUST NOT 在错误发生后继续读取受保护数据。

来自安全治理边界（Layer-09 `scope-and-revocation-policy.md` §15.1）的部分作用域投影 fail-closed 裁决码（`RESOURCE_NOT_FOUND`、`SCOPE_PROJECTION_DENIED`、`NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`）MUST 严格按 §5.2 确定性映射为上述 MCP 工具结果（`isError: true`，不得转换为 JSON-RPC `error`），并通过机器可识别的 `structured_reason` 无歧义透传，不得泄露不可访问资源的存在性或覆盖防探测决策。

### 5.2 MCP 工具结果错误映射表

| 错误 | 协议可见结果（含 `structured_reason` 映射） | 必须终止当前读取 | 附加约束 |
|---|---|---|---|
| `Unknown` | 工具结果 `Unknown` | 是 | MUST NOT 推断为 `NotFound` 或成功 |
| `Unavailable` | 工具结果 `Unavailable` | 是 | MUST NOT 伪装成成功或权威性缺失 |
| `InvalidRequest` | 工具结果 `InvalidRequest` | 是 | MUST NOT 继续处理无效读取请求 |
| `Unauthorized` | 工具结果 `Unauthorized`（承接安全边界显式投影拒绝 `structured_reason: "SCOPE_PROJECTION_DENIED"`） | 是 | MUST NOT 继续读取或泄露受保护数据；仅在 Layer-09 §15.1 显式裁决 `SCOPE_PROJECTION_DENIED` 时携带该 `structured_reason`，且 MUST NOT 泄露不可访问资源存在性 |
| `NotFound` | 工具结果 `NotFound`（承接安全边界防探测拒绝 `structured_reason: "RESOURCE_NOT_FOUND"`） | 是 | MUST NOT 构造不存在的内容；承接 Layer-09 §15.1 防探测 `RESOURCE_NOT_FOUND` 时 MUST 保持零部分载荷，且 MUST NOT 覆盖为 `Unauthorized` / `SCOPE_PROJECTION_DENIED` |
| `IntegrityFailure` | 工具结果 `IntegrityFailure`（承接非规范投影契约违例 `structured_reason: "NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION"`） | 是 | MUST fail-closed，且 MUST NOT 返回不完整、元数据缺失/冲突或未经验证的内容 |

### 5.3 错误层级不可混淆

MemoryReadPort 返回的 `InvalidRequest` 与 JSON-RPC `-32602 Invalid params` 不是同一错误层级。

JSON-RPC 参数在进入工具处理前不合法时，适用 `-32602`。

合法 JSON-RPC 请求已进入工具执行阶段，而读取端口返回 `InvalidRequest` 时，MUST 返回工具结果 `InvalidRequest`。

同理，MemoryReadPort 返回的 `Unauthorized` MUST NOT 被转换成 JSON-RPC `-32602`。

服务端 MUST 区分：

1. JSON-RPC 请求信封错误；
2. 工具参数验证错误；
3. 传输认证失败；
4. 工具授权失败；
5. MemoryReadPort 执行错误。

这些错误层级 MUST NOT 相互覆盖。

### 5.4 失败时的数据保护

任何非成功读取结果 MUST NOT 包含未经验证的记忆内容。

`Unknown` MUST NOT 被解释为权威不存在。

`Unavailable` MUST NOT 被解释为权威读取成功。

`NotFound` MUST NOT 被补造为成功记录。

`IntegrityFailure` MUST NOT 降级为普通成功结果。

`Unauthorized` MUST NOT 泄露资源是否存在。

服务端 MUST NOT 在读取错误发生后使用未经授权的备用读取路径继续披露数据。

## 6. NON-NORMATIVE EVIDENCE

以下证据用于说明本契约与当前实现的对应关系，不构成新的规范义务。

证据基线：`40afc35eb83761aa0f64dac893198bb064542a49`。

- `crates/bmcp-server/src/lib.rs:296-362`：当前连接处理只读取一个换行定界消息并处理一次响应，尚不满足本文件的单连接多消息会话要求。
- `crates/bmcp-server/src/lib.rs:412-419`：读取身份通过传输认证上下文建立。
- `crates/bmcp-server/src/lib.rs:462-486, 667-755`：在证据基线中，`parse_request` 遇到解析器或请求信封错误时直接返回 `Rejected`，不会构造 JSON-RPC 错误响应。成功解析对象时，它保存原始 `id` token，但不校验 JSON-RPC 允许的 ID 类型；重复的 `id` 成员会覆盖先前值。因此，第 3.4 节 `-32600` 响应 `id: null` 规则属于拟议规范目标，并非当前已实现的响应行为。符合该要求需要重复成员感知的 ID 提取、ID 类型过滤，以及显式的 `-32600` / `-32700` 响应构造。
- `crates/bmcp-server/src/memory_read.rs:179-203`：六类 MemoryReadPort 错误及稳定错误文本。
- `crates/bmcp-server/src/tool_catalog.rs:287-324`：认证身份和读取授权边界。
- `crates/bmcp-server/src/tool_catalog.rs:607-608`、`651-652`：六类读取端口错误映射为工具错误结果。
- `crates/bmcp-server/src/memory_read_tests.rs:142-207`：六类错误均为工具结果的回归测试。
- `crates/bmcp-server/tests/rt_15_transport_identity.rs:67-168`：传输身份不能被 JSON-RPC 参数覆盖，错误认证不会触发读取端口。

这些证据不代表 M05-E、P7、P8 已通过独立协议符合性验证。
