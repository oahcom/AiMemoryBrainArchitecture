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
      last_verification_note: "Task snapshot records the authorized scope and coordinator-reported measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-905 鈥?Storage evidence closure for SC-10 / SC-12 / SC-13 / SC-17 / SC-18

Repository: `oahcom/AiMemoryBrainArchitecture`
Branch: `test/aid-sc10-12-13-17-18-evidence`
Baseline: `main` at `d448fd6f6`
Date: 2026-12-01

## Role of this prompt

You are the sole source of Rust implementation and test code for this work item. The
coordinator only applies your output verbatim, compiles it, runs the repository gates, and
reports measurements. Do not ask clarifying questions; where a detail is missing, choose the
smallest deterministic option and state it in one line.

## Hard constraints (violating any of these makes the output unusable)

1. Output **complete files** only. No pseudocode, no `...` elisions, no "unchanged part". If a
   change is a whole-file replacement, print the whole file. If it is a targeted edit, print
   the exact old and new text blocks.
2. Rust **edition 2021**, workspace resolver 2, **13 `members`** in the root `Cargo.toml`.
3. **No new dependencies.** No `dev-dependencies` additions. Available crates inside
   `memory-storage-sqlite`: `memory-domain`, `memory-storage`, `rusqlite = "0.43.0"` with
   `features = ["bundled"]`, `serde` (derive), `serde_json`. Standard library is fully available.
4. **Do not change any existing public item signature** in `crates/memory-storage`,
   `crates/memory-store`, or `crates/memory-storage-sqlite`. Do not rename or re-export existing
   structs, enums, traits, variants, or methods. Adding new `pub` items in
   `crates/memory-storage-sqlite` is allowed and expected.
5. **Do not touch** `crates/memory-event-store-sqlite/`, `crates/memory-event-store/`,
   `crates/bmcp-protocol/`, or any `.github/` file. Another work stream owns those.
6. **No `std::thread::sleep`, no retry loops, no wall-clock timeouts, no randomness, no
   `HashMap` iteration order dependence** in tests. Concurrency, where needed, must use
   `std::thread` + `std::sync::Barrier`/`mpsc` with explicit join, or be serialized by design.
7. Tests must be **executable evidence**: each test asserts a specific failure condition and
   fails loudly when the implementation is wrong. Assertion-only comments or documentation are
   not acceptable.
8. `cargo clippy --all-targets -- -D warnings` must pass. Avoid `unwrap()` in library code paths
   that clippy flags as unnecessary; `unwrap()` inside `#[test]` functions and helper fns in
   `tests/` is fine (`#![allow(clippy::unwrap_used)]` is not available 鈥?clippy default lints
   only, so plain `unwrap()` in tests is fine).
9. `cargo fmt --all -- --check` must pass, so format the output as rustfmt would (4-space indent,
   trailing commas, `max_width = 100` default).

## Verified repository facts (read from `main` at d448fd6f6 鈥?do not contradict these)

Workspace members: `crates/bmcp-server`, `crates/memory-domain`, `crates/memory-authorization`,
`crates/memory-storage`, `crates/memory-storage-sqlite`, `crates/memory-event-store`,
`crates/memory-event-store-sqlite`, `crates/memory-store`, `crates/memory-context`,
`crates/memory-compiler`, `crates/agent-integration`, `crates/bmcp-protocol`, `crates/brain-cli`.

`crates/memory-storage/src/lib.rs` (backend-neutral port):

```rust
pub enum StorageError {
    NotFoundOrNotVisible,
    StaleVersion,
    IdempotencyConflict,
    InvalidReference,
    ScopeMismatch,
    PermissionDenied,
    InvalidSchema,
    ProvenanceIncomplete,
    ContentDigestMismatch,
    HistoryUnavailable,
    TransactionUnavailable,
    PublicationStateConflict,
    Forgotten,
}

pub struct CommitRequest {
    pub memory_id: OpaqueId,
    pub expected_current_version: Option<OpaqueId>,
    pub new_version: MemoryVersion,
    pub idempotency_key: String,
    pub request_digest: String,
}
pub struct CommitReceipt {
    pub memory_id: OpaqueId,
    pub resulting_version_id: OpaqueId,
    pub commit_sequence: CommitSequence,
    pub idempotency_key: String,
}
pub struct PrepareRequest {
    pub memory_id: OpaqueId,
    pub expected_current_version: Option<OpaqueId>,
    pub new_version: MemoryVersion,
    pub idempotency_key: String,
    pub request_digest: String,
    pub publication_id: String,
    pub generation: u64,
}
pub struct PreparedCommitReceipt {
    pub memory_id: OpaqueId,
    pub prepared_version_id: OpaqueId,
    pub publication_id: String,
    pub generation: u64,
    pub idempotency_key: String,
}
pub struct CommitSequence(pub u64);
pub enum PublicationState { PreparedHidden, Published, Suppressed }
pub struct ChangeRecord { pub commit_sequence: CommitSequence, pub memory_id: OpaqueId, pub version_id: OpaqueId }
pub struct ChangePage { pub records: Vec<ChangeRecord>, pub next_cursor: Option<CommitSequence> }

pub trait MemoryStorage {
    fn create_memory(&mut self, memory: Memory, scope: &[ScopeRef]) -> Result<(), StorageError>;
    fn read_current(&self, memory_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<MemoryVersion>, StorageError>;
    fn read_memory(&self, memory_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<Memory>, StorageError>;
    fn read_version(&self, memory_id: &OpaqueId, version_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<MemoryVersion>, StorageError>;
    fn commit_version(&mut self, request: CommitRequest, scope: &[ScopeRef]) -> Result<CommitReceipt, StorageError>;
    fn prepare_version(&mut self, request: PrepareRequest, scope: &[ScopeRef]) -> Result<PreparedCommitReceipt, StorageError>;
    fn publish_prepared(&mut self, publication_id: &str, expected_current_version: Option<OpaqueId>, scope: &[ScopeRef]) -> Result<CommitReceipt, StorageError>;
    fn publication_state(&self, publication_id: &str, scope: &[ScopeRef]) -> Result<Option<PublicationState>, StorageError>;
    fn forget_memory(&mut self, memory_id: &OpaqueId, reason_digest: &str, scope: &[ScopeRef]) -> Result<i64, StorageError>;
    fn forget_version(&mut self, memory_id: &OpaqueId, version_id: &OpaqueId, reason_digest: &str, scope: &[ScopeRef]) -> Result<i64, StorageError>;
    fn list_changes(&self, after: Option<CommitSequence>, scope: &[ScopeRef], limit: usize) -> Result<ChangePage, StorageError>;
    fn resolve_idempotency(&self, idempotency_key: &str, request_digest: &str, scope: &[ScopeRef]) -> Result<Option<CommitReceipt>, StorageError>;
}
```

`crates/memory-storage-sqlite/src/lib.rs` today:

```rust
pub struct SqliteMemoryStorage { connection: Connection }
impl SqliteMemoryStorage {
    pub fn open(path: impl AsRef<std::path::Path>) -> Result<Self, StorageError>;
    pub fn in_memory() -> Result<Self, StorageError>;
}
impl MemoryStorage for SqliteMemoryStorage { /* the 14 methods above */ }
```

Existing SQLite schema created in `initialize()`: tables `memories(memory_id PK, scope_json,
current_version_id, memory_json)`, `versions(version_id PK, memory_id, version_number,
parent_version_id, scope_json, version_json, commit_sequence UNIQUE)`, `idempotency(idempotency_key
PK, memory_id, request_digest, receipt_json)`, `commit_log(commit_sequence PK, memory_id,
version_id UNIQUE)`, `publication_preparations(version_id PK, memory_id, publication_id UNIQUE,
generation, request_digest, idempotency_key UNIQUE, expected_current_version, state CHECK IN
('PreparedHidden','Published','Suppressed'), commit_sequence)`, `canonical_forget_fences(target_kind,
target_id, fence_sequence UNIQUE, reason_digest, recorded_at, PK(target_kind,target_id))`,
`authoritative_canonical_fences(target_kind, target_id, d_fence_generation CHECK>0,
d_commit_cursor CHECK>0, i_permission_epoch CHECK>0, reason_digest, recorded_at,
PK(target_kind,target_id))`, `canonical_authority_watermarks(singleton=1 PK,
max_d_fence_generation, max_i_permission_epoch)`.

Private helpers already present in `impl SqliteMemoryStorage` (crate-private, reusable by new
modules in the same crate 鈥?keep them as they are):

```rust
fn encode<T: serde::Serialize>(value: &T) -> Result<String, StorageError>
fn decode<T: serde::de::DeserializeOwned>(value: &str) -> Result<T, StorageError>
fn validate_scope_set(scope: &[ScopeRef]) -> Result<(), StorageError>
fn scope_allowed(stored_json: &str, requested: &[ScopeRef]) -> Result<(), StorageError>
fn is_fenced(connection: &Connection, target_kind: &str, target_id: &str) -> Result<bool, StorageError>
fn recorded_at() -> String
fn read_version_row(&self, memory_id: &OpaqueId, version_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<MemoryVersion>, StorageError>
```

`crates/memory-storage-sqlite/src/authoritative_fence.rs` today (already merged, D-authority
projection with stale rejection):

```rust
pub enum CanonicalFenceTargetKind { Memory, Version }
pub struct AuthoritativeCanonicalFence {
    pub target_kind: CanonicalFenceTargetKind,
    pub target_id: OpaqueId,
    pub memory_id: OpaqueId,
    pub d_fence_generation: u64,
    pub d_commit_cursor: u64,
    pub i_permission_epoch: u64,
    pub reason_digest: String,
}
pub struct CanonicalAuthorityWatermarks {
    pub max_d_fence_generation: u64,
    pub max_i_permission_epoch: u64,
}
impl SqliteMemoryStorage {
    pub fn init_authoritative_fence_schema(connection: &Connection) -> Result<(), StorageError>;
    pub fn canonical_authority_watermarks(&self) -> Result<CanonicalAuthorityWatermarks, StorageError>;
    pub fn apply_authoritative_forget_fence(&mut self, fence: &AuthoritativeCanonicalFence, scope: &[ScopeRef]) -> Result<CanonicalAuthorityWatermarks, StorageError>;
}
```

`apply_authoritative_forget_fence` already: requires non-empty `reason_digest`, all three counters
non-zero and `<= i64::MAX`; rejects `Memory` kind whose `target_id != memory_id` with
`InvalidReference`; `NotFoundOrNotVisible` when the memory/version is absent; exact replay of an
identical fence returns watermarks unchanged; a different fence for the same target returns
`IdempotencyConflict`; a fence below either watermark returns `StaleVersion`;
`Memory`-kind fences also flip `memory_json.lifecycle_state` to `MemoryLifecycle::Forgotten`.

`crates/memory-domain/src/lib.rs`:

```rust
pub struct OpaqueId(String);
impl OpaqueId { pub fn new(value: impl Into<String>) -> Result<Self, DomainError>; pub fn as_str(&self) -> &str; }
pub struct ScopeRef { pub scope_id: OpaqueId, pub scope_kind: ScopeKind, pub namespace_key: String }
impl ScopeRef { pub fn validate(&self) -> Result<(), DomainError>; }
pub struct MemoryVersion {
    pub memory_version_id: OpaqueId, pub memory_id: OpaqueId, pub version_number: u64,
    pub parent_version_id: Option<OpaqueId>, pub created_at: String, pub author_kind: String,
    pub change_reason: String, pub claims: Vec<Claim>, pub entity_refs: Vec<OpaqueId>,
    pub relation_refs: Vec<OpaqueId>, pub source_refs: Vec<OpaqueId>, pub provenance_refs: Vec<OpaqueId>,
    pub content_digest: String, pub schema_version: String,
}
pub struct Memory {
    pub memory_id: OpaqueId, pub memory_kind: String, pub scope_refs: Vec<ScopeRef>,
    pub current_version_id: Option<OpaqueId>, pub lifecycle_state: MemoryLifecycle,
    pub retention_class: String, pub sensitivity: String, pub created_at: String, pub updated_at: String,
}
pub enum MemoryLifecycle { Candidate, Consolidated, Active, Superseded, Archived, Forgotten }
```

Existing test helpers inside `crates/memory-storage-sqlite/src/lib.rs` `#[cfg(test)] mod tests`
(you may copy these shapes into `tests/` helpers):

```rust
fn id(value: &str) -> OpaqueId { OpaqueId::new(value).unwrap() }
fn scope() -> ScopeRef { ScopeRef { scope_id: id("s1"), scope_kind: ScopeKind::User, namespace_key: "user:s1".into() } }
fn memory() -> Memory {
    Memory {
        memory_id: id("m1"),
        memory_kind: "knowledge".into(),
        scope_refs: vec![scope()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Candidate,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "now".into(),
        updated_at: "now".into(),
    }
}
fn version(idv: &str, n: u64, parent: Option<&str>) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(idv), memory_id: id("m1"), version_number: n,
        parent_version_id: parent.map(id), created_at: "now".into(),
        author_kind: "test".into(), change_reason: "update".into(),
        claims: vec![], entity_refs: vec![], relation_refs: vec![],
        source_refs: vec![], provenance_refs: vec![],
        content_digest: format!("digest-{idv}"), schema_version: "1".into(),
    }
}
fn temp_db_path(label: &str) -> std::path::PathBuf {
    let nonce = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos();
    std::env::temp_dir().join(format!("memory-brain-{label}-{}-{nonce}.sqlite", std::process::id()))
}
```

## Contract requirements to satisfy (verbatim from
`10-storage-consistency/storage-physical-consistency-contract.md`, section 8)

- **SC-10**: PASS iff read-your-writes and post-commit visibility hold on every authoritative read
  path, and replicas prove applied position/current Fence before serving; FAIL if stale/prepared
  data is reported current.
- **SC-12**: PASS iff missing/stale/corrupt/underscoped projection blocks affected
  read/publication and rebuild uses D authority; FAIL if local namespace/sequence is treated as
  sufficient.
- **SC-13**: PASS iff restore validates latest D Fence and I PermissionEpoch plus required
  independent anti-rollback anchors before exposure; FAIL if a pre-Fence backup can resurrect data.
- **SC-17**: PASS iff cross-resource GID participants have stable identity, durable
  prepare/terminal records, deterministic replay and a single accepted terminal-decision
  authority; FAIL if independent stores are assumed atomic.
- **SC-18**: PASS iff backup, replica rollback, failover and recovery meet a declared RPO/RTO
  profile with repeatable evidence; FAIL if production durability is inferred from unit tests or
  WAL configuration alone.

The same document's addendum (搂 "SC-04/05/06/10/12/13/17/18 Evidence Closure Mapping") gives
**conflicting** one-line mappings (e.g. it maps SC-13 to "snapshot recovery and authority
provenance preservation", SC-17 to "rollback and replay resistance"). Both readings are
compatible with the designs below; do not modify the contract document.

## Deliverables 鈥?5 new modules + 5 new integration tests

Add to `crates/memory-storage-sqlite/src/`:

- `replica_visibility.rs`  鈫?SC-10
- `projection_gate.rs`     鈫?SC-12
- `restore_gate.rs`        鈫?SC-13
- `gid_ledger.rs`          鈫?SC-17
- `crash_recovery_profile.rs` 鈫?SC-18 support (declared RPO/RTO profile + repeated recovery run)

Register each with `mod 鈥?` plus `pub use 鈥?` in `crates/memory-storage-sqlite/src/lib.rs` **without
touching existing items**. Existing `mod authoritative_fence;`/`pub use` lines show the pattern 鈥?print the exact edit block you need for `lib.rs`.

Add integration tests in `crates/memory-storage-sqlite/tests/`:

- `tests/sc10_replica_visibility.rs`
- `tests/sc12_projection_fail_closed.rs`
- `tests/sc13_restore_anti_rollback.rs`
- `tests/sc17_gid_ledger.rs`
- `tests/sc18_backup_restore_profile.rs`

Integration tests may only use the crates' public API plus `std` + `rusqlite` + `memory_domain` +
`memory_storage` (all already declared as normal `dependencies`, so they are visible to
integration tests through the crate's own dependency set only if re-exported 鈥?if not, use only
`memory_domain`, `memory_storage`, `memory_storage_sqlite`, `std`, `serde_json`, and
`rusqlite`; these must be added to `[dev-dependencies]`? **No.** `rusqlite` and `serde_json` are
already normal dependencies of the crate; integration tests in the same package can use any
normal dependency of that package. `memory_domain` and `memory_storage` also are. So the allowed
set for `tests/*.rs` is exactly: `std`, `rusqlite`, `serde_json`, `memory_domain`,
`memory_storage`, `memory_storage_sqlite`.)

### SC-10 鈥?replica applied-position / current-Fence serving gate

Required semantics (implement in `replica_visibility.rs`; adjust names only if you must, but keep
them `pub` and documented):

```rust
/// Position a replica has durably applied from the authoritative primary.
#[derive(Clone, Copy, Debug, Eq, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct AppliedPosition {
    pub commit_sequence: u64,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ReplicaServingDecision {
    Serve,
    DenyMissingAppliedPosition,
    DenyStaleCommitSequence { applied: u64, authoritative: u64 },
    DenyStaleFence { applied: u64, authoritative: u64 },
    DenyStalePermissionEpoch { applied: u64, authoritative: u64 },
}

impl SqliteMemoryStorage {
    pub fn init_replica_visibility_schema(connection: &Connection) -> Result<(), StorageError>;
    /// Persist the position this replica has applied. Re-applying a lower position for the same
    /// replica is a conflict, not a silent regression.
    pub fn record_replica_applied_position(&mut self, replica_id: &str, position: AppliedPosition) -> Result<(), StorageError>;
    pub fn replica_applied_position(&self, replica_id: &str) -> Result<Option<AppliedPosition>, StorageError>;
    /// A replica may serve only when its applied position is at least the authoritative position
    /// on all three axes.
    pub fn replica_serving_decision(&self, replica_id: &str, authoritative: AppliedPosition) -> Result<ReplicaServingDecision, StorageError>;
    /// Authoritative position derived from this store's own durable state: max commit_log
    /// sequence (0 when empty) and the canonical authority watermarks.
    pub fn authoritative_serving_position(&self) -> Result<AppliedPosition, StorageError>;
}
```

`tests/sc10_replica_visibility.rs` must contain at least these five tests, each with an explicit
failure condition:

1. `read_your_writes_holds_on_every_authoritative_read_path` 鈥?after `commit_version`, the same
   handle immediately sees the new version through `read_current`, `read_version`, `read_memory`
   (`current_version_id` updated) and `list_changes`; failure condition: any read path returns the
   previous version or omits the change record.
2. `post_commit_visibility_survives_reopen_and_is_visible_to_a_fresh_handle` 鈥?commit in one
   file-backed storage, reopen and observe the committed version; failure condition: reopened
   storage returns `None` or the pre-commit version.
3. `prepared_hidden_version_is_never_reported_as_current` 鈥?`prepare_version` then assert
   `read_current` still returns the previous version (or `None`), `read_version` of the prepared id
   returns `None`, `publication_state` is `PreparedHidden`, and `authoritative_serving_position()`
   does not advance past the last published commit sequence; failure condition: prepared data is
   served or counted.
4. `replica_with_lagging_position_must_not_serve` 鈥?authoritative position has commit_sequence 2
   and fence generation 3; replica recorded at (1, 2, 1) 鈬?`DenyStaleCommitSequence`; at (2, 2, 1)
   鈬?`DenyStaleFence`; at (2, 3, 1) 鈬?`DenyStalePermissionEpoch`; exact match 鈬?`Serve`; no row 鈬?   `DenyMissingAppliedPosition`. Failure condition: `Serve` for any lagging axis.
5. `replica_position_regression_is_rejected` 鈥?recording (5,5,5) then (4,5,5) returns
   `Err(StorageError::StaleVersion)` and the stored position is unchanged; failure condition: the
   lower position is accepted.

Also assert **read-your-writes across a forgotten memory**: after `forget_memory` the same handle
sees `None`, so a "post-commit" read never resurrects a fenced record.

### SC-12 鈥?projection freshness must fail closed; rebuild uses D authority

`projection_gate.rs`:

```rust
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ProjectionState { Fresh, Stale, Corrupt, Underscoped }

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ProjectionGateDecision {
    pub may_serve: bool,
    pub reason: ProjectionGateReason,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ProjectionGateReason {
    Fresh,
    Missing,
    Stale,
    Corrupt,
    Underscoped,
    MissingDAuthority,
}

impl SqliteMemoryStorage {
    pub fn init_projection_schema(connection: &Connection) -> Result<(), StorageError>;
    /// Record a projection row whose freshness is bound to an authoritative D position.
    pub fn record_projection(
        &mut self,
        projection_key: &str,
        generation: u64,
        d_commit_cursor: u64,
        d_fence_generation: u64,
        payload_digest: &str,
        scope: &[ScopeRef],
    ) -> Result<(), StorageError>;
    /// Mark a projection row corrupt (simulates a detected checksum/codec failure).
    pub fn mark_projection_corrupt(&mut self, projection_key: &str) -> Result<(), StorageError>;
    /// Gate an affected read or publication.
    pub fn projection_gate(
        &self,
        projection_key: &str,
        required_d_commit_cursor: u64,
        required_d_fence_generation: u64,
        scope: &[ScopeRef],
    ) -> Result<ProjectionGateDecision, StorageError>;
    /// Rebuild from D authority. A rebuild that supplies no D cursor, or a cursor below the
    /// store's own D watermark, must be refused; a locally invented sequence is never sufficient.
    pub fn rebuild_projection_from_authority(
        &mut self,
        projection_key: &str,
        d_commit_cursor: u64,
        d_fence_generation: u64,
        payload_digest: &str,
        scope: &[ScopeRef],
    ) -> Result<u64, StorageError>;
}
```

Tests in `tests/sc12_projection_fail_closed.rs`:

1. `missing_projection_blocks_read` 鈫?gate on an unknown key returns `may_serve == false`,
   `reason == Missing`; failure condition: `may_serve == true`.
2. `stale_projection_blocks_read` 鈫?recorded at d_commit_cursor 1, required 2 鈬?`Stale`, blocked;
   failure condition: served.
3. `corrupt_projection_blocks_read` 鈫?after `mark_projection_corrupt` 鈬?`Corrupt`, blocked even
   though the generation matches; failure condition: served.
4. `underscoped_projection_blocks_read` 鈫?projection recorded under scope `s1`, read attempted with
   disjoint scope `s2` 鈬?blocked (`Underscoped`), and no panic; failure condition: served or the
   call silently widens scope.
5. `rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence` 鈫?after a real
   `apply_authoritative_forget_fence` raising the D watermark to 2, a rebuild with
   `d_commit_cursor = 0` or with `d_commit_cursor` below the D watermark returns
   `Err(StorageError::StaleVersion)` (or `MissingDAuthority`); a rebuild with the current D cursor
   succeeds, records `generation` strictly increasing, and the gate then returns `Fresh`; failure
   condition: a locally invented generation is accepted as authority.

### SC-13 鈥?restore gate: latest D Fence + I PermissionEpoch + independent anti-rollback anchor

`restore_gate.rs`:

```rust
/// Independent anti-rollback anchor, written outside the storage database so a rolled-back
/// database cannot certify itself.
#[derive(Clone, Debug, Eq, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct AntiRollbackAnchor {
    pub anchor_id: String,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
    pub d_commit_cursor: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RestoreOutcome { Activated }

impl SqliteMemoryStorage {
    /// Persist the anchor beside the database (callers pass an explicit path so the anchor is
    /// independent of the database file being restored).
    pub fn write_anti_rollback_anchor(path: impl AsRef<std::path::Path>, anchor: &AntiRollbackAnchor) -> Result<(), StorageError>;
    pub fn read_anti_rollback_anchor(path: impl AsRef<std::path::Path>) -> Result<AntiRollbackAnchor, StorageError>;
    /// Validate a backup before exposing it: the backup's own canonical authority watermarks must
    /// be at least the anchor's D fence generation and I permission epoch, the anchor ids must
    /// match, and the backup's commit_log prefix must be intact.
    pub fn validate_restore_candidate(path: impl AsRef<std::path::Path>, anchor: &AntiRollbackAnchor) -> Result<AntiRollbackAnchor, StorageError>;
    /// Copy the backup to a staging file, validate it, then activate it in place of the live
    /// database. A rejected candidate leaves the live database byte-identical.
    pub fn restore_backup_with_gate(&mut self, backup: impl AsRef<std::path::Path>, anchor: &AntiRollbackAnchor) -> Result<RestoreOutcome, StorageError>;
}
```

Tests in `tests/sc13_restore_anti_rollback.rs`:

1. `pre_fence_backup_cannot_resurrect_forgotten_data` 鈥?create memory, commit v1, snapshot the DB
   file to `backup.sqlite` (plain `std::fs::copy` after the storage's connection is dropped or via
   `VACUUM INTO`-free copy of a closed store), then apply an authoritative forget fence with
   `d_fence_generation = 3, i_permission_epoch = 2` and write the anchor accordingly; restoring
   `backup.sqlite` must return `Err(StorageError::StaleVersion)`; afterwards `read_current` still
   returns `None` and `canonical_authority_watermarks()` is unchanged. Failure condition: the
   restore succeeds, or the fenced memory becomes readable again.
2. `restore_rejects_missing_or_foreign_anchor` 鈥?anchor file absent 鈬?`Err(StorageError::InvalidSchema)`;
   anchor with a different `anchor_id` 鈬?rejected. Failure condition: accepted.
3. `restore_of_matching_backup_activates_and_preserves_watermarks` 鈥?a backup taken after the fence
   with matching anchor restores to `Activated`, watermarks are preserved, and read-your-writes
   still holds against the restored store. Failure condition: activation loses watermarks or
   exposes stale current pointers.
4. `rejected_restore_leaves_live_database_unchanged` 鈥?compare `canonical_authority_watermarks()`
   and the visible version before/after a rejected restore. Failure condition: any drift.

### SC-17 鈥?cross-resource GID participant ledger

`gid_ledger.rs`:

```rust
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ParticipantIdentity {
    pub gid: String,
    pub participant_id: String,
    pub participant_tuple_digest: String,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum TerminalDecision { Commit, Abort }

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TerminalRecord {
    pub gid: String,
    pub decision: TerminalDecision,
    pub decision_authority: String,
    pub d_commit_cursor: u64,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct GidReplay {
    pub gid: String,
    pub participants: Vec<ParticipantIdentity>,
    pub terminal: Option<TerminalRecord>,
}

impl SqliteMemoryStorage {
    pub fn init_gid_ledger_schema(connection: &Connection) -> Result<(), StorageError>;
    /// Durable prepare record. Same (gid, participant_id) with the same tuple digest is an
    /// idempotent replay; a different digest is a conflict.
    pub fn record_participant_prepare(&mut self, identity: &ParticipantIdentity) -> Result<(), StorageError>;
    /// Single terminal-decision authority: the first decision for a GID wins; a second, different
    /// decision or a different `decision_authority` is refused.
    pub fn record_terminal_decision(&mut self, gid: &str, decision: TerminalDecision, decision_authority: &str, d_commit_cursor: u64) -> Result<TerminalRecord, StorageError>;
    /// Deterministic replay: identical durable state yields an identical value, ordered by
    /// participant_id.
    pub fn replay_gid(&self, gid: &str) -> Result<GidReplay, StorageError>;
}
```

Tests in `tests/sc17_gid_ledger.rs` (use **two independent file-backed storages** as two
resources):

1. `same_gid_and_participant_replay_is_idempotent_and_digest_change_conflicts` 鈥?prepare
   `(gid, storage-a)` twice 鈬?`Ok`; prepare `(gid, storage-a)` with a different tuple digest 鈬?   `Err(StorageError::IdempotencyConflict)`. Failure condition: duplicate row or silent overwrite.
2. `terminal_decision_is_single_authority` 鈥?`Commit` by `authority-1` then `Abort` by
   `authority-1` 鈬?`Err(StorageError::PublicationStateConflict)`; then `Commit` by `authority-2`
   鈬?also refused; the first `TerminalRecord` is returned by `replay_gid` unchanged. Failure
   condition: a second terminal decision is accepted.
3. `replay_is_deterministic_and_order_stable` 鈥?participants recorded in different orders across
   two runs produce byte-identical `GidReplay` (`assert_eq!` on the struct), ordered by
   `participant_id`. Failure condition: order-dependent output.
4. `two_resources_are_not_assumed_atomic` 鈥?storage A records prepare + Commit terminal, storage B
   records prepare only; `replay_gid` on B reports `terminal == None`, so a consumer must not infer
   a cross-resource commit from a local prepare. Failure condition: B reports a terminal decision it
   never durably recorded.
5. `gid_ledger_survives_reopen` 鈥?reopen the file-backed store and replay the same records.
   Failure condition: records lost.

### SC-18 鈥?declared RPO/RTO profile with repeatable recovery evidence

`crash_recovery_profile.rs`:

```rust
/// Declared durability profile. RPO is counted in committed commit_log entries that a restore is
/// allowed to lose; RTO is counted in reconciliation steps, not wall-clock time, so the evidence is
/// deterministic.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RecoveryProfile {
    pub max_lost_committed_sequences: u64,
    pub max_reconciliation_steps: u64,
}

impl RecoveryProfile {
    pub const fn strict_local() -> Self { Self { max_lost_committed_sequences: 0, max_reconciliation_steps: 8 } }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RecoveryReport {
    pub committed_sequences: Vec<u64>,
    pub recovered_sequences: Vec<u64>,
    pub lost_committed_sequences: Vec<u64>,
    pub reconciliation_steps: u64,
    pub profile_satisfied: bool,
}

impl SqliteMemoryStorage {
    /// Reconcile a restored store against a declared profile and report the exact gap.
    pub fn reconcile_recovery(&mut self, expected: &[u64], profile: RecoveryProfile) -> Result<RecoveryReport, StorageError>;
}
```

`reconcile_recovery` reads `commit_log` sequences from the live (restored) store, compares them
against `expected` (the sequences the test knows were committed), records
`lost_committed_sequences`, counts `reconciliation_steps` as the number of contiguous-prefix
repair/validation actions it performs (must be a deterministic function of the input, bounded by
`max_reconciliation_steps`), and sets `profile_satisfied` only when the lost set is within
`max_lost_committed_sequences` and the steps are within budget.

Tests in `tests/sc18_backup_restore_profile.rs`:

1. `committed_prefix_survives_backup_restore_with_rpo_zero` 鈥?commit 3 versions, snapshot, restore
   with a matching anchor, `reconcile_recovery(&[1,2,3], RecoveryProfile::strict_local())` reports
   `lost_committed_sequences == []` and `profile_satisfied == true`. Failure condition: any lost
   committed sequence or unsatisfied profile.
2. `replica_rollback_is_detected_and_refused` 鈥?restore an older backup (taken after sequence 2 but
   before 3) against an anchor raised to the sequence-3 fence 鈬?`Err(StorageError::StaleVersion)`;
   the live store keeps sequence 3. Failure condition: rollback accepted.
3. `recovery_evidence_is_repeatable_across_three_identical_runs` 鈥?run the whole
   backup/restore/reconcile procedure 3 times from the same deterministic workload and assert all
   three `RecoveryReport` values are identical. Failure condition: any divergence between runs
   (this catches sleep/timing/flakiness).
4. `declared_profile_detects_an_out_of_budget_gap` 鈥?a restore that loses 1 committed sequence
   under `RecoveryProfile { max_lost_committed_sequences: 0, .. }` reports
   `profile_satisfied == false` and lists the lost sequence. Failure condition: the profile is
   claimed satisfied while data is missing.

## Output format

Reply with, in this order, and nothing else:

1. A section `## crates/memory-storage-sqlite/src/lib.rs` containing the **exact minimal edit
   block(s)** needed to register the new modules (old text / new text), not the whole 158 KB file.
2. One fenced ` ```rust ` block per **complete new file**, each preceded by a line
   `## FILE: <path>` (paths exactly as listed above, including `tests/`).
3. A short `## Notes` list with at most 8 bullets: any place where you deviated from this spec and
   why.

Every file must be complete and compile-ready. Do not wrap multiple files in one fence. Do not
elide function bodies.
