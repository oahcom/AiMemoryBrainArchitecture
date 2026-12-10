---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Security & Governance); Co-sign: Owner D (Memory Brain)"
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
        - "Issue #3220 A1: D/I authority proof envelope and key rotation contract (atomic split from PR #3243)"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Non-canonical English mirror of candidate #3220 A1 contract; zero physical implementation bindings."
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
    canonical_scope: "security-governance/di-authority-proof-envelope-and-key-rotation-contract bilingual mirror"
    canonical_scope_id: "security-governance/di-authority-proof-envelope-and-key-rotation-contract"
    canonical_scope_keywords:
      - issuer
      - jcs
      - key-rotation
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md"
---

# D/I Authority Proof Envelope and Key Rotation Contract (#3220 A1)

- Source: [Root D/I Authority Proof Envelope and Key Rotation Contract](../../../09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md)
- Source revision: bda0886e564607f4b32ce3f1a29f0afe6cc806f0

> **Contract Status:** Candidate pure-architecture specification (`Draft`, `Unverified`, `Non-Canonical`, `Informative`); Owner D/I ratification pending. External runtime implementation and cross-language verification remain out of scope (`NOT RUN`).

## 1. Purpose and Logical Contract Gap Boundary

Issue `#3220` A1 defines the cross-process cryptographic authority-proof boundary between Owner D (`d_fence_generation`, `d_commit_cursor`) and Owner I (`i_permission_epoch`). Storage-local cursor mutation, local `MAX+1` self-issuance of D generations, local watermark reads, in-memory-only issuer registries, non-serializable local authorization tokens, and local HMAC restore anchors are insufficient as cross-process authority proofs. Local `MAX+1` self-issuance MUST be retired; Storage MUST consume authenticated D-issued generations and I-issued permission epochs.

## 2. Cross-Process Signed Proof Envelope & Dual-Authority Composition

Wire proofs MUST reuse the signed-payload framing (`principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope`):
`AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload`

- **Canonicalization:** `hdr` and `payload` are UTF-8 **RFC 8785 (JCS)** byte strings using UTF-16 code-unit lexicographic key ordering (aligning with `#3146`). Implementations MUST NOT substitute locale sorting, Unicode scalar-value sorting, or whitespace-preserving JSON.
- **Dual-Authority Independence:** Owner D (`d_fence_generation`, `d_commit_cursor`) and Owner I (`i_permission_epoch`) MUST hold distinct issuer identities (`d_issuer_id != i_issuer_id`) and independent keys (`d_kid`, `i_kid`); a single issuer MUST NOT endorse both domains. Both `signatures.owner_d` and `signatures.owner_i` MUST independently sign the exact same canonical JCS `payload` bytes with their own JCS `protected` header (`authority_domain`, `issuer_id`, `kid`, `alg`, `endorsed_fields`). Missing, expired, revoked, or cross-domain substituted signatures MUST fail closed (`AUTHORIZATION_INDETERMINATE`).
- **Exact `uint64` Wire Encoding:** `d_fence_generation`, `i_permission_epoch`, and `d_commit_cursor` MUST be encoded as JSON strings matching `^(0|[1-9][0-9]*)$` within `0..=18446744073709551615` (checked base-10 conversion; avoiding RFC 8785 §3.1 `2^53 - 1` precision loss). Implementations MUST reject raw JSON numbers, leading zeroes (except `"0"`), signs, whitespace, decimals, exponents, or overflow. Unknown authorization-affecting fields MUST be rejected.

## 3. Deterministic JCS Vectors (`NOT RUN` Cross-Language)

- **UTF-16 Ordering Discriminator:** `{"😀":2,"":1}` — `U+1F600` (`0xD83D 0xDE00`) sorts before `U+E000` (`0xE000`); scalar-value ordering is non-conformant.
- **Canonical D/I Proof Payloads (exact UTF-8 JCS bytes, no trailing newline) & Verified SHA-256:**
  - Baseline (`73 / 12 / 9`): `{"audience":"memory.write","d_commit_cursor":"73","d_fence_generation":"12","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9","nonce":"nonce-0000000000000001","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}` -> `86051430b9a17bf3ce4762658c7ab2022f9ec358698f31e8d51430910d931cb8`
  - `2^53 - 1` (`9007199254740991` on all three counters): `41348e842748e72f1ac184b5472988ddbb97cc84858143be43e8b816964017d5`
  - `2^53` (`9007199254740992` on all three counters): `d5c06d6d5dabfe75879fa530e8991f45d5c8088cb50bd784acafb56a53c2524e`
  - `2^64 - 1` (`18446744073709551615` on all three counters): `49d0407b6e0dad58888f7d824a088f5724d32b61c902b849ad4b688d450954ac`

## 4. Three Independent Monotonic Dimensions & Persistent Nonce Replay Protection

- **Orthogonal Dimensions:** `d_fence_generation` (D Forget Fence), `i_permission_epoch` (I permission/revocation), and `d_commit_cursor` (D commit order) MUST NOT be collapsed into a generic `epoch`, incremented together, or compared across domains.
- **Durable Nonce Deduplication:** Key is encoded as `0x01 || u8(tag) || u32_be(len(val)) || val_utf8` for tags `1..6`: `(d_issuer_id, i_issuer_id, principal_id, audience, action, nonce)` where `action` MUST be bound from the signed JCS `payload` (`payload.action`, or `payload.audience` when audience-scoped; never unauthenticated caller claims). Timestamps (`not_before`, `not_after`, `max_clock_skew`, `trusted_now`) are `uint64` UTC Unix seconds; acceptance MUST be atomically persisted before commit/disclosure linearization and retained until `trusted_now >= proof.not_after.checked_add(max_clock_skew)` (overflow MUST fail closed as `AUTHORIZATION_INDETERMINATE`); records MUST NOT be purged earlier. Replay hits, persistence errors, or uncertain ordering MUST fail closed (`AUTHORIZATION_INDETERMINATE`).

## 5. Key Rotation Grace Ruling, Time Bounds, Offline Revocation & Trust-Root Anti-Rollback

- **Phase 1 Key-Grace Ruling:** During rotation overlap, an unrevoked old key MAY verify historical archive/recovery replay only; it MUST NOT sign, issue, or authorize new live protected requests (active key + current `i_permission_epoch` mandatory). Revocation strictly overrides grace: a revoked key MUST be rejected immediately, and grace MUST NOT extend revoked permissions or bypass stale `i_permission_epoch`. This ruling is synchronized with `scope-and-revocation-policy.md` (§16–§17) and `principal-actor-and-authorization-contract.md` (Elements 3–4).
- **Time Bounds & Offline Revocation:** Require `uint64` UTC Unix seconds with `not_before < not_after`, finite `max_clock_skew`, and checked `uint64` time arithmetic (overflow fails closed as `AUTHORIZATION_INDETERMINATE`); exceeded skew or untrusted clock rollback MUST fail closed, and clock adjustment MUST NOT extend key/nonce windows. Disconnected verifiers MUST NOT authorize new protected requests from stale revocation state or grace keys; recovery requires authenticated continuous revocation high-water alignment (`POLICY_UNAVAILABLE` on gap/rollback).
- **Trust-Root Anti-Rollback:** `IssuerTrustRegistry` MUST carry a signed, monotonically increasing `trust_root_version` bound to the registry digest; consumers MUST reject lower versions, same-version digest forks, or unsigned jumps.

## 6. Machine-Checkable Boundary Matrix (`V1`–`V14`, Status: `NOT RUN`)

| Case | Scenario | Required Fail-Closed Outcome |
|---|---|---|
| `V1` / `V2` | Valid dual D+I signatures over shared JCS payload / forged signature | `UNBOUND -> VERIFIED` (single bound request) / `REJECTED` (`AUTHORIZATION_INDETERMINATE`) |
| `V3` / `V4` | Storage local `MAX+1` D generation / swapped or merged three dimensions | `REJECTED` (require D-signed generation; no numeric coercion across dimensions) |
| `V5` / `V12` | Replayed nonce tuple / durable nonce store unavailable before linearization | `REJECTED` (`AUTHORIZATION_INDETERMINATE`; zero protected side effect) |
| `V6` / `V7` / `V8` | Unrevoked grace key on live request / on historical replay / revoked key in grace | `REJECTED` (live) / `VERIFIED` (replay only) / `REJECTED` (revocation precedence) |
| `V9` / `V10` / `V11` | Bad time bounds or skew / offline revocation gap / `trust_root_version` rollback or fork | `REJECTED` (`AUTHORIZATION_INDETERMINATE` / `POLICY_UNAVAILABLE` / trust-root rollback denied) |
| `V13` / `V14` | Missing `owner_d` or `owner_i` signature / cross-authority substitution (`d_issuer_id == i_issuer_id`) | `REJECTED` (`AUTHORIZATION_INDETERMINATE`; both independent D and I signatures mandatory) |
