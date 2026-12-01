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

Continue the same deliverable. The ten files you produced compiled and all gates pass. Now close the
two remaining evidence gaps in the same crate. Output complete files only, no pseudocode, no
elisions, and no changes to existing public signatures.

## State on the branch (do not contradict)

`crates/memory-storage-sqlite/src/lib.rs` now registers, after `authoritative_fence`:

```rust
mod replica_visibility;
pub use replica_visibility::{AppliedPosition, ReplicaServingDecision};

mod projection_gate;
pub use projection_gate::{ProjectionGateDecision, ProjectionGateReason, ProjectionState};

mod restore_gate;
pub use restore_gate::{AnchorBinding, AntiRollbackAnchor, RestoreOutcome};

mod gid_ledger;
pub use gid_ledger::{GidReplay, ParticipantIdentity, TerminalDecision, TerminalRecord};

mod crash_recovery_profile;
pub use crash_recovery_profile::{RecoveryProfile, RecoveryReport};
```

`replica_visibility.rs` (verbatim public surface):

```rust
pub struct AppliedPosition {
    pub commit_sequence: u64,
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
}
pub enum ReplicaServingDecision {
    Serve,
    DenyMissingAppliedPosition,
    DenyStaleCommitSequence { applied: u64, authoritative: u64 },
    DenyStaleFence { applied: u64, authoritative: u64 },
    DenyStalePermissionEpoch { applied: u64, authoritative: u64 },
}
impl SqliteMemoryStorage {
    pub fn init_replica_visibility_schema(connection: &Connection) -> Result<(), StorageError>;
    pub fn record_replica_applied_position(&mut self, replica_id: &str, position: AppliedPosition) -> Result<(), StorageError>;
    pub fn replica_applied_position(&self, replica_id: &str) -> Result<Option<AppliedPosition>, StorageError>;
    pub fn replica_serving_decision(&self, replica_id: &str, authoritative: AppliedPosition) -> Result<ReplicaServingDecision, StorageError>;
    pub fn authoritative_serving_position(&self) -> Result<AppliedPosition, StorageError>;
}
```

`gid_ledger.rs` (verbatim public surface):

```rust
pub struct ParticipantIdentity {
    pub gid: String,
    pub participant_id: String,
    pub participant_tuple_digest: String,
}
pub enum TerminalDecision { Commit, Abort }
pub struct TerminalRecord {
    pub gid: String,
    pub decision: TerminalDecision,
    pub decision_authority: String,
    pub d_commit_cursor: u64,
}
pub struct GidReplay {
    pub gid: String,
    pub participants: Vec<ParticipantIdentity>,
    pub terminal: Option<TerminalRecord>,
}
impl SqliteMemoryStorage {
    pub fn init_gid_ledger_schema(connection: &Connection) -> Result<(), StorageError>;
    pub fn record_participant_prepare(&mut self, identity: &ParticipantIdentity) -> Result<(), StorageError>;
    pub fn record_terminal_decision(&mut self, gid: &str, decision: TerminalDecision, decision_authority: &str, d_commit_cursor: u64) -> Result<TerminalRecord, StorageError>;
    pub fn replay_gid(&self, gid: &str) -> Result<GidReplay, StorageError>;
}
```

Durable tables already created by `init_gid_ledger_schema`:
`gid_participants(gid, participant_id, participant_tuple_digest, PK(gid, participant_id))` and
`gid_terminal_decisions(gid PK, decision CHECK IN ('Commit','Abort'), decision_authority,
d_commit_cursor CHECK > 0)`.

## Constraint reminder

No new dependencies. No signature change to anything above. `cargo fmt --all -- --check`,
`cargo clippy --workspace --all-targets -- -D warnings` and every test must pass. No
`std::thread::sleep`, no wall-clock timeout, no randomness, no unordered iteration. Integration
tests may use `std`, `rusqlite`, `serde_json`, `memory_domain`, `memory_storage`,
`memory_storage_sqlite`.

## Deliverable 1 — `crates/memory-storage-sqlite/src/gid_terminal_authority.rs`

New module, registering line to be printed as an exact edit against the block shown above:

```rust
mod gid_terminal_authority;
pub use gid_terminal_authority::GidAuthorityResolution;
```

Public surface:

```rust
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct GidAuthorityResolution {
    pub gid: String,
    pub terminal: TerminalRecord,
    pub witnesses: usize,
}

impl SqliteMemoryStorage {
    /// Pure, deterministic resolution of one GID across one terminal-decision authority replay
    /// and zero or more participant replays. No storage access, no I/O.
    pub fn resolve_gid_terminal_authority(
        authority: &GidReplay,
        witnesses: &[GidReplay],
    ) -> Result<GidAuthorityResolution, StorageError>;
}
```

Validation order, each step failing closed:

1. `authority.gid` non-empty, else `StorageError::InvalidSchema`.
2. every witness `gid` equals `authority.gid`, else `StorageError::InvalidReference`.
3. `authority.terminal` is `Some`, else `StorageError::NotFoundOrNotVisible` — a store that only
   prepared can never be read as the decision authority.
4. every witness `terminal` is `None`, else `StorageError::PublicationStateConflict` — a second
   terminal decision outside the authority is a conflict, not a merge.
5. `authority.participants` non-empty, else `StorageError::InvalidSchema`.
6. for every participant identity in every witness: the same `participant_id` must exist in
   `authority.participants` with the same `participant_tuple_digest`, else
   `StorageError::IdempotencyConflict`; a witness identity absent from the authority is also
   `IdempotencyConflict`.
7. return `witnesses.len()` as `witnesses`.

## Deliverable 2 — `crates/memory-storage-sqlite/tests/sc17_cross_store_terminal_authority.rs`

Five tests, two independent file-backed stores (call them the authority store and the participant
store), each initialized with both `init_gid_ledger_schema` and, where the assertions need it,
`init_replica_visibility_schema`. Copy the existing helper shapes (`id`, `scope`, `memory`,
`version`, `path`, `cleanup`, `copy`-free) from `tests/sc17_gid_ledger.rs`.

1. `prepare_in_one_store_is_not_a_committed_fact` — the participant store records only a prepare;
   its `replay_gid` has `terminal == None`; `authoritative_serving_position().commit_sequence == 0`;
   `list_changes(None, ..)` returns no records. Failure condition: a prepare is presented as a
   committed fact or advances the serving position.
2. `crash_after_prepare_leaves_no_terminal_and_no_advance` — record the prepare, drop the store
   without any terminal record, reopen the same file; the participant list is preserved, `terminal`
   is still `None`, and the serving position is still zero. Failure condition: the crash is
   interpreted as a decision.
3. `terminal_in_authority_store_does_not_promote_the_participant_store` — the authority store
   records prepare plus a `Commit` terminal; the participant store records only a prepare; after
   reopening the participant store its `replay_gid` still has `terminal == None`, while the
   authority store reports the terminal. Failure condition: cross-store promotion without a durable
   local record.
4. `resolution_requires_exactly_one_terminal_authority` — with the same GID and matching
   participants, `resolve_gid_terminal_authority(&authority, &[participant])` returns the authority
   terminal with `witnesses == 1`; an authority replay with `terminal == None` returns
   `Err(NotFoundOrNotVisible)`; a witness carrying its own terminal returns
   `Err(PublicationStateConflict)`; a witness whose `gid` differs returns
   `Err(InvalidReference)`; a witness whose `participant_tuple_digest` differs from the authority
   returns `Err(IdempotencyConflict)`. Failure condition: any of these resolves successfully.
5. `resolution_is_deterministic_across_repeated_calls` — calling the resolver twice on the same
   inputs returns equal values, and calling it with the witnesses presented in reverse order
   returns an equal value. Failure condition: order- or call-dependent output.

## Deliverable 3 — `crates/memory-storage-sqlite/tests/sc10_multi_replica_convergence.rs`

Model three file-backed stores: `primary`, `replica-a`, `replica-b`. No network, no threads, no
sleep. Apply the authoritative commit stream into a replica by replaying the primary's
`list_changes` order into `commit_version` with the same memory id, version ids, version numbers,
parent ids, idempotency keys and request digests, then record the primary's
`authoritative_serving_position()` as the replica's applied position. Four tests:

1. `two_replicas_applying_the_same_authoritative_stream_converge` — after applying the full primary
   stream (three commits), `replica-a` and `replica-b` produce equal `read_current`, equal
   `list_changes(None, ..)` version ids in equal `commit_sequence` order, and both return `Serve`
   from `replica_serving_decision` against the primary position. Failure condition: any divergence
   between the two replicas.
2. `replica_that_lags_is_denied_service_until_it_catches_up` — `replica-b` applies only the first
   two commits; its serving decision against the primary position is
   `DenyStaleCommitSequence { applied, authoritative }` while `replica-a` returns `Serve`; after
   applying the third commit and re-recording the position, both return `Serve`. Failure condition:
   a lagging replica is served.
3. `out_of_order_application_diverges_and_is_not_served` — `replica-b` applies the third commit
   before the second (which must fail or produce a different change order), and its
   `list_changes` order or `read_current` differs from `replica-a`; assert the divergence
   explicitly and assert that recording the primary position does not make it equal. Failure
   condition: out-of-order application converges silently.
4. `convergence_is_repeatable_from_an_empty_replica` — build `replica-a` twice, from two fresh
   files, with the same input; both runs produce equal `read_current`, equal change order and equal
   serving decisions. Failure condition: non-repeatable convergence.

Any single `commit_version` performed on a replica uses the replica's own local store; record the
authoritative position only through `record_replica_applied_position`, never by copying numbers out
of the replica itself.

## Output format

1. Exact old/new edit block for `crates/memory-storage-sqlite/src/lib.rs`.
2. `## FILE: <path>` plus one fenced ```rust``` block per complete new file (the module and the two
   test files).
3. `## Notes` with at most 6 bullets, including any deviation.
