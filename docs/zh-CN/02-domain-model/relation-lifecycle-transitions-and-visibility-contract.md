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

Source revision: `a963b4f37a1149e4d4d43ea9c06fce2f45c50826`

**适用范围：** Issue `#1163`（收敛 Owner B 领域模型、`#1159` D-1 不可变 Relation 修订身份、`#1173` 受治恢复与 Owner D 分支态 Relation 生命周期提案）。

**规范状态：** `SPEC-DEFINED`（记录 2026-11-25 对 Issue `#1163` 的 Owner 裁决）。本规范不授权任何运行时代码改动，也不对任何 crate 声称 `IMPL-VERIFIED`。

## 1. 收敛范围与权责边界

### 1.1 基于 D-1（`#1159`）收敛 B 与 D 模型

在本契约之前，`02-domain-model/core-entities.md`（§7）与 `02-domain-model/relationships-and-provenance.md`（§3）虽定义了 Relation 生命周期枚举值（`proposed`、`active`、`superseded`、`retracted`），但缺少完整的状态迁移与查询服务契约；Owner D 的非主干提案（`entity-and-relationship-manager.md` §7）亦处于未合入的候选态。

依据 Issue `#1163` 的权威 Owner 裁决：

- Owner B 的 Relation 生命周期枚举与 Owner D 的分支状态机合并为**统一的基于不可变修订的状态机**。
- **`#1159`（裁决 D-1）身份模型胜出并具权威性：** 每个 Relation 拥有稳定逻辑 `relation_id` 与不可变修订对象（`relation_revision_id`），与 `Claim` 的不可变修订模型保持一致。生命周期迁移作用于不可变修订与显式后继链接，严禁原地篡改历史修订载荷。

### 1.2 跨 Owner 权责拆分

| Owner | 权威职责 | 明确非职责边界 |
|---|---|---|
| **Owner B（`domain-model`）** | 负责 Relation 生命周期状态分类、允许/禁止迁移规则、迁移守卫谓词、替代/撤回/恢复语义及当前与历史可见性语义。 | 不裁决图检索排序（Owner F）、存储 DDL/索引（Owner D）或授权/遗忘策略（Owner I）。 |
| **Owner D（`memory-brain` / 规范提交）** | 负责规范写序列化、原子修订提交、CAS 并发/幂等执行、历史修订查询及 `Forget` / `ForgetFence` 依赖遍历。 | 不重定义生命周期迁移规则，亦不得弱化 Owner I 授权校验。 |
| **Owner I（`security-policy`）** | 负责 `Scope` / `Permission` 授权策略、操作者权限校验与 `Forget` 策略。 | 不重定义领域模型状态分类。 |
| **Owner F（`memory-retrieval`）** | 消费 `read_current` 与显式历史修订读取以执行图检索与排序。 | 严禁在当前图遍历中返回 `Superseded`、`Retracted`、`Proposed` 或 `Rejected` 修订。 |

## 2. 统一 Relation 生命周期状态机

### 2.1 生命周期状态集合

每条不可变 `RelationRevision` 必须且仅持有以下封闭集合中的一个 `lifecycle_state`：

| 状态 | 含义 | 对该修订是否为终态？ | `read_current` 是否可见？ |
|---|---|---|---|
| `Proposed` | 待激活或待拒绝的候选 Relation 修订。 | 否 | 否 |
| `Active` | 已权威提交、当前对外服务的 Relation 修订。 | 否 | **是（唯一可见状态）** |
| `Rejected` | 在激活前被拒绝的候选 Relation 修订。 | **是** | 否 |
| `Superseded` | 曾为 `Active`、已被同一 `relation_id` 的受治后继修订替代的修订。 | **是** | 否 |
| `Retracted` | 曾为 `Active`、已被撤回并保留撤回原因与历史的修订。 | **是** | 否 |

### 2.2 允许与禁止的迁移

**允许的迁移（穷尽集合）：**

1. `(none) -> Proposed`（提案流程初始创建）或 `(none) -> Active`（创建策略允许直接激活时的受治提交，须满足第 3 节全部守卫）。
2. `Proposed -> Active`（激活）。
3. `Proposed -> Rejected`（激活前拒绝）。
4. `Active -> Superseded`（由显式后继修订替代）。
5. `Active -> Retracted`（撤回）。

**禁止的迁移（必须 fail-closed 拒绝）：**

- **任何离开终态的迁移：** `Superseded -> *`、`Retracted -> *` 与 `Rejected -> *` 无条件禁止。
- **直接恢复迁移：** 严禁 `Retracted -> Active`。恢复必须遵循第 4.2 节（按 `#1173` 创建新的受治修订）。
- **逆向或跳级迁移：** 禁止 `Active -> Proposed`、`Active -> Rejected`、`Proposed -> Superseded` 与 `Proposed -> Retracted`。

## 3. 强制迁移守卫

每一次生命周期迁移均必须在 Owner D 写序列化点原子评估，且必须同时满足全部守卫谓词：

1. **非空 `reason`：** 必须提供结构化非空 `transition_reason`。缺少或为空原因的迁移视为未授权静默删除，必须拒绝（`MISSING_TRANSITION_REASON`）。
2. **已认证 `actor`：** 必须具备可验证的发起主体 `ActorRef`（`MISSING_TRANSITION_ACTOR`）。
3. **迁移 `authority`：** 操作者必须具备发起该具体迁移类型（激活、替代、撤回等）的明确权限（`INSUFFICIENT_TRANSITION_AUTHORITY`）。
4. **写序列化点 Owner I `Scope` / `Permission` 校验：** 必须在写序列化点针对 Relation 的规范 `ScopeRef` 与目标操作实时核验 Owner I 授权，不得仅依赖读期缓存（`AUTHORIZATION_SCOPE_DENIED`）。
5. **必需 `evidence`：** 声明或撤回领域事实的迁移（`Proposed -> Active`、`Active -> Superseded`、`Active -> Retracted`）必须附带符合 `02-domain-model/relationships-and-provenance.md` 的溯源/证据引用；缺失则拒绝（`MISSING_TRANSITION_EVIDENCE`）。

## 4. 替代、撤回与受治恢复语义

### 4.1 替代（`Active -> Superseded`）

替代必须在单次写事务中原子满足以下全部不变量：

- **强制后继修订：** 必须存在并与迁移原子提交新的不可变后继修订 `R_next`。缺少有效 `successor_revision_ref` 的 `Superseded` 迁移必须拒绝（`SUPERSESSION_MISSING_SUCCESSOR`）。
- **逻辑身份一致：** `R_next.relation_id == R_prev.relation_id`（`SUPERSESSION_IDENTITY_MISMATCH`）。
- **端点与类型兼容：** `R_next` 必须在 `#1106`/`#1110` 词表兼容性规则下与 `R_prev` 端点及关系类型兼容；不兼容变更必须建模为撤回 `R_prev` 并创建新 Relation（`SUPERSESSION_INCOMPATIBLE_ENDPOINTS`）。
- **前驱不可变保留：** 严禁篡改或删除 `R_prev`；它必须在 `Superseded` 处置态下持续可通过精确 `relation_revision_id` 历史解析，并保留指向 `R_next` 的前向链接。

### 4.2 撤回（`Active -> Retracted`）与受治恢复（`#1173`）

- **终态性：** 撤回对 `R_prev` 为终态。`R_prev` 必须完整保留原始载荷、撤回时间、操作者、权限、证据与原因，并仅在 `Retracted` 处置态下通过显式历史查询可读。
- **禁止静默重激活：** 严禁在 `R_prev` 上执行 `Retracted -> Active`（`TERMINAL_STATE_EXIT_FORBIDDEN`）。
- **受治恢复（`#1173`）：** 若已撤回关系日后需重新建立，系统必须创建**新的不可变修订**（`R_reinstated`），携带新的证据、原因、操作者与 Owner I 授权，并显式记录指向原撤回修订的谱系链接；原撤回前驱保持不可变与 `Retracted` 状态。

## 5. 当前与历史可见性语义

| 读 API / 查询模式 | 允许返回的状态 | 规范语义 |
|---|---|---|
| **`read_current` / 当前图遍历** | **仅 `Active`** | 必须确定性排除 `Proposed`、`Rejected`、`Superseded` 与 `Retracted` 修订。 |
| **显式历史读取（`read_revision(relation_revision_id)`）** | 任意已提交状态（`Proposed`、`Active`、`Rejected`、`Superseded`、`Retracted`） | 必须接收显式精确 `relation_revision_id` 并返回**该精确修订**及其记录的 `lifecycle_state` 与处置态——严禁静默重定向或替换为当前 `Active` 修订。 |
| **时点历史查询（`read_as_of(relation_id, as_of_cursor)`）** | 在 `as_of_cursor` 生效的精确修订 | 确定性时点解析，不篡改也不隐藏替代/撤回审计历史。 |

## 6. 并发、幂等、快照钉住与 Forget 协同

1. **CAS 并发与幂等性：** 迁移在 Owner D 写序列化点基于 `expected_revision_id` 与 `expected_lifecycle_state` 执行 CAS；并发冲突必须 fail-closed 拒绝（`CONCURRENT_TRANSITION_CONFLICT`）；相同幂等键与载荷的重试返回已记录结果而不重复生成修订。
2. **精确修订钉住（`MemoryVersion`、`Evidence`、`Provenance`）：** `MemoryVersion` 快照或溯源记录必须钉住精确不可变 `RelationRevisionRef`（遵循 `#1159` 与 `#1120`），严禁仅引用可变 `relation_id` 头指针；后续替代或撤回不得追溯改写历史 `MemoryVersion` 已钉住的修订。
3. **`Forget` 依赖遍历：** Owner D 的 `Forget` / `ForgetFence` 遍历必须依据 Owner I 遗忘策略覆盖 Relation 的全部修订（含 `Superseded` 与 `Retracted` 历史修订）；已遗忘修订在当前与历史读路径均必须 fail-closed。

## 7. 确定性拒绝码目录与对抗红灯用例

| 拒绝码 | 触发条件 |
|---|---|
| `TERMINAL_STATE_EXIT_FORBIDDEN` | 尝试从 `Superseded`、`Retracted` 或 `Rejected` 离开终态（含 `Retracted -> Active`）。 |
| `INVALID_LIFECYCLE_TRANSITION` | 尝试执行不在第 2.2 节穷尽允许列表内的迁移（如 `Active -> Proposed`、`Proposed -> Retracted`）。 |
| `MISSING_TRANSITION_REASON` | 迁移缺少或提供了空的 `transition_reason`。 |
| `MISSING_TRANSITION_ACTOR` | 迁移缺少可验证的 `ActorRef`。 |
| `INSUFFICIENT_TRANSITION_AUTHORITY` | 操作者不具备目标迁移类型的权限。 |
| `AUTHORIZATION_SCOPE_DENIED` | 写序列化点 Owner I `Scope`/`Permission` 校验未通过。 |
| `MISSING_TRANSITION_EVIDENCE` | 迁移缺少必需的溯源/证据引用。 |
| `SUPERSESSION_MISSING_SUCCESSOR` | 未附带原子后继修订引用即尝试 `Active -> Superseded`。 |
| `SUPERSESSION_IDENTITY_MISMATCH` | 后继修订与前驱的 `relation_id` 不一致。 |
| `SUPERSESSION_INCOMPATIBLE_ENDPOINTS` | 后继修订端点或关系类型与前驱不兼容。 |
| `CONCURRENT_TRANSITION_CONFLICT` | `expected_revision_id` 或 `expected_lifecycle_state` 发生 CAS 冲突。 |

### 7.1 强制对抗红灯测试用例

未来任何对 Issue `#1163` 声称 `IMPL-VERIFIED` 的实现，必须至少通过以下确定性一致性测试：

| 测试套件 / 用例 ID | 场景描述 | 预期结果 |
|---|---|---|
| `relation_transition_rejects_terminal_state_exit` | 对终态修订尝试 `Superseded -> Active`、`Retracted -> Active`、`Retracted -> Superseded` 与 `Rejected -> Active`。 | 以 `TERMINAL_STATE_EXIT_FORBIDDEN` fail-closed 拒绝；历史修订不变。 |
| `read_current_excludes_superseded_and_retracted` | 在图中构造 `Proposed`、`Active`、`Rejected`、`Superseded` 与 `Retracted` 修订后调用 `read_current` 与当前图遍历。 | **仅**返回 `Active` 修订；0 条 `Proposed`/`Rejected`/`Superseded`/`Retracted` 记录泄露。 |
| `historical_read_returns_exact_revision_without_substitution` | 在后继修订或恢复修订变为 `Active` 后调用 `read_revision(R_superseded)` 与 `read_revision(R_retracted)`。 | 返回精确历史修订及其终态处置，永不静默替换为当前 `Active`。 |
| `transition_without_reason_rejected_as_deletion` | 以空/缺失 `transition_reason` 尝试 `Active -> Retracted` 或 `Active -> Superseded`。 | 以 `MISSING_TRANSITION_REASON` fail-closed 拒绝；状态不变。 |
| `supersession_without_successor_or_mismatched_endpoints_rejected` | 以缺失后继引用、不匹配 `relation_id` 或不兼容端点尝试 `Active -> Superseded`。 | 分别返回 `SUPERSESSION_MISSING_SUCCESSOR` / `SUPERSESSION_IDENTITY_MISMATCH` / `SUPERSESSION_INCOMPATIBLE_ENDPOINTS`。 |
| `reinstatement_creates_new_revision_preserving_retracted_predecessor` | 依据 `#1173` 通过受治新修订恢复已撤回关系。 | 创建带谱系链接的新 `Active` 修订；原 `Retracted` 修订保持不可变与 `Retracted`。 |
