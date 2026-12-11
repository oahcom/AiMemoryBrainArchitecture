---
document_metadata:
  steward: "Owner G (Storage / Context) / Owner D (Memory Brain) / Owner A (Architecture Governance)"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft F8 physical durability contract for Issue #3442 (SR18-04) awaiting formal approval."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Storage consistency: SQLiteDurabilityProfile-V1, fsync EIO zero-retry quarantine, WAL bound, and 6-point power-loss recovery contract"
    canonical_scope_id: "storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract"
    canonical_scope_keywords:
      - sqlite-durability-profile-v1
      - fsync-eio-quarantine
      - wal-checkpoint-bound
      - power-loss-fault-injection
      - f8-physical-consistency
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: "docs/en/10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md"
---
- Bilingual mirrors / 双语镜像: [English mirror](../docs/en/10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md) | [中文镜像](../docs/zh-CN/10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md)
# SQLiteDurabilityProfile-V1, fsync EIO Zero-Retry Quarantine, WAL Bound, and 6-Point Power-Loss Recovery Contract (F8 Closure)
- Document ID: STR-DURABILITY-V1-001
- Related Issue: `#3442` (`SR18-04`; orthogonal to `#3373` cross-engine logical transactions and `#3375` logical backup/export verification)
- Verified Baseline Commit: `origin/release/2026-12-10` (`f57ed70c859b0d061adc09b797e630a065c19847`)
- Governed Invariants: `I-01` (physical integrity of authoritative store), `I-20` (zero rollback/resurrection of ACKed Forget across any power-loss cut), `I-22` (hardware write-barrier attestation via `hardware_barrier_attestation_ref`), `I-23`/`I-24` (bilingual parity). Preserves the 24-invariant ceiling; introduces zero new top-level invariants.
- Stage-1 Zero-Collision Boundary: Standalone normative addendum for F8 physical durability; defers minimal back-links in `10-storage-consistency/storage-physical-consistency-contract.md` to Stage 2 after in-flight PR `#3291` merges.
## 1. Frozen `SQLiteDurabilityProfile-V1` Configuration
Every authoritative SQLite instance MUST enforce all settings below at startup (fail-closed if any requirement is unsupported or violated):
| Layer / Platform | Mandatory Setting / Barrier | Normative Purpose |
|---|---|---|
| SQLite Core PRAGMAs | `journal_mode = WAL`, `synchronous = FULL` | Ensures every commit frame reaches durable storage before ACK. |
| macOS / Darwin | `fullfsync = ON`, `checkpoint_fullfsync = ON` (`F_FULLFSYNC`) | Prevents volatile drive write-cache loss on Apple storage stacks. |
| POSIX (Linux / BSD) | Parent-directory `fsync()` after file create or atomic rename | Persists directory entry durability across power loss. |
| Windows | `FlushFileBuffers` barrier path | Enforces OS-level flush to physical media on commit and checkpoint. |
| Hardware Attestation (`I-22`) | Non-empty `hardware_barrier_attestation_ref` per deployment profile | Binds runtime profile to verified write-barrier hardware capability. |
## 2. `fsync` `EIO` Zero-Retry Quarantine Protocol (`QUARANTINED_FSYNC_EIO`)
Grounded in USENIX ATC '20 (Rebello et al.) and PostgreSQL `fsyncgate` findings, Linux marks dirty pages clean after `fsync()` returns `EIO`, making subsequent retries return false success while silently dropping committed data:
1. **Immediate Transition**: On any `EIO` (or equivalent `SQLITE_IOERR_FSYNC`) from `fsync`, `fdatasync`, `F_FULLFSYNC`, or `FlushFileBuffers`, the storage engine MUST immediately transition to `QUARANTINED_FSYNC_EIO` and execute `HALT_AND_QUARANTINE`.
2. **Strict Double-Zero Prohibition**: The engine MUST execute **zero `fsync()` retries** and MUST NOT **auto-truncate or delete the WAL file**.
3. **Recovery Boundary**: Exit from `QUARANTINED_FSYNC_EIO` is permitted ONLY via offline forensic inspection or full rebuild from a verified clean snapshot.
## 3. Bounded WAL Checkpoint Escalation & `SR18-01` Snapshot Alignment
1. **Hard Parameters**: `wal_autocheckpoint = 1000` (pages), `wal_soft_limit_mb = 64`, `wal_hard_limit_mb = 256`, and `max_read_snapshot_age_ms = 30_000` (30s).
2. **Layered Alignment with `SR18-01`**: `max_read_snapshot_age_ms = 30_000` governs **non-interactive / batch read snapshot eviction** to prevent WAL checkpoint starvation; interactive read-plane latency bounds remain governed by `SR18-01` (`max_read_snapshot_ms <= 2 * B_read_p99`) with zero conflict.
3. **Four-Step Escalation Ladder**:
   - Normal operation executes `PASSIVE` checkpoints (`wal_autocheckpoint = 1000`).
   - Reaching `wal_soft_limit_mb (64 MiB)` escalates to `FULL`.
   - Sustained growth evicts batch read snapshots exceeding `max_read_snapshot_age_ms (30_000 ms)` and executes `RESTART`.
   - Reaching `wal_hard_limit_mb (256 MiB)` executes `TRUNCATE`; if WAL still cannot be reclaimed, the store MUST fail closed with `ERR_WAL_BOUND_EXCEEDED`, rejecting normal writes while preserving read-only forensic diagnostics.
## 4. Six-Point Power-Loss Fault Injection Matrix (`FI-01..FI-06`)
| Cut ID | Power-Loss Injection Point | Mandatory Post-Recovery Invariant |
|---|---|---|
| `FI-01` | Mid-write of WAL frames before commit frame | `PRAGMA integrity_check == ok`; partial uncommitted transaction rolled back cleanly. |
| `FI-02` | After WAL commit frame written, before WAL `fsync` completes | `PRAGMA integrity_check == ok`; un-ACKed commit either cleanly absent or intact, zero corruption. |
| `FI-03` | After WAL `fsync` completes, before caller receives ACK | `PRAGMA integrity_check == ok`; committed transaction (including `I-20` Forget) durably preserved. |
| `FI-04` | Mid-checkpoint while copying WAL pages back to main DB | `PRAGMA integrity_check == ok`; resumable WAL replay without torn pages. |
| `FI-05` | After checkpoint page writeback, before main DB `fsync` | `PRAGMA integrity_check == ok`; WAL remains authoritative until main DB `fsync` completes. |
| `FI-06` | Interleaved WAL truncation/reset with new commits (incl. ACKed Forget) | `PRAGMA integrity_check == ok`; zero silent corruption and `0%` rollback of ACKed `I-20` Forget. |
## 5. Falsifiable Acceptance Gates (`GATE-SR-DUR-01..06`)
- `GATE-SR-DUR-01`: Startup self-check refuses boot whenever any `SQLiteDurabilityProfile-V1` PRAGMA, OS barrier, or `hardware_barrier_attestation_ref` is missing.
- `GATE-SR-DUR-02`: Fault-injected `fsync` `EIO` (`dm-flakey` / FUSE / hook) drives `100%` transition to `QUARANTINED_FSYNC_EIO`, `0` `fsync` retries, and zero WAL truncation.
- `GATE-SR-DUR-03`: Held long batch read snapshots under continuous writes trigger eviction at `max_read_snapshot_age_ms = 30_000`, escalate checkpoints, and keep WAL `<= 256 MiB` or deterministically return `ERR_WAL_BOUND_EXCEEDED`.
- `GATE-SR-DUR-04`: `FI-01..FI-06` power-loss simulation (ALICE / `dm-flakey` / write-reordering) achieves `100%` pass rate with `PRAGMA integrity_check == ok`.
- `GATE-SR-DUR-05`: `FI-01..FI-06` combined with `I-20` Forget writes yields `0%` rollback/resurrection of ACKed Forget transactions after crash recovery.
- `GATE-SR-DUR-06`: `docs/en/` and `docs/zh-CN/` mirrors achieve `100%` clause and gate-ID parity (`I-23`/`I-24`).
## 6. Primary Authoritative References
- SQLite: PRAGMA Statements (`sqlite.org/pragma.html`), Atomic Commit (`sqlite.org/atomiccommit.html`), Write-Ahead Logging (`sqlite.org/wal.html`), `sqlite3_wal_checkpoint_v2()` (`sqlite.org/c3ref/wal_checkpoint_v2.html`), How To Corrupt (`sqlite.org/howtocorrupt.html`), Result Codes (`sqlite.org/rescode.html`).
- Pillai et al. (USENIX OSDI '14): *All File Systems Are Not Created Equal*; Rebello et al. (USENIX ATC '20): *Can Applications Recover from fsync Failures?*; PostgreSQL Wiki: *Fsync Errors*; Microsoft Docs: `FlushFileBuffers`.
