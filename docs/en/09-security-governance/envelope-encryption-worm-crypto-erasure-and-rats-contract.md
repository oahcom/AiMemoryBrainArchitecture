---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3333 (SEC12-05): English mirror of envelope encryption, WORM cryptographic erasure, L0-L3 retrieval, and TEE RATS contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3333 (SEC12-05); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "Three-tier envelope encryption (KMK/KEK/DEK), WORM/Litestream cryptographic erasure with KeyDestructionReceipt, L0-L3 encrypted retrieval, and RFC 9334 TEE RATS remote attestation"
    canonical_scope_id: "security-governance/envelope-encryption-worm-crypto-erasure-rats"
    canonical_scope_keywords:
      - "security-governance"
      - "envelope-encryption"
      - "crypto-erasure"
      - "rats-attestation"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md"
  steward: "Owner I (Lead Security Governance), Owner D (D1/D4/D5 & Litestream Client Envelope Encryption), Owner F (L2/L3 Retrieval & TEE Node Integration)"
---

# Three-Tier Envelope Encryption, WORM/Litestream Cryptographic Erasure, L0–L3 Encrypted Retrieval, and TEE RATS Attestation Contract (`SEC12-05`)

- Source: [Normative Root Specification](../../../09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md)
- Source revision: 00ca2f5ece9974d8e0d21a63d11eb2b456a46742
- Chinese counterpart: [三层信封加密、WORM/Litestream 密码学擦除、L0–L3 密态检索与 TEE RATS 远程证明契约](../../zh-CN/09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Normative Contract for Issue `#3333` / `SEC12-05`)
> **Authority & Invariants**: Advances `ADR-TEC-010` from `CANDIDATE` to an engineering-actionable Pure-Arch contract coordinated with `ADR-TEC-002`, `SEC12-01`, `SEC12-02`, and `SEC9-06`. Strictly binds to existing canonical invariants `I-13` and `I-20` plus `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce any new canonical invariant (anti-rollback and anti-resurrection remain governed under `I-20` and `ADR-TEC-010`).

## 1. Zero-Collision Scope and Deferred Upstream Folding

To maintain zero file collision with concurrent release-train PRs, this standalone contract is normative immediately; mechanical upstream folding into `13-engineering-decisions/adr/ADR-TEC-010.{md,en.md}`, `13-engineering-decisions/adr/ADR-TEC-002.{md,en.md}` (including restoring non-null `bilingual_counterpart` metadata), `09-security-governance/forget-retention-backup-and-erasure-policy.md` (§8/§10/§17), and `10-storage-consistency/storage-physical-consistency-contract.md` (§6.3) is explicitly deferred until active PRs settle.

## 2. Unified Anti-Resurrection Inequality and Trust Root (`AIMBA-TRUST-CHAIN`)

1. **Four-Term TTL Inequality (unified with `SEC12-01`; `Pending Joint D/I Ratification`)**: Per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 and `09-security-governance/forget-anti-rollback-recovery-addendum.md` §3, the proposed joint D/I anti-resurrection retention inequality (`tombstone_retention_ttl > max_backup_retention_ttl + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl >= dek_rup_grace_ttl`) remains **Pending Joint D/I Ratification** (not an approved normative requirement until both Owners D and I explicitly ratify it); upon bilateral ratification, any configuration violating either bound is fail-closed rejected at admission.
2. **Single Runtime Signing Root**: All encryption, key-destruction, and attestation control-plane artifacts MUST reuse `AIMBA-TRUST-CHAIN`: RFC 8785 JCS canonicalization plus `Ed25519` or `EcdsaP256Fixed` fixed 64-byte raw `(r || s)` signatures. ASN.1 DER signatures are strictly forbidden (`NON_CANONICAL_SIGNATURE_ENCODING`).

## 3. Three-Tier Envelope Encryption Hierarchy (NIST SP 800-57 Rev. 5 §5.2)

Encryption keys and signing keys MUST be strictly separated; cross-purpose use MUST fail closed with `KEY_PURPOSE_VIOLATION`.

| Tier | Key Role | Custody & Hard Usage Bounds |
|---|---|---|
| `L0 Root KMK` | Root Key Management Key | FIPS 140-3 Level 3 HSM / Secure Enclave / TPM 2.0; strictly non-exportable |
| `L1 Tenant KEK` | Tenant Key Encryption Key | Wraps `L2` DEKs per tenant; originator usage period `OUP <= 365d` |
| `L2 Epoch/Subject DEK` | Data Encryption Key | `AES-256-GCM` or `XChaCha20-Poly1305`; `max_encrypt_ops <= 2^30`, `max_bytes <= 32 GiB`, `max_oup_age <= 30d` (`<= 7d` high-sensitivity); exhaustion returns `DEK_OUP_EXHAUSTED` and forces `crypto_epoch` advancement |

- **Client-Side Envelope & Canonical AAD (`EnvelopeCiphertextHeader`)**: Before writing D1, D4, D5 Blob payloads or uploading continuous PITR archive segments to WORM/object storage, clients MUST encrypt with an `L2` DEK and bind canonical AAD `JCS({tenant_id, partition_id, object_kind, object_id, crypto_epoch, dek_id, key_version})`. Any ciphertext/header substitution across tenants or objects MUST fail with `AEAD_AUTH_FAILED`.

## 4. WORM / Litestream Cryptographic Erasure Split and `KeyDestructionReceipt`

- **Eligible for `PhysicalErasureComplete`**: Only when a per-subject or per-memory DEK (or whole-tenant KEK) is irreversibly destroyed and backed by a signed `KeyDestructionReceipt` (`schema_version: "aimba.sec12-05.key-destruction-receipt/1.0.0"`, `erasure_standard: "NIST-SP-800-88-Rev2-CE"`, `zero_escrow_attested: true`, `crypto_epoch`, `destroyed_key_id`, `destroyed_at`, `witness_ref`, `signature_alg: Ed25519 | EcdsaP256Fixed`) may CEV promote WORM backup erasure to `PhysicalErasureComplete`.
- **Shared-DEK Prohibition**: WORM backups encrypted under a shared `partition_epoch` DEK that still protects live memories MUST NOT claim `PhysicalErasureComplete`; they MUST remain `ApprovedRetentionException` until WORM retention expiry and physical deletion.

## 5. Four-Tier Encrypted Retrieval (`L0–L3`) and RFC 9334 RATS Attestation

| Profile | Mechanism | Quantitative Envelope & Security Disclosure |
|---|---|---|
| `L0` | Controlled local plaintext | Prohibited for multi-tenant cloud deployments |
| `L1` | Payload/body envelope encryption | Content protected at rest; index/metadata leakage explicitly disclosed |
| `L2` | Approximate DCPE encrypted index | Latency `1.05x–1.3x`, recall drop `1%–5%`; distance-ordering leakage explicitly disclosed |
| `L3` | Hardware TEE (`Intel TDX` DCAP Quote / `AMD SEV-SNP` Firmware ABI) | Latency `1.1x–1.5x`, lossless recall; pure ORAM/HE explicitly rejected as default path |

- **RFC 9334 RATS Background-Check Protocol (`RatsAttestationResult`, `ttl_seconds <= 300`)**: Verifier issues a 32-byte `challenge_nonce` (freshness `<= 60s`). The TEE binds `challenge_nonce` and its ephemeral public key (`X25519` or `P-256`) into hardware `REPORTDATA` / `REPORT_DATA`. KMS MUST verify `debug_disabled == true`, `tcb_status` not `Revoked` or `OutOfDate`, and allowlisted measurements before encapsulating keys via HPKE (RFC 9180) to the attested ephemeral key.

## 6. Falsifiable Red-Team and CI Verification Gates (`K-01`–`K-08`)

1. **`K-01` (Ciphertext Substitution)**: Substituting tenant A ciphertext/`wrapped_dek` into tenant B MUST return `AEAD_AUTH_FAILED`.
2. **`K-02` (DEK OUP Exhaustion)**: Exceeding `2^30` ops or `32 GiB` on one DEK MUST return `DEK_OUP_EXHAUSTED` and force `crypto_epoch` increment.
3. **`K-03` (Purpose Misuse & DER Rejection)**: Using an encryption key to sign or submitting ASN.1 DER signatures MUST return `KEY_PURPOSE_VIOLATION` / `NON_CANONICAL_SIGNATURE_ENCODING`.
4. **`K-04` (WORM False Physical Erasure)**: Attempting `PhysicalErasureComplete` on an active shared `partition_epoch` DEK MUST fail closed and retain `ApprovedRetentionException`.
5. **`K-05`/`K-06` (RATS Debug/TCB/Replay Denial)**: `debug_disabled == false`, `tcb_status == Revoked`, replayed `challenge_nonce`, or `REPORTDATA` mismatch MUST cause KMS fail-closed key denial.
6. **`K-07`/`K-08` (TTL Inequality & Bilingual Parity)**: Violating the 4-term TTL inequality or leaving `ADR-TEC-010`/`ADR-TEC-002` `bilingual_counterpart` as `null` once folded MUST fail CI (`GOV-DOC-001`/`GOV-DOC-002`).
