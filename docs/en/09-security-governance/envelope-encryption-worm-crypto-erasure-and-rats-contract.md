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

- Source specification: [Canonical root contract](../../../09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md)
- Source revision: 7b37578b2c7489c599be3850c37c09d364c3dabd
- Chinese counterpart: [三层信封加密、WORM/Litestream 密码学擦除、L0–L3 密态检索与 TEE RATS 远程证明契约](../../zh-CN/09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Normative Contract for Issue `#3333` / `SEC12-05`; binds only to `I-13`, `I-20`, and `GOV-DOC-001`/`GOV-DOC-002`; does not introduce `I-25`).

## 1. Zero-Collision Scope and Trust Root

This standalone normative contract advances `ADR-TEC-010` without modifying concurrent hot files (`ADR-TEC-010.{md,en.md}`, `ADR-TEC-002.{md,en.md}`, `forget-retention-backup-and-erasure-policy.md`, `storage-physical-consistency-contract.md` deferred for mechanical folding). Deployments MUST enforce `tombstone_retention_ttl > max_backup_retention_ttl + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl >= dek_rup_grace_ttl`, and sign all control-plane artifacts under `AIMBA-TRUST-CHAIN` (RFC 8785 JCS + `Ed25519 | EcdsaP256Fixed` raw 64-byte encoding; ASN.1 DER rejected with `NON_CANONICAL_SIGNATURE_ENCODING`).

## 2. Three-Tier Envelope Encryption and WORM Cryptographic Erasure

- **Key Hierarchy (NIST SP 800-57 Rev. 5 §5.2)**: Encryption and signing keys are strictly separated (`KEY_PURPOSE_VIOLATION`). `L0 Root KMK` (FIPS 140-3 L3 HSM / Secure Enclave / TPM 2.0, non-exportable) → `L1 Tenant KEK` (`OUP <= 365d`) → `L2 Epoch/Subject DEK` (`AES-256-GCM` / `XChaCha20-Poly1305`; `max_encrypt_ops <= 2^30`, `max_bytes <= 32 GiB`, `max_oup_age <= 30d` / `<= 7d` high-sensitivity; exhaustion returns `DEK_OUP_EXHAUSTED` and advances `crypto_epoch`).
- **Canonical AAD (`EnvelopeCiphertextHeader`)**: D1, D4, D5 Blob, and Litestream LTX/WAL segments MUST bind `JCS({tenant_id, partition_id, object_kind, object_id, crypto_epoch, dek_id, key_version})`; mismatch fails with `AEAD_AUTH_FAILED`.
- **WORM Split & `KeyDestructionReceipt`**: Per-subject/per-memory DEK or tenant KEK destruction with a signed `KeyDestructionReceipt` (`erasure_standard: "NIST-SP-800-88-Rev2-CE"`, `zero_escrow_attested: true`) enables `PhysicalErasureComplete`. Shared `partition_epoch` DEKs covering live memories MUST remain `ApprovedRetentionException` until physical expiry.

## 3. L0–L3 Encrypted Retrieval, RATS Protocol, and Verification Gates (`K-01`–`K-08`)

- **Retrieval Tiers**: `L0` (local plaintext, banned in multi-tenant cloud), `L1` (payload envelope encryption), `L2` (Approximate DCPE, `1.05x–1.3x` latency, `1%–5%` recall drop, distance-ordering leakage disclosed), `L3` (Intel TDX / AMD SEV-SNP TEE, `1.1x–1.5x` latency, lossless recall; pure ORAM/HE rejected as default).
- **RATS Background-Check (`RatsAttestationResult`, `ttl_seconds <= 300`)**: Binds 32-byte `challenge_nonce` (`<= 60s`) and ephemeral `X25519`/`P-256` key into `REPORTDATA`/`REPORT_DATA`; KMS requires `debug_disabled == true`, non-`Revoked`/non-`OutOfDate` TCB, and allowlisted measurements, releasing keys only via HPKE (RFC 9180).
- **Gates `K-01`–`K-08`**: Reject cross-tenant ciphertext substitution (`K-01`), DEK OUP overflow (`K-02`), key purpose misuse or ASN.1 DER (`K-03`), shared-DEK WORM `PhysicalErasureComplete` claims (`K-04`), debug/revoked/replayed/mismatched RATS quotes (`K-05`/`K-06`), and 4-term TTL or `bilingual_counterpart: null` violations (`K-07`/`K-08`).
