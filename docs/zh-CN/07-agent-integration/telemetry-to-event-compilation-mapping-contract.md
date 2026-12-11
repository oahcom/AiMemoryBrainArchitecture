---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-1068/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md 的简体中文镜像（blob 59d4a0ae46d87d025a1b332bcade7bb6f7e81499）；待 Owner 审批。"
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
    canonical_status: Candidate
    canonical_scope: "C 遥测信号到 B Event 分类与 E 编译候选的确定性语义映射（Issue #1185）"
    canonical_scope_id: "agent-integration/telemetry-to-event-compilation-mapping-contract"
    canonical_scope_keywords:
      - telemetry-mapping
      - event-classification
      - compilation-contract
      - epistemic-boundary
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
    en: "docs/en/07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
    zh-CN: null
---

# C 遥测到 B Event 与 E 编译语义映射契约

> **Source**: `07-agent-integration/telemetry-to-event-compilation-mapping-contract.md`
> **Source revision**: `59d4a0ae46d87d025a1b332bcade7bb6f7e81499`

- **关联 Issue**：#1185（Stage 1 纯架构跨域语义收口；不授权 Stage 2 实现或 Schema DDL）
- **归属 Owner**：C（遥测信封）、B（Event/Claim 认知权威）、E（确定性编译与 `Inferred` 语义）、H（线协议 Schema）、I（信任与授权）

## 1. 权威边界与核心不变量

1. `07-agent-integration/telemetry-model.md` §5（§5.1–§5.10）中的每一类 C 遥测信号 MUST 确定性地映射到唯一一种 B Event 分类或显式非持久化处置；任何未映射或未知信号类型 MUST 被丢弃并计数，且 MUST NOT 被猜测。
2. **认知权威**：Owner B 拥有 `Claim` 认知分类权（`Reported`、`Observed`、`Inferred`、`Verified`）；Owner C 仅上报遥测且 MUST NOT 对 Claim 分类。`Reported` 来源于 Agent、用户或外部上报；`Observed` 要求环境或工具观测；`Inferred` 专属 Owner E 编译；`Verified` 要求满足 `04-memory-compiler/extraction-and-normalization.md` §6.2（`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`）的独立机械核验。
3. 前瞻性信号（`Intent`、`Plan Summary`、`Pending Action`）MUST 保持未完成语义，且 MUST NOT 仅因摄取就产出完成态记忆。
4. E 编译 MUST 通过规范 B §2.3（`02-domain-model/phase-1-domain-model-freeze.md` §2.3）Event 字段（`event_id`、`event_kind`、`source_type`、`source_id`、`payload_ref`、`event_time`、不可变 Brain `recorded_at`、`scope_refs`、`classification`、`schema_version`、`retention_class` 及条件性 `idempotency_key`）保留不可变原始遥测载荷与溯源血缘，且 MUST NOT 在 B/D 契约之外铸造规范 `Claim` 或 `Fact` 标识。
5. 任何缺少经 Owner I 认证的 `producer_id`、有效 `scope` 或必需 Schema 版本的信号 MUST 故障关闭，且 MUST NOT 被静默降级或摄取。

## 2. 规范 B §2.3 Event 信封与来源分类映射

`telemetry-model.md` §4 与 §5.6 的 `source_kind` 取值 1:1 规范化到 B §2.3 `source_type`：`agent` 与 `agent_report` → `agent_telemetry`；`environment` → `environment_evidence`；`user` → `user_input`；`tool` → `tool_evidence`；`external` → `external_evidence`。

| B §2.3 Event 字段 | 基于 C 遥测信封（§4）的确定性构造 |
|---|---|
| `event_id` | 基于 `(producer_id, telemetry_id)` 的命名空间确定性绑定 |
| `event_kind` | 规范 `signal_type` 判别符（§5.1–§5.10） |
| `source_type` | 规范化 `source_kind`（`agent`/`agent_report` → `agent_telemetry`、`environment` → `environment_evidence`、`user` → `user_input`、`tool` → `tool_evidence`、`external` → `external_evidence`） |
| `source_id` | 经 Owner I 认证的 `producer_id`（附带 `agent_id` / `agent_instance_id` 溯源元数据） |
| `payload_ref` | 指向所保留类型化 `payload` 的不可变内容寻址引用 |
| `event_time` | 生产者上报的 `occurred_at`（或 Observation/Environment Delta 的 `observed_at`）；未知时保留 `null` |
| `recorded_at` | 不可变 Brain 接收时间戳（唯一权威；忽略生产者提供值） |
| `scope_refs` | 经 Owner I 校验授权的 `scope` 归属命名空间 |
| `classification` | 按 §3 确定的 Phase 1 Event 分类 |
| `schema_version` | 信封中经校验的规范 `schema_version` |
| `retention_class` | 由 Owner D/I 治理的策略分配保留级别 |
| `idempotency_key` | 可重试写入提供的信封 `idempotency_key`，否则采用 §3 确定性元组 |

## 3. 确定性信号到 Event 映射表（§5.1–§5.10）

| C 遥测信号（§5） | B Event 分类 / 处置 | 规范 `source_type` | `event_time` / `recorded_at` | 确定性幂等元组 | 最高候选 Claim 状态 |
|---|---|---|---|---|---|
| `Task State`（§5.1） | `reported` | `agent_telemetry` | `changed_at` 或 `occurred_at` / `recorded_at` | `(scope, producer_id, task_id, idempotency_key \| telemetry_id)` | `Reported` |
| `Intent`（§5.2） | `planned` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, intent_id, status, idempotency_key \| telemetry_id)` | `Reported`（前瞻性） |
| `Plan Summary`（§5.3） | `planned` | `agent_telemetry` | `updated_at` 或 `occurred_at` / `recorded_at` | `(scope, producer_id, plan_id, plan_revision)` | `Reported`（前瞻性） |
| `Active Entities`（§5.4） | 非持久化工作集提示（临时态） | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, telemetry_id)` | 无（不产生持久 Claim） |
| `Pending Action`（§5.5，`planned`/`ready`/`submitted`/`in_progress`/`awaiting_result`） | `attempted` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, action_id, status, idempotency_key \| telemetry_id)` | `Reported`（前瞻性） |
| `Pending Action`（§5.5，`cancelled`/`unknown`） | `administrative` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, action_id, status, idempotency_key \| telemetry_id)` | `Reported`（非完成态） |
| `Observation`（§5.6，`agent_report`/`user`/`external`） | `reported` | `agent_telemetry` / `user_input` / `external_evidence` | `observed_at` / `recorded_at` | `(scope, producer_id, observation_id)` | `Reported` |
| `Observation`（§5.6，`environment`/`tool`） | `observed` | `environment_evidence` / `tool_evidence` | `observed_at` / `recorded_at` | `(scope, producer_id, observation_id)` | `Observed` |
| `Outcome`（§5.7，`agent_report` 或未经核验） | `reported` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, outcome_id)` | `Reported` |
| `Outcome`（§5.7，`environment`/`tool` 经核验） | `outcome` | `environment_evidence` / `tool_evidence` | `occurred_at` 或 `observed_at` / `recorded_at` | `(scope, producer_id, outcome_id)` | `Observed`（仅当 §4.3 全部通过时可升为 `Verified`） |
| `Uncertainty`（§5.8） | `reported`（认知注解） | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, telemetry_id)` | `Reported`（修饰符；`Inferred` 由 E 产出） |
| `Risk Signal`（§5.9，`agent`/`agent_report`） | `administrative` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope, producer_id, risk_id, mitigation_state)` | `Reported` |
| `Risk Signal`（§5.9，`environment`/`tool`） | `administrative` | `environment_evidence` / `tool_evidence` | `occurred_at` / `recorded_at` | `(scope, producer_id, risk_id, mitigation_state)` | `Observed` |
| `Environment Delta`（§5.10，具备有效 `base_state_ref`） | `observed` | `environment_evidence` | `observed_at` / `recorded_at` | `(scope, environment_id, base_state_ref, new_state_ref \| observation_id)` | `Observed` |

## 4. 生命周期、机械核验与冲突规则

1. **Task State 与快照**：E MUST 将 `Task State` 状态变迁按追加只读流摄取，并基于 `(scope, producer_id, task_id, idempotency_key | telemetry_id)` 去重且保留显式前驱链接（`parent_event_id` 与单调 Brain 接收序）；周期性快照 SHOULD 支持确定性重放而不覆写既有变迁历史。
2. **计划修订与撤回**：修订 `Plan Summary` 或将 `Pending Action` 标记为 `cancelled`/`unknown` MUST 产出新的追加只读 `planned` 或 `administrative` Event，且 MUST NOT 隐含已执行。
3. **机械核验（`extraction-and-normalization.md` §6.2）**：将前瞻性信号或 `Outcome` 提升为 `outcome` / `actual_outcome`（或 `Verified`）MUST 同时满足 `GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE` 的全部六项故障关闭谓词：（1）`evidence_span` 通过 `CanonicalSourceSpan` 摘要与边界校验且未过期或被遗忘；（2）`scope_refs` 与 `environment_scope_ref` 与候选命题精确匹配；（3）`matched_action_id` 与 `matched_target_ref` 与候选谓词及目标标识确定性匹配；（4）`execution_actor_ref` 是经 Owner I 授权或委托的该动作类及计划主体执行者；（5）`completion_status == succeeded`；（6）同时通过经签名/权威校验的 `causal_plan_binding_id` 对可信执行关联账本的精确 `proposition_ref`（或根 `EventRef`）解析，以及可信信封 `executed_at_utc >= plan_anchor_time_utc` 校验；同一 Agent 会话的自证 MUST NOT 满足核验要求，任何失败 MUST 以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` 故障关闭。
4. **冲突与 Environment Delta 守卫**：相互冲突的 `Observation` 或 `Outcome` 信号 MUST 作为独立不可变 Event 保留并附加显式冲突标记；缺失 `environment_id` 或 `base_state_ref` 的 `Environment Delta` MUST 故障关闭且 MUST NOT 臆造增量；E MAY 产出 `Inferred` 冲突注解供下游 B/D 裁决。

## 5. 确定性故障关闭负向断言

- **NEG-01（仅计划）**：摄取 `Intent` 或 `Plan Summary` MUST NOT 产生 `outcome` Event 或 `Verified` Claim。
- **NEG-02（仅尝试）**：摄取 `Pending Action` MUST NOT 隐含执行或产生完成态记忆。
- **NEG-03（Agent 自报结果）**：`source_type=agent_telemetry` 的 `Outcome` MUST 映射为 `reported`，绝不映射为 `observed` 或 `Verified`。
- **NEG-04（冲突 / 未核验）**：冲突的 `Observation` 载荷或缺失 §6.2 六谓词核验 MUST NOT 覆写既有 Event，且 MUST 以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` 拒绝提升。
- **NEG-05（重复状态变迁）**：重放相同的 `(scope, producer_id, task_id, idempotency_key | telemetry_id)` 元组 MUST 保持幂等且 MUST NOT 铸造重复 Event。
- **NEG-06（未知信号 / 缺失权威）**：未映射信号类型 MUST 被丢弃并计数，缺失经 Owner I 校验的 `producer_id` 或 `scope` 的信封 MUST 故障关闭。
