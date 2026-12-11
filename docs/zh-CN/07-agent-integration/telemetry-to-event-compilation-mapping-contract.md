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
        - "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "中文双语镜像，精确绑定根文件 blob b4b24d7e7199cd3e61870c1f95d2403b163a16ad；Owner 验收待定。"
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md 的中文镜像"
    canonical_scope_id: "mirror-zh/07-agent-integration/telemetry-to-event-compilation-mapping-contract"
    canonical_scope_keywords:
      - mirror
      - telemetry-mapping
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
    en: "docs/en/07-agent-integration/telemetry-to-event-compilation-mapping-contract.md"
    zh-CN: null
---

# C 遥测到 B Event 与 E 编译语义映射契约

> 原文：`07-agent-integration/telemetry-to-event-compilation-mapping-contract.md` · Source revision: `69a16b9ff9dc95f30c5ff1ad0a8836a779d1824d`

- **关联 Issue**：#1185（Stage 1 纯架构跨域语义闭环；不授权 Stage 2 实现或 Schema DDL）
- **责任方**：C（遥测信封）、B（Event/Claim 认识论权威）、E（确定性编译与 `Inferred` 语义）、H（线协议 Schema）、I（信任与鉴权）

## 1. 权责边界与核心不变量

1. `07-agent-integration/telemetry-model.md` §5（§5.1–§5.10）中的每类 C 遥测信号必须（MUST）确定性映射到唯一的 B Event 分类或显式非持久化处置；任何未映射或未知信号类型必须（MUST）丢弃并计数，严禁（MUST NOT）猜测。
2. **认识论权威**：Owner B 拥有 `Claim` 认识论分类（`Reported`、`Observed`、`Inferred`、`Verified`）；Owner C 仅上报遥测，严禁（MUST NOT）对 Claim 分类。`Reported` 可源于 Agent 或外部源；`Observed` 须有环境/工具观测；`Inferred` 专属 Owner E 编译产出；`Verified` 须满足 Issue `#1169` 与 `04-memory-compiler/extraction-and-normalization.md` §8 的独立佐证要求。
3. 前瞻性信号（`Intent`、`Plan Summary`、`Pending Action`）必须（MUST）保持未完成态，严禁（MUST NOT）仅凭摄入产出完成类记忆。
4. E 编译必须（MUST）通过 B §2.3 规范 Event 字段（`source_type`、`source_id`、`payload_ref`、不可变 Brain 接收时间 `recorded_at`、`scope_refs`、`schema_version`、`retention_class`）保留不可变原始遥测载荷与谱系，严格区分可信 Brain `recorded_at` 与生产者上报时间戳，且严禁（MUST NOT）在 B/D 契约之外铸造权威 `Claim` 或 `Fact` 身份。
5. 任何缺失已认证 `Principal`、有效 `Scope` 或单调序号元数据的信号必须（MUST）故障关闭，严禁（MUST NOT）静默降级或摄入。

## 2. 确定性信号到 Event 映射表（§5.1–§5.10）

`telemetry-model.md` 源类型（`agent`、`environment`、`user`、`tool`、`external`）与 B §2.3 `source_type`（`agent_telemetry`、`environment_evidence`、`user_input`、`tool_evidence`、`external_evidence`）1:1 对应。

| C 遥测信号（§5） | B Event 分类 / 处置 | 规范 `source_type` | 时间戳（`producer` / `Brain`） | 幂等元组 | 最高候选 Claim 状态 |
|---|---|---|---|---|---|
| `Task State`（§5.1） | `reported` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, task_ref, transition_id)` | `Reported` |
| `Intent`（§5.2） | `planned` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, turn_id, intent_id, rev)` | `Reported`（前瞻性） |
| `Plan Summary`（§5.3） | `planned` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, plan_id, plan_rev)` | `Reported`（前瞻性） |
| `Active Entities`（§5.4） | 非持久化工作集提示（临时态） | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, turn_id, entity_set_hash)` | 无（不产生持久 Claim） |
| `Pending Action`（§5.5） | `attempted` 或 `administrative` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, action_id, state_seq)` | `Reported`（前瞻性） |
| `Observation`（§5.6，Agent 上报） | `reported` | `agent_telemetry` | `observed_at` / `recorded_at` | `(scope_refs, session_id, obs_id, payload_hash)` | `Reported` |
| `Observation`（§5.6，环境/工具核验） | `observed` | `environment_evidence` / `tool_evidence` | `observed_at` / `recorded_at` | `(scope_refs, tool_call_id, evidence_hash)` | `Observed` |
| `Outcome`（§5.7，Agent 上报） | `reported` | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, task_ref, attempt_id)` | `Reported` |
| `Outcome`（§5.7，环境/工具佐证） | `outcome` | `environment_evidence` / `tool_evidence` | `occurred_at`, `observed_at` / `recorded_at` | `(scope_refs, task_ref, attempt_id, evidence_hash)` | `Observed`（仅通过 §3.3 与 `#1169` 时升格 `Verified`） |
| `Uncertainty`（§5.8） | 非持久化认识论信号（或 `reported` 标注） | `agent_telemetry` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, turn_id, uncertainty_id)` | 无（仅作修饰；`Inferred` 归 E） |
| `Risk Signal`（§5.9） | `administrative`（安全/策略审计） | `agent_telemetry` / `environment_evidence` | `occurred_at` / `recorded_at` | `(scope_refs, session_id, risk_id, seq)` | `Reported` / `Observed` |
| `Environment Delta`（§5.10） | `observed`（携带不可变 `payload_ref`） | `environment_evidence` | `observed_at` / `recorded_at` | `(scope_refs, env_id, delta_seq, evidence_hash)` | `Observed` |

## 3. 生命周期、机械佐证与冲突规则

1. **Task State 与快照**：E 必须（MUST）按 `(task_ref, transition_id)` 去重并以仅追加流摄入 `Task State` 迁移，保留显式前驱链接（`parent_event_id` 与单调序号）；周期快照应（SHOULD）支持确定性重放而不覆盖历史迁移。
2. **计划修订与撤回**：修订 `Plan Summary` 或将 `Pending Action` 标记为撤回/放弃必须（MUST）发出新的仅追加 `planned` 或 `administrative` Event，且严禁（MUST NOT）隐含已执行。
3. **机械佐证（`extraction-and-normalization.md` §8 与 `#1169`）**：将 `Outcome` 升格为 `observed`/`outcome`（或依据 `#1169` 升格 `Verified`）必须（MUST）通过全部六项故障关闭核验：（a）证据完整性与来源有效性、（b）`scope_refs` 与环境精确匹配、（c）动作与目标匹配、（d）Owner I 授权执行主体、（e）成功完成证明、（f）独立验证的因果绑定与时序；同一 Agent 会话自证严禁（MUST NOT）满足佐证。
4. **冲突与未知**：冲突的 `Observation` 或 `Outcome` 信号必须（MUST）作为独立不可变 Event 保留并附显式冲突标记；E 可（MAY）发出 `Inferred` 冲突标注供下游 B/D 裁决。

## 4. 确定性故障关闭负向断言

- **NEG-01（仅计划）**：摄入 `Intent` 或 `Plan Summary` 严禁（MUST NOT）产出 `outcome` Event 或 `Verified` Claim。
- **NEG-02（仅尝试）**：摄入 `Pending Action` 严禁（MUST NOT）隐含已执行或产出完成类记忆。
- **NEG-03（Agent 自报 Outcome）**：`source_type=agent_telemetry` 的 `Outcome` 必须（MUST）映射为 `reported`，绝不映射为 `observed` 或 `Verified`。
- **NEG-04（冲突/缺佐证）**：冲突 `Observation` 载荷或缺失六项机械佐证严禁（MUST NOT）覆盖既有 Event，且必须（MUST）阻止升格 `Verified`。
- **NEG-05（重复迁移）**：重放相同 `(task_ref, transition_id)` 元组必须（MUST）幂等，严禁（MUST NOT）铸造重复 Event。
- **NEG-06（未知信号/缺失权限）**：未映射信号类型必须（MUST）丢弃并计数，缺失 I 验证 `Principal` 或 `scope_refs` 的信封必须（MUST）故障关闭。
