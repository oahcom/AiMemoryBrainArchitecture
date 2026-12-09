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

# ADR-TEC-001：主事务数据库与事务模型

- **Status**：`PROPOSED`（候选 2026 选型基线，待对应 Owner 独立评审与冻结签批；本文创建不等于已批准或已实现）
- **Related Issue**：`#3142`（关联 `#1865`、`13-engineering-decisions/decision-register.md` §6）

## Context

Phase 1 单机本地优先需要零外部运维、强 ACID 与同库原子 Outbox；Phase 2 多写者云端部署需要成熟 MVCC 与高可用生态。Turso（公司）于 2026-10-02 被 Supabase 收购；其独立项目包括 libSQL（独立的 SQLite 分支）和 Turso Database（Rust 重写版数据库引擎）。

## Decision

Phase 1 Local-First 锁定 SQLite WAL + 同库 Transactional Outbox；Phase 2 云端演进锁定 PostgreSQL（不采用 Turso/libSQL 作为核心依赖）。

## Considered Options

- **已选（Phase 1）**：SQLite WAL + 短物理事务（`BEGIN IMMEDIATE`）+ 同库 Transactional Outbox。
- **已选（Phase 2）**：PostgreSQL（MVCC + 成熟分区与 HA 生态）。
- **否决**：libSQL（独立 SQLite 分支）与 Turso Database（独立 Rust 重写引擎，仍处于 pre-1.0；其各项功能具有实验性，尚未达到 1.0 GA），不作为核心依赖；此外，Turso Database 的成熟度与稳定性风险，以及收购后的路线与治理不确定性，均不符合本 ADR 的核心依赖要求；嵌入式 KV 仅存储（缺乏关系约束与事务 Outbox 原子性）。

## Consequences

Phase 1 严禁在 SQLite 写事务内等待网络/协调器往返，统一通过持久化 Intent/Lease 状态机解耦；Phase 2 需保持存储端口抽象以平滑迁移至 PostgreSQL。

## Assumptions

单机并发写吞吐受限于单写者模型（Phase 1 可接受）；PostgreSQL 迁移不改写上层领域契约。
