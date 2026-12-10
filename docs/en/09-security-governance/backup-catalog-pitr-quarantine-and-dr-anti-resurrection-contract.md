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
- Source: [Normative source specification](../../../09-security-governance/backup-catalog-pitr-quarantine-and-dr-anti-resurrection-contract.md)
- Source revision: eabf750403fdadfff67bba47eee34d2010fb513a

# Backup Catalog, WORM Exception, PITR Quarantine & Cross-Region DR Anti-Resurrection Contract (SEC18-03)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract resolving backup cataloging, WORM erasure exceptions, PITR quarantine release gating, and cross-region DR anti-resurrection gaps in `09-security-governance/forget-retention-backup-and-erasure-policy.md` (§4, §8) and `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (§3.1 #7).
- **Zero-Overlap Delegation**: Single-writer `RestoreFenced`/write-ahead log checkpointing is delegated to PR `#3347`, and 3-tier DEK crypto-shredding primitives to `SEC15-01` (`#3446`).
- **Owners**: **Owner I** (primary), **Owner G** (Storage/Context), **Owner D** (Memory Brain / ForgetFence), **Owner F** (Memory Runtime), **Owner A** (Release Governance).
- **Invariants**: `I-13`, `I-16`, `I-20`, `I-22` (uncalibrated horizons/TTLs/lags marked `TO_VALIDATE`), `I-23`, `I-24`.

## 2. `BackupCatalogEntry` & `WormErasurePolicyException`
- **Catalog Mandate**: Every `BackupArtifactKind` (full snapshot, incremental transaction log, object-store archive, vector/graph index snapshot) MUST be registered in `BackupCatalogEntry` with explicit `CatalogEntryState`; any uncataloged artifact or shadow transaction log MUST be rejected (`ERR_BACKUP_UNCATALOGED_ARTIFACT`).
- **Tombstone Horizon Invariant**: `required_tombstone_horizon_utc` MUST satisfy `tombstone_ttl >= max_retention + safety_margin [TO_VALIDATE]`; violations fail closed with `ERR_TOMBSTONE_HORIZON_UNDERFLOW`.
- **WORM Exceptions**: `WormLockMode ∈ { NoneMutable, S3Governance, S3Compliance, GcsBucketLockIrreversible, LegalHoldIndefinite }` and `WormCompensationMode ∈ { CryptoShredPlusQuarantineReplay, QuarantineReplayOnlyException }`. Every WORM exception MUST carry `beyond_use_acl_verified: true`, `dek_destruction_receipt_ref` (referencing `SEC15-01` `#3446`), `max_review_interval_days [TO_VALIDATE]`, and `purge_grace_window_hours [TO_VALIDATE]`; missing proofs or overdue post-expiry purges fail closed (`ERR_WORM_EXCEPTION_MISSING_PROOF`, `ERR_WORM_POST_EXPIRY_PURGE_OVERDUE`).

## 3. `PitrQuarantineAdmission` & `ForgetReplayReleaseGate`
- **Monotonic 6-State Machine**: `AdmissionPending -> RestoringInQuarantine -> ReplayingForgetLedger -> VerifyingZeroResurrection -> ReleasedToService | FailedAborted`. Direct restore to production is strictly forbidden (`ERR_PITR_DIRECT_TO_PROD_FORBIDDEN`); shadow transaction logs fail with `ERR_PITR_SHADOW_WAL_REJECTED`.
- **Hard Release Preconditions (`I-20`)**: Bound via `restore_fenced_handle_ref` (PR `#3347`) and bounded by `max_quarantine_ttl_minutes [TO_VALIDATE]`. Transition to `ReleasedToService` is allowed ONLY when `residual_forgotten_hits_found == 0` AND `replayed_through_seq >= current_control_plane_ledger_head_seq`; violations fail closed (`ERR_FORGET_LEDGER_STALE_ON_RELEASE`, `ERR_RESURRECTION_DETECTED_IN_QUARANTINE`).

## 4. `DrAntiResurrectionCutoverReceipt`
- **Cutover Kinds**: `DrCutoverKind ∈ { PlannedDrill, UnplannedFailover, FailbackToPrimary }`, emitting an auditable `DrCutoverDecision` bounded by `max_allowed_ledger_lag_ms [TO_VALIDATE]`.
- **Quorum Witness & DEK Epoch Verification (`I-13`, `I-20`)**: Cutover MUST verify `dr_applied_forget_seq >= quorum_witness_forget_seq` AND `dr_dek_revocation_epoch >= quorum_dek_revocation_epoch`. Unreachable witness, lagging ledger, stale DEK epoch, or unpurged dirty primary failback MUST fail closed (`ERR_DR_WITNESS_UNREACHABLE_FAIL_CLOSED`, `ERR_DR_FORGET_LEDGER_LAGGING`, `ERR_DR_DEK_REVOCATION_STALE`, `ERR_DR_FAILBACK_DIRTY_PRIMARY`).

## 5. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-SEC18-03-01` | Restoring an uncataloged shadow transaction log/snapshot or attempting direct-to-production restore returns `ERR_BACKUP_UNCATALOGED_ARTIFACT` / `ERR_PITR_DIRECT_TO_PROD_FORBIDDEN`. |
| `GATE-SEC18-03-02` | `tombstone_ttl < max_retention + safety_margin` or WORM exception missing `dek_destruction_receipt_ref` returns `ERR_TOMBSTONE_HORIZON_UNDERFLOW` / `ERR_WORM_EXCEPTION_MISSING_PROOF`. |
| `GATE-SEC18-03-03` | PITR release with `replayed_through_seq < current_control_plane_ledger_head_seq` or `residual_forgotten_hits_found > 0` returns `ERR_FORGET_LEDGER_STALE_ON_RELEASE` / `ERR_RESURRECTION_DETECTED_IN_QUARANTINE`. |
| `GATE-SEC18-03-04` | Unreachable quorum witness or lagging `dr_applied_forget_seq` / `dr_dek_revocation_epoch` fails closed (`ERR_DR_WITNESS_UNREACHABLE_FAIL_CLOSED`, `ERR_DR_FORGET_LEDGER_LAGGING`, `ERR_DR_DEK_REVOCATION_STALE`). |
| `GATE-SEC18-03-05` | Attempting `FailbackToPrimary` to an unpurged dirty primary returns `ERR_DR_FAILBACK_DIRTY_PRIMARY`. |
| `GATE-SEC18-03-06` | All uncalibrated parameters carry `TO_VALIDATE` (`I-22`), with 1:1 EN/zh-CN mirror parity (`I-23`, `I-24`). |
