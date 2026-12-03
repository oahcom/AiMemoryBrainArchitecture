//! SQLite adapters for the five RT-01 ports (`memory-event-store::uow_ports`).
//!
//! Every write runs on the caller's `&mut ActiveWriteTx`: no adapter opens a
//! transaction, opens a connection, or commits. Existing production statements
//! are proxied through the extracted `*_in` helpers; `accepted_events` /
//! `compile_outbox` live in `memory-event-store-sqlite`, so those two ports
//! return [`UowPortError::Unsupported`] instead of a synthetic success.
//!
//! Compile-time half of RT-01: only `ActiveWriteTx<'_>` implements
//! `UnitOfWorkWriteTx`, so a bare connection is rejected by the compiler.
//!
//! ```compile_fail,E0277
//! use memory_event_store::uow_ports::CompileOutboxPort;
//! use memory_storage_sqlite::uow_ports::SqliteCompileOutbox;
//!
//! fn enqueue_on_a_bare_connection(connection: &mut rusqlite::Connection) {
//!     let _ = SqliteCompileOutbox.enqueue_compile(connection, 1);
//! }
//! ```

use crate::authority::{DAuthorityPort, SqliteDAuthority};
use crate::gid_ledger::{ParticipantIdentity, TerminalDecision};
use crate::uow::ActiveWriteTx;
use crate::SqliteMemoryStorage;
use memory_domain::OpaqueId;
use memory_event_store::uow_ports::{
    CanonicalCommitPort, CompileOutboxPort, EventAcceptanceDraft, EventAcceptancePort,
    GidDecisionPort, GidParticipantPrepare, GidTerminalDecision, GidTerminalVerdict,
    PublicationDecisionPort, StorageProjectionWrite, UnitOfWorkWriteTx, UowPortError,
};
use memory_storage::StorageError;
use rusqlite::params;

impl UnitOfWorkWriteTx for ActiveWriteTx<'_> {}

fn port_error(error: StorageError) -> UowPortError {
    match error {
        StorageError::InvalidSchema
        | StorageError::InvalidReference
        | StorageError::StaleVersion
        | StorageError::IdempotencyConflict => UowPortError::Rejected("storage refused the write"),
        _ => UowPortError::StorageUnavailable,
    }
}

pub struct SqliteEventAcceptance;

impl EventAcceptancePort<ActiveWriteTx<'_>> for SqliteEventAcceptance {
    fn accept_event(
        &self,
        _tx: &mut ActiveWriteTx<'_>,
        _draft: &EventAcceptanceDraft,
    ) -> Result<i64, UowPortError> {
        // `accepted_events` / `event_payloads` are created by
        // `memory-event-store-sqlite` on its own connection. Writing them from
        // this transaction would cross databases or duplicate the schema.
        Err(UowPortError::Unsupported(
            "#2181: accepted_events schema ownership must move onto the single UoW",
        ))
    }
}

pub struct SqliteCompileOutbox;

impl CompileOutboxPort<ActiveWriteTx<'_>> for SqliteCompileOutbox {
    fn enqueue_compile(
        &self,
        _tx: &mut ActiveWriteTx<'_>,
        _accepted_event_row: i64,
    ) -> Result<i64, UowPortError> {
        Err(UowPortError::Unsupported(
            "#2181: compile_outbox is created by memory-event-store-sqlite",
        ))
    }
}

pub struct SqliteCanonicalCommit;

impl CanonicalCommitPort<ActiveWriteTx<'_>> for SqliteCanonicalCommit {
    fn advance_commit_cursor(&self, tx: &mut ActiveWriteTx<'_>) -> Result<u64, UowPortError> {
        SqliteDAuthority
            .advance_commit_cursor(tx.connection())
            .map_err(port_error)
    }

    fn apply_fenced_memory_mutation(
        &self,
        tx: &mut ActiveWriteTx<'_>,
        memory_id: &OpaqueId,
    ) -> Result<(), UowPortError> {
        // Fail closed: a canonical mutation without a D fence for the exact
        // target would let Storage decide what only D may decide.
        let fenced: bool = tx
            .connection()
            .query_row(
                "SELECT EXISTS(
                     SELECT 1 FROM authoritative_canonical_fences
                     WHERE target_kind = 'Memory' AND target_id = ?1
                 )",
                params![memory_id.as_str()],
                |row| row.get(0),
            )
            .map_err(|_| UowPortError::StorageUnavailable)?;

        if !fenced {
            return Err(UowPortError::Rejected("no D fence for the target"));
        }

        SqliteMemoryStorage::fence_memory_lifecycle_in_tx(tx.connection(), memory_id)
            .map_err(port_error)
    }
}

pub struct SqlitePublicationDecision;

impl PublicationDecisionPort<ActiveWriteTx<'_>> for SqlitePublicationDecision {
    fn record_projection(
        &self,
        tx: &mut ActiveWriteTx<'_>,
        write: &StorageProjectionWrite,
    ) -> Result<(), UowPortError> {
        SqliteMemoryStorage::record_projection_in(
            tx.connection(),
            &write.projection_key,
            write.generation,
            write.d_commit_cursor,
            write.d_fence_generation,
            &write.payload_digest,
            &write.scope,
        )
        .map_err(port_error)
    }
}

pub struct SqliteGidDecision;

impl GidDecisionPort<ActiveWriteTx<'_>> for SqliteGidDecision {
    fn record_participant_prepare(
        &self,
        tx: &mut ActiveWriteTx<'_>,
        prepare: &GidParticipantPrepare,
    ) -> Result<(), UowPortError> {
        SqliteMemoryStorage::record_participant_prepare_in(
            tx.connection(),
            &ParticipantIdentity {
                gid: prepare.gid.clone(),
                participant_id: prepare.participant_id.clone(),
                participant_tuple_digest: prepare.participant_tuple_digest.clone(),
            },
        )
        .map_err(port_error)
    }

    fn record_terminal_decision(
        &self,
        tx: &mut ActiveWriteTx<'_>,
        decision: &GidTerminalDecision,
    ) -> Result<(), UowPortError> {
        let verdict = match decision.decision {
            GidTerminalVerdict::Commit => TerminalDecision::Commit,
            GidTerminalVerdict::Abort => TerminalDecision::Abort,
        };

        SqliteMemoryStorage::record_terminal_decision_in(
            tx.connection(),
            &decision.gid,
            verdict,
            &decision.decision_authority,
            decision.d_commit_cursor,
        )
        .map(|_record| ())
        .map_err(port_error)
    }
}
