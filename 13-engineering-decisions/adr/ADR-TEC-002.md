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

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

本地容灾需要低运维开销的连续 WAL 归档，并明确恢复点目标。

## Decision

Phase 1 采用内容寻址本地文件、租约认领的幂等 Worker 与 Litestream v0.5 异步 WAL PITR（RPO > 0）；SQLite Outbox 原子边界遵循 ADR-TEC-001。PostgreSQL CDC / 持久消息队列仅为 Phase 2 待 Owner 评审的候选，并非既定选择；后端选型仍开放，遵循 Storage 契约 §2.3。

## Considered Options

- **否决**：双写独立队列（缺乏原子性，易产生幽灵任务）；将 Litestream 宣称为零丢失 HA（违背异步 WAL 复制物理事实）。

## Consequences

保留版本化 SQL 迁移与兼容性校验义务；D/E/Storage 跨权威原子发布仍受对应规范门禁约束。

## Assumptions

本地文件系统支持 `fsync` 语义；对象存储用于 Litestream 远端 WAL 归档且独立于主宿主故障域。
