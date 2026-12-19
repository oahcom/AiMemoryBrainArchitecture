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

# ADR-TEC-008：可观测性、审计与遥测接口栈

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`；登记表 §6

## Context

跨层读写、遗忘与异步编译需要端到端关联追踪。

## Decision

统一采用 OpenTelemetry `traceparent`/`tracestate`/`baggage`（MCP SEP-414 `_meta` 透传）、Rust `tracing` + `metrics` 门面及 Prometheus/OTLP 导出。

## Considered Options

- **否决**：私有不可互通的关联头格式；含记忆正文或未脱敏敏感字段的遥测（违反下述防泄漏规则）。

## Consequences

实现端到端延迟与故障归因可观测；所有遥测与审计输出 MUST（必须）遵守防泄漏红线（仅记录不透明 ID、纪元、错误码与摘要）。

## Assumptions

OTLP/Prometheus 导出器为可插拔部署组件，离线 Local-First 模式可零外部依赖运行本地结构化日志。
