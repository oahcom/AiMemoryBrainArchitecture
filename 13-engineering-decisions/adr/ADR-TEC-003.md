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

- **Status**：`PROPOSED`（候选 2026 选型基线，待对应 Owner 独立评审与冻结签批；本文创建不等于已批准或已实现）
- **Related Issue**：`#3142`（关联 `#1865`、`13-engineering-decisions/decision-register.md` §6）

## Context

Phase 1 需要在零额外进程前提下保证词法检索与 ForgetFence/主库事务严格一致；当语料规模或复杂分词需求超出 FTS5 时，需纯 Rust 原生替代方案。

## Decision

Phase 1 锁定 SQLite FTS5（与主库同事务一致）；高吞吐或复杂多语言分词演进锁定 Tantivy（Rust）。

## Considered Options

- **已选（Phase 1）**：SQLite FTS5（同库事务一致）。
- **已选（演进）**：Tantivy（Rust 原生全文检索引擎）。
- **否决**：Elasticsearch/OpenSearch 作为 Phase 1 默认依赖（JVM 运维与内存开销违背 Local-First 定位）。

## Consequences

Phase 1 消除主库与词法索引双写漂移；演进至 Tantivy 时必须接入统一 `IndexWatermark` 与 `ForgetFence` 门控以防过期结果泄露。

## Assumptions

Phase 1 中文/多语言分词精度在 FTS5 tokenizer 能力范围内可接受；Tantivy 切换不改变上层 `RetrievalChannel` 端口契约。
