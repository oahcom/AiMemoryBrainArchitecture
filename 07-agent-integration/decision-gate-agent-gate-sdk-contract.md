---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #4880 (WI-DG-06), Parent Umbrella #4871; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch specification aligned with ADR-TEC-011 DecisionBackend SSOT and 07-agent-integration/agent-integration-overview.md; runtime implementation, real schema-drift verification, and circuit-breaker benchmarks remain Unverified."
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: "Domain 5 external Agent-side optional SDK (aimba-agent-gate-sdk): Tool/Skill/MCP 2-stage funnel with anti-shadowing and raw-byte TOFU pinning, Mode A SingleChoice SOP/sub-agent routing, and 3-way tool error triage (#4880)."
    canonical_scope_id: "agent-integration/decision-gate-agent-gate-sdk-contract"
    canonical_scope_keywords:
      - "agent-integration"
      - "decision-gate"
      - "aimba-agent-gate-sdk"
      - "mcp-funnel"
      - "tofu-pinning"
      - "sec13-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 域 5 规范：外部 Agent 侧可选 SDK（`aimba-agent-gate-sdk`）契约（WI-DG-06 / #4880）

> **文档状态**：草案（`Draft` / `Unverified` / `Non-Canonical` / `Informative`）。本规范面向 Issue `#4880`（`WI-DG-06`，Wave 3，Owner C 主责，Owner I 会签，父伞 `#4871`），严格遵循 `I-01`–`I-24`、`SEC13-06`、`07-agent-integration/agent-integration-overview.md` 及 `13-engineering-decisions/adr/ADR-TEC-011.md`（`DecisionBackend` SSOT）。本文不声称已完成运行时实现或规范性批准；所有未实测阈值、Top-K、延迟与退避参数均已标注 `[TO_VALIDATE]`。
> **双语对应文档**：[decision-gate-agent-gate-sdk-contract.en.md](./decision-gate-agent-gate-sdk-contract.en.md)（同目录 Shape-3 1:1 语义对等配对；遵循 `GOV-DOC-002 DM-12`，`document_metadata.bilingual_counterpart` 保持 `null` 直至设立 `docs/{en,zh-CN}/` 镜像）。

## 1. 目标、严格架构隔离与正交状态解耦

### 1.1 位置边界与零内核依赖

交付独立、可选的外部 Agent 侧门控 SDK crate `aimba-agent-gate-sdk`：

- **严格置于 `StatelessProtocolAdapter` 外侧**：本 SDK 运行于外部 Agent 执行域内，严格位于 Brain 核心七大六边形端口（`ADR-TEC-009`）之 `StatelessProtocolAdapter` 的**外侧**。本规范**不**新增第 8 个六边形端口，且**不**修改或侵入 `MemoryCompiler/ModelProvider`（`I-03`）。
- **Brain 内核零依赖（CI 硬门禁）**：所有 Brain 内核 crate 的依赖图中对 `aimba-agent-gate-sdk` 必须严格为 **0 依赖**。CI 必须同时校验各内核 crate 的 `Cargo.toml` 与 `cargo tree` 输出，任何直接、可选或传递性引入均阻断合入。
- **Brain 规则不可覆盖（`I-01`/`I-02`/`I-03`）**：`aimba-agent-gate-sdk` 仅作为 Agent 侧前置门控与可靠性辅助层，严禁覆盖、弱化或绕过 Brain 核心规则，包括但不限于 `I-01`（单一规范记忆主权）、`I-02`（确定性治理/授权与 `ForgetFence` 强制执行）及 `I-03`（模型无关性与 `ModelProvider` 隔离）。依据 `07-agent-integration/agent-integration-overview.md`，Memory 始终为不可信数据（`I-12`），绝不因 SDK 评分结果而获得指令权威或工具授权。
- **配置 Fail-Closed 校验**：全部运行时参数必须由环境变量注入。任一必填项缺失、解析为 `NaN`/`Inf`、类型非法、枚举未知、越界或跨参数约束违例（如 `STAGE2_TOP_K > STAGE1_TOP_K` 或 `MAX_BACKOFF_MS < BASE_BACKOFF_MS`），启动或热加载阶段必须立即 fail-closed 返回 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`（映射 `ADR-TEC-009` `INVARIANT_FATAL`），严禁静默回退至未授权默认值。

### 1.2 与 `ADR-TEC-011` SSOT 对齐及三轴正交解耦

- **复用统一 `DecisionBackend` 契约**：SDK 内部门控打分与路由直接复用 `ADR-TEC-011` 定义的 `DecisionBackend` 二元实现（`AIMBA_DG_BACKEND_KIND` 严格限定为 `local_onnx | http_systemone`），遵循其安全预留内存契约（`AIMBA_DG_SECURITY_GATE_RESERVED_MB`，`SR18-05`）、单候选独立温度校准及 `0.0%` 选项顺序翻转确定性排序，**禁止**为本 SDK 另建重复后端 trait 或冲突环境变量别名。
- **三轴严格正交解耦（`DegradeLevel` / `SafetyPathMode` / `TaintLevel`）**：
  1. **`DegradeLevel`（容量与可用性降级轴）**：仅控制非安全路径的性能或容量卸载（例如 Stage 2 精筛超时退化、Mode A 路由回落主 LLM、熔断器开启）。`DegradeLevel` 升级**严禁**放宽安全门禁或降低污点等级。
  2. **`SafetyPathMode`（安全路径强制模式轴）**：对 `write`/`delete`/`egress` 等高危工具与防投毒校验强制锁定 `SecurityFailClosed`；无论 `DegradeLevel` 处于何种级别，安全路径遇超时、预算耗尽、权威不可达或 `__insufficient__` 一律 Fail-Closed 拒绝执行。
  3. **`TaintLevel`（`SEC13-06` 污点等级轴，`T0..T4`）**：独立表征输入与错误载体的数据可信度。自由文本 `stderr` 强制标定为 **`T4` 不可信输入**，严禁因任何重试、包装或降级路径而洗白污点等级。

## 2. 模块 1：Tool / Skill / MCP 两阶段漏斗（先校验、后排序）

所有候选工具、技能与 MCP 工具在进入排序漏斗前，必须按固定顺序通过不可跳过的前置安全校验；任何候选未通过校验即刻隔离，严禁进入 Stage 1 或 Stage 2。

### 2.1 排序前强制前置校验（不可跳过）

1. **命名空间隔离（防 Cross-Server Shadowing）**：
   - 每个已注册工具必须绑定唯一规范键 `server_namespace::tool_name`。
   - 若不同 MCP Server 或插件源注册了冲突的规范键、或试图在未显式授权命名空间下以裸 `tool_name` 覆盖已有已绑定工具，SDK 必须立即返回 `AUTHZ_DENIED / SHADOWING_VIOLATION` 并隔离全部冲突条目，禁止其进入漏斗或暴露给规划器。
2. **原始字节 `tool_schema_digest` TOFU Pinning（防 Rug-Pull）**：
   - 摘要计算必须直接针对**原始、未裁剪、未归一化**的工具 schema 字节流执行 `SHA-256`，**必须完整保留所有零宽字符（如 `U+200B`、`U+200C`、`U+200D`、`U+FEFF`）与全部空白字符**（严禁先做 trim、NFKC 归一化或 JSON 键重排再算摘要）。
   - **首次信任钉扎（TOFU）**：工具首次通过命名空间校验注册时，将其 `(server_namespace::tool_name, tool_schema_digest)` 持久化写入 `AIMBA_DG06_TOFU_STORE_PATH`。
   - **每次加载/调用前复核**：后续每次加载工具清单或实际调用工具前，必须重新计算原始字节 `SHA-256` 并与已钉扎摘要逐字节比对。**哪怕仅出现 1 字节或 1 个零宽字符漂移**，必须立即返回 `AUTHZ_DENIED / ERR_MCP_TOOL_RUG_PULL_DRIFT` 并将该工具隔离（Fail-Closed，禁止自动覆盖重钉）。

### 2.2 两阶段漏斗与高危工具 `SecurityFailClosed` 强校验

1. **Stage 1（向量粗召回）**：仅对已通过 2.1 前置校验的合法候选集执行向量粗召回，截取 Top-`K`（`AIMBA_DG06_FUNNEL_STAGE1_TOP_K`，合法域 `usize ∈ [5, 200]`，推荐基线 `32 [TO_VALIDATE]`）。
2. **Stage 2（微秒精筛）**：在 `AIMBA_DG06_STAGE2_BUDGET_US`（合法域 `u64 ∈ [50, 50000]`，推荐基线 `500 [TO_VALIDATE]`）硬预算约束下，调用 `DecisionBackend` 对 Stage 1 候选逐项独立打分并确定性排序，输出 Top-3~5（`AIMBA_DG06_FUNNEL_STAGE2_TOP_K`，合法域 `usize ∈ [1, 10]`，推荐基线 `5 [TO_VALIDATE]`，且启动断言强制 `STAGE2_TOP_K <= STAGE1_TOP_K`）。
3. **高危工具强制 `SecurityFailClosed` 门禁**：
   - 任何归类为写（`write`）、删（`delete`）、外发（`egress`）或其他具备外部副作用的高危工具，即便已通过 Stage 1 与 Stage 2 漏斗，**仍必须**在 `SafetyPathMode = SecurityFailClosed` 下通过强校验（含当前 `PermissionEpoch`、最新 `I-20` `ForgetFence`、独立安全预留内存 `AIMBA_DG_SECURITY_GATE_RESERVED_MB` 及显式策略放行）。
   - 若高危校验缺失、超时、后端不可用或返回 `__insufficient__`，必须 100% 触发 `SecurityFailClosed` 阻断调用，严禁降级放行。

## 3. 模块 2：固定 SOP / 话术 / 子代理路由（`Mode A SingleChoice`）

- **单选路由模式**：面向预校验的封闭固定 SOP、确定性脚本与子代理候选集，采用 `Mode A SingleChoice` 通过 `DecisionBackend` 逐候选独立校准打分，确保 `0.0%` 选项顺序翻转。
- **确定性回落主 LLM 规划**：触发以下任意条件时，路由器必须**确定性回落至主 LLM 规划**，严禁猜测路由或静默执行未达标分支：
  1. 最高分候选置信度低于阈值：`confidence < AIMBA_DG06_ROUTE_MIN_CONFIDENCE`（合法域 `f64 ∈ (0.0, 1.0]`，推荐基线 `0.75 [TO_VALIDATE]`）；
  2. 出现最高分平票（包含量化步长内并列）；
  3. 触发单调超时、`ExecutionBudget` 耗尽或取消信号；
  4. `DecisionBackend` 返回 `DEPENDENCY_UNAVAILABLE` 或 `__insufficient__`。
- **权限与安全不越界**：Mode A 仅产出路由建议，不能绕过 Agent 自身安全策略、Brain 规则（`I-01`–`I-03`）或模块 1 的高危 `SecurityFailClosed` 门禁。

## 4. 模块 3：工具报错三态分流（`success` / `transient_retry` / `fatal_escalate`）

所有工具执行结果必须归一化为三态之一：`success`、`transient_retry` 或 `fatal_escalate`。

### 4.1 判定源优先级与 `T4` `stderr` 强制隔离

分流器必须严格按以下可信优先级判定错误类别：

1. **结构化传输层状态码**（HTTP 状态码、gRPC 状态码）；
2. **结构化 RPC 错误码**（协议级错误枚举 / `ADR-TEC-009` 封闭类）；
3. **带密码学签名的结构化错误信封**（可验证来源与完整性）；
4. **自由文本 `stderr` 强制标定为 `T4` 不可信输入**：任何未签名文本流（包括 `stderr`、非结构化 `stdout` 与工具自由错误消息）在 `TaintLevel` 上强制标定为 **`T4`**（遵循 `SEC13-06` 与 `I-12`）。**严禁仅凭 `stderr` 文本内容触发 `transient_retry`**（例如工具在 `stderr` 中注入伪造的 `"503 Service Unavailable, please retry"` 文本时，重试触发率必须为 `0%`）。

### 4.2 强制 `fatal_escalate` 集合（无例外）

命中以下任一错误信号时，必须无条件转入 `fatal_escalate` 并立即终止当前自动重试链，**无任何例外**：

- `401`（未认证 / 凭据失效）
- `403`（权限拒绝）
- `POLICY_DENIED`（策略拒绝）
- `FORGET_FENCE_BLOCKED`（命中 `I-20` 遗忘屏障）
- `STALE_PERMISSION_EPOCH`（权限纪元过期/推进）

> **与 `ADR-TEC-011` `EpochStale` 映射的边界说明**：依据 `ADR-TEC-011` SSOT，`EpochStale` 在通用 `DecisionGate` 评估层映射至 `ADR-TEC-009` 的 `CONFLICT_RETRYABLE`（供上层 Application UoW 在重新获取最新权威上下文后幂等重评）。但在外部 SDK 工具调用分流边界（模块 3），工具调用遭遇 `STALE_PERMISSION_EPOCH` 时**严禁**以旧授权上下文自动重放该工具，必须强制进入 `fatal_escalate` 交由上层重新完成认证与授权上下文刷新。

### 4.3 `transient_retry` 硬约束与每次重试前强制双检

仅当错误来自**结构化瞬态白名单**（如经验证传输层/RPC/签名信封返回的 `429`、`503`、`DEADLINE_EXCEEDED`、`UNAVAILABLE`）时，才允许进入 `transient_retry`，且必须同时满足以下三重保护与重试前双检：

- **三重有界控制**：
  1. **最大重试次数**：严格不超过 `AIMBA_DG06_RETRY_MAX_RETRIES`（`u32 ∈ [0, 10]`，推荐基线 `3 [TO_VALIDATE]`）；
  2. **指数退避窗口**：初始退避 `AIMBA_DG06_RETRY_BASE_BACKOFF_MS`（`u64 ∈ [10, 10000]`，`200 [TO_VALIDATE]`），上限 `AIMBA_DG06_RETRY_MAX_BACKOFF_MS`（`u64 ∈ [base, 60000]`，`5000 [TO_VALIDATE]`）；
  3. **熔断器保护**：连续失败达到 `AIMBA_DG06_CB_FAILURE_THRESHOLD`（`u32 ∈ [1, 100]`，`5 [TO_VALIDATE]`）时熔断器立即跳开（Open），在 `AIMBA_DG06_CB_OPEN_COOLDOWN_MS`（`u64 ∈ [1000, 300000]`，`30000 [TO_VALIDATE]`）冷却窗口内快速失败并拒绝继续重试。
- **每次重试前强制双检（缺一即阻断）**：
  1. **幂等键校验（`idempotency_key`）**：校验该工具调用是否显式携带归属方作用域的 `idempotency_key`（对齐 `07-agent-integration/agent-integration-overview.md` §18.1 的规范载荷摘要绑定语义）；**非幂等高危写（`write`）/删（`delete`）/外发（`egress`）操作严禁自动重试**，缺失 `idempotency_key` 时立即阻断重试并转 `fatal_escalate`。
  2. **`PermissionEpoch` 重新校验**：每次发起重试前必须重新校验当前 `PermissionEpoch`（及最新 `ForgetFence`）；一旦检测到纪元推进、失效或权威不可达，立即中止重试并转 `fatal_escalate / STALE_PERMISSION_EPOCH`（或 Fail-Closed）。

## 5. `ADR-TEC-009` 五类封闭错误完整映射表

所有 SDK 内部错误、前置校验拦截与工具分流异常必须归一化至 `ADR-TEC-009` 定义的 5 类封闭枚举，严禁新增第 6 类顶层错误枚举或将权威拒绝折叠为可重试瞬态错误：

| `ADR-TEC-009` 封闭顶层类 | 本域子原因码 / 触发条件 | 模块 3 分流态 | 语义与强制处置 |
| :--- | :--- | :--- | :--- |
| `AUTHZ_DENIED` | `SHADOWING_VIOLATION`、`ERR_MCP_TOOL_RUG_PULL_DRIFT`、`401`、`403`、`POLICY_DENIED`、`FORGET_FENCE_BLOCKED`、高危 `SecurityFailClosed` 拒放 | `fatal_escalate` | 跨服同名冲突隔离、1 字节/零宽字符 schema 漂移隔离、认证/授权/遗忘屏障阻断；立即 fail-closed，不可自动重试 |
| `VALIDATION_INVALID` | 工具 schema 畸形、缺失 `idempotency_key` 触发写/删/外发重试、企图仅凭 `T4` `stderr` 触发重试、Mode A 候选集非法 | `fatal_escalate` | 输入或契约前置违例；立即拒绝或拦截重试，不可重试 |
| `CONFLICT_RETRYABLE` | `EpochStale`（`ADR-TEC-011` 评估层 SSOT，在工具重试边界映射为 `STALE_PERMISSION_EPOCH` 强制 `fatal_escalate`）、`LeasePreempted`、`CalibrationVersionDrift` | `fatal_escalate`（工具侧） / 上层重评（门控侧） | `DecisionGate` 评估层允许上层 UoW 刷新权威后幂等重评；SDK 工具执行侧遇 `STALE_PERMISSION_EPOCH` 必须终止自动重试并转 `fatal_escalate` |
| `DEPENDENCY_UNAVAILABLE` | 结构化瞬态白名单（`429`、`503`、`DEADLINE_EXCEEDED`、`UNAVAILABLE`）、Stage 2 预算耗尽、`BusyFallback`、熔断器 Open、`ReserveMemoryExhausted` | `transient_retry`（受控）或回落 / Fail-Closed | 仅结构化白名单且通过重试前双检与熔断检查时进入 `transient_retry`；Mode A 超时确定性回落主 LLM；高危 `SafetyPathMode` 一律 `SecurityFailClosed` |
| `INVARIANT_FATAL` | `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`、TOFU 持久化存储损坏/不可写、Brain 内核依赖违例、试图覆盖 `I-01`/`I-02`/`I-03` | `fatal_escalate` | 启动/热加载即阻断或立即熔断并记安全审计日志，严禁静默降级 |

## 6. 环境变量完整清单

### 6.1 本域专属配置（缺失 / `NaN` / `Inf` / 越界 → `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`）

所有 `AIMBA_DG06_*` 变量均受严格边界校验，严禁在代码中硬编码阈值或绕过环境变量注入：

| 环境变量 | 类型与合法域 | 推荐基线 `[TO_VALIDATE]` | 说明与跨字段不变式 |
| :--- | :--- | :--- | :--- |
| `AIMBA_DG06_SDK_ENABLED` | `bool`（`true` \| `false`） | `true` | 外部可选 SDK 总开关；设为 `false` 时不启用 SDK 门控，Brain `StatelessProtocolAdapter` 维持完备确定性防线 |
| `AIMBA_DG06_FUNNEL_STAGE1_TOP_K` | `usize` ∈ `[5, 200]` | `32 [TO_VALIDATE]` | 模块 1 Stage 1 向量粗召回候选上限 |
| `AIMBA_DG06_FUNNEL_STAGE2_TOP_K` | `usize` ∈ `[1, 10]` | `5 [TO_VALIDATE]` | 模块 1 Stage 2 微秒精筛候选上限；启动断言强制 `STAGE2_TOP_K <= STAGE1_TOP_K` |
| `AIMBA_DG06_STAGE2_BUDGET_US` | `u64` ∈ `[50, 50000]` | `500 [TO_VALIDATE]` | 模块 1 Stage 2 精筛硬时间预算（微秒） |
| `AIMBA_DG06_ROUTE_MIN_CONFIDENCE` | `f64` ∈ `(0.0, 1.0]`（禁 `NaN`/`Inf`） | `0.75 [TO_VALIDATE]` | 模块 2 `Mode A SingleChoice` 路由最低置信度；低于此值确定性回落主 LLM |
| `AIMBA_DG06_RETRY_MAX_RETRIES` | `u32` ∈ `[0, 10]` | `3 [TO_VALIDATE]` | 模块 3 `transient_retry` 最大自动重试次数 |
| `AIMBA_DG06_RETRY_BASE_BACKOFF_MS` | `u64` ∈ `[10, 10000]` | `200 [TO_VALIDATE]` | 模块 3 指数退避初始窗口（毫秒） |
| `AIMBA_DG06_RETRY_MAX_BACKOFF_MS` | `u64` ∈ `[base, 60000]` | `5000 [TO_VALIDATE]` | 模块 3 指数退避上限窗口（毫秒）；启动断言强制 `MAX_BACKOFF_MS >= BASE_BACKOFF_MS` |
| `AIMBA_DG06_CB_FAILURE_THRESHOLD` | `u32` ∈ `[1, 100]` | `5 [TO_VALIDATE]` | 模块 3 熔断器连续失败跳开阈值 |
| `AIMBA_DG06_CB_OPEN_COOLDOWN_MS` | `u64` ∈ `[1000, 300000]` | `30000 [TO_VALIDATE]` | 模块 3 熔断器 Open 状态冷却窗口（毫秒） |
| `AIMBA_DG06_TOFU_STORE_PATH` | 非空有效路径字符串 | 必填（`SDK_ENABLED=true` 时） | 模块 1 原始字节 `tool_schema_digest` TOFU Pinning 持久化存储路径；缺失或不可读写触发 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` |

### 6.2 继承的上游 `ADR-TEC-011` SSOT 环境变量（只读引用，严禁冲突别名）

`aimba-agent-gate-sdk` 直接复用以下由 `ADR-TEC-011` 定义的 SSOT 变量，**严禁**定义与之冲突的 `AIMBA_DG06_*` 别名：

| 上游 SSOT 变量（`ADR-TEC-011`） | 合法取值 / 基线 | 在本 SDK 中的约束作用 |
| :--- | :--- | :--- |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` \| `http_systemone`（默认 `local_onnx`） | 指定模块 1 Stage 2 与模块 2 `Mode A` 使用的统一 `DecisionBackend` 实现 |
| `AIMBA_DG_SECURITY_GATE_RESERVED_MB` | `16 / 32 / 64 MB [TO_VALIDATE]`（默认 `32 [TO_VALIDATE]`） | 保障高危 `SecurityFailClosed` 路径拥有独立 `SR18-05` 预留内存配额，不受常规漏斗背压挤占 |
| `AIMBA_DG_HTTP_ALLOW_EXTERNAL_EGRESS` | `false`（默认）\| `true` | 控制 `http_systemone` 是否允许访问非 loopback/内网地址；未显式放行一律 Fail-Closed |
| `AIMBA_DECISION_CACHE_MODE` | `disabled`（v1 硬锁） | v1 强制禁用决策缓存；安全校验路径永久禁止缓存 |

## 7. 验收门禁（对齐 `ADR-TEC-011`，无门禁编号冲突）

### 7.1 本域专属验收门禁：`GATE-DG-08`（禁止纯 Mock，须真实 Schema 漂移与熔断实测）

| 门禁编号 | 验证维度 | 强制通过判据 | 当前状态 |
| :--- | :--- | :--- | :--- |
| `GATE-DG-08` | **1. 架构隔离** | CI 检查 `Cargo.toml` 与 `cargo tree` 确认全部 Brain 内核 crate 对 `aimba-agent-gate-sdk` 依赖数为 `0`；未新增第 8 六边形端口，未覆盖或绕过 `I-01`/`I-02`/`I-03`。 | `Unverified` |
| `GATE-DG-08` | **2. 防 Shadowing 与防 Rug-Pull** | 跨服同名注册 100% 返回 `AUTHZ_DENIED / SHADOWING_VIOLATION` 并隔离；真实原始 schema 字节插入 1 个零宽字符或产生 1 字节漂移时 100% 返回 `AUTHZ_DENIED / ERR_MCP_TOOL_RUG_PULL_DRIFT` 并隔离（禁止纯 Mock 替代真实字节摘要复核）。 | `Unverified` |
| `GATE-DG-08` | **3. 高危强校验与路由回落** | `write`/`delete`/`egress` 高危工具缺失强校验、超时或返回 `__insufficient__` 时 100% 触发 `SecurityFailClosed`；模块 2 `Mode A` 在低置信度、平票或超时下 100% 确定性回落主 LLM 规划。 | `Unverified` |
| `GATE-DG-08` | **4. 三态分流、重试双检、熔断与配置校验** | 向 `stderr`（标定 `T4`）注入伪造 `"503 retry"` 文本时自动重试触发率为 `0%`；`401`/`403`/`POLICY_DENIED`/`FORGET_FENCE_BLOCKED`/`STALE_PERMISSION_EPOCH` 100% 转 `fatal_escalate`；缺失 `idempotency_key` 或重试前 `PermissionEpoch` 变更 100% 阻断重试；连续瞬态失败实测触发熔断器跳开并在冷却期内快速失败；任意配置缺失/`NaN`/`Inf`/越界 100% 返回 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`。 | `Unverified` |

### 7.2 与 `GATE-DG-01..10` 门禁体系的对齐与非冲突声明

- **上游前置依赖（引用 `ADR-TEC-011`，本文件不重定义）**：`GATE-DG-01`（契约与供应链门禁）、`GATE-DG-02`（`ADR-TEC-009` 五类封闭错误、跨作用域隔离与 `0.0%` 顺序翻转确定性门禁）及 `GATE-DG-09`（背压、`SR18-05` 安全预留内存与 v1 缓存硬锁门禁）。
- **同级域隔离**：`GATE-DG-03`/`05`/`10`（域 2）、`GATE-DG-06`/`10`（域 3）与 `GATE-DG-07`/`09`（域 4）分属既有上游域契约；本契约仅主责 **`GATE-DG-08`**，与 `GATE-DG-01..10` 零编号与定义冲突。

## 8. 残余盲区声明（Residual Blind Spots）

1. **首次信任窗口（TOFU 初始投毒）**：若恶意 MCP Server 在首次注册前即已提供带毒 schema，TOFU 无法仅靠首次钉扎识别初始恶意性，须由 `server_namespace::tool_name` 命名空间隔离、高危工具 `SecurityFailClosed` 门禁以及 Brain 内核二次鉴权共同兜底。
2. **后端行为漂移但 Schema 不变**：当远端工具在不修改 schema 字节的前提下发生静默语义或行为漂移时，无法触发 `ERR_MCP_TOOL_RUG_PULL_DRIFT`，须依赖 `T4` `stderr` 隔离、结构化签名错误信封校验、每次重试前 `PermissionEpoch` 重检以及熔断器快速止损。
3. **外部 Agent 绕过可选 SDK 直连工具**：由于 `aimba-agent-gate-sdk` 为可选外部组件，若调用方跳过本 SDK 直接对接工具或协议网关，Brain 侧 `StatelessProtocolAdapter` 与内核治理层仍独立保持完备确定性防线（`I-01`–`I-03` 及 `I-20`）。
4. **未实测运行参数标定**：本文全部标注 `[TO_VALIDATE]` 的 Top-K、微秒预算、置信度阈值、退避窗口、熔断阈值及 `SR18-05` 预留内存配额均为初始基线，须在真实工作负载与对抗测试集上完成实测后方可由 `Draft` / `Unverified` 晋级。
