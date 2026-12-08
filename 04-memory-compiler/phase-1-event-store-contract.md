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
      archived_reason: null
      archived_reference: null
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
    source: "04-memory-compiler/phase-1-event-store-contract.md"
    en: "04-memory-compiler/phase-1-event-store-contract.md"
    zh-CN: "04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
    mirrors: []
---

# Phase 1 Event Store Contract

- **Document ID:** `E-PHASE1-EVENT-STORE-001`
- **Parent Umbrella:** `#1868` (`04-memory-compiler`)
- **Tracking Issue:** `#3120`
- **Status:** Normative Phase 1 contract (`decision_status: Draft`, `canonical_status: Non-Canonical` pending formal Owner ratification per `GOV-DOC-001`).
- **Normative Counterpart:** [中文规范](./phase-1-event-store-contract-zh-CN.md)

## 1. Scope, Custody Boundary, and Original Design Intent

The Event Store is the durable ingress custody boundary for source Events in `04-memory-compiler`. An `Accepted` outcome means that Event metadata, declared payload reference and digest, authenticated idempotency identity, deterministic `AcceptedReceipt`, initial `Pending` processing state, and one recoverable compile-intent outbox row have been durably committed in a single atomic transaction. `Accepted` **MUST NOT** be interpreted as compiled, verified, indexed, or canonical.

Every ingress submission **MUST** carry explicit `scope`, authenticated `producer_actor_ref`, `payload_ref`, `payload_digest`, `idempotency_key` (`caller_idempotency_key`), and a **gateway-attested or producer-signed** `origin_timestamp_utc` (RFC 3339 UTC timestamp cryptographically bound over the complete immutable logical submission tuple `(issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, operation_family, caller_idempotency_key, event_id, payload_digest, origin_timestamp_utc)`, never an unverified caller-mutable field; retries **MUST** reuse the identical attestation and logical `event_id` rather than minting a new `event_id` or fresher timestamp, and submissions missing or failing attestation **MUST** fail closed prior to append). Aligned with the `#3119` **Candidate** cross-domain idempotency namespace in `accepted-receipt-and-idempotency-contract.md` §3 (`(issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, operation_family, caller_idempotency_key)`, pending formal B/H/I ratification of `ScopeRef` inclusion), unauthenticated claims (such as raw `ActorRef` strings) **MUST NOT** substitute for gateway authentication. In the Phase 1 SQLite profile, the persisted unique key `(producer_actor_ref, idempotency_key)` uses the **Candidate encoding (`CANDIDATE_ENCODING_V1`, pending formal B/H/I ratification of `validated_scope_binding` canonicalization in `#3119`)**: the authenticated ingress gateway derives `producer_actor_ref = sha256(jcs_rfc8785_utf8_nfc([issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, operation_family]))` using RFC 8785 (JCS) over UTF-8 NFC-normalized non-null strings so distinct principals, tenants, security domains, scopes, or operation families cannot collide or forge another actor's key. Scope authorization **MUST** be verified before any new append or receipt replay is returned.

The file-backed Phase 1 SQLite adapter **MUST** operate with `journal_mode=WAL`, `synchronous=FULL`, `foreign_keys=ON`, and a 5-second `busy_timeout`; in-memory mode retains SQLite in-memory journal semantics for isolated testing. Startup initialization transactionally backfills missing compile-intent outbox rows for previously accepted events without mutating original event identity or `accepted_at`.

## 2. Phase 1 Event Store State Machine (9 States / Outcomes)

The ingress lifecycle comprises **4 progression states** on the happy path and **5 terminal/branch outcomes**. Every state transition not explicitly permitted in the matrix below is **FORBIDDEN** and **MUST** fail closed.

### 2.1 State Definitions

1. **`RECEIVED`**: Authenticated ingress request has passed envelope schema and Scope authorization checks and entered the Event Store ingress boundary.
2. **`DEDUP_CHECKED`**: Inside an active `BEGIN IMMEDIATE` write transaction, the store has evaluated `(producer_actor_ref, idempotency_key)` against the active idempotency ledger, Forget/Tombstone index, and `dedup_retention_lower_bound`.
3. **`DURABLY_APPENDED`**: The event envelope, payload reference/digest, receipt record, initial `Pending` processing state, compile-intent outbox row, and gap-free `commit_watermark` have been durably committed in the same transaction.
4. **`RECEIPT_ISSUED`**: The deterministic `AcceptedReceipt` bound to the committed event and `commit_watermark` has been serialized and returned to the caller.
5. **`DUPLICATE_REPLAYED`**: A replay matched an existing `(producer_actor_ref, idempotency_key)` inside the retention window with an identical `payload_digest` and non-forgotten state; the store returns the original `AcceptedReceipt` unchanged without creating duplicate intent or executing work.
6. **`IDEMPOTENCY_CONFLICT`**: A submission matched an existing `(producer_actor_ref, idempotency_key)` with a different `payload_digest`; the store **MUST** reject the request with error code `IDEMPOTENCY_CONFLICT` and **MUST NOT** mutate stored state or issue a receipt.
7. **`APPEND_FAILED`**: The `BEGIN IMMEDIATE` transaction failed to acquire write access (`STORAGE_BUSY_RETRYABLE`) or failed durability commit; the store **MUST** roll back atomically, issue zero receipt, and never advance `commit_watermark`.
8. **`IDEMPOTENCY_WINDOW_EXPIRED`**: A replay or duplicate lookup targets a key/timestamp strictly below `dedup_retention_lower_bound` where deduplication history is no longer guaranteed; the store **MUST** fail closed with `IDEMPOTENCY_WINDOW_EXPIRED` and **MUST NEVER** silently re-append.
9. **`FORGOTTEN_TOMBSTONE`**: A submission or replay matches a key or event covered by an authoritative Forget Fence / Tombstone; the store **MUST** fail closed with `FORGOTTEN_TOMBSTONE`, **MUST NEVER** resurrect the event, and **MUST NEVER** leak forgotten payload metadata or content.

### 2.2 Complete State-Transition Matrix (Zero Undefined Transitions)

| From State | Trigger / Condition | Next State / Outcome | Atomicity & Side-Effect Rule |
| --- | --- | --- | --- |
| `RECEIVED` | Acquire `BEGIN IMMEDIATE` tx and inspect dedup + tombstone + retention floor | `DEDUP_CHECKED` | Scope already authorized; no state mutated yet |
| `RECEIVED` | Lock acquisition timeout (`SQLITE_BUSY`) or pre-commit I/O failure | `APPEND_FAILED` | Emit `STORAGE_BUSY_RETRYABLE` (lock contention) or `STORAGE_IO_FAILURE` (pre-commit/fsync I/O failure); zero receipt |
| `DEDUP_CHECKED` | Key absent, within retention window, not tombstoned; atomic insert + commit succeeds | `DURABLY_APPENDED` | Single `BEGIN IMMEDIATE` tx writes event + receipt + outbox + `commit_watermark` |
| `DEDUP_CHECKED` | Key absent, commit or disk fsync fails | `APPEND_FAILED` | Atomic rollback; emit `STORAGE_IO_FAILURE`; `commit_watermark` unchanged; zero receipt |
| `DEDUP_CHECKED` | Key present + identical `payload_digest` + not tombstoned + within retention window | `DUPLICATE_REPLAYED` | Return original `AcceptedReceipt` unchanged; zero new outbox rows |
| `DEDUP_CHECKED` | Key present + differing `payload_digest` + not tombstoned | `IDEMPOTENCY_CONFLICT` | Reject with `IDEMPOTENCY_CONFLICT`; zero mutation |
| `DEDUP_CHECKED` | Key/timestamp older than `dedup_retention_lower_bound` | `IDEMPOTENCY_WINDOW_EXPIRED` | Fail-closed with `IDEMPOTENCY_WINDOW_EXPIRED`; never silent re-append |
| `DEDUP_CHECKED` | Key/event covered by authoritative Forget Tombstone | `FORGOTTEN_TOMBSTONE` | Fail-closed with `FORGOTTEN_TOMBSTONE`; zero resurrection or payload leak |
| `DURABLY_APPENDED` | Serialize and transmit deterministic `AcceptedReceipt` | `RECEIPT_ISSUED` | Receipt carries immutable `event_id`, `receipt_id`, `accepted_at`, `commit_watermark` |
| `DURABLY_APPENDED` | Process crash or transport drop before caller receives receipt | `DURABLY_APPENDED` (re-entered on retry) | Caller retry consumes `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` -> `RECEIPT_ISSUED` |
| `DUPLICATE_REPLAYED` | Return original `AcceptedReceipt` to authorized caller | `RECEIPT_ISSUED` | Byte-equivalent receipt fields; original `accepted_at` and `commit_watermark` preserved |
| `RECEIPT_ISSUED` | Terminal success state | (Terminal) | Subsequent identical retries re-enter at `RECEIVED` -> `DUPLICATE_REPLAYED` |
| `IDEMPOTENCY_CONFLICT` | Terminal rejection state | (Terminal) | No state transition; caller must reconcile payload/key |
| `APPEND_FAILED` | Terminal failure state | (Terminal) | Caller may retry with identical `(producer_actor_ref, idempotency_key)` |
| `IDEMPOTENCY_WINDOW_EXPIRED` | Terminal fail-closed rejection | (Terminal) | No silent re-append permitted |
| `FORGOTTEN_TOMBSTONE` | Terminal fail-closed rejection | (Terminal) | Permanent suppression; resurrection strictly forbidden |

## 3. TOCTOU Elimination & Atomic Persistence Invariants

1. **Single-Transaction Linearization:** The transition `DEDUP_CHECKED -> DURABLY_APPENDED` **MUST** execute inside a single `BEGIN IMMEDIATE` SQLite write transaction (aligned with `#3118` `SQLiteDurabilityProfile-V1`). Performing deduplication checks outside the write transaction (read-then-write TOCTOU) is strictly **FORBIDDEN**.
2. **Unique Constraint Enforcement:** The schema **MUST** enforce a unique constraint on `(producer_actor_ref, idempotency_key)` so that even under concurrent writers, at most one transaction can insert a new event for a given idempotency identity.
3. **Compile-Intent Outbox Atomicity:** The compile-intent outbox row is keyed by `event_id` and **MUST** commit in the exact same transaction as the event envelope and receipt record. The outbox row is a durable processing-intent ledger, not a dispatched queue message.

## 4. Crash-Recovery Receipt Reconstruction (`ALREADY_COMMITTED`)

If the process crashes, restarts, or loses the client transport after `DURABLY_APPENDED` commits and before `RECEIPT_ISSUED` reaches the caller:

1. The caller retries with the identical `(producer_actor_ref, idempotency_key)` and `payload_digest`.
2. Inside `BEGIN IMMEDIATE`, the store detects the committed unique key and consumes the `#3118` `ALREADY_COMMITTED` storage outcome.
3. After verifying Scope authorization, `payload_digest` equality, and absence of a Forget Tombstone, the store transitions to `DUPLICATE_REPLAYED` and deterministically reconstructs the **exact original `AcceptedReceipt`** (identical `event_id`, `receipt_id`, `accepted_at`, `payload_digest`, and `commit_watermark`) without allocating a new `commit_watermark` or creating a duplicate outbox row.

## 5. Gap-Free `commit_watermark` Handoff to `05-memory-runtime`

1. **Monotonic Gap-Free Allocation:** Each committed append receives a strictly increasing, gap-free `commit_watermark` allocated at the `#3118` `COMMITTED` linearization point inside the `BEGIN IMMEDIATE` transaction.
2. **Zero Visibility on Uncommitted/Aborted Appends:** Any rolled-back, conflicted (`IDEMPOTENCY_CONFLICT`), expired (`IDEMPOTENCY_WINDOW_EXPIRED`), tombstoned (`FORGOTTEN_TOMBSTONE`), or failed (`APPEND_FAILED`) submission **MUST NOT** advance `commit_watermark` or become visible to `05-memory-runtime` readers.
3. **Read-Your-Writes Handoff:** `AcceptedReceipt.commit_watermark` serves as the durable lower bound for downstream `05-memory-runtime` visibility checks; readers **MUST** observe only events with `event.commit_watermark <= published_commit_watermark`.

## 6. Deduplication Retention Lower-Bound Specification

The Event Store **MUST** maintain an explicit, persisted `dedup_retention_lower_bound` (anchored to monotonic `commit_watermark` and UTC timestamp floor):

- Entries at or above `dedup_retention_lower_bound` **MUST** remain queryable for exact deduplication and `AcceptedReceipt` reconstruction.
- **Durable Pruned-Key Tombstone & Non-Reissuable Attestation:** When an active dedup ledger entry is pruned below `dedup_retention_lower_bound`, the store **MUST** retain a compact durable pruned-key tombstone `(producer_actor_ref, caller_idempotency_key, pruned_watermark)` across the configured maximum replay horizon (and the ingress gateway **MUST** enforce non-reissuable attestation issuance per `(producer_actor_ref, caller_idempotency_key)` under the verification profile in `09-security-governance/principal-actor-and-authorization-contract.md`, failing closed on unavailable or indeterminate verification). Consequently, both (a) any replay carrying an attested `origin_timestamp_utc < dedup_retention_lower_bound` and (b) any post-pruning attempt to submit the same `(producer_actor_ref, caller_idempotency_key)` with a fresh timestamp and new `event_id` **MUST** hit the durable pruned-key tombstone and fail closed with `IDEMPOTENCY_WINDOW_EXPIRED`.
- Retention pruning **MUST NEVER** delete Forget Tombstone markers required to enforce `FORGOTTEN_TOMBSTONE` suppression while backup/replay windows remain open.

## 7. Negative Fail-Closed Conformance Vectors

All Phase 1 Event Store implementations **MUST** pass the following 6 falsifiable negative/recovery vectors using exact `SCREAMING_SNAKE_CASE` error codes:

| Vector ID | Scenario & Input | Expected State / Error Code | Mandatory Invariant |
| --- | --- | --- | --- |
| `ES-NEG-01` | Existing `(producer_actor_ref, idempotency_key)` re-submitted with different `payload_digest` | `IDEMPOTENCY_CONFLICT` | Zero DB mutation; zero new outbox row; `commit_watermark` unchanged; zero receipt |
| `ES-NEG-02` | Replay submission referencing key/origin strictly below `dedup_retention_lower_bound` | `IDEMPOTENCY_WINDOW_EXPIRED` | Fail-closed rejection; silent re-append strictly forbidden |
| `ES-NEG-03` | Submission or replay matching an event covered by authoritative Forget Tombstone | `FORGOTTEN_TOMBSTONE` | Fail-closed rejection; zero resurrection; zero forgotten payload or metadata leak |
| `ES-NEG-04` | Concurrent write lock held beyond 5-second `busy_timeout` (`SQLITE_BUSY`) | `APPEND_FAILED` / `STORAGE_BUSY_RETRYABLE` | Atomic rollback; zero receipt; `commit_watermark` unchanged; safe to retry with same key |
| `ES-REC-05` | Crash injected after `DURABLY_APPENDED` commit and before `RECEIPT_ISSUED` transmission; caller retries same key + digest | `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` -> `RECEIPT_ISSUED` | Reconstructed `AcceptedReceipt` matches original `event_id`, `receipt_id`, `accepted_at`, `commit_watermark`; zero duplicate outbox row |
| `ES-NEG-06` | Post-pruning submission reusing pruned `(producer_actor_ref, caller_idempotency_key)` + same `payload_digest` with fresh `origin_timestamp_utc` and new `event_id` | `IDEMPOTENCY_WINDOW_EXPIRED` | Durable pruned-key tombstone rejects fresh-attestation replay fail-closed; zero re-append; `commit_watermark` unchanged |

## 8. Non-Goals and Architecture Boundaries

- **No Payload Byte Storage or Re-Hashing:** The Event Store persists declared `payload_ref` and `payload_digest`; payload byte custody and digest computation remain upstream assertions.
- **No Queue Dispatch or Worker Leases:** Queue delivery, worker leases, compiler processing-state transitions beyond initial `Pending`, and distributed transactions remain outside this unit.
- **Separate Policy Authorities:** Retention/Forget policy authorization (`09-security-governance`), schema migration governance, and cross-module idempotency namespace governance (`./accepted-receipt-and-idempotency-contract.md`) remain separate authoritative contracts.
- **Pure-Architecture Boundary:** This document specifies normative Phase 1 architecture semantics only and does not modify `crates/**`, `scripts/ci/**`, or `.github/workflows/**`.
