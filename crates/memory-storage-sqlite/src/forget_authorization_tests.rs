//! RT-01 grant-authorized forget: the grant re-read must share the fence's
//! transaction, and every denial must leave every table byte-identical.

use crate::forget::ForgetGrant;
use crate::SqliteMemoryStorage;
use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_storage::StorageError;
use rusqlite::params;

const PROBE: &str = "ZZFGAUTHZZ";
const SCOPE_JSON: &str = r#"[{"scope_id":"s1","scope_kind":"User","namespace_key":"user:s1"}]"#;

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("opaque id")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("s1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:s1".into(),
    }
}

/// One memory, one committed version carrying [`PROBE`], one FTS document.
fn store() -> SqliteMemoryStorage {
    let mut store = SqliteMemoryStorage::in_memory().expect("in-memory store");
    let memory_json = format!(
        r#"{{"memory_id":"m1","memory_kind":"note","scope_refs":{SCOPE_JSON},"current_version_id":"m1-v1","lifecycle_state":"Active","retention_class":"standard","sensitivity":"normal","created_at":"c","updated_at":"c"}}"#
    );
    let version_json = format!(
        r#"{{"memory_version_id":"m1-v1","memory_id":"m1","version_number":1,"parent_version_id":null,"created_at":"c","author_kind":"test","change_reason":"seed","claims":[{{"claim_id":"c1","subject_ref":"s1","predicate":"notes","object_value":"{PROBE}","polarity":"positive","epistemic_status":"Observed","confidence":null,"temporal_ref":null,"asserted_at":"now","scope_refs":{SCOPE_JSON},"qualifiers":[],"evidence_refs":[]}}],"entity_refs":[],"relation_refs":[],"source_refs":[],"provenance_refs":[],"content_digest":"d","schema_version":"1"}}"#
    );
    store
        .connection
        .execute(
            "INSERT INTO memories(memory_id, scope_json, current_version_id, memory_json)
             VALUES ('m1', ?1, 'm1-v1', ?2)",
            params![SCOPE_JSON, memory_json],
        )
        .expect("insert memory");
    store
        .connection
        .execute(
            "INSERT INTO versions(version_id, memory_id, version_number, parent_version_id,
                                  scope_json, version_json, commit_sequence)
             VALUES ('m1-v1', 'm1', 1, NULL, ?1, ?2, 1)",
            params![SCOPE_JSON, version_json],
        )
        .expect("insert version");
    store
        .upsert_fts5_entry("m1", "m1-v1", PROBE, &[scope()])
        .expect("index fts5");
    store
}

fn grant(store: &SqliteMemoryStorage, scope_id: &str, epoch: i64, status: &str) {
    store
        .connection
        .execute_batch(&format!(
            "INSERT INTO memory_transport_identities
                 (principal_id, tenant_id, principal_class, status, created_at, revoked_at)
             VALUES ('p1','t1','service','active','2026-12-03T00:00:00Z',NULL);
             INSERT INTO memory_authorization_epochs
                 (principal_id, tenant_id, grant_domain, epoch)
             VALUES ('p1','t1','memory',{epoch});
             INSERT INTO memory_authorization_grants
                 (principal_id, tenant_id, grant_domain, scope_id, epoch, status)
             VALUES ('p1','t1','memory','{scope_id}',{epoch},'{status}');"
        ))
        .expect("authorization fixture");
}

fn evidence<'a>(nonce: &'a str) -> ForgetGrant<'a> {
    ForgetGrant {
        principal_id: "p1",
        tenant_id: "t1",
        required_scope: "memory:forget",
        expected_epoch: 7,
        nonce,
    }
}

/// Every table the T1 kernel can touch, so a denial can be proven inert.
fn tables(store: &SqliteMemoryStorage) -> (i64, i64, i64, i64, i64, i64) {
    store
        .connection
        .query_row(
            "SELECT (SELECT COUNT(*) FROM memories_fts WHERE memories_fts MATCH ?1),
                    (SELECT COUNT(*) FROM fts5_documents WHERE memory_id = 'm1'),
                    (SELECT COUNT(*) FROM versions WHERE version_json LIKE '%' || ?1 || '%'),
                    (SELECT COUNT(*) FROM memories WHERE memory_json LIKE '%' || ?1 || '%'),
                    (SELECT COUNT(*) FROM authoritative_canonical_fences),
                    (SELECT COUNT(*) FROM forget_cleanup_tasks)",
            params![PROBE],
            |row| {
                Ok((
                    row.get(0)?,
                    row.get(1)?,
                    row.get(2)?,
                    row.get(3)?,
                    row.get(4)?,
                    row.get(5)?,
                ))
            },
        )
        .expect("table counts")
}

fn forget(store: &mut SqliteMemoryStorage, nonce: &str) -> Result<i64, StorageError> {
    store.forget_t1_authorized(&id("m1"), "sha256:reason", &[scope()], &evidence(nonce))
}

#[test]
fn t1_no_grant_is_denied_and_changes_nothing() {
    let mut store = self::store();
    let before = tables(&store);

    assert_eq!(forget(&mut store, "n1"), Err(StorageError::PermissionDenied));
    assert_eq!(tables(&store), before);
}

#[test]
fn t2_wrong_scope_is_denied_and_changes_nothing() {
    let mut store = self::store();
    grant(&store, "memory:write", 7, "active");
    let before = tables(&store);

    assert_eq!(forget(&mut store, "n1"), Err(StorageError::PermissionDenied));
    assert_eq!(tables(&store), before);
}

#[test]
fn t3_stale_epoch_is_denied_and_changes_nothing() {
    // The grant row still says 7, but the caller observed a newer epoch: the
    // epoch was bumped after the grant was issued.
    let mut store = self::store();
    grant(&store, "memory:forget", 7, "active");
    store
        .connection
        .execute_batch("UPDATE memory_authorization_epochs SET epoch = 8;")
        .expect("bump epoch");
    let before = tables(&store);

    assert_eq!(forget(&mut store, "n1"), Err(StorageError::PermissionDenied));
    assert_eq!(tables(&store), before);
}

#[test]
fn t4_replayed_nonce_does_not_forget_twice() {
    let mut store = self::store();
    grant(&store, "memory:forget", 7, "active");

    assert!(forget(&mut store, "n1").is_ok(), "first forget must succeed");
    let after_first = tables(&store);
    assert_eq!(
        after_first,
        (0, 0, 0, 0, 1, 1),
        "one fence, one pending cleanup task, no plaintext left"
    );

    assert_eq!(
        forget(&mut store, "n1"),
        Err(StorageError::IdempotencyConflict),
        "the same nonce must not authorize a second forget"
    );
    assert_eq!(tables(&store), after_first, "the replay must change nothing");
}

#[test]
fn t5_grant_revoked_after_the_precheck_aborts_the_write() {
    let mut store = self::store();
    grant(&store, "memory:forget", 7, "active");

    // The CLI's pre-check: a snapshot that does contain the scope.
    let snapshot = store
        .read_authorization_snapshot("p1", "t1")
        .expect("pre-check must pass");
    assert!(snapshot
        .scopes
        .iter()
        .any(|grant| grant.scope_id == "memory:forget"));

    // Revocation lands after the pre-check, before the write transaction.
    store
        .connection
        .execute_batch("UPDATE memory_authorization_grants SET status = 'revoked';")
        .expect("revoke grant");
    let before = tables(&store);

    assert_eq!(
        forget(&mut store, "n1"),
        Err(StorageError::PermissionDenied),
        "the in-transaction re-read must catch the revocation"
    );
    assert_eq!(tables(&store), before);
}

#[test]
fn t6_authorized_forget_fences_projects_and_enqueues_cleanup() {
    let mut store = self::store();
    grant(&store, "memory:forget", 7, "active");
    let before = tables(&store);
    assert_eq!(before, (1, 1, 1, 0, 0, 0), "seed must be visible first");

    assert_eq!(forget(&mut store, "n1"), Ok(1));
    assert_eq!(
        tables(&store),
        (0, 0, 0, 0, 1, 1),
        "probe gone, fence written, cleanup pending"
    );

    let lifecycle: String = store
        .connection
        .query_row(
            "SELECT json_extract(memory_json, '$.lifecycle_state') FROM memories WHERE memory_id = 'm1'",
            [],
            |row| row.get(0),
        )
        .expect("lifecycle projection");
    assert_eq!(lifecycle, "Forgotten");
}
