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
      last_verification_note: "记录 Issue #1163 Owner 裁决（2026-11-25）并与 #1159 D-1 对齐的 SPEC-DEFINED 规范契约；未授权任何运行时代码变更。"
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
Source revision: `be372ee3602fa70f2a8fa157e9813f19878a28a3`
**适用范围与状态：** Issue `#1163`（`SPEC-DEFINED`，记录 2026-11-25 Owner 裁决；不授权运行时代码改动，亦不声称 `IMPL-VERIFIED`）。将 Owner B 生命周期枚举（`02-domain-model/core-entities.md` §7、`relationships-and-provenance.md` §3）、`#1159` Owner 裁决 D-1 不可变修订身份（`RelationRef`、`RelationRevision` / `RelationRevisionRef`、`parent_revision_ref`、单调递增 `revision` 与 `current_head_revision_ref`）以及 Owner D 分支提案（`entity-and-relationship-manager.md` §7）收敛为**统一的基于不可变修订的状态机**：每次生命周期或语义变更均追加新的不可变 `RelationRevision`（严禁原地修改既有 `RelationRevision` 载荷），并将可审计迁移元数据记录于独立的仅追加 `RelationRevisionDisposition` 载体。跨身份端点合并/分裂谱系表示与权威提交/历史机制仍处于 `B-P2-XO-03` 下的 **`PENDING CROSS-OWNER DECISION`**（Owner D 会同 Owner B；见 `02-domain-model/domain-extension-boundary.md`、`02-domain-model/phase-2-domain-extension.md`），且 Issue `#1173` 恢复规则仅适用于 `Claim`（`ClaimRef`/`ClaimRevision`），不适用于 `Relation`。

## 1. 跨 Owner 权责边界
| Owner | 权威职责 | 明确非职责 |
|---|---|---|
| **Owner B (`domain-model`)** | 负责 Relation 生命周期分类、允许/禁止迁移规则、前置守卫谓词、领域侧替代与撤回语义及当前与历史可见性语义。 | 不决定图谱检索排序（Owner F）、存储 DDL/索引或权威提交/历史机制（Owner D；含处于 `PENDING CROSS-OWNER DECISION` 的 `B-P2-XO-03`）或授权/Forget 策略（Owner I）。 |
| **Owner D (`memory-brain`)** | 负责权威写串行化、修订提交机制、CAS 并发与幂等执行、历史修订查询、`Forget`/`ForgetFence` 依赖遍历，并（依 `B-P2-XO-03` 会同 Owner B，`PENDING CROSS-OWNER DECISION`）负责跨身份端点合并/分裂谱系的权威提交/历史机制。 | 不重定义生命周期迁移规则，亦不削弱 Owner I 授权校验。 |
| **Owner I (`security-policy`)** | 负责 `Scope`/`Permission` 授权策略、操作者权限校验与 `Forget` 策略。 | 不重定义领域模型状态分类。 |
| **Owner F (`memory-retrieval`)** | 消费 `read_current` 与显式历史修订读取接口以执行图谱检索与排序。 | **不得（MUST NOT）**在当前图谱遍历中暴露 `Superseded`、`Retracted`、`Proposed` 或 `Rejected` 修订。 |

## 2. 统一 Relation 生命周期状态机
依 `#1159` Owner 裁决 D-1（第 1–4 项：稳定身份 + 不可变修订、拆分、谱系、锚定），每个 Relation 明确拆分为稳定身份（`RelationRef` / `relation_id`、`relation_type`、`scope_refs`）、不可变修订记录（`RelationRevision` / `RelationRevisionRef`，携带 `relation_revision_id`、`relation_id`、`parent_revision_ref`——仅初始修订 `revision == 1` 为 `null`，同一 `RelationRef` 线性链上所有后续语义或生命周期修订均**必须（REQUIRED）**指向直接前驱 `RelationRevisionRef`——严格单调递增整数 `revision` `1, 2, ...` 以及不可变 `lifecycle_state`）与显式 `current_head_revision_ref` 指针（与裸 `RelationRef` 分离，严格追踪该 `RelationRef` 线性链上**最新已提交的 `RelationRevisionRef` 与单调递增 `revision`**——撤回或替代时**绝不（NEVER）**清空为 `null`，仅在尚未提交任何修订前为 `null`）。`RelationRevision` 载荷字节**不得（MUST NOT）**原地修改：**每一次**语义或生命周期状态变更（`(none) -> Proposed`、`Proposed -> Active`、`Proposed -> Rejected`、`Active -> Superseded`、`Active -> Retracted`）均**必须（MUST）**追加新的不可变 `RelationRevision`，并通过 `parent_revision_ref` 链接到同一 `RelationRef` 链上的直接前驱修订。每次生命周期迁移同时持久化一条仅追加 `RelationRevisionDisposition` 审计记录（含 `disposition_id`、`relation_revision_id`、`from_state`、`to_state`、`transition_reason`、`actor_ref`、`authority_ref`、`evidence_refs`、仅用于同 `relation_id` 线性演进的可选 `successor_revision_ref` 与 `recorded_at`）。每个 `RelationRevision` 携带下述闭集中的唯一 `lifecycle_state`：
| 状态 | 含义 | 是否修订终态？ | `read_current` 可见？ |
|---|---|---|---|
| `Proposed` | 等待激活或拒绝的候选 Relation 修订。 | 否 | 否 |
| `Active` | 已权威提交、当前生效提供服务的 Relation 修订。 | 否 | **是（唯一状态）** |
| `Rejected` | 激活前被拒绝的 `Proposed` 候选修订所对应的终态。 | **是** | 否 |
| `Superseded` | 原 `Active` 修订被同一 `relation_id` 受治后继修订替代，或因端点合并/分裂依 `02-domain-model/relationships-and-provenance.md` §3 转为 `Superseded` 时追加的终态修订（跨身份谱系/提交机制仍处于 `B-P2-XO-03` 下的 `PENDING CROSS-OWNER DECISION`）。 | **是** | 否 |
| `Retracted` | 原 `Active` 修订从当前真值撤回时追加的终态生命周期修订，完整保留撤回原因、证据与谱系历史。 | **是** | 否 |
- **规范派生投影与枚举序列化映射（`core-entities.md` §7）：** `02-domain-model/core-entities.md` §7 中的 `Relation.lifecycle_state` 是由权威 `RelationRevision` 链头（`current_head_revision_ref`）及其 `RelationRevisionDisposition` 审计记录确定性计算出的**只读派生投影（read-only derived projection）**（绝不独立修改）。其 4 值基线存储/线缆枚举与下述 PascalCase 规范生命周期状态严格 1:1 映射；依 Issue `#1163` Owner 裁决（2026-11-25），`Rejected` 被规范限定为修订/处置层终态，仅用于激活前被拒绝的 `Proposed` 候选修订，**不得（MUST NOT）**作为 `Relation.lifecycle_state` 输出给 `read_current` 或受 `core-entities.md` §7 四值基线枚举约束的消费方（后续如更新 `core-entities.md` §7 枚举表，须由本契约范围之外的独立协调工作项完成）：
  | 规范态（PascalCase） | `core-entities.md` §7 存储/线缆枚举（小写） | 投影范围 |
  |---|---|---|
  | `Proposed` | `proposed` | 派生 `Relation.lifecycle_state` |
  | `Active` | `active` | 派生 `Relation.lifecycle_state`（`read_current` 唯一状态） |
  | `Superseded` | `superseded` | 派生 `Relation.lifecycle_state` |
  | `Retracted` | `retracted` | 派生 `Relation.lifecycle_state` |
- **Relation 级确定性聚合投影规则（基于权威谱系头，封闭于 `core-entities.md` §7 四值枚举）：** `Relation.lifecycle_state` **必须（MUST）**由 `current_head_revision_ref` 与可验证修订谱系确定性推导（绝不朴素扫描历史上是否存在 `Superseded` 修订，撤回或替代时绝不清空 `current_head_revision_ref` 为 `null`，且绝不将从未 `Active`、全部 `Rejected` 的候选集合投影为 `retracted`，以严格保持 `Retracted` 仅表示“曾为 `Active` 后撤回”的不变量）：
  1. 若 `current_head_revision_ref` 解析到的 `RelationRevision` 满足 `lifecycle_state == Active` -> `Relation.lifecycle_state = active`（`read_current` 唯一可见状态）；
  2. 否则若存在未决 `Proposed` 候选修订（且未被后续权威 `Active`/`Retracted`/`Superseded` 链头关闭）-> `Relation.lifecycle_state = proposed`（`read_current` 排除）；
  3. 否则若存在可验证的历史权威谱系，严格按**最新已提交谱系头修订（`current_head_revision_ref`）**的 `lifecycle_state` 投影：若该链头修订为 `Retracted`（例如 `Active(R1) -> Superseded(R2) -> Active(R3) -> Retracted(R4)`，其中 `current_head_revision_ref == R4`）-> `Relation.lifecycle_state = retracted`（`read_current` 排除）；若该链头修订为 `Superseded`（例如跨实体合并/分裂/替换中以终态 `Superseded` 修订 `R_sup` 作为 `current_head_revision_ref`）-> `Relation.lifecycle_state = superseded`（`read_current` 排除）；
  4. 否则（历史上从未存在 `Active` / 权威链头，且所有候选修订均已进入 `Rejected` 且无未决 `Proposed`）-> **不得物化（do NOT materialize）** `Relation.lifecycle_state` 聚合投影记录（候选集合退出生效/物化 Relation 视图，保留修订级不可变 `Rejected` 修订与 `RelationRevisionDisposition` 审计历史，严禁输出 `retracted`，亦不扩展 `core-entities.md` §7 四值基线枚举）。
- **允许的单修订迁移（穷举，依 `#1163` Owner 裁决）：** (1) `(none) -> Proposed`（任何新不可变 `RelationRevision` 的创建，包括初始候选创建或同身份替代中以 `parent_revision_ref == R_superseded.relation_revision_id` 链入的后继修订 `R_next`）；(2) `Proposed -> Active`；(3) `Proposed -> Rejected`；(4) `Active -> Superseded`；(5) `Active -> Retracted`。
- **禁止的迁移（MUST fail closed）：** 禁止直接 `(none) -> Active` 旁路（`INVALID_LIFECYCLE_TRANSITION`；包括初始创建与同身份 `Supersede` 后继 `R_next` 在内的每一条新追加修订，均必须先经 `(none) -> Proposed` 进入 `Proposed` 并通过第 3 节全部守卫完成 `Proposed -> Active`，方可由 `read_current` 暴露）；禁止对既有终态 `RelationRevision` 执行任何原地状态修改或终态逃逸（`Superseded -> *`、`Retracted -> *`、`Rejected -> *`，必须以 `TERMINAL_STATE_EXIT_FORBIDDEN` fail-closed 拒绝——注：依第 4 节在同 `RelationRef` 链上紧随 `R_superseded` 追加新不可变 `R_next` 是以 `(none) -> Proposed` 创建全新修订，绝不修改或离开 `R_superseded`）；禁止任何 `Retracted -> Active` 恢复迁移（`TERMINAL_STATE_EXIT_FORBIDDEN`；Issue `#1173` 恢复规则仅适用于 `Claim` / `ClaimRef` / `ClaimRevision`，本契约不为 `Relation` 定义恢复规则）；禁止逆向或跳跃迁移（`Active -> Proposed`、`Active -> Rejected`、`Proposed -> Superseded`、`Proposed -> Retracted`）。

## 3. 强制迁移前置守卫
每次生命周期迁移均**必须（MUST）**在 Owner D 写串行化点按下列显式迁移适用矩阵原子校验 5 项规范守卫：
1. **非空 `reason`（全域强制 — 全部 5 类迁移）：** 必须提供结构化非空 `transition_reason`；缺失或为空视同未授权静默删除，必须拒绝（`MISSING_TRANSITION_REASON`）。
2. **已认证 `actor`（全域强制 — 全部 5 类迁移）：** 必须具备标识发起主体的可验证 `ActorRef`（`MISSING_TRANSITION_ACTOR`）。
3. **迁移 `authority`（全域强制 — 全部 5 类迁移）：** 操作者必须持有该特定迁移类别的显式权限凭证（`INSUFFICIENT_TRANSITION_AUTHORITY`）。
4. **Owner I `Scope`/`Permission` 校验（全域强制 — 全部 5 类迁移）：** 必须在写串行化点针对权威 `ScopeRef` 与目标操作实时验证 Owner I 授权（严禁复用历史读缓存结果）（`AUTHORIZATION_SCOPE_DENIED`）。
5. **守卫 `evidence`（按迁移类别分域约束）：** 所有断言或撤回权威事实的迁移（`Proposed -> Active`、`Active -> Superseded`、`Active -> Retracted`）必须依 `02-domain-model/relationships-and-provenance.md` 附带出处/证据（`MISSING_TRANSITION_EVIDENCE`）；任何路径均不得绕过 `Proposed -> Active` 在无证据条件下进入 `Active`。对于 `(none) -> Proposed`（初始候选暂存），`evidence_refs` 可在提案时附带或延后至 `Proposed -> Active` 时补齐（守卫 5 满足前严格阻断激活），且提案创建记录必须保留守卫 1–4 审计元数据。对于 `Proposed -> Rejected`（拒绝未激活候选），正式事实断言 `evidence_refs` 为可选（拒绝未验证或无支撑候选时不强制要求），但守卫 1–4（`transition_reason`、`actor`、`authority` 与 Owner I `Scope`/`Permission`）仍为强制，且任何附带的拒绝证据/审计元数据均不可变保存于终态 `Rejected` 修订与 `RelationRevisionDisposition` 中。

| 迁移类别 | 守卫 1–4（`reason`、`actor`、`authority`、Owner I `Scope`/`Permission`） | 守卫 5（`evidence`）与审计要求 |
|---|---|---|
| `(none) -> Proposed` | **强制（fail-closed）** | 暂存阶段**可选/可延后**；须持久化候选创建修订与审计记录；守卫 5 通过前阻断激活为 `Active`。 |
| `Proposed -> Rejected` | **强制（fail-closed）** | **可选**；须记录结构化 `transition_reason` 与终态 `Rejected` 修订及审计处置；任何附带证据均不可变留存。 |
| `Proposed -> Active` | **强制（fail-closed）** | **强制**（缺失或为空返 `MISSING_TRANSITION_EVIDENCE`）。 |
| `Active -> Superseded` | **强制（fail-closed）** | **强制**（缺失或为空返 `MISSING_TRANSITION_EVIDENCE`）。 |
| `Active -> Retracted` | **强制（fail-closed）** | **强制**（缺失或为空返 `MISSING_TRANSITION_EVIDENCE`）。 |

## 4. 替代与撤回语义
- **替代（`Active -> Superseded`，与 `#1159` Owner 裁决 D-1 第 1–4 项对齐）：**
  - **同身份修订演进：** 当端点与 `relation_type` 依 `#1106`/`#1110` 保持兼容时，替代在 Owner D 写串行化点按严格逻辑顺序执行：(1) 校验 `expected_head_revision_ref == R_prev.relation_revision_id` 与单调 `expected_revision`；(2) 追加新的不可变终态 `Superseded` `RelationRevision` `R_superseded`（`R_superseded.relation_id == R_prev.relation_id`、`parent_revision_ref == R_prev.relation_revision_id`、`revision == max(all_prior_revisions) + 1`——跨同一 `relation_id` 全部历史修订含已 `Rejected` 候选、`lifecycle_state = Superseded`），并写入 `Active -> Superseded` `RelationRevisionDisposition` 记录前向 `successor_revision_ref = R_next`（`SUPERSESSION_MISSING_SUCCESSOR`），保持 `R_prev` 逐字节不可变；(3) 依第 2 节通过 `(none) -> Proposed` 追加全新不可变后继 `RelationRevision` `R_next`（`R_next.relation_id == R_prev.relation_id`，不匹配返 `SUPERSESSION_IDENTITY_MISMATCH`；`parent_revision_ref == R_superseded.relation_revision_id`；严格单调 `revision == R_superseded.revision + 1`；保持 `R_superseded` 在谱系历史中不可变且不对其进行任何原地修改或终态逃逸），校验并通过**第 3 节全部 5 项守卫**（`reason`、`actor`、`authority`、Owner I `Scope`/`Permission` 与 `evidence`），经 `Proposed -> Active` 激活 `R_next`（记录其不可变 `Active` `RelationRevision` 与 `RelationRevisionDisposition`）；(4) 推进 `current_head_revision_ref = R_next`。若任一步骤或第 3 节守卫失败，迁移必须 fail-closed 中止：`current_head_revision_ref` 保持 `R_prev`，`read_current` 绝不暴露 `Proposed` 修订，且 `R_next` 绝不绕过 `Proposed -> Active`。对不兼容端点或关系类型尝试同 `relation_id` 替代必须 fail-closed（`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`）。
  - **端点合并/分裂领域边界（`relationships-and-provenance.md` §3 与 `B-P2-XO-03` — `PENDING CROSS-OWNER DECISION`）：** 依 `02-domain-model/relationships-and-provenance.md` §3，Owner B 仅冻结**领域侧语义**：当任一 `Active` Relation 的端点发生合并或分裂时，受影响的生效 Relation 迁移为 **`Superseded`**（严禁静默原地改写，且端点合并/分裂不使用 `Retracted`），而端点退役时受影响 Relation 迁移为 `Retracted`。由于 `parent_revision_ref` 严格链接同一 `RelationRef` 线性链内的连续修订，跨身份端点合并/分裂的谱系记录、类型化引用迁移与权威提交/历史机制（含任何跨 Relation 原子提交协议）均处于 **`B-P2-XO-03`** 下的 **`PENDING CROSS-OWNER DECISION`**（Owner D 会同 Owner B；见 `02-domain-model/domain-extension-boundary.md`、`02-domain-model/phase-2-domain-extension.md`），本 Owner B 契约不对其单方面冻结。
- **撤回（`Active -> Retracted`，与 `#1159` Owner 裁决 D-1 第 1–4 项对齐）：** 撤回在 Owner D 写串行化点追加**新的不可变生命周期 `RelationRevision` `R_retracted`**（`R_retracted.relation_id == R_prev.relation_id`、`parent_revision_ref == R_prev.relation_revision_id`、严格单调 `revision == max(all_prior_revisions) + 1`、`lifecycle_state = Retracted`），伴随写入 `Active -> Retracted` `RelationRevisionDisposition` 审计记录（撤回时间戳、操作者、权限、证据与原因），并推进 `current_head_revision_ref = R_retracted`（**绝不**清空 `current_head_revision_ref` 为 `null`，亦**绝不**修改 `R_prev`）。因 `R_retracted.lifecycle_state == Retracted`，`read_current` 确定性返回空，而 `read_revision(R_prev)` 与 `read_revision(R_retracted)` 可精确重建撤回前后两个状态。严禁对已撤回修订执行任何 `Retracted -> Active` 或 `Retracted -> *` 迁移（`TERMINAL_STATE_EXIT_FORBIDDEN`）。Issue `#1173` 的恢复规则（`reinstatement_creates_revision_under_original_claim_ref`）仅适用于 `Claim`（`ClaimRef`/`ClaimRevision`），本契约不为 `Relation` 定义恢复规则。

## 5. 当前与历史可见性语义
| 读取 API / 查询模式 | 允许返回的状态 | 规范语义 |
|---|---|---|
| **`read_current` / 当前图谱遍历** | **仅 `Active`** | 必须解析 `current_head_revision_ref` 且**当且仅当**其不可变 `lifecycle_state == Active` 时返回（当 `current_head_revision_ref` 为 `null` 或指向 `Proposed`、`Rejected`、`Superseded`、`Retracted` 时确定性返回空），严格排除所有非 `Active` 修订。 |
| **显式历史读取（`read_revision(relation_revision_id)`）** | 任意已提交状态（受 Owner I 授权约束） | 必须先针对权威 `ScopeRef` 强制执行 Owner I `Scope`/`Permission` 授权校验（权限缺失、不足、撤销或无法判定时必须以 `AUTHORIZATION_SCOPE_DENIED` fail-closed 拒绝，绝不绕过授权），通过后接收精确 `relation_revision_id` 并返回**该精确不可变 `RelationRevision`**（含 `parent_revision_ref`、单调 `revision` 与 `lifecycle_state`）及其关联 `RelationRevisionDisposition`——绝不静默替换为 `current_head_revision_ref`。 |
| **时点历史查询（`read_as_of(relation_id, as_of_cursor)`）** | `as_of_cursor` 时刻的精确修订（受 Owner I 授权约束） | 必须先针对权威 `ScopeRef` 强制执行 Owner I `Scope`/`Permission` 授权校验（权限缺失、不足、撤销或无法判定时必须以 `AUTHORIZATION_SCOPE_DENIED` fail-closed 拒绝，绝不绕过授权），随后在 `as_of_cursor` 时点确定性解析精确 `RelationRevisionRef`、`lifecycle_state` 与处置态，不修改亦不隐藏替代/撤回审计历史。 |

- **历史读取强制授权门禁（Owner I Fail-Closed 同等严格度）：** `read_revision(relation_revision_id)` 与 `read_as_of(relation_id, as_of_cursor)` 在返回任何修订或处置记录之前，均必须针对权威 `ScopeRef` 执行与 `read_current` 同等严格的 Owner I `Scope`/`Permission` 授权校验；未授权或权限无法判定的历史读取必须以 `AUTHORIZATION_SCOPE_DENIED` fail-closed 拒绝，绝不得绕过作用域/权限校验或泄露未授权历史修订。

## 6. 并发、幂等、锚定与 Forget 交互
1. **CAS 并发与幂等：** 迁移与链头推进在 Owner D 写串行化点基于 `expected_head_revision_ref`（或 `expected_revision_id`）、单调 `expected_revision` 与 `expected_lifecycle_state` 执行期望版本 CAS；陈旧期望或并发冲突必须 fail-closed（`CONCURRENT_TRANSITION_CONFLICT`），相同幂等键与载荷的重试返回已记录结果而不重复生成修订或处置记录。
2. **精确修订锚定（`MemoryVersion`、`Evidence`、`Provenance`）：** 必须锚定精确不可变 `RelationRevisionRef`（依 `#1159` Owner 裁决 D-1 第 4 项与 `#1120`），绝不锚定裸 `RelationRef` 或可变 `current_head_revision_ref`（后者仅允许出现在面向实时读取的显式独立当前头字段）；后续替代或撤回不得回溯改写历史锚点。
3. **`Forget` 与出处依赖遍历：** Owner D 的 `Forget`/`ForgetFence` 与 Provenance 遍历必须覆盖全部 `RelationRevision` 记录（含 `Superseded` 与 `Retracted` 生命周期修订，依 `#1159` Owner 裁决 D-1 与 Owner I Forget 策略）；被遗忘的修订在当前与历史读取中均必须 fail-closed。

## 7. 确定性拒绝码与强制对抗性红测用例
- **拒绝码（全部 fail-closed）：** `TERMINAL_STATE_EXIT_FORBIDDEN`（终态逃逸，含 `Retracted -> Active`）；`INVALID_LIFECYCLE_TRANSITION`（不在第 2 节允许列表）；`MISSING_TRANSITION_REASON`；`MISSING_TRANSITION_ACTOR`；`INSUFFICIENT_TRANSITION_AUTHORITY`；`AUTHORIZATION_SCOPE_DENIED`（Owner I 写入点或当前/历史读取授权拒权）；`MISSING_TRANSITION_EVIDENCE`；`SUPERSESSION_MISSING_SUCCESSOR`；`SUPERSESSION_IDENTITY_MISMATCH`；`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`；`CONCURRENT_TRANSITION_CONFLICT`（CAS 失配）。
- **强制对抗性红测用例：** 未来任何声称完成 Issue `#1163` `IMPL-VERIFIED` 的实现至少必须通过下表用例：
| 用例套件 / ID | 测试场景 | 预期结果 |
|---|---|---|
| `relation_transition_rejects_terminal_state_exit` | 尝试原地执行 `Superseded -> Active`、`Retracted -> Active`、`Retracted -> Superseded`、`Rejected -> Active`。 | fail-closed 返回 `TERMINAL_STATE_EXIT_FORBIDDEN`；修订与 `current_head_revision_ref` 不变。 |
| `read_current_excludes_superseded_and_retracted` | 构造 `Proposed`/`Active`/`Rejected`/`Superseded`/`Retracted` 链头修订并调用 `read_current` 与当前遍历。 | **仅**返回 `Active` 链头修订；即使 `current_head_revision_ref` 指向 `Retracted` 或 `Superseded` 亦零非 `Active` 行泄露。 |
| `historical_read_returns_exact_revision_without_substitution` | 新修订变为 `Active` 后调用 `read_revision(R_prev)`、`read_revision(R_superseded)` 与 `read_revision(R_retracted)`。 | 返回各精确不可变历史修订及其 `lifecycle_state` 与处置记录；绝不替换为 `Active`。 |
| `transition_without_reason_rejected_as_deletion` | 以空/null `transition_reason` 尝试 `Active -> Retracted` 或 `Active -> Superseded`。 | fail-closed 返回 `MISSING_TRANSITION_REASON`；状态不变。 |
| `transition_without_actor_rejected` | 缺失或无法验证 `actor_ref` 时尝试 `Proposed -> Active`、`Active -> Superseded` 或 `Active -> Retracted`。 | fail-closed 返回 `MISSING_TRANSITION_ACTOR`；修订状态与 `current_head_revision_ref` 不变。 |
| `transition_with_insufficient_authority_rejected` | 已认证 `actor_ref` 缺少目标迁移类别所需 `authority_ref` 时尝试迁移。 | fail-closed 返回 `INSUFFICIENT_TRANSITION_AUTHORITY`；修订状态与处置日志不变。 |
| `transition_denied_by_owner_i_scope_policy` | Owner I `Scope`/`Permission` 在 Owner D 写串行化点拒权（含陈旧读缓存场景）。 | fail-closed 返回 `AUTHORIZATION_SCOPE_DENIED`；修订状态与 `current_head_revision_ref` 不变。 |
| `historical_read_denied_by_owner_i_scope_policy` | 在 Owner I `Scope`/`Permission` 缺失、不足、撤销或无法判定时调用 `read_revision(relation_revision_id)` 与 `read_as_of(relation_id, as_of_cursor)`。 | fail-closed 返回 `AUTHORIZATION_SCOPE_DENIED`；零未授权历史修订或处置数据泄露。 |
| `transition_without_evidence_rejected` | 缺失或空 `evidence_refs` 时尝试 `Proposed -> Active`、`Active -> Superseded` 或 `Active -> Retracted`。 | fail-closed 返回 `MISSING_TRANSITION_EVIDENCE`；无任何修订进入 `Active`。 |
| `supersession_without_successor_or_mismatched_endpoints_rejected` | 缺失后继引用、`relation_id` 不匹配或端点不兼容时尝试 `Active -> Superseded`。 | fail-closed 返回 `SUPERSESSION_MISSING_SUCCESSOR` / `SUPERSESSION_IDENTITY_MISMATCH` / `SUPERSESSION_INCOMPATIBLE_ENDPOINTS`。 |
| `relation_revision_rejects_stale_expected_head` | 以陈旧 `expected_head_revision_ref` 或陈旧单调 `expected_revision` 尝试替代/撤回或推进头指针。 | fail-closed 返回 `CONCURRENT_TRANSITION_CONFLICT`；`current_head_revision_ref` 与处置日志不变。 |
| `direct_none_to_active_bypass_rejected` | 绕过 `Proposed` 及第 3 节守卫（含证据）直接尝试 `(none) -> Active`。 | fail-closed 返回 `INVALID_LIFECYCLE_TRANSITION`；无任何修订进入 `Active`。 |
| `aggregate_projection_follows_latest_authoritative_lineage_head` | 执行 `Active(R1) -> Superseded(R2) -> Active(R3) -> Retracted(R4)`；并测试从未 `Active` 且所有 `Proposed` 候选均进入 `Rejected` 的 `relation_id`。 | 第一场景推进 `current_head_revision_ref == R4`、投影 `Relation.lifecycle_state == retracted`（非 `superseded`）且 `read_current` 返回空；第二场景不物化 `Relation.lifecycle_state`（绝不为 `retracted`）同时保留不可变 `Rejected` 修订与处置审计记录。 |
| `guard_matrix_enforces_universal_guards_and_scoped_evidence` | 在守卫 1–4 完备且 `evidence_refs` 为空时执行 `(none) -> Proposed` 与 `Proposed -> Rejected`，随后分别缺省 `transition_reason`/`actor`/`authority`/Owner I 作用域重试，并在无 `evidence_refs` 时尝试 `Proposed -> Active`。 | 守卫 1–4 完备且空 `evidence_refs` 时 `(none) -> Proposed` 与 `Proposed -> Rejected` 成功（落盘不可变修订与审计处置）；任一守卫 1–4 缺失按对应确定性错误码 fail-closed；无 `evidence_refs` 尝试 `Proposed -> Active` 必返 `MISSING_TRANSITION_EVIDENCE`。 |
