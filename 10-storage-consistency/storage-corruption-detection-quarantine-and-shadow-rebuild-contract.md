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
      last_verification_note: "Draft/Candidate Stage 1 normative design specification for Issue #3741 (SR24-05); Owner acceptance and executable verification remain pending."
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
    canonical_scope: "Normative design contract for storage engine physical corruption detection, read-only quarantine, anti-backup-poisoning firewall, and concurrent shadow rebuild (Issue #3741 / Wave SR24-05)"
    canonical_scope_id: "consistency-recovery/storage-corruption-detection-quarantine-shadow-rebuild"
    canonical_scope_keywords:
      - "storage-corruption-detection"
      - "read-only-quarantine"
      - "shadow-rebuild"
      - "sr24-05"
      - "issue-3741"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md"
---
# Storage Engine Physical Corruption Detection, Read-Only Quarantine, and Concurrent Shadow-Rebuild Contract (SR24-05)

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3741` (`SR24-05`, Owner G; co-sign Owners D/F/I/A).
- **Stage 1 Scope**: Normative standalone contract for tiered physical corruption probing (`quick_check`/`integrity_check`/page-checksum verification/external-lexical cross-table check), dual-state quarantine with an anti-backup-poisoning firewall, and concurrent `CanonicalCommitCursor` + `ForgetFence`-safe shadow rebuild with atomic cutover.
- **Explicit Non-Overlap**: Delegates embedded store flush EIO and 6-point journal power-loss recovery to `SR18-04 (#3442)`, lexical-index physical erasure and CJK tokenization to `SR19-06 (#3460)`, DF-05 acceptance mapping to `SR21-06 (#3519)`, and CAS Blob atomic writes to `SR23-01 (#3600)`. Stage 2 back-links target `storage-physical-consistency-contract.md` and `canonical-memory-store.md`.
- **Governing Invariants**: `I-05`, `I-14`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated deep-check cadences, I/O budgets, `cksumvfs` overhead, and cutover lock budgets are tagged `[TO_VALIDATE]`.

## 2. `TieredPhysicalIntegrityProbeContract`
1. **Startup & Periodic Checks**: `STARTUP_QUICK_CHECK` runs structural header quick-check and verifies page-level checksums (`reserve_bytes == 8`) before serving. `PERIODIC_DEEP_INTEGRITY_CHECK [TO_VALIDATE]` executes full deep structural integrity verification on a throttled read-only snapshot connection.
2. **External-Content Lexical Cross-Table Check**: `LEXICAL_INDEX_INTEGRITY_CHECK` MUST run cross-table inverted-index integrity verification against the external canonical table to detect virtual-table/index-store corruption.
3. **Checksum VFS Profile**: `PAGE_CHECKSUM_VFS_PROFILE` treats `SQLITE_IOERR_DATA` as deterministic physical corruption (never masked by retries); CPU/IO/space overhead is `[TO_VALIDATE]` (`I-22`).

## 3. `StorageQuarantineAndBackupFirewallState`
1. **Derived vs Canonical Quarantine**: Separates `CORRUPT_DERIVED_INDEX_QUARANTINED` (canonical store remains read/write; damaged index removed from Recall) from `CORRUPT_CANONICAL_STORE_HALTED` (writers closed; `SQLITE_OPEN_READONLY` forensic access only).
2. **Anti-Backup-Poisoning Firewall**: In any non-`HEALTHY` state, `backup_creation_allowed: false` and `backup_retention_eviction_frozen: true` protect clean historical backups from overwrite.
3. **Persistent Sidecar & 6-Item Clearance Proof**: Quarantine state persists atomically to `quarantine_state.json` (never auto-cleared on restart). Returning to `HEALTHY` requires all 6 `clearance_gate_proof` checks, including `salvage_recover_not_used_directly: true` (banning direct raw-salvage recovery promotion) plus D `ForgetFence` and I `PermissionEpoch` alignment (`I-14`, `I-20`).

## 4. `ConcurrentFenceSafeShadowRebuildContract`
1. **Generational Shadow Table**: In-place online lexical-index `'rebuild'` is forbidden. Build `<index_id>_shadow_g<gen>` from read-only snapshot `snapshot_base_cursor`.
2. **Contiguous Replay & Fence Verification**: Replay deltas idempotently along contiguous `CanonicalCommitCursor` (`I-16`), verifying live D `ForgetFenceCursor` (`fence_generation` + `target_set_digest`) per batch and pre-cutover (`I-05`, `I-20`).
3. **Verified Atomic Cutover**: Require `LEXICAL_INDEX_INTEGRITY_CHECK` PASS, then atomically swap the active route pointer and advance `IndexWatermark` within `cutover_lock_hold_budget_ms [TO_VALIDATE]`.

## 5. Normative Fail-Closed Error Codes
- `ERR_STORAGE_PAGE_CHECKSUM_MISMATCH`: `cksumvfs` returned `SQLITE_IOERR_DATA` -> `CORRUPT_CANONICAL_STORE_HALTED`, block writes/backups.
- `ERR_STORAGE_CANONICAL_INTEGRITY_FAILED`: Startup/periodic integrity check non-`ok` -> `CORRUPT_CANONICAL_STORE_HALTED`, ban `.recover`.
- `ERR_STORAGE_FTS5_VTAB_CORRUPT`: Query or `rank=1` check returned `SQLITE_CORRUPT_VTAB` -> `CORRUPT_DERIVED_INDEX_QUARANTINED`.
- `ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED`: Backup creation or clean-backup eviction attempted while quarantined -> fail-closed.
- `ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE`: D `ForgetFence` advanced during cutover -> abort cutover, re-filter, retry.
- `ERR_STORAGE_SHADOW_REBUILD_INTEGRITY_FAILED`: Shadow `rank=1` failed or cursor gap observed -> discard shadow, never advance watermark.
- `ERR_STORAGE_QUARANTINE_CLEARANCE_UNVERIFIED`: Missing 6-item `clearance_gate_proof` or `.recover` salvage attempted -> deny `HEALTHY`.

## 6. Verification Gates
- `GATE-SR24-05-01`: `cksumvfs` cold-page 1-bit flip -> `ERR_STORAGE_PAGE_CHECKSUM_MISMATCH` and persistent sidecar quarantine.
- `GATE-SR24-05-02`: Anti-backup-poisoning gate (`100%` new backups return `ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED`; zero clean-backup overwrite).
- `GATE-SR24-05-03`: External-content lexical-index integrity drift local quarantine (zero ghost Recall hits; canonical store uninterrupted).
- `GATE-SR24-05-04`: Concurrent shadow rebuild + `ForgetOperation` chaos test (`0` resurrected entries; automatic re-filter on `ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE`).
- `GATE-SR24-05-05`: Restart non-auto-clear and `.recover` rejection (`ERR_STORAGE_QUARANTINE_CLEARANCE_UNVERIFIED`).
- `GATE-SR24-05-06`: Bilingual parity and `[TO_VALIDATE]` budget annotation check (`I-22`/`I-23`/`I-24`).
