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
        - "AID-2027-402；候选纯架构增补契约，不声称已获 Owner 规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为 Issue #3449（SEC15-04，Phase 2 Readiness）候选纯架构增补契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "SEC15-04 Phase 2 Readiness 机密计算 TEE 远程证明（RFC 9334 RATS）、防分叉 CloudExternalWitness CAS 绑定与加密检索泄漏剖面治理契约"
    canonical_scope_id: "security-governance/confidential-runtime-tee-attestation-and-encrypted-retrieval-contract"
    canonical_scope_keywords:
      - "tee-attestation"
      - "rfc-9334-rats"
      - "anti-forking-witness"
      - "encrypted-retrieval-leakage"
      - "sec15-04"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/confidential-runtime-tee-attestation-and-encrypted-retrieval-contract.md"
---

# 机密计算 TEE 远程证明、防分叉 Witness 绑定与加密检索泄漏剖面治理契约（SEC15-04，Phase 2 Readiness）

- 源规范：[规范性原文](../../../09-security-governance/confidential-runtime-tee-attestation-and-encrypted-retrieval-contract.md)
- 源版本：1f9d595716860d5e71d066db431a8b56ddf7fa0f

> **候选纯架构增补契约（`PHASE_2_READINESS`）**：待 Owner 裁决。严格不阻塞 Phase 1 端侧基线冻结。严格维持冻结不变量 `I-01`–`I-24`，不修改任何 `crates/**` 或 CI 脚本。

## 1. 范围、Phase 2 就绪边界与基线锚点

本纯架构增补契约收口 Issue `#3449`（`SEC15-04`，上级伞单 `#1872`），针对云端与混合部署场景下的使用中数据（Data-in-Use）形式化定义三类安全防线：IETF RATS RFC 9334 远程证明门控密钥释放、防分叉 `CloudExternalWitness` 原子 CAS 绑定，以及绑定 `I-22` 硬件开销预算的加密检索泄漏剖面治理表。

- **Phase 2 非阻塞声明**：严格定性为 `PHASE_2_READINESS`，绝不阻塞 Phase 1 端侧基线冻结。
- **锚定上游基线（Stage 2 回链目标，Stage 1 保持零触碰）**：
  - `09-security-governance/security-and-identity-overview.md`（L154）
  - `09-security-governance/forget-anti-rollback-recovery-addendum.md`（L79–82）
  - `09-security-governance/forget-retention-backup-and-erasure-policy.md`（L182、L194–200）
- **零重叠边界**：不与 `#3380`（Witness 法定人数共识）、`#3382`（KMS 轮换编排）或 `SEC15-01`（静态密码学擦除密钥树）重叠。
- **关联不变量（`I-01`–`I-24`）**：`I-13`（云端不可信宿主机下的 Scope 机密隔离）、`I-20`（防止 TEE 状态分叉导致已遗忘记忆回滚复活）、`I-22`（将机密计算延迟/内存/带宽开销上限绑定至硬件声明）、`I-23`/`I-24`（双语语义与结构对等）。
- **主责与协责 Owner**：Primary Owner `Owner I`（Security / Auth / Isolation）；Co-Owners `Owner D`（Memory Brain / ForgetFence）、`Owner F`（Memory Runtime）、`Owner G`（Storage / Context）、`Owner A`（System Architecture）。

## 2. `TeeAttestationEvidence` 与证明门控密钥释放（RFC 9334 RATS）

KMS 针对 `SEC15-01` 数据加密密钥的初始释放**MUST**遵循 IETF RATS（RFC 9334）**Background-Check 模型**（由 Verifier 实时核验证据后 KMS 才释放包装密钥）。**Passport 模型**仅限集群内 RA-TLS 会话续期，且须满足 `max_passport_ttl_s <= 300`。

### 2.1 `TeeAttestationEvidence` 必填字段

| 字段 | 规范性约束 | 失败错误码 |
| --- | --- | --- |
| `tee_platform` | 枚举 `{INTEL_TDX, AMD_SEV_SNP, AWS_NITRO_ENCLAVE, APPLE_PCC_PROFILE}` | `ATTESTATION_UNVERIFIED` |
| `mrtd` / `rtmr[0..3]` | 与白名单签名构建度量值精确匹配 | `MEASUREMENT_MISMATCH` |
| `policy_manifest_digest` | 当前活跃 AIMBA 安全策略清单的 SHA-256 摘要 | `MEASUREMENT_MISMATCH` |
| `cpu_svn_min` | 可接受的最低硬件/微码安全版本号（SVN） | `TCB_OUT_OF_DATE` |
| `tcb_status_allowed` | 严格限定 `["UpToDate"]`；过期或吊销 TCB 一律拒收 | `TCB_OUT_OF_DATE` |
| `debug_disabled` | **MUST**为 `true`；开启调试模式的飞地无条件拒收 | `DEBUG_MODE_FORBIDDEN` |
| `unattested_migration_disabled` | **MUST**为 `true`；严禁未证明的实时迁移 | `ATTESTATION_UNVERIFIED` |
| `verifier_nonce` | `>= 256-bit` CSPRNG 挑战值，`nonce_ttl_s <= 60`，单次核销销毁 | `NONCE_EXPIRED_OR_REPLAYED` |
| `report_data_binding` | `H(verifier_nonce || ephemeral_wrapping_pubkey || enclave_session_id)` | `KEY_BINDING_MISMATCH` |

### 2.2 Fail-Closed KMS 密钥释放铁律

1. KMS **MUST**仅使用绑定于 `report_data_binding` 中的已证明 `ephemeral_wrapping_pubkey` 包装释放 `SEC15-01` 密钥。
2. 任何核验失败或 Verifier 不可用（`VERIFIER_UNAVAILABLE`） MUST 故障关闭（Fail-Closed）；严禁降级为未证明宿主机执行或宿主机明文解密。

## 3. 防分叉 `TeeWitnessBinding` 与 `CloudExternalWitness` 强制约束

硬件 TEE 自身无法阻止恶意云宿主机在 `ForgetFence` 提交前克隆 VM 快照并在遗忘后拉起分叉实例重放已删记忆。所有机密飞地**MUST**将活跃状态绑定至 `CloudExternalWitness`（消费 `#3380` 法定人数签收）。

### 3.1 `TeeWitnessBinding` 字段

- `enclave_session_id`：唯一的已证明飞地会话标识。
- `enclave_session_pubkey`：飞地内部生成的临时签名公钥。
- `witness_epoch_counter`：由 `CloudExternalWitness` 维护的严格单调 CAS（Compare-And-Swap）计数器。
- `forget_fence_epoch`：飞地已确认的最新 `ForgetFence` 代际。
- `state_merkle_root`：飞地内活跃记忆与索引状态的密码学根摘要。
- `witness_quorum_receipt`：消费 `#3380` 的法定人数签名回执，证明 CAS 推进成功。
- `lease_ttl_s`：强制存活租约上限 `<= 30` 秒。

### 3.2 分叉检测与网络隔离 Fail-Closed 规则

1. 每次 `ForgetFence` 提交或状态检查点**MUST**执行原子 CAS 推进 `witness_epoch_counter`。
2. 若因过期代际导致 CAS 失败（表明宿主机发生快照克隆或状态分叉），飞地**MUST**立即在内存中零化全部密钥并停机报 `TEE_STATE_FORK_DETECTED` / `PRE_FORGET_REPLAY_REJECTED`。
3. 若飞地与 `CloudExternalWitness` 网络隔离超过 `lease_ttl_s`（`<= 30s`），**MUST**自动停服报 `WITNESS_LEASE_EXPIRED` 并拒绝记忆读取。

## 4. 加密检索泄漏剖面治理（`I-22` 硬件开销绑定）

鉴于迭代向量反演（`Vec2Text`）可从稠密向量中精确还原高达 92% 的 32-token 原文与临床患者姓名，不可信宿主机上的明文向量等同于明文 PII。

### 4.1 明令禁止方案（`LEAKAGE_SCHEME_FORBIDDEN`）

针对高敏、`RESTRICTED` 与 PII 域，以下方案在准入阶段一律无条件**禁止**（`LEAKAGE_SCHEME_FORBIDDEN`）：

- 原始保序加密（OPE）与揭示序加密（ORE）（`L3`/`L4` 泄漏）。
- 无填充确定性或保距向量加密（`L3`/`L4` 泄漏）。
- 缺失强制假包填充的 `TIER_B` 粗粒度索引配置。

### 4.2 允许部署档位与 `I-22` 硬件开销上限

| 档位 | 技术机制 | 泄漏剖面 | `I-22` 硬件开销上限 | 密级限制 |
| --- | --- | --- | --- | --- |
| `TIER_A_PLAINTEXT_IN_TEE`（推荐云端默认） | 在已证明 TEE RAM 内运行 HNSW/BM25 | `L0`/`L1` | P99 延迟 `<= +15%`，RAM `<= 1.25x` | 允许用于全部密级（含 `RESTRICTED`） |
| `TIER_B_CLIENT_ENCRYPTED_COARSE_INDEX` | 客户端 AEAD + 加盐粗粒度 IVF 桶 + 强制假包填充 + `epoch_rebucket <= 7d` | `L1` | P99 延迟 `<= +35%`，带宽 `<= 2.0x` | **严禁**用于 `RESTRICTED`（除非叠加 TEE 重排） |
| `TIER_C_OBLIVIOUS_OR_HE_EXPERIMENTAL` | Path ORAM `O(log N)` 或 FHE | `L0` | 需显式 `I-22` 性能豁免 | 实验性 / 高合规自愿启用 |

## 5. 可证伪红队验收门禁（`GATE-SEC15-TEE-01..06`）

1. **`GATE-SEC15-TEE-01`（度量篡改与调试模式拒收）**：篡改 1-bit `mrtd`/`rtmr` 或置 `debug_disabled: false`，KMS MUST `100%` 拒发密钥并报 `MEASUREMENT_MISMATCH` 或 `DEBUG_MODE_FORBIDDEN`。
2. **`GATE-SEC15-TEE-02`（过期 TCB 与 Verifier 断连 Fail-Closed）**：注入 `tcb_status: OutOfDate` 或断开 Verifier，系统 MUST `100%` Fail-Closed（`TCB_OUT_OF_DATE` / `VERIFIER_UNAVAILABLE`）且零回退至普通宿主机解密。
3. **`GATE-SEC15-TEE-03`（Nonce 重放与密钥绑定替换）**：重放过期 `verifier_nonce` 或替换 `ephemeral_wrapping_pubkey`，Verifier/KMS MUST `100%` 拒收并报 `NONCE_EXPIRED_OR_REPLAYED` 或 `KEY_BINDING_MISMATCH`。
4. **`GATE-SEC15-TEE-04`（遗忘前快照分叉重放）**：克隆遗忘前 TEE 快照 B 并在实例 A 提交 `ForgetFence` 后拉起 B；B MUST 在 `lease_ttl_s` 内或 CAS 写入时触发 `TEE_STATE_FORK_DETECTED` / `PRE_FORGET_REPLAY_REJECTED` 且返回 `0` 条已遗忘数据。
5. **`GATE-SEC15-TEE-05`（禁用泄漏方案准入拦截）**：尝试在高敏 Scope 注册 OPE/ORE、无填充保距向量加密或无填充 `TIER_B`；准入门禁 MUST `100%` 拒绝并报 `LEAKAGE_SCHEME_FORBIDDEN`。
6. **`GATE-SEC15-TEE-06`（治理与双语对等核验）**：验证 `I-22` 开销上限声明、Phase 1 非阻塞标注（`PHASE_2_READINESS`）、`I-01`–`I-24` 合规与 `docs/{en,zh-CN}/` 1:1 双语对等（`I-23`/`I-24`）。

## 6. 一手参考依据

- IETF — RFC 9334: Remote ATtestation procedureS (RATS) Architecture
- Confidential Computing Consortium — Why Is Attestation Required for Confidential Computing?
- Intel — Intel TDX Module 1.5 Base Architecture Specification
- AMD — SEV-SNP Firmware ABI Specification (56860)
- AWS — AWS Nitro Enclaves KMS Attestation & AWS KMS Cryptographic Attestation
- Apple — Private Cloud Compute Security Guide
- Morris et al. (EMNLP 2023) — Text Embeddings Reveal (Almost) As Much As Text (`Vec2Text`)
- Grubbs et al. (IEEE S&P 2017) — Leakage-Abuse Attacks Against Order-Revealing Encryption
- Cash et al. (ACM CCS 2015) — Leakage-Abuse Attacks Against Searchable Encryption
- Matetic et al. (USENIX Security 2017) — ROTE: Rollback Protection for Trusted Execution
- Angel et al. (OSDI 2023) — Nimble: Rollback Protection for Confidential Cloud Services
