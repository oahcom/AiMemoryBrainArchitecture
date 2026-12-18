---
document_metadata:
  steward: "E Owner / Architecture Governance"
  domain: "memory-compiler"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3120"
        - "Issue #1868"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Normative Phase 1 Event Store contract frozen for Issue #3120 review; formal Owner ratification pending."
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "phase-1-event-store"
      - "idempotency-ingress"
      - "accepted-receipt"
      - "commit-watermark"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
    mirrors: []
---

# Phase 1 Event Store Contract

Status: DECIDED semantics / CANDIDATE implementation seam.

The Event Store is the durable custody boundary for source Events. Accepted means Event metadata, payload reference/integrity, idempotency identity, receipt and recoverable processing intent are durably committed. Accepted does not mean compiled, verified, indexed or canonical.

The contract requires explicit Scope, producer identity, payload digest and idempotency key. The storage-engine-agnostic candidate defines the idempotency identity as `(producer_actor_ref, idempotency_key)`: same identity plus same digest returns the original receipt; same identity plus a different digest conflicts. Scope authorization is checked before receipt replay.

The candidate persists the complete envelope, declared payload reference/digest, acceptance time, receipt identity, initial `Pending` processing state and one durable compile-intent outbox row in the same atomic commit boundary. The outbox row is keyed by the accepted event and is an intent ledger, not a dispatched queue item. Startup initialization transactionally backfills missing intent rows for previously accepted events. It does not store or independently hash payload bytes; payload digest correctness remains an upstream assertion. `replay` returns the original receipt unchanged and does not create duplicate intent or execute work. Queue dispatch/delivery, worker leases, processing-state transitions, retention/Forget authorization and versioned schema migration remain outside this adapter.

Replay reuses the original Event identity and recorded acceptance time. Forget/retention checks remain separate policy authority.

The candidate Event Store adapter is storage-engine-agnostic: durable deployments provide atomic durable commits, referential integrity and bounded write-lock acquisition; in-memory test deployments retain isolated in-memory semantics. The compound `dedup_retention_lower_bound` is `(commit_watermark_floor, origin_timestamp_utc_floor)`. An authenticated request enters `RECEIVED` after envelope schema validation with Scope authorization as the outermost precedence check (failing closed before deduplication with `SCOPE_DENIED`, BMCP `BMCP_AUTHORITY_OR_SCOPE_DENIED` / `-32033`, on failure); then Forget Fence/Tombstone precedes the pruned-key tombstone; both retention floors must pass before active-ledger digest comparison; append is eligible only when no active or pruned key exists, and durable commit failure transitions `DEDUP_CHECKED -> APPEND_FAILED` (zero receipt; confirmed atomic rollback with `PROVEN_NONE` leaves `commit_watermark` unchanged and returns Tier-1 `STORAGE_BUSY_RETRYABLE` mapped to BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035` with `RETRY_SAME_KEY`, while indeterminate commit outcome `SIDE_EFFECT_UNKNOWN` returns Tier-1 `COMMIT_OUTCOME_UNKNOWN` mapped to BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036` without guaranteeing `commit_watermark` remained unchanged and requiring WAL/idempotent reconciliation (`RECONCILE_FIRST`) to confirm actual durable state before retrying or advancing; covered by negative conformance vector `ES-NEG-07`). `CANDIDATE_ENCODING_V1` is a non-frozen illustrative format, not a frozen or normative contract. No dispatcher, worker delivery/lease, distributed transaction, throughput target, versioned schema migration or production durability proof is included in this unit.
