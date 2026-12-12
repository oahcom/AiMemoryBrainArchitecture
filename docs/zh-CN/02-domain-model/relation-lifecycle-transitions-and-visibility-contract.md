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
Source revision: `17c99dc47c3cbf33f9ed43a68422b3d0120be8ef`
**适用范围与状态：** Issue `#1163`（`SPEC-DEFINED`，记录 2026-11-25 Owner 裁决；不授权运行时代码改动，亦不声称 `IMPL-VERIFIED`）。将 Owner B 生命周期枚举（`02-domain-model/core-entities.md` §7、`relationships-and-provenance.md` §3）、`#1159` D-1 不可变修订身份、`#1173` 受治恢复与 Owner D 分支提案（`entity-and-relationship-manager.md` §7）收敛为**统一的基于不可变修订的状态机**，每个 Relation 具有稳定 `relation_id` 与不可变 `relation_revision_id` 载荷（严禁原地修改）。

## 1. 跨 Owner 权责边界
| Owner | 权威职责 | 明确非职责 |
|---|---|---|
| **Owner B (`domain-model`)** | 负责 Relation 生命周期分类、允许/禁止迁移规则、前置守卫谓词、替代/撤回/恢复语义及当前与历史可见性语义。 | 不决定图谱检索排序（Owner F）、存储 DDL/索引（Owner D）或授权/Forget 策略（Owner I）。 |
| **Owner D (`memory-brain`)** | 负责权威写串行化、原子修订提交、CAS 并发与幂等执行、历史修订查询及 `Forget`/`ForgetFence` 依赖遍历。 | 不重定义生命周期迁移规则，亦不削弱 Owner I 授权校验。 |
| **Owner I (`security-policy`)** | 负责 `Scope`/`Permission` 授权策略、操作者权限校验与 `Forget` 策略。 | 不重定义领域模型状态分类。 |
| **Owner F (`memory-retrieval`)** | 消费 `read_current` 与显式历史修订读取接口以执行图谱检索与排序。 | **不得（MUST NOT）**在当前图谱遍历中暴露 `Superseded`、`Retracted`、`Proposed` 或 `Rejected` 修订。 |

## 2. 统一 Relation 生命周期状态机
每个不可变 `RelationRevision` 仅携带闭集中的唯一 `lifecycle_state`：
| 状态 | 含义 | 是否修订终态？ | `read_current` 可见？ |
|---|---|---|---|
| `Proposed` | 等待激活或拒绝的候选 Relation 修订。 | 否 | 否 |
| `Active` | 已权威提交、当前生效提供服务的 Relation 修订。 | 否 | **是（唯一状态）** |
| `Rejected` | 激活前被拒绝的候选 Relation 修订。 | **是** | 否 |
| `Superseded` | 曾为 `Active`、已被同一 `relation_id` 受治后继修订替代的修订。 | **是** | 否 |
| `Retracted` | 曾为 `Active`、已从当前真值撤回但保留撤回原因与历史的修订。 | **是** | 否 |
- **允许的迁移（穷尽清单）：** (1) `(none) -> Proposed`（提案流程）或 `(none) -> Active`（策略允许时直接受治提交，须满足第 3 节守卫）；(2) `Proposed -> Active`；(3) `Proposed -> Rejected`；(4) `Active -> Superseded`；(5) `Active -> Retracted`。
- **禁止的迁移（必须 FAIL-CLOSED）：** 任何终态迁出（`Superseded -> *`、`Retracted -> *`、`Rejected -> *`）；直接恢复（`Retracted -> Active`，必须按第 4 节及 `#1173` 执行）；逆向/跳级迁移（`Active -> Proposed`、`Active -> Rejected`、`Proposed -> Superseded`、`Proposed -> Retracted`）。

## 3. 强制迁移前置守卫
每次生命周期迁移**必须（MUST）**在 Owner D 写串行化点原子评估，并**必须（MUST）**同时满足以下五项守卫：
1. **非空 `reason`：** 强制要求结构化非空 `transition_reason`；缺失或为空视作未授权静默删除，**必须（MUST）**拒绝（`MISSING_TRANSITION_REASON`）。
2. **已认证 `actor`：** **必须（MUST）**携带可验证的发起主体 `ActorRef`（`MISSING_TRANSITION_ACTOR`）。
3. **迁移 `authority`：** 操作者**必须（MUST）**具备对应迁移类型的显式权限（`INSUFFICIENT_TRANSITION_AUTHORITY`）。
4. **Owner I `Scope`/`Permission` 校验：** **必须（MUST）**在写串行化点针对权威 `ScopeRef` 与目标操作实时校验 Owner I 授权（不得复用早期读缓存）（`AUTHORIZATION_SCOPE_DENIED`）。
5. **必需 `evidence`：** 断言或撤回事实的迁移（`Proposed -> Active`、`Active -> Superseded`、`Active -> Retracted`）**必须（MUST）**按 `02-domain-model/relationships-and-provenance.md` 附带溯源/证据（`MISSING_TRANSITION_EVIDENCE`）。

## 4. 替代、撤回与受治恢复语义
- **替代（`Active -> Superseded`，单写事务原子提交）：** **必须（MUST）**原子提交新不可变后继 `R_next` 并绑定有效 `successor_revision_ref`（`SUPERSESSION_MISSING_SUCCESSOR`）；**必须（MUST）**保持 `R_next.relation_id == R_prev.relation_id`（`SUPERSESSION_IDENTITY_MISMATCH`）；**必须（MUST）**符合 `#1106`/`#1110` 端点与关系类型兼容规则，否则须撤回 `R_prev` 并创建独立 Relation（`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`）；**不得（MUST NOT）**修改或删除 `R_prev`，其保持 `Superseded` 历史可查并前向链接至 `R_next`。
- **撤回（`Active -> Retracted`）与受治恢复（`#1173`）：** 撤回对 `R_prev` 为终态，`R_prev` **必须（MUST）**保留原载荷、撤回时间、actor、authority、evidence 与 reason 供显式历史查询；禁止对 `R_prev` 执行 `Retracted -> Active`（`TERMINAL_STATE_EXIT_FORBIDDEN`）。重新建立已撤回关系**必须（MUST）**创建**新的不可变修订**（`R_reinstated`），附带新证据、原因、actor、Owner I 授权及指向 `R_prev` 的血缘链接，`R_prev` 保持不可变与 `Retracted`。

## 5. 当前与历史可见性语义
| 读接口 / 查询模式 | 允许返回的状态 | 规范语义 |
|---|---|---|
| **`read_current` / 当前图谱遍历** | **仅 `Active`** | **必须（MUST）**确定性排除 `Proposed`、`Rejected`、`Superseded` 与 `Retracted` 修订。 |
| **显式历史读取（`read_revision(relation_revision_id)`）** | 任意已提交状态 | **必须（MUST）**按精确 `relation_revision_id` 返回**该精确修订**及其 `lifecycle_state` 与处置态——**绝不（NEVER）**静默替换为当前 `Active`。 |
| **时点历史查询（`read_as_of(relation_id, as_of_cursor)`）** | `as_of_cursor` 生效的精确修订 | 确定性时点解析，不篡改或隐藏被替代/撤回的审计历史。 |

## 6. 并发、幂等、修订固定与 Forget 交互
1. **CAS 并发与幂等：** 迁移在 Owner D 写串行化点基于 `expected_revision_id` 与 `expected_lifecycle_state` 执行 CAS；冲突**必须（MUST）**失败关闭（`CONCURRENT_TRANSITION_CONFLICT`），相同幂等键与载荷的重试返回已记录结果且不重复建版。
2. **精确修订固定（`MemoryVersion`、`Evidence`、`Provenance`）：** **必须（MUST）**固定精确不可变 `RelationRevisionRef`（依 `#1159`、`#1120`），绝不指向可变 `relation_id` 头指针；后续替代或撤回**不得（MUST NOT）**回溯改写历史固定快照。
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
| `supersession_without_successor_or_mismatched_endpoints_rejected` | 缺失后继引用、`relation_id` 不匹配或端点不兼容时尝试 `Active -> Superseded`。 | 分别返回 `SUPERSESSION_MISSING_SUCCESSOR` / `SUPERSESSION_IDENTITY_MISMATCH` / `SUPERSESSION_INCOMPATIBLE_ENDPOINTS` 失败关闭。 |
| `reinstatement_creates_new_revision_preserving_retracted_predecessor` | 依 `#1173` 通过受治新修订恢复已撤回关系。 | 创建带血缘链接的新 `Active` 修订；原 `Retracted` 修订保持不可变与 `Retracted`。 |
