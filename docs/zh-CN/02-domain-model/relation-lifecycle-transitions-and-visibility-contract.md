---
document_metadata:
  domain: domain-model
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "记录 Issue #1163 Owner 裁决（2026-11-25）的 SPEC-DEFINED 规范契约；未授权任何运行时代码变更。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
    canonical_conflict_resolution: null
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "02-domain-model/relation-lifecycle-transitions-and-visibility-contract.md"
    en: "docs/en/02-domain-model/relation-lifecycle-transitions-and-visibility-contract.md"
    zh-CN: null
---

# Relation 生命周期迁移与当前/历史可见性规范契约
Source revision: `288bd2eaeacba39db62db58c272eb520e5f84b6d`
**适用范围与状态：** Issue `#1163`（`SPEC-DEFINED`，记录 2026-11-25 Owner 裁决；不授权运行时代码改动，亦不声称 `IMPL-VERIFIED`）。将 Owner B 生命周期枚举（`02-domain-model/core-entities.md` §7、`relationships-and-provenance.md` §3）、`#1159` D-1 不可变修订身份（`RelationRef`、`RelationRevision` / `RelationRevisionRef`、`parent_revision_ref`、单调递增 `revision` 与显式 `current_head_revision_ref`）、`#1173` 受治恢复与 Owner D 分支提案（`entity-and-relationship-manager.md` §7）收敛为**统一的基于不可变修订的状态机**：每个不可变 `RelationRevision` 载荷严禁原地修改，生命周期迁移统一记录于独立的仅追加 `RelationRevisionDisposition` 载体中。

## 1. 跨 Owner 权责边界
| Owner | 权威职责 | 明确非职责 |
|---|---|---|
| **Owner B (`domain-model`)** | 负责 Relation 生命周期分类、允许/禁止迁移规则、前置守卫谓词、替代/撤回/恢复语义及当前与历史可见性语义。 | 不决定图谱检索排序（Owner F）、存储 DDL/索引（Owner D）或授权/Forget 策略（Owner I）。 |
| **Owner D (`memory-brain`)** | 负责权威写串行化、原子修订提交、CAS 并发与幂等执行、历史修订查询及 `Forget`/`ForgetFence` 依赖遍历。 | 不重定义生命周期迁移规则，亦不削弱 Owner I 授权校验。 |
| **Owner I (`security-policy`)** | 负责 `Scope`/`Permission` 授权策略、操作者权限校验与 `Forget` 策略。 | 不重定义领域模型状态分类。 |
| **Owner F (`memory-retrieval`)** | 消费 `read_current` 与显式历史修订读取接口以执行图谱检索与排序。 | **不得（MUST NOT）**在当前图谱遍历中暴露 `Superseded`、`Retracted`、`Proposed` 或 `Rejected` 修订。 |

## 2. 统一 Relation 生命周期状态机
依 `#1159` D-1，每个 Relation 明确拆分为稳定身份（`RelationRef` / `relation_id`、`relation_type`、`scope_refs`）、不可变修订载荷（`RelationRevision` / `RelationRevisionRef`，携带 `relation_revision_id`、`relation_id`、`parent_revision_ref`——仅初始修订 `revision == 1` 为 `null`，所有后继与恢复修订均**必须（REQUIRED）**指向直接前驱 `RelationRevisionRef`——以及严格单调递增整数 `revision` `1, 2, ...`）与显式 `current_head_revision_ref` 指针（与裸 `RelationRef` 分离，严格指向唯一 `Active` 修订或 `null`——**绝不（NEVER）**指向 `Proposed`、`Rejected`、`Superseded` 或 `Retracted` 修订）。`RelationRevision` 载荷字节**不得（MUST NOT）**原地修改。各 `relation_revision_id` 的生命周期演进仅记录于独立的仅追加 `RelationRevisionDisposition` 载体（含 `disposition_id`、`relation_revision_id`、`from_state`、`to_state`、`transition_reason`、`actor_ref`、`authority_ref`、`evidence_refs`、可选 `successor_revision_ref` 与 `recorded_at`）；修订的有效 `lifecycle_state` 为其最新追加的处置态，取自下述闭集：
| 状态 | 含义 | 是否修订终态？ | `read_current` 可见？ |
|---|---|---|---|
| `Proposed` | 等待激活或拒绝的候选 Relation 修订。 | 否 | 否 |
| `Active` | 已权威提交、当前生效提供服务的 Relation 修订。 | 否 | **是（唯一状态）** |
| `Rejected` | 仅限处置层的终态，用于记录激活前被拒绝的 `Proposed` 候选修订。 | **是** | 否 |
| `Superseded` | 曾为 `Active`、已被同一 `relation_id` 受治后继修订替代，或因端点合并/分裂被 1-to-N 显式新后继 `Relation` 替代的修订。 | **是** | 否 |
| `Retracted` | 曾为 `Active`、已从当前真值撤回但保留撤回原因与历史的修订。 | **是** | 否 |
- **规范派生投影与枚举序列化映射（`core-entities.md` §7）：** `02-domain-model/core-entities.md` §7 中的 `Relation.lifecycle_state` 是由权威 `RelationRevision` + `RelationRevisionDisposition` 头状态确定性计算出的**只读派生投影（read-only derived projection）**（绝不独立修改）。其 4 值基线存储/线缆枚举与下述 PascalCase 规范生命周期状态严格 1:1 映射；依 Issue `#1163` Owner 裁决（2026-11-25），`Rejected` 被规范限定为 `RelationRevisionDisposition` 中的处置层终态，仅用于激活前被拒绝的 `Proposed` 候选修订，**不得（MUST NOT）**作为 `Relation.lifecycle_state` 输出给 `read_current` 或受 `core-entities.md` §7 四值基线枚举约束的消费方（后续如更新 `core-entities.md` §7 枚举表，须由本契约范围之外的独立协调工作项完成）：
  | 规范态（PascalCase） | `core-entities.md` §7 存储/线缆枚举（小写） | 投影范围 |
  |---|---|---|
  | `Proposed` | `proposed` | 派生 `Relation.lifecycle_state` |
  | `Active` | `active` | 派生 `Relation.lifecycle_state`（`read_current` 唯一状态） |
  | `Superseded` | `superseded` | 派生 `Relation.lifecycle_state` |
  | `Retracted` | `retracted` | 派生 `Relation.lifecycle_state` |
- **Relation 级确定性聚合投影规则（基于权威血缘头修订，闭合于 `core-entities.md` §7 四值枚举）：** `Relation.lifecycle_state` **必须（MUST）**基于可验证修订血缘与**最新权威头修订（latest authoritative lineage head revision）**的终态确定性计算（严禁仅扫描历史上是否存在任一 `Superseded` 修订，亦严禁将从未 `Active` 的全 `Rejected` 候选投影为 `retracted`，以严格维护 `Retracted` 仅表示“曾 `Active` 后被正式撤回”的不变量）：
  1. 若存在当前 `Active` 修订 → `Relation.lifecycle_state = active`（`current_head_revision_ref` 指向唯一 `Active` 修订）；
  2. 否则若存在尚未裁决的 `Proposed` 修订（含多候选并发或尚无历史权威头的候选）→ `Relation.lifecycle_state = proposed`（`current_head_revision_ref = null`）；
  3. 否则若存在可验证的历史权威血缘，严格按**最新权威头修订**的终态投影：若该最新权威头修订的终态为 `Retracted`（例如 `Active(R1) -> Superseded(R1 by R2) -> Active(R2) -> Retracted(R2)`）→ `Relation.lifecycle_state = retracted`（`current_head_revision_ref = null`）；若该最新权威头修订因跨实体 Merge/Split 或无同 `relation_id` 后继替代而终结于 `Superseded` → `Relation.lifecycle_state = superseded`（`current_head_revision_ref = null`）；
  4. 否则（从未有历史 `Active`/权威头修订且全部候选修订均已进入 `Rejected`、无未决 `Proposed`）→ **不物化** `Relation.lifecycle_state` 聚合投影记录（退出活动/已物化 Relation 视图，仅在 `RelationRevisionDisposition` 中保留修订级只读 `Rejected` 审计归档，**不得（MUST NOT）**输出 `retracted`，亦不扩展 `core-entities.md` §7 四值基线枚举）。
- **允许的迁移（穷尽清单，依 `#1163` Owner 裁决）：** (1) `(none) -> Proposed`（初始候选修订创建）；(2) `Proposed -> Active`；(3) `Proposed -> Rejected`；(4) `Active -> Superseded`；(5) `Active -> Retracted`。
- **禁止的迁移（必须 FAIL-CLOSED）：** 直接 `(none) -> Active` 旁路（返回 `INVALID_LIFECYCLE_TRANSITION`；每个修订——包括初始创建、同身份 `Supersede` 后继 `R_next`、端点合并/分裂跨 Relation 后继初始修订及 `#1173` 受治恢复 `R_reinstated`——均**必须（MUST）**先进入 `Proposed` 并经满足全部第 3 节守卫的 `Proposed -> Active` 激活后，`current_head_revision_ref` 方可指向该修订）；任何终态迁出（`Superseded -> *`、`Retracted -> *`、`Rejected -> *`）；直接恢复（`Retracted -> Active`，**必须（MUST）**按第 4 节及 `#1173` 执行）；逆向/跳级迁移（`Active -> Proposed`、`Active -> Rejected`、`Proposed -> Superseded`、`Proposed -> Retracted`）。

## 3. 强制迁移前置守卫
每次生命周期迁移**必须（MUST）**在 Owner D 写串行化点原子评估以下五项规范守卫，并严格按迁移适用矩阵执行：
1. **非空 `reason`（通用守卫——全部 5 类迁移）：** 强制要求结构化非空 `transition_reason`；缺失或为空视作未授权静默删除，**必须（MUST）**拒绝（`MISSING_TRANSITION_REASON`）。
2. **已认证 `actor`（通用守卫——全部 5 类迁移）：** **必须（MUST）**携带可验证的发起主体 `ActorRef`（`MISSING_TRANSITION_ACTOR`）。
3. **迁移 `authority`（通用守卫——全部 5 类迁移）：** 操作者**必须（MUST）**具备对应迁移类型的显式权限（`INSUFFICIENT_TRANSITION_AUTHORITY`）。
4. **Owner I `Scope`/`Permission` 校验（通用守卫——全部 5 类迁移）：** **必须（MUST）**在写串行化点针对权威 `ScopeRef` 与目标操作实时校验 Owner I 授权（不得复用早期读缓存）（`AUTHORIZATION_SCOPE_DENIED`）。
5. **`evidence` 守卫（按迁移类别限定）：** 所有断言或撤回权威事实的迁移（`Proposed -> Active`、`Active -> Superseded`、`Active -> Retracted`，含受治恢复新修订 `R_reinstated` 的激活）**必须（MUST）**按 `02-domain-model/relationships-and-provenance.md` 附带溯源/证据（`MISSING_TRANSITION_EVIDENCE`）；任何路径均不得绕过 `Proposed -> Active` 无证据进入 `Active`。对于 `(none) -> Proposed`（初始候选暂存），`evidence_refs` **可以（MAY）**在提案时附带或延迟至 `Proposed -> Active` 阶段补齐（未满足守卫 5 前严禁激活进入 `Active`），且候选创建记录**必须（MUST）**持久化保存守卫 1–4 的审计元数据。对于 `Proposed -> Rejected`（拒绝未激活候选），正式事实断言 `evidence_refs` 为**可选（OPTIONAL）**（拒绝未证实或无依据候选时不强制要求），但守卫 1–4（结构化 `transition_reason`、`actor`、`authority` 与 Owner I `Scope`/`Permission`）仍为强制，且若附带拒绝证据/审计材料须在终态 `Rejected` 处置记录中不可变保留。

| 生命周期迁移 | 守卫 1–4（`reason`、`actor`、`authority`、Owner I `Scope`/`Permission`） | 守卫 5（`evidence`）与审计要求 |
|---|---|---|
| `(none) -> Proposed` | **强制（REQUIRED，fail-closed）** | **可选 / 可延迟（OPTIONAL / DEFERRED）**；持久化候选创建审计记录；未通过守卫 5 前严禁激活至 `Active`。 |
| `Proposed -> Rejected` | **强制（REQUIRED，fail-closed）** | **可选（OPTIONAL）**；强制记录结构化 `transition_reason` 与终态 `Rejected` 审计处置；如附带证据则不可变保留。 |
| `Proposed -> Active`（含 `R_reinstated`） | **强制（REQUIRED，fail-closed）** | **强制（REQUIRED）**（缺失或为空返回 `MISSING_TRANSITION_EVIDENCE`）。 |
| `Active -> Superseded` | **强制（REQUIRED，fail-closed）** | **强制（REQUIRED）**（缺失或为空返回 `MISSING_TRANSITION_EVIDENCE`）。 |
| `Active -> Retracted` | **强制（REQUIRED，fail-closed）** | **强制（REQUIRED）**（缺失或为空返回 `MISSING_TRANSITION_EVIDENCE`）。 |

## 4. 替代、撤回与受治恢复语义
- **替代（`Active -> Superseded`，单写事务原子提交）：**
  - **同身份就地修订演进：** 当端点与 `relation_type` 符合 `#1106`/`#1110` 兼容规则时，替代**必须（MUST）**在 Owner D 写串行化点的**单次原子 CAS 写事务**内按严格逻辑顺序完成：(1) 以初始态 `Proposed`（`(none) -> Proposed`）创建单个新不可变后继 `R_next`（保持 `R_next.relation_id == R_prev.relation_id`，否则返回 `SUPERSESSION_IDENTITY_MISMATCH`；满足 `parent_revision_ref == R_prev.relation_revision_id`、跨越同一 `relation_id` 全部历史修订的严格单调递增 `R_next.revision == max(all_prior_revisions) + 1`（含此前曾被 `Rejected` 的 `Proposed` 修订；严禁使用 `R_prev.revision + 1`）并绑定有效 `successor_revision_ref`，否则返回 `SUPERSESSION_MISSING_SUCCESSOR`）；(2) 评估并满足**全部第 3 节五项守卫**（`reason`、`actor`、`authority`、Owner I `Scope`/`Permission` 与 `evidence`）；(3) 经 `Proposed -> Active` 激活 `R_next`（追加其 `Proposed -> Active` `RelationRevisionDisposition`）；(4) 经 `Active -> Superseded` 将 `R_prev` 转为终态 `Superseded`（为 `R_prev` 追加含指向 `R_next` 前向链接的终态 `RelationRevisionDisposition`，**不得（MUST NOT）**修改或删除 `R_prev` 的不可变载荷）；(5) 原子发布 `current_head_revision_ref = R_next`。任一步骤或第 3 节守卫失败时，整个 CAS 事务**必须（MUST）**失败关闭中止：`current_head_revision_ref` **绝不（NEVER）**指向 `Proposed` 修订，且 `R_next` **绝不（NEVER）**绕过 `Proposed -> Active`。对不兼容端点或关系类型尝试同 `relation_id` 就地替代**必须（MUST）**失败关闭（`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`）。
  - **端点合并/分裂与跨 Relation 替代（`relationships-and-provenance.md` §3）：** 当活跃 Relation 的任一端点发生 Merge 或 Split（或因端点不兼容需跨身份替代）时，所有受影响的活跃 Relation **必须（MUST）**在单次原子 CAS 事务中统一转为 **`Superseded`**（绝不使用 `Retracted` 处理端点合并/分裂导致的不兼容端点），原子将原 Relation 的 `current_head_revision_ref` 清空为 `null`，并记录指向 **1-to-N** 新建后继 `Relation` 记录与后继 Entity 端点的显式后继引用及无歧义端点到后继映射记录（明确允许 Endpoint Split 产生 **1-to-N** 多个显式后继 `Relation`）。在同一原子 CAS 事务内，每个新建后继 `Relation` 的初始修订（`revision == 1`、`parent_revision_ref == null`）**必须（MUST）**先经 `(none) -> Proposed` 初始化、满足**全部第 3 节五项守卫**并经 `Proposed -> Active` 激活后，方可原子发布该后继 `Relation` 各自唯一的 `current_head_revision_ref`（任一后继未通过第 3 节守卫则整个 CAS 事务失败关闭中止），从而同时保证单头唯一性、零 `Proposed` 头指针暴露及被替代/后继 Relation 的 `Forget` 遍历语义一致。
- **撤回（`Active -> Retracted`）与受治恢复（`#1173`）：** 撤回为 `R_prev` 追加终态 `Retracted` `RelationRevisionDisposition` 并原子将 `current_head_revision_ref` 清空为 `null`；`R_prev` **必须（MUST）**保持不可变且历史可查，保留原载荷及追加的撤回时间、actor、authority、evidence 与 reason；禁止对 `R_prev` 执行 `Retracted -> Active`（`TERMINAL_STATE_EXIT_FORBIDDEN`）。重新建立已撤回关系**必须（MUST）**创建**新的不可变修订**（`R_reinstated`，满足 `parent_revision_ref == R_prev.relation_revision_id` 与跨越同一 `relation_id` 全部历史修订的严格单调递增 `revision == max(all_prior_revisions) + 1`（含此前曾被 `Rejected` 的 `Proposed` 修订；严禁使用 `R_prev.revision + 1`）），经受治 `Proposed -> Active` 附带新证据、原因、actor 与 Owner I 授权将 `current_head_revision_ref` 更新为 `R_reinstated`，`R_prev` 及其 `Retracted` 处置记录保持不可变。

## 5. 当前与历史可见性语义
| 读接口 / 查询模式 | 允许返回的状态 | 规范语义 |
|---|---|---|
| **`read_current` / 当前图谱遍历** | **仅 `Active`** | **必须（MUST）**严格经由显式 `current_head_revision_ref` 解析（为 `null` 时返回空），并确定性排除 `Proposed`、`Rejected`、`Superseded` 与 `Retracted` 修订。 |
| **显式历史读取（`read_revision(relation_revision_id)`）** | 任意已提交状态 | **必须（MUST）**按精确 `relation_revision_id` 返回**该精确不可变 `RelationRevision`**（含 `parent_revision_ref` 与单调 `revision`）及其追加的 `RelationRevisionDisposition`——**绝不（NEVER）**静默替换为 `current_head_revision_ref`。 |
| **时点历史查询（`read_as_of(relation_id, as_of_cursor)`）** | `as_of_cursor` 生效的精确修订 | 确定性解析 `as_of_cursor` 时点生效的精确 `RelationRevisionRef` 与有效处置态，不篡改或隐藏被替代/撤回的审计历史。 |

## 6. 并发、幂等、修订固定与 Forget 交互
1. **CAS 并发与幂等：** 迁移与头指针推进在 Owner D 写串行化点基于 `expected_head_revision_ref`（或 `expected_revision_id`）、单调 `expected_revision` 与 `expected_lifecycle_state` 执行预期版本 CAS；过期预期或并发冲突**必须（MUST）**失败关闭（`CONCURRENT_TRANSITION_CONFLICT`），相同幂等键与载荷的重试返回已记录结果且不重复建版或追加处置记录。
2. **精确修订固定（`MemoryVersion`、`Evidence`、`Provenance`）：** **必须（MUST）**固定精确不可变 `RelationRevisionRef`（依 `#1159`、`#1120`），绝不复用裸 `RelationRef` 或可变 `current_head_revision_ref`（仅允许在独立显式命名的当前头字段中用于实时读取）；后续替代或撤回**不得（MUST NOT）**回溯改写历史固定快照。
3. **`Forget` 依赖遍历：** Owner D 的 `Forget`/`ForgetFence` 遍历**必须（MUST）**按 Owner I Forget 策略覆盖 Relation 全部修订（含 `Superseded` 与 `Retracted`）；已遗忘修订在当前与历史读取中**必须（MUST）**失败关闭。

## 7. 确定性拒绝码与强制红灯一致性用例
- **拒绝码目录（全部 fail-closed）：** `TERMINAL_STATE_EXIT_FORBIDDEN`（从 `Superseded`/`Retracted`/`Rejected` 迁出，含 `Retracted -> Active`）；`INVALID_LIFECYCLE_TRANSITION`（不在第 2 节允许清单）；`MISSING_TRANSITION_REASON`；`MISSING_TRANSITION_ACTOR`；`INSUFFICIENT_TRANSITION_AUTHORITY`；`AUTHORIZATION_SCOPE_DENIED`（Owner I 写点拒权）；`MISSING_TRANSITION_EVIDENCE`；`SUPERSESSION_MISSING_SUCCESSOR`；`SUPERSESSION_IDENTITY_MISMATCH`；`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`；`CONCURRENT_TRANSITION_CONFLICT`（CAS 冲突）。
- **强制对抗红灯用例：** 任何声称 Issue `#1163` 达 `IMPL-VERIFIED` 的后续实现**必须（MUST）**至少通过：
| 测试套件 / 用例 ID | 测试场景 | 预期结果 |
|---|---|---|
| `relation_transition_rejects_terminal_state_exit` | 对终态修订尝试 `Superseded -> Active`、`Retracted -> Active`、`Retracted -> Superseded`、`Rejected -> Active`。 | 返回 `TERMINAL_STATE_EXIT_FORBIDDEN` 失败关闭；历史修订不变。 |
| `read_current_excludes_superseded_and_retracted` | 写入 `Proposed`/`Active`/`Rejected`/`Superseded`/`Retracted` 并调用 `read_current` 与当前遍历。 | **仅**返回 `Active`；非 `Active` 返回 0 条。 |
| `historical_read_returns_exact_revision_without_substitution` | 新修订成为 `Active` 后调用 `read_revision(R_superseded)` 与 `read_revision(R_retracted)`。 | 返回对应精确历史修订与终态处置；绝不静默替换为 `Active`。 |
| `transition_without_reason_rejected_as_deletion` | 以空/null `transition_reason` 尝试 `Active -> Retracted` 或 `Active -> Superseded`。 | 返回 `MISSING_TRANSITION_REASON` 失败关闭；状态不变。 |
| `transition_without_actor_rejected` | 缺失或无法验证 `actor_ref` 时尝试 `Proposed -> Active`、`Active -> Superseded` 或 `Active -> Retracted`。 | 返回 `MISSING_TRANSITION_ACTOR` 失败关闭；修订状态与 `current_head_revision_ref` 不变。 |
| `transition_with_insufficient_authority_rejected` | 持有已认证 `actor_ref` 但缺乏对应迁移类型权限（`authority_ref` 不足）时尝试生命周期迁移。 | 返回 `INSUFFICIENT_TRANSITION_AUTHORITY` 失败关闭；修订状态与处置日志不变。 |
| `transition_denied_by_owner_i_scope_policy` | 在 Owner D 写串行化点校验 Owner I `Scope`/`Permission` 授权失败（含过期读缓存权限）时尝试迁移。 | 返回 `AUTHORIZATION_SCOPE_DENIED` 失败关闭；修订状态与 `current_head_revision_ref` 不变。 |
| `transition_without_evidence_rejected` | 缺失或为空 `evidence_refs` 时尝试 `Proposed -> Active`、`Active -> Superseded`、`Active -> Retracted` 或 `R_reinstated` 激活。 | 返回 `MISSING_TRANSITION_EVIDENCE` 失败关闭；无修订进入 `Active`。 |
| `supersession_without_successor_or_mismatched_endpoints_rejected` | 缺失后继引用、`relation_id` 不匹配或端点不兼容时尝试 `Active -> Superseded`。 | 分别返回 `SUPERSESSION_MISSING_SUCCESSOR` / `SUPERSESSION_IDENTITY_MISMATCH` / `SUPERSESSION_INCOMPATIBLE_ENDPOINTS` 失败关闭。 |
| `reinstatement_creates_new_revision_preserving_retracted_predecessor` | 在此前已有 `Rejected` `Proposed` 修订后，依 `#1173` 通过受治新修订恢复已撤回关系。 | 创建 `revision == max(all_prior_revisions) + 1`（不与 `Rejected` 修订冲突）且带血缘链接的新 `Active` 修订；原 `Retracted` 修订保持不可变与 `Retracted`。 |
| `relation_revision_rejects_stale_expected_head` | 使用过期的 `expected_head_revision_ref` 或过期单调 `expected_revision` 尝试替代/撤回或推进头指针。 | 返回 `CONCURRENT_TRANSITION_CONFLICT` 失败关闭；`current_head_revision_ref` 与处置日志不变。 |
| `direct_none_to_active_bypass_rejected` | 绕过 `Proposed` 及第 3 节证据守卫直接尝试 `(none) -> Active`。 | 返回 `INVALID_LIFECYCLE_TRANSITION` 失败关闭；无修订进入 `Active`。 |
| `aggregate_projection_follows_latest_authoritative_lineage_head` | 执行 `Active(R1) -> Superseded(R1->R2) -> Active(R2) -> Retracted(R2)`；并测试从未 `Active` 且全部 `Proposed` 候选均转为 `Rejected` 的 `relation_id`。 | 前者投影为 `Relation.lifecycle_state == retracted`（非 `superseded`）且 `current_head_revision_ref == null`；后者不物化 `Relation.lifecycle_state` 聚合投影（绝不输出 `retracted`），仅保留修订级 `Rejected` 审计记录。 |
| `guard_matrix_enforces_universal_guards_and_scoped_evidence` | 在满足守卫 1–4 且 `evidence_refs` 为空时执行 `(none) -> Proposed` 与 `Proposed -> Rejected`，随后分别缺失 `transition_reason`/`actor`/`authority`/Owner I 授权重试，并在无 `evidence_refs` 时尝试 `Proposed -> Active`。 | 满足守卫 1–4 且 `evidence_refs` 为空的 `(none) -> Proposed` 与 `Proposed -> Rejected` 成功并保留不可变审计处置；任一守卫 1–4 缺失均返回对应确定性拒绝码失败关闭；无 `evidence_refs` 的 `Proposed -> Active` 返回 `MISSING_TRANSITION_EVIDENCE` 失败关闭。 |
