---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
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
    canonical_scope: "consistency-recovery normative contract: local-monolith-lifecycle-graceful-drain-and-upgrade-contract"
    canonical_scope_id: "consistency-recovery/local-monolith-lifecycle-graceful-drain-and-upgrade-contract"
    canonical_scope_keywords:
      - "consistency-recovery"
      - "local-monolith-lifecycle-graceful-drain-and-upgrade-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/local-monolith-lifecycle-graceful-drain-and-upgrade-contract.md"
---

# Local-First Modular Monolith Process Lock, 6-Stage Startup Gate, Graceful Drain, and A/B Atomic Upgrade Rollback Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [10-storage-consistency/local-monolith-lifecycle-graceful-drain-and-upgrade-contract.md](../../../10-storage-consistency/local-monolith-lifecycle-graceful-drain-and-upgrade-contract.md)
- Source revision: 933ebe9f7071f3075fdba3e0e54ab7210c5cb25e

## 1. Scope and Non-Overlap Authority

This normative contract resolves `Wave SR23-06` (`I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; closing `ADR-TEC-009` / `TEC-016` and `runtime-overview.md` §18. Open Questions) by defining exclusive single-instance locking with network-FS rejection, the 6-stage startup gate preventing cold-start `I-20` bypass, 4-stage graceful drain with sleep/wake clock-jump revalidation, and TUF-style A/B atomic upgrade/rollback with durable anti-rollback epoch enforcement. Local IPC auth and secret zeroization are delegated to `SEC19-05 (#3585)`, and SQL DDL/D5 Blob GC to `SR23-01 (#3600)`. Planned Stage-2 anchors: `13-engineering-decisions/decision-register.md` and `05-memory-runtime/runtime-overview.md`.

## 2. `LocalMonolithStartupAndInstanceLockContractV1` (`I-13`, `I-20`)

1. Single-instance lock `runtime/instance.lock` uses OS-native non-blocking exclusive file locking with close-on-exec semantics; lock contention MUST fail closed with `ERR_MONO_LIFE_LOCK_HELD`. Network filesystems (NFS/SMB/CIFS) or unverifiable remote mounts MUST be explicitly rejected (`ERR_MONO_LIFE_UNSUPPORTED_FS`), and storage handles MUST NOT be inherited across child process spawn.
2. Strict 6-stage serial startup gate: `LOCK_ACQUIRE -> WAL_RECOVER -> SCHEMA_COMPAT -> WITNESS_FENCE_VERIFY -> WATERMARK_CATCHUP -> READY`. Stage failures MUST fail closed with `ERR_MONO_LIFE_WAL_CORRUPT`, `ERR_MONO_LIFE_SCHEMA_INCOMPATIBLE`, `ERR_MONO_LIFE_FENCE_VERIFY_FAILED`, or `ERR_MONO_LIFE_WATERMARK_TIMEOUT` respectively.
3. Before reaching `READY`, all business reads/writes MUST return `503 + ERR_MONO_LIFE_NOT_READY` (preventing cold-start `I-20`/`I-13` bypass); only liveness/readiness probes reporting `NOT_READY` and the current startup stage are permitted.

## 3. `GracefulDrainAndSleepWakeContractV1`

1. Four-stage drain (`total_budget_ms: 25000 [TO_VALIDATE]`): `MARK_DRAINING_AND_STOP_INGRESS -> DRAIN_INFLIGHT_AND_RECLAIM_LEASES -> STOP_OPTIONAL_INFERENCE_WORKER -> WAL_CHECKPOINT_AND_LOCK_RELEASE`. Upon entering `MARK_DRAINING_AND_STOP_INGRESS`, new business requests MUST be rejected with `ERR_MONO_LIFE_DRAINING`.
2. Before lock release, the runtime MUST execute a full durable log-truncation checkpoint and durably persist `clean_shutdown_marker`. If draining or checkpointing exceeds `total_budget_ms`, the runtime MUST emit `ERR_MONO_LIFE_DRAIN_TIMEOUT`, omit `clean_shutdown_marker` so the next boot runs full `WAL_RECOVER`, and exit non-zero.
3. On OS sleep/wake clock-jump detection (monotonic-vs-wall-clock divergence or wall-clock jump exceeding threshold `[TO_VALIDATE]`), the runtime MUST pause lease-dependent admission and force re-verification of all active leases, offline witness leases, and `ForgetFence` state, immediately invalidating expired leases (`I-13`, `I-20`).

## 4. `AtomicUpgradeAndRollbackGuardContractV1` (`I-16`, `I-22`)

1. TUF-style `UpgradeBundleManifestV1` (`monotonic_bundle_epoch`, `expires_at_utc`, Ed25519 signature) drives A/B slots (`slot_a`/`slot_b`) and atomic `active_slot.json`: `PRE_UPGRADE_QUIESCE -> SNAPSHOT_AND_MIGRATE -> ATOMIC_SLOT_SWITCH -> TRIAL_BOOT (max_attempts: 2, soak_seconds: 30 [TO_VALIDATE]) -> COMMITTED | ROLLBACK_EXEC`.
2. **Authoritative Anti-Rollback & Freeze Protection**: `active_slot.json` is the single durable authority for `committed_bundle_epoch` and `rejected_bundle_epochs` (updated only via temp-file write + durable flush + atomic rename + parent-directory flush). Before `PRE_UPGRADE_QUIESCE`, the updater MUST verify the Ed25519 signature, enforce strict monotonicity (`manifest.monotonic_bundle_epoch > committed_bundle_epoch`), reject any epoch in `rejected_bundle_epochs`, and enforce freshness (`now_utc < manifest.expires_at_utc`). Any signature, stale/equal epoch, expired manifest, or epoch-state read/write failure MUST fail closed with `ERR_MONO_LIFE_UPGRADE_VERIFY_FAILED` without mutating active slots.
3. **Crash & Rollback Epoch Monotonicity**: `committed_bundle_epoch` MUST advance only upon durable transition to `COMMITTED` after `TRIAL_BOOT` completes `soak_seconds`. On `TRIAL_BOOT` failure (`ERR_MONO_LIFE_UPGRADE_TRIAL_FAILED`), crash during trial, or `ROLLBACK_EXEC`, the prior healthy slot and pre-upgrade snapshot MUST be restored idempotently while `committed_bundle_epoch` MUST NOT regress below its previously committed floor (and the failed trial epoch is recorded in `rejected_bundle_epochs`). If the pre-upgrade snapshot is missing or unverifiable, `ROLLBACK_EXEC` MUST fail closed with `ERR_MONO_LIFE_ROLLBACK_SNAPSHOT_MISSING`.
4. Explicit error codes: `ERR_MONO_LIFE_LOCK_HELD`, `ERR_MONO_LIFE_UNSUPPORTED_FS`, `ERR_MONO_LIFE_NOT_READY`, `ERR_MONO_LIFE_WAL_CORRUPT`, `ERR_MONO_LIFE_SCHEMA_INCOMPATIBLE`, `ERR_MONO_LIFE_FENCE_VERIFY_FAILED`, `ERR_MONO_LIFE_WATERMARK_TIMEOUT`, `ERR_MONO_LIFE_DRAINING`, `ERR_MONO_LIFE_DRAIN_TIMEOUT`, `ERR_MONO_LIFE_UPGRADE_VERIFY_FAILED`, `ERR_MONO_LIFE_UPGRADE_TRIAL_FAILED`, `ERR_MONO_LIFE_ROLLBACK_SNAPSHOT_MISSING`.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR23-06-01` | Concurrent dual-instance start and NFS/SMB path return `ERR_MONO_LIFE_LOCK_HELD` and `ERR_MONO_LIFE_UNSUPPORTED_FS`. |
| `GATE-SR23-06-02` | Reads/writes before `WITNESS_FENCE_VERIFY` completes return `503 + ERR_MONO_LIFE_NOT_READY` (`0` cold-start forget leaks). |
| `GATE-SR23-06-03` | `SIGTERM` drain rejects new ingress with `ERR_MONO_LIFE_DRAINING`, finishes in-flight work, completes a full durable log-truncation checkpoint, and persists `clean_shutdown_marker`. |
| `GATE-SR23-06-04` | Simulated OS sleep/wake clock jump forces active-lease and `ForgetFence` revalidation and invalidates expired leases immediately. |
| `GATE-SR23-06-05` | Two consecutive `TRIAL_BOOT` failures idempotently roll back to the prior healthy slot and pre-upgrade snapshot without regressing `committed_bundle_epoch` (`I-16`); validly signed stale (`monotonic_bundle_epoch <= committed_bundle_epoch`), expired (`now_utc >= expires_at_utc`), or epoch-unreadable upgrades fail closed with `ERR_MONO_LIFE_UPGRADE_VERIFY_FAILED`. |
| `GATE-SR23-06-06` | `I-23`/`I-24` bilingual parity passes 100%. |
