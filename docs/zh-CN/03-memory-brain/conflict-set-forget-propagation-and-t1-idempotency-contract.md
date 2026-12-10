---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-brain"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3248"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "ConflictSet/TypedSupersedes 遗忘传播与 Forget T1 幂等重入等价性的纯逻辑架构契约。"
    usage_status: "Active"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "ConflictSet 唯一状态枚举、TypedSupersedes 遗忘传播与 Forget T1 幂等重入等价性"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md"
    en: "docs/en/03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md"
    zh-CN: null
---

- Source: [Canonical specification](../../../03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md)
- Source revision: f4de21e19058dd71879b749a1179903c215e85a8

# ConflictSet/TypedSupersedes 遗忘传播与 Forget T1 幂等重入契约

- 规范 ID：BRAIN-CSFP-T1-001
- 版本：1.0
- 关联 Issue：#3248
- 状态：规范性设计，Under-Review，等待正式批准。
- 范围：`ConflictSet` 权威状态枚举 SSOT、权威 Forget/Tombstone 向 `ConflictSet` 与 `TypedSupersedes` 的传播、fail-closed 访问门控，以及 Forget T1 幂等重入等价性。
- 非声明：本文不绑定任何存储引擎、表结构或运行时代码，不宣称实现符合性。

## 1. `ConflictSet` 状态枚举单一事实源（SSOT）

在 `02-domain-model` 与 `03-memory-brain` 之间，`ConflictSet` 唯一权威逻辑生命周期枚举冻结为：

- `open`：存在两条及以上活跃且未被遗忘的冲突声明/记忆等待裁决。
- `resolved`：权威裁决已选定胜出声明/谱系，并替代或降级竞争成员。
- `accepted_coexistence`：权威裁决明确允许竞争声明在受限范围/上下文规则下共存。

持久化层的分歧标签（如 `Adjudicated` 或 `Closed`）不具权威性，不得引入独立语义状态。任何持久化适配器均必须将存储表示无损映射至 `{open, resolved, accepted_coexistence}`，并在遇到未识别状态标记时必须 fail-closed 拒绝。

## 2. `ConflictSet` 与 `TypedSupersedes` 的 Fail-Closed 门控

冲突结构与替代边携带受保护声明的派生引用，必须遵守与规范记忆记录同等的权威门控：

1. 对 `ConflictSet` 或 `TypedSupersedes` 的每次读取、写入、裁决或投影，在返回或变更状态前必须强制校验活跃的 Domain D `ForgetFence`、Owner I `PermissionEpoch` 与 `RestoreFenced` 门控。
2. 当 `ForgetFence`、`PermissionEpoch` 或恢复锚点权威缺失、过期或不可验证时，对受影响 `ConflictSet` 与 `TypedSupersedes` 记录的访问必须 fail-closed 阻断。
3. 持久化层不得经由冲突聚合体或替代边暴露已遗忘成员的载荷、摘要、来源摘录或存在性元数据。

## 3. 权威 Forget/Tombstone 传播规则

当 `ConflictSet` 引用的任一 `Claim`/`Memory` 或 `TypedSupersedes` 边的任一端点被权威 `ForgetFence`/Tombstone 覆盖时：

1. **聚合载荷擦除**：在 T1 同步失效边界内，必须从 `ConflictSet` 聚合体中清除已遗忘成员的内容、摘要、摘录与标识性元数据。
2. **`TypedSupersedes` 边失效**：凡源端或目标端被权威 Forget Tombstone 覆盖的 `TypedSupersedes` 边，均必须失效并从谱系遍历、检索与冲突消解中排除。
3. **裁决作废与重算**：若受影响 `ConflictSet` 处于 `resolved` 或 `accepted_coexistence`，且被遗忘成员对原裁决起决定性作用，或导致剩余活跃未遗忘成员少于两条，则原裁决必须作废，且不得继续保持权威效用。若仍剩余两条及以上冲突活跃成员，该集合必须回退至 `open` 重新裁决；若剩余活跃成员不足两条，该冲突集合必须清理退场且不泄露已遗忘成员信息。

## 4. Forget T1 同步失效集合与幂等重入等价性

Forget T1 定义单一完整的逻辑同步失效集合，必须在 T1 提交边界内原子执行：

- （a）对覆盖目标执行遗忘生命周期投影；
- （b）同步清除主持久化制品与派生制品，包含 `ConflictSet` 成员/聚合擦除与 `TypedSupersedes` 边失效；
- （c）同步失效覆盖遗忘目标的派生向量索引与检索索引条目；
- （d）持久化入队异步下游清理意图。

**全量等价重入不变量：** 在既有 `ForgetFence` 下幂等重入 Forget T1 时，必须执行与首次 T1 执行完全等价的完整同步失效集合 `（a）–（d）`。重入分支不得假定先前执行已完成而跳过同步向量/派生索引失效或 `ConflictSet`/`TypedSupersedes` 擦除。

## 5. 规范不变量（`CSFP-I01`–`CSFP-I06`）与负向向量

- `CSFP-I01`：`{open, resolved, accepted_coexistence}` 为 `ConflictSet` 唯一权威状态枚举。
- `CSFP-I02`：所有 `ConflictSet` 与 `TypedSupersedes` 操作均对 `ForgetFence`、`PermissionEpoch` 与 `RestoreFenced` 执行 fail-closed 门控。
- `CSFP-I03`：已遗忘成员在 `ConflictSet` 聚合体中不留任何可恢复载荷、摘要或元数据。
- `CSFP-I04`：凡触及已遗忘端点的 `TypedSupersedes` 边均失效并排除出遍历路径。
- `CSFP-I05`：遗忘决定性成员将作废既有的 `resolved`/`accepted_coexistence` 裁决。
- `CSFP-I06`：Forget T1 幂等重入执行完整同步失效集合（含向量/派生索引失效），零跳步。

| 向量 | 输入 / 故障 | 必需结果 |
|---|---|---|
| `CSFP-NEG-01` | 持久化层返回未识别或分歧状态（`Adjudicated`/`Closed`） | fail-closed；拒绝未映射状态标记 |
| `CSFP-NEG-02` | `RestoreFenced` 或 `ForgetFence` 权威缺失时读写 `ConflictSet` | fail-closed；零读取且零变更 |
| `CSFP-NEG-03` | 遗忘覆盖 `resolved` 状态 `ConflictSet` 成员 | 擦除聚合载荷，作废原裁决，按剩余成员重开或退场且零泄露 |
| `CSFP-NEG-04` | 遗忘覆盖 `TypedSupersedes` 源端或目标端 | 边失效并从谱系/检索中排除 |
| `CSFP-NEG-05` | 存在带外遗留向量索引条目时触发 Forget T1 幂等重入 | 执行完整 `（a）–（d）` 集合并同步失效遗留向量索引条目 |
| `CSFP-NEG-06` | 重入分支因围栏已存在而企图跳过索引失效 | 按违反 `CSFP-I06` 契约拒绝 |

## 6. 变更控制与非目标

对本契约的任何规范性修订均必须同步更新中英文镜像。本文不修改实现代码、CI 脚本、工作项索引或既有在途 PR 文件。
