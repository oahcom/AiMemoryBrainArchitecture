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

Every ingress submission **MUST** carry explicit `scope`, authenticated `producer_actor_ref`, `payload_ref`, `payload_digest` (bound to the gateway-attested `(digest_profile_id, digest_profile_version, semantic_request_digest)` per §1.2 below), `idempotency_key` (`caller_idempotency_key`), and a **gateway-attested or producer-signed** `origin_timestamp_utc` (an RFC 3339 UTC timestamp cryptographically bound over the complete immutable logical submission tuple `(issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family, caller_idempotency_key, event_id, payload_digest, origin_timestamp_utc)`—where `event_store_operation_family` deterministically encodes `schema_major` via `h2e-op:v2:` below—and bound to the canonical 6-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`); the attestation **MUST NOT** be an unverified caller-mutable field. Retries **MUST** reuse the identical attestation and logical `event_id`; they **MUST NOT** mint a new `event_id` or refresh the timestamp, and submissions missing or failing attestation **MUST** fail closed prior to append. Aligned with the `#3324` / `#4244` canonical 6-tuple idempotency SSOT (`HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` in `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.5 and `accepted-receipt-and-idempotency-contract.md` §3.1; `key_profile` is a Stage-2 pre-ledger validation profile rather than a tuple dimension or hash input, and Agent/Session are authorization attributes rather than dimensions), unauthenticated claims (such as raw `ActorRef` strings) **MUST NOT** substitute for gateway authentication.

### 1.1 `CANDIDATE_ENCODING_V1` Projection, `validated_scope_binding` Canonicalization, Domain Separation, Migration Window & Golden Vector

The persisted Event Store unique key `(producer_actor_ref[32 bytes], idempotency_key)` preserves the Phase-1 two-part storage key via the **candidate `h2e-op:v2:` / `CANDIDATE_ENCODING_V1` 6-element projection (Draft / pending formal Owner E and B/H/I ratification, not yet a frozen wire encoding)** specified in `accepted-receipt-and-idempotency-contract.md` §3.1:

1. **Deterministic Injective Layer-08 (`#3324`) -> Layer-04 Projection & 6-Element Non-Empty Invariant:** The authenticated ingress gateway maps `tenant_id` + validated `ScopeContext` and `owner_id` into `[issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding]`, maps `namespace` + `schema_major` -> registered `canonical_protocol_domain` and authenticated registry-bound `canonical_tool_ref`, maps `operation_type` -> registered `canonical_operation_family`, and derives the sixth element `event_store_operation_family = "h2e-op:v2:v" + DECIMAL(schema_major) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_operation_family))` (where `DECIMAL(schema_major)` is the canonical unpadded base-10 positive integer without leading zeros, e.g., `v1`, `v2`). The JCS array **MUST** contain **exactly 6 elements**; every element **MUST** be a non-null, non-empty, non-whitespace-only UTF-8 NFC string with zero NUL (`0x00`) or ASCII control bytes (`0x00–0x1F`, `0x7F`), bounded by `1..256` UTF-8 bytes for each of the first 4 actor elements, `1..16,384` ASCII bytes for `validated_scope_binding`, and `1..2,048` ASCII bytes for `event_store_operation_family`. Any missing, `null`, empty, non-string, invalid-UTF-8, or over-length element **MUST** fail closed pre-ledger (`SCOPE_INVALID` / `INVALID_REQUEST_SYNTAX`) with zero ledger writes.
2. **Deterministic `validated_scope_binding` Serialization (5th Element — Structured `ScopeContext` -> Single String):** Consuming the structurally validated `ScopeContext` from `02-domain-model/scope-and-permission-model.md` §§3–4, 16–17 (`Tenant` is bound via Environment Scope, never a `ScopeKind`), the ingress gateway **MUST** serialize `(tenant_id, canonical_scope_set)` injectively as:
   - Normalize `tenant_id` to UTF-8 NFC (`1..256` UTF-8 bytes, non-empty, non-whitespace, no control bytes; invalid/missing -> `SCOPE_INVALID`).
   - Validate `canonical_scope_set` contains `1..64` typed scope entries `(scope_kind, scope_id, environment_version?)` (empty or `> 64` -> `SCOPE_INVALID`). Each `scope_kind` MUST be one of the closed 8-kind enumeration values (`User`, `Project`, `Agent`, `Agent Instance`, `Task`, `Session`, `Environment`, `System`; raw `Tenant` -> `SCOPE_INVALID`), each `scope_id` MUST be non-empty UTF-8 NFC (`1..256` UTF-8 bytes, no control bytes), and `scope_kind == "Environment"` MUST carry a non-empty UTF-8 NFC `environment_version` (`1..128` UTF-8 bytes, no control bytes; missing/null/empty -> `UNVERSIONED_ENVIRONMENT_SCOPE`; non-`Environment` kinds MUST omit `environment_version`).
   - **Deduplicate & Sort:** Deduplicate exact identical `(scope_kind, scope_id, environment_version)` tuples (conflicting `environment_version` for the same `(scope_kind, scope_id)` -> `SCOPE_INVALID`), then sort in strictly ascending lexicographical order by raw UTF-8 bytes of `(UTF8_NFC(scope_kind), UTF8_NFC(scope_id), UTF8_NFC(environment_version_or_empty))`.
   - **Encode:** Map each sorted unique entry to `BASE64URL_NOPAD(UTF8_NFC(scope_kind)) + "." + BASE64URL_NOPAD(UTF8_NFC(scope_id))` (or `+ "." + BASE64URL_NOPAD(UTF8_NFC(environment_version))` when `scope_kind == "Environment"`), join entries with `","`, and emit:
     `validated_scope_binding = "scope-bind:v1:" + BASE64URL_NOPAD(UTF8_NFC(tenant_id)) + ":" + JOIN(",", sorted_unique_entries)`
     Because RFC 4648 unpadded Base64URL (`[A-Za-z0-9_-]`) never emits `:`, `,`, or `.`, this encoding is strictly deterministic and injective (total length `<= 16,384` ASCII bytes; overflow -> `SCOPE_INVALID`).
3. **Domain-Separated SHA-256 & Full-Tuple Collision Verification:** Compute `producer_actor_ref = SHA-256(UTF8("aimba:event-store-producer-actor-ref:v2") || 0x00 || jcs_rfc8785_utf8_nfc([issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family]))` (32 raw bytes; lowercase 64-hex in logs/vectors). The explicit `0x00`-terminated domain prefix prevents cross-protocol hash confusion with `aimba:idempotency-request-digest:v1` or `aimba:idempotency-forget-tombstone:v1`. Because SHA-256 is collision-resistant rather than mathematically injective, active-ledger digest-index hits on `(producer_actor_ref, idempotency_key)` **MUST** retain and verify exact full canonical 6-field `HIdempotencyIdentity` tuple equality (per Layer-08 §3.2/§3.5 and `accepted-receipt-and-idempotency-contract.md` §3.1/§3.5).
4. **Legacy Record Cutover & Migration Window (`pre-h2e-op:v2` -> `h2e-op:v2:`):** Partition activation establishes an explicit monotonic cutover epoch `(cutover_watermark, cutover_timestamp_utc)`: (a) all **new** admissions at/after cutover MUST use `h2e-op:v2:` + domain-separated `CANDIDATE_ENCODING_V1` and `22..128`-byte keys; (b) pre-`h2e-op:v2` records (and legacy `16..21`-byte receipts) remain **strictly read-only isolated** during their remaining H `replay_horizon` / E `dedup_retention_lower_bound` drain window with zero cross-lookup, silent fallback, re-hashing, or in-place key rewriting; (c) committed `ForgetFence` tombstones continue enforcing `FORGOTTEN_TOMBSTONE` across both legacy and `h2e-op:v2:` namespaces for the full Forget/backup retention horizon; (d) once all legacy records drain past retention and compact into permanent non-reuse / pruned-key tombstones, legacy replay lookup closes permanently.
5. **Positive Golden Vector (`ES-POS-01` — `CANDIDATE_ENCODING_V1`):**
   - **Inputs:** `issuer_ref = "https://idp.acme.example"`, `authenticated_principal_ref = "principal:svc-ingestor-01"`, `producer_identity_ref = "producer:app-brain-gw"`, `security_domain_ref = "sec-domain:prod-jp"`, `tenant_id = "tenant-acme"`, raw unsorted duplicate scopes `[("User", "usr-42"), ("Environment", "env-prod-tokyo", "2026.12"), ("User", "usr-42")]`, `schema_major = 1`, `canonical_protocol_domain = "bmcp.memory"`, `canonical_tool_ref = "tool.event.ingest"`, `canonical_operation_family = "event.ingest"`.
   - **Deduplicated & UTF-8 Byte-Sorted `canonical_scope_set`:** `[("Environment", "env-prod-tokyo", "2026.12"), ("User", "usr-42")]`.
   - **`validated_scope_binding`:** `scope-bind:v1:dGVuYW50LWFjbWU:RW52aXJvbm1lbnQ.ZW52LXByb2QtdG9reW8.MjAyNi4xMg,VXNlcg.dXNyLTQy`
   - **`event_store_operation_family`:** `h2e-op:v2:v1:Ym1jcC5tZW1vcnk:dG9vbC5ldmVudC5pbmdlc3Q:ZXZlbnQuaW5nZXN0`
   - **RFC 8785 JCS 6-Element Preimage:** `["https://idp.acme.example","principal:svc-ingestor-01","producer:app-brain-gw","sec-domain:prod-jp","scope-bind:v1:dGVuYW50LWFjbWU:RW52aXJvbm1lbnQ.ZW52LXByb2QtdG9reW8.MjAyNi4xMg,VXNlcg.dXNyLTQy","h2e-op:v2:v1:Ym1jcC5tZW1vcnk:dG9vbC5ldmVudC5pbmdlc3Q:ZXZlbnQuaW5nZXN0"]`
   - **Domain-Separated `producer_actor_ref` (`SHA-256(UTF8("aimba:event-store-producer-actor-ref:v2") || 0x00 || jcs_bytes)`):** `651f6ced709d174ffed21c5aa105cbc41ea90b071d306cff9faeea8c9fd2da4e`

### 1.2 Dual-Digest Binding & Conflict-Mapping Closure (`payload_digest` <-> `aimba:idempotency-request-digest:v1`)

To prevent semantic drift between raw blob integrity and Layer-04 idempotency equivalence (`accepted-receipt-and-idempotency-contract.md` §3.5), Event Store ingress binds two distinct digests without re-hashing raw payload bytes inside the store (§8):

- **Authoritative Idempotency Digest (`payload_digest == semantic_request_digest`):** The Event Store `payload_digest` column used for `DUPLICATE_REPLAYED` vs. `IDEMPOTENCY_CONFLICT` evaluation **MUST** persist and compare the gateway-attested `semantic_request_digest` computed under `aimba:idempotency-request-digest:v1` (RFC 8785 JCS over the closed 13-key allowlist in `accepted-receipt-and-idempotency-contract.md` §3.5, with `$.semantic_request_body` embedding `payload_ref` and `raw_payload_digest`), paired with its immutable `(digest_profile_id, digest_profile_version)` metadata.
- **Optional Raw Blob Custody Digest (`raw_payload_digest`):** The SHA-256 digest of immutable raw payload bytes referenced by `payload_ref` MAY be persisted alongside `payload_digest` for blob-staging verification, but **MUST NEVER** substitute for `semantic_request_digest` during idempotency equivalence checks.
- **Deterministic Conflict & Profile-Mismatch Mapping:**
  1. Missing, unregistered, or unsupported `(digest_profile_id, digest_profile_version)` -> pre-ledger fail-closed reject `DIGEST_PROFILE_UNSUPPORTED` (`N-07`, zero writes).
  2. Stored record and incoming request carry differing `(digest_profile_id, digest_profile_version)` -> fail-closed `DIGEST_PROFILE_MISMATCH` (`N-08`, zero writes; never equate digests across profiles).
  3. Identical `(digest_profile_id, digest_profile_version)` and byte-equal `payload_digest` (`== semantic_request_digest`) — and matching `raw_payload_digest` whenever both records carry it — -> `DUPLICATE_REPLAYED`.
  4. Identical `(digest_profile_id, digest_profile_version)` with differing `payload_digest` (`!= semantic_request_digest`, including identical raw payload bytes under different `semantic_preconditions`, `policy_options`, `target_resource_ref`, or `operation_method`), or differing `raw_payload_digest` under an identical `semantic_request_digest` -> `IDEMPOTENCY_CONFLICT` (1:1 alias of Layer-08 §3.6 `IDEMPOTENCY_PAYLOAD_CONFLICT`, `N-04`, zero writes).

The durable storage implementation **MUST** provide atomic durable commits and bounded write-contention handling; in-memory mode is a test fixture only and does not establish durable custody. Startup initialization transactionally backfills missing compile-intent outbox rows for previously accepted events and **MUST NOT** mutate original event identity or `accepted_at`.

## 2. Phase 1 Event Store State Machine (10 States / Outcomes)

The ingress lifecycle comprises **4 progression states** on the happy path and **6 terminal/branch outcomes**. Every state transition not explicitly permitted in the matrix below **MUST NOT** occur and **MUST** fail closed.

### 2.1 State Definitions

1. **`RECEIVED`**: Ingress request has already passed **Stage 1** gateway caller authentication & Layer-09 cryptographic signature verification (`accepted-receipt-and-idempotency-contract.md` §3.2) and **Stage 2** `idempotency_key` encoding/entropy pre-check (`22..128` bytes, `key_profile`), plus envelope schema validation, and entered the Event Store ingress boundary prior to **Stage 3** Scope authorization and **Stage 3b** `origin_timestamp_utc` tuple attestation verification.
2. **`DEDUP_CHECKED`**: Inside a single serializable write transaction, the store has evaluated `(producer_actor_ref, idempotency_key)` against the active idempotency ledger, Forget/Tombstone index, and both retention coordinates.
3. **`DURABLY_APPENDED`**: The event envelope, payload reference and bound `payload_digest` (`semantic_request_digest` + profile metadata per §1.2), receipt record, initial `Pending` processing state, compile-intent outbox row, and E-owned gap-free ingress `commit_watermark` (`append_watermark` / `SourceEventCursor` sequence; strictly distinct from D-owned `CanonicalCommitCursor` per §5) have been durably committed in the same transaction.
4. **`RECEIPT_ISSUED`**: The deterministic `AcceptedReceipt` bound to the committed event and E-owned ingress `commit_watermark` (`append_watermark`) has been serialized and returned to the caller.
5. **`DUPLICATE_REPLAYED`**: A replay matched an existing `(producer_actor_ref, idempotency_key)` inside the retention window with matching `(digest_profile_id, digest_profile_version)`, byte-equal `payload_digest` (`== semantic_request_digest` per §1.2), full 6-field `HIdempotencyIdentity` equality, and non-forgotten state; the store returns the original `AcceptedReceipt` unchanged without creating duplicate intent or executing work.
6. **`IDEMPOTENCY_CONFLICT`**: A submission matched an existing `(producer_actor_ref, idempotency_key)` within the active window with a differing `payload_digest` (`!= semantic_request_digest`, or mismatched `raw_payload_digest` per §1.2); the store **MUST** reject the request with error code `IDEMPOTENCY_CONFLICT` (1:1 alias of Layer-08 `IDEMPOTENCY_PAYLOAD_CONFLICT`) and **MUST NOT** mutate stored state or issue a receipt.
7. **`APPEND_FAILED`**: The write transaction could not obtain write admission within the configured contention budget (`STORAGE_BUSY_RETRYABLE`) or the durable commit failed; the store **MUST** roll back atomically, issue zero receipt, and **MUST NOT** advance E-owned `commit_watermark` (`append_watermark`).
8. **`IDEMPOTENCY_WINDOW_EXPIRED`**: An existing-key replay or duplicate lookup is outside the retention window when either its original `commit_watermark` is below `commit_watermark_floor` or its attested `origin_timestamp_utc` is below `origin_timestamp_utc_floor`; the store **MUST** fail closed with `IDEMPOTENCY_WINDOW_EXPIRED` and **MUST NOT** silently re-append.
9. **`FORGOTTEN_TOMBSTONE`**: After Stage 1 caller auth/signature verification, Stage 2 key pre-check, Stage 3 Scope authorization, and Stage 3b `origin_timestamp_utc` tuple attestation verification all succeed, a submission or replay matches a key or event covered by an authoritative Forget Fence / Tombstone; the store **MUST** fail closed with `FORGOTTEN_TOMBSTONE`, **MUST NOT** resurrect the event, and **MUST NOT** leak forgotten payload metadata or content.
10. **`ATTESTATION_REJECTED`**: After Stage 1 caller auth/signature verification, Stage 2 key pre-check, and Stage 3 Scope authorization succeed (in-store precedence #1), an ingress submission carries neither a valid `gateway-attested` nor a valid `producer-signed` `origin_timestamp_utc`, or fails cryptographic tuple attestation verification; as the Stage 3b (in-store precedence #2) check strictly prior to `DEDUP_CHECKED` (preventing unauthenticated or unattested callers from probing Forget Tombstone existence), the store **MUST** fail closed with registered error code `INVALID_REQUEST_SYNTAX` (missing compliant attestation) or `SIGNATURE_INVALID` (cryptographic attestation verification failure), with zero DB mutation, zero `commit_watermark` advance, and zero receipt.

### 2.2 Complete State-Transition Matrix (Zero Undefined Transitions)

| From State | Trigger / Condition | Next State / Outcome | Atomicity & Side-Effect Rule |
| --- | --- | --- | --- |
| `RECEIVED` | Scope authorization fails | `SCOPE_VIOLATION` (rejected before deduplication) | Fail closed before opening the deduplication transaction; no lookup, append, or receipt |
| `RECEIVED` | After Scope authorization succeeds, submission carries neither a valid `gateway-attested` nor a valid `producer-signed` `origin_timestamp_utc`, or provided cryptographic tuple attestation fails verification | `ATTESTATION_REJECTED` (`INVALID_REQUEST_SYNTAX` if missing; `SIGNATURE_INVALID` if cryptographic verification fails) | Precedence #2 check (strictly after Scope authorization and prior to opening the deduplication transaction / `DEDUP_CHECKED`, preventing unauthenticated/unsigned Tombstone probing); zero DB mutation, zero `commit_watermark` advance, zero receipt |
| `RECEIVED` | Scope authorization and attestation verification (valid `gateway-attested` or valid `producer-signed` `origin_timestamp_utc`) both succeed; enter the serialized write transaction | `DEDUP_CHECKED` | Scope authorization is precedence #1 and attestation verification is precedence #2; no state mutated yet |
| `DEDUP_CHECKED` | An authoritative Forget Tombstone covers the key or event | `FORGOTTEN_TOMBSTONE` | Precedence #3 — highest precedence across all post-Scope-authorization and post-Attestation-verification write/deduplication paths (overriding ordinary duplicates, retention checks, and normal writes); reject without digest comparison, resurrection, or payload disclosure |
| `DEDUP_CHECKED` | A durable pruned-key tombstone exists, or the applicable watermark/timestamp coordinate is below its corresponding `dedup_retention_lower_bound` floor | `IDEMPOTENCY_WINDOW_EXPIRED` | Reject before digest comparison or append; the store **MUST NOT** silently re-append |
| `DEDUP_CHECKED` | **Only after checks 1–4 pass:** an active in-window key exists, its `(digest_profile_id, digest_profile_version)` matches, and its `payload_digest` (`semantic_request_digest` per §1.2) matches (with full 6-tuple equality) | `DUPLICATE_REPLAYED` | Return the original `AcceptedReceipt` unchanged; no new outbox row |
| `DEDUP_CHECKED` | **Only after checks 1–4 pass:** an active in-window key exists and its `(digest_profile_id, digest_profile_version)` differs (`DIGEST_PROFILE_MISMATCH`) or its `payload_digest` (`semantic_request_digest` / `raw_payload_digest` per §1.2) differs | `IDEMPOTENCY_CONFLICT` (or `DIGEST_PROFILE_MISMATCH`) | Reject with `IDEMPOTENCY_CONFLICT` / `DIGEST_PROFILE_MISMATCH`; zero mutation |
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

## 5. E-Owned Ingress `append_watermark` (`commit_watermark`) vs. D-Owned `CanonicalCommitCursor` Boundary

1. **Monotonic Gap-Free E-Owned Ingress Allocation (`append_watermark` / `SourceEventCursor`):** Each committed Event Store append receives a strictly increasing, gap-free E-owned ingress watermark (`AcceptedReceipt.commit_watermark`, semantically `append_watermark`, carried within E's partition-scoped `SourceEventCursor`) allocated at the successful `DURABLY_APPENDED` atomic-commit linearization point within the Event Store ingress partition.
2. **Zero Visibility on Uncommitted/Aborted Appends:** Any rolled-back, attestation-rejected (`ATTESTATION_REJECTED`), conflicted (`IDEMPOTENCY_CONFLICT`), expired (`IDEMPOTENCY_WINDOW_EXPIRED`), tombstoned (`FORGOTTEN_TOMBSTONE`), or failed (`APPEND_FAILED`) submission **MUST NOT** advance E's `commit_watermark` (`append_watermark`) and **MUST NOT** become visible to ingress/outbox consumers or downstream readers.
3. **Strict Ownership Separation — Zero Implicit Equivalence with D-Owned `CanonicalCommitCursor` (`#4244` / `SR21-01` §1 / `accepted-receipt-and-idempotency-contract.md` §5):**
   - **Owner E (`04-memory-compiler`)** exclusively owns `AcceptedReceipt.commit_watermark` (`append_watermark` / `SourceEventCursor`), which governs **source-event ingress custody, outbox/compiler replay, and E deduplication retention (`dedup_retention_lower_bound`) only**.
   - **Owner D (`03-memory-brain`)** is the **sole authoritative issuer and mapping authority** for the partition-scoped 5-tuple `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` allocated exclusively upon D's canonical memory commit (`SR21-01` §1, `SR11-03` §2).
   - **Implicit Equivalence Forbidden:** `AcceptedReceipt.commit_watermark` (`append_watermark` / `SourceEventCursor`) **MUST NEVER** be equated to, copied into, cast as, or used to synthesize `CanonicalCommitCursor.sequence` or a 5-tuple `CanonicalCommitCursor`. Bare scalar `commit_watermark` / `published_commit_watermark` handoff to `05-memory-runtime` is **FORBIDDEN**.
   - **Runtime Canonical Visibility Boundary (`05-memory-runtime`):** Downstream `05-memory-runtime` canonical read-your-writes visibility and `IndexWatermark.applied_through` (`IndexWatermark = (applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)` in `05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md`) **MUST consume ONLY the D-issued 5-tuple `CanonicalCommitCursor`** returned via D's `CanonicalCommitReceipt` (cross-partition comparison MUST fail closed with `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`), while `applied_fence_cursor`, `permission_epoch`, and `applied_lifecycle_cursor` are advanced independently by Owner D and Owner I. Canonical readers **MUST** observe only same-partition canonical commits with `commit.cursor.sequence <= IndexWatermark.applied_through.sequence`, and advancing `applied_through` **MUST NOT** be treated as Forget proof or substitute for the other three axes.

### 5.1 Cross-Module Handoff & Invariant Binding

- **Storage Serialization (`#3118`):** Atomic `DEDUP_CHECKED -> DURABLY_APPENDED` linearization, gap-free E-owned `commit_watermark` (`append_watermark`) allocation, and `ALREADY_COMMITTED` crash-reentry detection align with the single `BEGIN IMMEDIATE` transaction contract in `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` (currently `Draft` / `Informative` pending Owner D/E ratification; companion `Under-Review` specification `10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md`).
- **Receipt & Idempotency Namespace (`#3119`):** `AcceptedReceipt` fields, `CANDIDATE_ENCODING_V1` cross-domain identity alignment, `validated_scope_binding` serialization, and dual-digest binding follow [accepted-receipt-and-idempotency-contract.md](./accepted-receipt-and-idempotency-contract.md).
- **Runtime Visibility (`05-memory-runtime`):** E's `AcceptedReceipt.commit_watermark` (`append_watermark` / `SourceEventCursor`) stops at the ingress/compiler custody boundary and **MUST NOT** be equated to `CanonicalCommitCursor.sequence`. Downstream `05-memory-runtime` canonical read-your-writes visibility and fence-aware cache convergence MUST consume **only** the Owner D-issued 5-tuple `CanonicalCommitCursor` (never a bare scalar or E ingress watermark) strictly as the `IndexWatermark.applied_through` axis per [fence-aware-retrieval-and-cache-convergence-contract.md](../05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md) (invariants `I-05`, `I-14`), while `applied_fence_cursor`, `permission_epoch`, and `applied_lifecycle_cursor` remain independently governed by Owner D and Owner I.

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

- **No Payload Byte Storage or Re-Hashing:** The Event Store persists declared `payload_ref` and the gateway-attested `(digest_profile_id, digest_profile_version, payload_digest == semantic_request_digest)` (plus optional `raw_payload_digest` per §1.2); raw payload byte custody and upstream `aimba:idempotency-request-digest:v1` / raw-byte digest computation remain upstream gateway/staging assertions.
- **No Queue Dispatch or Worker Leases:** Queue delivery, worker leases, compiler processing-state transitions beyond initial `Pending`, and distributed transactions remain outside this unit.
- **Separate Policy Authorities:** Retention/Forget policy authorization (`09-security-governance`), schema migration governance, and cross-module idempotency namespace governance (`./accepted-receipt-and-idempotency-contract.md`) remain separate authoritative contracts.
- **Pure-Architecture Boundary:** This document specifies normative Phase 1 architecture semantics only and does not modify `crates/**`, `scripts/ci/**`, or `.github/workflows/**`.
