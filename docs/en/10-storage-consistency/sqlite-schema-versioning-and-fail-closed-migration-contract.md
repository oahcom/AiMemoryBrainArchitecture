---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3225"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of SQLite schema versioning and fail-closed migration contract (#3225)."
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
    source: "10-storage-consistency/sqlite-schema-versioning-and-fail-closed-migration-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/sqlite-schema-versioning-and-fail-closed-migration-contract.md"
---
# SQLite Schema Versioning and Fail-Closed Migration Contract

- Source: [Normative source specification](../../../10-storage-consistency/sqlite-schema-versioning-and-fail-closed-migration-contract.md)
- Source revision: 3a9961d22e4aa38464f07deb0c429aa88c7dac54
- Chinese counterpart: [SQLite Schema 显式版本演进与防自愈 Fail-Closed 迁移契约](../../zh-CN/10-storage-consistency/sqlite-schema-versioning-and-fail-closed-migration-contract.md)

**Authority & Scope:** Pure-architecture normative specification under `10-storage-consistency/` closing Issue #3225 (superseding closed #3133), anchored strictly to `origin/release/2026-12-09` (`9d81638ecac5920e8da727368d603fe0273b8f14`). Orthogonal to A1 (#3220) cryptographic signature boundaries: a Schema Manifest SHA-256 Fingerprint validates structural integrity only and MUST NEVER substitute for cryptographic signatures. Rust crate implementations remain out of scope (`rust-impl-out-of-scope`).

## 1. Canonical Schema Manifest, Fingerprint, and 9-Entrypoint Physical Matrix

1. **Canonical JSON Schema Manifest & SHA-256 Fingerprint:** For every SQLite database file (SQLite runtime `>= 3.35.0`), the Schema Manifest queries `sqlite_schema` (`sqlite_master`) for `type IN ('table','index','trigger','view')` with `sql IS NOT NULL` and `substr(name, 1, 7) <> 'sqlite_'` (excluding internal/autoindex objects), normalizes unquoted ASCII whitespace runs in `sql` to single spaces and trims outer whitespace (preserving quoted identifiers/literals), combines with `PRAGMA table_xinfo(tbl)` column metadata sorted by `(cid, name)`, serializes entries sorted lexicographically by `(type, name)` into RFC 8785 (JCS) key-sorted Canonical JSON, and computes its 64-char lowercase hex SHA-256 digest (`sha256_canonical_sqlite_master`). DDL canonical forms are pinned per target `user_version`; structural fingerprints verify schema integrity only and MUST NOT replace A1 cryptographic signatures.
2. **Physical Home of `restore_anchor_binding`:** Initialized by `init_restore_anchor_schema` (`crates/memory-storage-sqlite/src/restore_gate.rs:343-356, 499, 741`), `restore_anchor_binding` belongs solely to the primary `MemoryStorage` physical database (`brain.sqlite`); it is NOT a tenth physical database (staging copies exist transiently during restore verification only; `rollback_probe` at `lib.rs:2186` is test-only).
3. **9 Logical Entrypoints × Phase 1 `brain.sqlite` Layout (`target_version = 1`):** Anchored to `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` and V3 OD-01, Phase 1 co-locates logical entrypoints #1–#8 in `brain.sqlite` and isolates #9 in `vector_shard.sqlite`:

| # | Logical SQLite Entrypoint & Baseline Anchor (`9d81638ec`) | Required Tables | Phase 1 Physical File | Schema Manifest ID | `PRAGMA user_version` |
|---|---|---|---|---|---|
| 1 | `SqliteMemoryStorage` (`memory-storage-sqlite/src/lib.rs:87`, `restore_gate.rs:343-356`) | `memories`, `versions`, `version_content_trust`, `publication_preparations`, `idempotency`, `commit_log`, `canonical_forget_fences`, `canonical_authority_watermarks`, `canonical_commit_authority`, `authoritative_canonical_fences`, `fts5_documents`, `memories_fts`, `fts5_index_watermarks`, `fts5_partition_authority`, `forget_cleanup_tasks`, `memory_transport_identities`, `memory_authorization_epochs`, `memory_authorization_grants`, `memory_forget_nonces`, `restore_anchor_binding` | `brain.sqlite` (D1+D2+D4) | `manifest.brain.v1` | Shared `user_version = 1` |
| 2 | `SqliteEventStore` (`memory-event-store-sqlite/src/lib.rs:211`) | `accepted_events`, `event_payloads`, `compile_outbox` | `brain.sqlite` (D4; Phase 2+ `events.sqlite`) | `manifest.brain.v1` (or `manifest.event_store.v1`) | Shared `1` (detached `1`) |
| 3 | `AuthoritativeForgetFence` (`memory-event-store-sqlite/src/authoritative_fence.rs:105, 157`) | `authoritative_forget_projections`, `authoritative_target_fences` | `brain.sqlite` (D4; detached `authoritative_fence.sqlite`) | `manifest.brain.v1` (or `manifest.authoritative_fence.v1`) | Shared `1` (detached `1`) |
| 4 | `SqliteAdmissionLedger` (`memory-event-store-sqlite/src/admission_ledger.rs:51`, `admission_schema.rs:27-91`) | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` | `brain.sqlite` (D4; detached `admission_ledger.sqlite`) | `manifest.brain.v1` (or `manifest.admission_ledger.v1`) | Shared `1` (detached `1`) |
| 5 | `ForgetFence` (`memory-event-store-sqlite/src/forget_fence.rs:120`) | `forget_fence`, `fence_meta` | `brain.sqlite` (D4; detached `forget_fence.sqlite`) | `manifest.brain.v1` (or `manifest.forget_fence.v1`) | Shared `1` (detached `1`) |
| 6 | `SqliteConflictStore` (`memory-storage-sqlite/src/conflict_store.rs:72`) | `conflict_sets`, `typed_supersedes` | `brain.sqlite` (D1; detached `conflict_store.sqlite`) | `manifest.brain.v1` (or `manifest.conflict_store.v1`) | Shared `1` (detached `1`) |
| 7 | `SqliteContextVersionStore` (`memory-storage-sqlite/src/context_version_store.rs:199`) | `context_versions`, `context_forget_fences` | `brain.sqlite` (D1; detached `context_version_store.sqlite`) | `manifest.brain.v1` (or `manifest.context_version_store.v1`) | Shared `1` (detached `1`) |
| 8 | `CasRecoveryCoordinator` (`memory-storage-sqlite/src/recovery_cas.rs:307-318, 322, 356, 485-494`) | `cas_operation_ledger` | `brain.sqlite` (Phase 1 MUST NOT split; shares `SqliteUnitOfWork` via `record_sc_operation_in_tx`) | `manifest.brain.v1` | Shared `user_version = 1` |
| 9 | `SqliteVectorIndex` (`memory-storage-sqlite/src/vector_index.rs:200`) | `vector_documents`, `vector_watermarks` | Detached `vector_shard.sqlite` (D3) | `manifest.vector_index.v1` | Independent `user_version = 1` |

## 2. Deterministic Startup Gate, Gate-Before-DDL, and V0 Static Whitelist

**`RestoreFenced` Admission State:** `RestoreFenced` is the fail-closed admission state for a database or migration scope whose schema, V0 whitelist, integrity, or recovery outcome is missing, invalid, or unverified. While this state is active, the affected scope MUST NOT serve protected reads or writes, publish data, or activate a restore. It is an admission/fencing state, not a `PRAGMA user_version` value or a `.migration_state.json` phase. It MUST NOT be cleared by automatic schema repair; release requires a separately authorized recovery decision and successful verification of the applicable schema manifest and database integrity. This contract does not transfer authority to clear the fence to the storage executor. `RestoreFenced` is also asserted whenever the offline anti-rollback / durability contract enters `QUARANTINE_FAIL_STOP`; clearing that terminal state under its Owner D / Owner I authority-guided recovery is a prerequisite to lifting this admission fence.

**Mandatory SQLite foreign-key enforcement and validation:** Every SQLite connection MUST execute and verify `PRAGMA foreign_keys = ON` immediately after opening, for both migration and runtime connections; connection pools MUST enforce it on every newly created/reused connection before any transaction or statement. Every schema migration step MUST run `PRAGMA foreign_key_check` and require zero returned violations before committing that step, and MUST repeat the check during post-migration validation before `MigrationCommitted` or activation. If a table rebuild requires deferred constraint checking, deferred checks do not waive this requirement: `PRAGMA foreign_key_check` MUST pass with zero violations before COMMIT, while `PRAGMA foreign_keys = ON` remains enforced. Any violation or inability to establish enforcement MUST abort and roll back the migration fail-closed, retain `RestoreFenced` / unactivated state, and prohibit protected reads/writes or restore activation; no automatic repair or fence release is permitted.

1. **Startup Gate Priority (`target_version = 1`):**
   - **Priority 1 (Future Version Reject):** `user_version > target_version` -> MUST immediately Fail-Closed and refuse open.
   - **Priority 2 (Fresh Empty DB Init):** `user_version == 0` AND business table count in `sqlite_master == 0` -> pass empty-DB gate first, execute init DDL, then set `PRAGMA user_version = 1`.
   - **Priority 3 (Controlled V0 Legacy Admission):** `user_version == 0` AND business table count `> 0` -> MUST NOT run blind `CREATE TABLE IF NOT EXISTS`. Open proceeds to controlled V0->V1 migration ONLY IF the database's full `sqlite_master` Canonical JSON SHA-256 matches an exact registered entry in the static V0 whitelist; any partial migration residue, unknown table/column/index, or corruption MUST Fail-Closed.
2. **Gate-Before-DDL Across All 9 Entrypoints:** All 9 logical entrypoints MUST pass `PRAGMA user_version` + Canonical Manifest SHA-256 verification BEFORE executing any `CREATE`/`DROP`/`ALTER` DDL. Open-time auto-DDL bypasses in `crates/memory-event-store-sqlite/src/authoritative_fence.rs:105-150` and `crates/memory-event-store-sqlite/src/forget_fence.rs:66-79` are explicitly prohibited.
3. **Anti-Self-Healing Fail-Closed Rule:** For an initialized database (`user_version == target_version`), any missing required table, Canonical Manifest SHA-256 mismatch, or structural corruption MUST immediately Fail-Closed; silent self-healing table recreation is MUST NOT.
4. **V0 Static Whitelist Governance & 7-Entry Matrix:** The sole repository JSON target path is frozen as `10-storage-consistency/sqlite-v0-v1-schema-fingerprint-whitelist.json` (materialization as a standalone `.json` asset is gated on explicit `scripts/ci/check_repository_hygiene.py` allowlist admission in a separate governance PR; runtime dynamic bypass, env overrides, or manual injection are MUST NOT). Whitelist entries are deterministically derived from baseline `9d81638ecac5920e8da727368d603fe0273b8f14` DDL and immutable once registered:

| # | `source_db_id` | `user_version` | Baseline DDL Anchor (`9d81638ec`) | Exact Table Set | Fingerprint Field |
|---|---|---|---|---|---|
| 1 | `legacy.event_store.v0` | `0` | `SqliteEventStore` (`memory-event-store-sqlite/src/lib.rs:258-303`) | `accepted_events`, `event_payloads`, `compile_outbox` (3) | `sha256_canonical_sqlite_master` |
| 2 | `legacy.admission_ledger.v0` | `0` | `SqliteAdmissionLedger` (`memory-event-store-sqlite/src/admission_schema.rs:27-91`) | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` (8) | `sha256_canonical_sqlite_master` |
| 3 | `legacy.authoritative_forget_fence.v0` | `0` | `AuthoritativeForgetFence` (`memory-event-store-sqlite/src/authoritative_fence.rs:100-134`) | `authoritative_forget_projections`, `authoritative_target_fences` (2) | `sha256_canonical_sqlite_master` |
| 4 | `legacy.forget_fence.v0` | `0` | `ForgetFence` (`memory-event-store-sqlite/src/forget_fence.rs:50-116`) | `forget_fence`, `fence_meta` (2) | `sha256_canonical_sqlite_master` |
| 5 | `legacy.conflict_store.v0` | `0` | `SqliteConflictStore` (`memory-storage-sqlite/src/conflict_store.rs:98-128`) | `conflict_sets`, `typed_supersedes` (2) | `sha256_canonical_sqlite_master` |
| 6 | `legacy.context_version_store.v0` | `0` | `SqliteContextVersionStore` (`memory-storage-sqlite/src/context_version_store.rs:224-246`) | `context_versions`, `context_forget_fences` (2) | `sha256_canonical_sqlite_master` |
| 7 | `legacy.brain_colocated.v0` | `0` | Co-located legacy `brain.sqlite` (full merged `sqlite_master`) | Primary + co-located legacy tables | `sha256_canonical_sqlite_master` |

5. **Non-Interchangeability & Two-Stage Verification:** `legacy.brain_colocated.v0` and the 6 single-source IDs (`#1`–`#6`) MUST NEVER substitute for one another. Before reading or migrating any legacy detached DB, each source DB MUST pass individual V0 whitelist verification + `PRAGMA integrity_check` (any mismatch -> immediate Fail-Closed, remain `RestoreFenced`). After all 19 tables are consolidated, target `brain.sqlite` MUST pass composite `manifest.brain.v1` verification before `MigrationCommitted`.

## 3. Cross-File Migration Log, WAL Snapshot Consistency, and 6-Category 19-Table Consolidation

1. **WAL Snapshot Consistency (No Bare Sidecar Copy):** Pre-migration snapshots MUST be created either under exclusive write quiescence via `wal_checkpoint(TRUNCATE)` (verifying `busy == 0` and zero remaining WAL frames) or via SQLite Online Backup API (`sqlite3_backup`) into a self-contained single file. Bare copying of `-wal`/`-shm` sidecars is MUST NOT. SHA-256 digests are computed only on quiesced/backup single files; rollback MUST re-verify `PRAGMA integrity_check` and SHA-256.
2. **Atomic Coordination Log (`<db_dir>/.migration_state.json`):** Persisted via the Cross-Platform Durable Rename Contract (`write-temp` -> file flush `fsync`/`F_FULLFSYNC`/`FlushFileBuffers` -> atomic `rename`/`MoveFileExW(WRITE_THROUGH)` -> parent directory sync `fsync(dir_fd)`/`F_FULLFSYNC`; fail-closed if durability cannot be guaranteed), tracking `MigrationPrepared -> MigrationSnapshotsVerified -> MigrationCommitted / MigrationRolledBack` with per-DB snapshot path, snapshot SHA-256, target `user_version`, and commit status. On restart with an unterminated `.migration_state.json`, recovery MUST inspect every DB's `PRAGMA user_version` and SHA-256; any half-crash before `MigrationCommitted` MUST atomically roll back from verified snapshots to `MigrationRolledBack` and MUST NOT silently overwrite committed DBs or ignore mismatches.
3. **Same-Physical-File Skip Guard:** Before cross-file copy, compare canonical absolute path and underlying `inode` of each source DB against `brain.sqlite`; identical physical files skip copy and execute in-place `V0 -> V1` gate/upgrade only.
4. **Lock & FK Topological Order (`D4 -> D1 -> D2 -> D3 -> D5`) and 19-Table Mapping:** Migrate `D4` before `D1`, respecting FK order (`accepted_events` before `event_payloads` and `compile_outbox`), preserving all PKs, FKs, `UNIQUE` constraints, and `sqlite_sequence` `AUTOINCREMENT` high-water marks:

| Category | Domain | Tables (19 Total) | Key Constraints & Special Invariants |
|---|---|---|---|
| `SqliteEventStore` | `D4` | `accepted_events`, `event_payloads`, `compile_outbox` (3) | PK `event_row`/`outbox_row` `AUTOINCREMENT` + `sqlite_sequence`; `UNIQUE(producer_actor_ref, idempotency_key)`; FK `event_row -> accepted_events(event_row) ON DELETE RESTRICT`. |
| `SqliteAdmissionLedger` | `D4` | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` (8) | `admission_meta` `CHECK(singleton=1)`; `producer_work`/`dependency_edges` `AUTOINCREMENT` + `sqlite_sequence`; exact `UNIQUE` & signature columns preserved. |
| `AuthoritativeForgetFence` | `D4` | `authoritative_forget_projections`, `authoritative_target_fences` (2) | PK `namespace_key` and `(target_kind, target_id)`; preserve monotonic `d_fence_generation`, `d_commit_cursor`, `i_permission_epoch`. |
| `ForgetFence` (legacy) | `D4` | `forget_fence`, `fence_meta` (2) | `UNIQUE(fence_seq)`, `CHECK(singleton=1)`. Local `fence_seq`/`next_seq` MUST NEVER be promoted or masqueraded as D-issued `d_fence_generation`. |
| `SqliteConflictStore` | `D1` | `conflict_sets`, `typed_supersedes` (2) | PK `conflict_set_id`, `supersedes_id`; `UNIQUE(predecessor_id, successor_id)`. |
| `SqliteContextVersionStore` | `D1` | `context_versions`, `context_forget_fences` (2) | `UNIQUE(context_id, sequence)`; PK `(ref_kind, ref_id)`. |

5. **Idempotency, Conflict Fail-Closed, and Pre/Post Digest Proof:** Any conflicting PK/UNIQUE payload, broken FK, generation/watermark/sequence regression, contradictory Fence row, or missing column MUST abort migration and hold `RestoreFenced`. Before `MigrationCommitted`, all 19 tables MUST pass 100% pre/post row-count equality, PK-sorted canonical row SHA-256 equality, and `sqlite_sequence` high-water equality.

## 4. Machine-Checkable Negative Migration Verification Matrix

| Vector ID | Input Precondition & Violation | Expected Fail-Closed Outcome & State | Status |
|---|---|---|---|
| `MIG-NEG-01` | `user_version == 0` non-empty DB with unregistered schema / partial residue | Reject open (`SchemaVersionMismatch` / `WhitelistMiss`); zero DDL executed; remain `RestoreFenced`. | `NOT RUN` |
| `MIG-NEG-02` | `user_version > 1` (future schema version) | Priority-1 immediate Fail-Closed; zero DDL or downgrade. | `NOT RUN` |
| `MIG-NEG-03` | `user_version == 1` initialized DB with a dropped required table or index drift | Anti-self-healing Fail-Closed (`SchemaIntegrityViolation`); zero `CREATE TABLE IF NOT EXISTS` recovery. | `NOT RUN` |
| `MIG-NEG-04` | Any of the 6 single-source V0 DBs (`legacy.event_store.v0` .. `legacy.context_version_store.v0`) fails V0 SHA-256 whitelist | Reject source DB before migration; remain `RestoreFenced`. | `NOT RUN` |
| `MIG-NEG-05` | Cross-DB fingerprint spoofing (`legacy.brain_colocated.v0` used for a single source DB, or vice versa) | Violates non-interchangeability; Fail-Closed; remain `RestoreFenced`. | `NOT RUN` |
| `MIG-NEG-06` | Crash after `MigrationSnapshotsVerified` before `MigrationCommitted` | Restart reads `.migration_state.json`, rolls back from verified self-contained snapshots to `MigrationRolledBack`, re-verifies SHA-256 + `integrity_check`. | `NOT RUN` |
| `MIG-NEG-07` | Consolidation missing rows, PK-sorted row digest mismatch, or `d_fence_generation`/`sqlite_sequence` regression | Abort before `MigrationCommitted`; hold `RestoreFenced`; forbid traffic activation. | `NOT RUN` |
| `MIG-NEG-08` | Attempt to promote legacy `ForgetFence.fence_seq`/`next_seq` into `AuthoritativeForgetFence.d_fence_generation` | Fail-Closed authority violation; hold `RestoreFenced`; forbid activation. | `NOT RUN` |
