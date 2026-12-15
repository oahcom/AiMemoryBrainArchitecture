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
        - "Issue #3304"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Migrated from PR #3183 into a compliant non-frozen successor document per GOV-DOC-002 (historical-archive@1 freeze compliance); formal Owner ratification pending."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes:
        - "04-memory-compiler/phase-1-event-store-contract.md"
        - "04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
      supersession_reason: "Supersedes frozen DM-14 historical-archive documents 04-memory-compiler/phase-1-event-store-contract.md and 04-memory-compiler/phase-1-event-store-contract-zh-CN.md (and their legacy mirrors) with the active normative Event Store contract per GOV-DOC-002."
      effective_date: "2026-12-10"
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
    source: null
    en: "docs/en/04-memory-compiler/event-store-contract.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/event-store-contract.md"
    mirrors: []
---

# Phase 1 Event Store Contract

> **Authoritative Successor & Frozen-Archive Redirect (`GOV-DOC-002` / `DM-14`):** This document (`04-memory-compiler/event-store-contract.md`, EN mirror `docs/en/04-memory-compiler/event-store-contract.md`, ZH-CN mirror `docs/zh-CN/04-memory-compiler/event-store-contract.md`) is the sole active normative successor for Phase 1 Event Store semantics. The legacy files `04-memory-compiler/phase-1-event-store-contract.md` and `04-memory-compiler/phase-1-event-store-contract-zh-CN.md` (along with their legacy mirrors under `docs/*/04-memory-compiler/phase-1-event-store-contract*.md`) are frozen `historical-archive` records under `DM-14`, carry zero normative force, and must not be modified in place. All authoritative Phase 1 Event Store requirements—specifically including §2.1 `RECEIVED` semantics (authenticated ingress request has passed envelope schema validation and entered the Event Store ingress boundary, **prior to Scope authorization**)—are governed exclusively by this document.

- **Document ID:** `E-PHASE1-EVENT-STORE-001`
- **Parent Umbrella:** `#1868` (`04-memory-compiler`)
- **Tracking Issue:** `#3120`
- **Status:** Normative Phase 1 contract (`decision_status: Draft`, `canonical_status: Non-Canonical` pending formal Owner ratification per `GOV-DOC-001`).
- **Normative Counterpart:** [中文规范](../docs/zh-CN/04-memory-compiler/event-store-contract.md)

## 1. Scope, Custody Boundary, and Original Design Intent

The Event Store is the durable ingress custody boundary for source Events in `04-memory-compiler`. An `Accepted` outcome means that Event metadata, declared payload reference and digest, authenticated idempotency identity, deterministic `AcceptedReceipt`, initial `Pending` processing state, and one recoverable compile-intent outbox row have been durably committed in a single atomic transaction. `Accepted` **MUST NOT** be interpreted as compiled, verified, indexed, or canonical.

Every ingress submission **MUST** carry explicit `scope`, authenticated `producer_actor_ref`, `payload_ref`, `payload_digest`, `idempotency_key` (`caller_idempotency_key`), and a **gateway-attested or producer-signed** `origin_timestamp_utc` (an RFC 3339 UTC timestamp cryptographically bound over the complete immutable logical submission tuple `(issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family, caller_idempotency_key, event_id, payload_digest, origin_timestamp_utc)`—where `event_store_operation_family` deterministically encodes `schema_major` via `h2e-op:v2:` below—and bound to the canonical 6-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`); the attestation **MUST NOT** be an unverified caller-mutable field. Retries **MUST** reuse the identical attestation and logical `event_id`; they **MUST NOT** mint a new `event_id` or refresh the timestamp, and submissions missing or failing attestation **MUST** fail closed prior to append. Aligned with the `#3324` / `#4244` canonical 6-tuple idempotency SSOT (`HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` in `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.5 and `accepted-receipt-and-idempotency-contract.md` §3.1; `key_profile` is a Stage-2 pre-ledger validation profile rather than a tuple dimension or hash input, and Agent/Session are authorization attributes rather than dimensions), unauthenticated claims (such as raw `ActorRef` strings) **MUST NOT** substitute for gateway authentication. The persisted Event Store unique key `(producer_actor_ref[32 bytes], idempotency_key)` preserves the Phase-1 two-part storage key via the **candidate `h2e-op:v2:` / `CANDIDATE_ENCODING_V1` 6-element projection (Draft / pending formal Owner E and B/H/I ratification, not yet a frozen wire encoding)** specified in `accepted-receipt-and-idempotency-contract.md` §3.1: first apply the deterministic injective Layer-08 (`#3324`) -> Layer-04 projection (`tenant_id` + validated `ScopeContext` and `owner_id` bound into authenticated `[issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding]`; `namespace` + `schema_major` -> registered `canonical_protocol_domain` and authenticated registry-bound `canonical_tool_ref`; `operation_type` -> registered `canonical_operation_family`) and derive the sixth input `event_store_operation_family = "h2e-op:v2:v" + DECIMAL(schema_major) + ":" + BASE64URL_NOPAD(UTF8(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8(canonical_operation_family))` (where `DECIMAL(schema_major)` is the canonical unpadded base-10 positive integer string without leading zeros, e.g., `v1`, `v2`); then the authenticated ingress gateway computes `producer_actor_ref = sha256(jcs_rfc8785_utf8_nfc([issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family]))` using RFC 8785 (JCS) over UTF-8 NFC-normalized non-null strings so distinct tenants, owners, namespaces, scopes, operations, or `schema_major` versions cannot collide or forge another actor's key. Because `producer_actor_ref` is a fixed 32-byte SHA-256 digest projection (collision-resistant rather than mathematically injective), active-ledger digest-index hits on `(producer_actor_ref, idempotency_key)` **MUST** retain and verify exact full canonical 6-field `HIdempotencyIdentity` tuple equality (per Layer-08 §3.2/§3.5 and `accepted-receipt-and-idempotency-contract.md` §3.1/§3.5) so a digest collision can never merge or erroneously replay distinct identities; pre-`h2e-op:v2` records remain read-only isolated with zero cross-lookup or silent fallback. Scope authorization **MUST** be verified before any new append or receipt replay is returned.

The durable storage implementation **MUST** provide atomic durable commits and bounded write-contention handling; in-memory mode is a test fixture only and does not establish durable custody. Startup initialization transactionally backfills missing compile-intent outbox rows for previously accepted events and **MUST NOT** mutate original event identity or `accepted_at`.

## 2. Phase 1 Event Store State Machine (10 States / Outcomes)

The ingress lifecycle comprises **4 progression states** on the happy path and **6 terminal/branch outcomes**. Every state transition not explicitly permitted in the matrix below **MUST NOT** occur and **MUST** fail closed.

### 2.1 State Definitions

1. **`RECEIVED`**: Authenticated ingress request has passed envelope schema validation and entered the Event Store ingress boundary, prior to Scope authorization.
2. **`DEDUP_CHECKED`**: Inside a single serializable write transaction, the store has evaluated `(producer_actor_ref, idempotency_key)` against the active idempotency ledger, Forget/Tombstone index, and both retention coordinates.
3. **`DURABLY_APPENDED`**: The event envelope, payload reference/digest, receipt record, initial `Pending` processing state, compile-intent outbox row, and gap-free `commit_watermark` have been durably committed in the same transaction.
4. **`RECEIPT_ISSUED`**: The deterministic `AcceptedReceipt` bound to the committed event and `commit_watermark` has been serialized and returned to the caller.
5. **`DUPLICATE_REPLAYED`**: A replay matched an existing `(producer_actor_ref, idempotency_key)` inside the retention window with an identical `payload_digest` and non-forgotten state; the store returns the original `AcceptedReceipt` unchanged without creating duplicate intent or executing work.
6. **`IDEMPOTENCY_CONFLICT`**: A submission matched an existing `(producer_actor_ref, idempotency_key)` with a different `payload_digest`; the store **MUST** reject the request with error code `IDEMPOTENCY_CONFLICT` and **MUST NOT** mutate stored state or issue a receipt.
7. **`APPEND_FAILED`**: The write transaction could not obtain write admission within the configured contention budget (`STORAGE_BUSY_RETRYABLE`) or the durable commit failed; the store **MUST** roll back atomically, issue zero receipt, and **MUST NOT** advance `commit_watermark`.
8. **`IDEMPOTENCY_WINDOW_EXPIRED`**: An existing-key replay or duplicate lookup is outside the retention window when either its original `commit_watermark` is below `commit_watermark_floor` or its attested `origin_timestamp_utc` is below `origin_timestamp_utc_floor`; the store **MUST** fail closed with `IDEMPOTENCY_WINDOW_EXPIRED` and **MUST NOT** silently re-append.
9. **`FORGOTTEN_TOMBSTONE`**: After Scope authorization and attestation verification both succeed, a submission or replay matches a key or event covered by an authoritative Forget Fence / Tombstone; the store **MUST** fail closed with `FORGOTTEN_TOMBSTONE`, **MUST NOT** resurrect the event, and **MUST NOT** leak forgotten payload metadata or content.
10. **`ATTESTATION_REJECTED`**: After Scope authorization succeeds (precedence #1), an ingress submission carries neither a valid `gateway-attested` nor a valid `producer-signed` `origin_timestamp_utc`, or fails cryptographic tuple attestation verification; as the precedence #2 check prior to `DEDUP_CHECKED` (preventing unauthenticated or unsigned callers from probing Forget Tombstone existence), the store **MUST** fail closed with registered error code `INVALID_REQUEST_SYNTAX` (missing compliant attestation) or `SIGNATURE_INVALID` (cryptographic attestation verification failure), with zero DB mutation, zero `commit_watermark` advance, and zero receipt.

### 2.2 Complete State-Transition Matrix (Zero Undefined Transitions)

| From State | Trigger / Condition | Next State / Outcome | Atomicity & Side-Effect Rule |
| --- | --- | --- | --- |
| `RECEIVED` | Scope authorization fails | `SCOPE_VIOLATION` (rejected before deduplication) | Fail closed before opening the deduplication transaction; no lookup, append, or receipt |
| `RECEIVED` | After Scope authorization succeeds, submission carries neither a valid `gateway-attested` nor a valid `producer-signed` `origin_timestamp_utc`, or provided cryptographic tuple attestation fails verification | `ATTESTATION_REJECTED` (`INVALID_REQUEST_SYNTAX` if missing; `SIGNATURE_INVALID` if cryptographic verification fails) | Precedence #2 check (strictly after Scope authorization and prior to opening the deduplication transaction / `DEDUP_CHECKED`, preventing unauthenticated/unsigned Tombstone probing); zero DB mutation, zero `commit_watermark` advance, zero receipt |
| `RECEIVED` | Scope authorization and attestation verification (valid `gateway-attested` or valid `producer-signed` `origin_timestamp_utc`) both succeed; enter the serialized write transaction | `DEDUP_CHECKED` | Scope authorization is precedence #1 and attestation verification is precedence #2; no state mutated yet |
| `DEDUP_CHECKED` | An authoritative Forget Tombstone covers the key or event | `FORGOTTEN_TOMBSTONE` | Precedence #3 — highest precedence across all post-Scope-authorization and post-Attestation-verification write/deduplication paths (overriding ordinary duplicates, retention checks, and normal writes); reject without digest comparison, resurrection, or payload disclosure |
| `DEDUP_CHECKED` | A durable pruned-key tombstone exists, or the applicable watermark/timestamp coordinate is below its corresponding `dedup_retention_lower_bound` floor | `IDEMPOTENCY_WINDOW_EXPIRED` | Reject before digest comparison or append; the store **MUST NOT** silently re-append |
| `DEDUP_CHECKED` | **Only after checks 1–4 pass:** an active in-window key exists and its `payload_digest` matches | `DUPLICATE_REPLAYED` | Return the original `AcceptedReceipt` unchanged; no new outbox row |
| `DEDUP_CHECKED` | **Only after checks 1–4 pass:** an active in-window key exists and its `payload_digest` differs | `IDEMPOTENCY_CONFLICT` | Reject with `IDEMPOTENCY_CONFLICT`; zero mutation |
| `DEDUP_CHECKED` | No active, pruned, or forgotten key exists; attested timestamp and next watermark both satisfy their respective floors; atomic append commits | `DURABLY_APPENDED` (`ACCEPTED`) | New durable append in one atomic transaction: event + receipt + outbox + `commit_watermark` |
| `RECEIVED` | After Scope authorization and attestation verification succeed, write admission exceeds the configured contention budget | `APPEND_FAILED` | Emit `STORAGE_BUSY_RETRYABLE`; zero receipt |
| `DURABLY_APPENDED` | Serialize and transmit deterministic `AcceptedReceipt` | `RECEIPT_ISSUED` | Receipt carries immutable `event_id`, `receipt_id`, `accepted_at`, `commit_watermark` |
| `DURABLY_APPENDED` | Process crash or transport drop before caller receives receipt | `DURABLY_APPENDED` (re-entered on retry) | Caller retry consumes `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` -> `RECEIPT_ISSUED` |
| `DUPLICATE_REPLAYED` | Return original `AcceptedReceipt` to authorized caller | `RECEIPT_ISSUED` | Byte-equivalent receipt fields; original `accepted_at` and `commit_watermark` preserved |
| `RECEIPT_ISSUED` | Terminal success state | (Terminal) | Subsequent identical retries re-enter at `RECEIVED` -> `DUPLICATE_REPLAYED` |
| `IDEMPOTENCY_CONFLICT` | Terminal rejection state | (Terminal) | No state transition; caller **MUST** reconcile payload/key |
| `APPEND_FAILED` | Terminal failure state | (Terminal) | Caller may retry with identical `(producer_actor_ref, idempotency_key)` |
| `IDEMPOTENCY_WINDOW_EXPIRED` | Terminal fail-closed rejection | (Terminal) | The store **MUST NOT** silently re-append |
| `FORGOTTEN_TOMBSTONE` | Terminal fail-closed rejection | (Terminal) | Permanent suppression; the store **MUST NOT** resurrect the event |
| `ATTESTATION_REJECTED` | Terminal fail-closed rejection | (Terminal) | Rejected prior to `DEDUP_CHECKED` with registered `INVALID_REQUEST_SYNTAX` (missing attestation) or `SIGNATURE_INVALID` (cryptographic verification failure); zero mutation, zero receipt |

## 3. TOCTOU Elimination & Atomic Persistence Invariants

1. **Single-Transaction Linearization:** The transition `DEDUP_CHECKED -> DURABLY_APPENDED` **MUST** execute inside a single serializable write transaction. Deduplication checks outside that transaction (read-then-write TOCTOU) are **FORBIDDEN**.
2. **Unique Constraint Enforcement:** The schema **MUST** enforce a unique constraint on `(producer_actor_ref, idempotency_key)` so that even under concurrent writers, at most one transaction can insert a new event for a given idempotency identity.
3. **Compile-Intent Outbox Atomicity:** The compile-intent outbox row is keyed by `event_id` and **MUST** commit in the exact same transaction as the event envelope and receipt record. The outbox row is a durable processing-intent ledger, not a dispatched queue message.

## 4. Crash-Recovery Receipt Reconstruction (`ALREADY_COMMITTED`)

If the process crashes, restarts, or loses the client transport after `DURABLY_APPENDED` commits and before `RECEIPT_ISSUED` reaches the caller:

1. The caller retries with the identical `(producer_actor_ref, idempotency_key)` and `payload_digest`.
2. Within the same serialized write transaction, the store detects the committed unique key and consumes the `ALREADY_COMMITTED` storage outcome.
3. After verifying Scope authorization, attestation validity, absence of a Forget Tombstone, and `payload_digest` equality, the store transitions to `DUPLICATE_REPLAYED` and deterministically reconstructs the **exact original `AcceptedReceipt`** (identical `event_id`, `receipt_id`, `accepted_at`, `payload_digest`, and `commit_watermark`) without allocating a new `commit_watermark` or creating a duplicate outbox row.

## 5. Gap-Free `commit_watermark` Handoff to `05-memory-runtime`

1. **Monotonic Gap-Free Allocation:** Each committed append receives a strictly increasing, gap-free `commit_watermark` allocated at the successful atomic-commit linearization point.
2. **Zero Visibility on Uncommitted/Aborted Appends:** Any rolled-back, attestation-rejected (`ATTESTATION_REJECTED`), conflicted (`IDEMPOTENCY_CONFLICT`), expired (`IDEMPOTENCY_WINDOW_EXPIRED`), tombstoned (`FORGOTTEN_TOMBSTONE`), or failed (`APPEND_FAILED`) submission **MUST NOT** advance `commit_watermark` and **MUST NOT** become visible to `05-memory-runtime` readers.
3. **Read-Your-Writes Handoff & 5-Tuple `CanonicalCommitCursor` Mapping (`#4244` / `SR11-03` §2):** `AcceptedReceipt.commit_watermark` is strictly the `sequence` component of the partition-scoped 5-tuple `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`. Bare scalar `published_commit_watermark` handoff across module boundaries is **FORBIDDEN**; handoff to `05-memory-runtime` MUST carry the complete 5-tuple `CanonicalCommitCursor`, which maps strictly to the `applied_through` axis of `IndexWatermark = (applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)` in `05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md` (cross-partition comparison MUST fail closed with `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`), while the other three axes (`applied_fence_cursor`, `permission_epoch`, `applied_lifecycle_cursor`) are advanced independently by Owner D and Owner I. Readers **MUST** observe only same-partition events with `event.cursor.sequence <= IndexWatermark.applied_through.sequence`, and advancing `applied_through` **MUST NOT** be treated as Forget proof or substitute for the other three axes.

### 5.1 Cross-Module Handoff & Invariant Binding

- **Storage Serialization (`#3118`):** Atomic `DEDUP_CHECKED -> DURABLY_APPENDED` linearization, gap-free `commit_watermark` allocation, and `ALREADY_COMMITTED` crash-reentry detection align with the single `BEGIN IMMEDIATE` transaction contract in `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` (currently `Draft` / `Informative` pending Owner D/E ratification; companion `Under-Review` specification `10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md`).
- **Receipt & Idempotency Namespace (`#3119`):** `AcceptedReceipt` fields and `CANDIDATE_ENCODING_V1` cross-domain identity alignment follow [accepted-receipt-and-idempotency-contract.md](./accepted-receipt-and-idempotency-contract.md).
- **Runtime Visibility (`05-memory-runtime`):** Downstream read-your-writes visibility and fence-aware cache convergence MUST consume the full 5-tuple `CanonicalCommitCursor` (with `commit_watermark` bound as `sequence`, never a bare scalar) strictly as the `IndexWatermark.applied_through` axis per [fence-aware-retrieval-and-cache-convergence-contract.md](../05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md) (invariants `I-05`, `I-14`), while `applied_fence_cursor`, `permission_epoch`, and `applied_lifecycle_cursor` remain independently governed by Owner D and Owner I.

## 6. Deduplication Retention Lower-Bound Specification

The Event Store **MUST** maintain an explicit, persisted two-coordinate `dedup_retention_lower_bound = (commit_watermark_floor, origin_timestamp_utc_floor)`. The coordinates are independent and are compared only with their respective floors; cross-dimension comparisons are undefined:

- An entry is in-window only when both `entry.commit_watermark >= commit_watermark_floor` and `entry.origin_timestamp_utc >= origin_timestamp_utc_floor`; equality is included. Entries meeting both floors **MUST** remain queryable for exact deduplication and `AcceptedReceipt` reconstruction; an entry below either floor is outside the retention window.
- **Durable Pruned-Key Tombstone & Non-Reissuable Attestation:** When an active dedup ledger entry is pruned below either retention floor, the store **MUST** retain a compact durable pruned-key tombstone `(producer_actor_ref, caller_idempotency_key, pruned_watermark)` across the configured maximum replay horizon, and the ingress gateway **MUST** enforce non-reissuable attestation issuance per `(producer_actor_ref, caller_idempotency_key)` under the verification profile in `09-security-governance/principal-actor-and-authorization-contract.md`. The gateway **MUST NOT** issue a second attestation for the same identity/key; verification **MUST** fail closed (Default-Deny) when unavailable or indeterminate. Precedence is strictly ordered: (1) Scope authorization first; (2) attestation verification (`gateway-attested` or `producer-signed` `origin_timestamp_utc`, failing closed to `ATTESTATION_REJECTED` with `INVALID_REQUEST_SYNTAX` or `SIGNATURE_INVALID`) second prior to `DEDUP_CHECKED`, preventing unauthenticated or unsigned callers from probing Tombstone existence; (3) across all post-Scope-authorization and post-Attestation-verification write/deduplication paths inside `DEDUP_CHECKED`, an authoritative Forget Tombstone holds the highest precedence and overrides every replay, retention, and normal-write outcome; (4) a pruned-key tombstone overrides any fresh timestamp or new `event_id`; for an active key, evaluate both retention coordinates before comparing digests; for an absent key, validate the attested timestamp and next allocated watermark against their respective floors before append; a failed comparison maps to `IDEMPOTENCY_WINDOW_EXPIRED` before append. Consequently, both (a) a replay with `origin_timestamp_utc < origin_timestamp_utc_floor` and (b) a post-pruning attempt using the same key with a fresh timestamp and new `event_id` **MUST** hit the durable pruned-key tombstone and fail closed with `IDEMPOTENCY_WINDOW_EXPIRED`.
- Retention pruning **MUST NOT** delete Forget Tombstone markers required to enforce `FORGOTTEN_TOMBSTONE` suppression while backup/replay windows remain open.

## 7. Negative Fail-Closed Conformance Vectors

All Phase 1 Event Store implementations **MUST** pass the following 7 falsifiable negative/recovery vectors using exact `SCREAMING_SNAKE_CASE` error codes:

| Vector ID | Scenario & Input | Expected State / Error Code | Mandatory Invariant |
| --- | --- | --- | --- |
| `ES-NEG-01` | Existing `(producer_actor_ref, idempotency_key)` re-submitted with different `payload_digest` | `IDEMPOTENCY_CONFLICT` | Zero DB mutation; zero new outbox row; `commit_watermark` unchanged; zero receipt |
| `ES-NEG-02` | Replay submission whose original watermark or attested timestamp is strictly below its corresponding retention floor | `IDEMPOTENCY_WINDOW_EXPIRED` | Fail-closed rejection; the store **MUST NOT** silently re-append |
| `ES-NEG-03` | Scope-authorized and attestation-verified submission or replay matching an event covered by an authoritative Forget Tombstone | `FORGOTTEN_TOMBSTONE` | Highest precedence across all post-Scope-authorization and post-Attestation-verification write/deduplication paths; fail-closed rejection; zero resurrection; zero forgotten payload or metadata leak |
| `ES-NEG-04` | Concurrent write admission held beyond the configured contention budget (`STORAGE_BUSY_RETRYABLE`) | `APPEND_FAILED` / `STORAGE_BUSY_RETRYABLE` | Atomic rollback; zero receipt; `commit_watermark` unchanged; safe to retry with same key |
| `ES-REC-05` | Crash injected after `DURABLY_APPENDED` commit and before `RECEIPT_ISSUED` transmission; caller retries same key + digest | `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` -> `RECEIPT_ISSUED` | Reconstructed `AcceptedReceipt` matches original `event_id`, `receipt_id`, `accepted_at`, `commit_watermark`; zero duplicate outbox row |
| `ES-NEG-06` | Post-pruning submission reusing pruned `(producer_actor_ref, caller_idempotency_key)` + same `payload_digest` with fresh `origin_timestamp_utc` and new `event_id` | `IDEMPOTENCY_WINDOW_EXPIRED` | Durable pruned-key tombstone rejects fresh-attestation replay fail-closed; zero re-append; `commit_watermark` unchanged |
| `ES-NEG-07` | Scope-authorized ingress submission carrying neither valid `gateway-attested` nor valid `producer-signed` `origin_timestamp_utc`, or failing cryptographic tuple attestation verification for a provided proof—including overlap cases where the key/event is also covered by a Forget Tombstone (both valid `gateway-attested` and valid `producer-signed` submissions remain accepted) | `ATTESTATION_REJECTED` (`INVALID_REQUEST_SYNTAX` when compliant attestation is missing; `SIGNATURE_INVALID` when cryptographic verification fails, per `01-system-architecture/system-architecture-specification.md` SSOT) | Precedence #2 fail-closed rejection strictly after Scope authorization and prior to `DEDUP_CHECKED` (even when a Forget Tombstone also covers the key/event, preventing Tombstone existence probing); zero DB mutation; zero `commit_watermark` advance; zero receipt |

## 8. Non-Goals and Architecture Boundaries

- **No Payload Byte Storage or Re-Hashing:** The Event Store persists declared `payload_ref` and `payload_digest`; payload byte custody and digest computation remain upstream assertions.
- **No Queue Dispatch or Worker Leases:** Queue delivery, worker leases, compiler processing-state transitions beyond initial `Pending`, and distributed transactions remain outside this unit.
- **Separate Policy Authorities:** Retention/Forget policy authorization (`09-security-governance`), schema migration governance, and cross-module idempotency namespace governance (`./accepted-receipt-and-idempotency-contract.md`) remain separate authoritative contracts.
- **Pure-Architecture Boundary:** This document specifies normative Phase 1 architecture semantics only and does not modify `crates/**`, `scripts/ci/**`, or `.github/workflows/**`.
