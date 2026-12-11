---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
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
      last_verification_note: null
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/memory-source-provenance-contract.md"
    en: "docs/en/02-domain-model/memory-source-provenance-contract.md"
    zh-CN: null
---
- 源规范：[`02-domain-model/memory-source-provenance-contract.md`](../../../02-domain-model/memory-source-provenance-contract.md)
- 源版本：570755c051f5e13ec56e41bfc35c4654dfb93ce3

# MemorySource 与 Provenance 源边规范权威契约（`#1168`）

- **跟踪 Issue**：`#1168`（`arch-core`，Domain Model）
- **Work Item**：`AID-2027-1090`
- **零冲突交付边界**：本规范为独立领域模型契约，明确定义 `MemorySource` 与 `Provenance.source_edges` 之间的语义权威、身份映射、基数、一致性不变量、授权与 Forget 闭包。不修改 `02-domain-model/core-entities.md`、`02-domain-model/relationships-and-provenance.md`、`02-domain-model/phase-2-domain-extension.md` 或 `crates/**`（Rust 字段完整性继续由 `#1105` 跟踪）。

## 1. 语义关系与权威数据源（SSOT）

1. **`Provenance`（`Provenance.source_edges[]`）是唯一的规范派生血缘权威**，覆盖所有 `MemoryVersion`、`ClaimRevision`、`RelationRevision`、`FactRevision` 与 `ContextVersion` 的 `source -> derived_target` 关系。
2. **`MemorySource` 是受约束的规范特化记录（绑定归因投影与类型化定位锚点）**，一对一绑定到底层某条 `Provenance.source_edges[]` 边，**不是**与之竞争的独立血缘真相。
3. 每条 `MemorySource` 必须携带不可变的 `provenance_edge_ref = (provenance_id, edge_index)`，指向其权威 `Provenance.source_edges[]` 条目。

## 2. 权威字段归属矩阵

| 字段组 | 权威载体 | 镜像 / 特化载体 | 冲突裁决规则 |
| --- | --- | --- | --- |
| 血缘身份（`provenance_id`、`target_ref`、`derivation_kind`、`method_version`、`derived_at`、`input_digests`、`parent_provenance_refs`） | `Provenance` | 通过 `MemorySource.provenance_edge_ref` 引用 | 以 `Provenance` 为权威；任何漂移副本必须 fail-closed 拒绝 |
| 边身份（精确版本化 `source_ref`、`source_role`、`edge_order`） | `Provenance.source_edges[edge_index]` | `MemorySource` 上的反规范化只读投影字段 | 以 `Provenance.source_edges` 为准；不一致时以 `MEMORY_SOURCE_PROVENANCE_DIVERGENCE` 拒绝读写 |
| 归因定位锚点（`memory_source_id`、`locator_spans[]`、`locator_uri`、`created_at`） | `MemorySource` | `Provenance` 无需存储 | 由 `MemorySource` 持有，并受 `provenance_edge_ref` 绑定约束 |
| 可见性与可用性（`scope_refs`、`availability_state`） | 由 `Provenance` 目标/源 Scope 与 `ForgetOperation` 状态联合约束 | 在 `MemorySource` 读取/查询路径强制执行 | `MemorySource.scope_refs` 必须为目标与源已授权 Scope 的子集；Forget 状态从 `Provenance` 原子级联 |

## 3. 规范不变量（`MSP-01` .. `MSP-06`）

- **`MSP-01`（禁止孤儿 `MemorySource`）**：创建或持久化缺少有效不可变 `Provenance` 或越界 `edge_index` 的 `MemorySource` 必须 fail-closed 拒绝（`ORPHAN_MEMORY_SOURCE_REJECTED`）。
- **`MSP-02`（精确字段一致）**：`MemorySource.source_ref`（精确版本化引用）、`MemorySource.target_ref` 与 `MemorySource.source_role` 必须与 `Provenance.source_edges[edge_index]` 完全一致；任何分歧必须 fail-closed（`MEMORY_SOURCE_PROVENANCE_DIVERGENCE`），严禁静默覆盖 `Provenance`。
- **`MSP-03`（有界基数与防重复膨胀）**：每条 `Provenance.source_edges[edge_index]` 至多映射 `0..1` 条规范 `MemorySource` 记录。同一 `(source_ref, target_ref, source_role)` 内的多个字节/行/区间定位必须收拢于 `MemorySource.locator_spans[]`，禁止生成重复 `MemorySource` 行。
- **`MSP-04`（不可变性与纠偏血缘）**：提交后 `Provenance` 与 `MemorySource` 均禁止原地修改。归因纠偏必须创建新 `Provenance` 修订（指向原 `parent_provenance_refs`）及对应的新绑定 `MemorySource`；历史回放精确解析当时的 `(Provenance, MemorySource)` 修订对。
- **`MSP-05`（重复信源独立性）**：认知独立性与回音室反膨胀评估必须基于规范 `Provenance` 祖先 DAG 根节点（`source_ref` + `parent_provenance_refs`）去重，严禁按 `MemorySource` 原始行数计数。
- **`MSP-06`（授权与全局 Forget 闭包）**：
  - **授权**：读取路径必须同时校验调用方 `Scope` 对 `MemorySource.scope_refs` 及底层 `Provenance` 目标/源 Scope 的授权；未授权条目 fail-closed 隐藏且不得泄露存在性。
  - **Forget 闭包**：全局遗忘（`ForgetOperation`）以 `Provenance.source_edges` 为权威依赖图遍历，并在同一 `fence_generation` 内将所有绑定 `MemorySource` 原子流转至 `availability_state = forgotten`（或墓碑/擦除态）。

## 4. 验证与一致性门禁（`GATE-MSP-01` .. `GATE-MSP-04`）

| 门禁编号 | 必需验证场景 | 预期 Fail-Closed 结果 |
| --- | --- | --- |
| `GATE-MSP-01` | 尝试持久化缺少或越界 `provenance_edge_ref` 的 `MemorySource` | 返回 `ORPHAN_MEMORY_SOURCE_REJECTED` 拒绝 |
| `GATE-MSP-02` | 尝试持久化或读取 `source_ref`/`source_role` 与 `Provenance.source_edges[edge_index]` 不一致的 `MemorySource` | 返回 `MEMORY_SOURCE_PROVENANCE_DIVERGENCE` 拒绝，且 `Provenance` 不变 |
| `GATE-MSP-03` | 多条 `MemorySource` 或多区间 locator 指向同一 `Provenance` 祖先根 | 独立性评分仅计 1 个规范信源根；同边重复 `MemorySource` 被拒绝 |
| `GATE-MSP-04` | 在 `fence_generation = G` 内对底层信源执行 `ForgetOperation` | `Provenance` 遍历在围栏 `G` 完成前将所有绑定 `MemorySource` 原子标记为 `forgotten` |
