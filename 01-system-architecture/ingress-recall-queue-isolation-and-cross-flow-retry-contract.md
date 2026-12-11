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
        - "Issue #3528 (SR22-05): IngressRecallQueueIsolationContract (DF-02), CrossFlowMetadataEnvelope, and BoundedRetryAndTimeoutContract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3528 (SR22-05); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Candidate"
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
    source: null
    en: "docs/en/01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md"
  steward: "Owner A (Primary: System Architecture), Owner D, Owner E, Owner F, Owner G, Owner H, Owner I"
---

# Ingress/Recall Queue Isolation (`DF-02`) and Cross-Flow Bounded Retry / Metadata Envelope Contract (`SR22-05`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3528` / `SR22-05`, closing `DF-02`)
> **Authority & Boundaries**: Complements `01-system-architecture/data-flows.md` (§System Data Flows, §2 Event Ingestion versus Runtime Recall, §7 Data-flow identifiers and envelope metadata, §8 Backpressure, retries, and idempotency, §12 Open questions `DF-02`) via deferred Stage-2 back-link for zero file collision. Strictly binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24` without introducing any new invariant beyond `I-24`.

## 1. `IngressRecallQueueIsolationContract` (Closes `DF-02`)

- **Strict 4-Tier Priority Order**: `CONTROL_SAFETY_FORGET` > `INTERACTIVE_RECALL` > `INGRESS_WRITE` > `BACKGROUND_COMPILE`.
- **`PHASE_1_LOGICAL` Bulkhead Isolation**: Enforces strict logical bulkheads across all four classes and reserves a **non-borrowable minimum quota** for `CONTROL_SAFETY_FORGET` so ingress/compile bursts can never starve safety or forget operations (`I-20`).
- **Deterministic `PHASE_2_PHYSICAL` Escalation**: Physical queue/worker splitting activates via deterministic triggers (all thresholds tagged `TO_VALIDATE`, `I-22`) and permits **Manual De-escalation Only** once split.

## 2. `CrossFlowMetadataEnvelope` (Data Flows §7)

Every cross-hop request MUST propagate 10 mandatory fields fail-closed:
- `traceparent` (W3C Trace Context v00), `request_id`, `idempotency_key` (`I-16`), `tenant_id`, `scope_id` (`I-13`), `flow_class`, `deadline_utc`, `attempt_number`, `origin_owner`, and `forget_fence_floor` (`I-20`).
- Any hop missing any required field MUST fail closed immediately.

## 3. `BoundedRetryAndTimeoutContract` (Data Flows §8)

- **Full-Jitter & Deadline Clamping**: Retries apply Full-Jitter exponential backoff clamped strictly by `retry_delay + min_hop_rtt < remaining_deadline`; any retry violating this inequality MUST abort immediately.
- **Per-Client & Safety Budgets**: Per-client `retry_ratio_cap` (`TO_VALIDATE`), with an isolated safety retry budget for `CONTROL_SAFETY_FORGET`.
- **Single-Layer Retry Ownership & Circuit Breakers**: Stacked multi-layer retries across caller/callee are strictly forbidden; independent circuit breakers isolate per `(service, flow_class)`.
- **Non-Retryable Error Classes**: Retrying `4xx`, `ACL_DENIED`, `FORGET_FENCED`, or `IDEMPOTENCY_CONFLICT` is strictly forbidden (retry count `== 0`).

## 4. Falsifiable Acceptance Gates (`GATE-SR22-05-01`..`06`)

- `GATE-SR22-05-01`: Under `INGRESS_WRITE`/`BACKGROUND_COMPILE` saturation, `CONTROL_SAFETY_FORGET` non-borrowable quota experiences zero preemption (`I-20`).
- `GATE-SR22-05-02`: Cross-hop calls omitting any of the 10 `CrossFlowMetadataEnvelope` fields fail closed.
- `GATE-SR22-05-03`: Any retry with `retry_delay + min_hop_rtt >= remaining_deadline` aborts immediately.
- `GATE-SR22-05-04`: `4xx`, `ACL_DENIED`, `FORGET_FENCED`, and `IDEMPOTENCY_CONFLICT` execute `0` retries.
- `GATE-SR22-05-05`: Single-layer retry ownership and `TO_VALIDATE` threshold tagging pass 100% (`I-22`).
- `GATE-SR22-05-06`: EN/zh-CN mirror parity and Stage-1 zero-collision checks pass (`I-23`/`I-24`).
