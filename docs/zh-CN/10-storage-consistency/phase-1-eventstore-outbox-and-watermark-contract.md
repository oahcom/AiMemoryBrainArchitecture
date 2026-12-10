---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Phase 1 纯逻辑 EventStore 持久化、Outbox 原子性与提交水位交接契约。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Phase 1 EventStore 持久化写集合、Outbox 原子性、启动回填与提交水位交接"
    canonical_scope_id: "consistency-recovery/phase-1-eventstore-outbox-and-watermark"
    canonical_scope_keywords:
      - eventstore-custody
      - outbox-atomicity
      - startup-backfill
      - commit-watermark
      - freshness-handoff
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md"
    en: "docs/en/10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md"
    zh-CN: null
---

- Source: [Normative source specification](../../../10-storage-consistency/phase-1-eventstore-outbox-and-watermark-contract.md)
- Source revision: 5ebaa199bbec567e0a44f0e3714e97b9dd3b4ee4

# Phase 1 EventStore 持久化托管、Outbox 原子性与水位交接契约

- 规范 ID：STOR-OUTBOX-WM-001
- 版本：1.0
- 关联 Issue：#3091
- 状态：信息性设计提案，Under-Review，等待正式批准。本文件分类为 `Informative`，在 `Candidate` 期间不具有约束力；下文义务仅在本契约获批并晋升后生效，届时由单独的治理变更将其分类改为 `Normative` 与 `Canonical`。在此之前，此处列出的既有规范文档保持控制力。
- 范围：EventStore 原子追加写集合、持久化编译意图 Outbox、幂等启动回填及提交水位可见性交接。
- 非声明：本文不选型具体存储引擎，不定义表结构，不替代 `04-memory-compiler` 的逻辑状态机权威。

## 1. EventStore 逻辑与持久化托管分工

`04-memory-compiler/phase-1-event-store-contract.md` 仍是 EventStore 接入生命周期及九种逻辑结果（`Received`、`Dedup Checked`、`Durably Appended`、`Receipt Issued`、`Duplicate Replayed`、`Idempotency Conflict`、`Append Failed`、`Idempotency Window Expired`、`Forgotten Tombstone`）的唯一权威。

界定本契约的 Phase 1 存储权威分工，由 `10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md`（`STOR-AUTH-BOUNDARY-001`）定义。该文档是此分工的 `Candidate` 权威；本契约只细化其在 EventStore 写集合上的义务，不得被解读为该分工本身的第二权威。 该文档 §5 将持久化机制委托给 `10-storage-consistency`；本契约仅在获批并单独作出获准的替代裁定后，才表述 EventStore 写集合机制。在此之前以既有文档为准，机制上的分歧必须向其 fail-closed；本契约既不构成第二份同级权威，也不在 `lifecycle.supersession.supersedes` 中记录任何内容——后者保持为空，因为没有任何文档被替代或撤回。本契约不替代 `02-domain-model/phase-1-sqlite-adapter-contract.md` 或 `04-memory-compiler/phase-1-event-store-contract.md`：`02` 的已批准裁定继续有效，`04` 在其被单独批准或修订前保持现有规范内容。

`STOR-AUTH-BOUNDARY-001` 由 PR #3429 引入，尚未存在于目标分支。因此本契约记录的是落地次序依赖，而非评审门槛：本文本可按原样评审并获批，但不得先于 PR #3429 合入，在该文档进入目标分支前不得晋升为 `Canonical`；若合入时该引用无法解析，本契约必须 fail-closed，而不得自行推定该分工。

在获批后，本契约治理已接纳追加操作的持久化落盘。一次成功的新追加必须在单一事务提交单元内原子持久化：

- 不可变事件信封及其声明的载荷引用与摘要；
- 经认证的幂等身份与持久化去重记录；
- 初始 `Pending` 处理状态；
- 确定性的 `AcceptedReceipt` 回执材料；
- 恰好一条以不可变事件身份为键的编译意图 Outbox 记录；
- 追加提交水位及持久化回读元数据。

EventStore 不得将部分子集持久化为已接纳状态。Scope 授权校验必须在幂等查询或重放之前执行。权威 Forget Tombstone 优先于重复重放与摘要比对。同一活跃幂等键携带不同摘要时必须拒绝且零变更；违反保留窗口下限时必须拒绝且禁止静默重追加。

## 2. Outbox 原子性与幂等启动回填

编译意图 Outbox 是持久化意图账本，而非投递确认或完成证明：

- 新接纳的事件与其编译意图 Outbox 记录必须在同一原子事务内提交。
- Outbox 记录必须以原始不可变事件身份作为键。
- 追加回滚必须既不留可见的已接纳事件，也不留 Outbox 记录。
- 派发、Worker 租约、编译执行及编译终态仍归各自契约所有，不可从 Outbox 存在性推定。

启动初始化必须对缺失必需编译意图 Outbox 记录的历史已接纳事件执行有界、幂等协调回填。回填必须保留原始事件身份、载荷摘要、`accepted_at` 与回执身份，且不得合成替代事件或改写原始接纳时间。

若既有 Outbox 记录与已接纳事件的身份或摘要冲突、必需源证据缺失或回填原子性无法证明，启动流程必须对受影响存储 fail-closed，且不得跳过、重复创建或将不完整记录暴露为就绪态。

## 3. 提交水位分配与可见性交接

EventStore 提交水位是追加序坐标，不等同于 Domain D `CanonicalCommitCursor`、Owner F `IndexWatermark` 或 Runtime `DerivedIndexWatermark`：

1. 每次新提交的追加必须在提交线性化点分配恰好一个严格递增的水位值。
2. 已回滚、被拒绝、已过期、已遗忘或失败的追加不得消耗或推进水位。
3. 重复重放必须返回原始水位，且不得分配新水位。
4. 事务完成持久化提交前，不得向读取方暴露水位。
5. 任何空洞、重复分配、回退、缺失提交记录或事件/回执/Outbox 不一致，均必须阻断对新鲜度敏感的可见性直至完成协调。
6. 下游消费方必须严格区分追加进度与派生索引进度；禁止使用 `max()`、默认值或推定连续前缀掩盖空洞。

## 4. 规范不变量（`STOR-I01`–`STOR-I06`）

- `STOR-I01`：一次已接纳追加对应单一原子持久化写集合。
- `STOR-I02`：编译意图 Outbox 记录与其已接纳事件共同提交。
- `STOR-I03`：启动回填具幂等性，并完整保留原始事件身份与 `accepted_at`。
- `STOR-I04`：失败或回滚写入消耗零提交水位值。
- `STOR-I05`：重复重放返回原始回执与原始水位。
- `STOR-I06`：EventStore 提交水位、Domain D `CanonicalCommitCursor`、Owner F `IndexWatermark` 与 Runtime `DerivedIndexWatermark` 严格不可互换。

## 5. 验收与负向/恢复向量

| 向量 | 输入 / 故障 | 必需结果 |
|---|---|---|
| `STOR-NEG-01` | 部分写入后、提交前崩溃 | 不暴露任何部分事件、回执、Outbox 记录或水位 |
| `STOR-NEG-02` | 持久化提交后以相同身份与摘要重试 | 返回完全一致的原始回执与水位；仅存在一条事件与一条 Outbox |
| `STOR-NEG-03` | 相同幂等身份携带不同摘要重试 | 返回 `IdempotencyConflict`；零变更 |
| `STOR-NEG-04` | 低于任一保留坐标重试 | 返回 `IdempotencyWindowExpired`；禁止静默重追加 |
| `STOR-REC-07` | 启动发现已接纳事件缺失 Outbox 记录 | 原子幂等回填，保留事件 ID 与 `accepted_at` |
| `STOR-NEG-08` | 回填记录与事件身份或摘要冲突 | 存储保持未就绪；禁止猜测修复 |
| `STOR-NEG-09` | 水位空洞、回退或跨坐标混用 | 阻断新鲜度敏感可见性；要求协调修复 |
| `STOR-NEG-12` | 企图将 `Accepted` 直接提升为 `Compiled`/`Published`/`Applied` | 拒绝状态提升；要求经由所属生命周期迁移 |

## 6. 变更控制

对 EventStore 原子写集合、回填规则或水位交接的任何规范性修改，均必须同步更新中英文镜像。
