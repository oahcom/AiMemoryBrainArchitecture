---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft/Candidate Stage 1 normative design specification for Issue #3740 (SR24-04); Owner acceptance and executable verification remain pending."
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
    canonical_status: Candidate
    canonical_scope: "Normative design contract for event ingestion payload-byte custody, SHA-256 integrity, compile-intent fenced leasing, and startup backfill (Issue #3740 / Wave SR24-04)"
    canonical_scope_id: "memory-brain/event-payload-custody-compile-intent-dispatch"
    canonical_scope_keywords:
      - "event-payload-custody"
      - "sha256-integrity"
      - "compile-intent-lease"
      - "sr24-04"
      - "issue-3740"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md"
---
# Event Ingestion Payload-Byte Custody, SHA-256 Integrity, Compile-Intent Lease, and Startup Backfill Contract (SR24-04)

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3740` (`SR24-04`, Owner D; co-sign Owners E/G/H/I).
- **Stage 1 Scope**: Normative standalone contract for immutable event payload-byte custody, independent pre-dispatch `SHA-256` verification, durable `CompileIntent` multi-process fenced leasing, and crash-safe startup backfill with `ForgetFence` filtering.
- **Explicit Non-Overlap**: Delegates per-source partial ordering (`DF-01`) to `SR19-01 (#3455)`, `ProducerWork` barrier/DLQ to `SR20-01 (#3468)`, Ingress/Recall queue isolation (`DF-02`) to `SR22-05 (#3528)`, and CAS Blob atomic writes to `SR23-01 (#3600)`. Stage 2 back-links target `data-flows.md`, `phase-1-event-store-contract.md`, and `memory-brain-overview.md`.
- **Governing Invariants**: `I-04`, `I-05`, `I-06`, `I-15`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated payload size caps, lease TTLs, heartbeat intervals, and `max_attempts` are tagged `[TO_VALIDATE]`.

## 2. `EventPayloadCustodyEnvelope` (Immutable Byte Custody & Recomputation)
1. **Required Fields & Pre-Accepted Ingress Validation**: `event_id`, `(producer_actor_ref, idempotency_key)`, `scope_ref`, `custody_mode` (`INLINE_IMMUTABLE_BYTES | EXTERNAL_CAS_REF`), `payload_ref`, `payload_sha256` (independently computed and frozen by Brain), optional `declared_payload_sha256` (MUST match if provided), `payload_byte_len` (cap `[TO_VALIDATE]`), `media_type`, nullable `event_time_utc` (MUST NEVER be silently populated from `recorded_at_utc`, `I-15`), `recorded_at_utc`, and `custody_state` (`VERIFIED | QUARANTINED_CORRUPT`). Ingress digest and payload-size checks (`ERR_SR2404_INGRESS_DIGEST_MISMATCH`, `ERR_SR2404_PAYLOAD_SIZE_MISMATCH`) MUST execute synchronously before event persistence (pre-`Accepted`); on failure, ingress MUST explicitly reject the request, MUST NOT persist an `Accepted` event record, MUST NOT create a `CompileIntent`, and MUST NOT overwrite or mutate any existing `Accepted` event record.
2. **Pre-Dispatch Recomputation & Runtime ForgetFence Check**: Prior to Compiler dispatch, Brain MUST re-read custodied bytes and recompute `SHA-256` and byte length; any mismatch transitions to `QUARANTINED_CORRUPT` / `QUARANTINED` with zero dispatch (`I-04`, `I-05`). At the dispatch linearization boundary, Brain MUST also live-reverify the current authoritative D `ForgetFenceCursor` (if unreachable, fail closed with `ERR_SR2404_FORGET_FENCE_UNAVAILABLE`); if a runtime fence (`G+1`) covers the event or scope, Brain MUST immediately abort dispatch fail-closed (`ERR_SR2404_FORGET_FENCE_SUPPRESSED`) into `SUPPRESSED_FORGOTTEN` (`FENCED_SKIPPED`/abort semantics) with zero dispatch, and MUST NOT advance using a stale startup snapshot (`I-20`).

## 3. `CompileIntentLeaseRecord` (Fenced Multi-Process Dispatch Lease)
1. **Atomic Seed**: `Event` and initial `CompileIntent` (`PENDING`, `attempt_seq=0`, `fence_epoch=0`) commit in a single local ACID transaction with `UNIQUE(event_id)`.
2. **Exclusive Fenced Claiming**: Multi-process workers claim `PENDING` or expired `LEASED` rows via non-blocking exclusive row-claim or immediate serialized transaction + conditional CAS, atomically incrementing `attempt_seq` and `fence_epoch`, and setting `worker_lease_id` and `lease_expires_at_utc [TO_VALIDATE]` (`heartbeat_interval_ms [TO_VALIDATE]`, `max_attempts [TO_VALIDATE]`). At every claim linearization boundary, the worker MUST live-reverify the current authoritative D `ForgetFenceCursor`; if a runtime fence (`G+1`) covers the event or scope, the claim MUST fail closed (`ERR_SR2404_FORGET_FENCE_SUPPRESSED`) into `SUPPRESSED_FORGOTTEN` (`FENCED_SKIPPED`/abort semantics), and MUST NOT lease or dispatch based on a stale startup snapshot (`I-20`).
3. **Stale-Worker Fencing, Lease-Expiry Commit Guard & Terminal Immutability**: Heartbeats and completion (`COMPLETED`) commits MUST atomically verify `(intent_id, worker_lease_id, fence_epoch)` and `now <= lease_expires_at_utc`; stale epochs or mismatched `worker_lease_id` fail closed with `ERR_SR2404_STALE_FENCE_EPOCH`. If a zombie worker attempts a heartbeat or `COMPLETED` commit after `lease_expires_at_utc`—even before a new worker reclaims the row and advances `fence_epoch`—Brain MUST explicitly fail closed with `ERR_SR2404_LEASE_EXPIRED` and MUST NOT write a terminal state. At the completion commit linearization boundary, Brain MUST live-reverify the current authoritative D `ForgetFenceCursor`; if a runtime fence (`G+1`) covers the event or scope, Brain MUST reject the `COMPLETED` commit fail-closed (`ERR_SR2404_FORGET_FENCE_SUPPRESSED`) into `SUPPRESSED_FORGOTTEN` (`FENCED_SKIPPED`/abort semantics) and MUST NOT commit based on a stale startup snapshot (`I-20`). Terminal states (`COMPLETED`, `QUARANTINED`, `SUPPRESSED_FORGOTTEN`, `EXHAUSTED_HANDOFF`) are irreversible (`I-06`, `I-16`).

## 4. `StartupBackfillLedgerRecord` (Crash-Safe Backfill & ForgetFence Filter)
1. **Mandatory ForgetFence Gate & Startup Baseline**: Before regular dispatch, startup MUST obtain authoritative D `ForgetFenceCursor`; if unreachable, abort fail-closed (`ERR_SR2404_FORGET_FENCE_UNAVAILABLE`, `I-20`). The startup `ForgetFenceCursor` serves strictly as an initialization baseline; every runtime claim (§3.2), dispatch (§2.2), and completion commit (§3.3) linearization boundary MUST live-reverify the current authoritative `ForgetFenceCursor` and MUST NOT advance on a stale startup snapshot (`I-20`).
2. **Split Orphan/Expired-Lease Reconciliation**: Both orphan `Accepted` events and expired `LEASED` rows MUST first be filtered against the current authoritative `ForgetFence` (matches -> `SUPPRESSED_FORGOTTEN`) and verified by payload recomputation (failures -> `QUARANTINED_CORRUPT` / `QUARANTINED`). For non-matching items passing recomputation, recovery MUST separate two distinct paths and MUST NOT apply `ON CONFLICT (event_id) DO NOTHING` to both: (a) **Orphan `Accepted` events** (no `CompileIntent` row) insert an initial `PENDING` intent idempotently via `ON CONFLICT (event_id) DO NOTHING`; (b) **Expired `LEASED` rows** (existing `CompileIntent` row under `UNIQUE(event_id)` with `now > lease_expires_at_utc`) reclaim via conditional fenced CAS matching `(intent_id, state='LEASED', worker_lease_id, fence_epoch)` and `now > lease_expires_at_utc`, monotonically incrementing `fence_epoch` and either issuing a new `worker_lease_id` or resetting the row to a claimable `PENDING` state, so expired `LEASED` rows MUST NOT be silently skipped. Each reconciliation records an immutable backfill audit entry.

## 5. Normative Fail-Closed Error Codes
- `ERR_SR2404_INGRESS_DIGEST_MISMATCH`: Upstream `declared_payload_sha256` disagrees with Brain-computed `SHA-256`; MUST reject synchronously pre-`Accepted`, MUST NOT create an `Accepted` record or `CompileIntent`, and MUST NOT overwrite or mutate any existing `Accepted` event record.
- `ERR_SR2404_PAYLOAD_SIZE_MISMATCH`: Byte length mismatch or cap `[TO_VALIDATE]` exceeded; MUST reject synchronously pre-`Accepted`, MUST NOT create an `Accepted` record or `CompileIntent`, and MUST NOT overwrite or mutate any existing `Accepted` event record.
- `ERR_SR2404_IDEMPOTENCY_DIGEST_CONFLICT`: Reused `(producer_actor_ref, idempotency_key)` with differing payload digest.
- `ERR_SR2404_CUSTODY_HASH_CORRUPTION`: Pre-dispatch/backfill `SHA-256` mismatch -> `QUARANTINED_CORRUPT`, zero dispatch.
- `ERR_SR2404_CUSTODY_BYTES_MISSING`: Custodied bytes unreadable/missing -> `QUARANTINED_CORRUPT`.
- `ERR_SR2404_TIME_CONFLATION_VIOLATION`: Attempt to fill missing `event_time_utc` from `recorded_at_utc` (`I-15`).
- `ERR_SR2404_STALE_FENCE_EPOCH`: Stale `fence_epoch` or mismatched `worker_lease_id` on heartbeat/commit.
- `ERR_SR2404_LEASE_EXPIRED`: Heartbeat or completion (`COMPLETED`) commit arrived past `lease_expires_at_utc` (including a zombie worker committing before a new worker advances `fence_epoch`); MUST fail closed and MUST NOT write any terminal state.
- `ERR_SR2404_FORGET_FENCE_SUPPRESSED`: Event matched active D `ForgetFence` -> `SUPPRESSED_FORGOTTEN`.
- `ERR_SR2404_FORGET_FENCE_UNAVAILABLE`: D `ForgetFence` authority unreachable -> halt dispatch/backfill.
- `ERR_SR2404_TERMINAL_STATE_REGRESSION`: Attempt to regress a terminal intent state.

## 6. Verification Gates
- `GATE-SR24-04-01`: 1-bit payload flip tamper test (intercepted pre-dispatch; `0` Compiler invocations).
- `GATE-SR24-04-02`: Idempotent replay vs same-key-different-digest (`ERR_SR2404_IDEMPOTENCY_DIGEST_CONFLICT`).
- `GATE-SR24-04-03`: `N >= 8` concurrent multi-process claim contention (exactly 1 winner, zero duplicate dispatch).
- `GATE-SR24-04-04`: Zombie worker wake-after-lease-reclaim chaos test (`ERR_SR2404_STALE_FENCE_EPOCH`).
- `GATE-SR24-04-05`: Crash-reentrant startup backfill across 3 consecutive runs (zero duplicates, zero omissions).
- `GATE-SR24-04-06`: Startup backfill `ForgetFence` anti-resurrection, outage halt, and bilingual parity (`I-20`/`I-22`/`I-23`/`I-24`).
