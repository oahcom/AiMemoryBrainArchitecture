---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-004：向量索引、混合检索与时序图谱架构

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

需要兼顾端侧轻量化混合检索与云端大规模图谱联想，同时避免依赖不可维护的图引擎。

## Decision

严禁依赖已归档只读的 KuzuDB。词法检索遵循 ADR-TEC-003；Phase 1 向量检索采用 sqlite-vec（<=10万向量）或 LanceDB（>10万）及 SQLite 双时态邻接表/递归 CTE；Phase 2 采用 PostgreSQL `pgvectorscale`（StreamingDiskANN）或 Qdrant 1.20+（原生 BM25 + 加权 RRF）+ Graphiti，并融合 HippoRAG 2 段落-事实 PPR。

## Considered Options

- **否决**：KuzuDB（2025-10-10 归档只读，零维护保障）；独立 Neo4j 作为 Phase 1 默认（重运维）。

## Consequences

外置向量投影 MUST 遵循 F 的单向 `IndexWatermark` 依赖（`01-system-architecture/system-boundaries.md` §16.5；SQLite 向量适配器中映射为 `VectorWatermark`）；Forget 可见性/擦除遵循 D 的规范契约 `01-system-architecture/forget-fence-and-completion-contract.md` §§10.1–10.3。水位不是 Forget 证明。

`VectorWatermark` 仅是由 Owner F 已发布的 `IndexWatermark` 事件派生的、可重建且非权威的适配器投影。向量适配器 MUST NOT 自行签发、递增、重新编号或替代 D/E/F 的任何权威水位值。上游生产者 MUST NOT 读取 `VectorWatermark`，也不得将其作为发布前置条件；发布前置条件仅由 D/E/F 权威契约规定。

## Assumptions

双时态图遍历深度在 Phase 1 有界（适配 SQLite 递归 CTE）；跨引擎融合分数不绕过硬权限与 ForgetFence 过滤。
