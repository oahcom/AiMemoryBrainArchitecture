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
    source: null
    en: "docs/en/04-memory-compiler/phase-1-event-store-contract.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/phase-1-event-store-contract.md"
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

Every ingress submission **MUST** carry explicit `scope`, authenticated `producer_actor_ref`, `payload_ref`, `payload_digest`, `idempotency_key` (`caller_idempotency_key`), and a **gateway-attested or producer-signed** `origin_timestamp_utc` (an RFC 3339 UTC timestamp cryptographically bound over the complete immutable logical submission tuple `(issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, operation_family, caller_idempotency_key, event_id, payload_digest, origin_timestamp_utc)`); the attestation **MUST NOT** be an unverified caller-mutable field. Retries **MUST** reuse the identical attestation and logical `event_id`; they **MUST NOT** mint a new `event_id` or refresh the timestamp, and submissions missing or failing attestation **MUST** fail closed prior to append. Aligned with the `#3119` **Candidate** cross-domain idempotency namespace in `accepted-receipt-and-idempotency-contract.md` §3 (`(issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, operation_family, caller_idempotency_key)`, pending formal B/H/I ratification of `ScopeRef` inclusion), unauthenticated claims (such as raw `ActorRef` strings) **MUST NOT** substitute for gateway authentication. The persisted unique key `(producer_actor_ref, idempotency_key)` uses the **Candidate encoding (`CANDIDATE_ENCODING_V1`, a non-frozen illustrative format rather than an approved or frozen encoding; pending formal B/H/I ratification of `validated_scope_binding` canonicalization in `#3119`)**: the authenticated ingress gateway derives `producer_actor_ref = sha256(jcs_rfc8785_utf8_nfc([issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, operation_family]))` using RFC 8785 (JCS) over UTF-8 NFC-normalized non-null strings so distinct principals, tenants, security domains, scopes, or operation families cannot collide or forge another actor's key. Scope authorization **MUST** be verified before any new append or receipt replay is returned.

The durable storage implementation **MUST** provide atomic durable commits and bounded write-contention handling; in-memory mode is a test fixture only and does not establish durable custody. Startup initialization transactionally backfills missing compile-intent outbox rows for previously accepted events and **MUST NOT** mutate original event identity or `accepted_at`.

## 2. Phase 1 Event Store State Machine (9 States / Outcomes)

The ingress lifecycle comprises **4 progression states** on the happy path and **5 terminal/branch outcomes**. Every state transition not explicitly permitted in the matrix below **MUST NOT** occur and **MUST** fail closed.

### 2.1 State Definitions

1. **`RECEIVED`**: Authenticated ingress request has passed envelope schema validation and entered the Event Store ingress boundary (pending Scope authorization as the first precedence check).
2. **`DEDUP_CHECKED`**: Inside a single serializable write transaction, the store has evaluated `(producer_actor_ref, idempotency_key)` against the active idempotency ledger, Forget/Tombstone index, and both retention coordinates.
3. **`DURABLY_APPENDED`**: The event envelope, payload reference/digest, receipt record, initial `Pending` processing state, compile-intent outbox row, and gap-free `commit_watermark` have been durably committed in the same transaction.
4. **`RECEIPT_ISSUED`**: The deterministic `AcceptedReceipt` bound to the committed event and `commit_watermark` has been serialized and returned to the caller.
5. **`DUPLICATE_REPLAYED`**: A replay matched an existing `(producer_actor_ref, idempotency_key)` inside the retention window with an identical `payload_digest` and non-forgotten state; the store returns the original `AcceptedReceipt` unchanged without creating duplicate intent or executing work.
6. **`IDEMPOTENCY_CONFLICT`**: A submission matched an existing `(producer_actor_ref, idempotency_key)` with a different `payload_digest`; the store **MUST** reject the request with error code `IDEMPOTENCY_CONFLICT` and **MUST NOT** mutate stored state or issue a receipt.
7. **`APPEND_FAILED`**: The write transaction could not obtain write admission within the configured contention budget or the durable commit failed; the store **MUST** issue zero receipt. When atomic rollback with zero side effects is confirmed (`PROVEN_NONE`), the store **MUST** leave `commit_watermark` unchanged and return Tier-1 canonical error code `STORAGE_BUSY_RETRYABLE` (`RETRY_SAME_KEY`, mapped to BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`); when the durable commit outcome is indeterminate (`SIDE_EFFECT_UNKNOWN`), the store **MUST** return Tier-1 canonical error code `COMMIT_OUTCOME_UNKNOWN` (`RECONCILE_FIRST`, mapped to BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036` per `01-system-architecture/system-architecture-specification.md` and `08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md` §4.2)—the backend durable commit may already have succeeded so `commit_watermark` **MUST NOT** be assumed unchanged, and the caller **MUST** perform WAL/idempotent reconciliation (`RECONCILE_FIRST`) / read-after-write verification before retrying or assuming non-commit.
8. **`IDEMPOTENCY_WINDOW_EXPIRED`**: An existing-key replay or duplicate lookup is outside the retention window when either its original `commit_watermark` is below `commit_watermark_floor` or its attested `origin_timestamp_utc` is below `origin_timestamp_utc_floor`; the store **MUST** fail closed with `IDEMPOTENCY_WINDOW_EXPIRED` and **MUST NOT** silently re-append.
9. **`FORGOTTEN_TOMBSTONE`**: A submission or replay matches a key or event covered by an authoritative Forget Fence / Tombstone; the store **MUST** fail closed with `FORGOTTEN_TOMBSTONE`, **MUST NOT** resurrect the event, and **MUST NOT** leak forgotten payload metadata or content.

### 2.2 Complete State-Transition Matrix (Zero Undefined Transitions)

| From State | Trigger / Condition | Next State / Outcome | Atomicity & Side-Effect Rule |
| --- | --- | --- | --- |
| `RECEIVED` | Scope authorization fails | Pre-dedup rejection (`SCOPE_DENIED`, BMCP `BMCP_AUTHORITY_OR_SCOPE_DENIED` / `-32033`) | Fail closed before opening the deduplication transaction; no lookup, append, or receipt (outside the 9-state append lifecycle) |
| `RECEIVED` | Scope authorization succeeds; enter the serialized write transaction | `DEDUP_CHECKED` | Authorization is the first precedence check; no state mutated yet |
| `DEDUP_CHECKED` | An authoritative Forget Tombstone covers the key or event | `FORGOTTEN_TOMBSTONE` | Highest precedence after Scope authorization; reject without digest comparison, resurrection, or payload disclosure |
| `DEDUP_CHECKED` | A durable pruned-key tombstone exists, or the applicable watermark/timestamp coordinate is below its corresponding `dedup_retention_lower_bound` floor | `IDEMPOTENCY_WINDOW_EXPIRED` | Reject before digest comparison or append; the store **MUST NOT** silently re-append |
| `DEDUP_CHECKED` | **Only after checks 1–3 pass:** an active in-window key exists and its `payload_digest` matches | `DUPLICATE_REPLAYED` | Return the original `AcceptedReceipt` unchanged; no new outbox row |
| `DEDUP_CHECKED` | **Only after checks 1–3 pass:** an active in-window key exists and its `payload_digest` differs | `IDEMPOTENCY_CONFLICT` | Reject with `IDEMPOTENCY_CONFLICT`; zero mutation |
| `DEDUP_CHECKED` | No active, pruned, or forgotten key exists; attested timestamp and next watermark both satisfy their respective floors; atomic append commits | `DURABLY_APPENDED` (`ACCEPTED`) | New durable append in one atomic transaction: event + receipt + outbox + `commit_watermark` |
| `DEDUP_CHECKED` | No active, pruned, or forgotten key exists; attested timestamp and next watermark both satisfy their respective floors; durable commit fails | `APPEND_FAILED` | Issue zero receipt; if atomic rollback with zero side effects is confirmed (`PROVEN_NONE`), leave `commit_watermark` unchanged and return `STORAGE_BUSY_RETRYABLE` (`RETRY_SAME_KEY`, BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`); if commit outcome is indeterminate (`SIDE_EFFECT_UNKNOWN`), return `COMMIT_OUTCOME_UNKNOWN` (`RECONCILE_FIRST`, BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`)—do not assume `commit_watermark` is unchanged until WAL/idempotent reconciliation confirms actual durable state |
| `RECEIVED` | After authorization, write admission exceeds the configured contention budget | `APPEND_FAILED` | Emit `STORAGE_BUSY_RETRYABLE`; zero receipt |
| `DURABLY_APPENDED` | Serialize and transmit deterministic `AcceptedReceipt` | `RECEIPT_ISSUED` | Receipt carries immutable `event_id`, `receipt_id`, `accepted_at`, `commit_watermark` |
| `DURABLY_APPENDED` | Process crash or transport drop before caller receives receipt | `DURABLY_APPENDED` (re-entered on retry) | Caller retry consumes `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` -> `RECEIPT_ISSUED` |
| `DUPLICATE_REPLAYED` | Return original `AcceptedReceipt` to authorized caller | `RECEIPT_ISSUED` | Byte-equivalent receipt fields; original `accepted_at` and `commit_watermark` preserved |
| `RECEIPT_ISSUED` | Terminal success state | (Terminal) | Subsequent identical retries re-enter at `RECEIVED` -> `DUPLICATE_REPLAYED` |
| `IDEMPOTENCY_CONFLICT` | Terminal rejection state | (Terminal) | No state transition; caller **MUST** reconcile payload/key |
| `APPEND_FAILED` | Terminal failure state | (Terminal) | For `STORAGE_BUSY_RETRYABLE` (`PROVEN_NONE`, BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`), caller may retry with identical `(producer_actor_ref, idempotency_key)`; for `COMMIT_OUTCOME_UNKNOWN` (`SIDE_EFFECT_UNKNOWN`, BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`), caller **MUST** reconcile first via WAL / idempotent retry / read-after-write verification (`ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` if committed) before retrying or advancing |
| `IDEMPOTENCY_WINDOW_EXPIRED` | Terminal fail-closed rejection | (Terminal) | The store **MUST NOT** silently re-append |
| `FORGOTTEN_TOMBSTONE` | Terminal fail-closed rejection | (Terminal) | Permanent suppression; the store **MUST NOT** resurrect the event |

## 3. TOCTOU Elimination & Atomic Persistence Invariants

1. **Single-Transaction Linearization:** The transition `DEDUP_CHECKED -> DURABLY_APPENDED` **MUST** execute inside a single serializable write transaction. Deduplication checks outside that transaction (read-then-write TOCTOU) are **FORBIDDEN**.
2. **Unique Constraint Enforcement:** The schema **MUST** enforce a unique constraint on `(producer_actor_ref, idempotency_key)` so that even under concurrent writers, at most one transaction can insert a new event for a given idempotency identity.
3. **Compile-Intent Outbox Atomicity:** The compile-intent outbox row is keyed by `event_id` and **MUST** commit in the exact same transaction as the event envelope and receipt record. The outbox row is a durable processing-intent ledger, not a dispatched queue message.

## 4. Crash-Recovery Receipt Reconstruction (`ALREADY_COMMITTED`)

If the process crashes, restarts, or loses the client transport after `DURABLY_APPENDED` commits and before `RECEIPT_ISSUED` reaches the caller:

1. The caller retries with the identical `(producer_actor_ref, idempotency_key)` and `payload_digest`.
2. Within the same serialized write transaction, the store detects the committed unique key and consumes the `ALREADY_COMMITTED` storage outcome.
3. After verifying Scope authorization, `payload_digest` equality, and absence of a Forget Tombstone, the store transitions to `DUPLICATE_REPLAYED` and deterministically reconstructs the **exact original `AcceptedReceipt`** (identical `event_id`, `receipt_id`, `accepted_at`, `payload_digest`, and `commit_watermark`) without allocating a new `commit_watermark` or creating a duplicate outbox row.

## 5. Gap-Free `commit_watermark` Handoff to `05-memory-runtime`

1. **Monotonic Gap-Free Allocation:** Each committed append receives a strictly increasing, gap-free `commit_watermark` allocated at the successful atomic-commit linearization point.
2. **Zero Visibility on Uncommitted/Aborted Appends vs. Indeterminate Commit Boundary:** Any rolled-back, conflicted (`IDEMPOTENCY_CONFLICT`), expired (`IDEMPOTENCY_WINDOW_EXPIRED`), tombstoned (`FORGOTTEN_TOMBSTONE`), or confirmed zero-side-effect failed (`APPEND_FAILED` with `PROVEN_NONE` / `STORAGE_BUSY_RETRYABLE`, BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`) submission **MUST NOT** advance `commit_watermark` and **MUST NOT** become visible to `05-memory-runtime` readers. By contrast, an indeterminate commit outcome (`APPEND_FAILED` with `SIDE_EFFECT_UNKNOWN` / `COMMIT_OUTCOME_UNKNOWN`, BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`) represents an uncertain commit boundary where backend durable persistence may already have occurred; callers **MUST NOT** assume `commit_watermark` did not advance and **MUST** execute WAL / idempotent reconciliation / read-after-write verification (`RECONCILE_FIRST`) to determine authoritative durable state before retrying or advancing (if the backend actually committed, `commit_watermark` advanced atomically at that commit linearization point and reconciliation returns `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED`; only if reconciliation proves non-commit is `commit_watermark` unchanged and invisible to readers).
3. **Read-Your-Writes Handoff:** `AcceptedReceipt.commit_watermark` serves as the durable lower bound for downstream `05-memory-runtime` visibility checks; readers **MUST** observe only events with `event.commit_watermark <= published_commit_watermark`.

## 6. Deduplication Retention Lower-Bound Specification

The Event Store **MUST** maintain an explicit, persisted two-coordinate `dedup_retention_lower_bound = (commit_watermark_floor, origin_timestamp_utc_floor)`. The coordinates are independent and are compared only with their respective floors; cross-dimension comparisons are undefined:

- An entry is in-window only when both `entry.commit_watermark >= commit_watermark_floor` and `entry.origin_timestamp_utc >= origin_timestamp_utc_floor`; equality is included. Entries meeting both floors **MUST** remain queryable for exact deduplication and `AcceptedReceipt` reconstruction; an entry below either floor is outside the retention window.
- **Durable Pruned-Key Tombstone & Non-Reissuable Attestation:** When an active dedup ledger entry is pruned below either retention floor, the store **MUST** retain a compact durable pruned-key tombstone `(producer_actor_ref, caller_idempotency_key, pruned_watermark)` across the configured maximum replay horizon, and the ingress gateway **MUST** enforce non-reissuable attestation issuance per `(producer_actor_ref, caller_idempotency_key)` under the verification profile in `09-security-governance/principal-actor-and-authorization-contract.md`. The gateway **MUST NOT** issue a second attestation for the same identity/key; verification **MUST** fail closed (Default-Deny) when unavailable or indeterminate. Precedence is: Scope authorization first; authoritative Forget Tombstone overrides every replay and retention outcome; a pruned-key tombstone overrides any fresh timestamp or new `event_id`; for an active key, evaluate both retention coordinates before comparing digests; for an absent key, validate the attested timestamp and next allocated watermark against their respective floors before append; a failed comparison maps to `IDEMPOTENCY_WINDOW_EXPIRED` before append. Consequently, both (a) a replay with `origin_timestamp_utc < origin_timestamp_utc_floor` and (b) a post-pruning attempt using the same key with a fresh timestamp and new `event_id` **MUST** hit the durable pruned-key tombstone and fail closed with `IDEMPOTENCY_WINDOW_EXPIRED`.
- Retention pruning **MUST NOT** delete Forget Tombstone markers required to enforce `FORGOTTEN_TOMBSTONE` suppression while backup/replay windows remain open.

## 7. Negative Fail-Closed Conformance Vectors

All Phase 1 Event Store implementations **MUST** pass the following 7 falsifiable negative/recovery vectors using exact `SCREAMING_SNAKE_CASE` error codes:

| Vector ID | Scenario & Input | Expected State / Error Code | Mandatory Invariant |
| --- | --- | --- | --- |
| `ES-NEG-01` | Existing `(producer_actor_ref, idempotency_key)` re-submitted with different `payload_digest` | `IDEMPOTENCY_CONFLICT` | Zero DB mutation; zero new outbox row; `commit_watermark` unchanged; zero receipt |
| `ES-NEG-02` | Replay submission whose original watermark or attested timestamp is strictly below its corresponding retention floor | `IDEMPOTENCY_WINDOW_EXPIRED` | Fail-closed rejection; the store **MUST NOT** silently re-append |
| `ES-NEG-03` | Submission or replay matching an event covered by authoritative Forget Tombstone | `FORGOTTEN_TOMBSTONE` | Fail-closed rejection; zero resurrection; zero forgotten payload or metadata leak |
| `ES-NEG-04` | Concurrent write admission held beyond the configured contention budget (`STORAGE_BUSY_RETRYABLE`) | `APPEND_FAILED` / `STORAGE_BUSY_RETRYABLE` | Atomic rollback; zero receipt; `commit_watermark` unchanged; safe to retry with same key |
| `ES-REC-05` | Crash injected after `DURABLY_APPENDED` commit and before `RECEIPT_ISSUED` transmission; caller retries same key + digest | `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` -> `RECEIPT_ISSUED` | Reconstructed `AcceptedReceipt` matches original `event_id`, `receipt_id`, `accepted_at`, `commit_watermark`; zero duplicate outbox row |
| `ES-NEG-06` | Post-pruning submission reusing pruned `(producer_actor_ref, caller_idempotency_key)` + same `payload_digest` with fresh `origin_timestamp_utc` and new `event_id` | `IDEMPOTENCY_WINDOW_EXPIRED` | Durable pruned-key tombstone rejects fresh-attestation replay fail-closed; zero re-append; `commit_watermark` unchanged |
| `ES-NEG-07` | Eligible new submission reaches `DEDUP_CHECKED` and fails during durable commit (confirmed atomic rollback vs. indeterminate commit outcome) | `APPEND_FAILED` / `STORAGE_BUSY_RETRYABLE` (`PROVEN_NONE`, BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`) or `COMMIT_OUTCOME_UNKNOWN` (`SIDE_EFFECT_UNKNOWN`, BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`) | Zero receipt issued; confirmed atomic rollback leaves `commit_watermark` unchanged with zero DB/outbox mutation (`RETRY_SAME_KEY`); indeterminate commit outcome does not guarantee `commit_watermark` is unchanged and requires WAL/idempotent reconciliation (`RECONCILE_FIRST`) to confirm actual durable state before retrying or advancing |

## 8. Non-Goals and Architecture Boundaries

- **No Payload Byte Storage or Re-Hashing:** The Event Store persists declared `payload_ref` and `payload_digest`; payload byte custody and digest computation remain upstream assertions.
- **No Queue Dispatch or Worker Leases:** Queue delivery, worker leases, compiler processing-state transitions beyond initial `Pending`, and distributed transactions remain outside this unit.
- **Separate Policy Authorities:** Retention/Forget policy authorization (`09-security-governance`), schema migration governance, and cross-module idempotency namespace governance (`./accepted-receipt-and-idempotency-contract.md`) remain separate authoritative contracts.
- **Pure-Architecture Boundary:** This document specifies normative Phase 1 architecture semantics only and does not modify `crates/**`, `scripts/ci/**`, or `.github/workflows/**`.
