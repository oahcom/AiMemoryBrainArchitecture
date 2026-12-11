---
document_metadata:
  domain: "architecture"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3528 (SR22-05): English mirror of ingress/recall queue isolation (DF-02) and cross-flow bounded retry/metadata envelope contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3528 (SR22-05); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "4-tier bulkhead queue isolation (DF-02), 10-field W3C CrossFlowMetadataEnvelope, and single-layer Full-Jitter deadline-clamped bounded retry contract"
    canonical_scope_id: "architecture/ingress-recall-queue-isolation-cross-flow-retry"
    canonical_scope_keywords:
      - "queue-isolation"
      - "df-02"
      - "cross-flow-metadata"
      - "bounded-retry"
      - "sr22-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md"
  steward: "Owner A (Primary: System Architecture), Owner D, Owner E, Owner F, Owner G, Owner H, Owner I"
---

# Ingress/Recall Queue Isolation (`DF-02`) and Cross-Flow Bounded Retry / Metadata Envelope Contract (`SR22-05`)

- Source: [Canonical root contract](../../../01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md)
- Source: [01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md](../../../01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md)
- Source revision: e99d291e3a43ba1f8b6b374877da93213ea3736b
- Chinese counterpart: [写入/召回队列隔离（DF-02）与跨流有界重试/元数据信封契约](../../zh-CN/01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3528` / `SR22-05`, closing `DF-02`; binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; no new invariant beyond `I-24`).

## 1. Queue Isolation & `CrossFlowMetadataEnvelope`

- Strict priority: `CONTROL_SAFETY_FORGET` > `INTERACTIVE_RECALL` > `INGRESS_WRITE` > `BACKGROUND_COMPILE`, with `PHASE_1_LOGICAL` bulkheads, non-borrowable `CONTROL_SAFETY_FORGET` quota (`I-20`), and `PHASE_2_PHYSICAL` manual-de-escalation triggers (`TO_VALIDATE` `I-22`).
- Every cross-hop request MUST propagate the mandatory 10-field `CrossFlowMetadataEnvelope` (`traceparent`, `request_id`, `idempotency_key`, `tenant_id`, `scope_id`, `flow_class`, `deadline_utc`, `attempt_number`, `origin_owner`, `forget_fence_floor`); any hop missing a required field MUST fail closed immediately.

## 2. Bounded Retry & Acceptance Gates (`GATE-SR22-05-01`..`06`)

- Full-Jitter backoff clamped by `retry_delay + min_hop_rtt < remaining_deadline` (any violating retry MUST abort immediately), single-layer retry ownership, `(service, flow_class)` circuit breakers, and zero retries for `4xx`/`ACL_DENIED`/`FORGET_FENCED`/`IDEMPOTENCY_CONFLICT`.
- `GATE-SR22-05-01..06` verify non-borrowable safety quota, fail-closed 10-field envelope, deadline clamp, zero non-retryable retries, single-layer ownership + `TO_VALIDATE`, and `I-23`/`I-24` parity.
