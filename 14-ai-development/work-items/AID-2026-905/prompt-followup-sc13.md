---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Task snapshot records the authorized scope and the coordinator-reported measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

The SC-13 objection is valid; the interface is amended below. Deliver all 10 files under this amended spec. No further questions.

## SC-13 amended interface (replaces the earlier SC-13 block; everything else stands)

```rust
#[derive(Clone, Debug, Eq, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct AntiRollbackAnchor {
    pub anchor_id: String,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
    pub d_commit_cursor: u64,
}

/// The anchor identity a database file was last bound to. Written inside the database, so a
/// rolled-back database file also rolls back this row and becomes self-evidently inconsistent
/// with the independent anchor file.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AnchorBinding {
    pub anchor_id: String,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
    pub d_commit_cursor: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RestoreOutcome {
    Activated,
}

impl SqliteMemoryStorage {
    /// Requires the directory-independent anchor file path, so existence and identity are checked.
    pub fn write_anti_rollback_anchor(
        path: impl AsRef<std::path::Path>,
        anchor: &AntiRollbackAnchor,
    ) -> Result<(), StorageError>;
    pub fn read_anti_rollback_anchor(
        path: impl AsRef<std::path::Path>,
    ) -> Result<AntiRollbackAnchor, StorageError>;

    /// Bind this database's own identity to an anchor. Refuses an anchor whose D fence generation
    /// or I permission epoch is below this database's own watermarks (a database must not certify an
    /// older anchor as current) and refuses a rebind to a different `anchor_id`.
    /// Table: `restore_anchor_binding(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
    /// anchor_id TEXT NOT NULL, d_fence_generation INTEGER NOT NULL,
    /// i_permission_epoch INTEGER NOT NULL, d_commit_cursor INTEGER NOT NULL, bound_at TEXT NOT NULL)`.
    pub fn init_restore_anchor_schema(connection: &Connection) -> Result<(), StorageError>;
    pub fn bind_restore_anchor(&mut self, anchor: &AntiRollbackAnchor) -> Result<AnchorBinding, StorageError>;
    pub fn restore_anchor_binding(&self) -> Result<Option<AnchorBinding>, StorageError>;

    /// Validate a backup candidate against the independent anchor file. All of the following must
    /// hold, in this order, or the candidate is refused:
    /// 1. the anchor file exists and parses (`InvalidSchema` when missing or malformed);
    /// 2. the candidate database has a `restore_anchor_binding` row (`InvalidSchema` when absent:
    ///    unverifiable provenance);
    /// 3. the candidate binding's `anchor_id` equals the anchor file's `anchor_id`
    ///    (`InvalidSchema` when a different identity's anchor is supplied);
    /// 4. the candidate's `canonical_authority_watermarks` are at least the anchor file's
    ///    `d_fence_generation` and `i_permission_epoch` (`StaleVersion` otherwise: a pre-Fence
    ///    backup);
    /// 5. the candidate's `commit_log` is a contiguous prefix with no gap (`InvalidSchema` when a
    ///    gap is found).
    pub fn validate_restore_candidate(
        path: impl AsRef<std::path::Path>,
        anchor_path: impl AsRef<std::path::Path>,
    ) -> Result<AnchorBinding, StorageError>;

    /// Copy the candidate to a fresh staging file beside it (suffix `-restore-staging-<n>`),
    /// validate it with `validate_restore_candidate`, then activate by replacing `self.connection`
    /// with a connection to the staging file and re-applying the pragmas that `initialize()` uses.
    /// On any validation failure return the error and leave `self.connection` untouched.
    pub fn restore_backup_with_gate(
        &mut self,
        backup: impl AsRef<std::path::Path>,
        anchor_path: impl AsRef<std::path::Path>,
    ) -> Result<RestoreOutcome, StorageError>;
}
```

`SqliteMemoryStorage` has a single private field `connection: Connection`. Replacing it in a sibling
module inside the crate is allowed and is the intended activation mechanism; do not attempt to
rename or add a path field to the existing struct, and do not attempt to overwrite the live database
file while a connection is open.

Rejected-restore invariance is checked through the same handle: `canonical_authority_watermarks()`,
`restore_anchor_binding()`, and `read_current()` must be unchanged after a refused restore.

## SC-13 tests adjusted accordingly

1. `pre_fence_backup_cannot_resurrect_forgotten_data`
2. `restore_rejects_missing_or_foreign_anchor` 鈥?missing anchor file 鈬?`InvalidSchema`; a valid
   anchor file with a different `anchor_id` 鈬?`InvalidSchema`; a candidate with no
   `restore_anchor_binding` row 鈬?`InvalidSchema`.
3. `restore_of_matching_backup_activates_and_preserves_watermarks`
4. `rejected_restore_leaves_live_database_unchanged`

Test procedure for the pre-Fence case, to be followed literally: create memory + commit v1 in a
file-backed store; `bind_restore_anchor(anchor_id="anchor-1", d=1, i=1, cursor=1)`; drop the store;
`std::fs::copy` the database file to `backup.sqlite`; reopen; `apply_authoritative_forget_fence`
with `d_fence_generation=3, i_permission_epoch=2, d_commit_cursor=2`; `bind_restore_anchor` with
`anchor_id="anchor-1", d=3, i=2, cursor=2` and write that anchor file; then
`restore_backup_with_gate("backup.sqlite", anchor_file)` must return `Err(StorageError::StaleVersion)`.

Test procedure for the matching case: after the fence and the second `bind_restore_anchor`, drop and
copy the database to `backup-current.sqlite`, then restore it against the same anchor file and
expect `Activated`, with watermarks `(3, 2)` and the fenced memory still invisible.

## Note on file copies in tests

Copy a database only while no `SqliteMemoryStorage` for that path is alive (drop it first), and
delete `-wal`/`-shm` sidecars for the copied path, because the copy is made after the connection is
dropped. If you prefer, run `PRAGMA wal_checkpoint(TRUNCATE)` through a short-lived `rusqlite`
connection before dropping; either way the copied file must be self-contained and openable.

Everything else in the original specification stands unchanged: 5 modules, 5 integration tests,
no new dependencies, no changes to existing public signatures, complete files only, `## FILE:`
lines, and a final `## Notes` section.