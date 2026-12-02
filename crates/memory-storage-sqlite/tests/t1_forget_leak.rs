//! T1 leak fix: Forget must drop the FTS row and tombstone the canonical
//! version payload inside the same transaction as the fence. These assertions
//! read the database directly, so a read-side filter or a later rebuild cannot
//! make them pass.

use memory_domain::{
    Claim, EpistemicStatus, Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef,
};
use memory_storage::{CommitRequest, MemoryStorage};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use rusqlite::Connection;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_DB_ID: AtomicU64 = AtomicU64::new(0);

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque id")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("t1-scope"),
        scope_kind: ScopeKind::Project,
        namespace_key: "t1-namespace".to_owned(),
    }
}

fn database_path() -> PathBuf {
    let sequence = NEXT_DB_ID.fetch_add(1, Ordering::Relaxed);
    std::env::temp_dir().join(format!(
        "t1-forget-leak-{}-{sequence}.sqlite",
        std::process::id()
    ))
}

fn cleanup(path: &Path) {
    for suffix in ["", "-wal", "-shm"] {
        let _ = std::fs::remove_file(format!("{}{suffix}", path.display()));
    }
}

/// Memory + one committed version whose claim carries `token` + one FTS
/// document with `token` as body: the real compile -> index shape.
fn seed(store: &mut SqliteMemoryStorage, memory_id: &str, version_id: &str, token: &str) {
    let scopes = [scope()];

    store
        .create_memory(
            Memory {
                memory_id: id(memory_id),
                memory_kind: "knowledge".to_owned(),
                scope_refs: scopes.to_vec(),
                current_version_id: None,
                lifecycle_state: MemoryLifecycle::Active,
                retention_class: "default".to_owned(),
                sensitivity: "normal".to_owned(),
                created_at: "2026-12-01T00:00:00Z".to_owned(),
                updated_at: "2026-12-01T00:00:00Z".to_owned(),
            },
            &scopes,
        )
        .expect("create memory");

    store
        .commit_version(
            CommitRequest {
                memory_id: id(memory_id),
                expected_current_version: None,
                new_version: MemoryVersion {
                    memory_version_id: id(version_id),
                    memory_id: id(memory_id),
                    version_number: 1,
                    parent_version_id: None,
                    created_at: "2026-12-01T00:00:00Z".to_owned(),
                    author_kind: "test".to_owned(),
                    change_reason: "t1 leak probe".to_owned(),
                    claims: vec![Claim {
                        claim_id: id(&format!("claim-{version_id}")),
                        subject_ref: id("subject"),
                        predicate: "contains_secret_marker".to_owned(),
                        object_value: token.to_owned(),
                        polarity: "positive".to_owned(),
                        epistemic_status: EpistemicStatus::Observed,
                        confidence: None,
                        temporal_ref: None,
                        asserted_at: "2026-12-01T00:00:00Z".to_owned(),
                        scope_refs: scopes.to_vec(),
                        qualifiers: vec![],
                        evidence_refs: vec![],
                    }],
                    entity_refs: vec![],
                    relation_refs: vec![],
                    source_refs: vec![],
                    provenance_refs: vec![],
                    content_digest: format!("digest-{version_id}"),
                    schema_version: "1".to_owned(),
                },
                idempotency_key: format!("commit-{version_id}"),
                request_digest: format!("request-{version_id}"),
            },
            &scopes,
        )
        .expect("commit version");

    store
        .upsert_fts5_entry(memory_id, version_id, token, &scopes)
        .expect("insert fts document");
}

/// The exact query that exposed the leak.
fn fts_matches(connection: &Connection, token: &str) -> i64 {
    connection
        .query_row(
            "SELECT COUNT(*) FROM memories_fts WHERE memories_fts MATCH ?1",
            [token],
            |row| row.get(0),
        )
        .expect("count fts matches")
}

/// Identity/order columns (append-only) plus every version_json payload.
fn snapshot(connection: &Connection, memory_id: &str) -> (String, Vec<String>) {
    let identity: String = connection
        .query_row(
            "SELECT COALESCE(group_concat(version_id || '|' || version_number || '|'
                     || commit_sequence || '|' || COALESCE(parent_version_id, ''), ','), '')
             FROM versions WHERE memory_id = ?1",
            [memory_id],
            |row| row.get(0),
        )
        .expect("read version identity");

    let mut stmt = connection
        .prepare("SELECT version_json FROM versions WHERE memory_id = ?1 ORDER BY version_number")
        .expect("prepare version_json query");
    let payloads = stmt
        .query_map([memory_id], |row| row.get::<_, String>(0))
        .expect("query version_json")
        .collect::<Result<Vec<_>, _>>()
        .expect("collect version_json");

    (identity, payloads)
}

fn assert_fts_gone(path: &Path, token: &str) {
    let connection = Connection::open(path).expect("open raw database");
    assert_eq!(
        fts_matches(&connection, token),
        0,
        "memories_fts still returns the forgotten body for {token}"
    );
}

fn scenario(
    memory_id: &str,
    version_id: &str,
    token: &str,
    forget: impl FnOnce(&mut SqliteMemoryStorage),
) {
    let path = database_path();
    cleanup(&path);

    {
        let mut store = SqliteMemoryStorage::open(&path).expect("open store");
        seed(&mut store, memory_id, version_id, token);
        forget(&mut store);
    }

    assert_fts_gone(&path, token);
    cleanup(&path);
}

/// T-A: `forget_memory` must delete the FTS row itself, not hide it.
#[test]
fn t_a_forget_memory_deletes_fts_row() {
    scenario("m-a", "v-a", "ZZLEAKPROBEZZ", |store| {
        store
            .forget_memory(&id("m-a"), "t1-forget-reason", &[scope()])
            .expect("forget memory");
    });
}

/// T-B: the version payload is tombstoned, while identity/order survive.
#[test]
fn t_b_version_json_is_tombstoned_without_rewriting_history() {
    let path = database_path();
    cleanup(&path);

    let token = "ZZLEAKPROBEZZ";
    let before;

    {
        let mut store = SqliteMemoryStorage::open(&path).expect("open store");
        seed(&mut store, "m-b", "v-b", token);

        before = snapshot(&Connection::open(&path).expect("open raw"), "m-b");
        assert_eq!(before.1.len(), 1, "precondition: one committed version");
        assert!(
            before.1[0].contains(token) && before.1[0].contains("digest-v-b"),
            "precondition: the payload holds the body and its digest"
        );

        store
            .forget_memory(&id("m-b"), "t1-forget-reason", &[scope()])
            .expect("forget memory");
    }

    let after = snapshot(&Connection::open(&path).expect("open raw"), "m-b");

    assert_eq!(
        after.1.len(),
        1,
        "the version row must not be deleted; only its body is tombstoned"
    );
    assert!(
        !after.1[0].contains(token),
        "version_json still exposes the forgotten body: {}",
        after.1[0]
    );
    assert!(
        after.1[0].contains("digest-v-b"),
        "content_digest must be preserved in the tombstone"
    );
    assert_eq!(
        after.0, before.0,
        "identity / order fields must stay append-only"
    );

    cleanup(&path);
}

/// T-C: all three forget paths satisfy T-A.
#[test]
fn t_c_every_forget_path_deletes_the_fts_row() {
    scenario("m-one", "v-one", "ZZLEAKPATHONE", |store| {
        store
            .forget_memory(&id("m-one"), "t1-forget-reason", &[scope()])
            .expect("forget memory");
    });

    scenario("m-two", "v-two", "ZZLEAKPATHTWO", |store| {
        store
            .forget_version(&id("m-two"), &id("v-two"), "t1-forget-reason", &[scope()])
            .expect("forget version");
    });

    scenario("m-three", "v-three", "ZZLEAKPATHTHREE", |store| {
        store
            .apply_authoritative_forget_fence(
                &AuthoritativeCanonicalFence {
                    target_kind: CanonicalFenceTargetKind::Memory,
                    target_id: id("m-three"),
                    memory_id: id("m-three"),
                    d_fence_generation: 1,
                    d_commit_cursor: 1,
                    i_permission_epoch: 1,
                    reason_digest: "t1-fence-reason".to_owned(),
                },
                &[scope()],
            )
            .expect("apply authoritative forget fence");
    });
}
