use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::MemoryStorage;
use memory_storage_sqlite::fts5::{Fts5ConsistencyMode, Fts5SearchRequest};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};
use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};

static NEXT_DB_ID: AtomicU64 = AtomicU64::new(0);

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque id")
}

fn scope() -> ScopeRef {
    ScopeRef {
        scope_id: id("fts5-erasure-project"),
        scope_kind: ScopeKind::Project,
        namespace_key: "fts5-erasure-namespace".to_owned(),
    }
}

fn database_path() -> PathBuf {
    let sequence = NEXT_DB_ID.fetch_add(1, Ordering::Relaxed);
    std::env::temp_dir().join(format!("fts5-erasure-{}-{sequence}.db", std::process::id()))
}

fn file_bytes(path: &std::path::Path) -> Vec<u8> {
    let mut bytes = Vec::new();

    for suffix in ["", "-wal", "-shm"] {
        let candidate = if suffix.is_empty() {
            path.to_path_buf()
        } else {
            PathBuf::from(format!("{}{suffix}", path.display()))
        };

        if let Ok(contents) = fs::read(candidate) {
            bytes.extend_from_slice(&contents);
        }
    }

    bytes
}

fn contains_token(path: &std::path::Path, token: &str) -> bool {
    file_bytes(path)
        .windows(token.len())
        .any(|window| window == token.as_bytes())
}

fn request(query: &str) -> Fts5SearchRequest {
    Fts5SearchRequest {
        partition_id: "fts5-erasure-test".to_owned(),
        query: query.to_owned(),
        limit: 100,
        consistency: Fts5ConsistencyMode::NonStrict,
    }
}

fn create_memory(store: &mut SqliteMemoryStorage, memory_id: &str, scope: &ScopeRef) {
    let memory = Memory {
        memory_id: id(memory_id),
        memory_kind: "note".to_owned(),
        scope_refs: vec![scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".to_owned(),
        sensitivity: "normal".to_owned(),
        created_at: "2026-12-01T00:00:00Z".to_owned(),
        updated_at: "2026-12-01T00:00:00Z".to_owned(),
    };

    store
        .create_memory(memory, std::slice::from_ref(scope))
        .expect("create memory");
}

fn cleanup(path: &std::path::Path) {
    for suffix in ["", "-wal", "-shm"] {
        let candidate = if suffix.is_empty() {
            path.to_path_buf()
        } else {
            PathBuf::from(format!("{}{suffix}", path.display()))
        };

        let _ = fs::remove_file(candidate);
    }
}

#[test]
fn fts5_external_content_forget_erasure_is_physical_and_idempotent() {
    let path = database_path();
    let result = scenario(&path);
    cleanup(&path);
    result.expect("FTS5 erasure consistency test");
}

fn scenario(path: &std::path::Path) -> Result<(), Box<dyn std::error::Error>> {
    let scope = scope();

    let forgotten_ids: Vec<OpaqueId> = (0..3)
        .map(|sequence| id(&format!("erasure-memory-{sequence}")))
        .collect();

    let tokens: Vec<String> = (0..3)
        .map(|sequence| format!("ERASUREPROBE{sequence}"))
        .collect();

    let active_id = id("erasure-active-memory");
    let active_token = "ERASUREACTIVEPROBE";

    let mut store = SqliteMemoryStorage::open(path).expect("open database");

    for (sequence, (memory_id, token)) in forgotten_ids.iter().zip(tokens.iter()).enumerate() {
        create_memory(&mut store, &format!("erasure-memory-{sequence}"), &scope);

        store
            .upsert_fts5_entry(
                memory_id.as_str(),
                &format!("erasure-version-{sequence}"),
                token,
                std::slice::from_ref(&scope),
            )
            .expect("insert FTS document");
    }

    create_memory(&mut store, active_id.as_str(), &scope);

    store
        .upsert_fts5_entry(
            active_id.as_str(),
            "erasure-active-version",
            active_token,
            std::slice::from_ref(&scope),
        )
        .expect("insert active FTS document");

    // 1. Prove that the indexed terms really exist before forgetting.
    assert_eq!(
        store
            .fts5_indexed_match_count("ERASUREPROBE*")
            .expect("count initial indexed matches"),
        3
    );

    for token in &tokens {
        assert!(
            contains_token(path, token),
            "precondition failed: database/WAL/SHM does not contain {token}"
        );
    }

    // 2. Forget all three memories. Search must hide them logically,
    //    while the physical FTS index must still contain the terms.
    for memory_id in &forgotten_ids {
        let fence = AuthoritativeCanonicalFence {
            target_kind: CanonicalFenceTargetKind::Memory,
            target_id: memory_id.clone(),
            memory_id: memory_id.clone(),
            d_fence_generation: 1,
            d_commit_cursor: 1,
            i_permission_epoch: 1,
            reason_digest: "sha256:test-d".into(),
        };
        store
            .apply_authoritative_forget_fence(&fence, std::slice::from_ref(&scope))
            .unwrap();
        assert_eq!(
            store
                .forget_memory(
                    memory_id,
                    "fts5-erasure-test-reason",
                    std::slice::from_ref(&scope),
                )
                .expect("forget memory"),
            1
        );
    }

    let logical_result = store
        .search_fts5(&request("ERASUREPROBE*"), std::slice::from_ref(&scope))
        .expect("search logically forgotten memories");

    assert_eq!(logical_result.hits.len(), 0);

    let indexed_before_erasure = store
        .fts5_indexed_match_count("ERASUREPROBE*")
        .expect("count matches before physical erasure");

    assert!(
        indexed_before_erasure > 0,
        "logical filtering must not be mistaken for physical erasure"
    );

    // 3. Physically erase the forgotten documents and rebuild FTS segments.
    assert_eq!(
        store
            .erase_and_reindex(&forgotten_ids)
            .expect("erase forgotten documents"),
        3
    );

    assert_eq!(
        store
            .fts5_indexed_match_count("ERASUREPROBE*")
            .expect("count after erasure"),
        0
    );

    assert!(store
        .search_fts5(&request("ERASUREPROBE*"), std::slice::from_ref(&scope),)
        .expect("search after erasure")
        .hits
        .is_empty());

    for token in &tokens {
        assert!(
            !contains_token(path, token),
            "forgotten plaintext remains in database/WAL/SHM: {token}"
        );
    }

    // 4. A second invocation must be safe and must not resurrect entries.
    assert_eq!(
        store
            .erase_and_reindex(&forgotten_ids)
            .expect("repeat physical erasure"),
        0
    );

    assert_eq!(
        store
            .fts5_indexed_match_count("ERASUREPROBE*")
            .expect("count after repeated erasure"),
        0
    );

    assert!(store
        .search_fts5(&request("ERASUREPROBE*"), std::slice::from_ref(&scope),)
        .expect("search after repeated erasure")
        .hits
        .is_empty());

    for token in &tokens {
        assert!(
            !contains_token(path, token),
            "repeated erasure left plaintext in database/WAL/SHM: {token}"
        );
    }

    // 5. An active memory must be skipped and remain searchable.
    assert_eq!(
        store
            .erase_and_reindex(std::slice::from_ref(&active_id))
            .expect("attempt to erase active memory"),
        0
    );

    assert_eq!(
        store
            .fts5_indexed_match_count("ERASUREACTIVE*")
            .expect("count active indexed matches"),
        1
    );

    assert!(!store
        .search_fts5(&request("ERASUREACTIVE*"), std::slice::from_ref(&scope),)
        .expect("search active memory")
        .hits
        .is_empty());

    // 6. Close and reopen the file database to verify durable recovery.
    drop(store);

    let reopened = SqliteMemoryStorage::open(path).expect("reopen database");

    assert_eq!(
        reopened
            .fts5_indexed_match_count("ERASUREPROBE*")
            .expect("count after reopening"),
        0
    );

    assert!(reopened
        .search_fts5(&request("ERASUREPROBE*"), std::slice::from_ref(&scope),)
        .expect("search after reopening")
        .hits
        .is_empty());

    for token in &tokens {
        assert!(
            !contains_token(path, token),
            "forgotten plaintext reappeared after reopening: {token}"
        );
    }

    assert_eq!(
        reopened
            .fts5_indexed_match_count("ERASUREACTIVE*")
            .expect("count active matches after reopening"),
        1
    );

    Ok(())
}
