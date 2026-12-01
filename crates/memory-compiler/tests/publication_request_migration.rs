//! Publication request persistence and v1-to-v2 migration tests.

use memory_compiler::admission::{
    AdmissionError, AdmissionStore, DependencyRegistrationRequest, ProducerRegistrationRequest,
    PublicationGateRequest, PublicationReceipt,
};
use memory_domain::{CanonicalCommitRef, OpaqueId, ScopeKind, ScopeRef};
use rusqlite::{params, Connection};
use std::{
    fs,
    path::PathBuf,
    sync::atomic::{AtomicU64, Ordering},
    time::{SystemTime, UNIX_EPOCH},
};

static NEXT_FILE: AtomicU64 = AtomicU64::new(0);

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("scope-publication"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:publication".into(),
    }
}

fn producer_request() -> ProducerRegistrationRequest {
    ProducerRegistrationRequest {
        producer_work_item_id: id("work-publication"),
        producer_class: "compiler".into(),
        producer_identity: id("producer-publication"),
        source_refs: vec![id("source-publication")],
        source_lineage_digest: "lineage-publication".into(),
        scope_refs: vec![scope()],
        operation_id: id("operation-publication"),
        correlation_id: id("correlation-publication"),
        causation_id: Some(id("cause-publication")),
        admission_canonical_commit_cursor: None,
        canonical_commit_ref: CanonicalCommitRef::pending_d(),
        observed_fence_cursor: id("fence-publication"),
        permission_epoch: id("permission-publication"),
        request_digest: "producer-digest".into(),
        producer_schema_version: "v1".into(),
    }
}

fn publication_ready_store() -> (AdmissionStore, OpaqueId) {
    let mut store = AdmissionStore::in_memory().unwrap();
    store
        .register_producer(&id("producer-publication"), "registry-digest")
        .unwrap();
    store.register_producer_work(producer_request()).unwrap();

    let dependency = store
        .register_dependency(DependencyRegistrationRequest {
            dependency_registration_id: id("dependency-publication"),
            artifact_ref: id("artifact-publication"),
            artifact_version: id("version-publication"),
            producer_work_item_id: id("work-publication"),
            derivation_run_id: id("run-publication"),
            source_ref: id("source-publication"),
            source_version: Some(id("source-version-publication")),
            provenance_ref: id("provenance-publication"),
            scope_refs: vec![scope()],
            lineage_digest: "dependency-lineage".into(),
            required_dependency_count: 1,
            request_digest: "dependency-digest".into(),
        })
        .unwrap();

    (store, dependency.receipt_id)
}

fn publication_request(dependency_receipt_id: OpaqueId) -> PublicationGateRequest {
    PublicationGateRequest {
        publication_operation_id: id("publication-operation"),
        artifact_ref: id("artifact-publication"),
        artifact_version: id("version-publication"),
        producer_work_item_id: id("work-publication"),
        derivation_run_id: id("run-publication"),
        attempt_id: id("attempt-publication"),
        lease_id: id("lease-publication"),
        dependency_receipt_ids: vec![dependency_receipt_id],
        permission_epoch: id("permission-publication"),
        observed_fence_generation: 0,
        observed_protocol_sequence: 0,
        scope_refs: vec![scope()],
        request_digest: "publication-request-digest".into(),
    }
}

#[test]
fn fresh_publication_replay_is_idempotent_and_payload_change_conflicts() {
    let (mut store, dependency_receipt_id) = publication_ready_store();
    let request = publication_request(dependency_receipt_id);

    let first = store.final_publication_gate(request.clone()).unwrap();
    let second = store.final_publication_gate(request.clone()).unwrap();
    assert_eq!(first, second);
    assert_eq!(store.publication_receipt_count().unwrap(), 1);

    let sequence_after_replay = store.observe_fence().unwrap().protocol_sequence;
    let mut changed = request;
    changed.attempt_id = id("different-attempt");

    assert!(matches!(
        store.final_publication_gate(changed),
        Err(AdmissionError::IdempotencyConflict)
    ));
    assert_eq!(store.publication_receipt_count().unwrap(), 1);
    assert_eq!(
        store.observe_fence().unwrap().protocol_sequence,
        sequence_after_replay
    );
}

fn temp_database_path(label: &str) -> PathBuf {
    let unique = NEXT_FILE.fetch_add(1, Ordering::Relaxed);
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    std::env::temp_dir().join(format!(
        "memory-compiler-{label}-{}-{nanos}-{unique}.sqlite",
        std::process::id()
    ))
}

fn remove_database(path: &PathBuf) {
    let _ = fs::remove_file(path);
    for suffix in ["-wal", "-shm"] {
        let mut sidecar = path.as_os_str().to_os_string();
        sidecar.push(suffix);
        let _ = fs::remove_file(PathBuf::from(sidecar));
    }
}

fn legacy_receipt(publication_id: &str) -> String {
    serde_json::to_string(&PublicationReceipt {
        receipt_id: id("legacy-publication-receipt"),
        publication_operation_id: id(publication_id),
        artifact_ref: id("artifact-publication"),
        artifact_version: id("version-publication"),
        producer_work_item_id: id("work-publication"),
        dependency_receipt_ids: vec![id("dependency-receipt-legacy")],
        fence_generation: 0,
        permission_epoch: id("permission-publication"),
        protocol_sequence: 1,
        visible: true,
    })
    .unwrap()
}

fn create_v1_database(path: &PathBuf, publication_id: &str) {
    let connection = Connection::open(path).unwrap();
    connection
        .execute_batch(
            "CREATE TABLE publication_receipts (
                publication_id TEXT PRIMARY KEY,
                artifact_ref TEXT NOT NULL,
                artifact_version TEXT NOT NULL,
                request_digest TEXT NOT NULL,
                receipt_json TEXT NOT NULL
             );",
        )
        .unwrap();
    connection
        .execute(
            "INSERT INTO publication_receipts
             (publication_id,artifact_ref,artifact_version,request_digest,receipt_json)
             VALUES(?1,?2,?3,?4,?5)",
            params![
                publication_id,
                "artifact-publication",
                "version-publication",
                "publication-request-digest",
                legacy_receipt(publication_id),
            ],
        )
        .unwrap();
}

fn migrated_request(publication_id: &str) -> PublicationGateRequest {
    let mut request = publication_request(id("dependency-receipt-legacy"));
    request.publication_operation_id = id(publication_id);
    request
}

#[test]
fn opening_v1_database_adds_request_json_and_preserves_legacy_row() {
    let path = temp_database_path("migration-column");
    create_v1_database(&path, "legacy-publication-column");

    let store = AdmissionStore::open(&path).unwrap();
    drop(store);

    let connection = Connection::open(&path).unwrap();
    let columns = {
        let mut statement = connection
            .prepare("PRAGMA table_info(publication_receipts)")
            .unwrap();
        statement
            .query_map([], |row| row.get::<_, String>(1))
            .unwrap()
            .collect::<Result<Vec<_>, _>>()
            .unwrap()
    };
    assert!(columns.iter().any(|column| column == "request_json"));

    let request_json: String = connection
        .query_row(
            "SELECT request_json FROM publication_receipts
             WHERE publication_id=?1",
            ["legacy-publication-column"],
            |row| row.get(0),
        )
        .unwrap();
    assert!(request_json.is_empty());
    drop(connection);
    remove_database(&path);
}

#[test]
fn replay_of_legacy_row_fails_closed() {
    let path = temp_database_path("migration-replay");
    create_v1_database(&path, "legacy-publication-replay");

    let mut store = AdmissionStore::open(&path).unwrap();
    assert!(matches!(
        store.final_publication_gate(migrated_request("legacy-publication-replay")),
        Err(AdmissionError::IdempotencyConflict)
    ));
    drop(store);
    remove_database(&path);
}

#[test]
fn opening_same_v1_database_twice_migrates_idempotently() {
    let path = temp_database_path("migration-idempotent");
    create_v1_database(&path, "legacy-publication-idempotent");

    drop(AdmissionStore::open(&path).unwrap());
    drop(AdmissionStore::open(&path).unwrap());

    let connection = Connection::open(&path).unwrap();
    let request_json: String = connection
        .query_row(
            "SELECT request_json FROM publication_receipts
             WHERE publication_id=?1",
            ["legacy-publication-idempotent"],
            |row| row.get(0),
        )
        .unwrap();
    assert!(request_json.is_empty());
    drop(connection);
    remove_database(&path);
}
