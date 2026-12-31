---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "034ae55c037efeab18d3660f130bd93ecbafd3249ba6c633287224a71af024f6"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-110/restore-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Language mirror synchronized with canonical root blob addaf4a355565e6b719131cd615ad6bd4bb51922 aligning Layer-04 B/E/H/I idempotency contract with Normative Layer-08 §3.5 6-field HIdempotencyIdentity (Owner ruling #3324), Layer-09 GRACE verification matrix, HMAC-SHA256 post-Forget tombstone lookup token, and N-01..N-10 fail-closed vectors on release/2026-12-13. Owner ratification and runtime conformance remain NOT RUN."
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
    canonical_scope: "Accepted Receipt, Compiler Completion and Idempotency Contract"
    canonical_scope_id: "memory-compiler/accepted-receipt-idempotency"
    canonical_scope_keywords:
      - "accepted-receipt-idempotency"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/accepted-receipt-and-idempotency-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/accepted-receipt-and-idempotency-contract.md"
---
# Accepted Receipt, Compiler Completion and Idempotency Contract

- Document ID: E-RECEIPT-001
- Version: 1.0
- Canonical source: [Accepted Receipt, Compiler Completion and Idempotency Contract](../../../04-memory-compiler/accepted-receipt-and-idempotency-contract.md)
Historical source observation revision (HISTORICAL_ONLY): `9cef7e293b90c2988ae85461ed4df040abb5b8f8` (live PR base revision is resolved dynamically from GitHub PR #2885 metadata on `release/2026-12-07`; canonical source blob `f6578f7fc72c32e81ef79e151bc66f2eab3edc96` unchanged)
- PR base source Blob: `f6578f7fc72c32e81ef79e151bc66f2eab3edc96`

These pins identify the canonical root source as it exists at the current
PR base; they do not identify the historical commit where its content
originated.
- Chinese counterpart: [Accepted Receipt、Compiler 完成与幂等契约](../../zh-CN/04-memory-compiler/accepted-receipt-and-idempotency-contract.md)
- Status: CANDIDATE E contract; durable Storage realization, D producer APIs, H envelope and I policy approval remain OPEN
**Owner:** Session E — Memory Compiler.
**Integration:** INT-P1-03, INT-P1-04, INT-P1-06, INT-X-01, INT-X-06.
**Authority:** E owns durable ingress receipt and compiler execution evidence. D owns Producer Admission ledger, canonical commit and CanonicalCommitCursor. F owns IndexWatermark. H owns wire/transport binding. I owns identity, authorization, PermissionEpoch, retention and global Forget policy.

## 1. Evidence is deliberately split

These evidence objects prove different facts and MUST NOT be collapsed into one Accepted/Success boolean.

| Evidence | Issuer / owner | What it proves | What it does not prove |
|---|---|---|---|
| AcceptedReceipt | E | Immutable source Event, payload ref/digest, idempotency record and compile intent are durably recoverable | D admission, compiler completion, canonical commit, dependency registration, publication or indexing |
| ProducerRegistrationReceipt | D | Stable ProducerWorkItem is durably admitted into D's producer ledger/barrier inventory | Work ran, output exists, dependency edges registered, or publication succeeded |
| CompilerCompletionReceipt | E | A named compile run reached a durable terminal compiler outcome with stage/provenance refs | Canonical Memory committed or derived output visible |
| CanonicalCommitReceipt | D | D accepted canonical transaction and committed canonical effects; includes D CanonicalCommitCursor and exact aggregate revision refs | Derived projection/index applied, Context updated or physical erasure |
| DerivedRegistrationReceipt | D (or D-designated authoritative ledger) | Specific derived artifact/source dependency registrations are durably present in D dependency inventory | Artifact is visible or final publication allowed |
| PublicationReceipt | Owner D (sole schema owner and issuer per `CM19-03`; `#4459`) | Exact artifact/version passed final gate and atomic visibility transition committed | F IndexWatermark advanced or G ContextVersion changed |
| IndexAppliedAcknowledgement | F | Named index/channel partition durably accounted for a canonical prefix and returns its typed IndexWatermark | Forget completion or physical deletion |

A transport ACK, HTTP 2xx, queue enqueue, AcceptedReceipt, CompilerCompletionReceipt, D RegistrationReceipt or local database commit is not a substitute for another row.

## 2. Accepted semantics and ingress linearization

`Received` means bytes reached a process and may be volatile. `Accepted` occurs only after immutable EventRef, verified immutable payload reference/digest, idempotency record, AcceptedReceipt and durable CompileIntent/outbox are committed atomically or through a proven recoverable WAL.

Preferred transaction:
1. Authenticate transport context and resolve trusted ProducerIdentity through H/I; validate payload claims against it.
2. Authorize ingress under current I policy and PermissionEpoch; resolve B-typed ScopeRefs and security domain.
3. Persist immutable payload bytes/reference and verify digest before metadata commit.
4. In one transaction, persist Event, payload reference/digest, idempotency uniqueness row, AcceptedReceipt and CompileIntent/outbox.
5. Commit. This commit is the Accepted linearization point. Only then return receipt.
6. Dispatch at least once; queue delivery is not a second acceptance.

If payload storage and metadata DB are separate, the immutable payload is durably staged and verified first; metadata transaction references it. A crash can leave an orphan staged blob but cannot expose an Accepted event pointing to missing/mutable bytes. WAL alternative must have a durable commit marker binding all acceptance records. Exact Storage product/replication/fsync requirements remain OPEN.

## 3. Idempotency and authenticated namespace (Layer-04 Normative Convergence — Owner ruling #3324)

> **Governance & Issue Scope Reconciliation (`#3119` / Owner Ruling `#3324` / `#2877`):** Owner ruling `#3324` supersedes the pre-ruling `#3119` draft assumption by establishing Layer-08 §3.5 (`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`) as the sole normative authority for the 6-field `HIdempotencyIdentity` wire tuple, while this Layer-04 document remains the sole normative SSOT for compiler-side accepted-receipt issuance, 4-stage serial pre-ledger validation order, replay orchestration, and Layer-09/E-layer retention reconciliation. The EN and ZH mirrors (`docs/en/` and `docs/zh-CN/`) of this Layer-04 document are synchronized in lockstep solely to satisfy the repository's mandatory bilingual CI gates (`Bilingual docs coverage` / `check_bilingual_docs.py`) without modifying Layer-08 or expanding `#3119` into `#2877`'s separate historical backfill.

`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` (`Normative`, Owner ruling `#3324`, §3.1 & §3.5) is the sole authoritative owner of the 6-field `HIdempotencyIdentity`. Layer-04 does not define a competing tuple; this section normatively embeds the deterministic injective B/E/H/I cross-layer projection into Layer-08's 6-tuple, the candidate `h2e-op:v2:` Event Store projection (Draft / pending formal Owner E and B/H/I ratification), the 4-stage serial pre-ledger verification order, Layer-09 key-lifecycle consumption, semantic request digest coverage, retention-horizon reconciliation, and post-Forget tombstone semantics. Companion closure details live in the Informative Draft proposals `idempotency-namespace-and-receipt-verification-closure-contract.md` (`H-IDEMPOTENCY-SSOT-001`, Draft / Pending Ratification) and `idempotency-digest-and-retention-reconciliation-contract.md` (`H-IDEMPOTENCY-DIGEST-RETENTION-001`, Draft / Candidate).

### 3.1 Normative 6-Field `HIdempotencyIdentity` & B/E/H/I Namespace Projection

Per `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.5 (Owner ruling `#3324`), the sole normative lookup primary key is the 6-tuple `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`. The fixed BMCP `protocol_domain` discriminator and the `key_profile` validation profile are NOT additional tuple dimensions and MUST NOT reintroduce a competing tuple.

| Tuple field | Deterministic Layer-08 §3.5 / B/E/H/I source mapping | Normative isolation & binding rule |
|---|---|---|
| `tenant_id` | B / I — Authoritative tenant registry resolution of authenticated `tenant_ref` | Canonical immutable tenant ID; unresolved aliases fail closed (`SCOPE_INVALID`). |
| `owner_id` | I / H — Injective owner registry mapping of `(tenant_id, authority_ref, principal_ref)` binding authenticated `issuer`, `Principal`, `ProducerIdentity`, and `security_domain` | Derived solely from authenticated security context in versioned length-delimited encoding; distinct principals or authorities MUST NOT collide; payload self-assertions are rejected. |
| `namespace` | B / H / I — Injective namespace registry mapping of `(authority_ref, tool_ref, scope_ref)` binding registry-bound NFC UTF-8 `ToolRef` (1–256 bytes) and validated, deduplicated, deterministically ordered canonical `ScopeContext` (`#3117`, serialized into `validated_scope_binding` via `scope-bind:v1:` below) | Different tools or unproven scope aliases MUST NOT collide; Scope never grants permission by itself. |
| `operation_type` | E / H — Registered stable `operation_family` / operation-kind identifier | Separates distinct semantic operations; unknown or unregistered values fail closed. |
| `idempotency_key` | Caller — Exact `caller_key` bytes validated under registered `key_profile` | `22..128` bytes `[A-Za-z0-9._-]` / unpadded Base64URL with `>=128`-bit CSPRNG entropy; preserved byte-for-byte across retries (trimming, case-folding, padding, truncation, or re-encoding forbidden). |
| `schema_major` | E / H — Positive integer major version of the request/receipt contract | Different major versions are distinct identities; implicit cross-major replay is forbidden. |

- **Event Store Projection (`h2e-op:v2:`, Candidate / Pending Ratification):** H-to-E handoff preserves the Phase-1 Event Store two-part key `(producer_actor_ref[32 bytes], idempotency_key)` using the **candidate `h2e-op:v2:` profile (Draft / pending formal Owner E and B/H/I ratification, not yet a frozen encoding)** defined normatively in `04-memory-compiler/event-store-contract.md` §1.1 (superseding the Informative Draft companions `idempotency-namespace-and-receipt-verification-closure-contract.md` §2 and `idempotency-digest-and-retention-reconciliation-contract.md` §3): first apply the deterministic injective Layer-08 (`#3324`) -> Layer-04 projection (`namespace` + `schema_major` -> registered `canonical_protocol_domain` and authenticated registry-bound `canonical_tool_ref`; `operation_type` -> registered `canonical_operation_family`; `tenant_id` + validated `ScopeContext` and `owner_id` bound in the authenticated actor tuple), then derive `event_store_operation_family = "h2e-op:v2:v" + DECIMAL(schema_major) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_operation_family))` (where `DECIMAL(schema_major)` is the canonical unpadded base-10 positive integer encoding of `schema_major` without leading zeros, e.g., `v1`, `v2`) as the sixth input to the candidate `CANDIDATE_ENCODING_V1` Phase-1 six-element JCS actor tuple (`04-memory-compiler/event-store-contract.md` §1.1, pending formal B/H/I ratification). `key_profile` is strictly a Stage 2 pre-ledger validation profile (per Layer-08 §3.5) and MUST NOT participate as an `HIdempotencyIdentity` tuple dimension or as an input to `event_store_operation_family` / Event Store `producer_actor_ref` projection. This provides a lossless, deterministic injective encoding of `schema_major` and **authoritatively supersedes** the older unversioned / `canonical_key_profile`-bearing draft formula in the Informative Draft companions (`idempotency-digest-and-retention-reconciliation-contract.md` §3 L84 and `idempotency-namespace-and-receipt-verification-closure-contract.md` §2 L68; companion sync tracked under `OPEN-REC-02`): `event_store_operation_family` deterministically and collision-free distinguishes `(schema_major, canonical_protocol_domain, canonical_tool_ref, canonical_operation_family)` (distinct `schema_major` values MUST NEVER collide), while collision-free distinction across distinct `(namespace, schema_major)` pairs—including namespaces differing only in `scope_ref`—is guaranteed at the complete projected six-element Phase-1 JCS actor tuple (hash input) where `validated_scope_binding` independently carries `scope_ref`.
  - **Canonical `validated_scope_binding` Serialization (`scope-bind:v1:`):** Consuming the structurally validated `ScopeContext` (`02-domain-model/scope-and-permission-model.md` §§3–4, 16–17), normalize `tenant_id` (`1..256` UTF-8 NFC bytes) and `canonical_scope_set` (`1..64` entries of closed 8-kind `scope_kind`, `1..256`B UTF-8 NFC `scope_id`, and mandatory `1..128`B UTF-8 NFC `environment_version` iff `scope_kind == "Environment"`, else omitted; missing `environment_version` -> `UNVERSIONED_ENVIRONMENT_SCOPE`; null/empty/control bytes/overflow/duplicate conflicting version -> `SCOPE_INVALID`), deduplicate exact tuples, sort ascending by raw UTF-8 bytes of `(UTF8_NFC(scope_kind), UTF8_NFC(scope_id), UTF8_NFC(environment_version_or_empty))`, encode each entry as `BASE64URL_NOPAD(UTF8_NFC(scope_kind)) + "." + BASE64URL_NOPAD(UTF8_NFC(scope_id))` (`+ "." + BASE64URL_NOPAD(UTF8_NFC(environment_version))` for `Environment`), and emit `validated_scope_binding = "scope-bind:v1:" + BASE64URL_NOPAD(UTF8_NFC(tenant_id)) + ":" + JOIN(",", sorted_unique_entries)` (`<= 16,384` ASCII bytes).
  - **Domain Separation, 6-Element Non-Empty Invariant, Migration Window & Golden Vector (`ES-POS-01`):** Compute `producer_actor_ref = SHA-256(UTF8("aimba:event-store-producer-actor-ref:v2") || 0x00 || jcs_rfc8785_utf8_nfc([issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family]))` (exactly 6 non-null, non-empty, control-free UTF-8 NFC strings; `1..256`B for elements 1–4, `1..16,384`B for element 5, `1..2,048`B for element 6; any violation fails closed pre-ledger). Because `producer_actor_ref` is a fixed 32-byte SHA-256 projection (collision-resistant rather than mathematically injective), digest-index hits on `producer_actor_ref` MUST retain and verify exact full 6-field `HIdempotencyIdentity` tuple equality; unmapped or mismatched `#3324` fields fail closed at Stage 3 (`SCOPE_INVALID`). Upon partition cutover `(cutover_watermark, cutover_timestamp_utc)`, all new admissions MUST use `h2e-op:v2:`; pre-`h2e-op:v2` records (and legacy `16..21`-byte receipts) remain read-only isolated through their natural retention drain window with zero cross-lookup, silent fallback, or in-place key rewriting, while `ForgetFence` tombstones remain enforced across both namespaces. Positive golden vector (`ES-POS-01`, full breakdown in `04-memory-compiler/event-store-contract.md` §1.1): for `tenant_id="tenant-acme"`, raw unsorted duplicate scopes `[("User","usr-42"), ("Environment","env-prod-tokyo","2026.12"), ("User","usr-42")]`, `schema_major=1`, `bmcp.memory`/`tool.event.ingest`/`event.ingest`, `validated_scope_binding = "scope-bind:v1:dGVuYW50LWFjbWU:RW52aXJvbm1lbnQ.ZW52LXByb2QtdG9reW8.MjAyNi4xMg,VXNlcg.dXNyLTQy"`, `event_store_operation_family = "h2e-op:v2:v1:Ym1jcC5tZW1vcnk:dG9vbC5ldmVudC5pbmdlc3Q:ZXZlbnQuaW5nZXN0"`, and domain-separated `producer_actor_ref = 651f6ced709d174ffed21c5aa105cbc41ea90b071d306cff9faeea8c9fd2da4e`.

### 3.2 Strict 4-Stage Serial Pre-Ledger Execution Order (Zero Unauthenticated Poisoning)

Ingress MUST execute Stages 1–4 serially in exact order. Failure at Stages 1–3 MUST fail closed with **zero ledger state writes** and MUST NOT open the idempotency ledger for mutation:

1. **Stage 1 — Auth & Layer-09 (`#2915` / `#3220` / `#3769`) Signature Verify:** Resolve Layer-09 `TrustedKey` (`(key_id, key_version)`, `public_key_material`, and `algorithm_allowlist` `{Ed25519, ECDSA-P256-SHA256}` per `09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md` §3.1/§3.3/§4) with mandatory `(key_id, key_version)` / `kid` binding and canonical byte serialization. Missing, unknown, mismatched, or untrusted `(key_id, key_version)` / `kid`, unresolvable `public_key_material`, malformed/unparseable signature encoding, `EXPIRED` / `NOT_YET_VALID` key (outside `[not_before, not_after]` + bounded `clock_skew_tolerance`), or unreachable/stale revocation metadata -> `UNKNOWN -> FAIL_CLOSED_DENY` (`DENY_VERIFIER_UNKNOWN`, aligned with §3.4 and Layer-09 L61 / §3.1 L69/L71 / §3.3 L91 / §4 L96); forbidden, unlisted, or mismatched algorithm outside `algorithm_allowlist` (`alg: none`, MD5, SHA-1, `RSA-PKCS1v15-SHA1`, `HS*`, etc.) -> `ERR_SEC20_02_ALGORITHM_FORBIDDEN` (`DENY_INVALID_ALGORITHM`, Layer-09 §3.1 L65/L70 / §4 L97); `GRACE` key presented for `LIVE_CREDENTIAL` online verification or new signing -> `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` (Layer-09 §3.1 L72 / §3.2 L86 / §4 L100; prior live-`GRACE` allowance SUPERSEDED by Issue #4243 SSOT-2); an unrevoked `GRACE` key MAY be used ONLY for offline read-only historical archive/recovery replay (`OFFLINE_HISTORICAL_REPLAY` / `GRACE_HISTORICAL_REPLAY`) satisfying all four V7 conditions: (i) inside the registered grace boundary (`iat <= originator_cutoff_utc` and `now_utc <= originator_cutoff_utc + grace_window_seconds`), (ii) authenticated integrity-bound historical operation timestamp signed inside the archived record or proof envelope payload (never caller-supplied), (iii) signed `not_before`/`not_after` covering that timestamp within `[not_before, grace_entered_at_utc)`, and (iv) an independent Witness pre-GRACE existence proof (`checkpoint_seq <= grace_entered_at_checkpoint_seq` and `sequence_number <= grace_entered_at_ledger_sequence` at/before `grace_entered_at_utc`), per Layer-09 §3.2 L87 and `09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md` §3 L78 / §4 L88; any missing/invalid/post-cutover Witness proof or missing authenticated timestamp/trusted clock fails closed (`DENY_AUDIT_CONTINUITY_VIOLATION` / `DENY_VERIFIER_UNKNOWN`); `RETIRED` key on `LIVE_CREDENTIAL` or new signing -> `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` (Layer-09 §3.1 L72 / §3.2 L86 / §4 L101); `REVOKED` key -> `ERR_SEC20_02_KEY_REVOKED` (`DENY_KEY_REVOKED`, Layer-09 §3.1 L73 / §3.2 L86 / §4 L98). `SIGNATURE_INVALID` is a **Layer-04 local normative verification error code** reserved strictly and exclusively for the single case where cryptographic signature verification using a Layer-09-resolved `(key_id, key_version)` + `public_key_material` + `algorithm_allowlist` key in an eligible live verification state (strictly `ACTIVE` for `LIVE_CREDENTIAL`, within `[not_before, not_after]`) returns a byte-level mismatch (tampered signature or payload); all other pre-verification failures MUST map strictly to the authoritative Layer-09 error codes above.
2. **Stage 2 — Key Encoding & Entropy Pre-Check:** Validate §3.3 exact `caller_key` length, alphabet, and trusted `key_profile`. Failure -> `IDEMPOTENCY_KEY_INVALID`.
3. **Stage 3 — Tenant, `ScopeContext` Namespace Binding & Scope Authorization (followed by Stage 3b Event Store Tuple Attestation):** Construct the complete Layer-08 §3.5 6-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` from authenticated context (`#3117`), serialize `validated_scope_binding` (`scope-bind:v1:`), verify registry-bound `tool_ref`/`schema_major`, and enforce Scope Authorization (`SCOPE_INVALID` / `SCOPE_DENIED` / `SCOPE_VIOLATION`). Strictly after Stage 1 (caller Auth & Layer-09 signature verify), Stage 2 (key pre-check), and Stage 3 (Scope authorization) succeed—and strictly prior to Stage 4 (`DEDUP_CHECKED` / Forget Tombstone lookup)—the Event Store executes **Stage 3b** (`origin_timestamp_utc` 10-field tuple attestation verification per `04-memory-compiler/event-store-contract.md` §2.1/§2.2, failing closed to `ATTESTATION_REJECTED`: `INVALID_REQUEST_SYNTAX` if missing, `SIGNATURE_INVALID` if cryptographic verification fails), preventing unauthenticated or unattested callers from probing Scope or Forget Tombstone existence.
4. **Stage 4 — Authoritative Idempotency Ledger Read/Write (`DEDUP_CHECKED`):** Re-verify current Scope Authorization (`PermissionEpoch`) and authoritative `ForgetFence` at the linearization point before consulting or mutating the ledger.

### 3.3 Key Encoding & Entropy Hard Thresholds

- **Length & Alphabet:** `22..128` bytes inclusive within the outer Layer-04 ASCII envelope `[A-Za-z0-9._-]` (mathematical minimum $\lceil 128 / \log_2(65) \rceil = 22$ bytes to carry $\ge 128$ bits of entropy), further restricted by the exact active `key_profile` grammar (e.g., Layer-08 §3.6 unpadded RFC 4648 Base64URL `[A-Za-z0-9_-]` excludes `.`, and each registered profile enforces its own closed regex). Whitespace, Unicode, control characters, and alternate encodings are forbidden.
- **Entropy Floor:** Caller keys MUST be generated by a CSPRNG providing $\ge 128$ bits of entropy under a registered `key_profile`; raw RFC 9562 UUIDv4 (122 random bits) and UUIDv7 (`<=74` random bits) MUST be rejected.
- **Legacy `16..21`-Byte Boundary:** New ingress requests carrying `16..21`-byte keys (or `<22` / `>128` bytes) MUST fail closed at Stage 2 with `IDEMPOTENCY_KEY_INVALID` and zero ledger writes (never silently truncated, padded, or normalized). Pre-existing persisted `16..21`-byte receipts remain read-only isolated for audit, expiry, and Forget tombstone enforcement.

### 3.4 Receipt Verification & Layer-09 Key-Rotation Consumption Matrix

Layer-04 consumes Layer-09 `TrustedKey` records (`(key_id, key_version)`, `public_key_material`, `algorithm_allowlist`) and lifecycle states (`09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md` §3.1–§3.3/§4, `#3769` / `#2915` / `#3220`) without defining or owning cryptographic algorithms or trust roots:

| `TrustedKey` / Verifier State | `LIVE_CREDENTIAL` Verification (Stage 1 Ingress) | `HISTORICAL_AUDIT` / Archive Replay Verification | Deterministic Error Code (Zero Ledger Writes) |
|---|---|---|---|
| `ACTIVE` (resolved `(key_id, key_version)`, valid `public_key_material`, algorithm in `algorithm_allowlist`, within `[not_before, not_after]`) | Permitted (signing & verification) | Permitted | None |
| `GRACE` (unrevoked verify-only overlap within Layer-09 `rotation_grace_window` and `[not_before, not_after]`; default duration `[TO_VALIDATE]`) | **REJECTED** (`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`; #4243 SSOT-2 / V6; prior live-`GRACE` allowance SUPERSEDED); **new signing strictly forbidden** (must use newest `ACTIVE` key) | Permitted verify-only **ONLY** for offline read-only historical archive/recovery replay (`OFFLINE_HISTORICAL_REPLAY` / `GRACE_HISTORICAL_REPLAY`) when ALL four V7 conditions hold: (1) verification is inside the registered grace boundary (`iat <= originator_cutoff_utc` and `now_utc <= originator_cutoff_utc + grace_window_seconds`); (2) the historical operation timestamp is authenticated, integrity-bound, and signed inside the archived record or proof envelope payload (never caller-supplied); (3) the credential's signed `not_before`/`not_after` covers that authenticated timestamp within `[not_before, grace_entered_at_utc)`; and (4) an independent Witness pre-GRACE existence proof verifies `checkpoint_seq <= grace_entered_at_checkpoint_seq`, `sequence_number <= grace_entered_at_ledger_sequence`, and `grace_entered_at_utc == checkpoint_payload.signed_at_utc <= not_after` at/before grace entry (preventing backdated forging by an unrevoked `GRACE` key). Any missing/invalid/post-cutover Witness proof, missing authenticated timestamp, or unavailable trusted clock fails closed; backdated/post-cutover records fail closed (`DENY_AUDIT_CONTINUITY_VIOLATION` / `DENY_VERIFIER_UNKNOWN`) | `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` on `LIVE_CREDENTIAL` or new signing (Layer-09 §3.1 L72 / §3.2 L86 / §4 L100); `DENY_AUDIT_CONTINUITY_VIOLATION` / `DENY_VERIFIER_UNKNOWN` for missing/invalid/post-cutover pre-GRACE Witness proof, out-of-bound replay, or missing authenticated timestamp; `DENY_VERIFIER_UNKNOWN` outside `[not_before, not_after]` (Layer-09 §3.1 L71 / §3.3 L91) |
| `RETIRED` (past grace boundary, anchored at `retired_at_checkpoint_seq`) | **REJECTED** (`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`) | Permitted verify-only strictly for pre-retirement records (`[not_before, retired_at)` and `sequence_number <= retired_at_ledger_sequence`) proven in pre-retirement Witness checkpoint | `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` (live ingress) / `DENY_AUDIT_CONTINUITY_VIOLATION` (post-cutover/backdated audit) |
| `REVOKED` (terminal irreversible; overrides `not_after` and `GRACE`) | **REJECTED** (`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`) | **REJECTED** (`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`) | `ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED` |
| `EXPIRED` / `NOT_YET_VALID` (outside `[not_before, not_after]` + bounded `clock_skew_tolerance`) | **REJECTED** (`DENY_VERIFIER_UNKNOWN`) | **REJECTED** (`DENY_VERIFIER_UNKNOWN`) | `DENY_VERIFIER_UNKNOWN` |
| Unresolvable / missing `public_key_material` or unavailable Layer-09 `TrustedKey` verifier record | **REJECTED** (`DENY_VERIFIER_UNKNOWN`) | **REJECTED** (`DENY_VERIFIER_UNKNOWN`) | `DENY_VERIFIER_UNKNOWN` (Layer-09 §3.1 L69 / §3.3 L90 / §4 L95) |
| Unreachable or stale revocation metadata (CRL / OCSP / witness revocation feed) | **REJECTED** (`DENY_VERIFIER_UNKNOWN`) | **REJECTED** (`DENY_VERIFIER_UNKNOWN`) | `DENY_VERIFIER_UNKNOWN` |
| Forbidden or mismatched algorithm (`alg: none`, SHA-1, `HS*`, unlisted/mismatched) | **REJECTED** (`ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM`) | **REJECTED** (`ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM`) | `ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM` |
| Missing, mismatched, or untrusted `kid` (key absent from trust anchor) | **REJECTED** (`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`) | **REJECTED** (`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`) | `DENY_VERIFIER_UNKNOWN` |
| Malformed or unparseable signature encoding | **REJECTED** (`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`) | **REJECTED** (`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`) | `DENY_VERIFIER_UNKNOWN` |
| Cryptographic signature verification byte-level mismatch (tampered signature or payload; strictly after Layer-09 `(key_id, key_version)`, `public_key_material`, `algorithm_allowlist`, and validity-window resolution succeed — strictly `ACTIVE` for `LIVE_CREDENTIAL`, or unrevoked `GRACE` satisfying all four V7 offline `OFFLINE_HISTORICAL_REPLAY`/`GRACE_HISTORICAL_REPLAY` conditions including the independent Witness pre-GRACE existence proof) | **REJECTED** (`SIGNATURE_INVALID`) | **REJECTED** (`SIGNATURE_INVALID`) | `SIGNATURE_INVALID` (Layer-04 local normative error code; all pre-verification failures map strictly to Layer-09 error codes above) |

### 3.5 Payload-Hash Covered Fields, Retention Horizon & Post-Forget Irreversible Tombstone Token

- **Canonical Request Digest (`aimba:idempotency-request-digest:v1`):** RFC 8785 JCS UTF-8 canonicalization over the exact closed 13-key allowlist defined in `idempotency-digest-and-retention-reconciliation-contract.md` §1, with lowercase hex `SHA-256(UTF8("aimba:idempotency-request-digest:v1") || 0x00 || canonical_bytes)`.
  - **Covered JCS top-level keys (strict 13-key allowlist — 11 required + 2 optional):** `$.profile_id` (`"aimba:idempotency-request-digest:v1"`), `$.profile_version` (`1`), `$.protocol_domain`, `$.operation_kind`, `$.authority_ref` (closed 5-key object: `authenticated_issuer`, `principal`, `producer_identity`, `tool_ref`, `security_domain`), `$.tenant_or_scope_ref` (closed 2-key object: `tenant_id`, `canonical_scope_set`), `$.target_resource_ref`, `$.operation_method`, `$.schema_api_version`, `$.content_type`, `$.semantic_request_body` (closed `CanonicalJcsValueV1` root object including semantic source/environment identity and source time), plus optional `$.semantic_preconditions` (`expected_revision`, `conditional_version`, `compare_and_set_value`) and optional closed 5-key `$.policy_options` (`dedup_mode`, `conflict_policy`, `retention_class`, `durability_mode`, `require_receipt`).
  - **Deterministic 1:1 Layer-08 §3.5 -> Digest JCS Projection:** The complete 6-field Layer-08 identity (`6-tuple`) serves exclusively as the authoritative ledger primary lookup key and exact-equality key; before JCS canonicalization, **only the 5 non-key semantic identity dimensions** (`tenant_id`, `owner_id`, `namespace`, `operation_type`, `schema_major`) MUST project injectively into the closed 13-key JCS allowlist (`tenant_id` + validated `ScopeContext` -> `$.tenant_or_scope_ref.{tenant_id, canonical_scope_set}`; authenticated `owner_id` components + registry-bound `tool_ref` from `namespace` -> `$.authority_ref.{authenticated_issuer, principal, producer_identity, tool_ref, security_domain}`; `namespace` + `schema_major` -> registered `$.protocol_domain` and canonical `$.schema_api_version`; `operation_type` -> registered `$.operation_kind`), whereas `idempotency_key` remains a standalone lookup key excluded from the request-digest JCS hash (and MUST NOT appear as a top-level JCS key). Raw Layer-08 tuple key names (`owner_id`, `namespace`, `operation_type`, `schema_major`, `idempotency_key`) MUST NOT be hashed directly as top-level JCS keys, ensuring a single logical request yields one identical digest across Layer-04 and companion validators; unknown or unmapped keys MUST reject Fail-Closed pre-ledger.
  - **Excluded volatile/transport fields:** `attempt_id`, `retry_count`, `connection_id`, `session_id`, `trace_id`, `span_id`, `correlation_id`, `arrival_timestamp`, `network_address`, transport header ordering/framing, envelope signature bytes/`kid`, and non-semantic caller display labels.
  - **Event Store Dual-Digest Binding & Conflict-Mapping Closure (`04-memory-compiler/event-store-contract.md` §1.2):** Event Store `payload_digest` used for `DUPLICATE_REPLAYED` vs. `IDEMPOTENCY_CONFLICT` evaluation MUST store and compare this gateway-attested `aimba:idempotency-request-digest:v1` (`semantic_request_digest`, whose `$.semantic_request_body` embeds `payload_ref` and `raw_payload_digest`) together with `(digest_profile_id, digest_profile_version)`; an optional separate `raw_payload_digest` MAY be persisted for blob-custody auditing but MUST NEVER substitute for `semantic_request_digest` in idempotency equivalence checks. Missing/unsupported profile metadata -> `DIGEST_PROFILE_UNSUPPORTED` (`N-07`); differing stored vs. incoming profile -> `DIGEST_PROFILE_MISMATCH` (`N-08`); matching profile + differing `semantic_request_digest` (even with identical raw payload bytes) or mismatching `raw_payload_digest` -> `IDEMPOTENCY_CONFLICT` (`N-04`, 1:1 alias of Layer-08 `IDEMPOTENCY_PAYLOAD_CONFLICT`, zero writes).
- **Dual-Coordinate Retention Reconciliation (`#3120`):** Replay is eligible strictly when BOTH (a) H authoritative ledger time satisfies `now_ledger < admitted_at + replay_horizon`, AND (b) E-assigned coordinates satisfy `commit_watermark >= commit_watermark_floor` AND `origin_timestamp_utc >= origin_timestamp_utc_floor`. Failing either check (or matching a durable pruned-key tombstone) fails closed read-only with `IDEMPOTENCY_WINDOW_EXPIRED` (never re-appended).
- **Post-Forget Irreversible Keyed Tombstone Lookup Token & Precedence (`#3120`):** Committed `ForgetFence` transitions the identity atomically to an irreversible, non-reconstructive tombstone keyed solely by `(tombstone_hmac_key_id, key_version, tombstone_lookup_token)` where `tombstone_lookup_token = HMAC-SHA256(tombstone_hmac_key[tombstone_hmac_key_id, key_version], UTF8("aimba:idempotency-forget-tombstone:v1") || 0x00 || canonical_6tuple_bytes)` (using an I-governed non-exportable domain-separated versioned HMAC key) while erasing the canonical tuple plaintext, caller key, payload, and payload digest. After Scope Authorization, tombstone lookup takes highest precedence over active receipts, retention windows, and digest comparison, unconditionally returning `FORGOTTEN_TOMBSTONE` with zero disclosure and zero resurrection.
  - **Boundary Between Active Replay-Cache Full-Tuple Verification and Post-Forget Erased Tombstones (Layer-08 §3.2/§3.5 Reconciliation):** For all **active replay-cache records**, Stage 4 MUST retain and verify exact 6-field `HIdempotencyIdentity` canonical tuple equality on every lookup or digest-index hit (per Layer-08 `h-idempotency-namespace-and-replay-boundary-contract.md` §3.2 / L127, L169) so distinct identities can never be merged or erroneously replayed. By contrast, **post-Forget erased tombstones** are governed by zero-disclosure physical erasure of the raw 6-field tuple (Layer-09/Layer-10 Forget contracts): their keyed `HMAC-SHA256` `tombstone_lookup_token` serves **exclusively for fail-closed denial / replay-and-re-admission blocking** (`FORGOTTEN_TOMBSTONE`) and **MUST NEVER return a cached receipt, Event, intent, or replay result**—eliminating any conflict with Layer-08 active-record full-tuple equality verification.
  - **`tombstone_hmac_key` Key ID, Versioning & Rotation/Retirement Lifecycle:** Every tombstone key is bound to an immutable `(tombstone_hmac_key_id, key_version)` under Layer-09 lifecycle governance (`ACTIVE` / `GRACE` / `RETIRED` / `REVOKED`). New `ForgetFence` commits MUST mint tombstones exclusively with the newest `ACTIVE` `(tombstone_hmac_key_id, key_version)`. Upon rotation, superseded key versions transition to `GRACE` and then `RETIRED` (**lookup-only**; minting new tombstones with `GRACE`/`RETIRED` keys is strictly forbidden) and MUST remain available for read-only verification for the full tombstone retention horizon.
  - **Cross-Rotation Lookup & Fail-Closed Zero-Write Contract:** Stage 4 tombstone lookup MUST deterministically probe `tombstone_lookup_token` across the complete set of `ACTIVE`, `GRACE`, and non-revoked `RETIRED` `(tombstone_hmac_key_id, key_version)` key versions covering existing tombstones so forgotten identities cannot be resurrected after key rotation. If the active `tombstone_hmac_key` or any required historical `GRACE`/`RETIRED` lookup key version is unavailable, unregistered, unreadable, or `REVOKED` (making tombstone non-existence unprovable), Stage 4 MUST **fail closed** (`DENY_VERIFIER_UNKNOWN` / non-disclosing reject) with **zero ledger writes**, **zero disclosure**, and **zero resurrection**—never falling through to admit a new idempotency entry.

| Stage 4 Ledger Observation (Strict Precedence) | Digest / Horizon | Deterministic Result |
|---|---|---|
| Scope Authorization denied, revoked, or indeterminate | Any | `SCOPE_DENIED` (zero disclosure, zero writes) |
| Authoritative Forget tombstone (`tombstone_lookup_token`) matches | Any | `FORGOTTEN_TOMBSTONE` (non-disclosing, zero resurrection, zero writes) |
| Pruned-key tombstone or expired H/E retention horizon | Any | `IDEMPOTENCY_WINDOW_EXPIRED` (read-only, never re-append) |
| Existing active key within H/E retention bounds | Same canonical semantic digest | Return original receipt/Event/intent/work identity and current authorized status; no duplicate side effect |
| Existing active key within H/E retention bounds | Different canonical semantic digest | `IDEMPOTENCY_CONFLICT`; original record unchanged; zero writes |
| No existing active/tombstone record and floors satisfied | Valid | Atomically reserve 6-field `HIdempotencyIdentity` + immutable digest and commit one Event, receipt, and compile intent |

Receipt replay reads the original record; it does not rerun compilation, renew retention or bypass current authorization/Forget. A controlled recompile is a new DerivationRunId and must pass current I/D checks.

### 3.6 Machine-Checkable Negative Fail-Closed Vectors (`N-01`..`N-10`, Execution Status: `NOT RUN`)

| Vector ID | Error Code (`SCREAMING_SNAKE_CASE`) | Trigger / Violation Condition | Expected Stage & Zero-Write Assertion |
|---|---|---|---|
| `N-01` | `DENY_VERIFIER_UNKNOWN` | Missing/unknown `(key_id, key_version)` / `kid`, unresolvable `public_key_material`, or unavailable Layer-09 `TrustedKey` verifier record (Layer-09 §3.1 L69 / §3.3 L90 / §4 L95) | Stage 1 reject; ledger never opened; writes = `0`. |
| `N-02` | `SIGNATURE_INVALID` (Layer-04 local) / `ERR_SEC20_02_ALGORITHM_FORBIDDEN` (`DENY_INVALID_ALGORITHM`) / `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` / `ERR_SEC20_02_KEY_REVOKED` (`DENY_KEY_REVOKED`) / `DENY_VERIFIER_UNKNOWN` | Layer-04 local `SIGNATURE_INVALID` strictly and exclusively for byte-level cryptographic signature verification mismatch on tampered signature/payload after Layer-09 `(key_id, key_version)`, `public_key_material`, `algorithm_allowlist`, and strictly `ACTIVE` `LIVE_CREDENTIAL` validity-window resolution succeed; all other pre-verification failures map strictly to Layer-09 authoritative codes: missing/mismatched/untrusted `kid`, malformed/unparseable signature encoding, or `EXPIRED`/`NOT_YET_VALID` out-of-window key (`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN` per §3.2/§3.4 & Layer-09 L61 / §3.1 L69/L71 / §3.3 L91 / §4 L96); forbidden/unlisted/mismatched algorithm outside `algorithm_allowlist` (`alg: none`, MD5, SHA-1, `RSA-PKCS1v15-SHA1`, `HS*` -> `ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM` per Layer-09 §3.1 L65/L70 / §4 L97); `GRACE` key on `LIVE_CREDENTIAL` or new signing (`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` per Layer-09 §3.1 L72 / §3.2 L86 / §4 L100, #4243 SSOT-2); `RETIRED` key on `LIVE_CREDENTIAL` or new signing (`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` per Layer-09 §3.1 L72 / §3.2 L86 / §4 L101); `REVOKED` key (`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED` per Layer-09 §3.1 L73 / §3.2 L86 / §4 L98) | Stage 1 reject; ledger never opened; writes = `0`. |
| `N-03` | `IDEMPOTENCY_KEY_INVALID` | Key `<22` bytes (including legacy `16..21` bytes), `>128` bytes, non-`[A-Za-z0-9._-]` byte, raw UUIDv4/UUIDv7, or untrusted `key_profile` | Stage 2 reject; ledger never opened; writes = `0`. |
| `N-04` | `IDEMPOTENCY_CONFLICT` (1:1 alias of Layer-08 §3.6 `IDEMPOTENCY_PAYLOAD_CONFLICT`, `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` L175) | Same 6-field `HIdempotencyIdentity` within active horizon with differing `aimba:idempotency-request-digest:v1` digest | Stage 4 read-only reject (HTTP 422 / equivalent BMCP `IDEMPOTENCY_PAYLOAD_CONFLICT`); original record unchanged; writes = `0`. |
| `N-05` | `IDEMPOTENCY_WINDOW_EXPIRED` | Replay at/after `admitted_at + replay_horizon`, below `(commit_watermark_floor, origin_timestamp_utc_floor)`, or hitting pruned-key tombstone | Stage 4 read-only reject; no re-append; writes = `0`. |
| `N-06` | `FORGOTTEN_TOMBSTONE` | Replay matching committed `tombstone_lookup_token` Forget tombstone or indeterminate Forget-state freshness | Stage 4 read-only non-disclosing reject; zero resurrection; writes = `0`. |
| `N-07` | `DIGEST_PROFILE_UNSUPPORTED` | Missing, unregistered, or unsupported request-digest profile ID/version | Pre-ledger reject; ledger never opened; writes = `0`. |
| `N-08` | `DIGEST_PROFILE_MISMATCH` | Cross-version digest comparison or unavailable recorded digest profile version | Stage 4 read-only reject/quarantine; never equate digests; writes = `0`. |
| `N-09` | `SCOPE_INVALID` / `SCOPE_DENIED` | Unresolved tenant/owner/namespace registry mapping, unregistered `tool_ref`, invalid `schema_major`, or denied/revoked `ScopeContext` authorization | Stage 3 / Stage 4 reject; zero disclosure; writes = `0`. |
| `N-10` | `DENY_VERIFIER_UNKNOWN` | Unreachable or stale revocation metadata source (CRL / OCSP / witness revocation feed), consistent with §3.4 and Layer-09 fail-closed verifier semantics | Stage 1 reject; ledger never opened; writes = `0`. |

## 4. Compiler completion evidence is separate from the work lifecycle

The canonical compiler/work lifecycle and D barrier mapping are defined in `compiler-state-and-producer-admission.md` §2. This section defines only the completion-receipt evidence; it is not a second state machine. D registration must be durable before E queues, leases or executes derivative-capable work. E's local progress labels map to the canonical states; D tracks admission, barrier membership, dependency receipts and accepted terminal disposition. DLQ/lease expiry is not terminal.

A CompilerCompletionReceipt binds:
- CompileIntentId, ProducerWorkItemId, DerivationRunId and final AttemptId;
- EventRef and source lineage digest/reference;
- compiler/extractor/normalizer/consolidator/model/prompt/schema versions;
- stage outcomes, provenance references and terminal disposition;
- any DerivedRegistrationReceipt IDs, PublicationReceipt IDs and CanonicalCommitReceipt reference, each as separate optional evidence;
- observed PermissionEpoch and ForgetFenceCursor as historical observations, not current authorization;
- completion time, structured result/error and idempotency digest.

Candidate-only compilation may complete without CanonicalCommitReceipt or PublicationReceipt. It remains a compiler output and is not automatically a Canonical Claim/Fact.

## 5. Typed cursor and epoch use

| Field | Correct type / owner | E rule |
|---|---|---|
| Source ingress position | SourceEventCursor / E | Per declared source/ingress partition; only for acceptance replay |
| Canonical transaction position | CanonicalCommitCursor / D | Partition-scoped 5-tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` ordered monotonically within one tenant/shard partition (cross-partition incomparable); store only the exact D-returned 5-tuple (bare scalar handoff forbidden) |
| Object revision | AggregateRevision / D | Independent monotonic revision per aggregate; not globally comparable |
| Lifecycle transition position | LifecycleEventCursor / D | Per Memory lifecycle stream; store separately from commit cursor |
| Projection progress | IndexWatermark / F | Per index/channel/partition, applied-through CanonicalCommitCursor; E never allocates it |
| Forget suppression generation | ForgetFenceCursor / D | Operation + target-set digest + generation; not a stream cursor |
| Authorization freshness | PermissionEpoch / I | Independent policy/principal/security namespace; recheck at protected boundaries |
| Context state | ContextVersion / G | Opaque downstream dependency; E does not create or increment it |

A SourceEventCursor (including E's `AcceptedReceipt.commit_watermark` / `append_watermark` per `04-memory-compiler/event-store-contract.md` §5), outbox dispatch offset, AttemptId, AggregateRevision, LifecycleEventCursor, IndexWatermark, ForgetFenceCursor, PermissionEpoch or ContextVersion MUST NOT be equated to, copied into, or used to synthesize CanonicalCommitCursor. A CanonicalCommitCursor is assigned exclusively by Owner D (`SR21-01` §1) at D's successful canonical transaction commit as a partition-scoped 5-tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`. D's contract states committed positions are contiguous only within the same `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` partition (cross-partition incomparable); rejected/aborted transactions receive no cursor.

## 6. Retry, replay and unknown outcomes

- At-least-once queue delivery is assumed. Stable EventRef/CompileIntentId/ProducerWorkItemId dedupe logical work; AttemptId is new per retry.
- Retry, DLQ requeue, operator replay and recompile all reauthenticate and recheck current PermissionEpoch, Scope, retention and latest applicable ForgetFence.
- A replay preserves source EventRef and original acceptance receipt; it cannot use a fresh queue message or new attempt to escape a prior fence.
- If D admission/registration/commit/publication response is lost, query by the same stable operation identity and digest. Do not create a new key or infer success from timeout.
- If D canonical commit succeeded but E lost ACK, query D by stable canonical operation key and record the exact original CanonicalCommitReceipt.
- If publication outcome is unknown, keep artifact private until PublicationOperationId lookup proves committed success.
- DLQ remains registered and barrier-open while replay/publication is possible. Only a durable terminal disposition can close it.
- Dedup retention must cover supported retry, lease, DLQ, operator recovery and audit horizons; numeric duration and tombstone expiry remain I-owned OPEN decisions.

## 7. Cross-module identity and permission

H requires authenticated transport principal binding. Payload `producer_id`, `ActorRef`, `agent_id` and `scope_ref` are claims/selectors, not credentials. I's candidate ProducerIdentity binds authenticated Principal/issuer, registered producer/application, workload/instance, credential validity/epoch, permitted event families, security domain and revocation state. E requires mismatch rejection/quarantine and never treats payload ProducerId as authentication.

ActorRef and ScopeRef use B/I typed semantics. PermissionEpoch is I-owned; authorization is checked at ingress, before protected source/evidence/provenance dereference, before sensitive stage commits, before D write submission and at final publication. If principal, permission, Scope, security domain or Forget state is unknown, fail closed.

H/I/B packages are CANDIDATE; this document consumes their semantics without freezing wire fields or security policy.

## 8. Conformance plan (NOT RUN)

1. Same key/same digest under same authenticated namespace returns one AcceptedReceipt/EventRef/CompileIntentId.
2. Same key/different digest conflicts without mutation.
3. Lost acceptance ACK returns original receipt; no duplicate work.
4. Accepted does not imply D Producer Registration or Compiler Completion.
5. Compiler completion without canonical commit has no CanonicalCommitCursor.
6. D canonical commit receipt has one D-issued partition-scoped 5-tuple CanonicalCommitCursor and independent AggregateRevision/LifecycleEventCursor.
7. F IndexWatermark is only recorded after F acknowledgement.
8. ACK loss for D registration, canonical commit, dependency registration or publication is recovered by stable operation lookup.
9. Revoked permission or advanced ForgetFence blocks retry/replay/recompile and late result.
10. DLQ and expired lease remain barrier-open until terminal disposition.
11. Staged artifact is never consumer-visible before D registration receipts and final PublicationReceipt.
12. B ADR remains ADR-BLOCKED; no candidate IR auto-promotes to Canonical Claim/Fact.

**Acceptance:** design contract only. Storage atomicity, D callable APIs, runtime behavior and conformance results remain unverified.



---
## Phase 3.5 — Receipt State Matrix and Recovery Refinement

### 1. Independent evidence states

| State/evidence | Durable fact established | Does NOT establish | Recovery owner |
|---|---|---|---|
| Accepted / AcceptedReceipt | Immutable event/payload reference+digest, idempotency record and CompileIntent/outbox are durable | D ProducerWork registration, compile start, candidate output, canonical commit, dependency registration or publication | E |
| DurableIngestion | Source bytes/reference and ingress metadata are durably recoverable under declared storage profile | Compile has started or completed | E/Storage |
| CompileStarted | A named DerivationRunId/AttemptId began after D admission and current auth/fence checks | Candidate exists or any canonical effect occurred | E |
| CandidateProduced | A named candidate/staged artifact and provenance checkpoint exist privately | Runtime visibility, canonical commit, dependency completeness or publication | E |
| CanonicalCommit | D CanonicalCommitReceipt confirms canonical transaction commit with D-issued CanonicalCommitCursor | Derived artifact publication, index application or Forget completion | D |
| DerivedDependencyRegistered | D dependency inventory durably records exact artifact/source edges | Artifact is visible or publication gate passed | D / designated inventory owner |
| DerivedArtifactPublished | Final gate and atomic visibility transition have durable PublicationReceipt | Canonical commit, F index watermark, G ContextVersion or global Forget completion | Owner D (sole issuer per `CM19-03`); E reconciles |

Accepted is a custody/receipt assertion only. It must never be described as compiled, saved to memory, committed or published.

### 2. Receipt and idempotency identity

- AcceptedReceiptId is immutable for one accepted logical submission.
- CallerIdempotencyKey is scoped by the Layer-08 §3.5 / §3.1 normative 6-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` (Owner ruling `#3324`) with validated, deduplicated, deterministically ordered canonical `ScopeContext` (`#3117`) and `h2e-op:v2:` Event Store projection.
- SemanticRequestDigest (`aimba:idempotency-request-digest:v1`, persisted as Event Store `payload_digest` paired with `(digest_profile_id, digest_profile_version)` per §3.5 and `04-memory-compiler/event-store-contract.md` §1.2) binds immutable `payload_ref` + `raw_payload_digest`, event/schema family, authenticated producer binding, validated scope/security domain, semantic preconditions/policy options, and semantic source/environment identity. It excludes retry count, transport attempt, timestamp of retry and trace-only metadata; raw payload byte digest alone MUST NOT substitute for `SemanticRequestDigest` in idempotency equivalence checks.
- CompileIntentId and ProducerWorkItemId are persisted and returned/recovered with the original receipt. A retry does not mint a new logical work ID.
- AttemptId is new for each execution attempt; DerivationRunId is new for each distinct recompile/run lineage.
- Receipt lookup must be authorization-checked; one Principal/Scope must not learn another submitter's receipt existence or payload metadata.

### 3. Duplicate submission and replay matrix

| Condition | Required result | Side effects |
|---|---|---|
| First valid key + digest | Commit one AcceptedReceipt/Event/CompileIntent | One logical submission |
| Duplicate key + same semantic digest | Return original AcceptedReceiptId, EventRef, CompileIntentId, ProducerWorkItemId and current state | No duplicate event, intent or D registration |
| Duplicate key + different semantic digest | Idempotency conflict; original record unchanged | No new compile or canonical effect |
| Duplicate arrives while receipt commit outcome unknown | Resolve by same key/digest; do not create a second key | Hold dispatch until resolution |
| Duplicate after compilation started/completed | Return original receipt plus current evidence references/status | Do not implicitly rerun compile |
| Explicit recompile | New DerivationRunId, current authorization/fence checks, linked to original source and intent; terminal-parent recompile MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage while keeping the terminal parent immutable (closing `OPEN-REC-05` / `OPEN-D-RECOMPILE-01` / `OPEN-RECOMPILE-01`, `#4459`; non-terminal retry/replay reuses the existing `ProducerWorkItemId`) | New child D work registration and run; no new AcceptedReceipt |
| Replay after Forget | Policy-safe suppress/reject; do not reconstruct payload or derivative; keep audit metadata non-reconstructive | No visibility or resurrection |
| Receipt tombstone retained after payload expiry/Forget | Return only policy-safe non-content status if authorized | Never recreate Event bytes or compile intent |

### 4. Lost acknowledgement and crash recovery

| Lost/ambiguous boundary | Recovery key | Mandatory behavior |
|---|---|---|
| Accepted transaction ACK | authenticated idempotency namespace + semantic digest | Query existing receipt; do not duplicate acceptance |
| D RegisterProducerWork ACK | ProducerWorkItemId + request digest | No enqueue/lease/run until D lookup returns durable accepted receipt or definitive rejection |
| Compile start/outbox ACK | CompileIntentId + outbox event ID | At-least-once replay; preserve same logical work identity |
| Dependency registration ACK | DependencyRegistrationId + request digest | Keep artifact private; query/resume same registration |
| Publication ACK | PublicationOperationId + request digest | Keep artifact private until committed PublicationReceipt is found |
| D CanonicalCommit ACK | stable canonical operation/idempotency key + digest | Query D and record original CanonicalCommitReceipt/Cursor; never issue a new semantic commit |
| CompleteProducerWork ACK | ProducerWorkItemId + terminal request digest | Barrier remains unresolved locally until D confirms terminal acknowledgement |

A process crash at any boundary must recover from durable intent + stable operation key. Timeouts and lost ACKs are UNKNOWN, never success. No recovery path changes the source lineage, idempotency namespace or fence applicability.

### 5. Cursor namespace reaffirmation

E persists the D-issued 5-tuple CanonicalCommitCursor `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` unchanged as a partition-scoped sequence within its tenant/shard partition (cross-partition incomparable; no cross-tenant global total order, bare scalar handoff forbidden). AggregateRevision remains independently scoped per aggregate; LifecycleEventCursor remains per Memory lifecycle stream; IndexWatermark remains F-owned per index/channel partition; ForgetFenceGeneration remains a D fencing namespace; PermissionEpoch remains I authorization freshness. No numeric comparison, coercion or cursor substitution is permitted across these namespaces.

### 6. OPEN receipt decisions

- OPEN-REC-01: Storage transaction/WAL durability, replication and crash-recovery profile for AcceptedReceipt + payload ref + idempotency row + CompileIntent/outbox.
- OPEN-REC-02 (**PARTIALLY CLOSED in Phase 1 pure-arch contract, #3324; `h2e-op:v2:` projection pending ratification**): canonical semantic digest profile `aimba:idempotency-request-digest:v1` (RFC 8785 JCS + SHA-256) and 6-field `HIdempotencyIdentity` are frozen in §3.1 and §3.5, whereas the `h2e-op:v2:` Event Store projection (authoritatively using the §3.1 `schema_major`-injective `"h2e-op:v2:v" + DECIMAL(schema_major) + ":" + ...` formula, superseding the older unversioned draft formula in the Informative Draft companions pending follow-up companion sync) remains a Candidate / Pending Ratification profile awaiting formal Owner E and B/H/I ratification (not yet frozen).
- OPEN-REC-03 (**CLOSED in Phase 1 pure-arch contract, #3324 / #3120**): H/E dual-coordinate retention horizon (`IDEMPOTENCY_WINDOW_EXPIRED`) and non-disclosing post-Forget tombstone precedence (`FORGOTTEN_TOMBSTONE`) are frozen in §3.5 (numeric deployment durations remain I-policy-configured).
- OPEN-REC-04: exact D lookup operations/error codes for producer registration, dependency registration, publication and terminal completion.
- OPEN-REC-05 (**CLOSED in Phase 1 pure-arch contract, `CM15-05` / `CM16-03` folded, #4459**): recompilation from a terminal parent work item MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage (closing `OPEN-RECOMPILE-01` / `OPEN-D-RECOMPILE-01` / `OPEN-REC-05`); in-place mutation of a terminal parent receipt or work item is strictly forbidden.



---
## Phase 3.5 Addendum — Producer Ledger Receipt Types

D's ProducerRegistrationReceipt carries ProducerRegistryVersion and ProducerRegistrationSequence. The latter is a per-D producer-ledger ordering token used to prove inclusion in the Forget barrier. It is not the CanonicalCommitCursor and must never be stored in that field or interpreted as a canonical commit position.

InstallForgetFence captures ProducerRegistryVersion + ProducerRegistrationHighWater at its fence-installation linearization point. CaptureProducerRegistrationHighWater returns an immutable BarrierSnapshotReceipt verifying that same cutoff; repeated capture cannot move it. E records both receipt identities and the D snapshot version used for terminal reconciliation.

ResolveProducerWork is the read-only recovery path after lost registration/dependency/publication/terminal ACK. It uses the original stable WorkItemId and registration digest, with optional AttemptId/LeaseId and operation IDs. A missing/ambiguous result is UNKNOWN, not a reason to mint a new work or publication key.

ReconcileForgetBarrier returns D's local barrier disposition and unresolved counts at explicit immutable checkpoints. E supplies complete evidence but does not declare the barrier drained itself. A later-discovered derivative or ledger gap requires a new append-only reconciliation checkpoint and invalidates any prior current proof.

The receipt evidence matrix is therefore extended with:
- ProducerClassRegistrationReceipt + ProducerRegistryVersion;
- ProducerRegistrationReceipt + ProducerRegistrationSequence;
- ForgetFenceCursor + installation CanonicalCommitCursor;
- BarrierSnapshotReceipt + ProducerRegistrationHighWater;
- DependencyRegistrationReceipt + dependency inventory position;
- PublicationReceipt + visibility commit identity;
- ProducerWorkTerminalReceipt + D barrier reconciliation cursor.

All of these remain distinct typed evidence objects. None is interchangeable with AggregateRevision, LifecycleEventCursor, IndexWatermark, ForgetFenceGeneration, PermissionEpoch or ContextVersion.



---
## Phase 3.5 Addendum — Receipt OPEN Item Correction

D's normative operation document now specifies semantic lookup and receipt behavior for RegisterProducerClass, RegisterProducerWork, InstallForgetFence, CaptureProducerRegistrationHighWater, RegisterDerivedDependency, PublishDerivedIfFenceCurrent, CompleteProducerWork, ResolveProducerWork and ReconcileForgetBarrier. Therefore OPEN-REC-04 is narrowed: D semantic lookup identities, receipt classes and error outcomes are specified; callable API/transport schemas, authentication serialization and wire error mapping remain OPEN under OPEN-API-01. Storage/Consistency atomic visibility and recovery remain OPEN under OPEN-STORAGE-01.

The AcceptedReceipt's own durable commit profile remains separately OPEN under OPEN-REC-01. D producer-ledger receipt durability does not substitute for the E ingress transaction, and an AcceptedReceipt does not imply a D ProducerRegistrationReceipt.


---

## Phase 3.5 Revalidation — Receipt State Matrix and Replay

| State / evidence | Durable fact established | Does not establish | Recovery rule |
|---|---|---|---|
| DurableIngestion | Immutable EventRef and payload bytes/reference/digest are durably stored and integrity-checked | AcceptedReceipt, compile intent/start or canonical effect unless separately committed | Recover by EventRef+payload digest; orphan private payload is not accepted work |
| Accepted / AcceptedReceipt | Event + immutable payload ref/digest + authenticated idempotency row + AcceptedReceipt + CompileIntent/outbox committed atomically or by proven recoverable WAL | D ProducerWork registration, CompileStarted, CandidateProduced, CanonicalCommit, dependency registration or Published | Same authenticated namespace/key/digest returns original receipt and IDs; changed digest conflicts |
| CompileStarted | Named DerivationRunId/AttemptId began after D admission and fresh auth/fence checks | Candidate, canonical commit or publication | Recover same WorkItem/CompileIntent; new AttemptId only for a new execution |
| CandidateProduced | Candidate/staged artifact and provenance checkpoint exist in private staging | Runtime visibility, canonical commit, complete dependency inventory or publication | Resolve same artifact/version and dependency operation IDs; never expose staging |
| CanonicalCommit | D CanonicalCommitReceipt confirms canonical transaction and returns D-issued CanonicalCommitCursor | Derived publication, F indexing, G Context or Forget completion | Resolve same canonical operation identity after lost ACK |
| DerivedDependencyRegistered | D inventory durably records complete artifact/source/parent edge set and position | Visibility or publish-gate success | Resolve same DependencyRegistrationId+digest; partial/unknown remains private |
| DerivedArtifactPublished | D final gate + atomic visibility boundary has durable PublicationReceipt and visibility commit identity | F IndexWatermark, G ContextVersion, global Forget completion or physical erasure | Resolve same PublicationOperationId+digest; ambiguous result remains private |
| CompilerTerminal | D ProducerWorkTerminalReceipt accounts for every output and proves no attempt can publish later | Forget barrier drained unless D ReconcileForgetBarrier says so | Resolve same WorkItemId+terminal digest; conflict is immutable |

### Duplicate submission and replay

- Normative B/E/H/I idempotency namespace (aligned with Layer-08 §3.5 Owner ruling `#3324` & §3.1): 6-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` enforced via the §3.2 4-stage serial pre-ledger gate (`22..128`-byte `[A-Za-z0-9._-]` CSPRNG key, Layer-09 `(key_id, key_version)` / `public_key_material` / `algorithm_allowlist` verification). Payload ActorRef/ProducerId/ScopeRef are claims, never authentication.
- Same namespace/key + same semantic digest returns original AcceptedReceiptId, EventRef, CompileIntentId, ProducerWorkItemId and current authorized status; no second event, registration, compile or canonical side effect.
- Same namespace/key + different digest returns IDEMPOTENCY_CONFLICT and leaves original immutable.
- Unknown receipt commit is resolved using the same namespace/key/digest; do not mint a new key, return optimistic success or dispatch duplicate work.
- Receipt lookup is authorization-checked; another Principal cannot enumerate receipt existence or payload metadata.
- Outbox/DLQ replay preserves EventRef, CompileIntentId and ProducerWorkItemId; AttemptId changes only for a new execution. Replay after Forget is reauthorized and re-fenced; it cannot reconstruct forgotten payload.
- Recompile is not duplicate Accepted submission: no new AcceptedReceipt is minted; whereas non-terminal retry/replay reuses the existing `ProducerWorkItemId`, recompilation from a terminal parent work item MUST mint a new `DerivationRunId` and a distinct child `ProducerWorkItemId != parent_work_item_id` carrying immutable `parent_work_item_id` lineage (`OPEN-RECOMPILE-01` / `OPEN-REC-05` closed, `#4459`).
- Lost D registration/dependency/publication/terminal ACKs use the original operation ID/digest. UNKNOWN keeps artifact private and work barrier-open.

Canonical digest profile (`aimba:idempotency-request-digest:v1`), 6-field typed identity serialization (`h2e-op:v2:`), H/E dual-coordinate retention horizon reconciliation (`IDEMPOTENCY_WINDOW_EXPIRED`), and non-disclosing post-Forget tombstone precedence (`FORGOTTEN_TOMBSTONE`) are converged in §3.1–§3.6 (`#3324`); numeric deployment retention durations remain I-policy-configured and downstream runtime conformance remains `NOT RUN`.


### Typed cursor and fence-generation namespace — explicit E contract

| Token | Owner and scope | E treatment |
|---|---|---|
| CanonicalCommitCursor | D; partition-scoped 5-tuple `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` within one tenant/shard partition (cross-partition incomparable) | Store the exact D-issued 5-tuple only after successful canonical commit; never substitute a bare scalar. |
| AggregateRevision | D; independent sequence per aggregate | Store separately with its aggregate identity; never use as global commit order. |
| LifecycleEventCursor | D; independent append-only stream per Memory | Store only when a lifecycle event exists; preserve its Memory scope. |
| IndexWatermark | F; per index/channel partition, applied-through CanonicalCommitCursor | E supplies source/outbox events but never allocates or advances it. |
| ForgetFenceGeneration | D; monotonic generation in the ForgetFence namespace, bound through ForgetFenceCursor to ForgetOperationId and target-set digest | Treat as a fence token, not a commit cursor or work-registration sequence. Validate freshness only through D semantics. |
| ProducerRegistrationSequence / ProducerRegistrationHighWater | D; producer-work ledger and one Forget barrier cutoff | Store separately; never substitute for CanonicalCommitCursor or ForgetFenceGeneration. |
| PermissionEpoch | I; policy/security domain | Revalidate through I; never compare numerically with D fence generation. |
| ContextVersion | G; managed Context | Opaque downstream reference; E does not allocate it. |

No arithmetic, numeric comparison, coercion or token substitution is permitted across these namespaces. In particular, a fence installation may itself carry an installation CanonicalCommitCursor for audit, but that cursor does not define or replace ForgetFenceGeneration.


---

## Phase 3.6 — Receipt Semantics and Durable Recovery

### 1. Receipt stages are independent evidence

| Stage | Receipt/evidence | What it proves | What it does not prove |
|---|---|---|---|
| Accepted | AcceptedReceipt | E durably accepted the authenticated logical submission under the declared ingress contract | Payload bytes durable unless the receipt contract explicitly includes that profile; D producer admission; compile start; candidate; canonical commit; dependency registration; publication |
| Durable Ingestion | DurableIngestionReceipt / immutable EventRef + payload digest and storage durability evidence | Source bytes/reference and ingress metadata are durably recoverable under the declared storage profile | Accepted, queued, compile started or any canonical/derived effect |
| Compile Started | CompileStarted evidence bound to WorkItemId, DerivationRunId, AttemptId, LeaseId | A named admitted attempt began after current authorization/fence checks | Candidate produced, dependency registered, canonical commit or publication |
| Candidate Produced | CandidateProduced evidence | A candidate/IR/provenance checkpoint exists privately for the named run | Staging visibility, dependency completeness, canonical commit or publication |
| Dependency Registered | D DependencyRegistrationReceipt | Complete artifact/version and required lineage edges are durably recorded in D inventory | Final gate passed or artifact visible |
| Canonical Commit | D CanonicalCommitReceipt + CanonicalCommitCursor | D committed the named canonical mutation | Derived artifact publication, index application, Context activation or global Forget completion |
| Derived Artifact Published | Owner D PublicationReceipt + visibility commit identity | Exact artifact/version passed final gate and became visible at the atomic visibility commit | Canonical commit unless separately referenced; F IndexWatermark; G ContextVersion; global Forget completion or physical erasure |

**CompilerCompletionReceipt** is an E roll-up referencing whichever stage receipts actually exist. It cannot upgrade CandidateProduced into DependencyRegistered, CanonicalCommit or Published. Each stage is append-only and independently resolvable.

### 2. ACK semantics

- Transport ACK / HTTP 2xx / queue ACK proves only the transport or queue's stated receipt.
- Accepted is returned only after the E acceptance linearization point (Event + immutable payload ref/digest + idempotency row + AcceptedReceipt + CompileIntent/outbox) is durable under the declared transaction/WAL profile.
- Durable Ingestion is separate when payload durability precedes metadata acceptance or uses a separate storage system.
- RegistrationReceipt proves D admission only.
- DependencyRegistrationReceipt proves complete dependency registration only.
- PublicationReceipt proves the atomic visibility transition only.
- F IndexAppliedAcknowledgement proves only the named F partition's contiguous applied prefix.

### 3. Unknown outcomes and retry identity

For every operation, timeout/lost ACK is UNKNOWN, not failure or success. Recovery uses the original operation ID and canonical request digest:

- Accepted: authenticated idempotency namespace + caller key + semantic digest.
- Producer registration: WorkItemId + registration digest.
- Lease: WorkItemId + AttemptId + LeaseId/lease epoch.
- Dependency registration: DependencyRegistrationId + dependency digest.
- Canonical commit: D canonical operation ID + request digest.
- Publication: PublicationOperationId + publication digest.
- Terminal completion: WorkItemId + terminal digest.

Same identity + same digest returns the original immutable receipt/outcome. Same identity + changed digest is a conflict. No timeout recovery mints a replacement WorkItemId or PublicationOperationId.

### 4. Crash / replay matrix

| Failure | Recovery behavior | Visibility/barrier rule |
|---|---|---|
| Accepted ACK lost | Resolve same idempotency namespace/key/digest and return original AcceptedReceipt if committed | Do not duplicate Event, receipt or CompileIntent |
| Durable ingestion ACK lost | Resolve EventRef/payload digest and storage durability record | Orphan staged payload is not accepted work |
| Worker crash | Expire/revoke lease; preserve WorkItemId; create new AttemptId/LeaseId after current auth/fence recheck | Old attempt cannot publish; work remains barrier-open |
| Lease expiry | Treat old lease as invalid, not work terminal; resolve D state before takeover | No barrier closure |
| Duplicate attempt | Enforce attempt/lease epoch and one active publication identity; stale attempt is rejected at final gate | No double publication |
| DLQ replay | Same WorkItemId, new AttemptId/LeaseId; fresh auth/fence checks and same D registration | DLQ remains barrier-open until terminal receipt |
| Outbox replay | At-least-once dispatch using stable outbox event/operation identity; resolve D receipt before action | No duplicate logical work |
| Recompile | Terminal-parent recompile MUST mint a distinct child `ProducerWorkItemId != parent_work_item_id` with immutable `parent_work_item_id` lineage and original source lineage, new `DerivationRunId` and immutable artifact version, and current auth/fence checks (non-terminal retry/replay reuses the existing `WorkItemId`) | Cannot reset fence applicability or receipt stage |
| Dependency partial commit | Resolve same DependencyRegistrationId/digest; finish complete set or quarantine | No partial visibility |
| Canonical commit ACK lost | Resolve same D canonical operation ID/digest | Never issue a second canonical mutation |
| Publication ACK lost | Resolve same PublicationOperationId/digest; distinguish committed/aborted/unknown | Unknown remains private; committed returns original PublicationReceipt |
| Crash after final transaction commit before local state update | Read authoritative visibility marker + PublicationReceipt by stable operation ID | If committed, reconcile local state; never republish |
| Crash during separate-store prepare/commit | Recover coordinator and all participant records idempotently; prepared remains hidden until committed | No visibility from a prepare record or stale token |
| Restore/rebuild | Quarantine projections/staging; replay current fence/permission control state before serving | No resurrection |

### 5. Terminal and reconciliation

A work item is not terminal merely because a worker returned, queue entry disappeared, lease expired, retry budget exhausted, DLQ parking occurred, or a local completion event was written. E submits CompleteProducerWork only after every run, attempt, staged artifact, dependency registration, canonical operation, publication operation, outbox and DLQ replay path is resolved. **Active-`ForgetFence` auto-convergence for `DLQ_PARKED` (Issue #3094):** when an active `ForgetFence` covers a `DLQ_PARKED` work item's source lineage, E MUST NOT wait for manual DLQ replay; after authorized fence-lineage suppression validation, E revokes all DLQ/outbox replay paths, isolates any staged data, transitions `DLQ_PARKED -> SUPPRESSED_QUARANTINED`, submits `CompleteProducerWork`, and enters `TERMINAL` upon D's immutable `ProducerWorkTerminalReceipt` (retaining fail-closed `UNKNOWN_RECONCILIATION` / `DLQ_PARKED` if fence, authorization, or rollback verification is unavailable), preventing permanent `BARRIER_OPEN` deadlock. D `ProducerWorkTerminalReceipt` is required before E marks D barrier disposition terminal.

### 6. Conformance status

The Phase 3.6 cases in `phase-3.6-producer-publication-conformance.md` are **NOT RUN**. Documentation and repository readback do not establish transaction correctness, no-resurrection behavior or runtime fault safety.
