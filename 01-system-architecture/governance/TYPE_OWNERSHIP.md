---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "reference"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "Public Type Ownership Registry"
    canonical_scope_id: "architecture/public-type-ownership"
    canonical_scope_keywords:
      - "public-types"
      - "type-ownership"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# Public Type Ownership Registry

- Document ID: ARCH-TYPE-OWNERSHIP-001
- Version: 1.0
- Status: DECIDED

## 1. 目的、范围与结论 / Purpose, Scope, and Conclusion

**结论：R01–R10 的公共类型所有权裁定已经冻结为唯一治理基线，但十组统一工作目前全部处于 `planned` 状态，尚未实施。**

这里的 `DECIDED` 仅表示治理裁定已经确定，不表示实现、迁移或验收完成。R01–R10 当前均为 `planned`；不得将本登记表、P3 gate PASS 或设计冻结表述为生产类型统一已经完成。

本文档是 AiMemoryBrainArchitecture 公共类型所有权定义清单（§A.2），用于确定跨 crate 重复类型的唯一权威定义位置、另一侧的处理方式、公开 API 迁移要求及原子提交约束。

范围包括：

- R01–R10 共十组公共类型冲突。
- 五个 OWNER crate 的责任划分。
- re-export 与 rename 两种处理方式。
- serde 线格式、公开 API 和风险等级。
- 原子提交组、全局提交顺序和依赖拓扑。
- P5 受控解冻实施的验收条件。

非目标：

- 本文档不实施任何 Rust 生产代码修改。
- 本文档不创建、复制或包装类型。
- 本文档不修改 serde 字段、变体、wire rename 或 schema。
- 本文档不授权新增其他内部依赖边。
- 本文档不将设计裁定解释为已经完成的实现。

本次裁定的 OWNER 分布：

| OWNER crate | 负责组数 |
|---|---:|
| `memory-context` | 3 |
| `memory-authorization` | 3 |
| `memory-domain` | 2 |
| `bmcp-protocol` | 1 |
| `memory-runtime` | 1 |

English:

This document establishes the authoritative ownership registry for ten public type conflicts. It freezes ownership, resolution, compatibility requirements, dependency changes, and atomic commit constraints. It does not implement production changes. All ten groups remain `planned`. A complete ownership registry does not mean production code has been unified.

## 2. 所有权总表 / Ownership Summary

| 组号 | 类型名 | OWNER crate | 另一侧 crate | 处理方式 | 改名后名称 | serde 线格式结论 | 公开 API 是否破坏 | 风险等级 | 原子提交组 | 当前状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| R01 | `CanonicalFenceTargetKind` | `memory-domain` | `memory-storage-sqlite`、`memory-event-store-sqlite` | re-export | — | 本类型无 serde | 不破 | 低 | R01 | planned |
| R02 | `ContextEntry` | `memory-context` | `memory-domain` | rename | `ContextEntryIdentity` | 不破 | 破 | 中 | R02 | planned |
| R03 | `DeliveryRecord` | `memory-context` | `agent-integration` | rename | `DeliveryEvidenceRecord` | 本类型无 serde | 破 | 中 | R03+R04 | planned |
| R04 | `DeliveryState` | `memory-context` | `agent-integration` | rename | `DeliveryEvidenceState` | 本类型无 serde | 破 | 中 | R03+R04 | planned |
| R05 | `EvidenceKind` | `bmcp-protocol` | `memory-domain` | rename | `EvidenceSourceKind` | 不破 | 破 | 中 | R05 | planned |
| R06 | `ForgetFence` | `memory-authorization` | `memory-event-store-sqlite` | rename | `SqliteForgetFenceStore` | 本类型无 serde | 破 | 中 | R06+R07 | planned |
| R07 | `ForgetFenceError` | `memory-authorization` | `memory-event-store-sqlite` | rename | `SqliteForgetFenceStoreError` | 本类型无 serde | 破 | 中 | R06+R07 | planned |
| R08 | `IndexWatermark` | `memory-runtime` | `memory-storage-sqlite` | rename | `Fts5PersistedIndexWatermark` | 不破 | 破 | 中 | R08 | planned |
| R09 | `PermissionEpoch` | `memory-authorization` | `memory-runtime` | re-export | — | 本类型无 serde | 破 | 高 | R09 | planned |
| R10 | `Provenance` | `memory-domain` | `memory-compiler` | rename | `CompilerStageProvenance` | 不破 | 破 | 中 | R10 | planned |

English:

The table is the authoritative summary of the ten ownership decisions. `re-export` means both sides resolve to one owner-defined type identity. `rename` means the semantically different type on the non-owner side receives its designated new name. Every group remains `planned`.

## 3. R01 — CanonicalFenceTargetKind

### 3.1 语义判定 / Semantic Decision

OWNER：`memory-domain`

另一侧：

- `memory-storage-sqlite`
- `memory-event-store-sqlite`

两侧 SQLite 定义表达同一概念，具有相同的 `Memory`、`Version` 变体，因此应统一为同一个公共类型身份，而不是保留两份独立定义。

当前 `memory-domain` 尚未定义该类型。其 OWNER 侧定义必须在 P5 新增。

处理方式：

- `memory-domain` 新增权威定义。
- `memory-storage-sqlite` 改为 re-export。
- `memory-event-store-sqlite` 改为 re-export。

禁止通过 type alias、复制定义或包装类型伪造统一。

### 3.2 消费者影响 / Consumer Impact

两侧消费者应最终引用同一个 `memory-domain` 类型身份。

两条 SQLite 路径继续有效，但不再分别拥有独立定义。

本类型无 serde，不涉及 serde 线格式迁移。

### 3.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 3.4 原子提交约束 / Atomic Commit Constraint

建议 R01 单独提交，三个 crate 同时完成：

- `memory-domain`
- `memory-storage-sqlite`
- `memory-event-store-sqlite`

### 3.5 验收方式 / Acceptance Criteria

- `memory-domain` 存在唯一权威定义。
- 两个 SQLite crate 不再保留独立定义。
- 两侧均使用 owner 定义的同一类型身份。
- `cargo check --workspace` 通过。
- 不存在复制 struct/enum、type alias 或包装类型伪造。
- R01 状态只有在实际完成并验证后才能从 `planned` 更新。

## 4. R02 — ContextEntry

### 4.1 语义判定 / Semantic Decision

OWNER：`memory-context`

另一侧：`memory-domain`

两侧同名类型语义不同：

- `memory-context::ContextEntry` 是 12 字段渲染 DTO。
- `memory-domain::ContextEntry` 是由三个 `OpaqueId` 构成的身份三元组。

两者不能 alias，也不能通过 re-export 合并。

`memory-domain` 侧必须改名为：

`ContextEntryIdentity`

`memory-context::ContextEntry` 保留原名及原有身份。

### 4.2 消费者影响 / Consumer Impact

`memory-context` 消费者继续使用 `ContextEntry`。

`memory-domain` 消费者迁移至 `ContextEntryIdentity`。

该改名不改变 serde 线格式，但属于公开 API 破坏性变更。

### 4.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 4.4 原子提交约束 / Atomic Commit Constraint

R02 独立提交。

### 4.5 验收方式 / Acceptance Criteria

- `memory-context::ContextEntry` 保留。
- `memory-domain::ContextEntryIdentity` 存在。
- `memory-domain` 不再以旧名称定义该类型。
- 两种语义没有通过 alias 或包装类型混合。
- serde 线格式保持不变。
- `cargo check --workspace` 通过。

## 5. R03 — DeliveryRecord

### 5.1 语义判定 / Semantic Decision

OWNER：`memory-context`

另一侧：`agent-integration`

两侧同名类型不能视为同一生命周期对象。

`memory-context` 侧属于投递生命周期状态机。

`agent-integration` 侧属于推断边界证据推进。

`agent-integration` 侧必须改名为：

`DeliveryEvidenceRecord`

### 5.2 消费者影响 / Consumer Impact

`memory-context::DeliveryRecord` 保留。

`agent-integration` 消费者迁移至 `DeliveryEvidenceRecord`。

本类型无 serde。公开 API 发生破坏性变更。

### 5.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 5.4 原子提交约束 / Atomic Commit Constraint

**R03 必须与 R04 在同一提交中完成，不允许拆分。**

### 5.5 验收方式 / Acceptance Criteria

- `memory-context::DeliveryRecord` 保留。
- `agent-integration::DeliveryEvidenceRecord` 替代旧名称。
- 两侧语义保持独立。
- R04 在同一提交中完成。
- `cargo check --workspace` 通过。

## 6. R04 — DeliveryState

### 6.1 语义判定 / Semantic Decision

OWNER：`memory-context`

另一侧：`agent-integration`

两侧状态枚举代表不同状态推进模型。

`memory-context` 侧是投递生命周期状态机，具有五个状态：

- `Pending`
- `Acknowledged`
- `Abandoned`
- 其余两个既有状态

`agent-integration` 侧是推断边界证据推进，状态包括：

- `Received`
- `Accepted`
- `Applied`
- `Rejected`
- `Delivered`
- `Superseded`

两侧只有 `Delivered`、`Superseded` 字面相同，不能据此判定为同一状态机。

`agent-integration` 侧必须改名为：

`DeliveryEvidenceState`

### 6.2 消费者影响 / Consumer Impact

`memory-context::DeliveryState` 保留。

`agent-integration` 消费者迁移至 `DeliveryEvidenceState`。

本类型无 serde。公开 API 发生破坏性变更。

### 6.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 6.4 原子提交约束 / Atomic Commit Constraint

**R04 必须与 R03 在同一提交中完成，不允许拆分。**

### 6.5 验收方式 / Acceptance Criteria

- `memory-context::DeliveryState` 保留。
- `agent-integration::DeliveryEvidenceState` 替代旧名称。
- 两侧状态模型没有被错误合并。
- R03 在同一提交中完成。
- `cargo check --workspace` 通过。

## 7. R05 — EvidenceKind

### 7.1 语义判定 / Semantic Decision

OWNER：`bmcp-protocol`

另一侧：`memory-domain`

两侧类型表达不同概念：

- `bmcp-protocol::EvidenceKind` 是四个固定 wire 事件类型，承担协议契约。
- `memory-domain::EvidenceKind` 的变体包括 `Document`、`Message`、`Dataset`、`Other(String)`。

协议侧必须保留唯一权威名称。

`memory-domain` 侧必须改名为：

`EvidenceSourceKind`

### 7.2 消费者影响 / Consumer Impact

协议消费者继续使用 `bmcp-protocol::evidence::EvidenceKind`。

领域消费者迁移至 `EvidenceSourceKind`。

该改名属于公开 API 破坏性变更。

以下协议属性必须保持不变：

- wire 名称。
- `Serialize` 行为。
- schema version。
- artifact revision。

### 7.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 7.4 原子提交约束 / Atomic Commit Constraint

R05 独立提交。

### 7.5 验收方式 / Acceptance Criteria

- 协议侧保留原类型。
- 领域侧使用 `EvidenceSourceKind`。
- 四个 wire 事件类型及其序列化行为保持不变。
- schema version 和 artifact revision 不变。
- `cargo check --workspace` 通过。

## 8. R06 — ForgetFence

### 8.1 语义判定 / Semantic Decision

OWNER：`memory-authorization`

另一侧：`memory-event-store-sqlite`

两侧类型语义不同：

`memory-authorization::ForgetFence` 是内存策略对象，涉及：

- 授权资源状态。
- 父子关系。
- 法律保留。
- 数据源不可用状态。

SQLite 侧的同名类型只是持有文件路径的持久化句柄。

因此 SQLite 侧必须改名为：

`SqliteForgetFenceStore`

### 8.2 消费者影响 / Consumer Impact

`memory-authorization::ForgetFence` 保留。

`memory-event-store-sqlite` 消费者迁移至 `SqliteForgetFenceStore`。

本类型无 serde。公开 API 发生破坏性变更。

### 8.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 8.4 原子提交约束 / Atomic Commit Constraint

建议 R06 与 R07 同一提交完成。

### 8.5 验收方式 / Acceptance Criteria

- authorization 侧保留策略对象。
- SQLite 侧使用 `SqliteForgetFenceStore`。
- 不再存在 SQLite 侧同名独立策略对象。
- R07 按建议在同一提交完成。
- `cargo check --workspace` 通过。

## 9. R07 — ForgetFenceError

### 9.1 语义判定 / Semantic Decision

OWNER：`memory-authorization`

另一侧：`memory-event-store-sqlite`

两侧错误类型不是同一错误域：

- authorization 侧 `ForgetFenceError` 有九个策略变体。
- SQLite 侧 `ForgetFenceError` 有六个变体，包含 `rusqlite::Error`、`std::io::Error` 及 schema/integrity 错误。

SQLite 侧必须改名为：

`SqliteForgetFenceStoreError`

### 9.2 消费者影响 / Consumer Impact

`memory-authorization::ForgetFenceError` 保留。

SQLite 消费者迁移至 `SqliteForgetFenceStoreError`。

本类型无 serde。公开 API 发生破坏性变更。

### 9.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 9.4 原子提交约束 / Atomic Commit Constraint

建议 R07 与 R06 同一提交完成。

### 9.5 验收方式 / Acceptance Criteria

- authorization 侧保留策略错误类型。
- SQLite 侧使用 `SqliteForgetFenceStoreError`。
- 六个 SQLite 错误变体的错误域保持独立。
- R06 按建议在同一提交完成。
- `cargo check --workspace` 通过。

## 10. R08 — IndexWatermark

### 10.1 语义判定 / Semantic Decision

OWNER：`memory-runtime`

另一侧：`memory-storage-sqlite`

两侧同名类型语义不同：

- `memory-runtime::IndexWatermark` 使用 `CanonicalCommitCursor` 并表达 `has_gap`。
- `memory-storage-sqlite::IndexWatermark` 是 FTS5 持久化水位，具有 generation、canonical/lifecycle 游标、schema version，共五个字段并使用 serde。

SQLite 侧必须改名为：

`Fts5PersistedIndexWatermark`

### 10.2 消费者影响 / Consumer Impact

runtime 消费者继续使用 `IndexWatermark`。

SQLite 消费者迁移至 `Fts5PersistedIndexWatermark`。

serde 线格式保持不变。公开 API 发生破坏性变更。

### 10.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 10.4 原子提交约束 / Atomic Commit Constraint

R08 独立提交。

### 10.5 验收方式 / Acceptance Criteria

- runtime 保留原类型。
- SQLite 侧改用 `Fts5PersistedIndexWatermark`。
- 五个字段及既有 serde 线格式不变。
- `cargo check --workspace` 通过。

## 11. R09 — PermissionEpoch

### 11.1 语义判定 / Semantic Decision

OWNER：`memory-authorization`

另一侧：`memory-runtime`

该组必须统一为 authorization 侧定义的类型身份。

当前：

- `memory-authorization::PermissionEpoch` 有私有字段。
- authorization 侧提供 `new(u64)` 和 `value()`。
- runtime 侧原定义为 `PermissionEpoch(pub u64)` 裸元组。

runtime 不得继续保留独立定义。

### 11.2 消费者影响 / Consumer Impact

最终两个公共路径都指向 authorization 类型：

- `memory-authorization::PermissionEpoch`
- `memory-runtime::PermissionEpoch`

runtime 通过 `pub use` 重导出。

公开 API 属于破坏性变更。

### 11.3 依赖边变化 / Dependency Changes

唯一新增内部依赖边：

`memory-runtime -> memory-authorization`

最终依赖方向：

`memory-runtime -> memory-authorization -> memory-domain`

无环。

### 11.4 原子提交约束 / Atomic Commit Constraint

**R09 的七项工作必须在同一提交完成，不可拆分：**

1. 新增 `memory-runtime -> memory-authorization` 依赖。
2. 删除 runtime 本地 `PermissionEpoch` 定义。
3. runtime 统一使用 authorization 类型。
4. `RetrievalPlan.permission_epoch` 使用统一类型。
5. `retrieval_suppression.rs` 测试改用 `PermissionEpoch::new(value)`。
6. authorization 类型增加 `Hash` 派生。
7. runtime 使用 `pub use` 重导出。

不得将其中任一项提前提交或延后提交，形成部分统一状态。

### 11.5 验收方式 / Acceptance Criteria

- authorization 侧只有一个权威定义。
- runtime 不再拥有独立裸元组定义。
- runtime 公共路径重导出同一类型身份。
- 七项工作全部在同一提交完成。
- `cargo check --workspace` 通过。
- 依赖图无环。
- `Hash` 派生存在。

## 12. R10 — Provenance

### 12.1 语义判定 / Semantic Decision

OWNER：`memory-domain`

另一侧：`memory-compiler`

两侧同名类型具有不同职责：

- `memory-domain::Provenance` 是可持久化领域溯源实体，包含来源引用、行为者、创建时间、父溯源。
- `memory-compiler::Provenance` 是 compiler stage 流水线快照，具有 `Identity`、`StageName`、参数摘要、attempt generation，共十个字段，并依赖 compiler 自身类型。

compiler stage 快照不能下沉至领域层。

`memory-compiler` 侧必须改名为：

`CompilerStageProvenance`

### 12.2 消费者影响 / Consumer Impact

领域消费者继续使用 `memory-domain::Provenance`。

compiler 消费者迁移至 `CompilerStageProvenance`。

serde 线格式保持不变。公开 API 发生破坏性变更。

### 12.3 依赖边变化 / Dependency Changes

不新增内部依赖边。

### 12.4 原子提交约束 / Atomic Commit Constraint

R10 独立提交。

### 12.5 验收方式 / Acceptance Criteria

- domain 侧保留领域溯源实体。
- compiler 侧改用 `CompilerStageProvenance`。
- compiler 专属类型依赖不下沉。
- 既有 serde 线格式保持不变。
- `cargo check --workspace` 通过。

## 13. 原子提交约束汇总 / Atomic Commit Constraints

### 13.1 原子组 / Atomic Groups

| 原子组 | 包含组 | 约束 | 性质 |
|---|---|---|---|
| R01 | R01 | 建议单提交，三个 crate 同时完成 | SHOULD |
| R02 | R02 | 独立提交 | DECIDED |
| R05 | R05 | 独立提交 | DECIDED |
| R06+R07 | R06、R07 | 建议同一提交 | SHOULD |
| R03+R04 | R03、R04 | 必须同一提交 | MUST |
| R08 | R08 | 独立提交 | DECIDED |
| R09 | R09 | 七项工作必须同一提交，不可拆分 | MUST |
| R10 | R10 | 独立提交 | DECIDED |

### 13.2 全局提交顺序 / Global Commit Order

| 顺序 | 提交单元 | 涉及组 | 约束 |
|---:|---|---|---|
| 1 | R01 | R01 | 三 crate 同时完成 |
| 2 | R02 | R02 | 独立提交 |
| 3 | R05 | R05 | 独立提交 |
| 4 | R06+R07 | R06、R07 | 建议同一提交 |
| 5 | R03+R04 | R03、R04 | 必须同一提交 |
| 6 | R08 | R08 | 独立提交 |
| 7 | R09 | R09 | 七项工作不可拆分 |
| 8 | R10 | R10 | 独立提交 |

每个提交单元必须通过：

`cargo check --workspace`

任何提交单元未通过该检查，不得视为完成。

English:

The global order contains eight commit units. R03/R04 and R09 have mandatory atomicity constraints. R01 and R06/R07 have recommended grouping constraints. Every commit unit must pass `cargo check --workspace`.

## 14. 依赖拓扑 / Dependency Topology

本次裁定涉及的类型所有权 crate：

- `memory-domain`
- `memory-storage-sqlite`
- `memory-event-store-sqlite`
- `memory-context`
- `agent-integration`
- `bmcp-protocol`
- `memory-authorization`
- `memory-runtime`
- `memory-compiler`

既有依赖边按现有 workspace 依赖关系保留，不因类型改名而改变。

唯一新增内部依赖边：

`memory-runtime -> memory-authorization`

最终目标依赖方向：

`memory-runtime -> memory-authorization -> memory-domain`

Mermaid 图仅表达本次裁定明确涉及的依赖方向及新增边；未由裁定明确的依赖边不在图中推定。

```mermaid
flowchart BT
    memory_domain["memory-domain"]
    memory_context["memory-context"]
    agent_integration["agent-integration"]
    bmcp_protocol["bmcp-protocol"]
    memory_authorization["memory-authorization"]
    memory_runtime["memory-runtime"]
    memory_compiler["memory-compiler"]
    memory_storage_sqlite["memory-storage-sqlite"]
    memory_event_store_sqlite["memory-event-store-sqlite"]

    memory_runtime --> memory_authorization
    memory_authorization --> memory_domain

    memory_storage_sqlite -. "R01 re-export" .-> memory_domain
    memory_event_store_sqlite -. "R01 re-export" .-> memory_domain
```

图中实线 `memory-runtime -> memory-authorization` 为唯一新增内部依赖边。虚线表示 R01 的类型身份统一方向，不表示新增依赖裁定。

English:

The only new internal dependency edge is `memory-runtime -> memory-authorization`. The final dependency direction is `memory-runtime -> memory-authorization -> memory-domain`, with no cycle. R01 re-exports are ownership-resolution relationships, not additional dependency-change decisions.

## 15. 禁止事项 / Prohibited Actions

以下行为均为 MUST NOT：

1. 不得为同一逻辑类型保留两个 OWNER。
2. 不得通过复制 struct 或 enum 伪造类型所有权统一。
3. 不得通过 type alias 或包装类型伪造所有权统一。
4. 不得通过修改 serde 字段、变体、wire rename、schema version 或 artifact revision 掩盖类型改名。
5. 不得将语义不同的类型通过 alias 或 re-export 错误合并。
6. 不得把 `planned` 当成 `implemented`。
7. 不得把文档中的 `approved` 当成 `implemented`。
8. 不得在 R09 七项工作完成前宣称 R09 已统一。
9. 不得将 R03 和 R04 拆成不同提交。
10. 不得在没有新的 Owner 书面裁定时改变本清单确定的归属和名称。

English:

No duplicate ownership, copied definitions, aliases or wrappers that simulate ownership, serialization changes that conceal renames, or unsupported status upgrades are permitted.

## 16. 与 P5 的关系 / Relationship to P5

本文档只冻结裁定，不实施生产代码修改。

实施由 P5 在受控解冻窗口 T1 内完成。

冻结期内，R01–R10 的当前状态全部为：

`planned`

R01 的特殊情况必须明确记录：

虽然两个 SQLite crate 已存在本地定义，但 `memory-domain` OWNER 侧定义尚未新增，因此 R01 仍未统一。

**清单完整 ≠ 生产代码已统一。**

P3 门禁 PASS 仅说明冻结清单满足门禁要求，不代表十组类型已经实施，也不代表 G3 PASS。

P5 实施必须遵守：

- 本文档确定的 OWNER。
- 本文档确定的 resolution。
- 本文档确定的目标名称。
- 本文档确定的原子提交约束。
- 本文档确定的全局提交顺序。
- 每个提交单元的 `cargo check --workspace` 验收要求。

任何实施偏离都必须先获得 Owner 书面裁定，再更新治理基线。

English:

P5 performs implementation during controlled unfreeze window T1. This document only freezes the decisions. All ten groups remain `planned`, including R01, whose owner-side definition does not yet exist. P3 gate PASS does not imply production unification or G3 PASS.

## 17. 状态定义 / Status Definitions

| 状态 | 含义 |
|---|---|
| `DECIDED` | 治理裁定已确定 |
| `CANDIDATE` | 候选方案，尚未形成最终裁定 |
| `OPEN` | 尚待决策 |
| `TO_VALIDATE` | 需要进一步验证 |
| `planned` | 已计划实施，尚未完成 |
| `implemented` | 已完成实施并通过规定验收 |

R01–R10 的治理裁定为 DECIDED，但实施状态全部为 `planned`；在各组完成实施并通过规定验收前，不得宣称类型所有权统一已经实现。

不得混淆治理决策状态和生产实施状态。

## 18. 纯架构跨层归属、全局状态机与冲突裁决总表（`#3097` / `#3141` / `#3093`）

### 18.1 R01–R10 纯架构规范归属与非 OWNER 层引用规则

在纯架构文档层（`00-governance/`–`10-storage-consistency/`），`R01–R10` 的规范定义已收敛至唯一逻辑 OWNER 文档根；非 OWNER 层规范**必须仅以路径引用**，禁止重复定义字段或枚举（参考工作区 Rust crate 迁移仍独立保持 `planned`）：

| 组号 | 权威类型名 | 纯架构唯一逻辑 OWNER 规范根 | 非 OWNER 层处置（纯架构引用规则） | 纯架构规范状态 | 参考 Crate 迁移状态 |
|---|---|---|---|---|---|
| R01 | `CanonicalFenceTargetKind` | `02-domain-model/`（`memory-domain`） | `03-memory-brain/`、`10-storage-consistency/` 仅引用，禁止重复定义 | `CONVERGED` | `planned` |
| R02 | `ContextEntry` | `06-memory-context/`（`memory-context`） | `02-domain-model/` 领域标识改称 `ContextEntryIdentity` | `CONVERGED` | `planned` |
| R03 | `DeliveryRecord` | `06-memory-context/`（`memory-context`） | `07-agent-integration/` 投递证据改称 `DeliveryEvidenceRecord` | `CONVERGED` | `planned` |
| R04 | `DeliveryState` | `06-memory-context/`（`memory-context`） | `07-agent-integration/` 投递状态改称 `DeliveryEvidenceState` | `CONVERGED` | `planned` |
| R05 | `EvidenceKind` | `08-bmcp-protocol/`（`bmcp-protocol`） | `02-domain-model/` 领域来源类别改称 `EvidenceSourceKind` | `CONVERGED` | `planned` |
| R06 | `ForgetFence` | `09-security-governance/`（`memory-authorization`） | `10-storage-consistency/` 持久化载体改称 `SqliteForgetFenceStore` | `CONVERGED` | `planned` |
| R07 | `ForgetFenceError` | `09-security-governance/`（`memory-authorization`） | `10-storage-consistency/` 持久化错误改称 `SqliteForgetFenceStoreError` | `CONVERGED` | `planned` |
| R08 | `IndexWatermark` | `05-memory-runtime/`（`memory-runtime`） | `10-storage-consistency/` 持久化 FTS5 水位改称 `Fts5PersistedIndexWatermark`；优先于 V3 §3.1 历史表记述 | `CONVERGED` | `planned` |
| R09 | `PermissionEpoch` | `09-security-governance/`（`memory-authorization`） | `02-domain-model/`、`05-memory-runtime/` 仅引用/re-export，禁止另立 OWNER；优先于 V3 §3.1 历史表记述 | `CONVERGED` | `planned` |
| R10 | `Provenance` | `02-domain-model/`（`memory-domain`） | `04-memory-compiler/` 编译阶段溯源改称 `CompilerStageProvenance` | `CONVERGED` | `planned` |

### 18.2 跨层正交状态机、Scope 裁决与 Watermark 语义映射总表

| 层级与规范根 | 核心状态机 / 语义域 | 唯一权威 Owner | 严禁越界迁移与隔离不变量（Fail-Closed） |
|---|---|---|---|
| `02-domain-model/lifecycle-model.md` | Canonical Memory / Fact / Claim 生命周期与认知状态 | B（Domain Model） | Context `Remove` 不得触发 Domain `Forget`；撤销后禁止静默 reinstatement，恢复须追加带新 `Provenance` 的新 Revision |
| `04-memory-compiler/compiler-state-and-producer-admission.md` | 摄取、提取、Producer Admission 与发布门禁状态机 | E（Memory Compiler） | `Candidate` / `Accepted` 不得等同于 Canonical `Committed`；受 `ForgetFenceCursor` 阻断的迟到派生物禁止发布 |
| `06-memory-context/context-architecture.md` | Context Version、ChangeSet 与 Delivery 生命周期 | G（Memory Context） | `Accepted`（协议接收）不等于 `Applied`（推理边界应用）；Context 裁剪不改变 Canonical Memory 状态 |
| `08-bmcp-protocol/version-lifecycle-state-machine.md` | BMCP 协议版本与信封兼容性生命周期（Phase 1 冻结 `1.2.17`） | H（BMCP Protocol） | 协议可见性、工具列表或客户端自报身份不得充当授权裁决；`1.3.0` 特性归属 Phase 2 |
| `09-security-governance/scope-and-revocation-policy.md` | Scope 边界、授权撤销、`PermissionEpoch` 与 Global Forget 完成判定 | I（Security & Governance） | `PermissionEpoch` 仅由授权层单调递增；D 域局部 Fence 完成不等于全局 Forget 完成 |

**Typed Watermark / Cursor 严格不可互换不变量：** `PermissionEpoch`（`09-security-governance/`）、`ForgetFenceCursor`（`03-memory-brain/`，D 唯一签发）、`CanonicalCommitCursor`（`03-memory-brain/`，D 唯一签发）、`LifecycleEventCursor`（`04-memory-compiler/`，E）、`IndexWatermark`（`05-memory-runtime/`，F）与 `Fts5PersistedIndexWatermark`（`10-storage-consistency/`）分属正交类型域，严禁跨类型数值比较、隐式转换、取 `max` 合成或以 Storage 本地 `rowid`/自增序列替代逻辑签发权威。

### 18.3 跨文档硬性规范冲突统一裁决（`#3141` / `#3093`）

| 冲突项 | 裁决结论（唯一规范口径） | 涉及非本 PR 路径的下游对齐交接 |
|---|---|---|
| 纯架构 vs 14-Crate 冻结 | `crates/**` 零架构权威；`architecture-freeze-v3-contract.md` 与 `decision-register.md` `C-DEC-007`/`C-DEC-010` 仅约束 Phase 1 参考 Rust 工作区，不反向约束纯架构规范。 | `ARCHITECTURE_ROADMAP.md` 由 PR `#3051` 独立收敛；`check_module_doc_map.py` 1:1 校验由独立 CI 车道退役。 |
| `R08` / `R09` 类型归属 | 以本表（§18.1）及 `TYPE_CONFLICT_FREEZE.md` 为唯一权威（`R08 -> memory-runtime`，`R09 -> memory-authorization`）；`architecture/type-ownership.yaml` 未落地前不作为活跃门禁。 | 独立 CI 车道补建 `architecture/type-ownership.yaml` 并接入白名单与校验。 |
| Evidence 撤回事务原子性 | 采纳 `02-domain-model/core-entities.md` §8 非原子解耦原则：源 Evidence 自身状态+可见性变更原子提交，**禁止**将下游 `EvidenceLink`/Fact 重聚合绑定在同一原子事务中。 | `02-domain-model/phase-1-domain-model-freeze.md` L399 与 `core-entities.md`（PR `#3209` 占用）由 `02-domain-model` 车道同步收口。 |
| H 幂等身份元组与 Owner 矩阵 | H 幂等身份统一采纳规范根的 **6 元组**（排除瞬态 Agent 身份以保证跨重启幂等）；`01-system-architecture/system-overview.md` §16 补全 Owner F；`forget-fence-and-completion-contract.md` 移除未授权独立 Storage Owner 登记，与 `responsibility-matrix.md` 一致。 | `docs/{en,zh-CN}/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` 8 元组漂移镜像由 `08-bmcp-protocol` 车道同步对齐。 |
