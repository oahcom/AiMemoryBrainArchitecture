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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "解决 Issue #3271（SEC9-06）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "RESTORE_FENCED 见证对齐、四层 DEK 密码学擦除、RFC 9334 RATS 远程证明与 D3 密态向量检索分级"
    canonical_scope_id: "security-governance/restore-fenced-witness-crypto-erasure-rats"
    canonical_scope_keywords:
      - "security-governance"
      - "restore-fenced"
      - "crypto-erasure"
      - "rats-attestation"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/restore-fenced-witness-crypto-erasure-and-rats-contract.md"
    en: "docs/en/09-security-governance/restore-fenced-witness-crypto-erasure-and-rats-contract.md"
    zh-CN: null
  steward: "Owner I（防回滚 Witness、KMS/RATS 与 Forget 治理）、Owner D（规范 Fence/Cursor）与 Owner F（D3 密态向量检索）；Owner A–I 之外无第十 Owner"
---
# RESTORE_FENCED 见证对齐、四层 DEK 密码学擦除与 TEE RATS 契约

- 源规范：[根级完整规范文档](../../../09-security-governance/restore-fenced-witness-crypto-erasure-and-rats-contract.md)
- 源文件版本：bf35770ecee91798ab820d978933f58a72b359ce
- 英文对应：[Restore-Fenced Witness Alignment, 4-Layer DEK Crypto-Erasure, and TEE RATS Contract](../../en/09-security-governance/restore-fenced-witness-crypto-erasure-and-rats-contract.md)
- 状态：Under-Review（面向 Issue `#3271` / `SEC9-06` 的 Pure-Arch 规范契约；运行时验证仍为 `OPEN/Unverified`）
- 不变量：严格绑定既有 `I-01`、`I-13`、`I-16`、`I-20`、`I-22`（严禁新增规范不变量；双语与元信息对等遵循 `GOV-DOC-001` / `GOV-DOC-002`）。

## 1. 对齐 `#3188` 五阶段 `RESTORE_FENCED` 见证与统一阶段序

本独立契约在不触碰在途热点文件的前提下，将 `09-security-governance/` 对齐至 `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`（`#3188`）：
1. **五域与五阶段 `RESTORE_FENCED`**：Layer-09 全部防回滚策略采用 `D1`（含 `D1.b`）至 `D5` 五域模型、五阶段 `RESTORE_FENCED`，并显式区分 `DEGRADED_FENCED`（见证暂不可用，读写 fail-closed 围栏阻断）与 `ABORTED_ROLLBACK_DETECTED`（已证实回滚，永久隔离），替代原有二元 `QUARANTINED`/`Active` 迁移。
2. **双单调命名空间**：严禁将全局见证纪元与分域栅栏代际混比。每次见证核验分别绑定 `(witness_epoch, fence_scope_key, fence_generation)`，防止多分区并发遗忘误报回滚（`I-16`）。
3. **统一遗忘阶段序**：规范阶段序冻结为 `Requested -> Authorized -> BarrierDenied & InventorySealed -> SuppressionEstablished -> TargetErasureCompleted -> GlobalEvidenceSealed`，替代早期矛盾顺序（`SuppressionCommitted -> InventorySealed`）。
4. **与 `ADR-TEC-010` 调和 NV Counter 约束**：桌面/Local-First 部署 MUST NOT 假定 OS 通用 TPM 2.0 NV 单调计数器（`ADR-TEC-010`），改用受认证外部见证检查点或仅追加透明日志；云端 TEE/CVM 部署采用绑定 RATS 远程证明的外置单调计数器（CVM-STORE 模型）。

## 2. 统一见证与完成举证信封（`aimba.sec9-06.forget-witness-evidence/1.0.0`）

每次合规 Forget/Restore 裁决输出单一 RFC 8785 JCS 规范化信封，经 `AIMBA-TRUST-CHAIN`（`Ed25519 | EcdsaP256Fixed`）签名：
- `operation_identity`：`forget_operation_id`、`tenant_id`、`scope_ref`、`initiated_at_utc`。
- `authority_and_witness_tuple`：`witness_epoch`、`fence_scope_key`、`fence_generation`、`permission_epoch`、`state_digest`。
- `five_domain_receipts`：强制覆盖 `D1`（含 `D1.b`）、`D2`、`D3`、`D4`、`D5` 的结构化回执，缺失任一域即 fail closed。
- `rats_attestation`（IETF RFC 9334 Attester / Verifier / Relying Party 分离）：含 `attester_tee_type`（`AMD_SEV_SNP | INTEL_TDX | AWS_NITRO | NONE_LOCAL`）、`hypervisor_in_tcb`（`AWS_NITRO` 时 MUST 为 `true`）、`freshness_nonce = sha256(witness_epoch || state_digest)` 与独立 Verifier 签发的 `attestation_result_signature`。
- `crypto_erasure_certificate`（NIST SP 800-88 Rev. 2）：含 `standard: "NIST-SP-800-88r2"`、`method: "PURGE_CRYPTO_ERASE"`、`key_scope_id`、`destroyed_key_epoch`，以及分离的 `verification`（执行核验）与 `validation`（独立保密性验收）双签。

## 3. 四层密钥层次、D3 密态检索分级与目标清单 Class 10–12

1. **四层密钥层次**：`L0 Root KEK (HSM/KMS) -> L1 Tenant KEK -> L2 Scope/Partition KEK -> L3 Per-Scope/Per-Memory DEK`（经 HKDF 派生；AEAD AAD MUST 绑定 `tenant_id || partition_id || target_digest || version`，防止跨作用域密文移植，`I-13`/`I-20`）。
2. **D3 `vector_index` 密态向量检索三级配置档（`I-22`）**：

| 级别 | 部署形态 | 保护机制 | 预期开销 / 延迟 | 擦除路径 |
|---|---|---|---|---|
| `Tier-0` | Local-First | 静态信封加密（L3 DEK + AAD） | 本地基线 I/O | L3 DEK 归零 + 索引压缩 |
| `Tier-1` | 云端机密计算 | TEE/CVM 密封段 HNSW（SEV-SNP/TDX，MemTrust 级） | `< 20%` 吞吐开销 | L2/L3 KEK/DEK 销毁 + RATS 证明段丢弃 |
| `Tier-2` | 零信任云端 | 不经意 HNSW + Ring ORAM（Compass 级） | `~0.6–1.3 s` 查询延迟 | L3 DEK 销毁 + 客户端 ORAM Stash 归零 |

3. **目标清单盲区补齐（Class 10–12）**：全局目标清单 MUST 纳入 **Class 10**（密钥托管面 `KMS/DEK` 及封装密钥缓存）、**Class 11**（`TEE/CVM` 密封内存段与 RATS 证明缓存）及 **Class 12**（密态/ORAM 客户端 Stash 与本地查询缓冲）。

## 4. 可证伪 CI 与合规门禁（`CI-SEC9-06-01..04`）

- **`CI-SEC9-06-01`（`#3188` 跨规范一致性）**：校验 Layer-09 与 Layer-05（`phase-3.8.1`）显式引用 `unified-forget-restore-fenced-witness-contract.md` 且零遗留矛盾阶段序。
- **`CI-SEC9-06-02`（统一信封负例门禁）**：对缺失任一 `D1`–`D5` 回执、`AWS_NITRO` 未标 `hypervisor_in_tcb: true`、缺失独立 `validation` 签章或 `freshness_nonce` 未绑定 `witness_epoch` 的信封 100% 拒绝。
- **`CI-SEC9-06-03`（密钥层次与 `ADR-TEC-010` 一致性）**：断言桌面端 NV Counter 约束与 `ADR-TEC-010` 无矛盾，且 D3 各级配置档均绑定 AAD 与密钥销毁路径。
- **`CI-SEC9-06-04`（双语对等门禁）**：校验 EN/zh-CN 语义与元信息 100% 对等（`GOV-DOC-001` / `GOV-DOC-002`）。
