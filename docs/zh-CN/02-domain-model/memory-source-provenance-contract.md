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
    canonical_conflict_status: Under-Review
    normative_status: Informative
  bilingual_counterpart:
    source: "02-domain-model/memory-source-provenance-contract.md"
    en: "docs/en/02-domain-model/memory-source-provenance-contract.md"
    zh-CN: null
---
- 源规范：[`02-domain-model/memory-source-provenance-contract.md`](../../../02-domain-model/memory-source-provenance-contract.md)
- 源版本： 5dfa2b7c4b1829e5a650bf1a7421affa5f1a5332

# MemorySource 与 Provenance 源边规范权威契约（`#1168`）

- **跟踪 Issue**：`#1168`（`arch-core`，Domain Model）
- **Work Item**：`AID-2027-1090`
- **零冲突交付边界**：本规范为独立领域模型契约，明确定义 `MemorySource` 与 `Provenance.source_edges` 之间的语义权威、身份映射、基数、一致性不变量、授权与 Forget 闭包。不修改 `02-domain-model/core-entities.md`、`02-domain-model/relationships-and-provenance.md`、`02-domain-model/phase-2-domain-extension.md` 或 `crates/**`（Rust 字段完整性继续由 `#1105` 跟踪）。

## 1. 语义关系与权威数据源（SSOT）

1. **`Provenance`（`Provenance.source_edges[]`）是唯一的规范派生血缘权威**，覆盖所有 `MemoryVersion`、`ClaimRevision`、`RelationRevision`、`FactRevision` 与 `ContextVersion` 的 `source -> derived_target` 关系。
2. **`MemorySource` 是受约束的规范特化记录**，一对一绑定到底层某条 `Provenance.source_edges[]` 边，仅复述 `role`、`source_ref` 与 `memory_source_id`（与 `#1168` Owner Decision C1 #4 及 `crates/memory-domain/src/lib.rs:437-441` 一致）；**不是**与之竞争的独立血缘真相，亦不单独持有 locator、Scope、time、availability 或 digest 权威。
3. 每条 `MemorySource` 必须通过外部不可变关联 `provenance_edge_ref = (provenance_id, edge_index)` 绑定至其权威 `Provenance.source_edges[]` 条目（保持 `crates/memory-domain/src/lib.rs:437-441` 现有三字段 Rust 结构；后续 `#1105` 中任何持久化字段演进均须保持严格一对一绑定语义）。
4. **候选优先级与历史文本衔接**：依据 `#1168` Owner Decision C1 #4，本草案/候选（Draft/Candidate）契约定义了 `MemorySource` 与 `Provenance.source_edges` 字段归属及基数的目标模型。`02-domain-model/core-entities.md:225`、`02-domain-model/relationships-and-provenance.md:158` 与 `02-domain-model/phase-2-domain-extension.md:161` 中将 `locator`、`Scope`、`time`、`availability` 或 `digest` 归属给 `MemorySource` 的历史表述仍处于协调评审状态（`canonical_conflict_status: Under-Review`）；正式取代与提升为规范性权威须待 Owner B 正式批准并完成上述历史文档的合入后同步更新（为严守零冲突交付边界，本 PR 不修改上述在途文件）。与 `02-domain-model/relationships-and-provenance.md` §12.1（Bug-03）对齐，源级定位符、采集/记录时间、完整性摘要、`Scope` 及源可用性/撤回状态继续由 `Evidence`（源级）独占权威持有；`Provenance`（因果血缘）仅持有派生血缘身份与直接 `source_edges` 引用（含可选边级区间选区），严禁复制或取代 `Evidence` 的源级权威。

## 2. 权威字段归属矩阵

| 字段组 | 权威载体 | 镜像 / 特化载体 | 冲突裁决规则 |
| --- | --- | --- | --- |
| 血缘身份（`provenance_id`、`target_ref`、`derivation_kind`、`method_version`、`derived_at`、`input_digests`、`parent_provenance_refs`） | `Provenance` | 通过 `MemorySource.provenance_edge_ref` 引用 | 以 `Provenance` 为权威；任何漂移副本必须 fail-closed 拒绝 |
| 边身份与复述字段（精确版本化 `source_ref`、`role` / `source_role`、`edge_order`） | `Provenance.source_edges[edge_index]` | `MemorySource` 仅复述 `role`、`source_ref` 与 `memory_source_id` | 以 `Provenance.source_edges` 为准；不一致时以 `MEMORY_SOURCE_PROVENANCE_DIVERGENCE` 拒绝读写 |
| 源级定位、时间与完整性摘要（`locator_uri` / 载荷定位符、采集/记录 `time` / `created_at`、完整性 `digest`）与边级区间选区（`locator_spans[]`） | `Evidence`（依据 `relationships-and-provenance.md` §12.1 为 `locator_uri`、采集/记录时间与完整性摘要的源级权威载体）；`Provenance.source_edges[edge_index]` 仅携带 `source_ref` 与指向该 `Evidence` 的可选边级区间选区（`locator_spans[]`） | 不归 `MemorySource` 持有（`MemorySource` 仅复述 `role`、`source_ref`、`memory_source_id`） | `Evidence` 为源级定位、时间与完整性摘要的权威载体；`Provenance.source_edges` 严禁重定义或覆盖源级 `Evidence` 字段，任何偏离投影或无法解析的 `source_ref` 必须 fail-closed 拒绝 |
| 源可见性与可用性（`Scope` / `scope_refs`、`availability` / `availability_state` / 撤回状态） | `Evidence`（依据 `relationships-and-provenance.md` §12.1 为源级 `Scope` 与可用性/撤回状态的权威载体），结合 `Provenance` 目标 `Scope` 与 `ForgetOperation` 状态联合求值 | 不归 `MemorySource` 或 `Provenance.source_edges` 独立持有；遍历、独立性、授权、回放与 Forget 通过 `Provenance.source_edges` 解析权威源 `Evidence` | `Evidence` 为源级 `Scope` 与 `availability_state` 的权威载体，`Provenance.source_edges` 为遍历与 Forget 依赖发现的权威因果边集；授权执行归属 Owner I，原子 Forget/提交语义仍为 `PENDING CROSS-OWNER DECISION`（Owner D，见 `phase-2-domain-extension.md`） |

## 3. 规范不变量（`MSP-01` .. `MSP-06`）

- **`MSP-01`（禁止孤儿 `MemorySource`）**：创建或持久化缺少有效不可变 `Provenance` 或越界 `edge_index` 的 `MemorySource` 必须 fail-closed 拒绝（`ORPHAN_MEMORY_SOURCE_REJECTED`）。
- **`MSP-02`（精确字段与目标一致）**：`MemorySource` 仅复述 `role`、`source_ref`（精确版本化引用）与 `memory_source_id`；其复述的 `source_ref` 与 `role` 必须与 `Provenance.source_edges[edge_index]` 完全一致，且所属 `Provenance.target_ref`（唯一目标权威）必须与归属 `MemoryVersion` 或派生目标完全一致。任何源、角色或目标分歧均须 fail-closed（`MEMORY_SOURCE_PROVENANCE_DIVERGENCE`），严禁静默覆盖 `Provenance`。
- **`MSP-03`（条件基数与防重复膨胀）**：`Provenance.source_edges[edge_index]` 与 `MemorySource` 之间的基数严格按派生目标类型区分：(a) 目标为 `Memory` / `MemoryVersion` 的每条 `Provenance.source_edges[edge_index]` 必须映射**恰好 `1` 条（`1..1`）**规范 `MemorySource` 记录（缺失须以 `MISSING_MEMORY_SOURCE_FOR_MEMORY_TARGET` fail-closed 拒绝）；(b) 目标**非** `Memory` / `MemoryVersion`（如 `ClaimRevision`、`RelationRevision`、`FactRevision`、`ContextVersion`）的每条 `Provenance.source_edges[edge_index]` 允许映射 **`0` 条（`0..0`）** `MemorySource` 记录；(c) 任何 `MemorySource` 均不得脱离**恰好 `1` 条**底层 `Provenance.source_edges[edge_index]` 条目独立存在（`ORPHAN_MEMORY_SOURCE_REJECTED`）。同一 `(source_ref, target_ref, role)` 内的多个字节/行/区间定位必须收拢于边级区间选区（`Provenance.source_edges[edge_index].locator_spans[]`，依据 `relationships-and-provenance.md` §12.1 指向源级权威 `Evidence` 定位符），禁止生成重复 `MemorySource` 行。
- **`MSP-04`（不可变性与纠偏血缘）**：提交后 `Provenance` 与 `MemorySource` 均禁止原地修改。归因纠偏必须创建新 `Provenance` 修订（指向原 `parent_provenance_refs`）及对应的新绑定 `MemorySource`；历史回放精确解析当时的 `(Provenance, MemorySource)` 修订对。
- **`MSP-05`（重复来源独立性与累积来源身份契约）**：认知独立性与反回音室膨胀校验 MUST 与 `02-domain-model/relationships-and-provenance.md` §6 在全部三个必需维度上累积适用：（1）规范 `Provenance` 祖先 DAG 根集合（`source_ref` + `parent_provenance_refs`，派生边严格 DAG 无环与循环拒绝遵循 `02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md`）；（2）完整的 `CanonicalSourceIdentity` 三元组 `(identity_namespace, normalized_key, normalization_profile_version)`；（3）在已登记规范化 profile 下的 `CanonicalSourceVersionIdentity`（通过已登记别名映射识别镜像、转载与派生副本，跨 profile 归并仅允许基于显式、不可变且可审计的 profile 映射）。严禁将原始 `MemorySource` 行数视作独立支撑；任何未知、不可用或无法验证的来源身份、版本键或跨 profile 映射均 MUST fail-closed 归为 `UNKNOWN`，不得计入独立支撑。
- **`MSP-06`（授权与全局 Forget 闭包）**：
  - **授权**：遍历、独立性、授权与历史回放必须统一读取 `Provenance.source_edges` 作为权威因果边集，并从权威 `Evidence` 记录（`02-domain-model/relationships-and-provenance.md` §12.1）解析源级 `Scope` 与 `availability_state`；调用方 `Scope` 授权执行与存在性隐藏规则归属 Owner I 安全与治理契约管辖，本契约不单方面裁决（对齐 `02-domain-model/phase-2-domain-extension.md`）。
  - **Forget 闭包**：全局遗忘（`ForgetOperation`）必须以 `Provenance.source_edges` 为权威依赖边集进行登记与遍历，同时在权威 `Evidence` 记录（`02-domain-model/relationships-and-provenance.md` §12.1）上求值源可用性/撤回状态；源级可用性流转与绑定 `MemorySource` 投影更新是否在同一 `fence_generation` 内原子提交，仍属于 Owner D 的 `PENDING CROSS-OWNER DECISION`（见 `02-domain-model/phase-2-domain-extension.md`），不得在本契约中视为单方面冻结的运行时保证。

## 4. 验证与一致性门禁（`GATE-MSP-01` .. `GATE-MSP-04`）

> **Stage 1 边界说明**：`GATE-MSP-01` .. `GATE-MSP-04` 为 **Stage 1 纯架构规范验收标准**；可执行运行时一致性测试留待 Stage 2/3 Rust 实现工作项（由 `#1105` 跟踪）落地，本纯文档 PR 不主张亦不要求可执行运行时测试。

| 门禁编号 | 必需验证场景 | 预期 Fail-Closed 结果 |
| --- | --- | --- |
| `GATE-MSP-01` | 尝试持久化缺少或越界 `provenance_edge_ref` 的 `MemorySource` | 返回 `ORPHAN_MEMORY_SOURCE_REJECTED` 拒绝 |
| `GATE-MSP-02` | 尝试持久化或读取 `source_ref`、`source_role` 与 `Provenance.source_edges[edge_index]` 不一致，或归属目标与 `Provenance.target_ref` 不一致的 `MemorySource` | 返回 `MEMORY_SOURCE_PROVENANCE_DIVERGENCE` 拒绝，且 `Provenance` 不变 |
| `GATE-MSP-03` | 两条 `MemorySource` 或多段定位符指向同一 `Provenance` 祖先根，或不同 `Provenance` ID / 不同定位符解析到同一 `CanonicalSourceIdentity` / `CanonicalSourceVersionIdentity`，或存在未映射/未知规范化 profile | 独立性评分仅计作单一规范来源；同边重复 `MemorySource` 被拒绝；未知或未映射的身份/profile 执行 fail-closed 归为 `UNKNOWN` |
| `GATE-MSP-04` | 对底层信源执行 `ForgetOperation` 依赖登记与遍历 | 遍历严格通过 `Provenance.source_edges` 解析全部绑定 `MemorySource` 目标（同 `fence_generation` 原子提交语义留待 Owner D 跨 Owner 验收） |
