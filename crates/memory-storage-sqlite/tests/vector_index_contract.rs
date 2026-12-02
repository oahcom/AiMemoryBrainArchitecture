use rusqlite::Connection;
use std::path::PathBuf;

use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::MemoryStorage;
use memory_storage_sqlite::vector_index::{
    VectorDocument, VectorIndexError, VectorSearchQuery, VectorWatermark,
};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};

fn unique_db_path(label: &str) -> PathBuf {
    std::env::temp_dir().join(format!(
        "vector-index-{label}-{}.sqlite",
        OpaqueId::new(uuid_like_id()).unwrap().as_str()
    ))
}

fn uuid_like_id() -> String {
    format!(
        "{}-{}",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    )
}

fn opaque(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope(value: &str) -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new(value).expect("valid scope id"),
        scope_kind: ScopeKind::Project,
        namespace_key: value.to_owned(),
    }
}

fn watermark() -> VectorWatermark {
    VectorWatermark {
        partition_id: "partition-a".to_owned(),
        applied_through: 100,
        applied_fence_cursor: 100,
        permission_epoch: 7,
        verified_generation: 3,
        has_gap: false,
    }
}

fn document(
    memory: &str,
    scopes: Vec<ScopeRef>,
    embedding: Vec<f32>,
    cursor: u64,
) -> VectorDocument {
    VectorDocument {
        memory_id: opaque(memory),
        version_id: opaque(&format!("version-{memory}")),
        scope_refs: scopes,
        canonical_cursor: cursor,
        forget_fence_cursor: 0,
        permission_epoch: 7,
        embedding,
    }
}

fn query(scopes: Vec<ScopeRef>, embedding: Vec<f32>, limit: usize) -> VectorSearchQuery {
    VectorSearchQuery {
        partition_id: "partition-a".to_owned(),
        caller_scopes: scopes,
        query_embedding: embedding,
        limit,
        required_commit_cursor: 100,
        required_fence_cursor: 100,
        required_permission_epoch: 7,
        required_verified_generation: 3,
    }
}

fn remove_db_files(path: &PathBuf) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
    let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
}

/// The authoritative fence generation every fixture raises before a projection
/// is allowed to claim a generation.
const AUTHORITY_GENERATION: u64 = 100;

fn memory_record(memory_id: &OpaqueId, memory_scope: &ScopeRef) -> Memory {
    Memory {
        memory_id: memory_id.clone(),
        memory_kind: "note".to_owned(),
        scope_refs: vec![memory_scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".to_owned(),
        sensitivity: "normal".to_owned(),
        created_at: "2026-12-01T00:00:00Z".to_owned(),
        updated_at: "2026-12-01T00:00:00Z".to_owned(),
    }
}

fn authority_fence(memory_id: &OpaqueId, generation: u64) -> AuthoritativeCanonicalFence {
    AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: memory_id.clone(),
        memory_id: memory_id.clone(),
        d_fence_generation: generation,
        d_commit_cursor: 100,
        i_permission_epoch: 7,
        reason_digest: "vector-contract-authority".to_owned(),
    }
}

/// Records one real authoritative forget fence, raising the authority
/// generation to `generation`.
fn seed_authority(storage: &mut SqliteMemoryStorage, generation: u64) {
    let anchor_scope = scope(&format!("authority-anchor-{generation}"));
    let anchor = opaque(&format!("authority-anchor-{generation}"));
    storage
        .create_memory(
            memory_record(&anchor, &anchor_scope),
            std::slice::from_ref(&anchor_scope),
        )
        .expect("create authority anchor memory");
    storage
        .apply_authoritative_forget_fence(&authority_fence(&anchor, generation), &[anchor_scope])
        .expect("record authoritative fence");
}

fn forget_memory(
    storage: &mut SqliteMemoryStorage,
    memory_id: &OpaqueId,
    scope_id: &str,
    generation: u64,
) {
    let memory_scope = scope(scope_id);
    storage
        .create_memory(
            memory_record(memory_id, &memory_scope),
            std::slice::from_ref(&memory_scope),
        )
        .expect("create memory to forget");
    storage
        .apply_authoritative_forget_fence(
            &authority_fence(memory_id, generation),
            std::slice::from_ref(&memory_scope),
        )
        .expect("apply authoritative forget fence");
}

fn shared_storage() -> SqliteMemoryStorage {
    let mut storage = SqliteMemoryStorage::in_memory().expect("shared in-memory storage");
    seed_authority(&mut storage, AUTHORITY_GENERATION);
    storage
}

fn open_seeded(path: &PathBuf) -> SqliteMemoryStorage {
    let mut storage = SqliteMemoryStorage::open(path).expect("open shared storage");
    seed_authority(&mut storage, AUTHORITY_GENERATION);
    storage
}

#[test]
fn vector_index_scope_filtering_precedes_limit() {
    let mut index = shared_storage();
    index.set_watermark(watermark()).unwrap();

    index
        .upsert_document(
            "partition-a",
            &document("outside-1", vec![scope("tenant-b")], vec![1.0, 0.0], 10),
        )
        .unwrap();
    index
        .upsert_document(
            "partition-a",
            &document("outside-2", vec![scope("tenant-c")], vec![0.99, 0.01], 11),
        )
        .unwrap();
    index
        .upsert_document(
            "partition-a",
            &document("inside", vec![scope("tenant-a")], vec![0.8, 0.2], 12),
        )
        .unwrap();

    let hits = index
        .search(&query(vec![scope("tenant-a")], vec![1.0, 0.0], 1))
        .unwrap();

    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].memory_id, opaque("inside"));
}

#[test]
fn vector_index_forget_fence_suppresses_and_prevents_resurrection() {
    let mut index = shared_storage();
    index.set_watermark(watermark()).unwrap();

    let doc = document(
        "forgotten-memory",
        vec![scope("tenant-a")],
        vec![1.0, 0.0],
        10,
    );
    index.upsert_document("partition-a", &doc).unwrap();
    forget_memory(
        &mut index,
        &doc.memory_id,
        "tenant-a",
        AUTHORITY_GENERATION + 1,
    );

    let hits = index
        .search(&query(vec![scope("tenant-a")], vec![1.0, 0.0], 10))
        .unwrap();
    assert!(hits.is_empty());

    assert_eq!(
        index.upsert_document("partition-a", &doc),
        Err(VectorIndexError::Forgotten)
    );
}

#[test]
fn vector_index_enforces_watermark_requirements() {
    let base_query = query(vec![scope("tenant-a")], vec![1.0, 0.0], 5);

    let index = shared_storage();
    assert_eq!(index.search(&base_query), Err(VectorIndexError::IndexGap));

    let mut gap_index = shared_storage();
    let mut gap = watermark();
    gap.has_gap = true;
    gap_index.set_watermark(gap).unwrap();
    assert_eq!(
        gap_index.search(&base_query),
        Err(VectorIndexError::IndexGap)
    );

    let mut commit_index = shared_storage();
    let mut commit_lag = watermark();
    commit_lag.applied_through = 99;
    commit_index.set_watermark(commit_lag).unwrap();
    assert_eq!(
        commit_index.search(&base_query),
        Err(VectorIndexError::CommitLag)
    );

    let mut fence_index = shared_storage();
    let mut fence_lag = watermark();
    fence_lag.applied_fence_cursor = 99;
    fence_index.set_watermark(fence_lag).unwrap();
    assert_eq!(
        fence_index.search(&base_query),
        Err(VectorIndexError::FenceLag)
    );

    let mut epoch_index = shared_storage();
    let mut epoch_mismatch = watermark();
    epoch_mismatch.permission_epoch = 8;
    epoch_index.set_watermark(epoch_mismatch).unwrap();
    assert_eq!(
        epoch_index.search(&base_query),
        Err(VectorIndexError::PermissionEpochMismatch)
    );

    let mut gen_index = shared_storage();
    let mut generation_mismatch = watermark();
    generation_mismatch.verified_generation = 4;
    gen_index.set_watermark(generation_mismatch).unwrap();
    assert_eq!(
        gen_index.search(&base_query),
        Err(VectorIndexError::GenerationMismatch)
    );
}

#[test]
fn vector_index_set_watermark_rejects_corrupted_has_gap_value() {
    let path = unique_db_path("corrupt-watermark-has-gap");

    {
        let mut index = open_seeded(&path);
        index
            .set_watermark(watermark())
            .expect("set initial watermark");
    }

    {
        let connection = Connection::open(&path).expect("open database for corruption fixture");
        connection
            .execute(
                "UPDATE vector_watermarks SET has_gap = 2 WHERE partition_id = ?1",
                ["partition-a"],
            )
            .expect("corrupt has_gap value");
    }

    {
        let mut index = SqliteMemoryStorage::open(&path).expect("reopen shared storage");
        assert!(matches!(
            index.set_watermark(watermark()),
            Err(VectorIndexError::CorruptedEntry(_))
        ));
    }

    remove_db_files(&path);
}

#[test]
fn vector_index_excludes_documents_above_snapshot_cursor() {
    let mut index = shared_storage();
    index.set_watermark(watermark()).unwrap();

    index
        .upsert_document(
            "partition-a",
            &document("visible", vec![scope("tenant-a")], vec![1.0, 0.0], 90),
        )
        .unwrap();
    index
        .upsert_document(
            "partition-a",
            &document("future", vec![scope("tenant-a")], vec![1.0, 0.0], 101),
        )
        .unwrap();

    let hits = index
        .search(&query(vec![scope("tenant-a")], vec![1.0, 0.0], 10))
        .unwrap();

    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].memory_id, opaque("visible"));
}

#[test]
fn vector_index_persists_documents_and_watermarks_across_reopen() {
    let path = unique_db_path("persistence");

    {
        let mut index = open_seeded(&path);
        index.set_watermark(watermark()).unwrap();
        index
            .upsert_document(
                "partition-a",
                &document("persisted", vec![scope("tenant-a")], vec![1.0, 0.0], 10),
            )
            .unwrap();
    }

    {
        let index = SqliteMemoryStorage::open(&path).expect("reopen shared storage");
        assert_eq!(
            index.load_watermark("partition-a").unwrap(),
            Some(watermark())
        );

        let hits = index
            .search(&query(vec![scope("tenant-a")], vec![1.0, 0.0], 10))
            .unwrap();
        assert_eq!(hits.len(), 1);
        assert_eq!(hits[0].memory_id, opaque("persisted"));
    }

    remove_db_files(&path);
}

#[test]
fn vector_index_corrupted_embedding_fails_closed() {
    let path = unique_db_path("corrupt-embedding");

    {
        let mut index = open_seeded(&path);
        index.set_watermark(watermark()).unwrap();
        index
            .upsert_document(
                "partition-a",
                &document(
                    "corrupt-embedding",
                    vec![scope("tenant-a")],
                    vec![1.0, 0.0],
                    10,
                ),
            )
            .unwrap();
    }

    {
        let connection = Connection::open(&path).unwrap();
        connection
            .execute(
                "UPDATE vector_documents SET embedding_json = '[1.0, NaN]'
                 WHERE memory_id = 'corrupt-embedding'",
                [],
            )
            .unwrap();
    }

    {
        let index = SqliteMemoryStorage::open(&path).expect("reopen shared storage");

        assert!(matches!(
            index.search(&query(vec![scope("tenant-a")], vec![1.0, 0.0], 10)),
            Err(VectorIndexError::CorruptedEntry(_))
        ));
    }

    remove_db_files(&path);
}

#[test]
fn vector_index_corrupted_scope_json_fails_closed() {
    let path = unique_db_path("corrupt-scope");

    {
        let mut index = open_seeded(&path);
        index.set_watermark(watermark()).unwrap();
        index
            .upsert_document(
                "partition-a",
                &document("corrupt-scope", vec![scope("tenant-a")], vec![1.0, 0.0], 10),
            )
            .unwrap();
    }

    {
        let connection = Connection::open(&path).unwrap();
        connection
            .execute(
                "UPDATE vector_documents SET scope_refs_json = '{not-json'
                 WHERE memory_id = 'corrupt-scope'",
                [],
            )
            .unwrap();
    }

    {
        let index = SqliteMemoryStorage::open(&path).expect("reopen shared storage");

        assert!(matches!(
            index.search(&query(vec![scope("tenant-a")], vec![1.0, 0.0], 10)),
            Err(VectorIndexError::CorruptedEntry(_))
        ));
    }

    remove_db_files(&path);
}

#[test]
fn vector_index_dimension_mismatch_fails_closed() {
    let path = unique_db_path("dimension-mismatch");
    let mut index = open_seeded(&path);

    index.set_watermark(watermark()).expect("set watermark");
    index
        .upsert_document(
            "partition-a",
            &document("memory-a", vec![scope("tenant-a")], vec![1.0, 0.0], 10),
        )
        .expect("insert document");

    let search = query(vec![scope("tenant-a")], vec![1.0, 0.0, 0.0], 5);

    assert!(matches!(
        index.search(&search),
        Err(VectorIndexError::InvalidQuery(_))
    ));

    drop(index);
    remove_db_files(&path);
}

#[test]
fn vector_index_watermark_rollback_and_unverified_gap_clear_are_rejected() {
    let path = unique_db_path("watermark-monotonicity");
    let mut index = open_seeded(&path);

    let initial = watermark();
    index
        .set_watermark(initial.clone())
        .expect("set initial watermark");

    let mut commit_rollback = initial.clone();
    commit_rollback.applied_through -= 1;
    assert_eq!(
        index.set_watermark(commit_rollback),
        Err(VectorIndexError::CommitLag)
    );

    let mut fence_rollback = initial.clone();
    fence_rollback.applied_fence_cursor -= 1;
    assert_eq!(
        index.set_watermark(fence_rollback),
        Err(VectorIndexError::FenceLag)
    );

    let mut permission_rollback = initial.clone();
    permission_rollback.permission_epoch -= 1;
    assert_eq!(
        index.set_watermark(permission_rollback),
        Err(VectorIndexError::PermissionEpochMismatch)
    );

    let mut generation_rollback = initial.clone();
    generation_rollback.verified_generation -= 1;
    assert_eq!(
        index.set_watermark(generation_rollback),
        Err(VectorIndexError::GenerationMismatch)
    );

    let mut gap_watermark = initial;
    gap_watermark.has_gap = true;
    index
        .set_watermark(gap_watermark.clone())
        .expect("record index gap");

    let mut unverified_clear = gap_watermark;
    unverified_clear.has_gap = false;
    unverified_clear.verified_generation += 1;
    assert_eq!(
        index.set_watermark(unverified_clear.clone()),
        Err(VectorIndexError::IndexGap)
    );

    index
        .upsert_document(
            "partition-a",
            &document("memory-valid", vec![scope("tenant-a")], vec![1.0, 0.0], 10),
        )
        .expect("insert valid document");

    index
        .verify_and_clear_gap(unverified_clear)
        .expect("clear gap after successful partition audit");

    assert!(
        !index
            .load_watermark("partition-a")
            .expect("load recovered watermark")
            .expect("watermark exists")
            .has_gap
    );

    drop(index);
    remove_db_files(&path);

    // A fenced document must prevent recovery even if its other fields are valid.
    let fenced_path = unique_db_path("watermark-fenced-document");
    let mut fenced_index = open_seeded(&fenced_path);
    let mut fenced_gap = watermark();
    fenced_gap.has_gap = true;
    fenced_index
        .set_watermark(fenced_gap.clone())
        .expect("record fenced partition gap");

    let fenced_doc = document("memory-fenced", vec![scope("tenant-a")], vec![1.0, 0.0], 10);
    fenced_index
        .upsert_document("partition-a", &fenced_doc)
        .expect("insert document before fence");
    drop(fenced_index);

    {
        let connection = Connection::open(&fenced_path).expect("open database for fence fixture");
        connection
            .execute(
                "INSERT INTO authoritative_canonical_fences (
                     target_kind, target_id, d_fence_generation, d_commit_cursor,
                     i_permission_epoch, reason_digest, recorded_at
                 ) VALUES ('Memory', ?1, ?2, 100, 7, 'vector-contract-fixture', '2026-12-02T00:00:00Z')",
                rusqlite::params![
                    fenced_doc.memory_id.as_str(),
                    i64::try_from(AUTHORITY_GENERATION + 1).expect("generation fits")
                ],
            )
            .expect("insert authoritative forget fence");
        connection
            .execute(
                "UPDATE canonical_authority_watermarks
                 SET max_d_fence_generation = ?1
                 WHERE singleton = 1",
                rusqlite::params![i64::try_from(AUTHORITY_GENERATION + 1).expect("generation fits")],
            )
            .expect("raise authoritative generation");
    }

    let mut fenced_index = SqliteMemoryStorage::open(&fenced_path).expect("reopen shared storage");
    let mut fenced_recovery = fenced_gap;
    fenced_recovery.has_gap = false;
    fenced_recovery.verified_generation += 1;
    assert_eq!(
        fenced_index.verify_and_clear_gap(fenced_recovery),
        Err(VectorIndexError::Forgotten)
    );
    drop(fenced_index);
    remove_db_files(&fenced_path);

    // A document from another permission epoch must also prevent recovery.
    let wrong_epoch_path = unique_db_path("watermark-wrong-epoch");
    let mut wrong_epoch_index = open_seeded(&wrong_epoch_path);
    let mut wrong_epoch_gap = watermark();
    wrong_epoch_gap.has_gap = true;
    wrong_epoch_index
        .set_watermark(wrong_epoch_gap.clone())
        .expect("record wrong-epoch partition gap");

    let mut wrong_epoch_doc = document(
        "memory-wrong-epoch",
        vec![scope("tenant-a")],
        vec![1.0, 0.0],
        10,
    );
    wrong_epoch_doc.permission_epoch = wrong_epoch_gap.permission_epoch + 1;
    wrong_epoch_index
        .upsert_document("partition-a", &wrong_epoch_doc)
        .expect("insert wrong-epoch document");

    let mut wrong_epoch_recovery = wrong_epoch_gap;
    wrong_epoch_recovery.has_gap = false;
    wrong_epoch_recovery.verified_generation += 1;
    assert_eq!(
        wrong_epoch_index.verify_and_clear_gap(wrong_epoch_recovery),
        Err(VectorIndexError::PermissionEpochMismatch)
    );

    drop(wrong_epoch_index);
    remove_db_files(&wrong_epoch_path);
}

#[test]
fn vector_index_gap_recovery_rejects_document_fence_lag() {
    let mut index = shared_storage();

    let mut gap_watermark = watermark();
    gap_watermark.has_gap = true;
    index
        .set_watermark(gap_watermark.clone())
        .expect("record index gap");

    let mut doc = document(
        "memory-fence-lag",
        vec![scope("tenant-a")],
        vec![1.0, 0.0],
        10,
    );
    doc.forget_fence_cursor = gap_watermark.applied_fence_cursor + 1;
    index
        .upsert_document("partition-a", &doc)
        .expect("insert document with an unapplied fence cursor");

    let mut recovered = gap_watermark;
    recovered.has_gap = false;
    recovered.verified_generation += 1;

    assert_eq!(
        index.verify_and_clear_gap(recovered),
        Err(VectorIndexError::FenceLag)
    );
    assert!(
        index
            .load_watermark("partition-a")
            .expect("load watermark")
            .expect("watermark exists")
            .has_gap
    );
}

#[test]
fn vector_index_search_excludes_documents_above_required_fence_cursor() {
    let mut index = shared_storage();
    index.set_watermark(watermark()).expect("set watermark");

    let mut doc = document(
        "memory-fence-cursor-ahead",
        vec![scope("tenant-a")],
        vec![1.0, 0.0],
        10,
    );
    doc.forget_fence_cursor = 101;
    index
        .upsert_document("partition-a", &doc)
        .expect("insert document with a future forget fence cursor");

    let search = query(vec![scope("tenant-a")], vec![1.0, 0.0], 10);
    assert!(doc.canonical_cursor <= search.required_commit_cursor);
    assert!(doc.forget_fence_cursor > search.required_fence_cursor);
    assert!(index.search(&search).expect("search succeeds").is_empty());
}

#[test]
fn vector_index_stale_document_cannot_overwrite_newer_version() {
    let path = unique_db_path("stale-document");
    let mut index = open_seeded(&path);

    index.set_watermark(watermark()).expect("set watermark");

    let newer = document("memory-a", vec![scope("tenant-a")], vec![1.0, 0.0], 50);
    index
        .upsert_document("partition-a", &newer)
        .expect("insert newer document");

    let stale = document("memory-a", vec![scope("tenant-a")], vec![0.0, 1.0], 49);

    assert_eq!(
        index.upsert_document("partition-a", &stale),
        Err(VectorIndexError::CommitLag)
    );

    drop(index);
    remove_db_files(&path);
}

/// Fixtures a persisted projection whose generation is `projection` while the
/// authority watermark is `authority`.
fn persisted_projection(path: &PathBuf, projection: u64, authority: u64) -> SqliteMemoryStorage {
    let storage = SqliteMemoryStorage::open(path).expect("open shared storage");
    {
        let connection = Connection::open(path).expect("open fixture connection");
        connection
            .execute(
                "INSERT INTO vector_watermarks (
                    partition_id, applied_through, applied_fence_cursor,
                    permission_epoch, verified_generation, has_gap
                 ) VALUES ('partition-a', 100, 100, 7, ?1, 0)",
                rusqlite::params![i64::try_from(projection).expect("projection fits")],
            )
            .expect("insert projection watermark");
        connection
            .execute(
                "UPDATE canonical_authority_watermarks
                 SET max_d_fence_generation = ?1
                 WHERE singleton = 1",
                rusqlite::params![i64::try_from(authority).expect("authority fits")],
            )
            .expect("set authoritative generation");
    }
    storage
}

#[test]
fn vector_projection_ahead_of_authority_fails_closed() {
    let path = unique_db_path("projection-ahead-of-authority");
    let index = persisted_projection(&path, 3, 2);

    assert_eq!(
        index.search(&query(vec![scope("tenant-a")], vec![1.0, 0.0], 10)),
        Err(VectorIndexError::ProjectionAheadOfAuthority {
            partition_id: "partition-a".to_owned(),
            projection_generation: 3,
            authority_generation: 2,
        }),
        "a vector projection must never lead the authoritative fence generation"
    );

    remove_db_files(&path);
}

#[test]
fn vector_projection_equal_to_authority_is_served() {
    let path = unique_db_path("projection-equal-authority");
    let index = persisted_projection(&path, 2, 2);

    let mut search = query(vec![scope("tenant-a")], vec![1.0, 0.0], 10);
    search.required_verified_generation = 2;

    assert!(
        index.search(&search).is_ok(),
        "a projection that matches the authoritative generation must be served"
    );

    remove_db_files(&path);
}
