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
      last_verification_note: "English mirror of 10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md for Issue #3442 (SR18-04)."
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
    source: "10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md"
---
# SQLiteDurabilityProfile-V1, fsync EIO Zero-Retry Quarantine, WAL Bound, and 6-Point Power-Loss Recovery Contract (F8 Closure)
- Document ID: STR-DURABILITY-V1-001
- Source: [Normative source specification](../../../10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md)
- Source revision: 87979ccc17ac501cac266c6277030e0996707394
- Chinese counterpart: [SQLiteDurabilityProfile-V1、fsync EIO 零重试隔离、WAL 有界与 6 点断电恢复契约（F8 闭环）](../../zh-CN/10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md)
- Related Issue: `#3442` (`SR18-04`; orthogonal to `#3373` and `#3375`)
- Verified Baseline Commit: `origin/release/2026-12-10` (`f57ed70c859b0d061adc09b797e630a065c19847`)
- Governed Invariants: `I-01`, `I-20`, `I-22` (`hardware_barrier_attestation_ref`), `I-23`/`I-24` (24-invariant ceiling preserved; zero new top-level invariants).
## 1. Frozen `SQLiteDurabilityProfile-V1` Configuration
| Layer / Platform | Mandatory Setting / Barrier | Normative Purpose |
|---|---|---|
| SQLite Core PRAGMAs (MUST enforce at startup) | `journal_mode = WAL`, `synchronous = FULL` | Ensures commit frames reach durable storage before ACK. |
| macOS / Darwin | `fullfsync = ON`, `checkpoint_fullfsync = ON` (`F_FULLFSYNC`) | Prevents volatile drive write-cache loss. |
| POSIX (Linux / BSD) | Parent-directory `fsync()` after file create or atomic rename | Persists directory entry durability across power loss. |
| Windows | `FlushFileBuffers` barrier path | Enforces OS-level flush to physical media. |
| Hardware Attestation (`I-22`) | Non-empty `hardware_barrier_attestation_ref` per deployment profile | Binds profile to verified hardware write-barrier capability. |
## 2. `fsync` `EIO` Zero-Retry Quarantine Protocol (`QUARANTINED_FSYNC_EIO`)
1. **Immediate Transition**: On any `EIO` (or `SQLITE_IOERR_FSYNC`) from `fsync`, `fdatasync`, `F_FULLFSYNC`, or `FlushFileBuffers`, MUST immediately enter `QUARANTINED_FSYNC_EIO` and execute `HALT_AND_QUARANTINE`.
2. **Double-Zero Prohibition**: MUST execute **zero `fsync()` retries** (preventing Linux clean-page false success) and MUST NOT **auto-truncate or delete the WAL file**.
3. **Recovery Boundary**: Exit only via offline forensic recovery or rebuild from a verified clean snapshot.
## 3. Bounded WAL Checkpoint Escalation & `SR18-01` Alignment
- Hard parameters: `wal_autocheckpoint = 1000` (pages), `wal_soft_limit_mb = 64`, `wal_hard_limit_mb = 256`, non-interactive/batch read snapshot eviction ceiling `max_read_snapshot_age_ms = 30_000` (layered cleanly with `SR18-01` interactive `max_read_snapshot_ms <= 2 * B_read_p99`).
- Escalation ladder: `PASSIVE` -> `FULL` at `64 MiB` -> evict expired batch read snapshots + `RESTART` -> `TRUNCATE` at `256 MiB` -> MUST fail closed with `ERR_WAL_BOUND_EXCEEDED` rejecting normal writes while preserving read-only diagnostics.
## 4. Six-Point Power-Loss Fault Injection Matrix (`FI-01..FI-06`)
| Cut ID | Injection Point | Mandatory Post-Recovery Invariant |
|---|---|---|
| `FI-01` | Mid-write of WAL frames | `PRAGMA integrity_check == ok`; clean rollback of uncommitted tx. |
| `FI-02` | After WAL commit frame, before WAL `fsync` | `PRAGMA integrity_check == ok`; zero corruption. |
| `FI-03` | After WAL `fsync`, before caller ACK | `PRAGMA integrity_check == ok`; committed tx (incl. `I-20` Forget) preserved. |
| `FI-04` | Mid-checkpoint writeback to main DB | `PRAGMA integrity_check == ok`; resumable WAL replay. |
| `FI-05` | After checkpoint writeback, before main DB `fsync` | `PRAGMA integrity_check == ok`; WAL remains authoritative. |
| `FI-06` | Interleaved WAL truncation/reset with new commits (incl. ACKed Forget) | `PRAGMA integrity_check == ok`; zero corruption, `0%` rollback of ACKed `I-20` Forget. |
## 5. Falsifiable Acceptance Gates (`GATE-SR-DUR-01..06`)
- `GATE-SR-DUR-01`: Startup rejects boot if any `SQLiteDurabilityProfile-V1` PRAGMA, OS barrier, or `hardware_barrier_attestation_ref` is absent.
- `GATE-SR-DUR-02`: Injected `fsync` `EIO` yields `100%` `QUARANTINED_FSYNC_EIO`, `0` retries, zero WAL truncation.
- `GATE-SR-DUR-03`: Long batch snapshots evict at `30_000 ms`; WAL peak stays `<= 256 MiB` or returns `ERR_WAL_BOUND_EXCEEDED`.
- `GATE-SR-DUR-04`: `FI-01..FI-06` simulation passes `100%` with zero corruption.
- `GATE-SR-DUR-05`: `FI-01..FI-06` + `I-20` Forget yields `0%` rollback of ACKed Forget transactions.
- `GATE-SR-DUR-06`: EN/ZH mirrors achieve `100%` clause and gate-ID parity (`I-23`/`I-24`).
## 6. Primary Authoritative References
- SQLite (`pragma.html`, `atomiccommit.html`, `wal.html`, `sqlite3_wal_checkpoint_v2`, `howtocorrupt.html`, `rescode.html`); Pillai et al. (USENIX OSDI '14); Rebello et al. (USENIX ATC '20); PostgreSQL Wiki (*Fsync Errors*); Microsoft Docs (`FlushFileBuffers`).
