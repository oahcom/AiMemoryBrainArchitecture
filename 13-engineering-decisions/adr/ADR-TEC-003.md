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

# ADR-TEC-003：词法搜索与全文索引选型

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

Phase 1 需要在零额外进程前提下保证词法检索与 ForgetFence/主库事务严格一致；当语料规模或复杂分词需求超出 FTS5 时，需纯 Rust 原生替代方案。

## Decision

提议在 Phase 1 本地词法检索中选用 SQLite FTS5（与主库同事务一致），严格保留蓝图限定：既有冻结状态仅适用于初始 E2E-VS-01 原型，不构成生产环境强制基线，也不冻结索引架构；面向高吞吐或复杂多语言分词的 Tantivy（Rust）演进路径仍为候选方案，待 Owner 评估与冻结签批。

## Considered Options

- **否决**：Elasticsearch/OpenSearch 作为 Phase 1 默认依赖（JVM 运维与内存开销违背 Local-First 定位）。

## Consequences

Tantivy 必须遵循 F 的单向 `IndexWatermark` 依赖（`01-system-architecture/system-boundaries.md` §16.5）；Forget 抑制遵循 D 规范契约 §§10.1–10.3。水位仅表示索引新鲜度，不构成 Forget 证明。

## Assumptions

Phase 1 中文/多语言分词精度在 FTS5 tokenizer 能力范围内可接受；Tantivy 切换不改变上层 `RetrievalChannel` 端口契约。
