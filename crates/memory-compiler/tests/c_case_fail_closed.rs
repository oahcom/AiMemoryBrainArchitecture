//! C 案（最小闭环）不可达性证明：集成测试以非 `cfg(test)` 档位链接库，
//! 因此本地 fence generation 签发必须 fail-closed，且状态快照不变。

use memory_compiler::admission::{AdmissionError, AdmissionStore, PublicationGateRequest};
use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use rusqlite::Connection;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_FILE_ID: AtomicU64 = AtomicU64::new(1);

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("s1"),
        scope_kind: ScopeKind::User,
        namespace_key: "user:s1".into(),
    }
}

fn database_path(label: &str) -> PathBuf {
    let serial = NEXT_FILE_ID.fetch_add(1, Ordering::Relaxed);
    std::env::temp_dir().join(format!(
        "c-case-admission-{label}-{}-{serial}.sqlite",
        std::process::id()
    ))
}

fn rows(path: &Path, table: &str) -> i64 {
    let connection = Connection::open(path).expect("open side connection");
    connection
        .query_row(&format!("SELECT COUNT(*) FROM {table}"), [], |row| {
            row.get(0)
        })
        .expect("count rows")
}

fn gate_request() -> PublicationGateRequest {
    PublicationGateRequest {
        publication_operation_id: id("publication-op-1"),
        artifact_ref: id("artifact-1"),
        artifact_version: id("artifact-version-1"),
        producer_work_item_id: id("work-1"),
        derivation_run_id: id("run-1"),
        attempt_id: id("attempt-1"),
        lease_id: id("lease-1"),
        dependency_receipt_ids: vec![],
        permission_epoch: id("epoch-1"),
        observed_fence_generation: 0,
        observed_protocol_sequence: 0,
        scope_refs: vec![scope()],
        request_digest: "digest-gate-1".into(),
    }
}

#[test]
fn install_fence_rejects_local_generation_minting() {
    let path = database_path("install");
    let mut store = AdmissionStore::open(&path).unwrap();
    let before = store.observe_fence().unwrap();

    let error = store
        .install_fence(before.protocol_sequence)
        .expect_err("install_fence must fail closed without D fence authority");

    assert!(
        matches!(error, AdmissionError::InvalidInput(_)),
        "unexpected error: {error:?}"
    );
    assert!(
        error.to_string().contains("d-fence-authority-required"),
        "unexpected message: {error}"
    );
    let after = store.observe_fence().unwrap();
    assert_eq!(after.fence_generation, before.fence_generation);
    assert_eq!(after.protocol_sequence, before.protocol_sequence);
}

#[test]
fn final_publication_gate_rejects_unproven_fence_generation() {
    let path = database_path("gate");
    let mut store = AdmissionStore::open(&path).unwrap();
    let before = store.observe_fence().unwrap();
    let receipts_before = rows(&path, "publication_receipts");

    let error = store
        .final_publication_gate(gate_request())
        .expect_err("final_publication_gate must fail closed without D fence authority");

    assert!(
        matches!(error, AdmissionError::InvalidInput(_)),
        "unexpected error: {error:?}"
    );
    assert!(
        error.to_string().contains("d-fence-authority-required"),
        "unexpected message: {error}"
    );
    assert_eq!(rows(&path, "publication_receipts"), receipts_before);
    let after = store.observe_fence().unwrap();
    assert_eq!(after.fence_generation, before.fence_generation);
    assert_eq!(after.protocol_sequence, before.protocol_sequence);
}
