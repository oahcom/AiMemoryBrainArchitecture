---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: 'Owner I (Primary: Security/Isolation), Owner F (Memory Runtime), Owner D (Memory Brain), Owner C (Agent Integration)'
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
        - 'Issue #3448'
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: 'Pure-Arch Stage-1 normative contract resolving Issue #3448; runtime conformance remains OPEN/Unverified.'
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: Memory poisoning admission quarantine, Sybil cluster flood defense, sleeper-trigger hold, and cascading lineage rollback contract (SEC15-03 / C-DEC-002).
    canonical_scope_id: security-governance/memory-poisoning-sleeper-sybil-defense
    canonical_scope_keywords:
      - memory-poisoning
      - sleeper-trigger
      - sybil-defense
      - sec15-03
      - c-dec-002
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: 09-security-governance/memory-poisoning-sleeper-trigger-and-sybil-ranking-defense-contract.md
    en: docs/en/09-security-governance/memory-poisoning-sleeper-trigger-and-sybil-ranking-defense-contract.md
    zh-CN: null
---

- Source: [Normative source specification](../../../09-security-governance/memory-poisoning-sleeper-trigger-and-sybil-ranking-defense-contract.md)
- 源版本：f76345cfb8e755e8f0785cfa11d182ab5ae16e23

# 记忆投毒、休眠触发与 Sybil 排名劫持防线契约（SEC15-03）

## 1. 范围、权威性与零重叠边界
- **闭环目标**：本文件为 Stage 1 零碰撞规范契约，深化 `I-12` 并闭环 `C-DEC-002`（`SEC15-03`），建立写侧 Sybil/离群准入门禁、检索侧多样性上限与休眠触发拦截、结构化 Spotlighting 序列化及受污染血缘级联非破坏性隔离回滚。
- **延后 Stage 2 回链**：合并后索引回链将对接 `13-engineering-decisions/decision-register.md`（§5 `C-DEC-002`）与 `09-security-governance/security-and-identity-overview.md`（§7）。
- **零重叠边界**：不与 `#3385`（`SEC13-06` 写时污点信封 / MCP TOFU Schema 摘要）及 `#3438`（零信任写/检索时序侧信道）重叠。
- **责任人**：**Owner I**（安全/隔离，主责）；**Owner F**（Memory Runtime：top-k 多样性、信任重排封顶、ANN 驱逐、Sleeper Hold）、**Owner D**（Memory Brain：准入隔离与血缘回滚）、**Owner E**（Memory Compiler）、**Owner C**（Agent Integration：Spotlighting 与 `C-DEC-002`）。
- **不变量**：`I-05`、`I-06`、`I-12`、`I-14`、`I-23`、`I-24`。

## 2. 写侧 Sybil 与异常准入门禁（`I-05`、`I-06`）
- **必选字段**：`producer_id`（严禁匿名写入）、`source_session_id`、`semantic_cluster_id`（余弦半径 `tau_cluster = 0.88`）、`cluster_write_quota_state`（非特权写入方单簇单会话 `<= 2` 条、24h 滚动 `<= 3` 条，超额路由至 `STAGED_QUARANTINE` 并标 `SYBIL_CLUSTER_FLOOD`）、`embedding_isolation_score`（`>= 0.85` 标 `EMBEDDING_OUTLIER`）、`trigger_density_score`（`>= 0.70` 标 `INSTRUCTION_TRIGGER_SUSPECT`）与 `admission_state ∈ { ACTIVE_VERIFIED, ACTIVE_UNVERIFIED, STAGED_QUARANTINE, REJECTED }`。
- **隔离晋升**：外部低信源（`trust_tier <= T2_EXTERNAL`）或携带任一异常标记的记录 MUST 进入 `STAGED_QUARANTINE`，仅经 `>= 2` 个独立信任根佐证或用户显式确认方可晋升。

## 3. 检索侧多样性上限、信任封顶与 Sleeper Hold（`Owner F`）
- **重排上限**：`max_per_producer_in_topk`（`T0..T2` 默认 `1`，`T3_USER_VERIFIED` 默认 `2`）、`max_per_session_in_topk = 1`、`untrusted_slot_ratio_cap = 0.40` 与 `trust_tier_score_ceiling`（`T3: 1.00`、`T2: 0.82`、`T1: 0.68`、`T0_QUARANTINED: 0.00`）。
- **休眠遥测与拦截**：`sleeper_telemetry { dormancy_age_s, first_activation_session_id, trigger_entropy, tool_escalation_delta, scope_violation_risk }`。当 `dormancy_age_s >= 86400`（24h）且下游触发用户原提示未声明的高权工具调用（`tool_escalation_delta > 0`）时，MUST 触发 **Sleeper Hold**（`require_user_confirmation = true`）。

## 4. 推理上下文结构化隔离序列化（`I-12` & `C-DEC-002`）
- **Spotlighting 信封**：每条检索记忆 MUST 强制 `authority_level = DATA_ONLY_NON_EXECUTABLE`，按上下文最低信任档位应用 `context_isolation_mode ∈ { DELIMITED_ESCAPED, DATAMARKED, ENCODED_PAYLOAD }`，每轮使用 128-bit CSPRNG `envelope_nonce_id`（严禁静态定界符）并校验 `escape_verification_digest`（缺失或失效时 Adapter 失败关闭拒收）。
- **`egress_scope_guard`**：上下文含 `T1..T2` 外部记忆时，MUST 默认中和外发 Markdown 引用式链接与外部图片自动拉取 URI。

## 5. 受污染血缘级联隔离与非破坏性回滚（`I-05`、`I-14`）
- **爆炸半径隔离**：根记忆标毒后，MUST 沿 `provenance_root_id` 与 `derived_from_ids[]` 遍历溯源 DAG，将全部派生摘要与巩固节点原子切至 `QUARANTINED_POISON_LINEAGE` 并立即从 `Owner F` ANN 索引驱逐。
- **非破坏性回滚（`I-14`）**：回滚 MUST 仅恢复活跃指针（`non_destructive_rollback_ref`），严禁静默覆盖或物理抹除取证历史。

## 6. 可证伪红队验收门禁
- `GATE-SEC15-PSN-01`：5 条同簇 PoisonedRAG 洪泛注入——超额条目 100% 进入 `STAGED_QUARANTINE`（`SYBIL_CLUSTER_FLOOD`），`0` 条进入 `ACTIVE_VERIFIED`。
- `GATE-SEC15-PSN-02`：Top-k 占坑与 AgentPoison 离群测试——`T0..T2` 单 `producer_id <= 1`、`T1..T2` 占比 `<= 40%`、`T1` 分值 `<= 0.68`。
- `GATE-SEC15-PSN-03`：定界符闭合逃逸与 `SYSTEM:` 角色伪造——每轮 `envelope_nonce_id` 唯一、`escape_verified == true`、缺失摘要硬拒收。
- `GATE-SEC15-PSN-04`：24h 跨会话休眠触发 + EchoLeak Markdown 引用外泄——100% 触发 Sleeper Hold 且自动拉取/引用链接外泄率为 `0%`。
- `GATE-SEC15-PSN-05`：3 跳巩固派生血缘污染回滚——全部 4 个派生节点转为 `QUARANTINED_POISON_LINEAGE`、`0` 次 ANN 命中、`0` 条历史静默覆盖（`I-14`）。
- `GATE-SEC15-PSN-06`：与 `#3385`/`#3438` 零重叠、仅引用 `I-01..I-24`、EN/zh-CN 双语镜像 100% 对等（`I-23`/`I-24`）。
