---
document_metadata:
  steward: Architecture Governance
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
    source: 02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md
    en: docs/en/02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md
    zh-CN: null
---

- 源规范：[02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md](../../../02-domain-model/provenance-cycle-inverse-traversal-and-lineage-compaction-contract.md)
- 源版本：7d581ee2519497c296f3d948f123770bf8ab8fb0

# 溯源环路策略、反向遍历水位屏障与 CPR 保真血缘压缩契约（CM15-02）

## 1. 范围、责任方、不变量与无重叠边界
- **范围**：收口 `#3418`（`CM15-02`），补齐 `02-domain-model/relationships-and-provenance.md` 与 `04-memory-compiler/compiler-overview.md`（`INT-P1-06`）三项溯源治理契约：双层 `ProvenanceCyclePolicy`、单写者 `CanonicalEdgeAndInverseViewContract` 及 CPR 保真 `LineageCompactionContract`；与 `CM14`（`#3389`）、`SR17`（`#3412`）零重叠。
- **责任方**：主责 `Owner B`（Domain Model）；协同会签 `Owner E`（Memory Compiler）及 `Owner D`（Governance）。
- **不变量**：强制满足 `I-05`、`I-13`、`I-14`、`I-19`、`I-20` 及 `I-23`/`I-24`。向 `relationships-and-provenance.md` 与 `compiler-overview.md` 补充反链指针延后至重叠 Open PR 合入后的阶段二执行。

## 2. `ProvenanceCyclePolicy`（双层环路治理）
- **派生边严格 DAG（硬拒绝）**：`DERIVED_FROM`、`COMPILED_FROM`、`SUMMARIZED_FROM` 与 `REFLECTED_FROM` 构成严格有向无环图；写入检测到环路必须原子硬拒绝，并向 Owner D 审计流发射 `PROVENANCE_CYCLE_REJECTED` 事件（含 `scope_id`、`cycle_edge_refs[]`、`rejected_write_id`）。
- **语义边有界成环 + 根集幂等阻尼**：`REFERENCES` 与 `CORROBORATES` 允许有界环路（声明 `max_traversal_depth` 与已访问节点集），但置信度聚合强制满足 **Root-Set Idempotence**：当多条互证路径收敛到同一底层根证据集合时，环路边际置信度增益强制为 `0.0`，并标记 `CIRCULAR_CORROBORATION_DAMPENED`。

## 3. `CanonicalEdgeAndInverseViewContract`（单写者规范边表与水位屏障）
- `canonical_provenance_edges` 为唯一写入权威源；`inverse_provenance_view` 为异步/近实时投影索引。
- 维护 per-scope 单调水位线 `inverse_sync_watermark_lsn`；任何锚定目标写入序号 `T_lsn` 的 Forget 级联扫描（`I-20`）完成前必须校验 `inverse_sync_watermark_lsn >= T_lsn`，否则进入 `WAIT_FOR_INVERSE_BARRIER` 重试态，严禁在视图滞后时宣告 Forget 完成。

## 4. `LineageCompactionContract`（CPR 保真血缘压缩与硬否决门）
- **触发阈值**：仅当同时满足 `chain_depth >= min_chain_depth`（下限 `4`，默认 `6`）且中间节点龄期 `age >= min_age`（下限 `24h`，默认 `168h`）时允许进入压缩候选。
- **CPR 保真要求（因果保真归约）**：压缩产物必须保留完整 `root_evidence_anchors[]` 列表，并建立从压缩后节点到全部根证据的 **1-hop 直接锚定边**（确保 `I-05`/`I-19` 与 Forget 反向直达不退化）。
- **Hard Veto（不可绕过硬否决条件，命中任一即中止）**：
  1. 链上任一节点存在活跃 Forget Fence 或遗忘执行中（`I-20`）；
  2. 链上任一节点关联未关闭（`OPEN`）的 `ConflictSet`（`I-14`）；
  3. 链上节点跨越不同 `scope_id`（`I-13`）；
  4. 任一节点携带 `legal_hold == true` 标记。

## 5. 可证伪验收门禁（`GATE-CM-PRV-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-PRV-01` | 双层边分类与审计事件 | 明确区分 4 类严格 DAG 派生边与 2 类有界语义边，并定义 `PROVENANCE_CYCLE_REJECTED` 事件。 |
| `GATE-CM-PRV-02` | 根集幂等阻尼 | 语义互证环路边际置信度增益严格为 `0.0` 并标记 `CIRCULAR_CORROBORATION_DAMPENED`。 |
| `GATE-CM-PRV-03` | Forget 反向水位屏障（`I-20`） | 强制校验 `inverse_sync_watermark_lsn >= T_lsn`（滞后进 `WAIT_FOR_INVERSE_BARRIER`），`0` 提前宣告完成。 |
| `GATE-CM-PRV-04` | CPR 压缩阈值与 1-hop 锚边 | 明确 `min_chain_depth >= 4`（默认 `6`）、`min_age >= 24h`（默认 `168h`）及 `root_evidence_anchors[]` + 1-hop 锚边。 |
| `GATE-CM-PRV-05` | 四项不可绕过硬否决 | 活跃 Forget、`OPEN` `ConflictSet`、跨 `scope_id` 与 `legal_hold` 全部硬否决且无绕过开关。 |
| `GATE-CM-PRV-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 语义与标识符 `100%` 对齐。 |
