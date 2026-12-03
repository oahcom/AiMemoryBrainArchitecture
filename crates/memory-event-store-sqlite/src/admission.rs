//! SQLite adapter for the admission ledger port.
//!
//! This module owns the eight-table schema, the WAL/PRAGMA setup and every
//! `BEGIN IMMEDIATE` transaction the compiler's admission rules run in. The
//! compiler keeps the business rules and never sees a `Connection`.

use memory_event_store::admission::{
    AdmissionLedgerPort, AdmissionPortError, AdmissionTx, AttestationRow, AuthorizationDecisionRow,
    CanonicalCommitRow, DependencyEdgeRow, MetaRow, ProducerWorkRow, PublicationRow,
};
use rusqlite::{params, Connection, OptionalExtension, Transaction, TransactionBehavior};
use std::path::Path;
use std::time::Duration;

fn map_error(error: rusqlite::Error) -> AdmissionPortError {
    match error {
        rusqlite::Error::SqliteFailure(code, _)
            if code.code == rusqlite::ErrorCode::ConstraintViolation =>
        {
            AdmissionPortError::UniqueConflict
        }
        rusqlite::Error::QueryReturnedNoRows => AdmissionPortError::MissingRecord,
        _ => AdmissionPortError::StorageUnavailable,
    }
}

fn map_insert_error(error: rusqlite::Error) -> AdmissionPortError {
    map_error(error)
}

/// One physical admission ledger database.
pub struct SqliteAdmissionLedger {
    connection: Connection,
}

impl SqliteAdmissionLedger {
    /// Open a durable WAL-backed admission database, as required by §4.1–§4.3.
    pub fn open(path: impl AsRef<Path>) -> Result<Self, AdmissionPortError> {
        let connection =
            Connection::open(path).map_err(|_| AdmissionPortError::StorageUnavailable)?;
        connection
            .busy_timeout(Duration::from_secs(5))
            .map_err(|_| AdmissionPortError::StorageUnavailable)?;
        connection
            .execute_batch(
                "PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000;",
            )
            .map_err(|_| AdmissionPortError::StorageUnavailable)?;
        let mut store = Self { connection };
        store.initialize()?;
        Ok(store)
    }

    /// Open an in-memory admission database for isolated conformance tests (§4.1–§4.3).
    pub fn in_memory() -> Result<Self, AdmissionPortError> {
        let connection =
            Connection::open_in_memory().map_err(|_| AdmissionPortError::StorageUnavailable)?;
        connection
            .busy_timeout(Duration::from_secs(5))
            .map_err(|_| AdmissionPortError::StorageUnavailable)?;
        connection
            .execute_batch(
                "PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000;",
            )
            .map_err(|_| AdmissionPortError::StorageUnavailable)?;
        let mut store = Self { connection };
        store.initialize()?;
        Ok(store)
    }

    /// Test-only raw handle. Compiled only with the `test-support` feature so
    /// production builds cannot reach a `Connection` through this crate.
    #[cfg(feature = "test-support")]
    pub fn connection_mut(&mut self) -> &mut Connection {
        &mut self.connection
    }
}

/// Typed operations inside one immediate transaction.
struct SqliteAdmissionTx<'a> {
    tx: &'a Transaction<'a>,
}

impl AdmissionTx for SqliteAdmissionTx<'_> {
    fn producer_work(
        &self,
        work_item_id: &str,
    ) -> Result<Option<ProducerWorkRow>, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT request_digest,request_json,receipt_json,state_json FROM producer_work WHERE work_item_id=?1",
                [work_item_id],
                |row| {
                    Ok(ProducerWorkRow {
                        request_digest: row.get(0)?,
                        request_json: row.get(1)?,
                        receipt_json: row.get(2)?,
                        state_json: row.get(3)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn update_producer_work_state(
        &mut self,
        work_item_id: &str,
        state_json: &str,
    ) -> Result<(), AdmissionPortError> {
        self.tx
            .execute(
                "UPDATE producer_work SET state_json=?1 WHERE work_item_id=?2",
                params![state_json, work_item_id],
            )
            .map_err(map_error)?;
        Ok(())
    }

    fn insert_producer_work(
        &mut self,
        work_item_id: &str,
        request_digest: &str,
        request_json: &str,
        state_json: &str,
    ) -> Result<u64, AdmissionPortError> {
        self.tx
            .execute(
                "INSERT INTO producer_work(work_item_id,request_digest,request_json,receipt_json,state_json) VALUES(?1,?2,?3,'',?4)",
                params![work_item_id, request_digest, request_json, state_json],
            )
            .map_err(map_insert_error)?;
        Ok(self.tx.last_insert_rowid() as u64)
    }

    fn update_producer_work_receipt(
        &mut self,
        work_item_id: &str,
        receipt_json: &str,
    ) -> Result<(), AdmissionPortError> {
        self.tx
            .execute(
                "UPDATE producer_work SET receipt_json=?1 WHERE work_item_id=?2",
                params![receipt_json, work_item_id],
            )
            .map_err(map_error)?;
        Ok(())
    }

    fn producer_work_exists(&self, work_item_id: &str) -> Result<bool, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT EXISTS(SELECT 1 FROM producer_work WHERE work_item_id=?1)",
                [work_item_id],
                |row| row.get(0),
            )
            .map_err(map_error)
    }

    fn is_producer_registered(&self, producer_id: &str) -> Result<bool, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT EXISTS(SELECT 1 FROM producer_registry WHERE producer_id=?1)",
                [producer_id],
                |row| row.get(0),
            )
            .map_err(map_error)
    }

    fn dependency_by_id(
        &self,
        dependency_id: &str,
    ) -> Result<Option<DependencyEdgeRow>, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT request_digest,request_json,receipt_json FROM dependency_edges WHERE dependency_id=?1",
                [dependency_id],
                |row| {
                    Ok(DependencyEdgeRow {
                        request_digest: row.get(0)?,
                        request_json: row.get(1)?,
                        receipt_json: row.get(2)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn dependency_edges_for_artifact(
        &self,
        artifact_ref: &str,
        artifact_version: &str,
    ) -> Result<Vec<DependencyEdgeRow>, AdmissionPortError> {
        let mut statement = self
            .tx
            .prepare(
                "SELECT request_digest,request_json,receipt_json FROM dependency_edges WHERE artifact_ref=?1 AND artifact_version=?2",
            )
            .map_err(map_error)?;
        let rows = statement
            .query_map(params![artifact_ref, artifact_version], |row| {
                Ok(DependencyEdgeRow {
                    request_digest: row.get(0)?,
                    request_json: row.get(1)?,
                    receipt_json: row.get(2)?,
                })
            })
            .map_err(map_error)?;
        let mut edges = Vec::new();
        for row in rows {
            edges.push(row.map_err(map_error)?);
        }
        Ok(edges)
    }

    fn insert_dependency(
        &mut self,
        dependency_id: &str,
        artifact_ref: &str,
        artifact_version: &str,
        work_item_id: &str,
        request_digest: &str,
        request_json: &str,
        receipt_json: &str,
    ) -> Result<(), AdmissionPortError> {
        self.tx
            .execute(
                "INSERT INTO dependency_edges(dependency_id,artifact_ref,artifact_version,work_item_id,request_digest,request_json,receipt_json) VALUES(?1,?2,?3,?4,?5,?6,?7)",
                params![
                    dependency_id,
                    artifact_ref,
                    artifact_version,
                    work_item_id,
                    request_digest,
                    request_json,
                    receipt_json
                ],
            )
            .map_err(map_insert_error)?;
        Ok(())
    }

    fn meta(&self) -> Result<MetaRow, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT fence_generation,protocol_sequence FROM admission_meta WHERE singleton=1",
                [],
                |row| {
                    Ok(MetaRow {
                        fence_generation: row.get::<_, i64>(0)? as u64,
                        protocol_sequence: row.get::<_, i64>(1)? as u64,
                    })
                },
            )
            .map_err(map_error)
    }

    fn update_meta(
        &mut self,
        fence_generation: u64,
        protocol_sequence: u64,
    ) -> Result<(), AdmissionPortError> {
        let updated = self
            .tx
            .execute(
                "UPDATE admission_meta SET fence_generation=?1,protocol_sequence=?2 WHERE singleton=1",
                params![fence_generation as i64, protocol_sequence as i64],
            )
            .map_err(map_error)?;
        if updated != 1 {
            return Err(AdmissionPortError::MissingRecord);
        }
        Ok(())
    }

    fn publication_by_id(
        &self,
        publication_id: &str,
    ) -> Result<Option<PublicationRow>, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT request_digest,receipt_json FROM publication_receipts WHERE publication_id=?1",
                [publication_id],
                |row| {
                    Ok(PublicationRow {
                        request_digest: row.get(0)?,
                        receipt_json: row.get(1)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn insert_publication(
        &mut self,
        publication_id: &str,
        artifact_ref: &str,
        artifact_version: &str,
        request_digest: &str,
        receipt_json: &str,
    ) -> Result<(), AdmissionPortError> {
        self.tx
            .execute(
                "INSERT INTO publication_receipts(publication_id,artifact_ref,artifact_version,request_digest,receipt_json) VALUES(?1,?2,?3,?4,?5)",
                params![
                    publication_id,
                    artifact_ref,
                    artifact_version,
                    request_digest,
                    receipt_json
                ],
            )
            .map_err(map_insert_error)?;
        Ok(())
    }

    fn canonical_commit(
        &self,
        commit_id: &str,
    ) -> Result<Option<CanonicalCommitRow>, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT issuer_id,subject_digest,issued_at,signature FROM canonical_commits WHERE commit_id=?1",
                [commit_id],
                |row| {
                    Ok(CanonicalCommitRow {
                        issuer_id: row.get(0)?,
                        subject_digest: row.get(1)?,
                        issued_at: row.get(2)?,
                        signature: row.get(3)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn insert_canonical_commit(
        &mut self,
        commit_id: &str,
        issuer_id: &str,
        subject_digest: &str,
        issued_at: &str,
        signature: &str,
    ) -> Result<(), AdmissionPortError> {
        self.tx
            .execute(
                "INSERT INTO canonical_commits(commit_id,issuer_id,subject_digest,issued_at,signature)
                 VALUES(?1,?2,?3,?4,?5)",
                params![commit_id, issuer_id, subject_digest, issued_at, signature],
            )
            .map_err(map_insert_error)?;
        Ok(())
    }

    fn authorization_decision(
        &self,
        decision_id: &str,
    ) -> Result<Option<AuthorizationDecisionRow>, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT issuer_id,subject_digest,issued_at,decision_kind,signature
                 FROM authorization_decisions
                 WHERE decision_id=?1",
                [decision_id],
                |row| {
                    Ok(AuthorizationDecisionRow {
                        issuer_id: row.get(0)?,
                        subject_digest: row.get(1)?,
                        issued_at: row.get(2)?,
                        decision_kind: row.get(3)?,
                        signature: row.get(4)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn insert_authorization_decision(
        &mut self,
        decision_id: &str,
        issuer_id: &str,
        subject_digest: &str,
        issued_at: &str,
        decision_kind: &str,
        signature: &str,
    ) -> Result<(), AdmissionPortError> {
        self.tx
            .execute(
                "INSERT INTO authorization_decisions(
                    decision_id,issuer_id,subject_digest,issued_at,decision_kind,signature
                 )
                 VALUES(?1,?2,?3,?4,?5,?6)",
                params![
                    decision_id,
                    issuer_id,
                    subject_digest,
                    issued_at,
                    decision_kind,
                    signature
                ],
            )
            .map_err(map_insert_error)?;
        Ok(())
    }

    fn attestation(
        &self,
        attestation_id: &str,
    ) -> Result<Option<AttestationRow>, AdmissionPortError> {
        self.tx
            .query_row(
                "SELECT issuer_id,subject_digest,issued_at,signature
                 FROM i_attestations
                 WHERE attestation_id=?1",
                [attestation_id],
                |row| {
                    Ok(AttestationRow {
                        issuer_id: row.get(0)?,
                        subject_digest: row.get(1)?,
                        issued_at: row.get(2)?,
                        signature: row.get(3)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn insert_attestation(
        &mut self,
        attestation_id: &str,
        issuer_id: &str,
        subject_digest: &str,
        issued_at: &str,
        signature: &str,
    ) -> Result<(), AdmissionPortError> {
        self.tx
            .execute(
                "INSERT INTO i_attestations(
                    attestation_id,issuer_id,subject_digest,issued_at,signature
                 )
                 VALUES(?1,?2,?3,?4,?5)",
                params![
                    attestation_id,
                    issuer_id,
                    subject_digest,
                    issued_at,
                    signature
                ],
            )
            .map_err(map_insert_error)?;
        Ok(())
    }
}

impl AdmissionLedgerPort for SqliteAdmissionLedger {
    fn initialize(&mut self) -> Result<(), AdmissionPortError> {
        self.connection
            .execute_batch(
                "CREATE TABLE IF NOT EXISTS admission_meta (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    fence_generation INTEGER NOT NULL CHECK(fence_generation>=0),
                    protocol_sequence INTEGER NOT NULL CHECK(protocol_sequence>=0)
                 );
                 INSERT OR IGNORE INTO admission_meta(singleton,fence_generation,protocol_sequence) VALUES(1,0,0);
                 CREATE TABLE IF NOT EXISTS producer_registry (
                    producer_id TEXT PRIMARY KEY,
                    registered_at TEXT NOT NULL,
                    registry_digest TEXT NOT NULL
                 );
                 CREATE TABLE IF NOT EXISTS producer_work (
                    ledger_sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    work_item_id TEXT NOT NULL UNIQUE,
                    request_digest TEXT NOT NULL,
                    request_json TEXT NOT NULL,
                    receipt_json TEXT NOT NULL,
                    state_json TEXT NOT NULL
                 );
                 CREATE TABLE IF NOT EXISTS dependency_edges (
                    ledger_sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    dependency_id TEXT NOT NULL UNIQUE,
                    artifact_ref TEXT NOT NULL,
                    artifact_version TEXT NOT NULL,
                    work_item_id TEXT NOT NULL,
                    request_digest TEXT NOT NULL,
                    request_json TEXT NOT NULL,
                    receipt_json TEXT NOT NULL
                 );
                 CREATE INDEX IF NOT EXISTS dependency_artifact_idx
                    ON dependency_edges(artifact_ref,artifact_version);
                 CREATE TABLE IF NOT EXISTS publication_receipts (
                    publication_id TEXT PRIMARY KEY,
                    artifact_ref TEXT NOT NULL,
                    artifact_version TEXT NOT NULL,
                    request_digest TEXT NOT NULL,
                    receipt_json TEXT NOT NULL
                 );
                 CREATE TABLE IF NOT EXISTS canonical_commits (
                    commit_id       TEXT PRIMARY KEY NOT NULL,
                    issuer_id       TEXT NOT NULL,
                    subject_digest  TEXT NOT NULL,
                    issued_at       TEXT NOT NULL,
                    signature       TEXT NOT NULL
                 );
                 CREATE TABLE IF NOT EXISTS authorization_decisions (
                    decision_id      TEXT PRIMARY KEY NOT NULL,
                    issuer_id        TEXT NOT NULL,
                    subject_digest   TEXT NOT NULL,
                    issued_at        TEXT NOT NULL,
                    decision_kind    TEXT NOT NULL,
                    signature        TEXT NOT NULL
                 );
                 CREATE TABLE IF NOT EXISTS i_attestations (
                    attestation_id   TEXT PRIMARY KEY NOT NULL,
                    issuer_id        TEXT NOT NULL,
                    subject_digest   TEXT NOT NULL,
                    issued_at        TEXT NOT NULL,
                    signature        TEXT NOT NULL
                 );"
            )
            .map_err(|_| AdmissionPortError::StorageUnavailable)
    }

    fn insert_producer(
        &mut self,
        producer_id: &str,
        registered_at: &str,
        registry_digest: &str,
    ) -> Result<(), AdmissionPortError> {
        self.connection
            .execute(
                "INSERT INTO producer_registry(producer_id,registered_at,registry_digest) VALUES(?1,?2,?3)",
                params![producer_id, registered_at, registry_digest],
            )
            .map_err(map_insert_error)?;
        Ok(())
    }

    fn is_producer_registered(&self, producer_id: &str) -> Result<bool, AdmissionPortError> {
        self.connection
            .query_row(
                "SELECT EXISTS(SELECT 1 FROM producer_registry WHERE producer_id=?1)",
                [producer_id],
                |row| row.get(0),
            )
            .map_err(map_error)
    }

    fn producer_work(
        &self,
        work_item_id: &str,
    ) -> Result<Option<ProducerWorkRow>, AdmissionPortError> {
        self.connection
            .query_row(
                "SELECT request_digest,request_json,receipt_json,state_json FROM producer_work WHERE work_item_id=?1",
                [work_item_id],
                |row| {
                    Ok(ProducerWorkRow {
                        request_digest: row.get(0)?,
                        request_json: row.get(1)?,
                        receipt_json: row.get(2)?,
                        state_json: row.get(3)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn producer_work_exists(&self, work_item_id: &str) -> Result<bool, AdmissionPortError> {
        self.connection
            .query_row(
                "SELECT EXISTS(SELECT 1 FROM producer_work WHERE work_item_id=?1)",
                [work_item_id],
                |row| row.get(0),
            )
            .map_err(map_error)
    }

    fn dependency_edges_for_artifact(
        &self,
        artifact_ref: &str,
        artifact_version: &str,
    ) -> Result<Vec<DependencyEdgeRow>, AdmissionPortError> {
        let mut statement = self
            .connection
            .prepare(
                "SELECT request_digest,request_json,receipt_json FROM dependency_edges WHERE artifact_ref=?1 AND artifact_version=?2",
            )
            .map_err(map_error)?;
        let rows = statement
            .query_map(params![artifact_ref, artifact_version], |row| {
                Ok(DependencyEdgeRow {
                    request_digest: row.get(0)?,
                    request_json: row.get(1)?,
                    receipt_json: row.get(2)?,
                })
            })
            .map_err(map_error)?;
        let mut edges = Vec::new();
        for row in rows {
            edges.push(row.map_err(map_error)?);
        }
        Ok(edges)
    }

    fn producer_ledger_count(&self) -> Result<u64, AdmissionPortError> {
        self.connection
            .query_row("SELECT COUNT(*) FROM producer_work", [], |row| {
                row.get::<_, i64>(0)
            })
            .map(|count| count as u64)
            .map_err(map_error)
    }

    fn dependency_ledger_count(&self) -> Result<u64, AdmissionPortError> {
        self.connection
            .query_row("SELECT COUNT(*) FROM dependency_edges", [], |row| {
                row.get::<_, i64>(0)
            })
            .map(|count| count as u64)
            .map_err(map_error)
    }

    fn publication_receipt_count(&self) -> Result<u64, AdmissionPortError> {
        self.connection
            .query_row("SELECT COUNT(*) FROM publication_receipts", [], |row| {
                row.get::<_, i64>(0)
            })
            .map(|count| count as u64)
            .map_err(map_error)
    }

    fn is_artifact_visible(
        &self,
        artifact_ref: &str,
        artifact_version: &str,
    ) -> Result<bool, AdmissionPortError> {
        let count: i64 = self
            .connection
            .query_row(
                "SELECT COUNT(*) FROM publication_receipts WHERE artifact_ref=?1 AND artifact_version=?2",
                params![artifact_ref, artifact_version],
                |row| row.get(0),
            )
            .map_err(map_error)?;
        Ok(count > 0)
    }

    fn publication_by_id(
        &self,
        publication_id: &str,
    ) -> Result<Option<PublicationRow>, AdmissionPortError> {
        self.connection
            .query_row(
                "SELECT request_digest,receipt_json FROM publication_receipts WHERE publication_id=?1",
                [publication_id],
                |row| {
                    Ok(PublicationRow {
                        request_digest: row.get(0)?,
                        receipt_json: row.get(1)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn meta(&self) -> Result<MetaRow, AdmissionPortError> {
        self.connection
            .query_row(
                "SELECT fence_generation,protocol_sequence FROM admission_meta WHERE singleton=1",
                [],
                |row| {
                    Ok(MetaRow {
                        fence_generation: row.get::<_, i64>(0)? as u64,
                        protocol_sequence: row.get::<_, i64>(1)? as u64,
                    })
                },
            )
            .map_err(map_error)
    }

    fn canonical_commit(
        &self,
        commit_id: &str,
    ) -> Result<Option<CanonicalCommitRow>, AdmissionPortError> {
        self.connection
            .query_row(
                "SELECT issuer_id,subject_digest,issued_at,signature FROM canonical_commits WHERE commit_id=?1",
                [commit_id],
                |row| {
                    Ok(CanonicalCommitRow {
                        issuer_id: row.get(0)?,
                        subject_digest: row.get(1)?,
                        issued_at: row.get(2)?,
                        signature: row.get(3)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn authorization_decision(
        &self,
        decision_id: &str,
    ) -> Result<Option<AuthorizationDecisionRow>, AdmissionPortError> {
        self.connection
            .query_row(
                "SELECT issuer_id,subject_digest,issued_at,decision_kind,signature
                 FROM authorization_decisions
                 WHERE decision_id=?1",
                [decision_id],
                |row| {
                    Ok(AuthorizationDecisionRow {
                        issuer_id: row.get(0)?,
                        subject_digest: row.get(1)?,
                        issued_at: row.get(2)?,
                        decision_kind: row.get(3)?,
                        signature: row.get(4)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn attestation(
        &self,
        attestation_id: &str,
    ) -> Result<Option<AttestationRow>, AdmissionPortError> {
        self.connection
            .query_row(
                "SELECT issuer_id,subject_digest,issued_at,signature
                 FROM i_attestations
                 WHERE attestation_id=?1",
                [attestation_id],
                |row| {
                    Ok(AttestationRow {
                        issuer_id: row.get(0)?,
                        subject_digest: row.get(1)?,
                        issued_at: row.get(2)?,
                        signature: row.get(3)?,
                    })
                },
            )
            .optional()
            .map_err(map_error)
    }

    fn with_immediate_tx<T, E, F>(&mut self, body: F) -> Result<T, E>
    where
        F: FnOnce(&mut dyn AdmissionTx) -> Result<T, E>,
        E: From<AdmissionPortError>,
    {
        let tx = self
            .connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(|_| E::from(AdmissionPortError::TransactionAborted))?;
        let mut wrapper = SqliteAdmissionTx { tx: &tx };
        let output = body(&mut wrapper)?;
        tx.commit()
            .map_err(|_| E::from(AdmissionPortError::TransactionAborted))?;
        Ok(output)
    }
}
