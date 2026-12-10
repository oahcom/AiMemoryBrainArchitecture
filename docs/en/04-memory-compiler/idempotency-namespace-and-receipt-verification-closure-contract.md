---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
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
      last_verification_note: "Draft proposed contract pending Owner E ratification and B/H/I co-sign; implementation conformance is a separate evidence gate."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: "Idempotency Namespace and Receipt Verification Closure Contract"
    canonical_scope_id: "memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract"
    canonical_scope_keywords:
      - "idempotency-namespace-and-receipt-verification-closure-contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md"
---
# Idempotency Namespace and Receipt Verification Closure Contract
- Source: [`04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md`](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md)
- Source revision: 36c3eacabab4fff86b0eb7000ca384e91d0f79b5

- Contract ID: `H-IDEMPOTENCY-SSOT-001` (v1.0.0) | **Draft Proposed Contract / Pending Ratification** (Informative closure companion for Issue `#3119`). Does not supersede `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` pending formal Owner E approval with Owner B/H/I co-sign, consolidation, and ratification. Digest profile `aimba:idempotency-request-digest:v1` canonical JCS details and H/E retention reconciliation are tracked in Issue `#3119` sibling Split 3/3 (parallel PR `#3351`, `H-IDEMPOTENCY-DIGEST-RETENTION-001`).
- Ownership: H owns protocol idempotency identity/replay disposition; E owns compiler/accepted-receipt evidence; B owns typed scope semantics; I owns identity, authorization, retention, and global Forget; Storage owns durable atomicity.

## 1. Authority, Precedence & Layer-09 `crypto_profile_id` Consumer Boundary
`04-memory-compiler/accepted-receipt-and-idempotency-contract.md` remains the sole effective normative Layer-04 SSOT while this **Draft Proposed Contract / Pending Ratification** has `decision_status: Draft`, `approver: null`, and `normative_status: Informative`. All `MUST`/`MUST NOT` statements below are proposed closure provisions pending Owner E ratification and Owner B/H/I co-sign; Layer-08 (`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`, synced separately outside PR `#3350`) remains Informative only and MUST identify this text as a Draft proposal.
**Layer-09 consumer boundary:** Layer-04 acts strictly as a consumer of a `crypto_profile_id` resolver interface returning key ID/version, algorithm ID/version, `kid`-to-profile binding, and key lifecycle state (`ACTIVE` / `RETIRING` / `REVOKED`). Undefined, unregistered, unresolvable, or unavailable `crypto_profile_id` MUST reject Fail-Closed with `CRYPTO_PROFILE_UNAVAILABLE`; missing/mismatched `kid`, unknown lifecycle, or revoked/unavailable key MUST reject Fail-Closed with `SIGNATURE_INVALID`. Stage 1 MUST NOT open the Ledger for mutation. Layer-04 does not copy, own, or select Layer-09 algorithms, trust roots, rotation, or `RETIRING` windows; formal upstream registration depends on [Issue #2915](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2915), and until closed the consumer MUST NOT fall back to a local profile definition.

## 2. Unique Six-Field Identity
The complete lookup identity is `HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)`. No raw key, payload hash, session ID, attempt ID, or display string is a complete identity.
| Tuple field | Layer-04 source mapping | Binding rule |
|---|---|---|
| `protocol_domain` | Authenticated BMCP protocol discriminator | Fixed registered domain value; never caller free text. |
| `authority_ref` | `authenticated_issuer` + `Principal` + `ProducerIdentity` + typed `tool_ref` + `security_domain` | Exactly `canonical_tuple(authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)` in versioned length-delimited encoding. |
| `tenant_or_scope_ref` | Authenticated tenant binding + validated `ScopeContext` | Derived solely from trusted authorization context; never extracted text. |
| `operation_kind` | `operation_family` | Stable operation-family enum separating distinct operations. |
| `key_profile` | Approved key-profile ID/version | Binds accepted byte encoding, CSPRNG entropy profile, and lifecycle policy. |
| `idempotency_key` | Exact `caller_key` bytes | Preserve exact bytes; no trimming, case-folding, truncation, or re-encoding. |
The H-to-E handoff MUST preserve the Event Store's declared two-part uniqueness key `(producer_actor_ref, idempotency_key)`; it MUST NOT flatten that pair into an unbounded textual key. Under the Candidate encoding stated in `04-memory-compiler/phase-1-event-store-contract.md`, `producer_actor_ref` is the fixed 32-byte SHA-256 value derived from the canonical JCS/UTF-8-NFC actor tuple, while `idempotency_key` remains the exact caller-key bytes validated under §3. The Event Store identity is the ordered pair `(producer_actor_ref[32 bytes], idempotency_key)`: the components remain separately typed and bounded, with no whole-tuple Base64url expansion, concatenation, truncation, or re-encoding.
**Typed `tool_ref` (HIR-01/HIR-03):** `tool_ref` is an authenticated, registry-issued `ToolRef` carried inside `authority_ref` (not a 7th outer field). Its canonical form MUST already be NFC UTF-8, 1–256 bytes, case-sensitive, non-empty, free of control characters and leading/trailing whitespace, and valid under the versioned `ToolRef` grammar. Exact canonical bytes MUST resolve to an active registered tool bound to issuer and `Principal`. Empty, malformed, non-NFC, unknown, or unauthenticated `tool_ref` MUST be rejected; silent normalization, aliasing, or display-name substitution is forbidden. The signed canonical envelope MUST cover `tool_ref`, and Stage 3 MUST verify registry/Principal binding before ledger access.

**Event Store projection (Phase-1 six-input compatibility):** The H-to-E boundary MUST project all non-actor H namespace dimensions (`protocol_domain`, authenticated `tool_ref`, `operation_family`, and `key_profile`) into the existing Phase-1 `operation_family` component; it MUST NOT omit any of those four dimensions or add a seventh input. Define the Event Store value as `event_store_operation_family = "h2e-op:v2:" + BASE64URL_NOPAD(UTF8(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8(canonical_operation_family)) + ":" + BASE64URL_NOPAD(UTF8(canonical_key_profile))`. `BASE64URL_NOPAD` is RFC 4648 URL-safe Base64 with `=` padding omitted; it is injective over the exact input bytes, and `:` cannot appear inside Base64url output, making the four-part composite unambiguous. `canonical_protocol_domain` is the fixed registered BMCP protocol discriminator; `canonical_tool_ref` is the exact canonical NFC UTF-8 `ToolRef` bytes authenticated and registry-bound above; `canonical_operation_family` is the exact stable registered operation-family identifier; and `canonical_key_profile` is the approved key-profile ID/version. All four MUST be non-empty. The ingress gateway MUST use this derived value in the existing sixth position of the unchanged Phase-1 six-element JCS input: `[issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family]`, and the same derived value MUST be covered by the Event Store submission attestation. Raw `operation_family` without this full four-dimension projection MUST NOT be used for this H-to-E profile. This preserves the Phase-1 six-element format and `(producer_actor_ref, idempotency_key)` storage key while ensuring any difference in `protocol_domain`, `tool_ref`, `operation_family`, or `key_profile` produces a distinct hash preimage (and therefore a cryptographically distinct 32-byte SHA-256 actor key, subject to SHA-256 collision resistance). Retries for the same protocol domain, tool, operation, and key profile MUST reuse the identical derived value. **Pre-`h2e-op:v2` historical namespace transition:** Existing pre-`h2e-op:v2` persisted Event Store idempotency records (keyed under raw `operation_family`) MUST remain strictly read-only for audit, reconciliation, expiry, and Forget tombstone enforcement; new H-to-E ingress MUST NOT silently fall back to, cross-lookup, merge, or re-key pre-`h2e-op:v2` records into `h2e-op:v2:` namespaces, and callers cutting over to `h2e-op:v2:` MUST issue fresh idempotency keys rather than reusing pre-transition keys across the namespace version boundary.

**Payload-Digest Covered-Field Inventory (`aimba:idempotency-request-digest:v1`):** The immutable semantic request digest bound at Stage 4 MUST cover the following canonicalized (RFC 8785 JCS / UTF-8-NFC) semantic fields: (1) `digest_profile_id` (`aimba:idempotency-request-digest:v1`), (2) `protocol_domain`, (3) `operation_kind` (`operation_family`), (4) authenticated canonical `tool_ref`, (5) `tenant_or_scope_ref` (validated, deduplicated, deterministically ordered canonical `ScopeContext` and tenant binding), and (6) `canonical_operation_payload` (all semantic effect fields: target resource/memory identifiers, mutation/operation arguments, and declarative policy/retention parameters). Volatile and transport-only metadata MUST be excluded from the digest: network/transport headers, hop-by-hop routing metadata, `trace_id`/`span_id`/`correlation_id`, retry attempt counters (`attempt_id`/`retry_count`), transient client clocks/heartbeats outside attested retention bounds, envelope signature bytes and `kid` (verified in Stage 1), and non-semantic caller display labels. **Fail-Closed digest error mapping:** Same 6-field `HIdempotencyIdentity` with a differing semantic payload digest MUST fail closed with `IDEMPOTENCY_CONFLICT` (zero ledger mutation, original record unchanged; N-04); missing, unregistered, or unsupported digest profile MUST fail closed pre-ledger with `DIGEST_PROFILE_UNSUPPORTED` (zero ledger access; N-07); cross-version digest comparison or unavailable recorded digest profile version MUST fail closed read-only with `DIGEST_PROFILE_MISMATCH` without equating or reinterpreting digests (zero ledger mutation; N-08).

## 3. Key Encoding, Entropy Profile & Legacy 16–21 Byte Migration Boundary
1. Caller keys MUST be 22–128 bytes inclusive (mathematical minimum $\lceil 128 / \log_2(65) \rceil = 22$ bytes over `[A-Za-z0-9._-]` for >=128 bits of entropy; <=21 bytes MUST be rejected).
2. Every byte MUST be ASCII `[A-Za-z0-9._-]`; whitespace, Unicode, control chars, or alternate encodings are forbidden.
3. Generation MUST use a CSPRNG providing >=128 bits of entropy under a trusted registered `key_profile`; length alone is not proof of entropy. Invalid keys MUST reject as `IDEMPOTENCY_KEY_INVALID` without silent truncation, padding, normalization, or trimming.
4. **Legacy 16–21 byte boundary:** Any new ingress request carrying a 16–21 byte key MUST reject Fail-Closed at Stage 2 (`IDEMPOTENCY_KEY_INVALID`, zero ledger writes); implementations MUST NOT silently admit, bypass, pad, or re-encode it. Legacy callers MUST migrate to 22–128 byte CSPRNG keys. Any pre-existing persisted receipts with 16–21 byte keys MUST remain strictly read-only and isolated from live Stage 2 admission (readable only for audit, reconciliation, expiry, or Forget tombstone enforcement; never mutated, extended, or re-admitted).

## 4. Mandatory Four-Stage Serial Validation Order
Stages 1–4 MUST execute serially in exact order; Stages 1–3 MUST complete with **zero ledger state writes** before any ledger read or mutation.
- **Stage 1 (Auth & Signature):** Resolve Layer-09 `#2915` `crypto_profile_id` (`CRYPTO_PROFILE_UNAVAILABLE` if unknown/unavailable). Verify signature over versioned length-delimited canonical envelope; `kid` MUST be present and bound to the profile key set. Enforce lifecycle (`ACTIVE` valid; `RETIRING` only within #2915 window; `REVOKED`/unknown/stale/invalid -> `SIGNATURE_INVALID`).
- **Stage 2 (Key & Entropy Pre-Check):** Validate §3 exact caller-key bytes and trusted `key_profile`; failure returns `IDEMPOTENCY_KEY_INVALID` with zero ledger access.
- **Stage 3 (Tenant & `ScopeContext` Binding):** Bind all 8 Layer-04 inputs into the 6-field tuple with validated, deduplicated, deterministically ordered canonical scopes. Missing/untrusted scope or authority/`tool_ref` mismatch MUST fail closed (`SCOPE_INVALID` or `SCOPE_DENIED`) with zero ledger access.
- **Stage 4 (Authoritative Ledger Linearization):** After Stage 3 binding, re-check current Scope Authorization before consulting replay or ledger state; denied or indeterminate authorization MUST fail closed (`SCOPE_DENIED`) without returning any receipt. Both the authorization decision (`PermissionEpoch` or equivalent revocation version) and the authoritative Forget Fence (`ForgetFence` / Layer-D tombstone state) MUST be bound to their observed versions and remain valid at the receipt-disclosure linearization point; if authorization is revoked, superseded, or indeterminate before disclosure, Stage 4 MUST fail closed (`SCOPE_DENIED`), and if a Forget Fence advance or tombstone matches (or Forget-state freshness is indeterminate) before disclosure, Stage 4 MUST fail closed non-disclosing (`FORGOTTEN_TOMBSTONE`) and MUST NOT disclose historical receipt metadata from a stale snapshot. Then consult the authoritative ledger by the exact 6-field tuple and apply the following strict decision precedence. The initial reservation/receipt remains one atomic linearization point with immutable payload digest:
| Decision order / ledger observation | Result | Mutation / required behavior |
|---|---|---|
| 1. Scope Authorization is denied, revoked, or indeterminate | `SCOPE_DENIED` | Fail closed before any receipt disclosure or replay result; no ledger state write. |
| 2. An authoritative Forget tombstone matches the identity | `FORGOTTEN_TOMBSTONE` | Highest-priority ledger outcome after authorization; overrides every historical receipt, retention outcome, and digest comparison; read-only and non-disclosing. |
| 3. A durable pruned-key tombstone matches the identity/key | `IDEMPOTENCY_WINDOW_EXPIRED` (pruned-key conflict) | Reject before considering a fresh timestamp, new `event_id`, or digest; permanently prohibit key reuse; read-only, never re-append. |
| 4. An active key exists and either its original `commit_watermark` is below `commit_watermark_floor` or its attested `origin_timestamp_utc` is below `origin_timestamp_utc_floor` | `IDEMPOTENCY_WINDOW_EXPIRED` | Evaluate both retention lower-bound coordinates before digest comparison; read-only, never re-append. |
| 5. An active key passes both retention lower bounds | Same digest: return original receipt + policy-safe status; different digest: `IDEMPOTENCY_CONFLICT` | Read-only; no duplicate effect; original record unchanged. |
| 6. No active, forgotten, or pruned-key record exists, and the attested timestamp plus next allocated `commit_watermark` satisfy their respective floors | Atomically reserve tuple + digest and issue first receipt | One atomic insert/commit; no append if either floor check fails (`IDEMPOTENCY_WINDOW_EXPIRED`). |

## 5. Deterministic Error Mapping & Negative Fail-Closed Vectors (N-01..N-08)
Every vector asserts the exact error code and unchanged ledger write count (0); Stages 1–3 MUST additionally assert the ledger was never opened for mutation.
| ID | Error / Trigger | Expected Result & Zero-Write Assertion |
|---|---|---|
| N-01 | `CRYPTO_PROFILE_UNAVAILABLE` — unknown/unregistered/unavailable Layer-09 profile resolver | Stage 1 rejects; ledger write count = 0. |
| N-02 | `SIGNATURE_INVALID` — bad signature, absent/mismatched `kid`, or `REVOKED`/stale key | Stage 1 rejects; ledger write count = 0. |
| N-03 | `IDEMPOTENCY_KEY_INVALID` — key <22B (e.g. 21B), >128B, invalid alphabet, or untrusted profile | Stage 2 rejects; ledger write count = 0. |
| N-04 | `IDEMPOTENCY_CONFLICT` — existing 6-field tuple with different semantic payload digest | Stage 4 read-only conflict; original unchanged; writes = 0. |
| N-05 | `IDEMPOTENCY_WINDOW_EXPIRED` — replay past published retention lower bound | Stage 4 read-only rejection; no re-append; writes = 0. |
| N-06 | `FORGOTTEN_TOMBSTONE` — replay matching forgotten identity/tombstone | Stage 4 read-only non-disclosing rejection; no resurrection; writes = 0. |
| N-07 | Missing, unregistered, or unsupported request-digest profile (`aimba:idempotency-request-digest:v1`) | Pre-ledger Fail-Closed rejection; ledger never opened; writes = 0. |
| N-08 | Cross-version request-digest comparison or unavailable recorded digest profile version | Read-only Fail-Closed reject/quarantine; never equate/reinterpret; writes = 0. |
Unlisted scope/auth failures MUST remain fail-closed under Layer-B/I error codes. **Positive & race checks:** same `Principal` + same key + different `tool_ref` are independent namespaces; concurrent same-tuple/same-digest contenders yield one winner and one stable receipt; concurrent same-tuple/different-digest yields one winner + `IDEMPOTENCY_CONFLICT`; replay after permission revocation or Forget Fence advance is non-disclosing.

## 6. Informative Layer-08 Boundary, 7-Question Gate & Non-Goals
`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` remains strictly Informative and MUST NOT define a second namespace, digest profile, cryptographic authority, retention duration, or receipt schema. Acceptance requires answering the 7-question gate: (1) complete 6-field/8-input bijection; (2) pre-ledger authentication/validation; (3) strict 4-stage serial ordering with zero pre-stage-4 writes; (4) N-01..N-08 zero-write fail-closed closure; (5) semantic digest coverage excluding transport noise; (6) replay/retention/Forget lifecycle consistency; (7) net complexity reduction replacing scattered key/crypto/replay checks.
**Non-Goals:** Selecting cryptographic algorithms or trust roots; key rotation; defining physical storage layouts, durability engines, or replication mechanics; editing Layer-09 security governance; modifying implementation code; promoting Layer-08 to normative authority; or altering the compiler state machine.
