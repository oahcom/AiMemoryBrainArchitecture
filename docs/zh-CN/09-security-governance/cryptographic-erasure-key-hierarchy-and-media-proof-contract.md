---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选纯架构增补契约；待 Owner 裁决；不声称运行时实现）"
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
        - "AID-2027-204；候选纯架构增补契约，不声称已获 Owner 规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为 Issue #3446（SEC15-01）候选纯架构增补契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "SEC15-01 密码学擦除三级密钥分层、主体级 DEK 非派生铁律、CipherEnvelopeV1 五项销毁前置检查与 CryptoErasureAttestation 故障关闭介质级举证契约（ADR-TEC-010 闭环）"
    canonical_scope_id: "security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract"
    canonical_scope_keywords:
      - "cryptographic-erasure"
      - "three-tier-key-hierarchy"
      - "non-derivable-dek"
      - "adr-tec-010"
      - "sec15-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md"
---

# 密码学擦除三级密钥分层、主体级非派生 DEK 与介质级举证契约（SEC15-01 / ADR-TEC-010）

- 源规范：[规范性原文](../../../09-security-governance/cryptographic-erasure-key-hierarchy-and-media-proof-contract.md)
- 源版本：5afac4722060215010f671aeb6422ed00fcd6fb1

> **候选纯架构增补契约**：待 Owner 裁决。严格维持冻结不变量 `I-01`–`I-24`，不修改任何 `crates/**` 或 CI 脚本。

## 1. 范围、基线锚点与零碰撞边界

本纯架构增补契约收口 Issue `#3446`（`SEC15-01`，上级伞单 `#1872`，闭环候选决策 `ADR-TEC-010`），规范化定义密码学擦除三级密钥分层、主体级 DEK 非派生铁律、`CipherEnvelopeV1` 认证加密与五项销毁前置检查，以及故障关闭（Fail-Closed）的 `CryptoErasureAttestation` 举证状态机。

- **锚定上游基线（Stage 2 回链目标，Stage 1 保持零触碰）**：
  - `09-security-governance/forget-retention-backup-and-erasure-policy.md`（L182–183、L202–214）
  - `09-security-governance/forget-anti-rollback-recovery-addendum.md`（L116）
  - `13-engineering-decisions/decision-register.md`（L229，`ADR-TEC-010`）
- **零重叠边界**：不与 `#3382`（Phase 2 KMS 轮换/联邦）、`#3404`（Phase 1 签名密钥版本与宽限期）、`#3405`（备份擦除排期）及 `#3444`（HNSW/FTS5 索引 Vacuum）重叠。
- **关联不变量（`I-01`–`I-24`）**：`I-01`（逻辑权威）、`I-13`（租户/Scope/主体级加密边界强隔离）、`I-16`（擦除与状态重验幂等）、`I-20`（遗忘覆盖全部派生与物理副本）、`I-23`/`I-24`（双语语义与结构对等）。
- **主责与协责 Owner**：Primary Owner `Owner I`（Security / Auth / Isolation）；Co-Owners `Owner D`（Memory Brain / ForgetFence）、`Owner G`（Storage / Context）、`Owner F`（Memory Runtime）、`Owner A`（System Architecture）。

## 2. 攻击面收口与法律保留域解耦

1. **共享整库/租户 DEK 导致选择性遗忘死锁**：整库单密钥（如默认 SQLCipher/SQLite SEE 或 LUKS 卷密钥）绝不允许（MUST NOT）冒充单主体选择性密码学擦除边界；销毁整库密钥会误杀无关主体，而不销毁则退化为逻辑删除。
2. **闪存 FTL 磨损均衡、COW 快照、SQLite WAL 与 OS Swap 逃逸**：应用层覆写在 SSD/NVMe 或 COW 存储上至多属于 NIST SP 800-88 Rev. 2 Clear，绝不允许（MUST NOT）上报为 Purge。明文 SQLite WAL 历史帧、未锁页 RAM、Swap 文件、KDF 派生 DEK 及外部托管 BYOK 副本均使密码学擦除举证失效。
3. **云 KMS 异步销毁冷却窗**：AWS KMS `ScheduleKeyDeletion`（7–30 天等待窗）与 Google Cloud KMS `DESTROY_SCHEDULED`（默认 30 天、最低 24h）在等待期内仍可撤销恢复，绝不允许（MUST NOT）等同于 `PhysicalErasureComplete` 或 `NIST_800_88_R2_PURGE_CE`。
4. **与 `SEC15-06` 法律保留域解耦**：在线业务记录采用本契约三级密钥树，在 Forget 时销毁主体级 Tier-3 DEK；命中 `SEC15-06` 法律保留（Track 2 `HOLD_QUARANTINED`）时，仅将最小合规证据切片重加密转入与在线 KMS 物理/逻辑完全隔离的 `kms-legal-hold-isolated` 独立密钥域（MUST），待保留解除后独立销毁密钥。

## 3. 三级密钥分层与主体级非派生 DEK 铁律

| 层级 | 密钥角色 | 隔离粒度 | 存储与导出边界 | 选择性遗忘动作 |
|---|---|---|---|---|
| `Tier 1` | Root / Master KEK | 部署域 / 安全域 | HSM / FIPS 140-3 Level 3+ 不可导出；绝不允许（MUST NOT）直接加密业务记录 | 单主体 Forget 永不销毁 |
| `Tier 2` | Tenant / Scope KEK | 1:1 `(tenant_id, scope_id)` | 由 Tier 1 KEK 在 KMS/HSM 边界内包装 | 仅在整租户/Scope 下线时销毁 |
| `Tier 3` | Subject / Epoch / Retention-Class DEK | 五元组 `(tenant_id, scope_id, subject_id, forget_epoch_id, retention_class)` | 独立 256-bit CSPRNG 随机密钥，仅以包装态存储（`dek_origin = CSPRNG_WRAPPED`） | 主体 Forget 时不可逆销毁 |

- **非派生铁律**：所有支持选择性密码学擦除的 Tier-3 DEK 必须（MUST）由经批准的 256-bit CSPRNG 独立生成并仅以包装态存储（`dek_origin == CSPRNG_WRAPPED`）。严禁通过 NIST SP 800-108 KDF 从存活父 KEK 确定性派生，严禁跨主体共享 Tier-3 DEK，将整库 SQLCipher/LUKS 密钥冒充选择性擦除边界必须（MUST）故障关闭拒收。

## 4. `CipherEnvelopeV1` 与五项销毁前置残留检查

所有纳入密码学擦除范围的持久化记忆载荷、派生摘要及加密索引条目必须（MUST）使用 `CipherEnvelopeV1` 信封封装：

- **允许的 AEAD 算法**：限定 `AES_256_GCM`（单 DEK 加密上限 `<= 2^30` 次，相对 NIST SP 800-38D `2^32` 阈值保留 2-bit 安全裕度）或 `XCHACHA20_POLY1305`。任何非认证模式（`CBC`、`ECB`、`OFB`、无 AEAD 的 `CTR`）必须（MUST）故障关闭拒绝。
- **强制 AAD 绑定**：每次加解密必须（MUST）将规范编码的六元组 `(tenant_id, scope_id, subject_id, record_id, retention_class, forget_epoch_id)` 绑定至 AAD，防止跨主体或跨代际密文移植。
- **五项强制销毁前置残留检查（签发 `CRYPTO_PURGED_ATTESTED` 前必须 5/5 `PASS`）**：
  1. `chk_no_plaintext_replicas`：扫描验证主存储、派生缓存、检索索引与导出暂存区零明文副本残留。
  2. `chk_sqlite_wal_envelope_only`：验证 SQLite WAL 历史帧仅含 `CipherEnvelopeV1` 密文且已完成 `PRAGMA wal_checkpoint(TRUNCATE)`。
  3. `chk_runtime_mem_mlock_and_swap`：验证运行时明文 DEK 仅驻留于 `mlock` + `MADV_DONTDUMP` 内存并具备 `zeroize_on_drop` 语义，且 OS Swap 已禁用或由引导期临时密钥加密。
  4. `chk_zero_external_escrow_or_replica`：验证零外部 BYOK 托管副本且零多区域 KMS 存活副本可重导入或解包目标 Tier-3 DEK。
  5. `chk_dek_origin_csprng_wrapped`：验证 `dek_origin == CSPRNG_WRAPPED`（非任何存活 KEK 派生）。

## 5. `CryptoErasureAttestation` 结构与故障关闭状态机

```text
LOGICAL_FORGET_ACTIVE
   |--[KMS 密钥销毁已排期 / 处于冷却窗]--------------------------> SHRED_PENDING_KMS_WINDOW
   |--[前置检查失败或 KMS 错误]----------------------------------> ERASURE_FAILED_CLOSED

SHRED_PENDING_KMS_WINDOW
   |--[provider_state_observed == DESTROYED_CONFIRMED
   |   AND irrevocable_destroyed_at_utc != null
   |   AND 5/5 前置检查 == PASS]---------------------------------> CRYPTO_PURGED_ATTESTED
   |--[冷却窗取消 / 密钥恢复 / 检查 FAIL]------------------------> ERASURE_FAILED_CLOSED
```

- **必备举证字段**：`attestation_id`、`tenant_id`、`scope_id`、`subject_id`、`forget_epoch_id`、`retention_class`、`dek_id`、`dek_origin`、`erasure_state`、`provider_state_observed`、`kms_cooling_window_ends_utc`、`irrevocable_destroyed_at_utc`、`pre_checks_bitmap`（逐项记录 5 项前置检查的 `PASS`/`FAIL`）、`media_proof_claim`（`NONE` | `NIST_800_88_R2_CLEAR` | `NIST_800_88_R2_PURGE_CE`）与 `attested_at_utc`。
- **非等价铁律**：`LOGICAL_FORGET_ACTIVE` 与 `SHRED_PENDING_KMS_WINDOW` 绝不允许（MUST NEVER）上报 `media_proof_claim = NIST_800_88_R2_PURGE_CE` 或 `PhysicalErasureComplete`。任一前置检查缺失、陈旧或为 `FAIL`，或 `irrevocable_destroyed_at_utc == null`，必须（MUST）故障关闭转入 `ERASURE_FAILED_CLOSED` 或停留在 `SHRED_PENDING_KMS_WINDOW`。

## 6. 可证伪红队验收门禁（`GATE-SEC15-CE-01..06`）

| 门禁 ID | 验证目标 | 故障关闭拒收条件 |
|---|---|---|
| `GATE-SEC15-CE-01` | 爆炸半径与非派生校验 | 拒绝任何跨主体共享 DEK、将整库 SQLCipher/LUKS 密钥冒充选择性边界、或 KDF 派生 DEK（`dek_origin != CSPRNG_WRAPPED`）的 Schema 或配置。 |
| `GATE-SEC15-CE-02` | AEAD 与 AAD 绑定 | 拒绝任何非 AEAD 模式（`CBC`/`ECB`/`OFB`）、无边界 `AES_256_GCM` 计数（`> 2^30`）或缺失六元组 AAD 绑定的信封定义。 |
| `GATE-SEC15-CE-03` | 五项销毁前置残留门禁 | 任一前置检查（明文扫描、WAL 信封与检查点、`mlock`/Swap、零托管/多区副本、`CSPRNG_WRAPPED`）缺失或为 `FAIL` 时阻断 `NIST_800_88_R2_PURGE_CE`。 |
| `GATE-SEC15-CE-04` | KMS 冷却窗非等价防线 | 当云厂商返回 `PendingDeletion`/`DESTROY_SCHEDULED` 或 `irrevocable_destroyed_at_utc == null` 时停留在 `SHRED_PENDING_KMS_WINDOW`，绝不签发 `CRYPTO_PURGED_ATTESTED`。 |
| `GATE-SEC15-CE-05` | 零重叠与不变量边界 | 确认与 `#3382`/`#3404`/`#3405`/`#3444` 零重叠，不变量引用严格限定于 `I-01`–`I-24`，零运行时代码或 CI 脚本改动。 |
| `GATE-SEC15-CE-06` | 双语对等（`I-23`/`I-24`） | 验证根规范、`docs/en/` 与 `docs/zh-CN/` 在字段、状态机、门禁 ID 与精确 `Source revision` Blob SHA 上 100% 一致。 |

## 7. 一手规范参考依据

- NIST SP 800-88 Rev. 2：《媒体清理指南》（*Guidelines for Media Sanitization*，2025）
- IEEE Std 2883-2022：《存储介质清理标准》（*Standard for Sanitizing Storage*）
- Wei et al. (USENIX FAST '11)：*Reliably Erasing Data From Flash-Based Solid State Drives*
- Reardon, Basin, Čapkun (IEEE S&P '13)：*SoK: Secure Data Deletion*
- AWS KMS `ScheduleKeyDeletion` API（7–30 天等待窗）与加密设计规范
- Google Cloud KMS：*Destroy and Restore Key Versions*
- NIST SP 800-38D（GCM IV 上限）与 NIST SP 800-108 Rev. 1（KDF）
- SQLite `PRAGMA`（`secure_delete`、`wal_checkpoint`）与 SQLCipher 设计规范
