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
            Self::StaleProjection(s) => write!(f, "stale projection: {s}"),
            Self::InvalidScope(id) => write!(f, "invalid scope id: {id}"),
            Self::MissingSchema(s) => write!(f, "missing or invalid schema: {s}"),
            Self::Integrity(s) => write!(f, "integrity check failed: {s}"),
        }
    }
}

impl std::error::Error for AuthoritativeFenceError {}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthoritativeFenceProjection {
    pub namespace_key: String,
    pub d_fence_generation: u64,
    pub d_commit_cursor: u64,
    pub i_permission_epoch: u64,
    pub reason_digest: String,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum CanonicalFenceTargetKind {
    Memory,
    Version,
}

impl CanonicalFenceTargetKind {
    fn as_str(self) -> &'static str {
        match self {
            Self::Memory => "Memory",
            Self::Version => "Version",
        }
    }
}

/// Canonical identity is (target_kind, target_id).
/// namespace_key is an associated scope, not target identity.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthoritativeTargetFenceProjection {
    pub target_kind: CanonicalFenceTargetKind,
    pub target_id: String,
    pub namespace_key: String,
    pub d_fence_generation: u64,
    pub d_commit_cursor: u64,
    pub i_permission_epoch: u64,
    pub reason_digest: String,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct AuthorityWatermarks {
    pub max_d_fence_generation: u64,
    pub max_i_permission_epoch: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct AuthorityRestoreGate {
    pub required_d_fence_generation: u64,
    pub required_i_permission_epoch: u64,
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
                 d_fence_generation INTEGER NOT NULL CHECK(d_fence_generation > 0),
                 d_commit_cursor INTEGER NOT NULL CHECK(d_commit_cursor > 0),
                 i_permission_epoch INTEGER NOT NULL CHECK(i_permission_epoch > 0),
                 reason_digest TEXT NOT NULL,
                 recorded_at TEXT NOT NULL
             );
             CREATE TABLE IF NOT EXISTS authoritative_target_fences (
                target_kind TEXT NOT NULL CHECK(target_kind IN ('Memory', 'Version')),
                target_id TEXT NOT NULL,
                namespace_key TEXT NOT NULL,
                d_fence_generation INTEGER NOT NULL CHECK(d_fence_generation > 0),
                d_commit_cursor INTEGER NOT NULL CHECK(d_commit_cursor > 0),
                i_permission_epoch INTEGER NOT NULL CHECK(i_permission_epoch > 0),
                reason_digest TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                PRIMARY KEY (target_kind, target_id)
            );
            CREATE INDEX IF NOT EXISTS idx_authoritative_target_fences_namespace
            ON authoritative_target_fences(namespace_key);
            CREATE TABLE IF NOT EXISTS authority_watermarks (
                 singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                 max_d_fence_generation INTEGER NOT NULL CHECK(max_d_fence_generation >= 0),
                 max_i_permission_epoch INTEGER NOT NULL CHECK(max_i_permission_epoch >= 0)
             );
             INSERT OR IGNORE INTO authority_watermarks
                 (singleton, max_d_fence_generation, max_i_permission_epoch)
                 VALUES (1, 0, 0);",
        )?;
        Ok(Self { path })
    }

    fn connect(&self) -> Result<Connection, AuthoritativeFenceError> {
        let conn = Connection::open(&self.path)?;
        conn.execute_batch("PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON;")?;
        Ok(conn)
    }

    fn read_watermarks(conn: &Connection) -> Result<AuthorityWatermarks, AuthoritativeFenceError> {
        conn.query_row(
            "SELECT max_d_fence_generation, max_i_permission_epoch
             FROM authority_watermarks WHERE singleton=1",
            [],
            |row| {
                Ok(AuthorityWatermarks {
                    max_d_fence_generation: row.get::<_, i64>(0)? as u64,
                    max_i_permission_epoch: row.get::<_, i64>(1)? as u64,
                })
            },
        )
        .optional()?
        .ok_or(AuthoritativeFenceError::MissingSchema(
            "authority_watermarks singleton",
        ))
    }

    pub fn authority_watermarks(&self) -> Result<AuthorityWatermarks, AuthoritativeFenceError> {
        Self::read_watermarks(&self.connect()?)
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
    ) -> Result<AuthorityWatermarks, AuthoritativeFenceError> {
        if projection.namespace_key.trim().is_empty() {
            return Err(AuthoritativeFenceError::InvalidProjection(
                "empty namespace_key",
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
                "SELECT d_fence_generation, d_commit_cursor,
                        i_permission_epoch, reason_digest
                 FROM authoritative_forget_projections
                 WHERE namespace_key=?1",
                [&projection.namespace_key],
                |row| {
                    Ok((
                        row.get::<_, i64>(0)?,
                        row.get::<_, i64>(1)?,
                        row.get::<_, i64>(2)?,
                        row.get::<_, String>(3)?,
                    ))
                },
            )
            .optional()?;

        if let Some((d_gen, cursor, i_epoch, digest)) = existing {
            if d_gen as u64 == projection.d_fence_generation
                && cursor as u64 == projection.d_commit_cursor
                && i_epoch as u64 == projection.i_permission_epoch
                && digest == projection.reason_digest
            {
                let watermarks = Self::read_watermarks(&tx)?;
                tx.commit()?;
                return Ok(watermarks);
            }
            return Err(AuthoritativeFenceError::AuthorityConflict(
                "namespace already has a different projection",
            ));
        }

        let current = Self::read_watermarks(&tx)?;
        if projection.d_fence_generation < current.max_d_fence_generation
            || projection.i_permission_epoch < current.max_i_permission_epoch
        {
            return Err(AuthoritativeFenceError::AuthorityRegression(
                "projection is below an authority watermark",
            ));
        }

        tx.execute(
            "INSERT INTO authoritative_forget_projections
             (namespace_key, d_fence_generation, d_commit_cursor,
              i_permission_epoch, reason_digest, recorded_at)
             VALUES (?1, ?2, ?3, ?4, ?5,
                     strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            params![
                projection.namespace_key,
                projection.d_fence_generation as i64,
                projection.d_commit_cursor as i64,
                projection.i_permission_epoch as i64,
                projection.reason_digest
            ],
        )?;

        let updated = AuthorityWatermarks {
            max_d_fence_generation: current
                .max_d_fence_generation
                .max(projection.d_fence_generation),
            max_i_permission_epoch: current
                .max_i_permission_epoch
                .max(projection.i_permission_epoch),
        };

        tx.execute(
            "UPDATE authority_watermarks
             SET max_d_fence_generation=?1, max_i_permission_epoch=?2
             WHERE singleton=1",
            params![
                updated.max_d_fence_generation as i64,
                updated.max_i_permission_epoch as i64
            ],
        )?;

        tx.commit()?;
        Ok(updated)
    }

    pub fn is_target_fenced(
        &self,
        target_kind: CanonicalFenceTargetKind,
        target_id: &str,
    ) -> Result<bool, AuthoritativeFenceError> {
        if target_id.trim().is_empty() {
            return Err(AuthoritativeFenceError::InvalidProjection(
                "empty target_id",
            ));
        }

        let conn = self.connect()?;
        Ok(conn.query_row(
            "SELECT EXISTS(
                 SELECT 1 FROM authoritative_target_fences
                 WHERE target_kind=?1 AND target_id=?2
             )",
            params![target_kind.as_str(), target_id],
            |row| row.get(0),
        )?)
    }

    pub fn apply_target_projection(
        &self,
        projection: &AuthoritativeTargetFenceProjection,
    ) -> Result<AuthorityWatermarks, AuthoritativeFenceError> {
        if projection.target_id.trim().is_empty() {
            return Err(AuthoritativeFenceError::InvalidProjection(
                "empty target_id",
            ));
        }
        if projection.namespace_key.trim().is_empty() {
            return Err(AuthoritativeFenceError::InvalidProjection(
                "empty namespace_key",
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
                "SELECT namespace_key, d_fence_generation, d_commit_cursor,
                        i_permission_epoch, reason_digest
                 FROM authoritative_target_fences
                 WHERE target_kind=?1 AND target_id=?2",
                params![projection.target_kind.as_str(), projection.target_id],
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

        if let Some((namespace, generation, cursor, epoch, digest)) = existing {
            if namespace == projection.namespace_key
                && generation as u64 == projection.d_fence_generation
                && cursor as u64 == projection.d_commit_cursor
                && epoch as u64 == projection.i_permission_epoch
                && digest == projection.reason_digest
            {
                let watermarks = Self::read_watermarks(&tx)?;
                tx.commit()?;
                return Ok(watermarks);
            }

            return Err(AuthoritativeFenceError::AuthorityConflict(
                "canonical target already has a different projection",
            ));
        }

        let current = Self::read_watermarks(&tx)?;
        if projection.d_fence_generation < current.max_d_fence_generation
            || projection.i_permission_epoch < current.max_i_permission_epoch
        {
            return Err(AuthoritativeFenceError::AuthorityRegression(
                "target projection is below an authority watermark",
            ));
        }

        tx.execute(
            "INSERT INTO authoritative_target_fences
             (target_kind, target_id, namespace_key,
              d_fence_generation, d_commit_cursor,
              i_permission_epoch, reason_digest, recorded_at)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7,
                     strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            params![
                projection.target_kind.as_str(),
                projection.target_id,
                projection.namespace_key,
                projection.d_fence_generation as i64,
                projection.d_commit_cursor as i64,
                projection.i_permission_epoch as i64,
                projection.reason_digest
            ],
        )?;

        let updated = AuthorityWatermarks {
            max_d_fence_generation: current
                .max_d_fence_generation
                .max(projection.d_fence_generation),
            max_i_permission_epoch: current
                .max_i_permission_epoch
                .max(projection.i_permission_epoch),
        };

        tx.execute(
            "UPDATE authority_watermarks
             SET max_d_fence_generation=?1, max_i_permission_epoch=?2
             WHERE singleton=1",
            params![
                updated.max_d_fence_generation as i64,
                updated.max_i_permission_epoch as i64
            ],
        )?;

        tx.commit()?;
        Ok(updated)
    }

    pub fn restore_backup_with_gate(
        &self,
        backup: impl AsRef<Path>,
        live: impl AsRef<Path>,
        gate: &AuthorityRestoreGate,
    ) -> Result<usize, AuthoritativeFenceError> {
        let mut fence_conn = self.connect()?;
        let tx = fence_conn.transaction_with_behavior(TransactionBehavior::Immediate)?;
        let watermarks = Self::read_watermarks(&tx)?;

        if watermarks.max_d_fence_generation < gate.required_d_fence_generation
            || watermarks.max_i_permission_epoch < gate.required_i_permission_epoch
        {
            return Err(AuthoritativeFenceError::StaleProjection(
                "authority watermarks do not satisfy restore gate",
            ));
        }

        let mut stmt = tx.prepare("SELECT namespace_key FROM authoritative_forget_projections")?;
        let namespaces: Vec<String> = stmt
            .query_map([], |row| row.get(0))?
            .collect::<Result<_, _>>()?;
        drop(stmt);

        let mut stmt = tx.prepare(
            "SELECT target_kind, target_id, namespace_key
             FROM authoritative_target_fences",
        )?;
        let target_fences: Vec<(String, String, String)> = stmt
            .query_map([], |row| {
                Ok((
                    row.get::<_, String>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, String>(2)?,
                ))
            })?
            .collect::<Result<_, _>>()?;
        drop(stmt);

        let memory_target_fences: Vec<(String, String)> = target_fences
            .into_iter()
            .filter_map(|(target_kind, target_id, namespace_key)| {
                if target_kind == "Memory" {
                    Some((target_id, namespace_key))
                } else {
                    None
                }
            })
            .collect();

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
            let select_sql = if memory_target_fences.is_empty() {
                "SELECT event_row, scope_json, '' FROM accepted_events"
            } else {
                "SELECT event_row, scope_json, envelope_json FROM accepted_events"
            };
            let mut stmt = staged.prepare(select_sql)?;
            let rows = stmt.query_map([], |row| {
                Ok((
                    row.get::<_, i64>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, String>(2)?,
                ))
            })?;

            let mut event_rows = Vec::new();

            for row in rows {
                let (event_row, scope_json, envelope_json) = row?;

                let value: serde_json::Value = serde_json::from_str(&scope_json)
                    .map_err(|e| AuthoritativeFenceError::Integrity(e.to_string()))?;
                let scopes = value
                    .as_array()
                    .ok_or(AuthoritativeFenceError::InvalidScope(event_row))?;

                let mut scope_namespaces = Vec::new();

                for scope in scopes {
                    let object = scope
                        .as_object()
                        .ok_or(AuthoritativeFenceError::InvalidScope(event_row))?;
                    let scope_id = object
                        .get("scope_id")
                        .ok_or(AuthoritativeFenceError::InvalidScope(event_row))?;
                    let valid_id = match scope_id {
                        serde_json::Value::String(value) => !value.trim().is_empty(),
                        serde_json::Value::Number(value) => value.as_i64().is_some_and(|id| id > 0),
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

                    scope_namespaces.push(scope_namespace);
                }

                let namespace_match = scope_namespaces.iter().any(|scope_namespace| {
                    namespaces
                        .iter()
                        .any(|namespace| *scope_namespace == namespace.as_str())
                });

                let target_match = if memory_target_fences.is_empty() {
                    false
                } else {
                    let envelope: serde_json::Value = serde_json::from_str(&envelope_json)
                        .map_err(|e| AuthoritativeFenceError::Integrity(e.to_string()))?;

                    memory_target_fences
                        .iter()
                        .any(|(target_id, target_namespace)| {
                            let in_namespace = scope_namespaces.iter().any(|scope_namespace| {
                                *scope_namespace == target_namespace.as_str()
                            });

                            if !in_namespace {
                                return false;
                            }

                            let source_id_matches = envelope
                                .get("source_id")
                                .and_then(serde_json::Value::as_str)
                                == Some(target_id.as_str());

                            let payload_ref_matches = envelope
                                .get("payload_ref")
                                .and_then(serde_json::Value::as_str)
                                == Some(format!("payload-{target_id}").as_str());

                            source_id_matches || payload_ref_matches
                        })
                };

                if namespace_match || target_match {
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
            d_fence_generation: generation,
            d_commit_cursor: generation,
            i_permission_epoch: epoch,
            reason_digest: "digest".to_owned(),
        }
    }

    #[test]
    fn projection_is_idempotent_and_rejects_conflict_and_regression() {
        let path = temp("projection");
        let store = AuthoritativeForgetFence::open(&path).unwrap();
        let p = projection("ns-a", 2, 3);

        assert_eq!(
            store.apply_projection(&p).unwrap(),
            AuthorityWatermarks {
                max_d_fence_generation: 2,
                max_i_permission_epoch: 3
            }
        );
        assert_eq!(
            store.apply_projection(&p).unwrap().max_d_fence_generation,
            2
        );

        let mut conflict = p.clone();
        conflict.reason_digest = "other".to_owned();
        assert!(matches!(
            store.apply_projection(&conflict),
            Err(AuthoritativeFenceError::AuthorityConflict(_))
        ));

        assert!(matches!(
            store.apply_projection(&projection("ns-b", 1, 4)),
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
            &AuthorityRestoreGate {
                required_d_fence_generation: 1,
                required_i_permission_epoch: 1,
            },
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
                &AuthorityRestoreGate {
                    required_d_fence_generation: 1,
                    required_i_permission_epoch: 1,
                },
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

    fn target_projection(
        target_kind: CanonicalFenceTargetKind,
        target_id: &str,
        namespace: &str,
        generation: u64,
        epoch: u64,
        digest: &str,
    ) -> AuthoritativeTargetFenceProjection {
        AuthoritativeTargetFenceProjection {
            target_kind,
            target_id: target_id.to_owned(),
            namespace_key: namespace.to_owned(),
            d_fence_generation: generation,
            d_commit_cursor: generation,
            i_permission_epoch: epoch,
            reason_digest: digest.to_owned(),
        }
    }

    #[test]
    fn df_02_idempotent_target_projection() {
        let path = temp("df-02-target-idempotent");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        let p = target_projection(
            CanonicalFenceTargetKind::Memory,
            "memory-001",
            "ns-a",
            2,
            3,
            "digest-a",
        );

        let expected = AuthorityWatermarks {
            max_d_fence_generation: 2,
            max_i_permission_epoch: 3,
        };

        assert_eq!(store.apply_target_projection(&p).unwrap(), expected);
        assert_eq!(store.apply_target_projection(&p).unwrap(), expected);

        assert!(store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, "memory-001")
            .unwrap());

        let mut conflict = p.clone();
        conflict.reason_digest = "digest-b".to_owned();

        assert!(matches!(
            store.apply_target_projection(&conflict),
            Err(AuthoritativeFenceError::AuthorityConflict(_))
        ));

        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn df_05_same_namespace_different_targets_not_conflated() {
        let path = temp("df-05-distinct-targets");
        let store = AuthoritativeForgetFence::open(&path).unwrap();

        let memory_001 = target_projection(
            CanonicalFenceTargetKind::Memory,
            "memory-001",
            "ns-shared",
            5,
            7,
            "digest-memory-001",
        );
        let memory_002 = target_projection(
            CanonicalFenceTargetKind::Memory,
            "memory-002",
            "ns-shared",
            5,
            7,
            "digest-memory-002",
        );
        let version = target_projection(
            CanonicalFenceTargetKind::Version,
            "version-001",
            "ns-shared",
            5,
            7,
            "digest-version",
        );

        store.apply_target_projection(&memory_001).unwrap();
        store.apply_target_projection(&memory_002).unwrap();
        store.apply_target_projection(&version).unwrap();

        assert!(store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, "memory-001")
            .unwrap());
        assert!(store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, "memory-002")
            .unwrap());
        assert!(store
            .is_target_fenced(CanonicalFenceTargetKind::Version, "version-001")
            .unwrap());

        assert!(!store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, "memory-003")
            .unwrap());
        assert!(!store
            .is_target_fenced(CanonicalFenceTargetKind::Version, "version-002")
            .unwrap());

        let conflicting_memory_001 = target_projection(
            CanonicalFenceTargetKind::Memory,
            "memory-001",
            "ns-shared",
            5,
            7,
            "conflicting-digest",
        );
        assert!(matches!(
            store.apply_target_projection(&conflicting_memory_001),
            Err(AuthoritativeFenceError::AuthorityConflict(_))
        ));

        assert!(store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, "memory-001")
            .unwrap());
        assert!(store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, "memory-002")
            .unwrap());

        let conn = store.connect().unwrap();

        let count: i64 = conn
            .query_row(
                "SELECT COUNT(*) FROM authoritative_target_fences
                 WHERE namespace_key='ns-shared'",
                [],
                |row| row.get(0),
            )
            .unwrap();
        assert_eq!(count, 3);

        let memory_rows: i64 = conn
            .query_row(
                "SELECT COUNT(*) FROM authoritative_target_fences
                 WHERE target_kind='Memory'
                   AND namespace_key='ns-shared'
                   AND target_id IN ('memory-001', 'memory-002')",
                [],
                |row| row.get(0),
            )
            .unwrap();
        assert_eq!(memory_rows, 2);

        let digest_001: String = conn
            .query_row(
                "SELECT reason_digest FROM authoritative_target_fences
                 WHERE target_kind='Memory' AND target_id='memory-001'",
                [],
                |row| row.get(0),
            )
            .unwrap();
        let digest_002: String = conn
            .query_row(
                "SELECT reason_digest FROM authoritative_target_fences
                 WHERE target_kind='Memory' AND target_id='memory-002'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert_eq!(digest_001, "digest-memory-001");
        assert_eq!(digest_002, "digest-memory-002");

        drop(conn);
        drop(store);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn df_06_restore_enforces_target_fence_without_conflating_sibling_target() {
        let fence_path = temp("df-06-fence");
        let backup = temp("df-06-backup");
        let live = temp("df-06-live");

        let store = AuthoritativeForgetFence::open(&fence_path).unwrap();

        store
            .apply_target_projection(&target_projection(
                CanonicalFenceTargetKind::Memory,
                "memory-001",
                "ns-shared",
                1,
                1,
                "digest-memory-001",
            ))
            .unwrap();

        let conn = Connection::open(&backup).unwrap();

        conn.execute_batch(
            "CREATE TABLE accepted_events (
                event_row INTEGER PRIMARY KEY,
                scope_json TEXT NOT NULL,
                envelope_json TEXT NOT NULL
             );
             CREATE TABLE event_payloads (
                event_row INTEGER PRIMARY KEY,
                payload BLOB
             );
             CREATE TABLE compile_outbox (
                event_row INTEGER PRIMARY KEY,
                payload TEXT
             );",
        )
        .unwrap();

        for (event_row, target_id) in [(1_i64, "memory-001"), (2_i64, "memory-002")] {
            let scope = serde_json::json!([{
                "scope_id": event_row,
                "scope_kind": "namespace",
                "namespace_key": "ns-shared"
            }]);

            let envelope = serde_json::json!({
                "source_id": target_id,
                "payload_ref": format!("payload-{target_id}")
            });

            conn.execute(
                "INSERT INTO accepted_events
                 (event_row, scope_json, envelope_json)
                 VALUES (?1, ?2, ?3)",
                params![event_row, scope.to_string(), envelope.to_string()],
            )
            .unwrap();

            conn.execute(
                "INSERT INTO event_payloads(event_row, payload)
                 VALUES (?1, ?2)",
                params![event_row, format!("payload-{target_id}")],
            )
            .unwrap();

            conn.execute(
                "INSERT INTO compile_outbox(event_row, payload)
                 VALUES (?1, ?2)",
                params![event_row, target_id],
            )
            .unwrap();
        }

        drop(conn);

        let purged = store
            .restore_backup_with_gate(
                &backup,
                &live,
                &AuthorityRestoreGate {
                    required_d_fence_generation: 1,
                    required_i_permission_epoch: 1,
                },
            )
            .unwrap();

        assert_eq!(purged, 1);

        let restored = Connection::open(&live).unwrap();

        let count: i64 = restored
            .query_row("SELECT COUNT(*) FROM accepted_events", [], |row| row.get(0))
            .unwrap();

        assert_eq!(count, 1);

        let fenced_count: i64 = restored
            .query_row(
                "SELECT COUNT(*)
                 FROM accepted_events
                 WHERE json_extract(envelope_json, '$.source_id') = 'memory-001'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert_eq!(fenced_count, 0);

        let sibling_count: i64 = restored
            .query_row(
                "SELECT COUNT(*)
                 FROM accepted_events
                 WHERE json_extract(envelope_json, '$.source_id') = 'memory-002'",
                [],
                |row| row.get(0),
            )
            .unwrap();

        assert_eq!(sibling_count, 1);

        let payload_count: i64 = restored
            .query_row("SELECT COUNT(*) FROM event_payloads", [], |row| row.get(0))
            .unwrap();

        let outbox_count: i64 = restored
            .query_row("SELECT COUNT(*) FROM compile_outbox", [], |row| row.get(0))
            .unwrap();

        assert_eq!(payload_count, 1);
        assert_eq!(outbox_count, 1);

        drop(restored);

        assert!(store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, "memory-001")
            .unwrap());

        assert!(!store
            .is_target_fenced(CanonicalFenceTargetKind::Memory, "memory-002")
            .unwrap());

        assert_eq!(
            store.authority_watermarks().unwrap(),
            AuthorityWatermarks {
                max_d_fence_generation: 1,
                max_i_permission_epoch: 1,
            }
        );

        drop(store);

        let _ = fs::remove_file(fence_path);
        let _ = fs::remove_file(backup);
        let _ = fs::remove_file(live);
    }
}
