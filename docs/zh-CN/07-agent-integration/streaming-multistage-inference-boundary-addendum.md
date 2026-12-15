---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: "Architecture Governance"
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
        - "Issue #3365 (PG2-02)；源修订 9b176606699e75103e0bbadecbfbafc7f5080858；候选零碰撞增补，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "基于 release/2026-12-10 编写的纯架构候选增补；Owner C/H/I 批准与 crate 实现核验尚待完成。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "streaming-multistage-inference-boundary-addendum"
    canonical_scope_id: "agent-integration/streaming-multistage-inference-boundary-addendum"
    canonical_scope_keywords:
      - "adapter-capability-tiers"
      - "capability-negotiation"
      - "c-dec-004"
      - "c-dec-006"
      - "streaming-inference-boundary"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "07-agent-integration/streaming-multistage-inference-boundary-addendum.md"
---
# Adapter Tier 1/2/3 能力协商、C-DEC-004/006 遥测与多阶段流式推理边界增补契约（PG2-02）

> **Source revision:** `9b176606699e75103e0bbadecbfbafc7f5080858`  
> **关联 Issue：** `#3365`（`PG2-02`）  
> **不变量锚点：** `I-01`、`I-07`、`I-16`、`I-18`（严格保持已冻结的 24 条架构不变量 `I-01`–`I-24`，不引入任何新不变量）  
> **关联决策：** `C-DEC-004`（Provider Capability Registry）、`C-DEC-006`（W3C Trace Context 与 Session I 鉴权/审计正交隔离）

## 1. 范围、零碰撞边界与在途 PR 顺序依赖

本独立纯架构增补规范为 Issue `#3365`（`PG2-02`）定义字段级协议与治理契约，不触碰任何在途 PR 锁定文件或运行时 crate。本文档**不声称** Rust/Cargo 实现完成、CI 脚本改动或 Owner 已批准。

为确保与 `release/2026-12-10` 上所有在途 PR 保持 100% 零文件碰撞，既有文档的交叉引用与状态回填严格遵循以下顺序门禁：

- `07-agent-integration/adapter-capability-tiers.md` 与 `07-agent-integration/telemetry-model.md`（及双语镜像）：必须（MUST）后置于在途 PR `#3060` 合入后执行。
- `07-agent-integration/inference-boundary-model.md` 与 `07-agent-integration/applied-evidence-contract.md`（及双语镜像）：必须（MUST）后置于在途 PR `#3242` 与 PR `#3362` 合入后执行。
- `13-engineering-decisions/decision-register.md`（`C-DEC-004` 与 `C-DEC-006` 状态更新）：必须（MUST）后置于在途 PR `#3240` 合入后执行。

## 2. 双向能力协商与防静默降级契约

### 2.1 双协议协商模式（兼容 MCP `2025-11-25` 与 `2026-07-28`）

鉴于 MCP `2026-07-28`（`SEP-2575` / `SEP-2322`）已移除有状态 `initialize` 握手，改为无状态 `server/discover`、每请求 `_meta` 能力快照与多轮往返请求（`MRTR`，`resultType: "input_required"`），能力协商必须（MUST）通过 `negotiation_mode` 显式兼容两种模式：

| 协商模式 | 协议依据 | 协商载体 | 重新协商触发条件 |
|---|---|---|---|
| `STATEFUL_LIFECYCLE_2025_11_25` | MCP `2025-11-25` Lifecycle | 会话 `initialize` / `initialized` 握手 | 会话重连、Provider 上限变更或 Adapter 配置轮换 |
| `STATELESS_DISCOVER_META_2026_07_28` | MCP `2026-07-28`（`SEP-2575` / `SEP-2322`） | `server/discover` 清单 + 每请求 `_meta` 能力快照 | 每次请求边界、MRTR 续传或服务端清单摘要变化 |

### 2.2 协商结果必选字段与防静默降级铁律

每次完成的能力协商结果必须（MUST）携带以下封闭必选字段：

1. `capability_epoch`（`uint64`）：在有状态模式下按会话严格单调递增，在无状态模式下按 `(tenant_id, agent_session_id)` 逻辑链严格单调递增。任何 Tier 变化必须（MUST）使 `capability_epoch` 至少加 `1`。
2. `effective_tier`（枚举 `TIER_1 | TIER_2 | TIER_3`，与 `07-agent-integration/adapter-capability-tiers.md` §§2–5 / `#4246` 对齐）：必须（MUST）满足确定性最低能力交集方程：
   `effective_tier = least_capable(provider_ceiling, verified_adapter_profile, runtime_negotiated)`（在数字序号 `TIER_1 = 1 < TIER_2 = 2 < TIER_3 = 3` 下等价于 `max_tier_number(...)`）
   其中能力完备度满足 **`TIER_1 > TIER_2 > TIER_3`**（`TIER_1` 为最高能力的全量实证/完整推理边界层，`TIER_2` 为结构化受控/中间件层，`TIER_3` 为最低能力的事件与主动召回基线层）。安全降级 MUST 严格朝向 `TIER_3`，严禁反向提权至 `TIER_1`。
3. `downgrade_reason_code`（封闭枚举；当 `effective_tier` 能力低于 `requested_tier` 或 `previous_effective_tier`，即 `tier_num(effective_tier) > tier_num(requested_tier)` 或 `tier_num(effective_tier) > tier_num(previous_effective_tier)` 时必须非空）：必须（MUST）取自 `{PROVIDER_CEILING_EXCEEDED, ADAPTER_PROFILE_UNVERIFIED, RUNTIME_CAPABILITY_MISSING, STATELESS_META_MISMATCH, POLICY_FLOOR_ENFORCED, RELAY_VERIFICATION_FAILED}`。
4. `negotiation_mode`（枚举 `STATEFUL_LIFECYCLE_2025_11_25 | STATELESS_DISCOVER_META_2026_07_28`）。

**防静默降级铁律：** 严禁静默降级。任何 Adapter 或 Runtime 严禁（MUST NOT）在未同步递增 `capability_epoch`、未填写非空 `downgrade_reason_code` 且未发出结构化降级审计事件的情况下输出更低的 `effective_tier`。

### 2.3 三层 Provider Capability Registry（`C-DEC-004`）

`C-DEC-004` 通过严格分层的三层裁决管道落地，下层严禁（MUST NOT）突破上层能力天花板：

1. **第一层 — `Static Provider Ceiling`**：由治理侧登记的模型/Provider 家族不可变能力上限（例如流式工具调用、MRTR `input_required` 或确定性结构化输出支持度）。
2. **第二层 — `Verified Adapter Profile`**：具体 Adapter 二进制/版本经密码学或符合性测试核验的能力画像；严禁（MUST NOT）超过第一层。
3. **第三层 — `Session/Request Negotiated Snapshot`**：绑定至 `capability_epoch` 的运行时交集快照，承载于会话状态（`STATEFUL_LIFECYCLE_2025_11_25`）或请求 `_meta`（`STATELESS_DISCOVER_META_2026_07_28`）；能力完备度严禁（MUST NOT）超过 `least_capable(第一层, 第二层)`（在 `TIER_1 > TIER_2 > TIER_3` 方向下）。

### 2.4 Tier 1 / Tier 2 / Tier 3 最小可证伪符合性矩阵

| 能力维度 | Tier 1（原生全量实证层 — 最高能力） | Tier 2（结构化受控层 — 中等能力） | Tier 3（外部代理/基线降级层 — 最低能力） |
|---|---|---|---|
| 能力协商 | Tier 2 + 跨 MRTR 阶段的每请求 `_meta` 摘要绑定 | Tier 3 + 三层 `C-DEC-004` 注册表核验 | 显式 `capability_epoch` + `negotiation_mode` + 防静默降级 |
| 遥测信封 | Tier 2 + 严格 `C-DEC-006` 鉴权/审计隔离实证 | Tier 3 + 版本化扩展命名空间 + W3C `trace_context` | 封闭核心信封（`additionalProperties: false`） |
| 任务状态流 | Tier 2 + 恢复快照 `as_of_state_seq` Fail-Closed 重放 | Tier 3 + 严格单调 `state_seq` | 不透明 `task_id` / `parent_task_id` |
| 环境实证 | `direct_verified` 或带签名溯源的 `relayed_verified` | `relayed_verified`（验签失败 Fail-Closed 降级为 `agent_report`） | 仅不可信 `agent_report` |
| 推理边界 | 逐推理边界 `AppliedAttestation` + `mrtr_result_type` 闭环 | 多阶段 `turn_id` + `stage_index` 关联链 | 单阶段边界收据 |

## 3. 封闭核心遥测信封与 `C-DEC-006` 鉴权/审计正交红线

### 3.1 封闭核心信封结构

逻辑遥测信封必须（MUST）采用**封闭顶层 Schema**（`additionalProperties: false`）。任何未声明的顶层键注入必须（MUST）在 Schema 校验阶段 Fail-Closed 拒绝。核心必选字段为 `envelope_version`、`event_id`、`emitted_at_utc`、`tenant_id`、`agent_session_id`、`agent_turn_id`、`capability_epoch`、`effective_tier`、`trace_context`（可选 W3C 对象）、`payload` 与 `extensions`（可选映射）。

### 3.2 扩展命名空间语法

所有非核心遥测属性必须（MUST）置于 `extensions` 内，其键名必须（MUST）严格符合语法：
`<namespace>/<family>@<major>.<minor>`（正则：`^[a-z][a-z0-9-]{1,31}/[a-z][a-z0-9._-]{1,63}@(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$`）。

扩展键严禁（MUST NOT）使用 MCP 保留前缀 `io.modelcontextprotocol/` 或无命名空间的顶层键。遇到未知主版本时，若标记为关键扩展必须（MUST）Fail-Closed，否则隔离处理且不得修改核心语义。

### 3.3 `C-DEC-006` 鉴权与审计正交红线（`I-07`）

W3C `trace_context`（`traceparent` 与 `tracestate`，对齐 W3C Trace Context Level 1/2 与 OpenTelemetry GenAI Agent Spans）仅限作为可观测性关联元数据。依据 `I-07` 与 `C-DEC-006`：

- `traceparent` 与 `tracestate` 严禁（MUST NOT）作为身份鉴权凭据、授权决策输入、租户选择器或审计主体标识。
- Session I 的鉴权、授权与不可变审计归因必须（MUST）完全源自经核验的主体凭据与权威绑定会话令牌；即使 `trace_context` 缺失、被伪造或被剥离，鉴权与审计结果必须（MUST）保持完全不变。

## 4. 任务状态权威流与环境适配器信任降级

### 4.1 严格单调任务状态序列

每条权威任务状态转移事件必须（MUST）携带严格单调递增的 `state_seq`（`uint64`，同一任务内每次权威转移递增 `1`）。每份恢复快照必须（MUST）声明 `as_of_state_seq`，以便消费端确定性丢弃过期事件（`event.state_seq <= snapshot.as_of_state_seq`）并检测缺口（`event.state_seq > last_applied_seq + 1` 必须（MUST）Fail-Closed）。

`task_id` 与 `parent_task_id` 必须（MUST）保持为**不透明标识符**；下游组件严禁（MUST NOT）从标识符字符串结构中解析层级、租户身份或授权范围。

### 4.2 环境适配器信任分层与 Fail-Closed 降级

环境观测记录必须（MUST）显式声明溯源等级：

- `direct_verified`：由经核验的宿主/沙箱环境适配器直接产出，具备完整的密码学或本地信任绑定。
- `relayed_verified`：经由中继节点转发，且携带锚定至已注册适配器密钥的完整、验签通过的中继签名链。
- `agent_report`：由 Agent 自报或未经认证通道传回的不可信声明。

**Fail-Closed 降级铁律：** 当任何 `relayed_verified` 载荷的中继签名缺失、过期、不可信或验签失败时，入口边界必须（MUST）立即将其降级为 `agent_report`，产出 `downgrade_reason_code = RELAY_VERIFICATION_FAILED`，且严禁（MUST NOT）允许该载荷满足任何环境实证谓词。

## 5. 多阶段与流式推理边界契约（对齐 MRTR）

为在不破坏 `PG2-01` 应用层 `AgentSessionId` / `AgentTurnId` 契约的前提下收口多阶段工具调用、流式推理及 MCP `2026-07-28` MRTR 中间态：

1. **逐推理边界 `AppliedAttestation`**：每个独立推理边界（初始请求、每次工具调用续推、每次 MRTR `input_required` 恢复及最终合成）必须（MUST）独立出具绑定至其精确输入上下文摘要与 `capability_epoch` 的 `AppliedAttestation`。
2. **Turn 关联链字段**：每份边界实证必须（MUST）携带：
   - `turn_id`（绑定至 `PG2-01` `AgentTurnId`，类型与所有权不变）；
   - `stage_index`（`uint32`，同一 `turn_id` 内从 `0` 开始严格单调递增）；
   - `stage_kind`（枚举 `initial_inference | tool_call_continuation | mrtr_input_required_resume | final_synthesis`）；
   - `parent_inference_request_id`（`string | null`；当且仅当 `stage_index == 0` 时为 `null`，对所有 `stage_index > 0` 必须等于直接前序阶段的 `inference_request_id`）；
   - `mrtr_result_type`（枚举 `complete | input_required`）。
3. **Fail-Closed 链完整性**：`stage_index` 乱序、`parent_inference_request_id` 断链，或在 `mrtr_result_type == input_required` 时声称终态完成，均必须（MUST）Fail-Closed 拒绝（`I-16`、`I-18`）。

## 6. 可证伪验收清单与外部一手标准

- [ ] 同时规范覆盖 `STATEFUL_LIFECYCLE_2025_11_25` 与 `STATELESS_DISCOVER_META_2026_07_28`（含 `server/discover`、`_meta` 与 MRTR `input_required`），并显式禁止静默降级（`capability_epoch` + `downgrade_reason_code`）。
- [ ] 三层 `C-DEC-004` 注册表（`Static Provider Ceiling` → `Verified Adapter Profile` → `Session/Request Negotiated Snapshot`）与 Tier 1/2/3 符合性矩阵逐条可核验。
- [ ] 封闭核心遥测信封（`additionalProperties: false`）、`<namespace>/<family>@<major>.<minor>` 扩展语法（禁用 `io.modelcontextprotocol/`）及 `C-DEC-006` W3C `trace_context` 与 Session I 鉴权/审计正交红线（`I-07`）逐条可核验。
- [ ] `state_seq` / `as_of_state_seq`、不透明 `task_id` / `parent_task_id`、`direct_verified` / `relayed_verified` → `agent_report` Fail-Closed 降级与逐推理边界 `AppliedAttestation` Turn 关联链逐条可核验。
- [ ] 零触碰在途 PR 锁定文件（已显式标注 `#3060`、`#3242`、`#3362`、`#3240` 前置顺序门禁）。

**外部一手标准依据：** W3C Trace Context Level 1 & Level 2（`https://www.w3.org/TR/trace-context/`、`https://www.w3.org/TR/trace-context-2/`）、OpenTelemetry GenAI Agent Spans Semantic Conventions（`https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md`）、MCP Specification `2025-11-25` Lifecycle（`https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle`）、MCP Specification `2026-07-28` Changelog（`SEP-2575` / `SEP-2322`，`https://modelcontextprotocol.io/specification/2026-07-28/changelog`）与 Architecture（`https://modelcontextprotocol.io/specification/2026-07-28/architecture`），以及 A2A Protocol Specification（`https://a2a-protocol.org/latest/specification/`）。
