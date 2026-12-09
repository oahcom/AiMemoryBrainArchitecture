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

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Cross-layer reads/writes, Forget operations, and async compilation require end-to-end trace correlation.

## Decision

Standardizes on OpenTelemetry `traceparent`/`tracestate`/`baggage` (MCP SEP-414 `_meta` propagation), Rust `tracing` + `metrics` facades, and Prometheus/OTLP export.

## Considered Options

- **Rejected:** Proprietary non-interoperable correlation headers; telemetry containing memory payloads or unredacted sensitive fields (violates the redaction rule below).

## Consequences

Enables end-to-end latency and fault attribution; all telemetry and audit emitters MUST obey anti-leakage redlines (recording only opaque IDs, epochs, error codes, and digests).

## Assumptions

OTLP/Prometheus exporters are pluggable deployment components; offline Local-First mode runs with local structured logs and zero external collectors.
