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
- 源文件版本：00ca2f5ece9974d8e0d21a63d11eb2b456a46742
- 英文对应：[Three-Tier Envelope Encryption, WORM/Litestream Cryptographic Erasure, L0–L3 Encrypted Retrieval, and TEE RATS Attestation Contract](../../en/09-security-governance/envelope-encryption-worm-crypto-erasure-and-rats-contract.md)

> **状态**：`Under-Review` / `Unverified`（面向 Issue `#3333` / `SEC12-05` 的纯架构规范契约）
> **权威与不变量**：将 `ADR-TEC-010` 从 `CANDIDATE` 推进为工程可落地纯架构契约，协同 `ADR-TEC-002`、`SEC12-01`、`SEC12-02`、`SEC9-06`；严格绑定既有不变量 `I-13`、`I-20` 及 `GOV-DOC-001`/`GOV-DOC-002`，不引入新增规范不变量。

## 1. 零碰撞范围与上游折回边界
本独立规范立即生效；为避免与并发 PR 碰撞，`13-engineering-decisions/adr/ADR-TEC-010.{md,en.md}`、`13-engineering-decisions/adr/ADR-TEC-002.{md,en.md}`（含恢复非空 `bilingual_counterpart`）、`09-security-governance/forget-retention-backup-and-erasure-policy.md`（§8/§10/§17）与 `10-storage-consistency/storage-physical-consistency-contract.md`（§6.3）的机械折回延后执行。

## 2. 统一防复活不等式与信任根（`AIMBA-TRUST-CHAIN`）
1. **四元 TTL 不等式（对齐 `SEC12-01`；`Pending Joint D/I Ratification`）**：依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 与 `09-security-governance/forget-anti-rollback-recovery-addendum.md` §3，拟议的 D/I 联合防复活保留期不等式（`tombstone_retention_ttl > max_backup_retention_ttl + max_offline_witness_sync_lease_ms` 且 `max_backup_retention_ttl >= dek_rup_grace_ttl`）仍处于 **Pending Joint D/I Ratification**（在 Owner D 与 Owner I 显式联合批准前不构成已批准规范要求）；获双方批准后，违背任一边界的配置在准入时 fail-closed 拒绝。
2. **单一运行态签名根**：全部加密、密钥销毁与远程证明控制面制品必须（MUST）复用 `AIMBA-TRUST-CHAIN`（RFC 8785 JCS + `Ed25519` 或 `EcdsaP256Fixed` 64 字节原始 `(r || s)`），严禁 ASN.1 DER（`NON_CANONICAL_SIGNATURE_ENCODING`）。

## 3. 三层信封加密体系（NIST SP 800-57 Rev. 5 §5.2）
加密密钥与签名密钥必须（MUST）严格用途分离；混用必须（MUST）失败封闭并返回 `KEY_PURPOSE_VIOLATION`。
- `L0 Root KMK`：FIPS 140-3 L3 HSM / Secure Enclave / TPM 2.0，永不导出；`L1 Tenant KEK`：按租户封装 `L2` DEK，`OUP <= 365d`；`L2 Epoch/Subject DEK`：`AES-256-GCM` 或 `XChaCha20-Poly1305`，`max_encrypt_ops <= 2^30`、`max_bytes <= 32 GiB`、`max_oup_age <= 30d`（高敏 `<= 7d`），耗尽返回 `DEK_OUP_EXHAUSTED` 并推进 `crypto_epoch`。
- **客户端信封与规范 AAD（`EnvelopeCiphertextHeader`）**：写入 D1/D4/D5 Blob 或上传 PITR 归档段前，客户端必须（MUST）使用 `L2` DEK 加密并绑定 `JCS({tenant_id, partition_id, object_kind, object_id, crypto_epoch, dek_id, key_version})`；跨租户/跨对象替换密文或头部必须（MUST）返回 `AEAD_AUTH_FAILED`。

## 4. WORM / Litestream 密码学擦除分流与 `KeyDestructionReceipt`
- **准许 `PhysicalErasureComplete`**：仅当按主体/记忆 DEK（或整租户 KEK）不可逆销毁并附带签名 `KeyDestructionReceipt`（`schema_version: "aimba.sec12-05.key-destruction-receipt/1.0.0"`、`erasure_standard: "NIST-SP-800-88-Rev2-CE"`、`zero_escrow_attested: true`、`crypto_epoch`、`destroyed_key_id`、`destroyed_at`、`witness_ref`、`signature_alg: Ed25519 | EcdsaP256Fixed`）时，CEV 方可将 WORM 备份擦除晋升为 `PhysicalErasureComplete`。
- **共享 DEK 禁令**：仍保护存活记忆的共享 `partition_epoch` DEK 所加密的 WORM 备份严禁（MUST NOT）宣称 `PhysicalErasureComplete`；在 WORM 保留期到期并物理删除前必须（MUST）保持 `ApprovedRetentionException`。

## 5. 四级密态检索（`L0–L3`）与 RFC 9334 RATS 远程证明
- `L0`（受控本地明文，禁用于多租户云部署）、`L1`（载荷信封加密，显式披露索引/元数据泄露）、`L2`（近似 DCPE 加密索引，延迟 `1.05x–1.3x`、Recall 降 `1%–5%`，显式披露距离序泄露）、`L3`（`Intel TDX` DCAP Quote / `AMD SEV-SNP` 硬件 TEE，延迟 `1.1x–1.5x`、无损召回；显式否决纯 ORAM/HE 作为默认路径）。
- **RFC 9334 RATS Background-Check（`RatsAttestationResult`，`ttl_seconds <= 300`）**：验证器签发 32 字节 `challenge_nonce`（新鲜度 `<= 60s`）；TEE 将 `challenge_nonce` 与临时公钥（`X25519`/`P-256`）绑定至硬件 `REPORTDATA`/`REPORT_DATA`；KMS 必须（MUST）校验 `debug_disabled == true`、`tcb_status` 非 `Revoked`/`OutOfDate` 及度量白名单后，方可通过 HPKE（RFC 9180）封装下发密钥。

## 6. 可证伪红队与 CI 门禁（`K-01`–`K-08`）
1. **`K-01`（密文替换）**：租户 A 密文/`wrapped_dek` 替换至租户 B 必须（MUST）返回 `AEAD_AUTH_FAILED`。
2. **`K-02`（DEK OUP 耗尽）**：单 DEK 超 `2^30` 次操作或 `32 GiB` 必须（MUST）返回 `DEK_OUP_EXHAUSTED` 并强制递增 `crypto_epoch`。
3. **`K-03`（用途混用与 DER 拒绝）**：加密密钥用于签名或提交 ASN.1 DER 签名必须（MUST）返回 `KEY_PURPOSE_VIOLATION` / `NON_CANONICAL_SIGNATURE_ENCODING`。
4. **`K-04`（WORM 伪造物理擦除）**：对活跃共享 `partition_epoch` DEK 尝试 `PhysicalErasureComplete` 必须（MUST）失败封闭并保持 `ApprovedRetentionException`。
5. **`K-05`/`K-06`（RATS 拒绝）**：`debug_disabled == false`、`tcb_status == Revoked`、重放 `challenge_nonce` 或 `REPORTDATA` 失配必须（MUST）导致 KMS 失败封闭拒发密钥。
6. **`K-07`/`K-08`（TTL 不等式与双语对等）**：违背四元 TTL 不等式或折回后仍留 `ADR-TEC-010`/`ADR-TEC-002` 的 `bilingual_counterpart: null` 必须（MUST）令 CI 失败（`GOV-DOC-001`/`GOV-DOC-002`）。
