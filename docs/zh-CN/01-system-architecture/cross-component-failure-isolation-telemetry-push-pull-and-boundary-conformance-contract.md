---
document_metadata:
  domain: architecture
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
        - "14-ai-development/work-items/AID-2027-461/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3766（CM19-06）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验（已锁定 Root blob c038f1b8aac703f7bbcc5348b6a8cc2f523b6c29）。"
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
    canonical_scope: "cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract"
    canonical_scope_id: "architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract"
    canonical_scope_keywords:
      - "cm19-06"
      - "failure-isolation"
      - "push-first"
      - "a-dev-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md"
    en: "docs/en/01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md"
---
# 跨组件七轴故障隔离、Push-First/有界 Pull 遥测与 A-DEV-01 边界一致性契约
- 源规范：[规范性原文](../../../01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md) | 源版本：c038f1b8aac703f7bbcc5348b6a8cc2f523b6c29 | 责任人：Owner A（主责，System Architecture/Release Governance）；Owner C/D/E/F/G/H/I（跨域联审） | 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3766`（`CM19-06`）；关联不变量 `I-01`、`I-03`、`I-06`、`I-07`、`I-10`、`I-12`、`I-13`、`I-15`、`I-16`、`I-17`、`I-18`、`I-22`、`I-23`、`I-24`。 | 基线锚点：`01-system-architecture/system-boundaries.md`、`01-system-architecture/system-overview.md`、`01-system-architecture/component-interactions.md`。
## 1. 范围、非重叠边界与基线锚点
本 Stage 1 纯架构契约在基线 `origin/release/2026-12-11` 上收口 Issue `#3766`（`CM19-06`，关联不变量 `I-01`、`I-03`、`I-06`、`I-07`、`I-10`、`I-12`、`I-13`、`I-15`、`I-16`、`I-17`、`I-18`、`I-22`、`I-23`、`I-24`）的规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`）以及 `system-boundaries.md §3.5` 定义的三层架构权威边界：规范性架构语义仅驻留于 `01`–`10` 与 `13` 域，`crates/**` 具有零架构权威（`rust-impl-out-of-scope`）。
- **严格非重叠边界**：本契约不重复 `CM16-05`（`#3494` 主动预激活 / `DF-06`）、`CM16-06`（`#3495` 工作负载语料库与消融）或 `CM18-06`（`#3661` 注意力成本与 SLO 分级），专攻形式化以下三类契约： `system-boundaries.md §6` 与 `SB-03`：Push-First 遥测、有界 Pull/Heartbeat 活性、严格字段白名单与防内省黑名单； `system-boundaries.md §9` 与 `component-interactions.md §4.1–§4.9, §7, §9`：7 轴故障隔离、舱壁边界与非伪造不变量； `system-boundaries.md §10`（`#1–#9`）与 `system-overview.md §12, §14`：声明式边界验收一致性向量 `BA-01..BA-09` 及架构规范层 `A-DEV-01` 责任矩阵。
### 1.1 精确基线缺口锚点
- `01-system-architecture/system-boundaries.md` §6（L180–L187）与 `SB-03`（L232）：`CANDIDATE` 级 Push-First + 有界 Pull 缺乏显式白名单、速率/突发/退避/心跳上限、载荷上限与防内省黑名单。 | `01-system-architecture/system-boundaries.md` §9（L204–L212）：7 轴故障隔离仅以自然语言条目表达，缺乏结构化 Owner 分配、禁止级联规则与 Fail-Closed 错误码。 | `01-system-architecture/system-boundaries.md` §10（L214–L224）：9 条边界验收准则缺乏声明式正/负向一致性测试向量。 | `01-system-architecture/system-overview.md` §12（L191–L199）与 §14（L216）：`A-DEV-01` 仍为 `NOT ESTABLISHED`，缺乏将规范层权威与 `A-OPEN-01` 物理 crate 映射分离的闭环责任矩阵。 | `01-system-architecture/component-interactions.md` §4.1–§4.9（L151–L213）与 §7（L245–L252）：局部交互故障模式与 7 轴外部故障缺乏统一的 Fail-Closed 错误码与显式非伪造约束。
## 2. 防范的生产故障模式
1. **FM-01（无界 Pull 退化为私有 Agent/CoT 内省）**：缺乏严格字段白名单与速率边界会导致高频拉取隐藏推理链、模型 KV 缓存或私有 Agent 堆内存，并使前瞻 `plan`/`intent` 遥测被静默升格为结果事实（违背 `I-03`、`I-06`、`I-13`）。 2. **FM-02（LLM/Compiler 故障阻塞同步 Event 落盘）**：事件接入路径同步等待 LLM 推理或语义抽取会耗尽接入线程池，导致持久化提交的事件被拒收或丢失（违背 `system-boundaries.md §9`、`component-interactions.md §4.1–§4.2`、`I-01`、`I-07`）。 3. **FM-03（Environment Adapter 故障时 Brain 伪造新鲜环境态）**：Environment Adapter 断连后未显式暴露 `ENVIRONMENT_OBSERVATION_STALE`，导致 Brain 或 Runtime 凭过期快照或 `pending_actions` 乐观虚构当前世界态（违背 `I-06`、`I-15`）。 4. **FM-04（Skill Library 故障级联至 Canonical Memory / Retrieval）**：记忆读写路径强同步依赖技能库解析，导致技能库宕机级联拖垮全局 Canonical Memory 或 Retrieval 可用性，或允许记忆引用触发未授权技能执行（违背 `system-boundaries.md §3.4`、`§9`、`I-01`、`I-03`）。
## 3. 字段级规范契约
### 3.1 `BoundedTelemetryPushPullLivenessContract`（`§6` 与 `SB-03` 唯一规范 SSOT，Issue `#4246`）
> **SSOT 仲裁（`#4246`）**：本节（19 字段 `allowed_pull_fields[]`、5 字段 `forbidden_introspection_fields[]` 与 3 用途 `pull_purpose`）为 `SB-03` Adapter/Environment `bounded_pull_and_heartbeat` 通道的唯一规范 SSOT。`CM14-06` §3（`environment-ingress-telemetry-and-attention-cost-contract.md`）严格解耦至独立的内部健康摘要端点（`ac8_health_summary_pull`，严禁复用 `bounded_pull_and_heartbeat` 通道）并执行其独立封闭 7 字段投影；任何试图经 `bounded_pull_and_heartbeat` 通道发送 AC8 字段或用途的请求仍 MUST 以 `ERR_CM19_06_INTROSPECTION_FORBIDDEN` 失败封闭。
#### 3.1.1 通道层级与有界 Pull 目的范围
- 主遥测传输通道必须 (MUST) 为经认证的 Agent Adapter 与 Environment Adapter 向 BMCP Gateway 及 Memory Observer（Owner F 子组件；仅发有界信号，不执行规范写入）推送的 `push_first` 通道。 | 次通道 `bounded_pull_and_heartbeat` 必须 (MUST) 严格限定于以下三类枚举用途： `liveness_probe`：在心跳静默后核验 Adapter 可达性与新鲜度； `sequence_gap_reconciliation`：在检测到 `stream_seq` 缺口后请求有界缺失遥测序列区间； `reconnect_applied_version_sync`：在传输重连后对账 Adapter 最近已确认的 `applied_context_version`。 | 任何缺失 `pull_purpose` 或超出 `{liveness_probe, sequence_gap_reconciliation, reconnect_applied_version_sync}` 范围的拉取请求必须 (MUST) 返回 `ERR_CM19_06_INTROSPECTION_FORBIDDEN` Fail-Closed、写入可审计安全拒绝记录，且不得 (MUST NOT) 执行。
#### 3.1.2 有界速率、退避、心跳与载荷参数（`I-22`）
所有定量速率、突发、退避、心跳与载荷阈值均属硬件/工作负载经验参数，按 `I-22` 显式标记为 `[TO_VALIDATE]`。任何部署均不允许使用无界或隐式无限默认值。
- [参数: `max_pull_rate_per_min`; 作用域: 按 `(adapter_instance_id, stream_id)`; 规范性约束: 正有限整数；超限必须 (MUST) 返回 `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`; 阈值状态: `[TO_VALIDATE]`] | [参数: `max_pull_burst`; 作用域: 按 `(adapter_instance_id, stream_id)`; 规范性约束: 正有限整数令牌桶上限；超限必须 (MUST) 返回 `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`; 阈值状态: `[TO_VALIDATE]`] | [参数: `pull_backoff_base_ms`; 作用域: 按失败或限流 Pull; 规范性约束: 正有限毫秒数；带抖动的指数退避基数; 阈值状态: `[TO_VALIDATE]`] | [参数: `pull_backoff_max_ms`; 作用域: 按失败或限流 Pull; 规范性约束: 正有限毫秒数；必须 (MUST) 满足 `pull_backoff_max_ms >= pull_backoff_base_ms`; 阈值状态: `[TO_VALIDATE]`] | [参数: `heartbeat_interval_ms`; 作用域: 按活跃 Adapter 流; 规范性约束: 正有限毫秒数；标称活性心跳发射周期; 阈值状态: `[TO_VALIDATE]`] | [参数: `heartbeat_timeout_ms`; 作用域: 按活跃 Adapter 流; 规范性约束: 正有限毫秒数；必须 (MUST) 满足 `heartbeat_timeout_ms > heartbeat_interval_ms`; 阈值状态: `[TO_VALIDATE]`] | [参数: `max_pull_payload_bytes`; 作用域: 按单次 Pull 响应信封; 规范性约束: 正有限原始线字节上限，在解析/反序列化之前强制执行；超长载荷必须 (MUST) 返回 `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED` Fail-Closed 拒绝，且不得 (MUST NOT) 截断后接收; 阈值状态: `[TO_VALIDATE]`] | [参数: `max_gap_reconcile_window`; 作用域: 按单次 `sequence_gap_reconciliation` 调用; 规范性约束: 正有限序列跨度上限；超出窗口的缺口触发有界快照对账; 阈值状态: `[TO_VALIDATE]`]
#### 3.1.3 严格字段白名单与防内省黑名单
遥测 Pull 响应必须 (MUST) 强制执行默认拒绝（default-deny）字段校验：仅允许 `allowed_pull_fields[]` 中显式声明的字段；命中 `forbidden_introspection_fields[]` 或未在 `allowed_pull_fields[]` 中列出的任何字段，必须 (MUST) 立即 Fail-Closed 返回 `ERR_CM19_06_INTROSPECTION_FORBIDDEN` 并写入可审计安全拒绝记录。
- **`allowed_pull_fields[]`（封闭白名单）**： `stream_id`、`stream_seq`、`adapter_instance_id`、`environment_id`、`scope_id`; `context_id`、`applied_context_version`、`liveness_state`、`last_event_timestamp_utc`、`heartbeat_nonce`; `gap_range_start_seq`、`gap_range_end_seq`; `task_state_summary`、`prospective_plan_summary`、`prospective_intent_summary`、`pending_action_refs`、`uncertainty_level`、`risk_signals`、`environment_delta_digest` | **`forbidden_introspection_fields[]`（显式 Fail-Closed 黑名单）**： `hidden_chain_of_thought`; `raw_reasoning_tokens`; `private_agent_heap`; `raw_model_kv_cache`; `secret_credentials_or_tokens` | **前瞻字段的认知隔离**：`prospective_plan_summary`、`prospective_intent_summary` 与 `pending_action_refs` 必须 (MUST) 保持前瞻态标记，且在缺乏独立结果证据时不得 (MUST NOT) 升格为已完成结果或规范事实（`ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED`）。
#### 3.1.4 严格单调 `stream_seq` 排序与活性状态机
每条 `(adapter_instance_id, stream_id)` 流必须 (MUST) 维护严格单调递增的无符号 64 位 `stream_seq` 高水位标记（`high_water_seq`）。在 Adapter 重启或重连且无法保证序列连续性时，Adapter 必须 (MUST) 分配新的 `stream_id`，且不得 (MUST NOT) 在既有 `stream_id` 上重置 `stream_seq`：
1. **顺序推进（`packet.stream_seq == high_water_seq + 1`）**：接收遥测、推进 `high_water_seq`、刷新 `last_heartbeat_ts`，并维持活性状态 `HEALTHY`。 2. **过期/重复/乱序包（`packet.stream_seq <= high_water_seq`）**：必须 (MUST) 将数据包标记为 `OUT_OF_ORDER_IGNORED`，且不得 (MUST NOT) 覆盖或回退更新的观测状态或 `applied_context_version`。 3. **序列缺口（`packet.stream_seq > high_water_seq + 1`）**：必须 (MUST) 将流标记为 `GAP_INCOMPLETE`，不得 (MUST NOT) 伪造中间事件或结果，并在 `packet.stream_seq - high_water_seq - 1 <= max_gap_reconcile_window` `[TO_VALIDATE]` 范围内触发有界 `sequence_gap_reconciliation`。若缺口超出 `max_gap_reconcile_window`，流必须 (MUST) 迁移至 `GAP_INCOMPLETE -> SNAPSHOT_RECONCILING`，仅在收到满足 `snapshot_seq > high_water_seq`、携带经核验的 `applied_context_version` 与 `environment_delta_digest` 且完全符合 `allowed_pull_fields[]` 与 `max_pull_payload_bytes` 的有界快照后方可 (MAY) 恢复至 `HEALTHY`；若快照对账失败或超时，流必须 (MUST) Fail-Closed（维持 `GAP_INCOMPLETE` / 超时后迁移至 `HEARTBEAT_STALE` 或 `ENVIRONMENT_OBSERVATION_STALE`），且不得 (MUST NOT) 推进 `high_water_seq` 或伪造缺失事件。 4. **心跳超时（`now - last_heartbeat_ts > heartbeat_timeout_ms`）**： 对 Agent Adapter 流，必须 (MUST) 将活性状态迁移至 `HEARTBEAT_STALE` 并暂停依赖最新状态的假设。; 对 Environment Adapter 流，必须 (MUST) 将活性状态迁移至 `ENVIRONMENT_OBSERVATION_STALE`，不得 (MUST NOT) 凭过期快照或 `pending_action_refs` 虚构新鲜世界态，且对声明 `live_freshness_required=true` 或在新鲜度敏感写/裁决路径上缺省该参数的任何调用方必须 (MUST) 返回 `ERR_CM19_06_ENV_STATE_STALE`（默认 Fail-Closed；暴露过期观测必须显式声明 `live_freshness_required=false`）。
### 3.2 `SevenAxisFailureIsolationMatrixContract`（闭合 `§9` 与 `component-interactions.md §4`）
全部 7 条外部与内部故障域必须 (MUST) 作为独立舱壁隔离，并归属既有 Owner `A–I`（按 `system-boundaries.md §16.3 / A4-2` 无第十 Owner，按 `§16.4 / A4-3` 每个决策点仅有一名最终裁决者）。
- [轴 ID: `AXIS-01-LLM`; 故障域: LLM / 推理运行时故障或超时; 主责 Owner: `E`; 协同 Owner: `A, C, F`; `allowed_degradation`: 异步编译排队为 `AcceptedPending`；无 LLM 重排的词法/结构化检索; `forbidden_cascade`: 不得 (MUST NOT) 阻塞同步 Event Ingress 持久化或丢弃已接受事件; `non_fabrication_invariant`: 不得 (MUST NOT) 合成未经验证的模型抽取或伪造完成回执; `fail_closed_mandatory`: `false`（同步接入不受影响；异步编译重试）; 映射错误码 / 分类（`§7`）: `AcceptedPending` / `RetryableUnavailable`] | [轴 ID: `AXIS-02-COMPILER`; 故障域: Memory Compiler 故障或背压; 主责 Owner: `E`; 协同 Owner: `A, D`; `allowed_degradation`: 持久化事件在 Event Log 中保持 pending/retryable；既有 Canonical Memory 保持可读; `forbidden_cascade`: 不得 (MUST NOT) 擦除、拒收或损坏已持久化事件；不得 (MUST NOT) 绕过生命周期权威; `non_fabrication_invariant`: 不得 (MUST NOT) 从未编译事件发射规范提交或伪造溯源链; `fail_closed_mandatory`: `false`（接入继续；编译延迟重试）; 映射错误码 / 分类（`§7`）: `AcceptedPending` / `RetryableUnavailable`] | [轴 ID: `AXIS-03-INDEX-CACHE`; 故障域: 派生索引 / 缓存故障或滞后; 主责 Owner: `F`; 协同 Owner: `A, D, G`; `allowed_degradation`: 仅在满足 `B3` 滞后预算且不落后于当前围栏时，返回显式 `Partial`/降级召回或安全规范回退; `forbidden_cascade`: 不得 (MUST NOT) 损坏 Canonical Memory 或提供滞后于 `ForgetFence`/`PermissionEpoch` 的候选; `non_fabrication_invariant`: 不得 (MUST NOT) 将过期或未索引结果伪装为完整规范事实; `fail_closed_mandatory`: 条件 `true`（滞后于 `ForgetFence`/`PermissionEpoch` 或违反 `FC-04` 时必须 (MUST) Fail-Closed）; 映射错误码 / 分类（`§7`）: `Partial` / `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`] | [轴 ID: `AXIS-04-AGENT-ADAPTER`; 故障域: Agent Adapter 断连或 ACK 超时; 主责 Owner: `C`; 协同 Owner: `A, G, H`; `allowed_degradation`: Brain 保留目标 Context Version 为待投递态；重连后通过 `reconnect_applied_version_sync` 对账; `forbidden_cascade`: 不得 (MUST NOT) 回退 `applied_context_version` 或变更 Canonical Memory; `non_fabrication_invariant`: 不得 (MUST NOT) 在缺乏显式 Adapter 边界回执时将投递标为 `Applied`; `fail_closed_mandatory`: `false`（上下文投递延迟；严格扣留 `Applied`）; 映射错误码 / 分类（`§7`）: `RetryableUnavailable` / `HEARTBEAT_STALE`] | [轴 ID: `AXIS-05-ENV-ADAPTER`; 故障域: Environment Adapter 断连或心跳超时; 主责 Owner: `C`; 协同 Owner: `A, E, F, H`; `allowed_degradation`: 对容忍过期快照的调用方（`live_freshness_required=false`）暴露 `ENVIRONMENT_OBSERVATION_STALE` 及最后核验时间戳; `forbidden_cascade`: 不得 (MUST NOT) 允许跨环境状态串扰或隐式 Brain-to-Environment 致动; `non_fabrication_invariant`: 不得 (MUST NOT) 凭过期快照或 `pending_action_refs` 虚构新鲜世界态; `fail_closed_mandatory`: 条件 `true`（`live_freshness_required=true` 时必须 (MUST) 返回 `ERR_CM19_06_ENV_STATE_STALE` Fail-Closed）; 映射错误码 / 分类（`§7`）: `ERR_CM19_06_ENV_STATE_STALE` / `ENVIRONMENT_OBSERVATION_STALE`] | [轴 ID: `AXIS-06-SKILL-LIBRARY`; 故障域: Skill Library 故障或查询失败; 主责 Owner: `A`; 协同 Owner: `C, D, F`; `allowed_degradation`: 省略可选技能元数据增强；Canonical Read/Write 与 Retrieval 保持 100% 可用; `forbidden_cascade`: 不得 (MUST NOT) 级联导致 Canonical Memory、Retrieval 或 Event Ingress 不可用; `non_fabrication_invariant`: 不得 (MUST NOT) 自动执行技能或伪造技能执行结果; `fail_closed_mandatory`: `false`（记忆权威完全隔离）; 映射错误码 / 分类（`§7`）: `Partial`（仅省略技能元数据）] | [轴 ID: `AXIS-07-GOVERNANCE`; 故障域: Governance / 鉴权 / Forget 控制面故障; 主责 Owner: `I`; 协同 Owner: `A, D, E, F, G, H`; `allowed_degradation`: `[]`（空集 — 零降级允许）; `forbidden_cascade`: 不得 (MUST NOT) 允许未核验读写、上下文发布或 `ForgetFence` 绕过; `non_fabrication_invariant`: 不得 (MUST NOT) 伪造缓存放行决策或抑制强制审计记录; `fail_closed_mandatory`: `true`（按 `FC-05` 无条件 Fail-Closed）; 映射错误码 / 分类（`§7`）: `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` / `Rejected`]
#### 3.2.1 强制轴不变量与交互对齐
- **`AXIS-07-GOVERNANCE` 无条件 Fail-Closed**：`AXIS-07-GOVERNANCE` 必须 (MUST) 强制 `fail_closed_mandatory: true` 且 `allowed_degradation: []`。任何受保护的读、写、发布或变更在遭遇 Governance 不可用或拒绝时，必须 (MUST) 返回 `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` 并产生可审计拒绝记录，且零受保护内容泄漏。 | **`AXIS-03-INDEX-CACHE` 围栏/纪元优先**：当派生索引或缓存滞后于 Owner D 的 `ForgetFence` 或 Owner I 的 `PermissionEpoch`（或违反 `system-boundaries.md §16.1 B3 / FC-04`）时，受影响检索路径必须 (MUST) Fail-Closed，而非返回过期或可能已被遗忘/撤销的候选。 | **`AXIS-05-ENV-ADAPTER` 新鲜度优先**：当请求声明 `live_freshness_required=true`——或在新鲜度敏感写/裁决路径上省略 `live_freshness_required`（默认 Fail-Closed）——且对应 Environment Adapter 处于 `ENVIRONMENT_OBSERVATION_STALE` 状态时，该请求必须 (MUST) 返回 `ERR_CM19_06_ENV_STATE_STALE` Fail-Closed。 | **多轴复合故障优先级**：当同一请求路径上并发触发两条及以上故障轴时，必须 (MUST) 按最严 Fail-Closed 策略优先裁决，顺序为：(1) `AXIS-07-GOVERNANCE` 无条件 Fail-Closed（`ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`），(2) 条件 Fail-Closed 轴（`AXIS-03-INDEX-CACHE` 围栏/纪元违例或 `AXIS-05-ENV-ADAPTER` 新鲜度违例），(3) 局部降级轴（`AXIS-01`、`AXIS-02`、`AXIS-04`、`AXIS-06`）。同一路径上的局部 `Partial` 或 `AcceptedPending` 降级不得 (MUST NOT) 掩盖或覆盖并发的 Fail-Closed 拒绝。 | **与 `component-interactions.md §4.1–§4.9` 及 `§7` 对齐**：每条轴的故障必须 (MUST) 确定性映射至 §7 结果分类（`Rejected`、`RetryableUnavailable`、`AcceptedPending`、`Partial`、`Conflict`、`Expired`、`Superseded`、`Applied`），并保留持久化幂等键与关联元数据（`§8`）。
### 3.3 `BoundaryAcceptanceAndADEV01ConformanceContract`（闭合 `§10` 9 条准则与规范层 `A-DEV-01`）
#### 3.3.1 声明式边界验收向量（`BA-01..BA-09`）
以下 9 组声明式向量与 `system-boundaries.md §10` 准则 `#1–#9` 形成 1-to-1 映射，每组均定义强制正向一致性用例与强制负向 Fail-Closed 用例。

| 向量 ID | `§10` 准则 | 正向一致性用例 | 负向 Fail-Closed 用例 | 期望错误码 / 结果 | 主责 Owner |
|---|---|---|---|---|---|
| `BA-01` | `#1` 直写 Canonical 拒绝 | 经授权的 Brain 生命周期工作流通过规范权威契约提交 Canonical Memory | 测试 Agent 或外部调用方绕过 Brain 契约尝试直写 Canonical Memory | `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED`（`Rejected`） | `D`（`A, I`） |
| `BA-02` | `#2` 前瞻不升格结果 | 前瞻 `plan`/`intent` 遥测仅存储为前瞻信号；带证据的独立结果事件记录结果 | 遥测载荷在缺乏结果证据时尝试将 `plan`/`intent`/`pending_action_refs` 直接升格为已完成结果 | `ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED`（`Rejected`） | `E`（`C, D`） |
| `BA-03` | `#3` `I-12` 不可信数据不提权 | 含类指令文本的召回记忆严格置于 Adapter 分隔的记忆数据区域内 | 记忆载荷尝试覆写 system/developer 提示指令或提权为命令权威 | `ERR_CM19_06_UNTRUSTED_DATA_ELEVATION`（`Rejected`） | `C`（`G, I`） |
| `BA-04` | `#4` 多环境隔离 | 独立 `environment_id` 命名空间隔离不同世界/存档/租户状态；显式跨作用域授权允许可审计读取 | 请求缺失 `environment_id` 或在无显式跨作用域授权时跨环境读写 | `ERR_CM19_06_ENV_ISOLATION_VIOLATION`（`Rejected`） | `I`（`C, D, G`） |
| `BA-05` | `#5` `Applied` 需显式 ACK | Adapter 返回带精确 `context_id` 与 `target_version` 的认证边界回执；Sync 单调记录 `Applied` | 投递仅完成传输而无 Adapter 边界 ACK，或过期 ACK 尝试回退 `applied_context_version` | 状态保持非 `Applied`（过期 ACK 标 `OUT_OF_ORDER_IGNORED`） | `G`（`C, H`） |
| `BA-06` | `#6` Context 编辑不改 Canonical | MCM 执行 Context `Remove`/编辑生成新 Context Version，而底层 Canonical Memory 版本与内容字节级不变 | Context 编辑请求尝试修改或删除底层 Canonical Memory 记录 | Canonical 保持不变；直写规范记忆返回 `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED` | `G`（`D`） |
| `BA-07` | `#7` Skill 非执行边界 | 引用技能 ID/版本的记忆仅作为描述性元数据呈现；由 Agent 独立决定是否调用 | 记忆引用或 Skill Library 故障尝试触发自动技能执行或阻塞 Canonical Memory 读写 | 零自动技能执行；记忆读写保持可用（技能元数据不可用时返回 `Partial`） | `A`（`C, D, F`） |
| `BA-08` | `#8` Governance Fail-Closed | 经授权的作用域读取成功并写入审计轨迹 | 尝试越权跨作用域读取，或在 Governance 故障期间执行受保护读写 | `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`（`Rejected`，零受保护内容泄漏，可审计拒绝） | `I`（`A, D, F`） |
| `BA-09` | `#9` LLM/Compiler 故障不阻塞 Event 持久化 | LLM 与 Compiler 切断期间同步 Event Ingress 持久化事件与编译意图；恢复后重放编译 | 故障期间同步 Event Ingress 阻塞于 LLM/Compiler 或丢弃已接受事件 | 100% 持久化 `AcceptedPending` 回执；零已接受事件丢失 | `E`（`A, D`） |
#### 3.3.2 架构规范层 `A-DEV-01` 责任矩阵
下表覆盖全部 9 个权威 Owner `A–I`（按 `A4-2` 零第十 Owner），完成 `system-overview.md §14 A-DEV-01` 的**架构规范层**责任矩阵闭环。物理 Rust crate 符号映射、测试路径绑定与 commit-pinned 运行时证据保持严格分离，留由实现阶段的 `A-OPEN-01` 追踪（按 `system-boundaries.md §3.5`，`crates/**` 保持零架构权威）。

| Owner | 权威规范域 | CM19-06 一致性归属 | 规范层证据边界（`A-DEV-01`） | 延后至实现阶段的边界（`A-OPEN-01`） |
|---|---|---|---|---|
| `A` | 系统架构与发布治理 | 全局 7 轴舱壁协调、`AXIS-06-SKILL-LIBRARY`、`BA-07`、`GATE-CM19-06-06` | 经批准的跨组件契约、故障隔离矩阵、双语镜像一致性（`I-23`/`I-24`） | 物理工作区布局与跨 crate 集成测试框架 |
| `B` | 领域模型 | 规范 Event/Memory/Claim 认知与前瞻类型不变量（`I-06`、`I-13`） | 规范性领域 Schema 与认知限定契约 | Domain crate 类型与序列化符号映射 |
| `C` | Agent 集成 | `AXIS-04-AGENT-ADAPTER`、`AXIS-05-ENV-ADAPTER`、`BA-03`、遥测白/黑名单（`FM-01`、`FM-03`） | Push-First/有界 Pull 遥测契约、Adapter 边界与过期态规则 | Agent/Environment Adapter crate 运行时绑定 |
| `D` | Memory Brain 与规范生命周期 | Canonical 写权威（`BA-01`）、`ForgetFence` 权威（`AXIS-03`）、Canonical/Context 隔离（`BA-06`） | 规范权威、生命周期与 `ForgetFence` 契约 | Canonical Store 与生命周期 crate 符号映射 |
| `E` | Memory Compiler 与接入 | `AXIS-01-LLM`、`AXIS-02-COMPILER`、`BA-02`、`BA-09`（`FM-02`） | 异步编译解耦、持久化 Event 接收、前瞻非升格规则 | Event Store 与 Compiler crate 运行时绑定 |
| `F` | Memory Runtime | `AXIS-03-INDEX-CACHE`、`B3` 滞后与 `ForgetFence` 过期 Fail-Closed、`AXIS-06` 检索隔离（`FM-04`） | 检索降级、新鲜度门禁与单向 `IndexWatermark` 契约 | Runtime 检索与索引 crate 符号映射 |
| `G` | Memory Context 与同步 | `BA-05`、`BA-06`、单调 Context Version 与 `Applied` ACK 语义 | MCM 版本控制、Context/Canonical 分离与 Sync 投递契约 | Context 管理器与同步 crate 符号映射 |
| `H` | BMCP 协议 | 协议信封、`pull_purpose` 与错误码线级绑定、Adapter 能力/ACK Schema | BMCP 网关校验、限流与规范错误码契约 | BMCP 协议/服务端 crate 线级 Schema 映射 |
| `I` | 安全、鉴权与治理 | `AXIS-07-GOVERNANCE`、`BA-04`、`BA-08`、`PermissionEpoch`、防内省审计（`I-10`、`I-12`、`I-18`） | 无条件 Governance Fail-Closed、多环境隔离与审计契约 | 鉴权与治理执行 crate 绑定 |
## 4. Fail-Closed 错误码与可证伪验收门禁
### 4.1 规范 Fail-Closed 错误码注册表
每一次 CM19-06 拒绝必须 (MUST) 发射以下 8 个规范 Fail-Closed 错误码之一，并附带关联元数据与可审计拒绝溯源：

| 错误码 | 触发条件 | 故障模式 / 轴 / 向量 |
|---|---|---|
| `ERR_CM19_06_INTROSPECTION_FORBIDDEN` | Pull 请求缺失/使用未列举 `pull_purpose`，或指向 `forbidden_introspection_fields[]` 中任意字段或 `allowed_pull_fields[]` 之外字段 | `FM-01` / `§3.1.1`、`§3.1.3` / `GATE-CM19-06-01` |
| `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED` | Pull 请求超过 `max_pull_rate_per_min`、`max_pull_burst` 或 `max_pull_payload_bytes`（`[TO_VALIDATE]`） | `FM-01` / `§3.1.2` / `GATE-CM19-06-01` |
| `ERR_CM19_06_ENV_STATE_STALE` | 请求声明 `live_freshness_required=true`（或在新鲜度敏感写/裁决路径上缺省该参数）且对应 Environment Adapter 处于 `ENVIRONMENT_OBSERVATION_STALE` | `FM-03` / `AXIS-05-ENV-ADAPTER` / `GATE-CM19-06-03` |
| `ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED` | 未授权调用方或 Context 编辑尝试绕过 Brain 契约直接修改 Canonical Memory | `BA-01`、`BA-06` / `GATE-CM19-06-05` |
| `ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED` | 前瞻 `plan`/`intent`/`pending_action_refs` 在无结果证据情况下尝试升格为已完成结果 | `FM-01` / `BA-02` / `GATE-CM19-06-05` |
| `ERR_CM19_06_UNTRUSTED_DATA_ELEVATION` | 外部文本、遥测或召回记忆尝试从数据提权为 system/developer 指令权威（`I-12`） | `BA-03` / `GATE-CM19-06-05` |
| `ERR_CM19_06_ENV_ISOLATION_VIOLATION` | 缺失 `environment_id` 或在无显式跨作用域授权时发生跨环境/跨世界状态访问 | `BA-04` / `GATE-CM19-06-05` |
| `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` | Governance/鉴权/Forget 控制面拒绝或故障，或 `AXIS-03` 滞后于 `ForgetFence`/`PermissionEpoch` | `AXIS-07-GOVERNANCE`、`AXIS-03`、`BA-08` / `GATE-CM19-06-04` |
### 4.2 六条可证伪验收门禁（`GATE-CM19-06-01..06`）
1. **`GATE-CM19-06-01`（有界 Pull 与防内省 Fail-Closed）**：向 Pull 接口请求任意黑名单/非白名单内省字段、未列举的 `pull_purpose`，或超过 `max_pull_rate_per_min` / `max_pull_burst` / `max_pull_payload_bytes`，必须 (MUST) 100% 触发 Fail-Closed 拒绝（`ERR_CM19_06_INTROSPECTION_FORBIDDEN` 或 `ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`）并写入审计日志。 2. **`GATE-CM19-06-02`（LLM 与 Compiler 故障不阻塞 Event 持久化）**：混沌切断 `AXIS-01-LLM` 与 `AXIS-02-COMPILER` 依赖时，同步 Event Ingress 持久化接受率必须 (MUST) 100% 保持不受阻塞（`AcceptedPending`），零已接受事件丢失，且恢复后可完整重放编译。 3. **`GATE-CM19-06-03`（环境过期态非伪造）**：混沌切断 `AXIS-05-ENV-ADAPTER` 超过 `heartbeat_timeout_ms` `[TO_VALIDATE]` 时，Brain 必须 (MUST) 100% 暴露 `ENVIRONMENT_OBSERVATION_STALE` 且零虚构新鲜世界态；任何声明 `live_freshness_required=true` 的请求必须 (MUST) 100% 返回 `ERR_CM19_06_ENV_STATE_STALE`。 4. **`GATE-CM19-06-04`（Skill Library 隔离、Governance 无条件 Fail-Closed 与多轴优先级）**：混沌切断 `AXIS-06-SKILL-LIBRARY` 时，Canonical Read/Write 与 Retrieval 必须 (MUST) 100% 保持可用且零自动技能执行；混沌切断 `AXIS-07-GOVERNANCE` 时——无论单独发生或与任一降级轴（`AXIS-01`/`02`/`04`/`06`）并发——所有受保护读、写、发布与变更必须 (MUST) 100% 返回 `ERR_CM19_06_GOVERNANCE_FAIL_CLOSED` Fail-Closed。 5. **`GATE-CM19-06-05`（边界验收向量与 `A-DEV-01` Owner 对齐）**：`BA-01..BA-09` 全部 9 组边界验收正/负向向量必须 (MUST) 100% 通过，并与权威 Owner `A–I` 责任矩阵（`A-DEV-01`）零偏差、零第十 Owner。 6. **`GATE-CM19-06-06`（三语一致性与 `I-22` 校准卫生）**：Stage 1 根规范及其 `docs/en/` 与 `docs/zh-CN/` 镜像必须 (MUST) 满足 `I-23`/`I-24`（1:1:1 标题与 RFC 2119 规范动词一致且锁定源版本），所有定量速率/突发/退避/心跳/载荷阈值必须 (MUST) 按 `I-22` 保持 `[TO_VALIDATE]` 标记。
## 5. 外部权威参考
- [Michael Nygard, Release It! 2nd Ed.](https://pragprog.com/titles/mnee2/release-it-second-edition/) | [Circuit Breaker — Martin Fowler](https://martinfowler.com/bliki/CircuitBreaker.html) | [AWS Builders' Library: Avoiding fallback in distributed systems](https://builder.aws.com/content/3EuS9Sakq7L3VLQIF3qzfMfke1Y/avoiding-fallback-in-distributed-systems) | [AWS Builders' Library: Static stability using Availability Zones](https://builder.aws.com/content/3K9SiqiJ369TGkkGzqPM95BuYWI/static-stability-using-availability-zones) | [Google SRE Ch. 22: Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/) | [OpenTelemetry Collector Architecture](https://opentelemetry.io/docs/collector/architecture/)
