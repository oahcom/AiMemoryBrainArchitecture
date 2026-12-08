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

# ADR-TEC-009：本地部署拓扑与七大六边形演进端口

- **Status**：`PROPOSED`（候选 2026 选型基线，待对应 Owner 独立评审与冻结签批；本文创建不等于已批准或已实现）
- **Related Issue**：`#3142`（关联 `#1865`、`13-engineering-decisions/decision-register.md` §6）

## Context

架构必须既能在单机零外部服务下稳定运行，又能在 Phase 2 替换为分布式存储、外置检索与独立授权控制面而不重写核心领域逻辑。

## Decision

确立 Local-First → Cloud-Native 演进的七大六边形端口边界，Phase 1 采用本地模块化单体 + 可选独立推理 Worker。

## Considered Options

- **已选**：Phase 1 本地模块化单体 + 可选推理 Worker，并强制冻结七大六边形端口：`ActorContext/PolicyGate`、`AdmissionJournal`、`CanonicalStore + ProjectionOwner`、`MemoryCompiler/ModelProvider`、`RetrievalChannel/ContextAssembler`、`AuditAndErasureLedger`、`StatelessProtocolAdapter`。
- **否决**：Phase 1 过早微服务拆分（引入无谓网络故障与部署复杂度）；无端口边界的直接 SQLite 渗透（锁死云端演进路径）。

## Consequences

在零分布式运维成本下保持清晰的架构演进接缝；本 ADR 与 C-DEC-005 各自独立、互不替代。

## Assumptions

所有跨层调用均经由强类型端口契约传递，禁止绕过 `PolicyGate` 或 `AuditAndErasureLedger`。
