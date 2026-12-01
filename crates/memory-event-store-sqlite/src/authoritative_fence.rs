use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};

use rusqlite::{params, Connection, OptionalExtension, TransactionBehavior};

#[derive(Debug)]
pub enum AuthoritativeFenceError {
    Sqlite(rusqlite::Error),
    Io(std::io::Error),
    InvalidProjection(&'static str),
    AuthorityConflict(&'static str),
    AuthorityRegression(&'static str),
    NonAuthoritativeIssuer(&'static str),
    StaleProjection(&'static str),
    InvalidScope(i64),
    MissingSchema(&'static str),
    Integrity(String),
}

impl From<rusqlite::Error> for AuthoritativeFenceError {
    fn from(value: rusqlite::Error) -> Self {
        Self::Sqlite(value)
    }
}

impl From<std::io::Error> for AuthoritativeFenceError {
    fn from(value: std::io::Error) -> Self {
        Self::Io(value)
    }
}

impl fmt::Display for AuthoritativeFenceError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Sqlite(e) => write!(f, "SQLite error: {e}"),
            Self::Io(e) => write!(f, "I/O error: {e}"),
            Self::InvalidProjection(s) => write!(f, "invalid projection: {s}"),
            Self::AuthorityConflict(s) => write!(f, "authority conflict: {s}"),
            Self::AuthorityRegression(s) => write!(f, "authority regression: {s}"),
            Self::NonAuthoritativeIssuer(s) => {
                write!(f, "non-authoritative issuer: {s}")
            }
            Self::StaleProjection(s) => write!(f, "stale projection: {s}"),
            Self::InvalidScope(id) => write!(f, "invalid scope id: {id}"),
            Self::MissingSchema(s) => write!(f, "missing or invalid schema: {s}"),
            Self::Integrity(s) => write!(f, "integrity check failed: {s}"),
        }
    }
}

impl std::error::Error for AuthoritativeFenceError {}

/// The only principal allowed to issue logical Fence/Cursor values.
///
/// Storage persists and validates these values; it never derives or advances
/// them (storage-physical-consistency-contract L194, L195, L198, L297, L288).
pub const D_AUTHORITY_ISSUER: &str = "D";

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthoritativeFenceProjection {
    pub namespace_key: String,
    pub issuer: String,
    pub d_fence_generation: u64,
    pub d_commit_cursor: u64,
    pub i_permission_epoch: u64,
    pub reason_digest: String,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorityRestoreGate {
    pub required_projections: Vec<AuthoritativeFenceProjection>,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct AuthorityWatermarks {
    pub max_d_fence_generation: u64,
    pub max_i_permission_epoch: u64,
}

#[derive(Clone, Debug)]
pub struct AuthoritativeForgetFence {
    path: PathBuf,
}

impl AuthoritativeForgetFence {
    pub fn open(path: impl AsRef<Path>) -> Result<Self, AuthoritativeFenceError> {
        let path = path.as_ref().to_path_buf();
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent)?;
        }
        let conn = Connection::open(&path)?;
        conn.execute_batch(
            "PRAGMA journal_mode=WAL;
             PRAGMA synchronous=FULL;
             PRAGMA foreign_keys=ON;
             CREATE TABLE IF NOT EXISTS authoritative_forget_projections (
                 namespace_key TEXT PRIMARY KEY,
                 issuer TEXT NOT NULL,
                 d_fence_generation INTEGER NOT NULL CHECK(d_fence_generation > 0),
                 d_commit_cursor INTEGER NOT NULL CHECK(d_commit_cursor > 0),
                 i_permission_epoch INTEGER NOT NULL CHECK(i_permission_epoch > 0),
                 reason_digest TEXT NOT NULL,
                 recorded_at TEXT NOT NULL
             );
             DROP TABLE IF EXISTS authority_watermarks;",
        )?;

        // Existing local projections predate issuer binding. They are not
        // silently promoted to D-authoritative projections (L325-L329).
        let has_issuer: bool = {
            let mut stmt = conn.prepare("PRAGMA table_info(authoritative_forget_projections)")?;
            let columns = stmt.query_map([], |row| row.get::<_, String>(1))?;
            let names: Vec<String> = columns.collect::<Result<_, _>>()?;
            names.iter().any(|name| name == "issuer")
        };

        if !has_issuer {
            conn.execute(
                "ALTER TABLE authoritative_forget_projections
                 ADD COLUMN issuer TEXT NOT NULL DEFAULT 'LEGACY_UNVERIFIED'",
                [],
            )?;
        }

        // A legacy projection remains UNKNOWN until D explicitly reissues it.
        // It is excluded from authority watermarks and cannot establish authority.
        // Prevent row deletion: derived MAX watermarks must not decrease.
        conn.execute_batch(
            "CREATE TRIGGER IF NOT EXISTS authoritative_forget_projections_no_delete
             BEFORE DELETE ON authoritative_forget_projections
             BEGIN
                 SELECT RAISE(ABORT, 'authoritative projections cannot be deleted');
             END;",
        )?;

        Ok(Self { path })
    }

    fn connect(&self) -> Result<Connection, AuthoritativeFenceError> {
        let conn = Connection::open(&self.path)?;
        conn.execute_batch("PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON;")?;
        Ok(conn)
    }

    /// Returns the maxima of verified D-issued namespace projections.
    ///
    /// LEGACY_UNVERIFIED rows are UNKNOWN, not authority evidence, and are
    /// deliberately excluded until replaced by an explicit D reissuance.
    /// Empty stores return 0/0, matching the former singleton's initial state.
    pub fn authority_watermarks(
        &self,
    ) -> Result<AuthorityWatermarks, AuthoritativeFenceError> {
        let conn = self.connect()?;
        Ok(conn.query_row(
            "SELECT COALESCE(MAX(d_fence_generation), 0),
                    COALESCE(MAX(i_permission_epoch), 0)
             FROM authoritative_forget_projections
             WHERE issuer=?1",
            [D_AUTHORITY_ISSUER],
            |row| {
                Ok(AuthorityWatermarks {
                    max_d_fence_generation: row.get::<_, i64>(0)? as u64,
                    max_i_permission_epoch: row.get::<_, i64>(1)? as u64,
                })
            },
        )?)
    }

    pub fn is_namespace_fenced(
        &self,
        namespace_key: &str,
    ) -> Result<bool, AuthoritativeFenceError> {
        let conn = self.connect()?;
        Ok(conn.query_row(
            "SELECT EXISTS(
                 SELECT 1 FROM authoritative_forget_projections
                 WHERE namespace_key=?1
             )",
            [namespace_key],
            |row| row.get(0),
        )?)
    }

    pub fn apply_projection(
        &self,
        projection: &AuthoritativeFenceProjection,
    ) -> Result<(), AuthoritativeFenceError> {
        if projection.namespace_key.trim().is_empty() {
            return Err(AuthoritativeFenceError::InvalidProjection(
                "empty namespace_key",
            ));
        }

        if projection.issuer != D_AUTHORITY_ISSUER {
            return Err(AuthoritativeFenceError::NonAuthoritativeIssuer(
                "projection was not issued by D",
            ));
        }

        if projection.reason_digest.trim().is_empty() {
            return Err(AuthoritativeFenceError::InvalidProjection(
                "empty reason_digest",
            ));
        }

        for value in [
            projection.d_fence_generation,
            projection.d_commit_cursor,
            projection.i_permission_epoch,
        ] {
            if value == 0 || value > i64::MAX as u64 {
                return Err(AuthoritativeFenceError::InvalidProjection(
                    "authority values must be positive SQLite integers",
                ));
            }
        }

        let mut conn = self.connect()?;
        let tx = conn.transaction_with_behavior(TransactionBehavior::Immediate)?;

        let existing = tx
            .query_row(
                "SELECT issuer, d_fence_generation, d_commit_cursor,
                        i_permission_epoch, reason_digest
                 FROM authoritative_forget_projections
                 WHERE namespace_key=?1",
                [&projection.namespace_key],
                |row| {
                    Ok((
                        row.get::<_, String>(0)?,
                        row.get::<_, i64>(1)?,
                        row.get::<_, i64>(2)?,
                        row.get::<_, i64>(3)?,
                        row.get::<_, String>(4)?,
                    ))
                },
            )
            .optional()?;

        if let Some((issuer, old_gen, old_cursor, old_epoch, old_digest)) = existing {
            if issuer != D_AUTHORITY_ISSUER && issuer != "LEGACY_UNVERIFIED" {
                return Err(AuthoritativeFenceError::NonAuthoritativeIssuer(
                    "stored projection has no verified D issuer",
                ));
            }

            // Only an already verified D projection participates in regression
            // checks. Legacy values are untrusted and must not constrain D's
            // first explicit reissuance.
            if issuer == D_AUTHORITY_ISSUER {
                let old_gen = old_gen as u64;
                let old_cursor = old_cursor as u64;
                let old_epoch = old_epoch as u64;

                if old_gen == projection.d_fence_generation
                    && old_cursor == projection.d_commit_cursor
                    && old_epoch == projection.i_permission_epoch
                    && old_digest == projection.reason_digest
                {
                    tx.commit()?;
                    return Ok(());
                }

                if projection.d_fence_generation < old_gen {
                    return Err(AuthoritativeFenceError::AuthorityRegression(
                        "D fence generation moved backwards",
                    ));
                }

                if projection.d_commit_cursor < old_cursor {
                    return Err(AuthoritativeFenceError::AuthorityRegression(
                        "D commit cursor moved backwards",
                    ));
                }

                if projection.i_permission_epoch < old_epoch {
                    return Err(AuthoritativeFenceError::AuthorityRegression(
                        "I permission epoch moved backwards",
                    ));
                }

                if projection.d_fence_generation == old_gen {
                    return Err(AuthoritativeFenceError::AuthorityConflict(
                        "same D generation has different projection contents",
                    ));
                }
            }

            tx.execute(
                "UPDATE authoritative_forget_projections
                 SET issuer=?1,
                     d_fence_generation=?2,
                     d_commit_cursor=?3,
                     i_permission_epoch=?4,
                     reason_digest=?5,
                     recorded_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')
                 WHERE namespace_key=?6",
                params![
                    projection.issuer,
                    projection.d_fence_generation as i64,
                    projection.d_commit_cursor as i64,
                    projection.i_permission_epoch as i64,
                    projection.reason_digest,
                    projection.namespace_key
                ],
            )?;

            tx.commit()?;
            return Ok(());
        }

        tx.execute(
            "INSERT INTO authoritative_forget_projections
             (namespace_key, issuer, d_fence_generation, d_commit_cursor,
              i_permission_epoch, reason_digest, recorded_at)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6,
                     strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            params![
                projection.namespace_key,
                projection.issuer,
                projection.d_fence_generation as i64,
                projection.d_commit_cursor as i64,
                projection.i_permission_epoch as i64,
                projection.reason_digest
            ],
        )?;

        tx.commit()?;
        Ok(())
    }

    pub fn restore_backup_with_gate(
        &self,
        backup: impl AsRef<Path>,
        live: impl AsRef<Path>,
        gate: &AuthorityRestoreGate,
    ) -> Result<usize, AuthoritativeFenceError> {
        let mut fence_conn = self.connect()?;
        let tx = fence_conn.transaction_with_behavior(TransactionBehavior::Immediate)?;

        if gate.required_projections.is_empty() {
            return Err(AuthoritativeFenceError::StaleProjection(
                "restore gate has no namespace requirements",
            ));
        }

        for required in &gate.required_projections {
            if required.namespace_key.trim().is_empty()
                || required.reason_digest.trim().is_empty()
                || required.issuer != D_AUTHORITY_ISSUER
                || required.d_fence_generation == 0
                || required.d_commit_cursor == 0
                || required.i_permission_epoch == 0
                || required.d_fence_generation > i64::MAX as u64
                || required.d_commit_cursor > i64::MAX as u64
                || required.i_permission_epoch > i64::MAX as u64
            {
                return Err(AuthoritativeFenceError::InvalidProjection(
                    "invalid D restore requirement",
                ));
            }

            let actual = tx
                .query_row(
                    "SELECT issuer, d_fence_generation, d_commit_cursor,
                            i_permission_epoch, reason_digest
                     FROM authoritative_forget_projections
                     WHERE namespace_key=?1",
                    [&required.namespace_key],
                    |row| {
                        Ok((
                            row.get::<_, String>(0)?,
                            row.get::<_, i64>(1)? as u64,
                            row.get::<_, i64>(2)? as u64,
                            row.get::<_, i64>(3)? as u64,
                            row.get::<_, String>(4)?,
                        ))
                    },
                )
                .optional()?;

            let Some((issuer, generation, cursor, epoch, digest)) = actual else {
                return Err(AuthoritativeFenceError::StaleProjection(
                    "required namespace projection is missing",
                ));
            };

            if issuer != D_AUTHORITY_ISSUER {
                return Err(AuthoritativeFenceError::NonAuthoritativeIssuer(
                    "restore projection is not D-issued",
                ));
            }

            if generation < required.d_fence_generation
                || cursor < required.d_commit_cursor
                || epoch < required.i_permission_epoch
            {
                return Err(AuthoritativeFenceError::StaleProjection(
                    "namespace projection does not cover required D snapshot",
                ));
            }

            if generation == required.d_fence_generation
                && (cursor != required.d_commit_cursor || digest != required.reason_digest)
            {
                return Err(AuthoritativeFenceError::StaleProjection(
                    "same-generation projection differs from required D snapshot",
                ));
            }
        }

        let mut stmt = tx.prepare("SELECT namespace_key FROM authoritative_forget_projections")?;
        let namespaces: Vec<String> = stmt
            .query_map([], |row| row.get(0))?
            .collect::<Result<_, _>>()?;
        drop(stmt);

        let live = live.as_ref();
        let parent = live.parent().unwrap_or_else(|| Path::new("."));
        fs::create_dir_all(parent)?;

        let file_name = live
            .file_name()
            .ok_or(AuthoritativeFenceError::InvalidProjection(
                "live path has no filename",
            ))?;
        let stage = parent.join(format!(
            ".{}.restore-{}.tmp",
            file_name.to_string_lossy(),
            std::process::id()
        ));

        let result = (|| {
            fs::copy(backup.as_ref(), &stage)?;
            let staged = Connection::open(&stage)?;

            for table in ["accepted_events", "event_payloads", "compile_outbox"] {
                let exists: bool = staged.query_row(
                    "SELECT EXISTS(
                         SELECT 1 FROM sqlite_master
                         WHERE type='table' AND name=?1
                     )",
                    [table],
                    |row| row.get(0),
                )?;
                if !exists {
                    return Err(AuthoritativeFenceError::MissingSchema(table));
                }
            }

            let mut purged = 0usize;
            for namespace in &namespaces {
                let mut stmt =
                    staged.prepare("SELECT event_row, scope_json FROM accepted_events")?;
                let rows = stmt.query_map([], |row| {
                    Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))
                })?;

                let mut event_rows = Vec::new();
                for row in rows {
                    let (event_row, scope_json) = row?;
                    let value: serde_json::Value = serde_json::from_str(&scope_json)
                        .map_err(|e| AuthoritativeFenceError::Integrity(e.to_string()))?;
                    let scopes = value
                        .as_array()
                        .ok_or(AuthoritativeFenceError::InvalidScope(event_row))?;

                    let mut matches = false;
                    for scope in scopes {
                        let object = scope
                            .as_object()
                            .ok_or(AuthoritativeFenceError::InvalidScope(event_row))?;
                        let scope_id = object
                            .get("scope_id")
                            .ok_or(AuthoritativeFenceError::InvalidScope(event_row))?;
                        let valid_id = match scope_id {
                            serde_json::Value::String(value) => !value.trim().is_empty(),
                            serde_json::Value::Number(value) => {
                                value.as_i64().is_some_and(|id| id > 0)
                            }
                            _ => false,
                        };
                        if !valid_id {
                            return Err(AuthoritativeFenceError::InvalidScope(event_row));
                        }
                        let _ = object
                            .get("scope_kind")
                            .and_then(serde_json::Value::as_str)
                            .filter(|value| !value.trim().is_empty())
                            .ok_or(AuthoritativeFenceError::InvalidScope(event_row))?;
                        let scope_namespace = object
                            .get("namespace_key")
                            .and_then(serde_json::Value::as_str)
                            .ok_or(AuthoritativeFenceError::InvalidScope(event_row))?;
                        if scope_namespace == namespace {
                            matches = true;
                        }
                    }

                    if matches {
                        event_rows.push(event_row);
                    }
                }
                drop(stmt);

                for event_row in event_rows {
                    for table in ["compile_outbox", "event_payloads", "accepted_events"] {
                        let changed = staged.execute(
                            &format!("DELETE FROM {table} WHERE event_row=?1"),
                            [event_row],
                        )?;
                        if table == "accepted_events" {
                            purged += changed;
                        }
                    }
                }
            }

            let integrity: String =
                staged.query_row("PRAGMA integrity_check", [], |row| row.get(0))?;
            if integrity != "ok" {
                return Err(AuthoritativeFenceError::Integrity(integrity));
            }

            staged.close().map_err(|(_, error)| error)?;
            Ok(purged)
        })();

        let purged = match result {
            Ok(count) => count,
            Err(error) => {
                let _ = fs::remove_file(&stage);
                return Err(error);
            }
        };

        let wal = PathBuf::from(format!("{}-wal", live.display()));
        let shm = PathBuf::from(format!("{}-shm", live.display()));
        if wal.exists() {
            fs::remove_file(wal)?;
        }
        if shm.exists() {
            fs::remove_file(shm)?;
        }

        if let Err(error) = fs::rename(&stage, live) {
            let _ = fs::remove_file(&stage);
            return Err(error.into());
        }

        tx.rollback()?;
        Ok(purged)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn temp(name: &str) -> PathBuf {
        std::env::temp_dir().join(format!(
            "authoritative-fence-{name}-{}-{}.db",
            std::process::id(),
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ))
    }

    fn projection(namespace: &str, generation: u64, epoch: u64) -> AuthoritativeFenceProjection {
        AuthoritativeFenceProjection {
            namespace_key: namespace.to_owned(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: generation,
            d_commit_cursor: generation,
            i_permission_epoch: epoch,
            reason_digest: "digest".to_owned(),
        }
    }

    fn restore_gate(requirements: Vec<AuthoritativeFenceProjection>) -> AuthorityRestoreGate {
        AuthorityRestoreGate {
            required_projections: requirements,
        }
    }

    fn stored_generation(store: &AuthoritativeForgetFence, namespace: &str) -> i64 {
        store
            .connect()
            .unwrap()
            .query_row(
                "SELECT d_fence_generation FROM authoritative_forget_projections
                 WHERE namespace_key=?1",
                [namespace],
                |row| row.get(0),
            )
            .unwrap()
    }

    #[test]
    fn authority_watermarks_are_derived_from_d_issued_projections() {
        let path = temp("derived-watermarks");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        let empty = store.authority_watermarks().unwrap();
        assert_eq!(
            empty,
            AuthorityWatermarks {
                max_d_fence_generation: 0,
                max_i_permission_epoch: 0,
            }
        );

        store.apply_projection(&projection("ns-a", 5, 7)).unwrap();
        store.apply_projection(&projection("ns-b", 9, 3)).unwrap();

        assert_eq!(
            store.authority_watermarks().unwrap(),
            AuthorityWatermarks {
                max_d_fence_generation: 9,
                max_i_permission_epoch: 7,
            }
        );

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn legacy_projection_is_excluded_until_explicit_d_reissuance() {
        let path = temp("legacy-watermarks");

        // Simulate a database created before issuer binding was introduced.
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch(
            "CREATE TABLE authoritative_forget_projections (
                 namespace_key TEXT PRIMARY KEY,
                 d_fence_generation INTEGER NOT NULL CHECK(d_fence_generation > 0),
                 d_commit_cursor INTEGER NOT NULL CHECK(d_commit_cursor > 0),
                 i_permission_epoch INTEGER NOT NULL CHECK(i_permission_epoch > 0),
                 reason_digest TEXT NOT NULL,
                 recorded_at TEXT NOT NULL
             );
             INSERT INTO authoritative_forget_projections
                 (namespace_key, d_fence_generation, d_commit_cursor,
                  i_permission_epoch, reason_digest, recorded_at)
             VALUES ('ns-legacy', 100, 100, 200, 'legacy', 'old');",
        )
        .unwrap();
        drop(conn);

        let store = AuthoritativeForgetFence::open(&path).unwrap();

        // Migration labels the old row UNKNOWN; it is not authority evidence.
        assert!(store.is_namespace_fenced("ns-legacy").unwrap());
        assert_eq!(
            store.authority_watermarks().unwrap(),
            AuthorityWatermarks {
                max_d_fence_generation: 0,
                max_i_permission_epoch: 0,
            }
        );

        // D can explicitly reissue with values below the untrusted legacy values.
        store.apply_projection(&projection("ns-legacy", 1, 2)).unwrap();

        assert_eq!(
            store.authority_watermarks().unwrap(),
            AuthorityWatermarks {
                max_d_fence_generation: 1,
                max_i_permission_epoch: 2,
            }
        );

        let issuer: String = store
            .connect()
            .unwrap()
            .query_row(
                "SELECT issuer FROM authoritative_forget_projections
                 WHERE namespace_key='ns-legacy'",
                [],
                |row| row.get(0),
            )
            .unwrap();
        assert_eq!(issuer, D_AUTHORITY_ISSUER);

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn derived_watermarks_cannot_decrease_through_projection_deletion() {
        let path = temp("watermark-no-delete");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        store.apply_projection(&projection("ns-a", 5, 7)).unwrap();
        store.apply_projection(&projection("ns-b", 9, 3)).unwrap();

        let before = store.authority_watermarks().unwrap();

        let conn = store.connect().unwrap();
        assert!(
            conn.execute(
                "DELETE FROM authoritative_forget_projections
                 WHERE namespace_key='ns-b'",
                [],
            )
            .is_err()
        );
        drop(conn);

        assert_eq!(store.authority_watermarks().unwrap(), before);

        // Normal forward updates remain permitted.
        store.apply_projection(&projection("ns-a", 6, 8)).unwrap();

        assert_eq!(
            store.authority_watermarks().unwrap(),
            AuthorityWatermarks {
                max_d_fence_generation: 9,
                max_i_permission_epoch: 8,
            }
        );

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn projection_is_idempotent_and_rejects_conflict_and_regression() {
        let path = temp("projection");
        let store = AuthoritativeForgetFence::open(&path).unwrap();
        let p = projection("ns-a", 2, 3);

        assert!(store.apply_projection(&p).is_ok());
        assert!(store.apply_projection(&p).is_ok());

        let mut conflict = p.clone();
        conflict.reason_digest = "other".to_owned();
        assert!(matches!(
            store.apply_projection(&conflict),
            Err(AuthoritativeFenceError::AuthorityConflict(_))
        ));

        assert!(matches!(
            store.apply_projection(&projection("ns-a", 1, 2)),
            Err(AuthoritativeFenceError::AuthorityRegression(_))
        ));

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn restore_gate_rejects_stale_projection_fail_closed() {
        let path = temp("stale");
        let backup = temp("stale-backup");
        let live = temp("stale-live");
        let store = AuthoritativeForgetFence::open(&path).unwrap();
        fs::write(&backup, b"backup").unwrap();
        fs::write(&live, b"live").unwrap();

        let result = store.restore_backup_with_gate(
            &backup,
            &live,
            &restore_gate(vec![projection("ns-a", 1, 1)]),
        );

        assert!(matches!(
            result,
            Err(AuthoritativeFenceError::StaleProjection(_))
        ));
        assert_eq!(fs::read(&live).unwrap(), b"live");

        drop(store);
        let _ = fs::remove_file(path);
        let _ = fs::remove_file(backup);
        let _ = fs::remove_file(live);
    }

    #[test]
    fn restore_gate_purges_fenced_scope_and_preserves_unfenced() {
        let fence_path = temp("restore-fence");
        let backup = temp("restore-backup");
        let live = temp("restore-live");
        let store = AuthoritativeForgetFence::open(&fence_path).unwrap();
        store
            .apply_projection(&projection("ns-secret", 1, 1))
            .unwrap();

        let conn = Connection::open(&backup).unwrap();
        conn.execute_batch(
            "CREATE TABLE accepted_events(event_row INTEGER PRIMARY KEY, scope_json TEXT NOT NULL);
             CREATE TABLE event_payloads(event_row INTEGER PRIMARY KEY, payload TEXT);
             CREATE TABLE compile_outbox(event_row INTEGER PRIMARY KEY, payload TEXT);",
        )
        .unwrap();

        for (id, namespace) in [(1, "ns-secret"), (2, "ns-public")] {
            let scope = serde_json::json!([{
                "scope_id": id,
                "scope_kind": "namespace",
                "namespace_key": namespace
            }]);
            conn.execute(
                "INSERT INTO accepted_events(event_row, scope_json) VALUES (?1, ?2)",
                params![id, scope.to_string()],
            )
            .unwrap();
            conn.execute("INSERT INTO event_payloads(event_row) VALUES (?1)", [id])
                .unwrap();
            conn.execute("INSERT INTO compile_outbox(event_row) VALUES (?1)", [id])
                .unwrap();
        }
        drop(conn);

        let count = store
            .restore_backup_with_gate(
                &backup,
                &live,
                &restore_gate(vec![projection("ns-secret", 1, 1)]),
            )
            .unwrap();
        assert_eq!(count, 1);

        let restored = Connection::open(&live).unwrap();
        let rows: i64 = restored
            .query_row("SELECT COUNT(*) FROM accepted_events", [], |row| row.get(0))
            .unwrap();
        assert_eq!(rows, 1);
        let namespace: String = restored
            .query_row(
                "SELECT json_extract(scope_json, '$[0].namespace_key') FROM accepted_events",
                [],
                |row| row.get(0),
            )
            .unwrap();
        assert_eq!(namespace, "ns-public");

        drop(restored);
        drop(store);
        let _ = fs::remove_file(fence_path);
        let _ = fs::remove_file(backup);
        let _ = fs::remove_file(live);
    }

    #[test]
    fn invalid_zero_or_empty_projection_fails_closed() {
        let path = temp("invalid");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        assert!(matches!(
            store.apply_projection(&projection("", 1, 1)),
            Err(AuthoritativeFenceError::InvalidProjection(_))
        ));
        assert!(matches!(
            store.apply_projection(&projection("ns", 0, 1)),
            Err(AuthoritativeFenceError::InvalidProjection(_))
        ));

        let mut invalid = projection("ns", 1, 1);
        invalid.reason_digest.clear();
        assert!(matches!(
            store.apply_projection(&invalid),
            Err(AuthoritativeFenceError::InvalidProjection(_))
        ));

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn storage_minted_generation_is_rejected() {
        let path = temp("local-mint");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        let mut locally_minted = projection("ns-a", 1, 1);
        locally_minted.issuer = "storage".to_owned();

        assert!(matches!(
            store.apply_projection(&locally_minted),
            Err(AuthoritativeFenceError::NonAuthoritativeIssuer(_))
        ));

        assert!(!store.is_namespace_fenced("ns-a").unwrap());

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn non_d_issuer_is_rejected_with_explicit_error() {
        let path = temp("non-d-issuer");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        let mut invalid = projection("ns-a", 1, 1);
        invalid.issuer = "I".to_owned();

        assert!(matches!(
            store.apply_projection(&invalid),
            Err(AuthoritativeFenceError::NonAuthoritativeIssuer(
                "projection was not issued by D"
            ))
        ));

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn generation_regression_is_rejected_and_forward_update_succeeds() {
        let path = temp("generation-monotonic");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        assert!(store.apply_projection(&projection("ns-a", 5, 5)).is_ok());

        assert!(matches!(
            store.apply_projection(&projection("ns-a", 4, 5)),
            Err(AuthoritativeFenceError::AuthorityRegression(_))
        ));

        assert!(store.apply_projection(&projection("ns-a", 6, 6)).is_ok());

        assert_eq!(stored_generation(&store, "ns-a"), 6);

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn same_namespace_strict_generation_update_succeeds() {
        let path = temp("namespace-update");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        assert!(store.apply_projection(&projection("ns-a", 1, 1)).is_ok());
        assert!(store.apply_projection(&projection("ns-a", 2, 2)).is_ok());

        assert_eq!(stored_generation(&store, "ns-a"), 2);

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn namespaces_have_independent_authority_sequences() {
        let path = temp("namespace-independent");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        assert!(store.apply_projection(&projection("ns-a", 9, 9)).is_ok());
        assert!(store.apply_projection(&projection("ns-b", 1, 1)).is_ok());

        assert_eq!(stored_generation(&store, "ns-a"), 9);
        assert_eq!(stored_generation(&store, "ns-b"), 1);

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn restore_gate_checks_every_namespace_before_replacing_live_file() {
        let path = temp("restore-per-namespace");
        let backup = temp("restore-per-namespace-backup");
        let live = temp("restore-per-namespace-live");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        assert!(store.apply_projection(&projection("ns-a", 9, 9)).is_ok());
        assert!(store.apply_projection(&projection("ns-b", 1, 1)).is_ok());

        fs::write(&backup, b"backup").unwrap();
        fs::write(&live, b"live").unwrap();

        let result = store.restore_backup_with_gate(
            &backup,
            &live,
            &restore_gate(vec![projection("ns-a", 9, 9), projection("ns-b", 2, 2)]),
        );

        assert!(matches!(
            result,
            Err(AuthoritativeFenceError::StaleProjection(_))
        ));

        assert_eq!(fs::read(&live).unwrap(), b"live");

        drop(store);
        let _ = fs::remove_file(path);
        let _ = fs::remove_file(backup);
        let _ = fs::remove_file(live);
    }

    #[test]
    fn same_generation_cursor_regression_is_rejected() {
        let path = temp("cursor-regression");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        let mut initial = projection("ns-a", 5, 5);
        initial.d_commit_cursor = 10;

        assert!(store.apply_projection(&initial).is_ok());

        let mut regressed = projection("ns-a", 5, 5);
        regressed.d_commit_cursor = 9;

        assert!(matches!(
            store.apply_projection(&regressed),
            Err(AuthoritativeFenceError::AuthorityRegression(_))
        ));

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn recorded_at_is_not_an_authority_ordering_input() {
        let path = temp("recorded-at");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        assert!(store.apply_projection(&projection("ns-a", 1, 1)).is_ok());

        let conn = store.connect().unwrap();

        conn.execute(
            "UPDATE authoritative_forget_projections
             SET recorded_at='1900-01-01T00:00:00.000Z'
             WHERE namespace_key='ns-a'",
            [],
        )
        .unwrap();

        drop(conn);

        assert!(store.apply_projection(&projection("ns-a", 2, 2)).is_ok());

        drop(store);
        let _ = fs::remove_file(path);
    }
}
