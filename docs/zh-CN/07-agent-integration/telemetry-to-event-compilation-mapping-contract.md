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

> 源版本：`b4b24d7e7199cd3e61870c1f95d2403b163a16ad`

# C 遥测到 B Event 与 E 编译语义映射契约

- **Issue**：#1185（跨域语义闭环；不授权 Stage 2 实现或 Schema DDL 冻结）
- **责任域**：C（遥测信封）、B（Event/Claim 认识论语义）、E（确定性编译）、H（线协议 Schema）、I（信任/鉴权）

## 1. 权责边界与核心不变量

1. 每一种 C 遥测信号类型 MUST 确定性地映射到唯一一种 B Event 分类，或明确的非持久化处置方式。
2. Agent 自报的 `Outcome` 或 `Task State=completed` 信号在缺乏独立佐证 Evidence 时 MUST NOT 被提升为 `observed`、`outcome` 或 `Verified`。
3. 前瞻性信号（`Intent`、`Plan Summary`、`Pending Action`）MUST 保持未完成语义，且 MUST NOT 仅因摄入即生成完成态记忆。
4. E 编译管线 MUST 保留不可变原始遥测载荷与来源谱系，且 MUST NOT 在 B/D 契约之外铸造规范 `Claim` 或 `Fact` 标识。
5. 任何缺少已鉴权 `Principal`、有效 `Scope` 或单调序号元数据的信号 MUST 故障关闭（fail-closed），且 MUST NOT 被静默降级或摄入。

## 2. 确定性信号到 Event 映射表

| C 遥测信号 | B Event 分类 | `source_kind` | 必填时间戳 | 幂等元组 | 最高候选 Claim 状态 |
|---|---|---|---|---|---|
| `Task State`（状态跃迁/快照） | `reported` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, task, seq, state_hash)` | `Reported` |
| `Intent` | `planned` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, turn, intent_id, rev)` | `Reported`（前瞻） |
| `Plan Summary`（创建/修订） | `planned` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, plan_id, plan_rev)` | `Reported`（前瞻） |
| `Pending Action`（发起/取消/放弃） | `attempted` 或 `administrative` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, action_id, state_seq)` | `Reported`（前瞻） |
| `Observation`（Agent 自报） | `reported` | `agent_telemetry` | `observed_at`, `ingested_at` | `(scope, session, obs_id, payload_hash)` | `Reported` |
| `Observation`（环境/工具验证） | `observed` | `tool_or_env_evidence` | `observed_at`, `ingested_at` | `(scope, tool_call_id, evidence_hash)` | `Observed` |
| `Outcome`（Agent 自报） | `reported` | `agent_telemetry` | `occurred_at`, `ingested_at` | `(scope, session, task, attempt_id)` | `Reported` |
| `Outcome`（环境/工具佐证） | `outcome` | `tool_or_env_evidence` | `occurred_at`, `observed_at`, `ingested_at` | `(scope, task, attempt_id, evidence_hash)` | `Observed` / `Verified` |

## 3. 生命周期、状态机与独立佐证规则

1. **Task State 与快照**：E MUST 以仅追加事件流摄入 `Task State` 更新并通过 `parent_event_id` 链接；周期性快照 SHOULD 按 `state_hash` 去重而不覆写历史。
2. **计划修订与撤回**：修订 `Plan Summary` 或将 `Pending Action` 标记为撤回/放弃 MUST 追加一条新的 `planned` 或 `administrative` Event，且 MUST NOT 隐含已执行。
3. **独立佐证**：独立佐证要求由外部经 I 授权的工具回执或环境见证提供且 `source_kind` 为 `tool_or_env_evidence`；同一 Agent 会话的自证 MUST NOT 满足佐证要求。
4. **冲突与未知**：冲突的 `Observation` 或 `Outcome` 信号 MUST 作为独立不可变 Event 保留并附带显式冲突标记；E MAY 产出候选冲突标注供下游裁决。

## 4. 确定性 Fail-Closed 反例断言

- **NEG-01（仅计划）**：摄入 `Intent` 或 `Plan Summary` MUST NOT 生成 `outcome` Event 或 `Verified` Claim。
- **NEG-02（仅尝试）**：摄入 `Pending Action` MUST NOT 隐含已执行或生成完成态记忆。
- **NEG-03（Agent 自报 Outcome）**：`source_kind=agent_telemetry` 的 `Outcome` MUST 映射为 `reported`，绝不映射为 `observed` 或 `Verified`。
- **NEG-04（矛盾观察）**：矛盾的 `Observation` 载荷 MUST NOT 覆写既有 Event，且 MUST 阻断其提升为 `Verified`。
- **NEG-05（重复快照）**：重放相同 `Task State` 元组 MUST 幂等，且 MUST NOT 铸造重复 Event。
- **NEG-06（缺少鉴权/作用域）**：缺少经 I 校验的 `Principal` 或 `Scope` 的遥测信封 MUST 故障关闭拒绝。
