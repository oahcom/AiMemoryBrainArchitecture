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
        - "Issue #3333 (SEC12-05)：三层信封加密、WORM/Litestream 密码学擦除、L0-L3 密态检索与 TEE RATS 远程证明契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3333（SEC12-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "三层信封加密（KMK/KEK/DEK）、WORM/Litestream 密码学擦除与 KeyDestructionReceipt、L0-L3 密态检索与 RFC 9334 TEE RATS 远程证明"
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
    en: "docs/en/09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md"
    zh-CN: null
  steward: "Owner I（安全治理主责）、Owner D（D1/D4/D5 与 Litestream 客户端信封加密）、Owner F（L2/L3 检索与 TEE 节点集成）"
---

# 三层信封加密、WORM/Litestream 密码学擦除、L0–L3 密态检索与 TEE RATS 远程证明契约（`SEC12-05`）

- 源规范：[根级完整规范文档](../../../09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md)
- 源文件版本：7b37578b2c7489c599be3850c37c09d364c3dabd
- 英文对应：[Three-Tier Envelope Encryption, WORM/Litestream Cryptographic Erasure, L0–L3 Encrypted Retrieval, and TEE RATS Attestation Contract](../../en/09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3333` / `SEC12-05` 的 Pure-Arch 规范契约；严格绑定既有 `I-13`、`I-20` 与 `GOV-DOC-001`/`GOV-DOC-002`，严禁新增 `I-25`）。

## 1. 零碰撞范围与统一信任根

本独立规范契约将 `ADR-TEC-010` 收口为工程可落地规范，避免与并发热点 PR 碰撞（`ADR-TEC-010.{md,en.md}`、`ADR-TEC-002.{md,en.md}` 含 `bilingual_counterpart` 修复、`forget-retention-backup-and-erasure-policy.md` 及 `storage-physical-consistency-contract.md` 的上游机械回填延后执行）。全部署强制满足四元防复活不等式 `tombstone_retention_ttl > max_backup_retention_ttl + max_offline_witness_sync_lease_ms` 且 `max_backup_retention_ttl >= dek_rup_grace_ttl`；全部控制面制品统一采用 `AIMBA-TRUST-CHAIN`（RFC 8785 JCS + `Ed25519 | EcdsaP256Fixed` 固定 64 字节编码，拒绝 ASN.1 DER 并返回 `NON_CANONICAL_SIGNATURE_ENCODING`）。

## 2. 三层信封加密与 WORM 密码学擦除分流

- **密钥体系（NIST SP 800-57 Rev. 5 §5.2）**：严格分离加密与签名用途（混用返回 `KEY_PURPOSE_VIOLATION`）。`L0 Root KMK`（FIPS 140-3 L3 HSM / Secure Enclave / TPM 2.0，永不导出）→ `L1 Tenant KEK`（`OUP <= 365d`）→ `L2 Epoch/Subject DEK`（`AES-256-GCM` / `XChaCha20-Poly1305`；硬上限 `max_encrypt_ops <= 2^30`、`max_bytes <= 32 GiB`、`max_oup_age <= 30d` / 高敏 `<= 7d`，超限返回 `DEK_OUP_EXHAUSTED` 并推进 `crypto_epoch`）。
- **规范化 AAD（`EnvelopeCiphertextHeader`）**：D1、D4、D5 Blob 与 Litestream LTX/WAL 归档段上传前须完成客户端加密并绑定 `JCS({tenant_id, partition_id, object_kind, object_id, crypto_epoch, dek_id, key_version})`，密文替换必须返回 `AEAD_AUTH_FAILED`。
- **WORM 分流与 `KeyDestructionReceipt`**：仅当按主体/单条记忆 DEK 或整租户 KEK 销毁并出具签名 `KeyDestructionReceipt`（`erasure_standard: "NIST-SP-800-88-Rev2-CE"`、`zero_escrow_attested: true`）时允许晋升 `PhysicalErasureComplete`；共享 `partition_epoch` DEK 且含存活记忆的 WORM 备份严禁宣称物理擦除，必须保持 `ApprovedRetentionException` 直至到期物理删除。

## 3. L0–L3 密态检索、RATS 协议与验收门禁（`K-01`–`K-08`）

- **密态检索分级**：`L0`（本地明文，禁用于云多租户）、`L1`（正文信封加密）、`L2`（Approximate DCPE，延迟 `1.05x–1.3x`，Recall 降 `1%–5%`，显式披露距离顺序泄露）、`L3`（Intel TDX / AMD SEV-SNP TEE，延迟 `1.1x–1.5x`，无损召回；显式否决纯 ORAM/HE 为默认路径）。
- **RATS Background-Check（`RatsAttestationResult`，`ttl_seconds <= 300`）**：将 32 字节 `challenge_nonce`（`<= 60s`）与 Enclave 临时公钥（`X25519`/`P-256`）绑定至硬件 `REPORTDATA`/`REPORT_DATA`；KMS 强检 `debug_disabled == true`、TCB 非 `Revoked`/`OutOfDate` 与度量白名单后，仅以 HPKE（RFC 9180）封装下发密钥。
- **门禁 `K-01`–`K-08`**：强制拦截跨租户密文替换（`K-01`）、DEK 轮换越界（`K-02`）、密钥用途混用/ASN.1 DER（`K-03`）、共享 DEK 伪造物理擦除（`K-04`）、调试态/吊销 TCB/重放 nonce/绑定失配 RATS 证明（`K-05`/`K-06`）以及四元 TTL 越界或双语元数据缺失（`K-07`/`K-08`）。
