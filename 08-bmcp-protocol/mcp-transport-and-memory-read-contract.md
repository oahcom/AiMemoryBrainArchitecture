---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "user-authorized operator (delegated by account owner)"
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
        - "Issue #1873"
        - "Issue #874"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Proposed normative text. No Owner approval or independent conformance verdict is asserted."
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
    normative_status: Informative
---

# BMCP MCP 传输、JSON-RPC 错误及 MemoryReadPort 认证读取契约

## 1. 范围与效力

本文件定义 BMCP 对标准 MCP 会话、JSON-RPC 2.0 错误处理以及 MemoryReadPort 认证读取的协议义务。

以下领域仍处于 OPEN 状态，且明确属于本文件的 OUT OF SCOPE：多 Agent 共享、Provider capability profile、跨 Agent provenance 与 delegation、portable export/import，以及迁移兼容矩阵。本文件不定义、不裁决，也不声称已收敛上述任何领域；这些领域的需求与处置仍有待单独规范和审查。

本文件不定义 Rust 实现，不指定具体函数、线程模型、锁策略、数据库实现或网络库。

本文件中的 MUST、MUST NOT、SHALL 和 SHALL NOT 表示拟议规范义务。

本文件当前为 Draft、Non-Canonical、Unverified，不代表 Owner 已批准这些义务。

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
- 一个换行定界帧只对应一条 JSON-RPC 消息。
- 同一输入流 MUST 允许连续承载多条消息。
- 接收方 MUST 逐帧解析，不得将整个连接内容当作一个 JSON 文档。
- JSON 字符串中的换行必须使用 JSON 转义表示，不得形成未转义的物理换行。
- 空帧 MUST 作为独立的解析失败处理，不得直接当作正常 EOF 丢弃。

对于 Streamable HTTP 传输：

- 每个 HTTP `POST` 请求体 MUST 恰好包含一条适用于所协商 MCP 协议版本的 JSON-RPC 消息；JSON-RPC batch（批量数组）MUST NOT 作为 Streamable HTTP `POST` 的合法消息集合。对于 MCP `2025-11-25`，该单条消息 MAY 为 request、notification 或 response。对于 MCP `2026-07-28` 及后续版本，客户端发出的 `POST` 请求体 MUST 恰好包含一条 request 或 notification，MUST NOT 包含 response 或 JSON-RPC batch。HTTP 响应边界 MUST 独立遵守。
- 对于使用旧版会话机制的有状态 Streamable HTTP 会话，MUST 使用 `Mcp-Session-Id` 将连续的 HTTP 请求关联到同一逻辑会话。
- `Mcp-Session-Id` 标识的逻辑会话 MUST NOT 等同于或依赖于一条持续开放的物理 TCP 连接。不同 HTTP 请求 MAY 使用不同底层连接，同时引用同一逻辑会话。
- 无状态 Streamable HTTP 交互 MUST 按各自请求/响应边界处理，不得凭空增加持久连接要求。

每种传输绑定 MUST 定义自身的消息边界、顺序和适用的会话生命周期。接收方 MUST NOT 将 stdio 换行帧定界套用于 HTTP 消息，也 MUST NOT 强加跨传输共用的单一物理持久连接前提。

### 2.3 初始化通知与版本范围

对于 MCP 协议版本 `2025-11-25` 及以前的版本，在 `initialize` 交互成功后，`notifications/initialized` 是用于表示初始化完成的 JSON-RPC notification。

服务端 MUST NOT 对其返回 JSON-RPC response。

服务端 MUST NOT 对其返回 JSON-RPC error response。

服务端 MUST NOT 将该通知解释为普通请求，也不得为其合成 `id: null` 响应。

上述无响应要求适用于所有 JSON-RPC notification，而不只适用于 `notifications/initialized`。

成功接收该通知后，服务端 MUST 继续保持逻辑会话可用，以便接收后续 `tools/list` 和 `tools/call` 消息。

MCP 协议版本 `2026-07-28` 及后续版本不要求 `initialize` / `notifications/initialized` 握手。实现这些版本的服务端 MUST NOT 仅因客户端未发送任一握手消息，就拒绝其他有效的自包含请求。如果收到 `notifications/initialized` 通知，该消息仍受 JSON-RPC notification 语义约束，MUST NOT 对其返回响应。

## 3. JSON-RPC 解析与错误分类

### 3.1 基本判定顺序

JSON-RPC 错误分类 MUST 按以下顺序执行：

1. 消息帧识别及 JSON 文本解析。
2. JSON-RPC 请求信封结构验证。
3. 方法名称识别。
4. 方法参数验证。
5. 方法执行及服务端运行错误处理。

后一阶段 MUST NOT 覆盖前一阶段已经确定的错误类别。

### 3.2 错误码分工

| 错误码 | 名称 | 触发条件 | 响应要求 |
|---|---|---|---|
| `-32700` | Parse error | JSON 文本无法解析，包含空消息帧 | `id` MUST 为 `null`；JSON 解析失败，无法从输入中提取请求 ID |
| `-32600` | Invalid Request | JSON 合法，但消息不符合 JSON-RPC 2.0 Request Object 信封结构 | 按 JSON-RPC 2.0 第 5 节回显可可靠识别的有效请求 `id`；否则响应 `id` MUST 为 `null` |
| `-32601` | Method not found | 请求信封合法，但方法不存在 | 返回 Method not found |
| `-32602` | Invalid params | 方法存在，但请求参数不符合方法契约 | 返回 Invalid params |
| `-32000` | Server error | 请求已通过协议及参数验证，但服务端执行失败 | 返回服务端错误 |

对于产生 JSON-RPC error response 的请求，响应对象的 `id` MUST 遵循 JSON-RPC 2.0 第 5 节：仅当能够从原请求顶层对象中可靠识别有效 `id` 成员时，才 MUST 原样回显该值（String、Number 或 Null），不得转换其类型或值；若无法可靠识别有效请求 `id`，响应 `id` MUST 为 JSON `null`。不得从嵌套字段、非对象值或含糊/重复的 `id` 成员推断请求 ID。此响应 `id` 规则独立于错误码分类，不得改变错误码分类结果。Notification MUST 遵守无响应语义，不得为其生成响应。

### 3.3 Parse error 的强制语义

当一条消息无法解析为合法 JSON 文本时，服务端 MUST 返回 JSON-RPC 2.0 错误响应：

- `code` MUST 为 `-32700`。
- `message` MUST 为 `Parse error`。
- `id` MUST 始终为 `null`，因为 JSON 解析失败的输入无法确定请求 ID。

无论不可解析输入的片段中是否看似包含 ID，`-32700` 响应的 `id` MUST 为 `null`。

服务端 MUST NOT 仅关闭连接、静默丢弃消息或以无响应 EOF 代替该错误响应。

空消息帧 MUST 适用同一解析失败语义。

### 3.4 合法 JSON 与协议结构错误的区分

JSON 解析成功与 JSON-RPC 请求有效是两个独立判定。

凡 JSON 合法但消息不符合 JSON-RPC 2.0 Request Object 信封结构的情形 MUST 统一分类为 `-32600`，不得分类为 `-32700`、`-32601`、`-32602` 或 `-32000`。这包括但不限于：顶层值不是对象、缺失或错误的 `jsonrpc: "2.0"`、`method` 缺失或类型不是 String，以及 `params` 存在但不是 Object 或 Array。此分类完全独立于 `id` 是否存在、有效或可被可靠提取；即使能可靠提取有效 `id`，也 MUST 保持 `-32600`。响应对象的 `id` MUST 遵循第 3.2 节的唯一权威定义。

错误码分类 MUST 仅依据第 3.1 节规定的判定阶段及 Request Object 信封结构决定；`id` 的存在、有效性或可提取性 MUST NOT 改变错误码分类。对任何产生 error response 的请求，`id` 回显或置为 `null` 均严格遵循第 3.2 节所述 JSON-RPC 2.0 第 5 节规则。

`-32700` Parse error 响应的 `id` MUST 为 `null`，具体要求见第 3.3 节。

合法 JSON-RPC 信封中出现未知方法 MUST 分类为 `-32601`。

合法方法对应的参数结构或类型不符合方法契约 MUST 分类为 `-32602`。

服务端执行阶段发生的错误 MUST NOT 被伪装成 JSON 解析错误或方法参数错误。

### 3.5 错误码不可互换性

上述五类错误码 MUST 保持各自独立的协议语义。

服务端 MUST NOT：

- 将合法 JSON 的结构错误标记为 `-32700`。
- 将未知方法标记为 `-32602`。
- 将参数错误标记为 `-32601`。
- 将 JSON 解析错误标记为 `-32600`。
- 将服务端执行失败伪装成 `-32602`。
- 使用 `-32000` 代替可以明确识别的解析、信封、方法或参数错误。

对于 notification，不论方法是否存在，服务端 MUST 遵守 notification 无响应语义，不得生成 JSON-RPC response。

## 4. MemoryReadPort 认证读取边界

### 4.1 身份来源

MemoryReadPort 调用者身份 MUST 来自可信传输层认证上下文。

可信身份至少包括：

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

未认证不得被转换为匿名读取，也不得伪装成 `NotFound`。

### 4.3 已认证但未授权调用者

已认证调用者若不满足读取所需的 principal class、scope 或 capability，MUST 被拒绝。

此类拒绝 MUST 返回非成功工具结果：

- `isError: true`
- 错误类型：`Unauthorized`

该拒绝 MUST 发生在受保护数据读取之前。

协议不得向未获授权的调用者泄露受保护内容、资源存在性或内部存储诊断。

## 5. MemoryReadPort 六类错误的协议可见映射

### 5.1 统一规则

MemoryReadPort 的以下六种错误属于工具执行层错误：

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

六种错误均 MUST 终止当前读取操作，不得在错误发生后继续读取受保护数据。

### 5.2 错误映射表

| 错误 | 协议可见结果 | 必须终止当前读取 | 附加约束 |
|---|---|---|---|
| `Unknown` | 工具结果 `Unknown` | 是 | 不得推断为 `NotFound` 或成功 |
| `Unavailable` | 工具结果 `Unavailable` | 是 | 不得伪装成成功或权威性缺失 |
| `InvalidRequest` | 工具结果 `InvalidRequest` | 是 | 不得继续处理无效读取请求 |
| `Unauthorized` | 工具结果 `Unauthorized` | 是 | 不得继续读取或泄露受保护数据 |
| `NotFound` | 工具结果 `NotFound` | 是 | 不得构造不存在的内容 |
| `IntegrityFailure` | 工具结果 `IntegrityFailure` | 是 | MUST fail-closed，不得返回不完整或未经验证的内容 |

### 5.3 错误层级不可混淆

MemoryReadPort 返回的 `InvalidRequest` 与 JSON-RPC `-32602 Invalid params` 不是同一错误层级。

JSON-RPC 参数在进入工具处理前不合法时，适用 `-32602`。

合法 JSON-RPC 请求已进入工具执行阶段，而读取端口返回 `InvalidRequest` 时，MUST 返回工具结果 `InvalidRequest`。

同理，MemoryReadPort 返回的 `Unauthorized` 不得被转换成 JSON-RPC `-32602`。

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
