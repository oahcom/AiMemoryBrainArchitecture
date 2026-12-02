use std::fs;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

use memory_event_store::DAuthorityError;
use memory_event_store::DAuthorityPort;
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeFenceProjection, AuthoritativeForgetFence, D_AUTHORITY_ISSUER,
};
use memory_event_store_sqlite::SqliteDAuthorityAdapter;
use rusqlite::Connection;

struct TempDb {
    path: PathBuf,
}

impl TempDb {
    fn new() -> Self {
        let timestamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("system clock must be after UNIX epoch")
            .as_nanos();

        let path = std::env::temp_dir().join(format!(
            "d-authority-read-only-{}-{timestamp}.sqlite",
            std::process::id(),
        ));

        Self { path }
    }

    fn path(&self) -> &std::path::Path {
        &self.path
    }
}

impl Drop for TempDb {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.path);

        let wal = PathBuf::from(format!("{}-wal", self.path.display()));
        let shm = PathBuf::from(format!("{}-shm", self.path.display()));

        let _ = fs::remove_file(wal);
        let _ = fs::remove_file(shm);
    }
}

fn insert_projection(path: &std::path::Path, namespace_key: &str, issuer: &str) {
    {
        let fence = AuthoritativeForgetFence::open(path).expect("create authority schema");

        let projection = AuthoritativeFenceProjection {
            namespace_key: namespace_key.to_owned(),
            issuer: D_AUTHORITY_ISSUER.to_owned(),
            d_fence_generation: 7,
            d_commit_cursor: 103,
            i_permission_epoch: 12,
            reason_digest: "fixture-reason-digest".to_owned(),
        };

        fence
            .apply_projection(&projection)
            .expect("insert D authority projection");
    }

    if issuer != D_AUTHORITY_ISSUER {
        let conn = Connection::open(path).expect("open fixture database");

        conn.execute(
            "UPDATE authoritative_forget_projections
             SET issuer=?1
             WHERE namespace_key=?2",
            rusqlite::params![issuer, namespace_key],
        )
        .expect("replace fixture issuer");
    }
}

#[test]
fn missing_namespace_returns_not_found_instead_of_zero_authority() {
    let db = TempDb::new();

    {
        let _fence = AuthoritativeForgetFence::open(db.path()).expect("create authority schema");
    }

    let adapter = SqliteDAuthorityAdapter::open(db.path()).expect("open read-only adapter");

    let result = adapter.namespace_projection("namespace-not-issued");

    assert!(matches!(
        result,
        Err(DAuthorityError::NotFound { scope })
            if scope == "namespace-not-issued"
    ));
}

#[test]
fn namespace_projection_returns_exact_persisted_d_values() {
    let db = TempDb::new();

    insert_projection(db.path(), "namespace-001", D_AUTHORITY_ISSUER);

    let adapter = SqliteDAuthorityAdapter::open(db.path()).expect("open read-only adapter");

    let projection = adapter
        .namespace_projection("namespace-001")
        .expect("read existing D authority projection");

    assert_eq!(projection.namespace_key, "namespace-001");

    assert_eq!(projection.state.fence_generation.get(), 7);

    assert_eq!(projection.state.commit_cursor.get(), 103);

    assert_eq!(projection.state.permission_epoch.get(), 12);

    assert_eq!(projection.reason_digest, "fixture-reason-digest");
}

#[test]
fn non_d_issuer_is_rejected() {
    let db = TempDb::new();

    insert_projection(db.path(), "namespace-non-d", "LOCAL");

    let adapter = SqliteDAuthorityAdapter::open(db.path()).expect("open read-only adapter");

    let result = adapter.namespace_projection("namespace-non-d");

    assert!(matches!(
        result,
        Err(DAuthorityError::NonAuthoritativeIssuer { actual })
            if actual == "LOCAL"
    ));
}

#[test]
fn read_only_handle_rejects_projection_writes() {
    let db = TempDb::new();

    insert_projection(db.path(), "namespace-read-only", D_AUTHORITY_ISSUER);

    let fence = AuthoritativeForgetFence::open_read_only(db.path())
        .expect("open read-only authority handle");

    let projection = AuthoritativeFenceProjection {
        namespace_key: "namespace-read-only".to_owned(),
        issuer: D_AUTHORITY_ISSUER.to_owned(),
        d_fence_generation: 8,
        d_commit_cursor: 104,
        i_permission_epoch: 13,
        reason_digest: "new-digest".to_owned(),
    };

    assert!(matches!(
        fence.apply_projection(&projection),
        Err(
            memory_event_store_sqlite::authoritative_fence::AuthoritativeFenceError::Io(
                ref error
            )
        ) if error.kind() == std::io::ErrorKind::PermissionDenied
    ));

    let adapter = SqliteDAuthorityAdapter::open(db.path()).expect("open adapter");

    let stored = adapter
        .namespace_projection("namespace-read-only")
        .expect("read unchanged projection");

    assert_eq!(stored.state.fence_generation.get(), 7);
    assert_eq!(stored.state.commit_cursor.get(), 103);
    assert_eq!(stored.state.permission_epoch.get(), 12);
}
