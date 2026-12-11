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
        - "Issue #3446 (SEC15-01 / ADR-TEC-010)：密码学擦除三级密钥分层、主体级 DEK 非派生与介质级举证契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3446（SEC15-01）的纯架构规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "密码学擦除三级密钥分层、主体级非派生 DEK、信封前置检查与介质级举证契约"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md"
    en: "docs/en/09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md"
    zh-CN: null
  steward: "Owner I（主责：安全与授权）、Owner D、Owner G、Owner F、Owner A"
---

- Source: [Normative source specification](../../../09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md)
- Source revision: 01529cf7a20d97ad4c7d284c4f2e876592cd7c24

# 密码学擦除三级密钥分层、主体级 DEK 非派生与介质级举证契约（SEC15-01）

## 1. 范围、权威性与零重叠边界
- **闭环目标**：本文件为 Stage 1 零碰撞规范契约，闭环 `ADR-TEC-010`（`SEC15-01`），建立三级密码学擦除密钥树、主体级 DEK 非派生铁律、信封加密前置检查与介质级 `CryptoErasureAttestation` 举证契约。
- **延后 Stage 2 回链**：合并后索引回链将对接 `09-security-governance/forget-retention-backup-and-erasure-policy.md`（保留与加密擦除章节）、`09-security-governance/forget-anti-rollback-recovery-addendum.md`（防回滚恢复章节）与 `13-engineering-decisions/decision-register.md`（`ADR-TEC-010`）。
- **零重叠边界**：不与 `#3382`（Phase 2 KMS 轮换/联邦）、`#3404`（Phase 1 签名密钥版本与宽限期）、`#3405`（备份擦除排期）及 `#3444`（向量/词法索引压缩）重叠。
- **法律保留域解耦（`SEC15-06`）**：在线记录使用本三级密钥树；进入 `SEC15-06` Track 2 `HOLD_QUARANTINED` 的记录 MUST 仅将最小合规证据切片重加密转入物理/逻辑隔离的 `kms-legal-hold-isolated` 域，解除保留后独立销毁。
- **责任人**：**Owner I**（主责）；协同责任人：**Owner D**、**Owner G**、**Owner F**、**Owner A**。
- **不变量**：`I-01`、`I-13`、`I-16`、`I-20`、`I-23`、`I-24`。

## 2. 三级密钥分层与非派生铁律
- **密钥树**：
  - `Tier 1 Root/Master KEK`：HSM / FIPS 140-3 L3+ 不可导出，MUST NOT 直接加密业务载荷。
  - `Tier 2 Tenant/Scope KEK`：按 `(tenant_id, scope_id)` 1:1 隔离。
  - `Tier 3 Subject/Epoch/Retention-Class DEK`：按五元组 `(tenant_id, scope_id, subject_id, forget_epoch_id, retention_class)` 隔离。
- **非派生红线**：所有支持选择性遗忘的 Tier-3 DEK MUST 为独立 256-bit CSPRNG 随机密钥且仅以包装态存储（`dek_origin = CSPRNG_WRAPPED`）。严禁通过 SP 800-108 KDF 从存活父 KEK 确定性派生、严禁跨主体共享 DEK、严禁将整库 SQLCipher/LUKS 密钥冒充选择性擦除边界。

## 3. `CipherEnvelopeV1` 与五项销毁前置检查
- **AEAD 信封**：算法限定 `AES_256_GCM`（单 DEK 加密上限 `<= 2^30` 次，相对 NIST SP 800-38D `2^32` 保留 2-bit 安全裕度）或 `XCHACHA20_POLY1305`。严禁非认证模式（CBC/ECB/OFB）。AAD MUST 绑定 `(tenant_id, scope_id, subject_id, record_id, retention_class, forget_epoch_id)`。
- **五项前置检查（签发 `CRYPTO_PURGED_ATTESTED` 须 5/5 通过）**：(1) 零明文副本扫描；(2) 预写日志仅含密文信封验证 + 完整日志截断检查点；(3) 运行时明文 DEK 强制 `mlock` + `MADV_DONTDUMP` + `zeroize_on_drop` 且 Swap 禁用或临时密钥加密；(4) 零外部托管/BYOK 重导入及零多区域存活副本；(5) `dek_origin == CSPRNG_WRAPPED` 校验。

## 4. `CryptoErasureAttestation` 与失败关闭状态机
- **状态机**：`LOGICAL_FORGET_ACTIVE -> SHRED_PENDING_KMS_WINDOW -> CRYPTO_PURGED_ATTESTED | ERASURE_FAILED_CLOSED`。仅当 `provider_state_observed == DESTROYED_CONFIRMED`、`irrevocable_destroyed_at_utc != null` 且 5 项前置检查全 `PASS` 时，方可迁移至 `CRYPTO_PURGED_ATTESTED`。
- **非等价铁律**：`LOGICAL_FORGET_ACTIVE` 与 `SHRED_PENDING_KMS_WINDOW`（如 AWS KMS 7–30 天 `PendingDeletion` 或 GCP KMS `DESTROY_SCHEDULED`）MUST 严禁上报为 `NIST_800_88_R2_PURGE_CE` 或 `PhysicalErasureComplete`。

## 5. 可证伪红队验收门禁
- `GATE-SEC15-CE-01`：强制五元组 Tier-3 DEK 与 `dek_origin == CSPRNG_WRAPPED`，整库共享 DEK 或 KDF 派生 DEK 均失败关闭。
- `GATE-SEC15-CE-02`：拒绝非认证模式（CBC/ECB/OFB）、无边界 GCM 调用或缺失主体 AAD 绑定的信封定义。
- `GATE-SEC15-CE-03`：五项前置检查任一缺失或为 `FAIL` 时，严禁签发 `NIST_800_88_R2_PURGE_CE`。
- `GATE-SEC15-CE-04`：`PendingDeletion` / `DESTROY_SCHEDULED` 或 `irrevocable_destroyed_at_utc == null` 时停留于 `SHRED_PENDING_KMS_WINDOW`，绝不返回 `CRYPTO_PURGED_ATTESTED`。
- `GATE-SEC15-CE-05`：与 `#3382`/`#3404`/`#3405`/`#3444` 零重叠、仅引用 `I-01..I-24`、零代码/脚本改动。
- `GATE-SEC15-CE-06`：EN/zh-CN 双语镜像 100% 对等（`I-23`/`I-24`）。
