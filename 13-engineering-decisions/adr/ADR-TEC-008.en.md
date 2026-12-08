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

# ADR-TEC-008: Observability, Audit, and Telemetry Stack

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Cross-layer memory reads/writes, Forget barriers, and async compilation require end-to-end trace correlation while strictly prohibiting leakage of protected memory payloads or forgotten data in logs or telemetry.

## Decision

Standardizes on OpenTelemetry `traceparent`/`tracestate`/`baggage` (aligned with MCP SEP-414 `_meta` propagation) and Rust `tracing` + `metrics` facades.

## Considered Options

- **Selected:** OpenTelemetry context propagation (`traceparent`/`tracestate`/`baggage` via MCP `_meta`) + Rust `tracing` + `metrics` facades + Prometheus/OTLP export.
- **Rejected:** Proprietary non-interoperable correlation headers; logging raw memory payloads or unredacted sensitive fields in telemetry.

## Consequences

Enables end-to-end latency and fault attribution; all telemetry and audit emitters MUST obey anti-leakage redlines (recording only opaque IDs, epochs, error codes, and digests).

## Assumptions

OTLP/Prometheus exporters are pluggable deployment components; offline Local-First mode runs with local structured logs and zero external collectors.
