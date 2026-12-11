---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: normative-standard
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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3424"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror for #3424 (PR #3607); verified against root blob 2683b681bbeb72fac661d3ca0286806027bcaee8."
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/idempotency-key-profile-conflict-and-pending-reconciliation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/idempotency-key-profile-conflict-and-pending-reconciliation-contract.md"
---
- Source: [Normative source specification](../../../08-bmcp-protocol/idempotency-key-profile-conflict-and-pending-reconciliation-contract.md)
- Source revision: c1150235419141b5327d2ccb57e132f3deea797b
# Idempotency Key Profile, Conflict Redaction & Pending Reconciliation Contract (PG4-02)
## 1. Scope, Closure & Authority
- **Closure**: Resolves the normative gaps in `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` (L115, L131, L144–L161) and `07-agent-integration/delivery-replay-and-currentness.md` (L59–L73) for Issue `#3424` without modifying in-flight hotspot files.; **Owners**: **Owner H** (primary; BMCP wire/admission boundary, tuple identity, receipt projection), **Owner G** (authoritative Storage commit ledger and write-fence adjudication), **Owner D** (`ForgetFence` and erasure tombstones), **Owner C** (client retry backoff and currentness re-check).; **Invariants**: `I-13` (fail-closed scope isolation and zero-leak conflict proof), `I-16` (deterministic state transitions and strict single side-effect idempotency), `I-20` (`ForgetFence` dominance over receipt payloads), `I-23` (same-change-set bilingual sync), `I-24` (bilingual parity and protocol-layer purity; zero physical code bindings).
## 2. Authoritative Six-Field `HIdempotencyIdentity` & Tuple Encoding
- **Authoritative Six-Field `HIdempotencyIdentity`**: Every mutating BMCP request MUST be identified by the complete six-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` defined normatively in `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` (§3.1 & §3.5), never by the raw key alone:
  - `tenant_id`: canonical immutable tenant ID resolved from authenticated `tenant_or_scope` (`tenant_ref`).
  - `owner_id`: injective owner ID resolved from `(tenant_id, authority_ref, principal_ref)` through the authoritative owner registry.
  - `namespace`: stable namespace ID resolved from `(authority_ref, tool_ref, scope_ref)` through the authoritative namespace registry.
  - `operation_type`: registered stable operation-kind identifier (`operation_kind`) within the resolved namespace.
  - `idempotency_key`: opaque caller-generated `key` validated under its declared `key_profile` (`uuidv4_122b` or `opaque_csprng_128b_base64url`).
  - `schema_major`: positive integer major version of the request/receipt contract.
  - `protocol_domain` (`"bmcp/write/v1"`) and `key_profile` serve as fixed encoding/validation metadata, not extra tuple fields. Transport `attempt_id`, mutable `session_id`, and unmapped `agent_id` MUST NOT be included as deduplication dimensions.; **Versioned Unambiguous Tuple Encoding & `idempotency_tuple_hash`** — Ambiguous delimiter concatenation (e.g., `a:b:c`) is strictly prohibited. — Components MUST be encoded with versioned UTF-8 byte-length prefixes:
    `lp(s) = uint32_be(len_utf8(s)) || utf8(s)`     `canonical_tuple_bytes = "bmcp-idem-tuple/v1\0" || lp(protocol_domain) || lp(tenant_id) || lp(owner_id) || lp(namespace) || lp(operation_type) || lp(idempotency_key) || lp(schema_major)`   - `idempotency_tuple_hash = "sha256:" + hex_lower(SHA-256(canonical_tuple_bytes))`   - The same raw `key` under a different `tenant_id`, `owner_id`, `namespace`, `operation_type`, or `schema_major` MUST produce a distinct `idempotency_tuple_hash` and remain isolated.
## 3. Frozen `key_profile` Admission Rules & Falsifiable Entropy/PII Boundary
Every mutating BMCP request MUST declare a `key_profile` from the frozen 2-value enumeration:
| `key_profile` | Client CSPRNG Floor | Deterministic Server-Side Syntax Rules |
| :--- | :--- | :--- |
| `uuidv4_122b` | `>= 122 bits` | RFC 9562 lowercase 36-char UUIDv4 matching `^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`. MUST reject Nil (`00000000-0000-0000-0000-000000000000`), Max (`ffffffff-ffff-ffff-ffff-ffffffffffff`), uppercase, and non-v4 UUIDs. |
| `opaque_csprng_128b_base64url` | `>= 128 bits` | Unpadded ASCII URL-safe Base64 matching `^[A-Za-z0-9_-]{22,128}$` (rejects `<22` chars, `>128` chars, `=` padding, and non-ASCII/invalid chars). |
- **Separation of Client Generation Obligation vs. Server-Side Falsifiable Verification** — **Client Generation Obligation**: Callers MUST mint keys from a CSPRNG meeting the profile entropy floor before first transmission and retain the key across retries; callers MUST NOT derive keys from mutable `session_id`, timestamps, auto-increment counters, payload digests, or user/tenant identifiers. Because a server cannot mathematically prove CSPRNG provenance solely from a single valid output string, the server does not claim unfalsifiable online RNG attestation. — **Deterministic Server-Side Pre-Ledger Gate (`0` Writes)**: Prior to any ledger reservation or state write, the server MUST fail closed with `INVALID_IDEMPOTENCY_KEY` whenever any deterministic check fails:
    1. **Syntax, length, version/variant bit, or Nil/Max violation** against the declared `key_profile`.     2. **Detectable degenerate patterns (exact algorithm)**: parse UUIDv4 into its 16 bytes or strictly decode Base64URL into bytes; reject an all-zero byte sequence, a sequence in which every byte is identical, or any sequence of length `n >= 4p` for which every byte at index `i >= p` equals the byte at `i mod p`, for any period `p ∈ {1,2,3,4}`. Also reject a whole raw key that is exactly an RFC 3339 UTC timestamp (`YYYY-MM-DDTHH:mm:ss[.1..9 fractional digits]Z`) or contains a contiguous ASCII base-36 run of at least 12 characters whose values increase or decrease by exactly one modulo 36 (`0123456789abcdefghijklmnopqrstuvwxyz`, case-insensitive); the run may occur at a prefix or suffix. These byte and string predicates are deterministic; they do not estimate or prove entropy.     3. **Deterministic explicit PII checks (whole-value only)**: for the raw key, or decoded Base64URL bytes only when they are valid UTF-8, reject an entire value that matches the complete email pattern `^[A-Za-z0-9.!#$%&'*+/=?^_{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$`; reject an entire phone value only when removing spaces, `.`, `-`, `(`, `)` leaves an optional leading `+` followed by 7..15 digits; or reject an entire value that is exactly equal, case-insensitively, to a canonical `tenant_or_scope`, authenticated principal/user ID, or normalized caller identifier of at least 4 characters from the authenticated request context. Substring matches, fuzzy names, arbitrary binary scans, and external directory guesses MUST NOT cause rejection. No ungrounded dictionary guessing is required.
## 4. Canonical Declaration Digest, Persistent Receipt Schema & Replay/Conflict Disposition
- **Canonical Declaration Input Boundary & Digest** — `canonical_declaration` MUST be an operation-schema-versioned, allowlisted JSON object containing every field that can change the business effect: `protocol_domain`, `authority`, `tenant_or_scope`, `operation_kind`, target/resource identity, semantic arguments and payload, mutation values, preconditions/expected versions or CAS predicates, and effect-changing options/policy flags. The operation schema MUST define required fields, optional defaults, and whether omission differs from explicit `null`; arrays retain their declared order. The six canonical fields of `HIdempotencyIdentity` are separately bound by `idempotency_tuple_hash` and MUST NOT replace any independently effect-determining declaration field. — The input boundary is the authenticated and schema-validated semantic request immediately before durable H-ledger reservation. `canonical_declaration` MUST EXCLUDE volatile transport/retry metadata (`attempt_id`, transport timestamps, `request_id`/`trace_id`, connection/session IDs, retry counters, `Retry-After`, credentials, signatures, and volatile telemetry) so retries of one logical operation produce an identical digest. — RFC 8785 JCS MUST operate on valid UTF-8/I-JSON input; duplicate object member names, invalid Unicode, non-finite numbers, values outside the supported interoperable JSON number domain, and unknown/unallowlisted fields MUST be rejected. Object keys follow JCS ordering; strings are hashed as their exact validated Unicode values; no effect-determining field may be silently dropped or normalized. — `canonical_declaration_digest = "sha256:" + hex_lower(SHA-256(RFC8785_JCS(canonical_declaration)))` — **Zero Plaintext Storage**: The idempotency receipt ledger MUST persist only `canonical_declaration_digest` and receipt metadata; storing raw declaration plaintext in the idempotency ledger is strictly forbidden.; **Persistent Receipt Schema & Owner Field Authority** — `receipt_state ∈ { PENDING_RECONCILIATION, SUCCEEDED, FAILED_TERMINAL, FORGET_TOMBSTONED }` — `reconciliation_status ∈ { NONE, IN_PROGRESS, RESOLVED, DEGRADED_UNRESOLVED }` — Required persisted receipt fields:
| Field | Mutability | Owner Authority | Normative Definition |
| :--- | :--- | :--- | :--- |
| `idempotency_tuple_hash` | Immutable | Owner H | `sha256:<64-lower-hex>` of versioned six-field `HIdempotencyIdentity` tuple encoding. |
| `key_profile` | Immutable | Owner H | Frozen enum (`uuidv4_122b` or `opaque_csprng_128b_base64url`). |
| `canonical_declaration_digest` | Immutable | Owner H | `sha256:<64-lower-hex>` over `RFC8785_JCS(canonical_declaration)`. |
| `receipt_state` | Monotonic | Owner H (adjudicated by G/D) | Lifecycle state; terminal states MUST NOT rewrite between `SUCCEEDED` and `FAILED_TERMINAL`. Only `I-20` Forget may transition any state to `FORGET_TOMBSTONED`. |
| `reconciliation_status` | Mutable while Pending | Owner H | `NONE`, `IN_PROGRESS`, `RESOLVED`, or `DEGRADED_UNRESOLVED`. |
| `pending_since` | Immutable | Owner H | RFC 3339 UTC timestamp when durable admission reservation was created. |
| `reconciliation_deadline_ms` | Immutable | Owner H | Bounded window in ms; default `30_000`, hard cap `<= 300_000`. |
| `finalized_at` | Set-once | Owner H | RFC 3339 UTC timestamp on terminal transition; `null` while `PENDING_RECONCILIATION`. |
| `expires_at` | Policy-bound | Owner H / Policy | Explicit RFC 3339 UTC timestamp for receipt payload TTL (distinct from tombstone horizon). |
| `storage_commit_ref` | Set-once | Owner G | Authoritative Storage commit reference when committed; `null` otherwise. |
| `forget_fence_epoch` | Monotonic | Owner D | Authoritative `ForgetFence` epoch/watermark when covered by Forget; `null` otherwise. |
- **Complete Replay & Conflict Disposition Matrix**:
| Existing `receipt_state` | Digest Match | Authoritative Disposition & Normative Behavior |
| :--- | :--- | :--- |
| Any (`PENDING_RECONCILIATION`, `SUCCEEDED`, `FAILED_TERMINAL`, `FORGET_TOMBSTONED`) | **Different** | MUST return `IDEMPOTENCY_CONFLICT` (`disposition: CONFLICT`) with **ONLY** the 5-field redacted payload `{ error_code: "IDEMPOTENCY_CONFLICT", conflict_reason: "DECLARATION_DIGEST_MISMATCH", key_profile, incoming_digest, receipt_state_class }`. MUST NOT leak stored plaintext, field-level diffs, or `stored_digest`; MUST NOT mutate the existing receipt or execute a second operation. |
| `SUCCEEDED` | **Same** | MUST return `disposition: DUPLICATE` with the deterministic terminal receipt (subject to current Owner I authorization and Owner D `ForgetFence` re-check) and zero additional side effects. |
| `FAILED_TERMINAL` | **Same** | MUST return `disposition: DUPLICATE` with the sealed terminal failure receipt and zero additional side effects; a new semantic attempt requires a new key. |
| `FORGET_TOMBSTONED` | **Same** | MUST return `disposition: DUPLICATE` with `redacted_by_forget: true`, minimal stub only, and zero resurrected payload (`I-20`). |
| `PENDING_RECONCILIATION` | **Same** | MUST NOT execute a second side effect; run bounded reconciliation (§5) and return either the newly converged terminal `DUPLICATE` / failure receipt or `PENDING_RECONCILIATION` + `Retry-After` (with `reconciliation_status`). |
## 5. Bounded Pending Reconciliation & Backoff
When a duplicate same-tuple, same-digest request hits `PENDING_RECONCILIATION` (or background reconciliation runs):
- **Bounded Window**: `reconciliation_deadline_ms` is required, defaults to `30_000 ms`, and MUST NOT exceed `300_000 ms`. Unbounded `PENDING` is prohibited.; **Authoritative Adjudication Branches (Owner G Storage Ledger + Owner D `ForgetFence`)**:
  1. **Covered by `ForgetFence` / Erasure (Highest Precedence under `I-20`)**: Transition to `FORGET_TOMBSTONED` (even if Storage previously committed), record `forget_fence_epoch` and `finalized_at`, set `reconciliation_status: RESOLVED`, purge receipt payload keeping minimal stub, and return `DUPLICATE` with `redacted_by_forget: true`.   2. **Committed in Storage Ledger (Not Covered by `ForgetFence`)**: Roll forward to `SUCCEEDED`, record `storage_commit_ref` and `finalized_at`, set `reconciliation_status: RESOLVED`, and return deterministic replay receipt (`DUPLICATE`).   3. **Within Deadline (`now < pending_since + reconciliation_deadline_ms`) + Confirmed Not Committed**: Remain in `PENDING_RECONCILIATION` with `reconciliation_status: IN_PROGRESS` and return `PENDING_RECONCILIATION` + `Retry-After`.   4. **Deadline Exceeded (`now >= pending_since + reconciliation_deadline_ms`) + Fenced Non-Commit Confirmed**: Seal as `FAILED_TERMINAL`, record `finalized_at`, set `reconciliation_status: RESOLVED`, and return terminal failure (old key permanently sealed; caller must mint a new key for a new attempt).
  5. **Storage Ledger or `ForgetFence` Unreachable (Before or After Deadline)**: `receipt_state` MUST remain `PENDING_RECONCILIATION` and record `reconciliation_status: DEGRADED_UNRESOLVED` (`I-13` / `I-16`); return `PENDING_RECONCILIATION` with `reconciliation_status: DEGRADED_UNRESOLVED` and `Retry-After`. **Optimistic rollback** and speculative re-execution are strictly forbidden.
- **Client Retry Backoff**: Clients polling `PENDING_RECONCILIATION` (including `reconciliation_status: DEGRADED_UNRESOLVED`) MUST apply truncated Full Jitter exponential backoff with wait duration strictly `>= Retry-After`, and MUST NOT mint a replacement key before convergence.
## 6. Receipt Retention TTL, Tombstone Horizon & Forget Interaction
- **Payload Retention Floor vs. Recommendation** — Synchronous / interactive mutating commands MUST enforce `receipt_retention_ttl_s >= 86_400 s` (24 hours minimum) and persist an explicit UTC `expires_at`. — Asynchronous multi-agent workflows SHOULD use `receipt_retention_ttl_s >= 604_800 s` (7 days recommended value per Issue `#3424` §4.4, not an unconditional protocol `MUST` floor unless elevated by an approved owning policy).; **Separation of Payload TTL vs. Anti-Replay Tombstone Horizon** — Receipt payload expiration (`expires_at`) governs only retention of the response payload and MUST NOT prematurely authorize key reuse. — A compact anti-replay tombstone MUST be retained for at least the maximum retry/recovery/replay horizon declared by the owning policy (`h-idempotency-namespace-and-replay-boundary-contract.md` §4). — Reusing a retired idempotency key after `expires_at` / retirement watermark MUST fail closed with `EXPIRED_KEY_REUSE`, requiring a currentness read check before minting a new key.; **Forget Dominance (`I-20`)**: When Owner D forgets an underlying memory entity across `ForgetFence`, the receipt response body, entity summary, and reversible metadata MUST be purged while retaining the irreversible minimal anti-replay stub through `expires_at` / tombstone horizon; subsequent same-digest replays MUST return `DUPLICATE` with `redacted_by_forget: true` and zero payload resurrection.
## 7. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-BMCP-IDEM-01` | Repeatable vectors verify UUID/Base64URL syntax, length, version/variant, Nil/Max, all-zero/same-byte values, byte periods `p=1..4` with `n>=4p`, exact RFC 3339 UTC timestamp rejection, base-36 monotonic runs `>=12` characters, full-value email/phone patterns, and exact whole-value identity matches. Substring-only identity matches MUST NOT reject. Every rejected vector returns `INVALID_IDEMPOTENCY_KEY` before reservation with zero ledger/state writes; the gate does not claim to prove client CSPRNG use or entropy from an output key. |
| `GATE-BMCP-IDEM-02` | Equivalent JSON declarations with reordered keys (excluding volatile transport fields) produce identical `canonical_declaration_digest` (`sha256:<64-hex>`); receipt store contains zero plaintext declaration bodies; distinct six-field `HIdempotencyIdentity` tuples with the same raw key produce isolated `idempotency_tuple_hash` values. |
| `GATE-BMCP-IDEM-03` | Same six-field `HIdempotencyIdentity` tuple + different digest across all existing states (`PENDING_RECONCILIATION`, `SUCCEEDED`, `FAILED_TERMINAL`, `FORGET_TOMBSTONED`) returns `IDEMPOTENCY_CONFLICT` with exact 5-field redacted schema (`DECLARATION_DIGEST_MISMATCH`), zero side effects, and zero leakage of `stored_digest`, diff, or plaintext. |
| `GATE-BMCP-IDEM-04` | Under `N` concurrent/sequential replays of the same six-field `HIdempotencyIdentity` tuple and digest, business side effects equal strictly `1`: in-flight hits return `PENDING_RECONCILIATION` + `Retry-After` (unexpired non-commit stays Pending; unreachable Storage/`ForgetFence` stays `PENDING_RECONCILIATION` with `reconciliation_status: DEGRADED_UNRESOLVED` and zero optimistic rollback; `reconciliation_deadline_ms` defaults to `30_000 ms` and caps at `<= 300_000 ms`; client retries obey Full Jitter `>= Retry-After`), and all post-terminal replays return `DUPLICATE`. |
| `GATE-BMCP-IDEM-05` | Synchronous receipts enforce `receipt_retention_ttl_s >= 86_400 s` with explicit UTC `expires_at`; asynchronous 7-day (`604_800 s`) retention is validated as a `SHOULD` recommendation (not a hard protocol failure unless mandated by owning policy); payload TTL expiration remains decoupled from anti-replay tombstone retention, and post-expiry reuse fails closed with `EXPIRED_KEY_REUSE`. |
| `GATE-BMCP-IDEM-06` | Post-Forget delivery transitions/returns `FORGET_TOMBSTONED` / `DUPLICATE` with `redacted_by_forget: true`, 100% receipt payload purge, and zero payload resurrection (`I-20`); Canonical, EN, and zh-CN mirrors align 1:1 in the same change set (`I-23`/`I-24`). |
