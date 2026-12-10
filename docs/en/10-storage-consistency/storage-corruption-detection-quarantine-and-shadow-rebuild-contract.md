---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      last_verification_note: "Draft/Candidate Stage 1 EN mirror for Issue #3741; Owner acceptance and executable verification remain pending."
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
    canonical_status: Candidate
    canonical_scope: "Normative design contract for storage engine physical corruption detection, read-only quarantine, backup-poisoning firewall, and concurrent Fence-safe shadow rebuild (Issue #3741 / Wave SR24-05)"
    canonical_scope_id: "storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild"
    canonical_scope_keywords:
      - corruption-detection
      - cksumvfs
      - read-only-quarantine
      - backup-firewall
      - fts5-shadow-rebuild
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md"
---

# Storage Engine Physical Corruption Detection, Read-Only Quarantine & Concurrent External-Content Index Shadow-Rebuild Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture contract; not final SSOT until merged and accepted by Owners G, D, F, I, and A)
- Source: [Normative source specification](../../../10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md)
- Source revision: aabcf338122ad4fe56f1b7c6eb7c2242d033bfe2
- Tracking issue: `#3741` (`Wave SR24-05`, Owner G; co-signers D / F / I / A)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `10-storage-consistency/storage-physical-consistency-contract.md` (`L148`, `L220`, `L230`, `L261`, `L267-268`, `L300-304`, `L382-390`, `L410-428`) and `03-memory-brain/canonical-memory-store.md` (`L149`, `L169`, `L184`, `L193-197`, `L222`, `L235-236`) are deferred to a follow-up PR. Orthogonal to `SR18-04` (`#3442`), `SR19-06` (`#3460`), `SR21-06` (`#3519`), and `SR23-01` (`#3600`). Zero modifications to `crates/**`, `scripts/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.

## 1. Purpose, Invariants, and External Standards

This specification closes the `EVIDENCE_REQUIRED / FAIL` and `TO_VALIDATE` physical corruption, backup poisoning, and external-content FTS5 rebuild gaps by defining: (a) `TieredPhysicalIntegrityProbeContract` (`quick_check`, `integrity_check`, `cksumvfs`, FTS5 `rank=1`); (b) `StorageQuarantineAndBackupFirewallState`; and (c) `ConcurrentFenceSafeShadowRebuildContract`.

- **Invariants enforced:**
  - `I-05`: Derived external-content indexes MUST NOT serve stale, orphaned, or deleted entries when FTS5 cross-table invariants fail.
  - `I-14`: Physical corruption MUST NOT be silently converted into an empty store, speculative rollback, or unverified `.recover` restoration.
  - `I-16`: Incremental shadow-rebuild replay MUST be idempotent along contiguous `CanonicalCommitCursor` boundaries.
  - `I-20`: Shadow rebuild and quarantine clearance MUST verify Owner D `ForgetFence` so forgotten memories are never resurrected.
  - `I-22`: All uncalibrated probe intervals, I/O budgets, and cutover lock budgets MUST carry `[TO_VALIDATE]`.
  - `I-23` / `I-24`: Bilingual mirrors and normative identifiers MUST remain 1:1:1 synchronized.

- **External authoritative references:**
  - SQLite: [How To Corrupt An SQLite Database File](https://www.sqlite.org/howtocorrupt.html), [Pragma Statements](https://www.sqlite.org/pragma.html), [The Checksum VFS Shim (`cksumvfs`)](https://www.sqlite.org/cksumvfs.html), [FTS5 Extension §6.7](https://sqlite.org/fts5.html), [Result Codes](https://www.sqlite.org/rescode.html), [Recovering Data From A Corrupt SQLite Database](https://www.sqlite.org/recovery.html).
  - Bairavasundaram et al. (USENIX FAST '08): [An Analysis of Data Corruption in the Storage Stack](https://www.usenix.org/conference/fast-08/analysis-data-corruption-storage-stack).

## 2. `TieredPhysicalIntegrityProbeContract`

1. **Startup probe (`STARTUP_QUICK_CHECK`)**: Before serving reads or writes, the storage engine MUST execute `PRAGMA quick_check(1)` and verify `cksumvfs` activation (`reserve_bytes == 8`). Any non-`ok` result or missing `cksumvfs` activation MUST fail closed.
2. **Periodic deep probe (`PERIODIC_DEEP_INTEGRITY_CHECK [TO_VALIDATE]`)**: On a read-only snapshot connection throttled by `[TO_VALIDATE]` I/O and interval budgets, the engine MUST execute full `PRAGMA integrity_check` to catch index/table cross-page mismatches.
3. **External-content FTS5 probe (`FTS5_VTAB_INTEGRITY_CHECK`)**: For external-content (`content=`) FTS5 tables, the engine MUST execute `INSERT INTO <ft>(<ft>, rank) VALUES('integrity-check', 1)` to validate row-by-row parity against the canonical table, treating `SQLITE_CORRUPT_VTAB` (`267`) or `SQLITE_CORRUPT_INDEX` (`779`) as deterministic corruption.
4. **Checksum VFS (`PAGE_CHECKSUM_VFS_PROFILE`)**: A `cksumvfs` `SQLITE_IOERR_DATA` page-read error MUST be classified as deterministic physical corruption (`ERR_STORAGE_PAGE_CHECKSUM_MISMATCH`) and MUST NOT be masked by retries. CPU, I/O, and 8-byte/page space overhead remain `[TO_VALIDATE]` (`I-22`).

## 3. `StorageQuarantineAndBackupFirewallState`

1. **Failure-domain separation**:
   - `CORRUPT_DERIVED_INDEX_QUARANTINED`: Derived index corruption (`SQLITE_CORRUPT_VTAB`) MUST immediately detach the affected index from Recall while keeping the healthy canonical store operational.
   - `CORRUPT_CANONICAL_STORE_HALTED`: Canonical store corruption MUST immediately close all read-write connections and restrict forensics to `SQLITE_OPEN_READONLY`.
2. **Anti-backup-poisoning firewall**: Whenever state is not `HEALTHY`, the engine MUST enforce `backup_creation_allowed: false` and `backup_retention_eviction_frozen: true` (`ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED`) so corrupted pages never overwrite clean historical backups.
3. **Persistent sidecar & 6-proof clearance**: Quarantine state MUST be atomically persisted to an independent sidecar (`quarantine_state.json`) and MUST NOT auto-clear across restarts. Returning to `HEALTHY` MUST verify all 6 `clearance_gate_proof` items, including `salvage_recover_not_used_directly: true` (`.recover` output MUST NOT be promoted directly to `HEALTHY` because freelist salvage can resurrect deleted records) and Owner D `ForgetFence` + Owner I `PermissionEpoch` alignment (`I-14`, `I-20`).

## 4. `ConcurrentFenceSafeShadowRebuildContract`

1. **No in-place FTS5 rebuild**: Online in-place FTS5 `'rebuild'` MUST NOT run against live serving tables.
2. **Generational shadow population & Fence-checked replay**: The builder MUST create `<index_id>_shadow_g<gen>`, bulk-load from a read-only snapshot at `snapshot_base_cursor`, and idempotently replay deltas along contiguous `CanonicalCommitCursor` (`I-16`). Before each batch and before cutover, the builder MUST verify Owner D `ForgetFenceCursor` (`fence_generation`, `target_set_digest`); if `ForgetFence` advanced, cutover MUST abort (`ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE`) and re-filter (`I-05`, `I-20`).
3. **Atomic cutover**: Prior to cutover, the shadow table MUST pass `FTS5 integrity-check (rank=1)`. Active route pointer swap and `IndexWatermark` advancement MUST execute inside a bounded critical section (`cutover_lock_hold_budget_ms [TO_VALIDATE]`).

## 5. Fail-Closed Error Codes & Falsifiable Acceptance Gates

| Error Code | Trigger Condition | Mandatory Disposition |
| --- | --- | --- |
| `ERR_STORAGE_PAGE_CHECKSUM_MISMATCH` | `cksumvfs` page read returns `SQLITE_IOERR_DATA` | Enter `CORRUPT_CANONICAL_STORE_HALTED`; block writes & backups |
| `ERR_STORAGE_CANONICAL_INTEGRITY_FAILED` | Startup or periodic integrity probe returns non-`ok` | Enter `CORRUPT_CANONICAL_STORE_HALTED`; forbid direct `.recover` |
| `ERR_STORAGE_FTS5_VTAB_CORRUPT` | Query or `rank=1` check returns `SQLITE_CORRUPT_VTAB` | Enter `CORRUPT_DERIVED_INDEX_QUARANTINED`; detach from Recall |
| `ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED` | Attempted backup creation or clean-backup eviction while quarantined | Fail-closed reject; preserve clean historical baseline |
| `ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE` | Owner D `ForgetFence` advances during shadow cutover window | Abort cutover; re-run Fence filter before retry |
| `ERR_STORAGE_SHADOW_REBUILD_INTEGRITY_FAILED` | Shadow table fails `rank=1` or exhibits cursor gap | Discard shadow table; do not advance `IndexWatermark` |
| `ERR_STORAGE_QUARANTINE_CLEARANCE_UNVERIFIED` | Missing any of 6 `clearance_gate_proof` items or `.recover` used directly | Refuse return to `HEALTHY`; emit high-priority audit alert |

- `GATE-SR24-05-01`: Cold-page 1-bit flip injection under `cksumvfs` MUST return `ERR_STORAGE_PAGE_CHECKSUM_MISMATCH` on first read/probe and persist `quarantine_state.json`.
- `GATE-SR24-05-02`: Backup-poisoning firewall gate MUST reject 100% of new backup attempts (`ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED`) and freeze clean-backup eviction while quarantined.
- `GATE-SR24-05-03`: External-content FTS5 `rank=1` desync gate MUST isolate the derived index with zero ghost Recall hits and zero canonical write interruption.
- `GATE-SR24-05-04`: Concurrent `ForgetOperation` during shadow rebuild MUST trigger `ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE` and yield `0` forgotten hits after cutover.
- `GATE-SR24-05-05`: Restart & `.recover` clearance-block gate MUST reject unverified recovery (`ERR_STORAGE_QUARANTINE_CLEARANCE_UNVERIFIED`).
- `GATE-SR24-05-06`: Bilingual EN/ZH-CN mirror parity and `[TO_VALIDATE]` budget-tag conformance (`I-22`/`I-23`/`I-24`).
