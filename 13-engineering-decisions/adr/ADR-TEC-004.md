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

- **Status**：`PROPOSED`（候选 2026 选型基线，待对应 Owner 独立评审与冻结签批；本文创建不等于已批准或已实现）
- **Related Issue**：`#3142`（关联 `#1865`、`13-engineering-decisions/decision-register.md` §6）

## Context

上游 KuzuDB 已于 2025-10-10 正式归档只读，继续绑定将引发不可维护的供应链风险；同时需要兼顾端侧轻量化混合检索与云端大规模图谱联想演进。

## Decision

严禁依赖已归档只读的 KuzuDB；Phase 1 采用 FTS5 + LanceDB（>10万向量）/ sqlite-vec（<=10万）+ SQLite 双时态邻接表/递归 CTE；Phase 2 采用 PostgreSQL pgvectorscale 或 Qdrant 1.20+ + Graphiti，融合 HippoRAG 2 PPR 联想。

## Considered Options

- **已选（Phase 1）**：SQLite FTS5 + LanceDB（>10万向量）/ sqlite-vec（<=10万）+ SQLite 双时态邻接表与递归 CTE。
- **已选（Phase 2）**：PostgreSQL `pgvectorscale`（StreamingDiskANN）或 Qdrant 1.20+（原生 BM25 + 加权 RRF）+ Graphiti，融合 HippoRAG 2 段落-事实 PPR 联想。
- **否决**：KuzuDB（2025-10-10 归档只读，零维护保障）；独立 Neo4j 作为 Phase 1 默认（重运维）。

## Consequences

彻底规避 KuzuDB 停维暗坑；外置向量索引（LanceDB/Qdrant）MUST（必须）受 `VectorWatermark` 与 Forget 物理/逻辑擦除门控约束，防止幽灵向量残留。

## Assumptions

双时态图遍历深度在 Phase 1 有界（适配 SQLite 递归 CTE）；跨引擎融合分数不绕过硬权限与 ForgetFence 过滤。
