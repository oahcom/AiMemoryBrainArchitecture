---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md"
    en: "docs/en/09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md"
    zh-CN: null
---
- 源规范：[`09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md`](../../../09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md)
- 源版本：5dc0df9f4c958f29cc398fc046de2848cd0f8f8d

# 端侧本地硬件防回滚见证、OS Keychain 分级与离线同步租约契约（`SEC19-02`）

- **跟踪 Issue**：`#3582`（`SEC19-02`）
- **Stage 1 零冲突交付**：独立安全契约文件，冻结端侧硬件根信任能力分级、跨重启单调时间证明与离线同步租约签发/续期/过期隔离协议（Stage 2 回链 `09-security-governance/forget-anti-rollback-recovery-addendum.md`、`13-engineering-decisions/adr/ADR-TEC-010.md` 与 `09-security-governance/threat-model-and-adversarial-test-plan.md` 待重叠在途 PR 合入后执行）。
- **零重叠委托声明**：云端 TEE 远程证明委托 `SEC15-04 (#3449)`，服务端备份/WORM/PITR/DR 委托 `SEC18-03 (#3556)`，三层 DEK 加密擦除委托 `SEC15-01 (#3446)`。
- **不变量与 ADR**：`I-13`、`I-20`、`I-22`、`I-23`、`I-24`；`ADR-TEC-010`、`TM-06`。
- **Owner 归属**：主责 `Owner I`；会签 `Owner A`、`Owner D`、`Owner F`、`Owner G`、`Owner H`。

## 1. `LocalHardwareWitnessProfileV1`

- **4 级能力分级**：
  1. `TIER_1_HW_MONOTONIC_NV`（TPM 2.0 NV / 专用硬件单调计数器）
  2. `TIER_2_HW_KEY_ATTESTED_NO_NV`（Apple Secure Enclave / Android StrongBox，无应用级 NV 计数器）
  3. `TIER_3_OS_KEYCHAIN_ONLY`（DPAPI / OS Keychain，缺乏可硬件验证的不可回滚单调时钟；离线租约硬上限 = `0` ms——严禁离线租约，断网时须在线经 `CloudExternalWitness` 校验或 fail-closed 进入 `DEGRADED_FENCED` / `RESTORE_FENCED`）
  4. `TIER_4_UNTRUSTED_SOFTWARE`（严禁承载高敏遗忘证明，离线租约硬上限 = `0` ms）
- **`attestation_evidence`**：`firmware_version_hash`、`pcr_or_boot_state_digest`（防范 `CVE-2025-59321` 类无 PCR 绑定解封）。
- **`monotonic_anchor`**：`nv_counter_index_handle`、`tpm_clock_info: {hw_clock_ms, reset_count, restart_count, clock_safe_flag}`。
- **`nv_wear_protection_policy`**：`min_increment_interval_ms: 60000 [TO_VALIDATE]`、`max_increments_per_24h: 256 [TO_VALIDATE]`，仅允许 ForgetFence/Lease 纪元变更触发；四级离线租约上限与 `#3970` / `#3582`（`I-22`）对齐（`TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]`（暂定上限待 `#3582` 下 Owner I 校准）、`TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]`（经 `#3582` 下 Owner I 校准批准后严格短于 Tier 1）、`TIER_3_OS_KEYCHAIN_ONLY = 0` ms、`TIER_4_UNTRUSTED_SOFTWARE = 0` ms；在 `#3582` 完成 Owner I 版本化校准批准前，任何未校准的 Tier 1–2 数值上限均不具规范性效力；校准后 Tier 1–2 强制 `0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(tier)`，Tier 3–4 强制 `max_offline_witness_sync_lease_ms == 0`，缺失/未校准 `[TO_VALIDATE]`/越界上限一律 fail closed）。

## 2. `OfflineWitnessSyncLeaseV1`

- **必填字段**：`bound_capability_tier`、`bound_forget_fence_epoch`、`bound_witness_nv_floor`、`max_offline_witness_sync_lease_ms [TO_VALIDATE]`、`soft_renew_threshold_ratio: 0.70 [TO_VALIDATE]`、`cloud_witness_signature`。
- **`monotonic_lease_binding`**：`anchor_hw_clock_ms`、`anchor_reset_count`、`max_allowed_reset_delta: 16 [TO_VALIDATE]`、`max_wall_clock_skew_ms: 300000 [TO_VALIDATE]`（阻断墙上时钟回调续命）。

## 3. `HardwareRollbackQuarantineAdjudicationV1` 与显式错误码

- **裁决字段**：`target_isolation_state`（`QUARANTINED_LOCKED | QUARANTINED_READONLY_REDACTED | PERMANENT_WIPE_REQUIRED`）、`allow_local_self_heal: false`、`post_reconcile_forget_fence_sync: true`。
- **Fail-Closed 错误码**：`ERR_LHW_NV_COUNTER_REGRESSION`、`ERR_LHW_NV_INDEX_MISSING_OR_CLEARED`、`ERR_LHW_TPM_DA_LOCKOUT`、`ERR_LHW_CLOCK_ROLLBACK_OR_UNSAFE`、`ERR_LHW_OFFLINE_LEASE_EXPIRED`、`ERR_LHW_ATTESTATION_REVOKED_OR_INVALID`、`ERR_LHW_KEYCHAIN_CAPABILITY_DOWNGRADE`。

## 4. 可证伪红队验收门禁（`GATE-SEC19-02-01`..`06`）

1. **`GATE-SEC19-02-01`**：回滚本地规范存储/快照文件同时保持 TPM NV 计数更高，必须触发 `ERR_LHW_NV_COUNTER_REGRESSION` 并进入 `QUARANTINED_LOCKED`。
2. **`GATE-SEC19-02-02`**：将 OS 墙上时钟回拨超过 `max_wall_clock_skew_ms` 或令 `clock_safe_flag=false`，必须拒绝离线续命并触发 `ERR_LHW_CLOCK_ROLLBACK_OR_UNSAFE`。
3. **`GATE-SEC19-02-03`**：在 `TIER_3_OS_KEYCHAIN_ONLY` / `TIER_4_UNTRUSTED_SOFTWARE` 下伪造长周期离线租约或跳过云端对账，必须返回 `ERR_LHW_KEYCHAIN_CAPABILITY_DOWNGRADE` / `ERR_LHW_OFFLINE_LEASE_EXPIRED`。
4. **`GATE-SEC19-02-04`**：注入缺失 `pcr_or_boot_state_digest` 或吊销固件哈希的证明，必须返回 `ERR_LHW_ATTESTATION_REVOKED_OR_INVALID`。
5. **`GATE-SEC19-02-05`**：短时间高频写入压测验证 `nv_wear_protection_policy` 严格限流且触发 DA Lockout 时 fail-closed（`ERR_LHW_TPM_DA_LOCKOUT`）。
6. **`GATE-SEC19-02-06`**：双语镜像（`I-23`/`I-24`）、Stage 2 回链清单与 `[TO_VALIDATE]` 标注（`I-22`）100% 通过。
