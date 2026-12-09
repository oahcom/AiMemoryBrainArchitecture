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

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

Phase 1 要求零外部运维的本地 ACID 事务；Phase 2 多写者云端部署要求成熟 MVCC 与高可用生态。

## Decision

Phase 1 本地单节点原型/设计基线拟采用 Storage 候选契约 §2.3 的 `SQLiteDurabilityProfile-V1`（单一 `brain.sqlite` 上的 SQLite WAL、短物理事务及持久化 Intent/Lease 状态机），遵循蓝图与登记表 §6 保持 `CANDIDATE / TO_VALIDATE` 资格，待 Owner 独立评审与原型验证后再行冻结；Phase 2 多后端演进选型（例如 PostgreSQL）同样保持 `CANDIDATE` 开放状态，尚未选定。Turso/libSQL 不作为核心依赖。

## Considered Options

- **否决**：libSQL（独立 SQLite 分支）与 Turso Database（独立 Rust 重写引擎，仍处于 pre-1.0；其各项功能具有实验性，尚未达到 1.0 GA），不作为核心依赖；此外，Turso Database 的成熟度与稳定性风险，以及收购后的路线与治理不确定性，均不符合本 ADR 的核心依赖要求；嵌入式 KV 仅存储（缺乏关系约束与事务 Outbox 原子性）。

## Consequences

Phase 1 严禁在 SQLite 写事务内等待网络/协调器往返，统一通过持久化 Intent/Lease 状态机解耦；保持存储端口抽象，以便 Owner 若批准 PostgreSQL 候选时可平滑迁移。

## Assumptions

单机并发写吞吐受限于单写者模型（Phase 1 可接受）；若 Owner 后续选定 PostgreSQL，迁移不得改写上层领域契约。
