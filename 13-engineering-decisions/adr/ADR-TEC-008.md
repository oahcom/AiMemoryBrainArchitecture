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

- **Status**：`PROPOSED`（候选 2026 选型基线，待对应 Owner 独立评审与冻结签批；本文创建不等于已批准或已实现）
- **Related Issue**：`#3142`（关联 `#1865`、`13-engineering-decisions/decision-register.md` §6）

## Context

跨层记忆读写、遗忘屏障与异步编译链路需要端到端关联追踪，同时严禁在日志或遥测中泄露受保护记忆正文或已遗忘敏感数据。

## Decision

统一采用 OpenTelemetry `traceparent`/`tracestate`/`baggage`（对齐 MCP SEP-414 `_meta` 透传）与 Rust `tracing` + `metrics` 规范门面。

## Considered Options

- **已选**：OpenTelemetry 上下文传播（`traceparent`/`tracestate`/`baggage` 经 MCP `_meta` 透传）+ Rust `tracing` + `metrics` 门面 + Prometheus/OTLP 导出。
- **否决**：私有不可互通的关联头格式；在 debug/trace 日志中记录原始记忆正文或未脱敏敏感字段。

## Consequences

实现端到端延迟与故障归因可观测；所有遥测与审计输出 MUST（必须）遵守防泄漏红线（仅记录不透明 ID、纪元、错误码与摘要）。

## Assumptions

OTLP/Prometheus 导出器为可插拔部署组件，离线 Local-First 模式可零外部依赖运行本地结构化日志。
