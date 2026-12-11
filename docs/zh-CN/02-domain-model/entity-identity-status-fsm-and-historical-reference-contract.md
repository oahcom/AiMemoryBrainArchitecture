---
document_metadata:
  steward: "B Owner / Domain Model Architect"
  domain: "domain-model"
  role: "design-specification"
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
        - "Issue #1167"
        - "14-ai-development/work-items/AID-2027-1068/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Records Owner Decision for Issue #1167 (applying D-1 to Entity identity status FSM and historical reference resolution) as a standalone domain-model contract; formal post-PR Owner ratification pending."
    usage_status: "Active"
    modification_status: "Unchanged"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "entity-identity-status"
      - "identity-fsm"
      - "historical-reference"
      - "domain-model"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/entity-identity-status-fsm-and-historical-reference-contract.md"
    en: "docs/en/02-domain-model/entity-identity-status-fsm-and-historical-reference-contract.md"
    zh-CN: null
    mirrors: []
---

# 实体身份状态机（FSM）与历史引用解析契约

- Work Item：`AID-2027-1068`（Issue `#1167`，Owner 裁决将 `D-1` 应用于 `Entity`，Frame `#1099`）
- Owner：B — 领域模型架构师（对齐 B / D / I 跨 Owner 职责边界）
- 范围：纯架构领域模型规范；不授权任何 Rust 或 DDL 实现改动（`0 crates/**`）。

## 1. 目的与跨 Issue 对齐

本契约将 Owner 在 Issue `#1167`（`2026-11-25`）中的约束性裁决沉淀为独立的领域模型规范文档，对齐 Owner B 的 `Entity` 模型（`02-domain-model/core-entities.md` §6、`02-domain-model/phase-2-domain-extension.md` §3.3）与 Owner D 的实体生命周期提案（`docs/en/03-memory-brain/entity-and-relationship-manager.md` §7），并统一闭合 `#1108`、`#1112`、`#1115`、`#1116` 的共同结构缺口：

1. **统一采用 D-1 修订模型**：`Entity` 采用 `D-1` 版本化对象形态：稳定标识 `EntityRef`（`entity_id`）、不可变修订 `EntityRevision`、精确不可变引用 `EntityRevisionRef` 与单调演进的 `parent_revision_ref`。
2. **与 `#1108` / `#1112` / `#1115` / `#1116` 的协同对齐**：
   - `#1112`（基础实体/身份扩展绑定）：每条身份扩展记录必须绑定精确的 `EntityRevisionRef`，消除脱离版本控制的可变旁路状态。
   - `#1116`（身份证据）：`identity_evidence_refs` 为每条 `EntityRevision` 与每次状态迁移记录的**必填非空字段**。
   - `#1115`（别名 Scope/有效时间）：实体别名及其 Scope/有效时间限定符随 `EntityRevision` 冻结，别名变更不得篡改历史语义。
   - `#1108`（拆分引用分配）：`Split` 迁移必须写入显式不可变的 `predecessor -> successor` 边与受治理的分配清单；严禁静默重分配下游依赖引用。

## 2. 实体身份状态机（FSM）

`Entity.identity_status` 定义五个完备枚举值：`Provisional`、`Resolved`、`Merged`、`Split`、`Retired`。

### 2.1 允许的状态迁移

| 起始状态 | 目标状态 | 必需交付件与前提 |
| --- | --- | --- |
| `Provisional` | `Resolved` | 新建 `EntityRevision`（含 `parent_revision_ref`）、非空 `identity_evidence_refs`、`reason`、有权限的 `actor` 及 `Scope`/`Permission` 校验。 |
| `Resolved` | `Merged` | 不可变 `EntityMergeRecord`（含 `source_entity_ref`、处于 `Resolved` 状态的存续目标 `merged_into_entity_id` 与重定向边）、`identity_evidence_refs`、`reason`、`actor`、`Scope`/`Permission`。 |
| `Resolved` | `Split` | 不可变 `EntitySplitRecord`（含 `predecessor_entity_ref`、非空 `successor_entity_refs[]` 与按 `#1108` 受治理的分配清单）、`identity_evidence_refs`、`reason`、`actor`、`Scope`/`Permission`。 |
| `Resolved` | `Retired` | 不可变退役 `EntityRevision`，含 `identity_evidence_refs`、`reason`、`actor` 与 `Scope`/`Permission`。 |

### 2.2 禁止的状态迁移（Fail-Closed）

凡未列入 §2.1 的迁移均须以确定性错误码 Fail-Closed 拒绝：

- **终态不可迁出**：任何离开 `Merged`、`Split` 或 `Retired` 的迁移必须失败（`ERR_ENTITY_TERMINAL_STATUS`）。
- **禁止合并暂态实体**：`Provisional -> Merged` 必须失败（`ERR_PROVISIONAL_MERGE_FORBIDDEN`）；未消歧的暂态实体不得作为合并源或存续目标。
- **禁止绕过 Resolved**：`Provisional -> Split` 与 `Provisional -> Retired` 必须失败（`ERR_PROVISIONAL_TRANSITION_FORBIDDEN`）。
- **禁止原地回退或复活**：`Resolved -> Provisional` 以及对 `Retired`、`Merged`、`Split` 的原地状态恢复均必须失败（`ERR_ENTITY_REINSTATEMENT_FORBIDDEN`）。

## 3. 服务与查询语义

| `identity_status` | 当前/实时服务行为 | 是否可作为权威连接（Join）目标 | 历史引用解析（`EntityRevisionRef`） |
| --- | --- | --- | --- |
| `Provisional` | 可读取、可参与排序 | **否**（非权威；严禁作为规范连接键或合并源） | 精确解析不可变修订 |
| `Resolved` | 作为当前活跃规范实体提供服务 | **是** | 精确解析不可变修订 |
| `Merged` | 通过不可变重定向边解析至存续目标 `merged_into_entity_id` | 重定向至存续目标（非独立活跃实体） | 精确解析历史修订（永不改写） |
| `Split` | **仅**通过显式 `predecessor -> successor` 边解析 | 仅按显式后继分配解析 | 精确解析历史修订（永不改写） |
| `Retired` | 活跃/实时查询中**不提供服务** | **否** | **可解析**精确历史引用，满足审计与回放 |

## 4. 强制迁移守卫与跨 Owner 边界

1. **四要素迁移守卫**：每次状态迁移提交前必须完整校验以下四项：
   - `identity_evidence_refs`（非空可验证身份证据指针，见 `#1116`）；
   - `reason`（非空结构化迁移理由）；
   - `actor`（具备该类迁移权限的已验证主体）；
   - `Scope` 与 `Permission` 授权裁决（缺失、过期或越权时 Fail-Closed）。
2. **B / D / I 权责边界**：
   - **Owner B（领域模型）**：负责 `Entity` / `EntityRevision` 模型定义、FSM 合法性、服务语义与历史引用不变量。
   - **Owner D（记忆大脑）**：负责规范提交执行、不可变合并/拆分操作记录、重定向索引维护与受治理引用迁移执行。
   - **Owner I（安全与治理）**：负责 `Scope` / `Permission` 授权评估与审计链强制留痕。

## 5. 重定向永不改写历史与禁止原地复职

1. **重定向，永不改写（Redirect, Never Rewrite）**：
   - 当 `Entity A` 合并至 `Entity B` 时，面向 `A` 的实时身份查询沿显式不可变重定向边 `A -> B` 解析（需含环检测与有界跳数限制）。
   - 历史 `MemoryVersion`、`ClaimRevision`、`FactRevision`、`RelationRevision` 及审计记录中指向 `A` 的 `EntityRevisionRef` 必须逐比特保持不变，严禁改写为 `B`。
   - 当 `Entity A` 拆分为 `{B, C}` 时，`A` 记录显式 `predecessor -> successor` 边与受治理分配元数据；下游依赖引用严禁静默重分配。
2. **禁止原地复职（No In-Place Reinstatement）**：
   - 严禁通过将 `Retired`（或 `Merged`/`Split`）实体的 `identity_status` 原地改回 `Resolved` 来“复活”身份，否则历史可验证性将被破坏。
   - 若退役实体需重新启用，系统必须签发**新的 `EntityRef`**，并附带指向原退役实体的显式血缘指针（`lineage_parent_entity_ref` / `supersedes_retired_entity_ref`）。

## 6. 并发控制、幂等重放与原子性

- **乐观并发控制**：每次状态迁移必须携带 `expected_parent_revision_ref`；若当前 Head 修订不匹配，必须 Fail-Closed（`ERR_STALE_ENTITY_REVISION`），不得产生部分写入。
- **幂等重放**：合并、拆分与退役迁移必须携带确定性 `transition_idempotency_key`，确保重试返回已提交的 `EntityRevisionRef` 与操作记录，而不重复生成重定向边或后继边。
- **与 Owner D 的原子协同**：状态迁移、`EntityRevision` 提交以及不可变重定向/拆分操作记录发布必须在 Owner D 的规范提交游标下原子生效。

## 7. 约束性一致性不变量与红灯用例

任何合规实现与领域校验器均须强制验证以下可测试不变量：

1. `entity_merge_redirects_without_rewriting_history`：将 `Resolved` 实体 `A` 合并至 `Resolved` 实体 `B` 后，针对 `A` 的实时查询经重定向边解析到 `B`，同时合并前的 `EntityRevisionRef` 与历史 `MemoryVersion` 快照保持完全不变。
2. `provisional_entity_cannot_be_merge_source`：尝试执行 `Provisional -> Merged`（无论作为合并源或存续目标）必须以 `ERR_PROVISIONAL_MERGE_FORBIDDEN` Fail-Closed 拒绝。
3. `terminal_entity_status_rejects_reinstatement_in_place`：尝试从 `Retired`、`Merged` 或 `Split` 迁出必须 Fail-Closed 拒绝；退役实体回归必须签发带显式血缘的新 `EntityRef`。
4. `entity_split_requires_explicit_successor_edges`：缺少非空 `successor_entity_refs` 或显式分配元数据的 `Resolved -> Split` 必须 Fail-Closed 拒绝，且不得改写历史引用。
5. `entity_transition_rejects_missing_evidence_or_authority`：缺失 `identity_evidence_refs`、`reason`、授权 `actor` 或有效 `Scope`/`Permission` 裁决的任何迁移均须 Fail-Closed 拒绝。
