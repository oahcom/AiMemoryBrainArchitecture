---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Architecture Governance (candidate data-flows addendum; Owner A/D/F/I adjudication pending; no runtime implementation asserted)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3377 (SR16-05); reuses #3339 (SR15-05) latency/power budgets; candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate zero-collision architecture addendum; Owner acceptance and implementation verification are pending."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "data-flows-sync-tombstone-isolation-addendum"
    canonical_scope_id: "architecture/data-flows-sync-tombstone-isolation-addendum"
    canonical_scope_keywords:
      - "data-flows"
      - "incremental-delta-sync"
      - "non-reconstructible-tombstone"
      - "preflight-recall"
      - "shuffle-sharding"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "01-system-architecture/data-flows-sync-tombstone-isolation-addendum.md"
---

# Data Flows Incremental Sync, Non-Reconstructible Tombstone & Queue Isolation Addendum (SR16-05)

- Source: [01-system-architecture/data-flows-sync-tombstone-isolation-addendum.md](../../../01-system-architecture/data-flows-sync-tombstone-isolation-addendum.md)
- Source revision: efdebd6b3adfa92c9abfaa0f47e10085aeeb47e2

**Status:** Draft / Candidate (zero-collision addendum for Issue `#3377`; cross-links in `01-system-architecture/data-flows.md` deferred until in-flight PR `#3242` merges).  
**Owner:** Owner A (System Architecture) in coordination with Owner D (Canonical Store & Forget Fence), Owner F (Runtime Recall & Budgets), Owner G (Context Sync), and Owner I (Compliance & Cryptographic Erasure).  
**Linked Existing Invariants:** `I-01`, `I-03`, `I-07`, `I-09`, `I-14`, `I-19`, `I-20` (zero new top-level invariants; no `I-25`).

## 1. Purpose and Zero-Collision Scope

This standalone addendum closes the `OPEN` and `CANDIDATE` protocol gaps recorded in `01-system-architecture/data-flows.md` (L44, L72, L159, L182, L210; `DF-02`, `DF-03`, `DF-04`, `DF-06`) without touching files locked by in-flight pull requests:

1. **`DF-ADD-01`:** Three-factor bounded incremental delta log retention, four mandatory full-snapshot fallback triggers, and per-client `concurrency_gate = 1`.
2. **`DF-ADD-02`:** Four-class decision matrix governing asynchronous pre-activation versus synchronous preflight Recall, directly reusing `#3339` (`SR15-05`) latency and power budgets.
3. **`DF-ADD-03`:** Non-reconstructible audit tombstone contract (HMAC salted hash chain, `key_destruction_ref`, and plaintext prohibited fields blacklist) aligned with NIST SP 800-88 Rev. 2 and EDPB Guidelines 02/2025 (v2).
4. **`DF-ADD-04`:** Four logical queue isolation classes (`Q0_CONTROL_SAFETY` through `Q3_BULK_SYNC_CONSOLIDATE`) with Shuffle Sharding noisy-neighbor protection.

This document is a pure-architecture specification. It asserts no Rust, SQL, or CI script changes and introduces no new top-level invariant beyond `I-01..I-24`.

## 2. `DF-ADD-01`: Bounded Incremental Delta Sync & Full-Snapshot Fallback Contract

### 2.1 Three-Factor Delta Log Retention Horizon
To bound sync backlog memory and disk growth while guaranteeing deterministic catch-up, the incremental delta log MUST enforce a three-factor retention envelope (all quantitative defaults are tagged `TO_VALIDATE` pending load benchmarks):

| Retention Factor | Default Threshold | Validation Status | Compaction Behavior |
| :--- | :--- | :---: | :--- |
| **Time Horizon** | `delta_retention_max_age_sec = 86400` (24 h) | `TO_VALIDATE` | Evict committed deltas older than threshold above `compaction_watermark_seq`. |
| **Entry Count Horizon** | `delta_retention_max_entries = 10000` | `TO_VALIDATE` | Evict oldest committed deltas once retained count exceeds threshold. |
| **Capacity Horizon** | `delta_retention_max_bytes = 1%` of local store budget, clamped to `[1 MiB, 250 MiB]` | `TO_VALIDATE` | Evict oldest committed deltas once serialized delta bytes exceed threshold. |

Whichever threshold is reached first MUST trigger compaction of committed delta entries below `min_retained_delta_seq`. Compaction MUST NOT reset or decrement `CanonicalCommitCursor.sequence` (`I-03`) and MUST NOT prematurely purge protected canonical Forget tombstones (`I-20`).

### 2.2 Four Mandatory Full-Snapshot Fallback Triggers
Incremental delta sync MUST NOT silently skip version gaps or advance `Applied` across missing deltas. The sync coordinator MUST abort incremental catch-up and fall back to an authorized full-snapshot transfer whenever ANY of the following four conditions holds:

1. **Retention Window Eviction:** `client_applied_cursor < min_retained_delta_seq` (required historical delta has been compacted).
2. **Sequence / Version Gap Detected:** Missing intermediate `canonical_sequence` or non-contiguous parent digest between `client_applied_cursor` and the head delta.
3. **Governance Fence Discontinuity:** `ForgetFenceCursor` or `PermissionEpoch` advanced across a non-incremental barrier requiring a clean post-fence snapshot re-baseline.
4. **Integrity / Checksum Mismatch:** Delta frame checksum, HMAC chain link, or snapshot anchor digest fails verification (fail-closed).

### 2.3 Single-Client Concurrency Gate
For every `(client_id, context_stream_id)` pair, the sync coordinator MUST enforce `concurrency_gate = 1` (at most one active delta-sync or full-snapshot transfer in flight at a time). Concurrent sync requests for the same stream MUST either be coalesced behind the active cursor or rejected with a structured retryable conflict error so `Applied` state advancement remains strictly linearizable.

## 3. `DF-ADD-02`: Four-Class Async Pre-Activation vs. Sync Preflight Recall Matrix

To resolve `data-flows.md` L159 (`DF-06`) without duplicating or conflicting with `#3339` (`SR15-05`), this contract directly reuses the `#3339` Reference Profile Tier-1 latency budgets (`Interactive Recall p99 <= 180 ms`, `Activation Policy Eval p99 <= 25 ms`, `Forget Fence Propagation p99 <= 500 ms`), relative deadline propagation (`remaining_budget_ms`), and retry cap (`retry_budget_ratio <= 0.10`), as well as the `#3338` power/thermal FSM:

| Class | Trigger / Transition Scenario | Execution Mode | Budget & Backpressure Policy | Failure / Timeout Semantics |
| :---: | :--- | :--- | :--- | :--- |
| **Class 0** | `ROUTINE_CONVERSATION`: ordinary multi-turn progression without external side effects | **Async Pre-Activation Only** | Runs in `Q1`/`Q3` under `#3339` relative budget; sheddable under thermal/memory throttling (`S2`/`S3`). | Proceed with current validated Context; record non-blocking staleness telemetry. |
| **Class 1** | `CONTEXT_SHIFT_OR_MULTI_STEP_PLAN`: topic shift, sub-task switch, or multi-step planning boundary | **Async Pre-Activation + Watermark Check** (optional bounded sync refresh if `remaining_budget_ms` suffices) | Uses `#3339` `Interactive Recall` budget (`<= 180 ms`); no retry storm (`<= 10%`). | If sync refresh exceeds budget, fall back to bounded degraded marker (`DEADLINE_EXHAUSTED`), never silent completeness. |
| **Class 2** | `HIGH_IMPACT_EXTERNAL_OR_STATE_MUTATION`: external tool execution, irreversible action, or authoritative state mutation | **Mandatory Sync Preflight Recall** | Bounded by `#3339` `remaining_budget_ms` in `Q1_INTERACTIVE_RECALL`; requires verified `IndexWatermark`. | Fail closed (`FAIL_CLOSED`) or require explicit operator/policy override when preflight Recall is unavailable or `UNKNOWN`. |
| **Class 3** | `SECURITY_PERMISSION_OR_FORGET_BOUNDARY`: scope change, permission revocation check, or ForgetFence verification | **Mandatory Sync Preflight Fence Verification** | Runs in `Q0_CONTROL_SAFETY` (`P0_SAFETY_SYNC`); **exempt from backpressure drop and thermal/power shedding** (`<= 500 ms` Forget Fence budget). | Strictly **Fail-Closed** on timeout, partition, or `UNKNOWN` fence state; zero speculative serving. |

## 4. `DF-ADD-03`: Non-Reconstructible Audit Tombstone Contract

Aligned with NIST SP 800-88 Rev. 2 and EDPB Guidelines 02/2025 (v2), audit tombstones emitted for Forget operations MUST prove governance execution without retaining reconstructible sensitive content (`I-20`):

### 4.1 Required Tombstone Schema (`NonReconstructibleAuditTombstone`)
- `tombstone_id`: unique immutable audit identifier;
- `forget_operation_id`: reference to the authorized `ForgetOperation`;
- `subject_hmac_digest`: keyed cryptographic digest `HMAC-SHA256(per_subject_or_scope_ephemeral_salt_key, canonical_target_ref)` — MUST NOT use unsalted hashes of low-entropy identifiers;
- `prev_tombstone_hmac`: tamper-evident hash-chain link to the preceding audit tombstone in the same ledger partition;
- `key_destruction_ref`: durable cryptographic proof/receipt that the ephemeral HMAC salt key (and any content-encryption key for the erased payload) has been destroyed or scheduled under verifiable crypto-shredding policy;
- `scope_class_id`, `policy_ref`, `policy_version`, `forget_fence_epoch`, `committed_at`, and `completion_stage`.

### 4.2 Plaintext Prohibited Fields Blacklist
A `NonReconstructibleAuditTombstone` (and any accompanying Forget audit event) MUST NOT contain any of the following prohibited fields or substrings:
1. Raw memory body, verbatim user utterance, or natural-language excerpt/summary;
2. Entity display names, aliases, emails, account handles, or direct PII;
3. Claim proposition text, literal slot values, or predicate-object triples;
4. Raw, compressed, or quantized embedding vector fragments;
5. Rejection-reason free-text body (`RejectionReasonPayloadRecord` content);
6. Unsalted deterministic digests of personal identifiers or recoverable key material.

Once `key_destruction_ref` is committed, the ledger chain MUST remain verifiable via `prev_tombstone_hmac` while preventing offline dictionary or rainbow-table reconstruction of the forgotten subject.

## 5. `DF-ADD-04`: Four-Class Logical Queue Isolation & Shuffle Sharding

### 5.1 Four Strictly Separated Logical Queue Classes
To prevent bulk background jobs or ingestion bursts from starving safety fences or interactive recall (`data-flows.md` L72 / `DF-02`), transport and execution scheduling MUST isolate traffic into four logical queue classes:

| Queue Class | Priority Tier | Workload Scope | Admission & Shedding Policy |
| :--- | :---: | :--- | :--- |
| **`Q0_CONTROL_SAFETY`** | `P0_SAFETY_SYNC` | Forget fence installation/propagation, permission revocation, quarantine control signals | Dedicated reserved capacity; **strictly preemptive; MUST NEVER be shed** by `Q1..Q3` backpressure or power throttling. |
| **`Q1_INTERACTIVE_RECALL`** | `P1_INTERACTIVE_RECALL` | Sync preflight Recall (Class 2), interactive retrieval, activation policy evaluation | Protected by relative `remaining_budget_ms` and CoDel admission; bounded queueing. |
| **`Q2_INGEST_COMMIT`** | `P2_INGEST_COMMIT` | Durable event acceptance, canonical commit, transactional outbox enqueue | Backpressure-aware; accepted raw events MUST remain durable before async compile (`I-01`). |
| **`Q3_BULK_SYNC_CONSOLIDATE`** | `P3` / `BG_MAINT` | Full-snapshot sync, offline consolidation, index rebuild/compaction, DLQ bounded replay | First to throttle/pause under WAL pressure, CoDel sojourn breach, or thermal `S2`/`S3`. |

### 5.2 Shuffle Sharding Noisy-Neighbor Isolation
For multi-tenant or multi-agent workloads sharing worker pools across `Q1_INTERACTIVE_RECALL`, `Q2_INGEST_COMMIT`, and `Q3_BULK_SYNC_CONSOLIDATE`:
- Each tenant/workload identifier MUST be deterministically mapped to a virtual shard subset of size $k$ drawn from $N$ logical workers ($k \ll N$; e.g., $k = 2, N = 8$, `TO_VALIDATE`) using a keyed permutation.
- A misbehaving or bursty tenant saturates at most its assigned $k$ workers: the probability of two tenants being completely disjoint (zero collision) is $\binom{N-k}{k}/\binom{N}{k}$ (arbitrary overlap/conflict probability $1 - \binom{N-k}{k}/\binom{N}{k}$, full collision probability $1/\binom{N}{k}$), bounding cross-tenant blast radius without requiring dedicated physical infrastructure per tenant.
- `Q0_CONTROL_SAFETY` MUST maintain dedicated reserved workers outside tenant Shuffle Sharding pools so safety fences remain immune to noisy neighbors.

## 6. Falsifiable Pure-Architecture Acceptance Gates

| Gate / Vector ID | Verification Criterion | Expected Outcome |
| :--- | :--- | :--- |
| **`MLM-DF-G02`** | Non-reconstructible tombstone schema and blacklist completeness (`DF-ADD-03`). | Schema mandates `subject_hmac_digest`, `prev_tombstone_hmac`, `key_destruction_ref`, and all 6 plaintext blacklist prohibitions; zero raw payload retention. |
| **`MLM-DF-G03`** | Zero-collision and governance compliance. | Zero edits to `#3242`/`#3361`/`#3371` locked files; EN/ZH mirrors 1:1 equivalent; zero Rust/CI edits; zero new `I-25`. |
| **`DF-V01`** | Client reconnects with `client_applied_cursor < min_retained_delta_seq` after 10,000-entry or 86,400 s eviction. | Incremental sync aborted; automatic fallback to authorized full-snapshot transfer; `Applied` never silently skips gaps. |
| **`DF-V02`** | Two concurrent delta-sync requests arrive for the same `(client_id, context_stream_id)`. | `concurrency_gate = 1` enforces single active transfer; second request coalesced or rejected cleanly with zero out-of-order `Applied` advance. |
| **`DF-V03`** | Class 2 high-impact mutation boundary experiences Recall timeout (`remaining_budget_ms = 0`). | Fails closed or requires explicit policy override; never silently proceeds as `complete`. |
| **`DF-V04`** | Class 3 ForgetFence verification executes during `Q3_BULK_SYNC_CONSOLIDATE` saturation and thermal `S3`. | Routed to `Q0_CONTROL_SAFETY`; completes within budget without shedding; fails closed on `UNKNOWN`. |
| **`DF-V05`** | Forget audit emitter attempts to include entity display name or memory summary in tombstone payload. | Rejected 100% by prohibited-fields blacklist validation. |
| **`DF-V06`** | Salt key referenced by `key_destruction_ref` is destroyed post-Forget. | Audit hash chain (`prev_tombstone_hmac`) remains verifiable; offline brute-force reconstruction of subject ID fails. |
| **`DF-V07`** | Single noisy tenant floods `Q2_INGEST_COMMIT` / `Q3_BULK_SYNC_CONSOLIDATE` at 10x nominal rate. | Blast radius confined to its $k$ Shuffle-Sharded workers; unaffected tenants on disjoint workers and `Q0_CONTROL_SAFETY` maintain SLO. |
| **`DF-V08`** | Delta compaction runs under 250 MiB capacity cap. | `CanonicalCommitCursor.sequence` remains strictly monotonic (never reset to zero) and protected Forget tombstones survive intact. |
