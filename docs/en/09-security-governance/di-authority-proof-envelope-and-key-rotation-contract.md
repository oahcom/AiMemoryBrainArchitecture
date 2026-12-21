---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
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
- Source revision: 24e79e474c6ab1aa1a7679d00c8db26fc6f7c387

> **Contract Status:** Candidate pure-architecture specification (`Draft`, `Unverified`, `Non-Canonical`, `Informative`); Owner D/I ratification pending. External runtime implementation and cross-language verification remain out of scope (`NOT RUN`).

## 1. Purpose and Logical Contract Gap Boundary

Issue `#3220` A1 defines the cross-process cryptographic authority-proof boundary between Owner D (`d_fence_generation`, `d_commit_cursor`) and Owner I (`i_permission_epoch`). Storage-local cursor mutation, local `MAX+1` self-issuance of D generations, local watermark reads, in-memory-only issuer registries, non-serializable local authorization tokens, and local HMAC restore anchors are insufficient as cross-process authority proofs. Local `MAX+1` self-issuance MUST be retired; Storage MUST consume authenticated D-issued generations and I-issued permission epochs.

## 2. Cross-Process Signed Proof Envelope & Dual-Authority Composition

Wire proofs MUST reuse the signed-payload framing (`principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope`):
`AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload`

- **SSOT-2 Layered Envelope & Normalization Arbitration (`Issue #4243`):** `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload` is the sole normative signing-input frame for all Layer A `AIMBA-TRUST-CHAIN` (`v: 1`) envelopes (D/I authority proofs, `SEC20-06` privileged write admission—superseding `0x2E` dot-separated framing—and `SEC12-02` `GlobalCompletionEnvelope_v2`), strictly disjoint from Layer B DSSE PAE + in-toto `Statement/v1` Forget attestations (`SEC13-04`; cross-envelope substitution MUST fail closed). Implicit Unicode normalization (NFC/NFD/NFKC/NFKD) is strictly prohibited on all signing inputs; raw BOM-free UTF-8 code points MUST be preserved verbatim.
- **Canonicalization:** `hdr` and `payload` are UTF-8 **RFC 8785 (JCS)** byte strings using UTF-16 code-unit lexicographic key ordering (aligning with `#3146`). Implementations MUST NOT substitute locale sorting, Unicode scalar-value sorting, or whitespace-preserving JSON.
- **Composite Wire Envelope Schema (Dual-Authority Profile of Canonical Envelope):** This contract defines the normative dual-signature specialization of `principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope` (item 6). The outer JSON object MUST contain strictly `{"payload": <base64url_no_pad(payload_bytes)>, "signatures": {"owner_d": {"protected": <base64url_no_pad(hdr_d)>, "signature": <base64url_no_pad(sig_d)>}, "owner_i": {"protected": <base64url_no_pad(hdr_i)>, "signature": <base64url_no_pad(sig_i)>}}}`. `payload` MUST be the unpadded canonical base64url encoding of `payload_bytes` (canonical UTF-8 RFC 8785 JCS bytes); each nested signature object (`owner_d`, `owner_i`) MUST contain strictly `protected` (unpadded canonical base64url encoding of canonical UTF-8 JCS header bytes `hdr_d` / `hdr_i`) and `signature` (unpadded canonical base64url encoding of the raw signature bytes), and MUST NOT carry a per-signature `payload` or any extra/unknown fields. Verifiers MUST decode the exact base64url bytes without re-serializing JSON and MUST fail closed (`AUTHORIZATION_INDETERMINATE`) on non-canonical base64url, duplicate keys, or unknown top-level/nested fields.
- **Dual-Authority Independence & Domain Binding:** Owner D (`d_fence_generation`, `d_commit_cursor`) and Owner I (`i_permission_epoch`) MUST hold distinct issuer identities (`d_issuer_id != i_issuer_id`) and independent keys (`d_kid`, `i_kid`); a single issuer MUST NOT endorse both domains. `signatures.owner_d` MUST resolve via `IssuerTrustRegistry` to `payload.d_issuer_id` (`authority_domain = "owner_d"`, `hdr_d.kid = d_kid`) and normatively endorses `d_fence_generation` and `d_commit_cursor`; `signatures.owner_i` MUST resolve via `IssuerTrustRegistry` to `payload.i_issuer_id` (`authority_domain = "owner_i"`, `hdr_i.kid = i_kid`) and normatively endorses `i_permission_epoch`. Both `signatures.owner_d` and `signatures.owner_i` MUST independently sign the exact same canonical JCS `payload` bytes using `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr_x)) || hdr_x || u64_be(len(payload)) || payload` with their own JCS `protected` header containing strictly `alg`, `kid`, `typ` (`"AIMBA-TRUST-CHAIN"`), and `v` (`1`) per `principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope`. Missing, expired, revoked, or cross-domain substituted signatures MUST fail closed (`AUTHORIZATION_INDETERMINATE`).
- **Exact `uint64` Wire Encoding & Mandatory Signed Temporal Bounds:** `d_fence_generation`, `i_permission_epoch`, `d_commit_cursor`, and mandatory signed temporal validity fields `not_before` and `not_after` (UTC Unix seconds inside the canonical JCS `payload`, with `not_before < not_after`; `max_clock_skew` and `trusted_now` are local verifier-configured/trusted parameters, never caller-supplied wire fields) MUST be encoded as JSON strings matching `^(0|[1-9][0-9]*)$` within `0..=18446744073709551615` (checked base-10 conversion; avoiding RFC 8785 §3.1 `2^53 - 1` precision loss). Missing or malformed `not_before`/`not_after`, raw JSON numbers, leading zeroes (except `"0"`), signs, whitespace, decimals, exponents, overflow, or unknown authorization-affecting fields MUST fail closed (`AUTHORIZATION_INDETERMINATE`).

## 3. Deterministic JCS Vectors & Dual-Signature Fixture (Cross-Language `NOT RUN`)

- **UTF-16 Ordering Discriminator:** `{"😀":2,"":1}` — `U+1F600` (`0xD83D 0xDE00`) sorts before `U+E000` (`0xE000`); scalar-value ordering is non-conformant.
- **Dual-Signature Signing-Input Construction:** Given `payload_bytes = base64url_no_pad_decode(envelope.payload)` and each signer's decoded header `hdr_d = base64url_no_pad_decode(envelope.signatures.owner_d.protected)` and `hdr_i = base64url_no_pad_decode(envelope.signatures.owner_i.protected)` (all verified as exact canonical UTF-8 RFC 8785 JCS bytes with no trailing newline, headers strictly `{alg, kid, typ: "AIMBA-TRUST-CHAIN", v: 1}`), the two independent signing inputs are:
  - `signing_input_d = AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr_d)) || hdr_d || u64_be(len(payload_bytes)) || payload_bytes`
  - `signing_input_i = AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr_i)) || hdr_i || u64_be(len(payload_bytes)) || payload_bytes`
- **Canonical D/I Proof Payloads (exact UTF-8 JCS `payload_bytes`, no trailing newline) & Verified SHA-256:**
  - Baseline (`73 / 12 / 9`, `not_before: "1797030000"`, `not_after: "1797033600"`, 415 bytes): `{"audience":"memory.write","d_commit_cursor":"73","d_fence_generation":"12","d_issuer_id":"issuer-owner-d","i_issuer_id":"issuer-owner-i","i_permission_epoch":"9","nonce":"nonce-0000000000000001","not_after":"1797033600","not_before":"1797030000","principal_id":"principal-42","scope_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","subject":"AIMBA-DI-AUTHORITY-PROOF","version":1}` -> `7a2a51cf184a34594c50d8d43f36c1f80d26aba95be5a3f55c5cbf55fd2af02e`
  - `2^53 - 1` (`9007199254740991` on all three counters, same `not_before`/`not_after`): `0b59c24391f4522fa5ee4428bfe864d4282b9591b582b588086d9f9738b78661`
  - `2^53` (`9007199254740992` on all three counters, same `not_before`/`not_after`): `bebff64a52aa23dd86a82807edfd820a1d0232084ba92c9b5ea9895dc677cd8e`
  - `2^64 - 1` (`18446744073709551615` on all three counters, same `not_before`/`not_after`): `b1dd153ee9e3f6efaefd9d4118be41e14e6335b4745ffb3a2cf7e8673d8d7c4c`
- **Deterministic Ed25519 Dual-Signature Composite Envelope Fixture (`V1` Reference Fixture; Python `cryptography` verified, cross-language `NOT RUN`):** Uses non-production RFC 8032 §7.1 test-only Ed25519 seeds (`owner_d` Test 1 seed `9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60`; `owner_i` Test 2 seed `4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb`) over the Baseline (`73 / 12 / 9`) `payload_bytes`:
  - `owner_d` test public key (`d-key-2026-01`, 32 bytes): hex `d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a` (`base64url_no_pad`: `11qYAYKxCrfVS_7TyWQHOg7hcvPapiMlrwIaaPcHURo`)
  - `owner_i` test public key (`i-key-2026-01`, 32 bytes): hex `3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c` (`base64url_no_pad`: `PUAXw-hDiVqStwqnTRt-vJyYLM8uxJaMwM1V8Sr0Zgw`)
  - `hdr_d` (71 bytes JCS): `{"alg":"Ed25519","kid":"d-key-2026-01","typ":"AIMBA-TRUST-CHAIN","v":1}` -> `protected`: `eyJhbGciOiJFZDI1NTE5Iiwia2lkIjoiZC1rZXktMjAyNi0wMSIsInR5cCI6IkFJTUJBLVRSVVNULUNIQUlOIiwidiI6MX0`
  - `hdr_i` (71 bytes JCS): `{"alg":"Ed25519","kid":"i-key-2026-01","typ":"AIMBA-TRUST-CHAIN","v":1}` -> `protected`: `eyJhbGciOiJFZDI1NTE5Iiwia2lkIjoiaS1rZXktMjAyNi0wMSIsInR5cCI6IkFJTUJBLVRSVVNULUNIQUlOIiwidiI6MX0`
  - `envelope.payload` (`base64url_no_pad(payload_bytes)`): `eyJhdWRpZW5jZSI6Im1lbW9yeS53cml0ZSIsImRfY29tbWl0X2N1cnNvciI6IjczIiwiZF9mZW5jZV9nZW5lcmF0aW9uIjoiMTIiLCJkX2lzc3Vlcl9pZCI6Imlzc3Vlci1vd25lci1kIiwiaV9pc3N1ZXJfaWQiOiJpc3N1ZXItb3duZXItaSIsImlfcGVybWlzc2lvbl9lcG9jaCI6IjkiLCJub25jZSI6Im5vbmNlLTAwMDAwMDAwMDAwMDAwMDEiLCJub3RfYWZ0ZXIiOiIxNzk3MDMzNjAwIiwibm90X2JlZm9yZSI6IjE3OTcwMzAwMDAiLCJwcmluY2lwYWxfaWQiOiJwcmluY2lwYWwtNDIiLCJzY29wZV9kaWdlc3QiOiJzaGEyNTY6YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYSIsInN1YmplY3QiOiJBSU1CQS1ESS1BVVRIT1JJVFktUFJPT0YiLCJ2ZXJzaW9uIjoxfQ`
  - `signing_input_d` (519 bytes) SHA-256: `ef6f1d7e9e0e5aa9b12e91eb05bfeb9ba781f07c46a173fcb91d7afd70c34baa` -> `signatures.owner_d.signature`: `WJZcmsV0zIYF2--RLgKTvfc8oV7mgHNUdWNiflQivXGBIMSIjyjJ0oI_30hjOPQSb7AmD-Jyy86RGk6pEzh3Cw`
  - `signing_input_i` (519 bytes) SHA-256: `4d4089c1216f64acabafac13ebbe83725fba3f6aa271abea43c1468915328491` -> `signatures.owner_i.signature`: `5a2tasuom9vKJ5toOsjyG3ifwn-YTBbAmLUsvYfGGfETH7dw9FvHETMIQmDC-terBNqKGDNt2mOZ92whm_JGCA`
  - Expected outcomes: both Ed25519 signatures verify (`V1`: `UNBOUND -> VERIFIED`); cross-key verification (`owner_d` key on `sig_i` or `owner_i` key on `sig_d`) and any single-byte mutation of `payload`, `protected`, or `signature` MUST fail (`V2`/`V14`: `REJECTED` / `AUTHORIZATION_INDETERMINATE`).

## 4. Three Independent Monotonic Dimensions & Persistent Nonce Replay Protection

- **Orthogonal Dimensions:** `d_fence_generation` (D Forget Fence), `i_permission_epoch` (I permission/revocation), and `d_commit_cursor` (D commit order) MUST NOT be collapsed into a generic `epoch`, incremented together, or compared across domains.
- **Durable Nonce Deduplication:** Key is encoded as `0x01 || u8(tag) || u32_be(len(val)) || val_utf8` for tags `1..6`: `(d_issuer_id, i_issuer_id, principal_id, audience, action, nonce)` where `action` MUST be bound from the signed JCS `payload` (`payload.action`, or `payload.audience` when audience-scoped; never unauthenticated caller claims). Timestamps (`not_before`, `not_after`, `max_clock_skew`, `trusted_now`) are `uint64` UTC Unix seconds; acceptance MUST be atomically persisted before commit/disclosure linearization and retained until `trusted_now >= proof.not_after.checked_add(max_clock_skew)` (overflow MUST fail closed as `AUTHORIZATION_INDETERMINATE`); records MUST NOT be purged earlier. Replay hits, persistence errors, or uncertain ordering MUST fail closed (`AUTHORIZATION_INDETERMINATE`).

## 5. Key Rotation Grace Ruling, Time Bounds, Offline Revocation & Trust-Root Anti-Rollback

- **Phase 1 Key-Grace Ruling (Online Live Authorization vs. Offline Historical Replay):**
  - **SSOT-2 Phase 1 Arbitration Anchor (`Issue #4243`):** This section freezes the sole Phase 1 `GRACE` policy, algorithm allowlist, and key-state enum across `09-security-governance`: (a) online live protected requests (`LIVE_CREDENTIAL`) MUST accept `ACTIVE` keys ONLY (plus current `i_permission_epoch`) and MUST reject `GRACE` (`V6` / `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`), `RETIRED`, and `REVOKED`—prior live-`GRACE` allowances in `SEC20-02` and `SEC14-01` are **SUPERSEDED**; (b) the sole Phase 1 asymmetric algorithm allowlist is strictly `{Ed25519, ECDSA-P256-SHA256}` (`Ed25519` default; aliases `{EdDSA, ES256, EcdsaP256Fixed}` and `PS256`/`RS256`/`none`/`MD5`/`SHA-1`/`RSA-PKCS1v15-SHA1`/`HS*` are forbidden/superseded); and (c) the sole Phase 1 key-state enum is strictly `{ACTIVE, GRACE, RETIRED, REVOKED}` (superseding `GRACE_VERIFY_ONLY` and `EMERGENCY_REVOKED`).
  - **Online live authorization** MUST strictly follow `principal-actor-and-authorization-contract.md` (Element 4): verifiers MUST require an active key plus current `i_permission_epoch` and MUST reject any credential expired or not yet valid relative to current `trusted_now`; an old/grace key MUST NOT sign, issue, or authorize new live protected requests.
  - **Offline read-only archive/recovery replay** is strictly separated from live authorization: any rotation overlap MUST have a registered start and end grace boundary, and entering `GRACE` MUST synchronously anchor an authenticated, anti-rollback-protected pre-GRACE independent Witness checkpoint (`audit-and-exception-governance.md` §1.1) explicitly binding `grace_entered_at_checkpoint_seq == checkpoint_payload.checkpoint_seq`, `grace_entered_at_ledger_sequence == checkpoint_payload.covered_ledger_sequence`, and `grace_entered_at_utc == checkpoint_payload.signed_at_utc` (`<= not_after`), and an unrevoked old key MAY verify historical archive/recovery replay ONLY when ALL four conditions hold: (1) verification occurs inside the registered rotation-overlap start/end grace boundary; (2) the historical operation timestamp is signed inside the archived record or proof envelope payload and cryptographically integrity-bound to that archived record (never an unauthenticated caller-supplied timestamp); (3) the credential's signed `not_before`/`not_after` validity interval covers that authenticated historical operation timestamp (within `[not_before, grace_entered_at_utc)`); and (4) independent Witness pre-GRACE existence proof (`audit-and-exception-governance.md` §1.1): the archived record or proof envelope is independently proven included in that authenticated pre-GRACE Witness checkpoint (or an earlier contiguous Witness checkpoint with `checkpoint_seq <= grace_entered_at_checkpoint_seq` and `sequence_number <= grace_entered_at_ledger_sequence` at/before `grace_entered_at_utc`), preventing an unrevoked `GRACE` key from backdating new historical records. Missing or unauthenticated historical timestamp binding, missing or post-cutover independent Witness pre-GRACE existence proof (including backdated `GRACE`-key records), an expired or not-yet-valid credential relative to the bound historical timestamp, or verification outside the registered grace boundary MUST fail closed (`AUTHORIZATION_INDETERMINATE`).
  - **Revocation precedence & forward-alignment scope:** Revocation strictly overrides grace: a revoked key MUST be rejected immediately, and grace MUST NOT extend revoked permissions or bypass stale `i_permission_epoch`. Normative forward-alignment notice: this contract freezes the live-vs-offline replay distinction, authenticated historical timestamp binding, and grace-boundary rules as a candidate specification; companion updates to baseline `scope-and-revocation-policy.md` (§16–§17) and `principal-actor-and-authorization-contract.md` (Elements 3–4) are aligned in the follow-up convergence PR (`#4212`).
- **Time Bounds & Offline Revocation:** Require `uint64` UTC Unix seconds with `not_before < not_after`, finite `max_clock_skew` satisfying the hard ceiling `0 < max_clock_skew <= 300` seconds (`300s` hard cap; provisional default baseline `30s` `[TO_VALIDATE]`), and checked `uint64` time arithmetic (`max_clock_skew == 0`, `> 300`, or overflow fails closed as `AUTHORIZATION_INDETERMINATE`); exceeded skew or untrusted clock rollback MUST fail closed, and clock adjustment MUST NOT extend key/nonce windows. Disconnected verifiers MUST NOT authorize new protected requests from stale revocation state or grace keys; recovery requires authenticated continuous revocation high-water alignment (`POLICY_UNAVAILABLE` on gap/rollback).
- **Trust-Root Anti-Rollback:** `IssuerTrustRegistry` MUST carry a signed, monotonically increasing `trust_root_version` bound to the registry digest; consumers MUST reject lower versions, same-version digest forks, or unsigned jumps. Consumers MUST maintain the highest authenticated `(trust_root_version, registry_digest)` high-water anchor in a rollback-resistant authority / independent trust boundary strictly outside the restored state's rollback domain (preventing joint snapshot-plus-high-water rollback), and MUST perform authenticated high-water reconciliation on startup, crash recovery, and state restoration before accepting any authority proof; missing, corrupted, unreadable, unauthenticated, lower-version, or forked high-water anchor state MUST fail closed (`POLICY_UNAVAILABLE`).

## 6. Machine-Checkable Boundary Matrix (`V1`–`V14`, Cross-Language Status: `NOT RUN`)

| Case | Precondition / Trigger | Required Fail-Closed Outcome |
|---|---|---|
| `V1` | Valid dual D+I Ed25519 signatures over shared JCS `payload` with strict `{alg,kid,typ,v}` headers (anchored to the §3 deterministic Ed25519 dual-signature composite envelope fixture) | `UNBOUND -> VERIFIED` (single bound request) |
| `V2` | Forged or tampered `owner_d` or `owner_i` signature | `REJECTED` (`AUTHORIZATION_INDETERMINATE`) |
| `V3` | Storage attempts local `MAX+1` self-issuance of `d_fence_generation` | `REJECTED` (require D-signed generation) |
| `V4` | Swapped, collapsed, or cross-compared `d_fence_generation` / `i_permission_epoch` / `d_commit_cursor` | `REJECTED` (no numeric coercion across dimensions) |
| `V5` | Replayed `(d_issuer_id, i_issuer_id, principal_id, audience, action, nonce)` tuple | `REJECTED` (`AUTHORIZATION_INDETERMINATE`) |
| `V6` | Unrevoked grace key presented on new live protected request | `REJECTED` (active key + current `i_permission_epoch` mandatory) |
| `V7` | Unrevoked grace key on offline read-only historical archive/recovery replay: (a) inside registered rotation-overlap start/end grace boundary with an authenticated, integrity-bound historical operation timestamp signed into the archive/envelope payload, covered by signed `not_before`/`not_after` within `[not_before, grace_entered_at_utc)`, AND backed by an independent Witness pre-GRACE existence proof (`audit-and-exception-governance.md` §1.1, `checkpoint_seq <= grace_entered_at_checkpoint_seq`, `sequence_number <= grace_entered_at_ledger_sequence`); vs. (b) missing/unauthenticated historical timestamp binding, missing/post-cutover independent Witness pre-GRACE existence proof (including backdated `GRACE`-key records), expired or not-yet-valid credential relative to the bound timestamp, verification outside the registered grace boundary, or presented on live authorization | (a) `VERIFIED` (offline historical replay only); (b) `REJECTED` (`AUTHORIZATION_INDETERMINATE`) |
| `V8` | Revoked key still within rotation grace window | `REJECTED` (revocation strictly overrides grace) |
| `V9` | Invalid time bounds (`not_before >= not_after`), exceeded `max_clock_skew`, or `uint64` overflow | `REJECTED` (`AUTHORIZATION_INDETERMINATE`) |
| `V10` | Disconnected verifier with stale/gapped revocation state on live request | `REJECTED` (`POLICY_UNAVAILABLE`) |
| `V11` | Lower `trust_root_version`, same-version digest fork, unsigned jump, restart/recovery/restore or joint snapshot-plus-local-state rollback against the independent rollback-resistant high-water authority outside the restoration rollback domain, or missing/corrupted/unreadable/unauthenticated high-water anchor | `REJECTED` (`POLICY_UNAVAILABLE`; trust-root anti-rollback denied) |
| `V12` | Durable nonce store unavailable before commit/disclosure linearization | `REJECTED` (`AUTHORIZATION_INDETERMINATE`; zero protected side effect) |
| `V13` | Missing `owner_d` or `owner_i` signature | `REJECTED` (`AUTHORIZATION_INDETERMINATE`; both mandatory) |
| `V14` | Cross-authority substitution (`d_issuer_id == i_issuer_id` or shared key) | `REJECTED` (`AUTHORIZATION_INDETERMINATE`) |
