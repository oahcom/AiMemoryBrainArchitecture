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

# ADR-TEC-002：规范持久化、Outbox 与容灾布局

- **Status**：`PROPOSED`（候选 2026 选型基线，待对应 Owner 独立评审与冻结签批；本文创建不等于已批准或已实现）
- **Related Issue**：`#3142`（关联 `#1865`、`13-engineering-decisions/decision-register.md` §6）

## Context

事件接收与编译意图必须原子落盘以防“事件已确认但编译任务丢失”；本地容灾需要轻量连续 WAL 归档，但必须诚实区分异步 PITR 与零丢失高可用。

## Decision

单事务原子落盘 + 租约认领幂等消费 + Litestream v0.5 异步 PITR（明确其为异步 DR 而非零丢失 HA）；云端演进切换 PostgreSQL CDC / 消息队列。

## Considered Options

- **已选（Phase 1）**：内容寻址本地文件 + SQLite 同库 Transactional Outbox + 租约认领幂等 Worker + Litestream v0.5 异步 PITR。
- **已选（Phase 2）**：PostgreSQL CDC / 持久消息队列。
- **否决**：双写独立队列（缺乏原子性，易产生幽灵任务）；将 Litestream 宣称为零丢失 HA（违背异步 WAL 复制物理事实）。

## Consequences

明确 RPO > 0 的异步容灾边界；保留版本化 SQL 迁移与兼容性校验义务；D/E/Storage 跨权威原子发布契约仍受对应规范门禁约束。

## Assumptions

本地文件系统支持 `fsync` 语义；对象存储用于 Litestream 远端 WAL 归档且独立于主宿主故障域。
