---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate security contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-105; candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate architecture contract only; Owner approval and implementation verification are pending."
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
    canonical_scope: "di-authority-proof-envelope-and-key-rotation-contract"
    canonical_scope_id: "security-governance/di-authority-proof-envelope-and-key-rotation-contract"
    canonical_scope_keywords:
      - "issuer"
      - "jcs"
      - "key-rotation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md"
---

# D/I Authority Proof Envelope and Key Rotation Contract

> **Contract status:** Candidate architecture specification; `Draft`, `Unverified`, `Non-Canonical`, `Informative`. Owner D/I ratification is pending. This document defines target requirements, not deployed cryptographic functionality.

- Source: [Canonical source specification](../../../09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md)
- Source revision: 8ff92efe35e0b63fd9b30661dbde140e0ff14f74

## 1. Purpose and verified implementation baseline

Issue #3220 A1 defines the cross-process authority-proof boundary between D Fence authority and I authorization authority. The following source pointers were inspected in the current `release/2026-12-09` checkout (`3bb398e6f0df16377dda100061e5544ecfb274d5`):

| Source pointer | Verified current shape | Contract gap / interpretation |
|---|---|---|
| `crates/memory-storage-sqlite/src/authority.rs:220-246` | SQLite-local commit cursor is incremented and read from `canonical_commit_authority` | Cursor mutation is storage behavior; it is not a D-signed cross-process authority proof |
| `crates/memory-storage-sqlite/src/authority.rs:307-325` | Comment labels local `MAX+1` D generation as `LEGACY`; current watermark is read and `checked_add(1)` is used before fence insert | Local `MAX+1` self-issuance MUST be retired; Storage MUST consume an authenticated D-issued generation |
| `crates/memory-storage-sqlite/src/authoritative_fence.rs:58-68` | Reads D fence and I permission watermarks from a local canonical table | Local read is not an issuer signature, independent freshness proof, or authority to mint either value |
| `crates/memory-authorization/src/issuer_trust.rs:13-26,42-45,71-109` | In-memory issuer registry stores issuer, tenant, audience, credential type and key windows; validates `not_before` / `not_after` | No persisted trust-root version, revocation stream, or cross-process signed registry snapshot is established by these lines |
| `crates/memory-authorization/src/evidence.rs:55-96` | `AuthorizationEvidence` fields are private, no public unchecked constructor or deserialization, and crate-private `mint` is shown | This local non-serializable evidence is not a cross-process signed envelope |
| `crates/memory-storage-sqlite/src/restore_gate.rs:70-90` | `AnchorAuthKey` and `AntiRollbackAnchor` include three distinct watermarks | HMAC anchor validation is not a substitute for D/I issuer signatures or an independent trust root |

These pointers are a baseline observation, not a claim that the listed gaps have been implemented or that other source code has no additional behavior. This contract deliberately does not cite `forget_domains.rs` or `forget_exception_authority_binding`; neither is an accepted source anchor here.

## 2. Cross-process signed proof envelope

The wire proof MUST reuse the existing signed-payload framing identified by `principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope`:

```text
AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload
```

`hdr` and `payload` are UTF-8 RFC 8785 JSON Canonicalization Scheme (JCS) byte strings. RFC 8785 JCS, including UTF-16 code-unit lexicographic ordering of object member names, is the sole normalization algorithm for signing and verification of `IssuerTrustRegistry` snapshots and `AuthorizationEvidence` envelopes. Implementations MUST NOT substitute locale ordering, Unicode scalar-value ordering, insertion ordering, generic `sort_keys` without UTF-16 semantics, or whitespace-preserving JSON serialization. This aligns with Issue #3146's JCS convergence request.

The verifier MUST validate the exact framing lengths, domain separator, header algorithm/key identifiers, canonical payload bytes, signature algorithm, signer trust, audience, principal, tenant, action, scope digest, nonce, time bounds, and all three authority dimensions before accepting a proof. Unknown fields that affect authorization MUST be rejected unless a versioned schema explicitly defines their semantics.

### 2.1 Dual-authority independent signature wire composition

Owner D (Memory Brain authority for `d_fence_generation` and `d_commit_cursor`) and Owner I (Security Governance authority for `i_permission_epoch`) MUST hold distinct, non-overlapping issuer identities (`d_issuer_id != i_issuer_id`) and independent signing keys (`d_kid`, `i_kid`). A single combined issuer MUST NOT endorse both authority domains.

The wire envelope binds both authorities to the exact same canonical JCS `payload` bytes:

```json
{
  "payload": "<canonical JCS payload object>",
  "signatures": {
    "owner_d": { "protected": { "authority_domain": "owner_d", "issuer_id": "issuer-owner-d", "kid": "d-key-1", "alg": "Ed25519", "endorsed_fields": ["d_fence_generation", "d_commit_cursor"] }, "signature": "<base64url>" },
    "owner_i": { "protected": { "authority_domain": "owner_i", "issuer_id": "issuer-owner-i", "kid": "i-key-1", "alg": "Ed25519", "endorsed_fields": ["i_permission_epoch"] }, "signature": "<base64url>" }
  }
}
```

Each signature MUST be computed independently over `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload` using that authority's own JCS-canonicalized `protected` header `hdr` and the shared canonical `payload` bytes. The verifier MUST independently validate BOTH `signatures.owner_d` and `signatures.owner_i` against the shared `payload`, each authority's `IssuerTrustRegistry` trust root, revocation state, `authority_domain`/`endorsed_fields` binding, and request context. If either signature is missing, expired, revoked, cross-domain substituted (`d_issuer_id == i_issuer_id` or wrong `authority_domain`), or fails verification, the verifier MUST fail closed (`AUTHORIZATION_INDETERMINATE`).

### 2.2 Exact uint64 wire representation for JCS

The three authoritative monotonic counters `d_fence_generation`, `i_permission_epoch`, and `d_commit_cursor` are Rust `u64` values and MUST be encoded on the JSON wire as **JSON strings containing canonical unsigned decimal text**, never as JSON numbers. Their decoded value MUST be in the inclusive range `0..=18446744073709551615` (`0..=u64::MAX`). The only accepted lexical form is the ASCII regular expression `^(0|[1-9][0-9]*)$`; parsers MUST perform checked base-10 conversion to `u64` and reject overflow.

Implementations MUST reject raw JSON numbers for any of these fields, including otherwise safe integers. They MUST also reject leading zeroes except the single string `"0"`, plus or minus signs, empty strings, whitespace anywhere in the string, non-ASCII digits, decimals, exponents, and values greater than `18446744073709551615`. No floating-point or lossy numeric coercion is permitted. Keeping these uint64 values as strings prevents RFC 8785 §3.1's interoperable JSON number precision boundary (`2^53 - 1`, `9007199254740991`) from changing signed bytes or authority values.

## 3. Deterministic JCS vectors

### 3.1 UTF-16 ordering discriminator

Input object members are U+E000 (BMP private-use character) and U+1F600 (GRINNING FACE). The emoji is represented in UTF-16 as surrogate pair `D83D DE00`; its first code unit `0xD83D` sorts before `0xE000`. Therefore JCS member order is U+1F600 first, then U+E000. Scalar-value sorting would produce the opposite order and is non-conformant.

```json
{"😀":2,"":1}
```

Expected UTF-16 code-unit key order: `U+1F600 (D83D DE00)` then `U+E000 (E000)`. Test status: `NOT RUN` in a cross-language runtime; this is a deterministic architecture vector.

### 3.2 D/I proof canonical JSON vector

The following payload is the complete canonical JSON object used for the baseline digest vector. The JSON text is UTF-8, no BOM, no insignificant whitespace, and keys are in JCS order. All three uint64 counters are represented as decimal strings. Values are illustrative test fixtures, not production credentials.

```json
{"audience":"memory.write","d_commit_cursor":"73","d_fence_generation":"12","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}
```

The SHA-256 digest of the exact UTF-8 bytes above (excluding the Markdown code fence and its line ending), computed with Python `hashlib.sha256`, is `86051430b9a17bf3ce4762658c7ab2022f9ec358698f31e8d51430910d931cb8`. Independent implementations MUST recompute it before acceptance.

### 3.3 uint64 decimal-string boundary vectors

Each vector sets all three uint64 counters to the stated boundary value, so every field is exercised at each boundary. Each JSON line below is the exact UTF-8 JCS byte string to hash; no trailing newline is part of the hashed payload.

**2^53 - 1** (`9007199254740991`):

```json
{"audience":"memory.write","d_commit_cursor":"9007199254740991","d_fence_generation":"9007199254740991","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9007199254740991","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}
```

SHA-256: `41348e842748e72f1ac184b5472988ddbb97cc84858143be43e8b816964017d5`.

**2^53** (`9007199254740992`):

```json
{"audience":"memory.write","d_commit_cursor":"9007199254740992","d_fence_generation":"9007199254740992","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9007199254740992","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}
```

SHA-256: `d5c06d6d5dabfe75879fa530e8991f45d5c8088cb50bd784acafb56a53c2524e`.

**u64::MAX** (`18446744073709551615`):

```json
{"audience":"memory.write","d_commit_cursor":"18446744073709551615","d_fence_generation":"18446744073709551615","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"18446744073709551615","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}
```

SHA-256: `49d0407b6e0dad58888f7d824a088f5724d32b61c902b849ad4b688d450954ac`.

## 4. Three independent monotonic dimensions

| Dimension | Authority / meaning | Allowed comparisons | Forbidden substitution |
|---|---|---|---|
| `d_fence_generation` | D-owned Forget Fence generation | Compare only with the D-authoritative generation for the same ledger/namespace/target lineage | MUST NOT be inferred by Storage `MAX+1`, replaced by permission epoch, or treated as commit cursor |
| `i_permission_epoch` | I-owned permission/revocation epoch | Compare only with current I authority for the same principal/tenant policy domain | MUST NOT be derived from D generation or D commit cursor |
| `d_commit_cursor` | D-owned ordered commit position | Compare only within the D ledger/cursor domain and snapshot semantics | MUST NOT be used as a Forget generation or permission epoch |

All three fields are uint64 counters and MUST use the exact decimal-string wire representation and checked parsing rules in §2.2. A proof binds all three named fields independently. They MUST NOT be collapsed into a generic `epoch`, incremented together, or compared numerically against one another. A field missing, cross-domain, ambiguous, or from a different authority fails closed.

## 5. Persistent nonce replay protection

The durable deduplication key is the exact tuple `(d_issuer_id, i_issuer_id, principal_id, audience, action, nonce)`. Each component is typed and length-prefixed in the storage key encoding; concatenation without length prefixes is forbidden. Nonce acceptance MUST be atomically and durably persisted before the protected commit or disclosure linearization point. The deduplication retention deadline is `nonce_retain_until = proof.not_after + max_clock_skew` evaluated against the verifier's trusted time basis; persisted nonce records MUST NOT be purged before `trusted_now >= nonce_retain_until`. A replay hit, nonce collision, persistence failure, unavailable durable store, or uncertain commit ordering MUST reject the request (`AUTHORIZATION_INDETERMINATE`). In-memory-only replay tracking is insufficient.

## 6. Key rotation and grace-period ruling

**Phase 1 ruling (candidate):** During a rotation overlap window, an old key that has not been revoked MAY be used strictly to verify historical archive or recovery-chain replay. This ruling separates three distinct operations:
1. **Historical archive / recovery-chain verification:** Permitted for an unrevoked old key solely within the bounded overlap window, without conferring live authority.
2. **Verification of live-validity credentials for new requests:** Prohibited for an old key; permission to verify historical artifacts MUST NOT be construed as permission to accept an old-key signature for a new real-time protected request.
3. **Signing, issuing, or authorizing new real-time protected requests:** Strictly prohibited for an old key. The new active key and current `i_permission_epoch` are mandatory for every new real-time protected operation.

Revocation has strict precedence over rotation grace. A revoked key MUST be rejected immediately, including for historical replay unless a separately governed archival-verification exception explicitly authorizes that specific artifact; any such independent archival exception MUST NOT restore live signing or authorization capability. Grace MUST NOT extend a revoked key's permissions, renew `i_permission_epoch`, or bypass the current I epoch. No grace-period decision may turn a stale or missing I epoch into an allow.

### 6.1 Cross-document conflict disclosure and interim fail-closed precedence

Existing `Canonical` security-governance documents currently contain looser legacy overlap/grace wording that conflicts with this Phase 1 ruling:

| Conflicting Canonical anchor | Legacy wording in current `release/2026-12-09` | Interim fail-closed precedence (before sync) |
|---|---|---|
| `09-security-governance/scope-and-revocation-policy.md` §16 (`lines 299-301`) | Permits an unrevoked retired key within bounded overlap for credentials whose own validity window remains current | MUST NOT authorize new real-time protected requests; old key is restricted to historical archive/recovery verification only |
| `09-security-governance/scope-and-revocation-policy.md` §17 (`line 315`) | Lists retired-key rejection only *after* the registered overlap/grace boundary | New live protected requests signed by a retired key MUST be rejected even *within* overlap grace (see Case V6) |
| `09-security-governance/principal-actor-and-authorization-contract.md` §4.2, §8, and Phase 3 targeted remediation (`lines 267-278`) | Declares `bounded old-key grace/revocation` a Phase 1 `DECIDED` requirement without restricting old keys to historical archival verification | MUST NOT be interpreted as authorizing old-key issuance or live-request acceptance during overlap |

This candidate contract (`Non-Canonical`, `Informative`) does not modify any existing `Canonical` file. Until the blocking synchronization below completes, any conflict between legacy overlap wording and this contract MUST resolve **fail-closed** to the strictest rule: old keys are historical archive/recovery verification only and MUST NOT sign, issue, or authorize new live protected requests.

### 6.2 Required predecessor synchronization and Owner ratification blocking gate

| Predecessor | Exact post-merge anchor | Required minimal synchronization |
|---|---|---|
| #3237 | `09-security-governance/scope-and-revocation-policy.md` §16 (`lines 299-301`) & §17 (`line 315`) | Restrict overlap grace strictly to historical archive/recovery verification; require active key and current `i_permission_epoch` for all new live protected requests and update §17 adversarial rejection row accordingly |
| #3054 | `09-security-governance/principal-actor-and-authorization-contract.md` §4.2, §8, and Phase 3 targeted remediation (`lines 267-278`) | Align trusted-key rotation, revocation precedence, signing eligibility, and proof verifier behavior with this Phase 1 ruling (old keys prohibited for new live requests) |

**Blocking synchronization gate:** This PR deliberately avoids editing occupied predecessor files. Promotion of this contract from `Draft` / `Non-Canonical` to Owner-ratified `Canonical` / `Normative` status is **blocked** until `#3237` and `#3054` merge and an authorized follow-up PR synchronizes all listed anchors (re-resolving line numbers on the post-merge commit).

## 7. Time bounds, offline revocation, and trust-root anti-rollback

Every proof carries `not_before` and `not_after`, with `not_before < not_after`. The verifier uses a configured finite `max_clock_skew`; missing, non-finite, negative, or exceeded skew configuration is invalid. Clock offset within the configured bound may be tolerated only for boundary comparison; exceeding the bound, losing trusted time, or observing an untrusted rollback MUST fail closed. Wall-clock correction MUST NOT extend a key window or nonce retention deadline.

When disconnected, the verifier MUST NOT authorize new protected requests using stale revocation state, cached decisions, or a rotation grace key. Revocation updates are authenticated, sequence-ordered, and applied monotonically. Recovery from a partition requires the verifier to receive and validate the current revocation high-water mark and all intervening updates, then attest continuous high-water alignment with I authority before protected requests resume. Missing sequence, gap, rollback, unverifiable update, or stale checkpoint keeps protected requests denied (`POLICY_UNAVAILABLE`).

`IssuerTrustRegistry` MUST carry a monotonically increasing `trust_root_version`, signed by the currently trusted root and bound to the registry digest. A consumer MUST reject a lower version, same-version/different-digest fork, unsigned version jump, or root transition lacking an authenticated continuity proof. Restoring an older registry snapshot MUST NOT roll trust roots backward.

## 8. Machine-checkable state and negative boundary matrix

| Case | Input / precondition | Required transition | Expected fail-closed result |
|---|---|---|---|
| V1 | Valid independent `signatures.owner_d` and `signatures.owner_i` over the same canonical JCS payload, exact three dimensions, current trust roots, scope and time | `UNBOUND -> VERIFIED` | Accept only the single bound request |
| V2 | Forged or invalid signature | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| V3 | Storage attempts to mint D generation with local `MAX+1` | `UNBOUND -> REJECTED` | Reject local self-issued authority; require D-signed generation |
| V4 | `d_fence_generation`, `i_permission_epoch`, and `d_commit_cursor` are swapped or merged | `UNBOUND -> REJECTED` | Typed dimension mismatch; no numeric coercion |
| V5 | Same nonce tuple is presented again | `UNBOUND -> REJECTED` | Replay rejection; no commit or disclosure |
| V6 | Old key is not revoked but grace window remains; request is a new live protected operation | `UNBOUND -> REJECTED` | Grace key cannot authorize new live request |
| V7 | Old key is not revoked; artifact is historical archive/recovery replay | `UNBOUND -> VERIFIED` only for replay verification | No live authorization or new issuance |
| V8 | Old key is revoked while overlap grace remains | `UNBOUND -> REJECTED` | Revocation precedence; grace cannot override revocation |
| V9 | `not_before` / `not_after` missing, inverted, or clock skew exceeds bound | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| V10 | Offline revocation stream has a gap or stale high-water mark | `UNBOUND -> REJECTED` | `POLICY_UNAVAILABLE` until continuous alignment |
| V11 | `trust_root_version` decreases or same-version digest forks | `UNBOUND -> REJECTED` | Trust-root rollback/fork rejected |
| V12 | Durable nonce store is unavailable before linearization | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`; no protected side effect |
| V13 | Either `signatures.owner_d` or `signatures.owner_i` is missing from the dual-authority envelope | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`; both independent D and I signatures are mandatory |
| V14 | Cross-authority substitution (Owner D endorses `i_permission_epoch`, Owner I endorses D fields, or `d_issuer_id == i_issuer_id`) | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`; cross-authority endorsement forbidden |

## 9. Verification boundary

| Verification | Evidence required | Status |
|---|---|---|
| JCS UTF-16 ordering and D/I digest | VM-computed bytes and SHA-256 plus independent language implementations | `NOT RUN` cross-language conformance |
| Signature, key rotation, trust-root continuity | Positive and negative verifier vectors V1–V14 | `NOT RUN` — `rust-impl-out-of-scope` |
| Durable nonce atomicity and retention | Crash/replay fault-injection records V5/V12 | `NOT RUN` — architecture specification only |
| Offline revocation convergence | Partition, gap, replay, and high-water reconciliation evidence | `NOT RUN` — no runtime claim |

No Rust implementation, persisted registry, signing service, nonce store, or live key-rotation enforcement is claimed to exist as a result of this document.
