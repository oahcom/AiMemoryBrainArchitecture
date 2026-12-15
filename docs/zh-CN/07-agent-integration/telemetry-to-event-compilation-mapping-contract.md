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
        - "14-ai-development/work-items/AID-2027-1068/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "07-agent-integration/telemetry-to-event-compilation-mapping-contract.md 的简体中文镜像（blob 7c186ba5f81209e437c9d33d4c8cac2251651b7d）；待 Owner 审批。"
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

# C 遥测到 B 事件与 E 编译语义映射契约

- 源规范：[07-agent-integration/telemetry-to-event-compilation-mapping-contract.md](../../../07-agent-integration/telemetry-to-event-compilation-mapping-contract.md)
- 源版本：d1d131dfe820477f4f76c3ffe01d3aa4c36a9595
- **Issue**：#1185（Stage 1 纯架构跨域语义闭环；不授权 Stage 2 实现或数据库 Schema DDL）
- **Owner**：C（遥测信封）、B（Event/Claim 认识论权威）、E（确定性编译与 `Inferred` 语义）、H（传输 Schema）、I（信任与授权）

## 1. 权威边界与核心不变量

1. `07-agent-integration/telemetry-model.md` §5（§5.1–§5.10）中的每类 C 遥测信号 **MUST**（必须）确定性地映射到恰好一种 B Event 分类或显式非持久化处置；任何未映射或未知信号类型 **MUST**（必须）丢弃并计数，且 **MUST NOT**（严禁）猜测归类。
2. **认识论权威**：Owner B 拥有 `Claim` 认识论分类权（`Reported`、`Observed`、`Inferred`、`Verified`）；Owner C 仅上报遥测且 **MUST NOT**（严禁）对 Claim 分类。`Reported` 来自 Agent、用户或外部报告；`Observed` 须源自环境或工具观测；`Inferred` 专属于 Owner E 编译产出；`Verified` 须经满足 `04-memory-compiler/extraction-and-normalization.md` §6.2（`GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE`）的独立机械佐证。
3. **前瞻信号与入站 Evidence 边界**：前瞻性信号（`Intent`、`Plan Summary`、`Pending Action`）**MUST**（必须）保持未完成态，**MUST NOT**（严禁）仅凭入站生成完成记忆，且 **MUST NOT**（严禁）作为其自身执行的 `Evidence`。入站时，每条获准接纳的 `Observation` 与 `Outcome` 信号 **MUST**（必须）通过 Event-to-Evidence 关联绑定至按经 Owner I 验真的签发者与制品摘要建键的规范不可变 `EvidenceRef`（依 Issue #1160 去重规则，引用同一外部制品的不同 Event 复用该规范 `EvidenceRef`，同时保留逐 Event 的 `(event_id, payload_ref, source_type, source_id, recorded_at)` 溯源）。
4. E 编译 **MUST**（必须）通过 B §2.3（`02-domain-model/phase-1-domain-model-freeze.md` §2.3）全部 12 个规范 Event 字段保留不可变原始遥测载荷与溯源血缘，且 **MUST NOT**（严禁）在 B/D 契约之外铸造规范 `Claim` 或 `Fact` 身份。
5. 任何缺少经 Owner I 认证的 `producer_id`、有效 `scope` 或必需 `schema_version` 的信号 **MUST**（必须）fail-closed 拒绝，且 **MUST NOT**（严禁）静默降级或接纳。映射表解析必须（MUST）按主键 `(schema_version, signal_type)`（以 `event_kind` 作为规范 `signal_type`，遵循 `07-agent-integration/telemetry-model.md`）确定性版本化，并在 §3 存在条件分支时强制执行第二级判定分发：`Pending Action` 按 `status` 分发（`{planned, ready}` → `planned`、`{submitted, in_progress, awaiting_result}` → `attempted`、`{cancelled, unknown}` → `administrative`），`Observation`（按 `telemetry-model.md` §5.6 经认证的 `source_kind`：`{environment, tool}` 对比 `{agent_report, user, external}`）及 `Outcome`、`Risk Signal` 与 `Environment Delta` 按经认证的 `source_kind` 分发（`{environment, tool}` 对比 `{agent, agent_report, user, external}`）。每个合法组合必须（MUST）唯一解析至恰好一行 §3 输出；任何未知 `(schema_version, signal_type)`、缺失或未知的必需判定字段、或多行歧义匹配必须（MUST）Fail-Closed 拒绝。

## 2. 规范 B §2.3 Event 信封与来源分类映射

- **来源分类（`telemetry-model.md` §4 与 §5.6 → B §2.3 `source_type`）**：`agent` / `agent_report` → `agent_telemetry`；`environment` → `environment_evidence`；`user` → `user_input`；`tool` → `tool_evidence`；`external` → `external_evidence`。
- **身份与载荷字段**：`event_id` = 由 `(producer_id, telemetry_id)` 确定性生成的命名空间绑定；`event_kind` = 规范 `signal_type`（§5.1–§5.10）；`source_id` = 经 I 认证的 `producer_id`（附 `agent_id`/`agent_instance_id` 溯源）；`payload_ref` = 指向保留类型化 `payload` 的不可变内容寻址引用。
- **时间、作用域与治理字段**：`event_time` = **MUST**（必须）严格按 §3 各信号类型的有序优先级列表解析（按优先级选取首个存在且有效的生产方时间戳；仅当前序字段缺失/未提供时确定性回退至下一候选项；当 §3 允许 `null` 的信号（含 `Task State` §5.1 与 `Outcome` §5.7 `environment`/`tool`，依据 `07-agent-integration/telemetry-model.md` §4/§5.1 与 `02-domain-model/phase-1-domain-model-freeze.md` §2.3）全部候选时间戳均缺失时，必须显式保留 `event_time = null` 并搭配权威 `recorded_at` 及未知时间原因/出处（而非 Fail-Closed 拒绝））；`recorded_at` = 必填不可变权威 Brain 接纳时间戳（忽略生产方提供值）；`scope_refs` = 经 I 验真的 `scope`；`classification` = §3 分类；`schema_version` = 校验通过的信封 `schema_version`；`retention_class` = D/I 策略保留级别；`idempotency_key` = 可重试写入时取信封 `idempotency_key`，否则取 §3 确定性元组。

## 3. 确定性信号到事件映射表（`schema_version: 1.0`，§5.1–§5.10）

| C 遥测信号（§5） | B Event 分类 / 处置 | 规范 `source_type` | `event_time` / `recorded_at` | 确定性幂等元组 | 最高候选 Claim 状态 |
|---|---|---|---|---|---|
| `Task State`（§5.1） | `reported` | `agent_telemetry` | `changed_at` → 缺失回退 `occurred_at`（若 `changed_at` 缺失）→ 缺失回退 `null`（若两者均缺失，保留未知时间原因/出处） / `recorded_at` | `(scope, producer_id, task_id, idempotency_key \| telemetry_id)` | `Reported` |
| `Intent`（§5.2） | `planned` | `agent_telemetry` | `occurred_at` → 缺失回退 `null`（若 `occurred_at` 缺失） / `recorded_at` | `(scope, producer_id, intent_id, status, idempotency_key \| telemetry_id)` | `Reported`（前瞻） |
| `Plan Summary`（§5.3） | `planned` | `agent_telemetry` | `updated_at` → 缺失回退 `created_at` → 缺失回退 `occurred_at` → 缺失回退 `null`（若全部缺失） / `recorded_at` | `(scope, producer_id, plan_id, plan_revision)` | `Reported`（前瞻） |
| `Active Entities`（§5.4） | 非持久化工作集提示（瞬态） | `agent_telemetry` | `occurred_at` → 缺失回退 `null`（若 `occurred_at` 缺失） / `recorded_at` | `(scope, producer_id, telemetry_id)` | 无（不生成持久化 Claim） |
| `Pending Action`（§5.5，`planned`/`ready` 对比 `submitted`/`in_progress`/`awaiting_result`） | `planned` 对比 `attempted` | `agent_telemetry` | `occurred_at` → 缺失回退 `null`（若 `occurred_at` 缺失） / `recorded_at` | `(scope, producer_id, action_id, status, idempotency_key \| telemetry_id)` | `Reported`（前瞻） |
| `Pending Action`（§5.5，`cancelled`/`unknown`） | `administrative` | `agent_telemetry` | `occurred_at` → 缺失回退 `null`（若 `occurred_at` 缺失） / `recorded_at` | `(scope, producer_id, action_id, status, idempotency_key \| telemetry_id)` | `Reported`（非完成） |
| `Observation`（§5.6，`agent_report`/`user`/`external`） | `reported` | `agent_telemetry` / `user_input` / `external_evidence` | `observed_at` / `recorded_at` | `(scope, producer_id, observation_id)` | `Reported` |
| `Observation`（§5.6，`environment`/`tool`） | `observed` | `environment_evidence` / `tool_evidence` | `observed_at` / `recorded_at` | `(scope, producer_id, observation_id)` | `Observed` |
| `Outcome`（§5.7，`agent`/`agent_report`/`user`/`external`） | `reported` | `agent_telemetry` / `user_input` / `external_evidence` | `occurred_at` / `recorded_at` | `(scope, producer_id, outcome_id)` | `Reported` |
| `Outcome`（§5.7，`environment`/`tool`） | `outcome`（§4.3 通过；否则 `observed`） | `environment_evidence` / `tool_evidence` | `occurred_at` → 缺失回退 `observed_at`（若 `occurred_at` 缺失）→ 缺失回退 `null`（若两者均缺失，保留未知时间原因/出处） / `recorded_at` | `(scope, producer_id, outcome_id)` | `Verified`（§4.3 通过；否则 `Observed`） |
| `Uncertainty`（§5.8） | `reported`（认识论注解） | `agent_telemetry` | `occurred_at` → 缺失回退 `null`（若 `occurred_at` 缺失） / `recorded_at` | `(scope, producer_id, telemetry_id)` | `Reported`（修饰器；经 E 可生成 `Inferred`） |
| `Risk Signal`（§5.9，`agent`/`agent_report`/`user`/`external`） | `administrative` | `agent_telemetry` / `user_input` / `external_evidence` | `occurred_at` → 缺失回退 `null`（若 `occurred_at` 缺失） / `recorded_at` | `(scope, producer_id, risk_id, mitigation_state)` | `Reported` |
| `Risk Signal`（§5.9，`environment`/`tool`） | `administrative` | `environment_evidence` / `tool_evidence` | `occurred_at` → 缺失回退 `null`（若 `occurred_at` 缺失） / `recorded_at` | `(scope, producer_id, risk_id, mitigation_state)` | `Observed` |
| `Environment Delta`（§5.10，有效 `base_state_ref`；`environment`/`tool` 对比 `agent`/`agent_report`/`user`/`external`） | `observed` 对比 `reported` | `environment_evidence` / `tool_evidence` 对比 `agent_telemetry` / `user_input` / `external_evidence` | `observed_at` / `recorded_at` | `(scope, environment_id, base_state_ref, new_state_ref \| observation_id)` | `Observed` 对比 `Reported` |

## 4. 生命周期、机械佐证与冲突规则

1. **Task State 与快照**：E **MUST**（必须）将 `Task State` 转换作为按 `(scope, producer_id, task_id, idempotency_key | telemetry_id)` 去重的仅追加流接纳，并保留显式前驱链接（`parent_event_id` 与单调 Brain 接纳序）；周期快照 **SHOULD**（应当）支持确定性重放且不覆盖既有转换历史。
2. **计划修订与撤回**：修订 `Plan Summary` 或将 `Pending Action` 标记为 `cancelled`/`unknown` 时 **MUST**（必须）发射新的仅追加 `planned` 或 `administrative` Event，且 **MUST NOT**（严禁）隐含已执行。
3. **机械佐证（`extraction-and-normalization.md` §6.2）**：将前瞻信号或 `Outcome` 晋升为 `outcome` / `actual_outcome`（或 `Verified`）**MUST**（必须）通过 `GATE-COMP-01` / `AF-04-PLAN-NO-PROMOTE` 两条独立 fail-closed 路径之一：**（A）六谓词执行证据路径**，同时满足全部六条谓词：(1) 具备有效、已解析且摘要验真的 `CandidateProposition.execution_evidence_ref`、受信任的 `ExecutionEvidenceRef.evidence_event_ref`、受允许的 `ExecutionEvidenceRef.evidence_source_kind`，以及通过 `CanonicalSourceSpan` 摘要/边界校验且未过期、未遗忘的 `evidence_span`；(2) `scope_refs` 与 `environment_scope_ref` 与候选命题精确匹配；(3) `matched_action_id` 与 `matched_target_ref` 与候选谓词及目标身份确定性匹配；(4) `execution_actor_ref` 为该动作类别与计划主体的 Owner I 授权/委托执行者；(5) `completion_status == succeeded`；(6) `CandidateProposition.plan_anchor_time_utc` 与 `executed_at_utc` 均 **MUST**（必须）源自受信任入站信封（严禁由模型推断），且须独立验证经签名/权威校验的 `causal_plan_binding_id` 在受信任执行关联账本中精确解析到 `proposition_ref`（或根 `EventRef`）以及时间序 `executed_at_utc >= plan_anchor_time_utc`；**或（B）受信任直通入站路径**，依据 §6.2 直接源自 `meta_event_wrapper == null` 且无确定性前瞻/引语/假设线索的受信任非叙事观测/执行回执入站信封，并通过 Stage I 确定性非 LLM 字段映射与命题-观测对应校验；同一 Agent 会话自证 **MUST NOT**（严禁）构成佐证，任一失败 **MUST**（必须）以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` fail-closed 拒绝。
4. **冲突与 Environment Delta 护栏**：相互冲突的 `Observation` 或 `Outcome` 信号 **MUST**（必须）保留为带显式冲突标记的独立不可变 Event；缺少 `environment_id` 或 `base_state_ref` 的 `Environment Delta` **MUST**（必须）fail-closed 拒绝且 **MUST NOT**（严禁）凭空合成增量；E **MAY**（可以）发射 `Inferred` 冲突注解供下游 B/D 裁决。

## 5. 确定性 Fail-Closed 负向断言（Stage 1 契约；可执行测试与 #449 留待 Stage 2）

- **NEG-01（仅计划）**：接纳 `Intent` 或 `Plan Summary` **MUST NOT**（严禁）产生 `outcome` Event、执行 `Evidence` 或 `Verified` Claim。
- **NEG-02（仅尝试）**：接纳 `Pending Action` **MUST NOT**（严禁）隐含执行或产生完成记忆。
- **NEG-03（Agent 自报 Outcome）**：`source_type=agent_telemetry` 的 `Outcome` **MUST**（必须）映射为 `reported`，绝不可为 `observed` 或 `Verified`。
- **NEG-04（冲突 / 无佐证）**：冲突 `Observation` 或缺失 §4.3 佐证/对应校验（含模型推断的 `plan_anchor_time_utc`）**MUST NOT**（严禁）覆盖既有 Event，且 **MUST**（必须）以 `PLAN_TO_OUTCOME_PROMOTION_REJECTED` 拒绝晋升。
- **NEG-05（重复转换）**：重放相同 `(scope, producer_id, task_id, idempotency_key | telemetry_id)` 元组 **MUST**（必须）幂等且 **MUST NOT**（严禁）铸造重复 Event；若相同元组对应不同 payload digest，则 **MUST**（必须）按冲突 fail-closed 拒绝。
- **NEG-06（未知信号 / 缺失权威）**：未映射信号类型 **MUST**（必须）丢弃并计数，缺少 I 验真 `producer_id` 或 `scope` 的信封 **MUST**（必须）fail-closed 拒绝。
