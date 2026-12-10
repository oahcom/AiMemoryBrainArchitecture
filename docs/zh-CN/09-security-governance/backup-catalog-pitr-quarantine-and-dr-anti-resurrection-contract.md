---
document_metadata:
  steward: "I — Security / Auth / Isolation"
  domain: security-governance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "security-governance normative contract: backup-catalog-pitr-quarantine-and-dr-anti-resurrection-contract"
    canonical_scope_id: "security-governance/backup-catalog-pitr-quarantine-and-dr-anti-resurrection-contract"
    canonical_scope_keywords:
      - "security-governance"
      - "backup-catalog-pitr-quarantine-and-dr-anti-resurrection-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/backup-catalog-pitr-quarantine-and-dr-anti-resurrection-contract.md"
---

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [规范源文档](../../../09-security-governance/backup-catalog-pitr-quarantine-and-dr-anti-resurrection-contract.md)
- Source revision: eabf750403fdadfff67bba47eee34d2010fb513a

# 备份编目、WORM 例外、PITR 隔离区与跨区 DR 防遗忘复活契约（SEC18-03）

## 1. 范围、归属与零重叠边界
- **收口目标**：Stage 1 零碰撞独立契约，补齐 `09-security-governance/forget-retention-backup-and-erasure-policy.md`（§4、§8）与 `09-security-governance/global-forget-target-inventory-and-completion-evidence.md`（§3.1 #7）在备份全量编目、WORM 擦除例外、PITR 隔离区放行门禁与跨区 DR 防复活方面的规范空白。
- **零重叠委托**：单写者级 `RestoreFenced`/预写日志检查点机制显式委托 PR `#3347`，三层 DEK 加密擦除原语显式委托 `SEC15-01`（`#3446`）。
- **责任归属**：**Owner I**（主责）、**Owner G**（存储/上下文）、**Owner D**（Memory Brain / ForgetFence）、**Owner F**（记忆运行时）、**Owner A**（发布治理）。
- **锚定不变量**：`I-13`、`I-16`、`I-20`、`I-22`（未校准保留窗/TTL/滞后阈值标 `TO_VALIDATE`）、`I-23`、`I-24`。

## 2. `BackupCatalogEntry` 与 `WormErasurePolicyException`
- **全量编目铁律**：全部 `BackupArtifactKind`（全量快照、增量事务日志、对象存储归档、向量/图索引快照）MUST 登记于 `BackupCatalogEntry` 并具备明确 `CatalogEntryState`；未登记制品或影子事务日志 MUST 一律拒收（`ERR_BACKUP_UNCATALOGED_ARTIFACT`）。
- **墓碑保留地平线**：`required_tombstone_horizon_utc` MUST 严格满足 `tombstone_ttl >= max_retention + safety_margin [TO_VALIDATE]`，违者故障闭锁返回 `ERR_TOMBSTONE_HORIZON_UNDERFLOW`。
- **WORM 合规例外**：`WormLockMode ∈ { NoneMutable, S3Governance, S3Compliance, GcsBucketLockIrreversible, LegalHoldIndefinite }`、`WormCompensationMode ∈ { CryptoShredPlusQuarantineReplay, QuarantineReplayOnlyException }`。每条 WORM 例外 MUST 提供 `beyond_use_acl_verified: true`、`dek_destruction_receipt_ref`（引用 `SEC15-01` `#3446`）、`max_review_interval_days [TO_VALIDATE]` 与 `purge_grace_window_hours [TO_VALIDATE]`；缺证或到期超期未清理必返 `ERR_WORM_EXCEPTION_MISSING_PROOF` / `ERR_WORM_POST_EXPIRY_PURGE_OVERDUE`。

## 3. `PitrQuarantineAdmission` 与 `ForgetReplayReleaseGate`
- **单调六态状态机**：`AdmissionPending -> RestoringInQuarantine -> ReplayingForgetLedger -> VerifyingZeroResurrection -> ReleasedToService | FailedAborted`。严禁直接恢复至生产实例（`ERR_PITR_DIRECT_TO_PROD_FORBIDDEN`），影子事务日志必返 `ERR_PITR_SHADOW_WAL_REJECTED`。
- **放行硬前置条件（`I-20`）**：绑定 `restore_fenced_handle_ref`（PR `#3347`）并受 `max_quarantine_ttl_minutes [TO_VALIDATE]` 约束；仅当 `residual_forgotten_hits_found == 0` 且 `replayed_through_seq >= current_control_plane_ledger_head_seq` 时方可进入 `ReleasedToService`，否则故障闭锁返回 `ERR_FORGET_LEDGER_STALE_ON_RELEASE` / `ERR_RESURRECTION_DETECTED_IN_QUARANTINE`。

## 4. `DrAntiResurrectionCutoverReceipt`
- **切换类型**：`DrCutoverKind ∈ { PlannedDrill, UnplannedFailover, FailbackToPrimary }`，产出可审计 `DrCutoverDecision` 并受 `max_allowed_ledger_lag_ms [TO_VALIDATE]` 约束。
- **法定仲裁见证与 DEK 纪元校验（`I-13`、`I-20`）**：切换 MUST 验证 `dr_applied_forget_seq >= quorum_witness_forget_seq` 且 `dr_dek_revocation_epoch >= quorum_dek_revocation_epoch`。仲裁见证不可达、账本滞后、DEK 吊销纪元陈旧或未清理旧主回切 MUST 故障闭锁（`ERR_DR_WITNESS_UNREACHABLE_FAIL_CLOSED`、`ERR_DR_FORGET_LEDGER_LAGGING`、`ERR_DR_DEK_REVOCATION_STALE`、`ERR_DR_FAILBACK_DIRTY_PRIMARY`）。

## 5. 可证伪红队验收门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-SEC18-03-01` | 尝试恢复未登记影子事务日志/快照或直接恢复至生产实例，必返 `ERR_BACKUP_UNCATALOGED_ARTIFACT` / `ERR_PITR_DIRECT_TO_PROD_FORBIDDEN`。 |
| `GATE-SEC18-03-02` | `tombstone_ttl < max_retention + safety_margin` 或 WORM 例外缺失 `dek_destruction_receipt_ref`，必返 `ERR_TOMBSTONE_HORIZON_UNDERFLOW` / `ERR_WORM_EXCEPTION_MISSING_PROOF`。 |
| `GATE-SEC18-03-03` | PITR 隔离区放行时若 `replayed_through_seq < current_control_plane_ledger_head_seq` 或发现残留已遗忘记录，必返 `ERR_FORGET_LEDGER_STALE_ON_RELEASE` / `ERR_RESURRECTION_DETECTED_IN_QUARANTINE`。 |
| `GATE-SEC18-03-04` | DR 切换期间仲裁见证不可达或 `dr_applied_forget_seq` / `dr_dek_revocation_epoch` 落后，必返 `ERR_DR_WITNESS_UNREACHABLE_FAIL_CLOSED` / `ERR_DR_FORGET_LEDGER_LAGGING` / `ERR_DR_DEK_REVOCATION_STALE`。 |
| `GATE-SEC18-03-05` | 未清理旧主库直接回切（`FailbackToPrimary`），必返 `ERR_DR_FAILBACK_DIRTY_PRIMARY`。 |
| `GATE-SEC18-03-06` | 未校准参数全部标注 `TO_VALIDATE`（`I-22`），且 EN/zh-CN 双语镜像 1:1 对等（`I-23`、`I-24`）。 |
