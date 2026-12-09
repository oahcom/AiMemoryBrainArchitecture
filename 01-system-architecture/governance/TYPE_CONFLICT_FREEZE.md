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
    modification_status: "Modified"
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

# Public Type Conflict Freeze Register

- Document ID: ARCH-TYPE-CONFLICT-FREEZE-001
- Version: 1.0
- Status: DECIDED (Pure-Architecture Logical Ownership Frozen; Crate Migration `planned`; frontmatter `Draft` pending formal provenance record)

## 1. 冻结声明 / Freeze Declaration

自本文档合入起，R01–R10 涉及的公共类型名称、OWNER 归属、另一侧处理方式及改名目标一次性冻结。

后续任何涉及以下内容的变更，必须先取得 Owner 书面裁定：

- 类型 OWNER。
- 类型名称。
- re-export 或 rename 处理方式。
- 改名后的目标名称。
- serde 兼容性。
- 公开 API 兼容性。
- 原子提交边界。

未经批准，不得自行改变本清单。

本次冻结不等于实施。

R01–R10 当前全部为 `planned`。冻结只确定未来实施的约束，不代表生产代码已经统一。

English:

Upon integration of this document, the public type names and ownership decisions for R01–R10 are frozen. Subsequent changes require written Owner approval. This freeze does not mean implementation has occurred. All ten groups remain `planned`.

## 2. 保留名清单 / Retained Names

**跨文档权威优先声明（`#3141` / `#3097`）：** 本文档与 `01-system-architecture/governance/TYPE_OWNERSHIP.md`（`ARCH-TYPE-OWNERSHIP-001`）是 `R01–R10`（含 `R08 IndexWatermark -> 05-memory-runtime / memory-runtime` 与 `R09 PermissionEpoch -> 09-security-governance / memory-authorization`）的**唯一逻辑类型归属权威源**，优先于 `13-engineering-decisions/architecture-freeze-v3-contract.md` §3.1 中的历史参考工作区表记述。

以下路径为最终保留的公共名称。

| 组号 | 保留路径 | 保留原因 |
|---|---|---|
| R01 | `memory-domain::CanonicalFenceTargetKind`、`memory-storage-sqlite::CanonicalFenceTargetKind`、`memory-event-store-sqlite::CanonicalFenceTargetKind` | 两侧 SQLite 路径通过 re-export 统一为 domain OWNER 类型身份 |
| R02 | `memory-context::ContextEntry` | OWNER 侧 12 字段渲染 DTO |
| R03 | `memory-context::DeliveryRecord` | OWNER 侧投递生命周期记录 |
| R04 | `memory-context::DeliveryState` | OWNER 侧投递生命周期状态 |
| R05 | `bmcp-protocol::evidence::EvidenceKind` | 协议 wire 事件类型 |
| R06 | `memory-authorization::ForgetFence` | OWNER 侧内存策略对象 |
| R07 | `memory-authorization::ForgetFenceError` | OWNER 侧策略错误类型 |
| R08 | `memory-runtime::IndexWatermark` | OWNER 侧 runtime 水位 |
| R09 | `memory-authorization::PermissionEpoch`、`memory-runtime::PermissionEpoch` | runtime 路径通过 re-export 指向 authorization OWNER 类型 |
| R10 | `memory-domain::Provenance` | OWNER 侧领域溯源实体 |

上述路径描述最终目标。当前实现仍可能处于迁移前状态。

English:

The retained paths define the intended public API after implementation. R01 and R09 retain both sides' public paths through re-export. Other groups retain the OWNER-side name and rename the semantically different non-owner type.

## 3. 改名清单 / Rename Register

| 组号 | 旧名 | 新名 | 所在 crate | 迁移后旧名是否保留 |
|---|---|---|---|---|
| R02 | `ContextEntry` | `ContextEntryIdentity` | `memory-domain` | 不保留 |
| R03 | `DeliveryRecord` | `DeliveryEvidenceRecord` | `agent-integration` | 不保留 |
| R04 | `DeliveryState` | `DeliveryEvidenceState` | `agent-integration` | 不保留 |
| R05 | `EvidenceKind` | `EvidenceSourceKind` | `memory-domain` | 不保留 |
| R06 | `ForgetFence` | `SqliteForgetFenceStore` | `memory-event-store-sqlite` | 不保留 |
| R07 | `ForgetFenceError` | `SqliteForgetFenceStoreError` | `memory-event-store-sqlite` | 不保留 |
| R08 | `IndexWatermark` | `Fts5PersistedIndexWatermark` | `memory-storage-sqlite` | 不保留 |
| R10 | `Provenance` | `CompilerStageProvenance` | `memory-compiler` | 不保留 |

R01、R09 不属于改名组，采用 re-export：

- R01：两个 SQLite 路径统一到 `memory-domain` OWNER 定义。
- R09：runtime 路径统一到 `memory-authorization` OWNER 定义。

除上述 re-export 保留路径外，改名组迁移后不得继续保留另一侧旧名称作为独立定义。

English:

Eight groups use rename. The old non-owner name is not retained as an independent definition. R01 and R09 are the only re-export groups and retain both public access paths.

## 4. Wire 名称冻结 / Wire Name Freeze

本表只覆盖 `bmcp-protocol::EvidenceKind` 的四个固定 wire 事件类型。

| 变体 | wire 名称（serde rename） | 冻结判定 |
|---|---|---|
| `FinalRequestSubmitted` | `FINAL_REQUEST_SUBMITTED` | 不变 |
| `AppliedContextObserved` | `APPLIED_CONTEXT_OBSERVED` | 不变 |
| `ExecutionStarted` | `EXECUTION_STARTED` | 不变 |
| `ReconciliationObserved` | `RECONCILIATION_OBSERVED` | 不变 |

**冻结声明：wire 名称、Serialize 行为、schema version、artifact revision 不变。**

上述四个 wire 字符串属于协议契约的一部分，R05 只改 `memory-domain` 侧类型名，不得触碰 `bmcp-protocol::EvidenceKind` 枚举及其 `serde(rename)`。

不得通过改动协议 wire 定义掩盖领域侧类型改名。

English:

The four existing fixed protocol wire event types retain their wire names. Serialization behavior, schema version, and artifact revision remain unchanged. The four wire strings are part of the protocol contract. R05 changes only the type name on the `memory-domain` side and must not modify the `bmcp-protocol::EvidenceKind` enum or its `serde(rename)` attributes. The ownership migration must not modify the protocol contract.

## 5. No Serde Break 声明 / Serialization Compatibility

本次十组裁定不授权任何 serde 线格式破坏。

各组必须遵守以下结论：

| 组号 | serde 裁定 | 允许的线格式变化 |
|---|---|---|
| R01 | 本类型无 serde | 无 |
| R02 | 不破 | 无 |
| R03 | 本类型无 serde | 无 |
| R04 | 本类型无 serde | 无 |
| R05 | 不破 | 无 |
| R06 | 本类型无 serde | 无 |
| R07 | 本类型无 serde | 无 |
| R08 | 不破 | 无 |
| R09 | 本类型无 serde | 无 |
| R10 | 不破 | 无 |

统一约束：

- `serde break = false`。
- 不得修改已有 serde 字段名称。
- 不得修改已有 serde 变体名称。
- 不得增加或修改 wire rename 来掩盖类型改名。
- 不得改变既有 schema version。
- 不得改变既有 artifact revision。
- 不得将公开 Rust 类型名称改名解释为允许修改序列化线格式。

### 5.1 可机检判据 / Machine-Checkable Criteria

门禁必须能够区分 Rust 类型名称迁移和序列化协议迁移。

以下条件必须成立：

1. 所有十组的 `serde_break` 均为 `false`。
2. R01、R03、R04、R06、R07、R09 不存在本次裁定引入的 serde 线格式迁移。
3. R05 的四个协议 wire 事件类型名称和 `Serialize` 行为不变。
4. R05 的 schema version 和 artifact revision 不变。
5. R08 的五个既有持久化字段及 serde 线格式不变。
6. R02、R10 的改名不得引起既有 serde 线格式变化。

发现任何未批准的 serde 字段、变体、wire rename 或版本变化，门禁必须 FAIL。

English:

All ten groups have `serde_break = false`. No type rename authorizes serialization changes. The four protocol wire event types and their serialization behavior remain unchanged. R08 retains its five existing persisted fields. Schema version and artifact revision remain unchanged.

## 6. 冲突消解规则 / Conflict Resolution Rules

以下六类冲突必须被 P3 门禁拒绝。

| 编号 | 冲突类别 | 门禁要求 |
|---|---|---|
| C01 | 同一逻辑类型存在两个 OWNER | FAIL |
| C02 | 类型缺少 OWNER | FAIL |
| C03 | 两侧保留独立同名定义 | FAIL |
| C04 | 通过复制 struct/enum 伪造所有权统一 | FAIL |
| C05 | 未批准修改 serde 字段或 wire rename | FAIL |
| C06 | 把 `planned` 或 `approved` 当成 `implemented` | FAIL |

### C01 — 双 OWNER

同一逻辑类型只能存在一个权威 OWNER。

re-export 不构成第二个 OWNER。

### C02 — 缺少 OWNER

每组必须存在唯一 OWNER crate。

OWNER 必须与本文件及 `TYPE_OWNERSHIP.md` 一致。

### C03 — 独立同名定义

对于 R01、R09，必须统一为同一类型身份。

对于 R02–R08、R10，必须按照裁定改名。

不得将语义不同的类型继续作为两侧独立同名定义保留。

### C04 — 复制类型伪造统一

不得通过复制 struct、复制 enum、type alias 或包装类型制造虚假的统一结果。

### C05 — 未批准的 serde 变化

任何字段、变体、wire rename 或协议版本变化都必须有独立的书面裁定。

本文件不提供此类变更授权。

### C06 — 实施状态伪造

`planned` 表示计划实施。

`approved` 表示批准，不代表实施完成。

只有实际实施并通过规定验收后，才能记录 `implemented`。

English:

The P3 gate must reject duplicate ownership, missing ownership, independent duplicate definitions, copied types that simulate unification, unauthorized serialization changes, and status misrepresentation.

## 7. 门禁接口契约 / Gate Interface Contract

**当前状态披露（`#3141`）：** 机检文件 `architecture/type-ownership.yaml` 当前尚未落地仓库（受 `scripts/ci/check_repository_hygiene.py` 新文件准入白名单约束，须由独立 CI 车道 PR 补建并接入）。在 `architecture/type-ownership.yaml` 正式接入前，不得将其宣称为已生效 CI 门禁；`01-system-architecture/governance/TYPE_OWNERSHIP.md` 与本文档为唯一可核验权威基线。

P3 车道负责建立：

`architecture/type-ownership.yaml`

该 YAML 是机检输入。

本文档是人的可读冻结视图。

两者必须保持一致。

YAML 每组必须承载以下字段：

| 字段 | 含义 | 约束 |
|---|---|---|
| `group` | 组号 | R01–R10 |
| `type_name` | 原始类型名 | 与裁定一致 |
| `owner_crate` | OWNER crate | 唯一 |
| `resolution` | 处理方式 | `re-export` 或 `rename` |
| `target_name` | 改名目标 | rename 时必须与裁定一致 |
| `serde_break` | 是否破坏 serde 线格式 | 所有组为 `false` |
| `api_break` | 是否破坏公开 API | 与所有权总表一致 |
| `risk` | 风险等级 | low、medium 或 high |
| `atomic_group` | 原子提交组 | 与所有权总表一致 |
| `status` | 实施状态 | 当前全部为 `planned` |

字段语义：

- `group` 标识唯一裁定组。
- `type_name` 标识被裁定的原始类型。
- `owner_crate` 指定唯一权威定义位置。
- `resolution` 决定另一侧使用 re-export 还是 rename。
- `target_name` 指定 rename 的新名称。
- `serde_break` 标识是否允许破坏序列化线格式；本次全部为 `false`。
- `api_break` 记录公开 API 是否破坏。
- `risk` 记录风险等级。
- `atomic_group` 记录提交原子性约束。
- `status` 记录实际实施状态。

### 7.1 一致性约束 / Consistency Requirements

以下内容必须在 YAML 与本文档之间逐项一致：

1. R01–R10 的组号。
2. 十个原始类型名。
3. OWNER crate。
4. resolution。
5. target name。
6. serde break。
7. api break。
8. risk。
9. atomic group。
10. status。

任何字段缺失、额外冲突、错误归属或状态提前升级，都必须导致 P3 门禁 FAIL。

YAML 不得覆盖或静默改变本文档中的裁定。

若需要改变裁定，必须先取得 Owner 书面批准，再同步更新两份文件。

English:

The P3 lane establishes `architecture/type-ownership.yaml`. The YAML is the machine-readable input; this document is the human-readable view. Every group and every required field must agree. Neither representation may silently override the other.

## 8. 原子提交冻结 / Atomic Commit Freeze

| 提交单元 | 组号 | 约束 |
|---|---|---|
| 1 | R01 | 建议单提交，三个 crate 同时完成 |
| 2 | R02 | 独立提交 |
| 3 | R05 | 独立提交 |
| 4 | R06+R07 | 建议同一提交 |
| 5 | R03+R04 | 必须同一提交 |
| 6 | R08 | 独立提交 |
| 7 | R09 | 七项工作不可拆分 |
| 8 | R10 | 独立提交 |

全局顺序：

`R01 → R02 → R05 → R06+R07 → R03+R04 → R08 → R09 → R10`

每个提交单元必须通过：

`cargo check --workspace`

R09 的七项工作必须同一提交：

1. 新增 `memory-runtime -> memory-authorization` 依赖。
2. 删除 runtime 本地定义。
3. 统一使用 authorization 类型。
4. `RetrievalPlan.permission_epoch` 使用统一类型。
5. `retrieval_suppression.rs` 测试使用 `PermissionEpoch::new(value)`。
6. authorization 类型增加 `Hash` 派生。
7. runtime `pub use` 重导出。

English:

The eight commit units and their order are frozen. R03/R04 and all seven R09 changes must remain atomic. Every commit unit requires a successful workspace check.

## 9. 复核清单 / Review Checklist

评审必须逐项确认：

### 所有权

- [ ] R01 OWNER 为 `memory-domain`。
- [ ] R02 OWNER 为 `memory-context`。
- [ ] R03 OWNER 为 `memory-context`。
- [ ] R04 OWNER 为 `memory-context`。
- [ ] R05 OWNER 为 `bmcp-protocol`。
- [ ] R06 OWNER 为 `memory-authorization`。
- [ ] R07 OWNER 为 `memory-authorization`。
- [ ] R08 OWNER 为 `memory-runtime`。
- [ ] R09 OWNER 为 `memory-authorization`。
- [ ] R10 OWNER 为 `memory-domain`。

### 名称与语义

- [ ] R01 两侧使用同一类型身份。
- [ ] R02 领域身份类型改名为 `ContextEntryIdentity`。
- [ ] R03 改名为 `DeliveryEvidenceRecord`。
- [ ] R04 改名为 `DeliveryEvidenceState`。
- [ ] R05 领域类型改名为 `EvidenceSourceKind`。
- [ ] R06 SQLite 类型改名为 `SqliteForgetFenceStore`。
- [ ] R07 SQLite 错误类型改名为 `SqliteForgetFenceStoreError`。
- [ ] R08 SQLite 类型改名为 `Fts5PersistedIndexWatermark`。
- [ ] R09 runtime 使用 authorization 类型并 re-export。
- [ ] R10 compiler 类型改名为 `CompilerStageProvenance`。

### 兼容性

- [ ] 所有组的 `serde_break` 为 `false`。
- [ ] R05 wire 名称不变。
- [ ] R05 Serialize 行为不变。
- [ ] R05 schema version 不变。
- [ ] R05 artifact revision 不变。
- [ ] R08 五个既有字段及线格式不变。
- [ ] 没有未批准的 serde 字段、变体或 wire rename 修改。

### 原子提交

- [ ] R01 三 crate 同时完成。
- [ ] R03/R04 同一提交。
- [ ] R06/R07 按建议同一提交。
- [ ] R09 七项工作同一提交。
- [ ] 全局顺序符合冻结顺序。
- [ ] 每个提交单元通过 `cargo check --workspace`。

### 状态与门禁

- [ ] 未将 `planned` 记录为 `implemented`。
- [ ] 未将 `approved` 记录为 `implemented`。
- [ ] YAML 与本文档一致。
- [ ] 不存在双 OWNER。
- [ ] 不存在缺 OWNER。
- [ ] 不存在复制类型伪造。
- [ ] 不存在两侧独立同名定义。
- [ ] P3 PASS 未被解释为 G3 PASS。

English:

Reviewers must verify ownership, naming, compatibility, atomic commits, and implementation status. Passing this checklist does not itself prove production implementation. P3 PASS does not imply G3 PASS.

## 10. 当前状态 / Current Status

| 指标 | 当前值 |
|---|---|
| 裁定组总数 | 10 |
| OWNER crate 数 | 5 |
| 已完成实施组 | 0 |
| planned 组 | 10 |
| 当前阶段 | 架构冻结期 |
| 实施窗口 | P5 / T1 |

**冻结清单完整 ≠ 生产代码已统一。**

本文件不授予生产代码修改权限。实际实施必须等待 P5 受控解冻窗口 T1。
