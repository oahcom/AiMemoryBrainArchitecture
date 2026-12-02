//! `RT-01` / `RT-02` evidence: FTS writes run inside the caller's single
//! `ActiveWriteTx` and are gated by `DAuthorityPort`, not by the local Storage
//! Fence projection.

use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{MemoryStorage, StorageError};
use memory_storage_sqlite::authority::{DAuthorityPort, SqliteDAuthority};
use memory_storage_sqlite::fts5::{
    upsert_fts5_entry_in_tx, Fts5ConsistencyMode, Fts5SearchRequest,
};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid id")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("rt02-scope"),
        scope_kind: ScopeKind::Project,
        namespace_key: "ns-rt02".into(),
    }
}

fn fence(memory_id: &str) -> AuthoritativeCanonicalFence {
    AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: id(memory_id),
        memory_id: id(memory_id),
        d_fence_generation: 1,
        d_commit_cursor: 10,
        i_permission_epoch: 1,
        reason_digest: "rt02-reason-digest".into(),
    }
}

#[test]
fn rt02_d_fence_advanced_in_same_tx_fails_closed() {
    let mut store = SqliteMemoryStorage::in_memory().expect("in-memory storage");
    let scope = scope();

    let memory = Memory {
        memory_id: id("m1"),
        memory_kind: "note".into(),
        scope_refs: vec![scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".into(),
        sensitivity: "normal".into(),
        created_at: "2026-12-02T00:00:00Z".into(),
        updated_at: "2026-12-02T00:00:00Z".into(),
    };
    store
        .create_memory(memory, std::slice::from_ref(&scope))
        .expect("seed memory");

    let authority = SqliteDAuthority;
    let mut tx = store.begin_write().expect("begin unit of work");

    // 1. Advance D Authority inside this very transaction.
    authority
        .advance_fence(&mut tx, &fence("m1"))
        .expect("advance D fence in tx");

    // 2. The FTS write must observe the advanced fence and fail closed.
    assert_eq!(
        upsert_fts5_entry_in_tx(
            &mut tx,
            &authority,
            "m1",
            "v-m1-late",
            "late projection",
            std::slice::from_ref(&scope),
        ),
        Err(StorageError::Forgotten)
    );

    // 3. The active transaction exposes no connection or nested-transaction
    // entry point to external crates; that boundary is a compile-time
    // visibility guarantee covered by the `ActiveWriteTx` compile-fail doctest.

    tx.commit().expect("commit");

    // 4. After commit the fence is authoritative for reads as well.
    let response = store
        .search_fts5(
            &Fts5SearchRequest {
                partition_id: "p".into(),
                query: "late".into(),
                limit: 20,
                consistency: Fts5ConsistencyMode::NonStrict,
            },
            std::slice::from_ref(&scope),
        )
        .unwrap_or_else(|error| panic!("search must not fail: {error:?}"));

    assert!(
        response.hits.is_empty(),
        "committed D fence must suppress FTS hits"
    );
}
