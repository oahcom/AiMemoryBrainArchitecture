use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{
    CommitRequest, LexicalSearch, LexicalSearchRequest, MemoryStorage, StorageError,
};
use memory_storage_sqlite::SqliteMemoryStorage;

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope(value: &str) -> ScopeRef {
    ScopeRef {
        scope_id: id(value),
        scope_kind: ScopeKind::Project,
        namespace_key: format!("ns-{value}"),
    }
}

fn storage() -> SqliteMemoryStorage {
    SqliteMemoryStorage::in_memory().unwrap()
}

fn create_memory(db: &mut SqliteMemoryStorage, memory_id: &str, scopes: &[ScopeRef]) {
    db.create_memory(
        Memory {
            memory_id: id(memory_id),
            memory_kind: "note".into(),
            scope_refs: scopes.to_vec(),
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Active,
            retention_class: "standard".into(),
            sensitivity: "normal".into(),
            created_at: "2026-12-01T00:00:00Z".into(),
            updated_at: "2026-12-01T00:00:00Z".into(),
        },
        scopes,
    )
    .unwrap();
}

fn commit_version(
    db: &mut SqliteMemoryStorage,
    memory_id: &str,
    version_id: &str,
    version_number: u64,
    parent_version_id: Option<&str>,
    scopes: &[ScopeRef],
) {
    db.commit_version(
        CommitRequest {
            memory_id: id(memory_id),
            expected_current_version: parent_version_id.map(id),
            new_version: MemoryVersion {
                memory_version_id: id(version_id),
                memory_id: id(memory_id),
                version_number,
                parent_version_id: parent_version_id.map(id),
                created_at: format!("2026-12-01T00:00:{:02}Z", version_number),
                author_kind: "test".into(),
                change_reason: "lexical retrieval integration test".into(),
                claims: vec![],
                entity_refs: vec![],
                relation_refs: vec![],
                source_refs: vec![],
                provenance_refs: vec![],
                content_digest: format!("digest-{version_id}"),
                schema_version: "1".into(),
            },
            idempotency_key: format!("commit-{version_id}"),
            request_digest: format!("request-{version_id}"),
        },
        scopes,
    )
    .unwrap();
}

fn index(
    db: &mut SqliteMemoryStorage,
    memory_id: &str,
    version_id: &str,
    content: &str,
    scopes: &[ScopeRef],
) {
    db.upsert_fts5_entry(memory_id, version_id, content, scopes)
        .unwrap();
}

fn search(
    db: &SqliteMemoryStorage,
    query: &str,
    scopes: &[ScopeRef],
) -> Result<Vec<memory_storage::LexicalSearchHit>, StorageError> {
    db.search_lexical(
        &LexicalSearchRequest {
            query: query.into(),
            limit: 20,
        },
        scopes,
    )
}

fn create_indexed_memory(
    db: &mut SqliteMemoryStorage,
    memory_id: &str,
    version_id: &str,
    content: &str,
    scopes: &[ScopeRef],
) {
    create_memory(db, memory_id, scopes);
    commit_version(db, memory_id, version_id, 1, None, scopes);
    index(db, memory_id, version_id, content, scopes);
}

#[test]
fn lr_01_real_memory_version_and_fts5_entry_are_searchable() {
    let mut db = storage();
    let scopes = [scope("project-a")];

    create_indexed_memory(
        &mut db,
        "memory-01",
        "version-01",
        "uniquelexicaltoken searchable memory content",
        &scopes,
    );

    let hits = search(&db, "uniquelexicaltoken", &scopes).unwrap();

    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].memory_id, "memory-01");
    assert_eq!(hits[0].version_id, "version-01");
    assert!(hits[0].content_text.contains("uniquelexicaltoken"));
}

#[test]
fn lr_02_nonexistent_term_returns_no_hits() {
    let mut db = storage();
    let scopes = [scope("project-a")];

    create_indexed_memory(
        &mut db,
        "memory-02",
        "version-02",
        "existing searchable memory content",
        &scopes,
    );

    let hits = search(&db, "termthatdoesnotexistanywhere", &scopes).unwrap();

    assert!(hits.is_empty());
}

#[test]
fn lr_03_forgotten_memory_is_never_returned() {
    let mut db = storage();
    let scopes = [scope("project-a")];

    create_indexed_memory(
        &mut db,
        "memory-03",
        "version-03",
        "forgetprotected uniquelexicaltoken",
        &scopes,
    );

    db.forget_memory(&id("memory-03"), "forget-reason-digest-03", &scopes)
        .unwrap();

    let hits = search(&db, "forgetprotected", &scopes).unwrap();

    assert!(hits.is_empty());
}

#[test]
fn lr_04_results_from_another_scope_are_not_disclosed() {
    let mut db = storage();
    let owner_scope = [scope("project-owner")];
    let other_scope = [scope("project-other")];

    create_indexed_memory(
        &mut db,
        "memory-04",
        "version-04",
        "scopeisolated secretcontent",
        &owner_scope,
    );

    let hits = search(&db, "scopeisolated", &other_scope).unwrap();

    assert!(hits.is_empty());
}

#[test]
fn lr_05_only_the_current_version_is_returned_after_replacement() {
    let mut db = storage();
    let scopes = [scope("project-a")];

    create_memory(&mut db, "memory-05", &scopes);

    commit_version(&mut db, "memory-05", "version-05-old", 1, None, &scopes);

    index(
        &mut db,
        "memory-05",
        "version-05-old",
        "replacementtoken historicalversioncontent",
        &scopes,
    );

    commit_version(
        &mut db,
        "memory-05",
        "version-05-current",
        2,
        Some("version-05-old"),
        &scopes,
    );

    index(
        &mut db,
        "memory-05",
        "version-05-current",
        "replacementtoken currentversioncontent",
        &scopes,
    );

    let hits = search(&db, "replacementtoken", &scopes).unwrap();

    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].memory_id, "memory-05");
    assert_eq!(hits[0].version_id, "version-05-current");
    assert!(hits[0].content_text.contains("currentversioncontent"));
    assert!(!hits[0].content_text.contains("historicalversioncontent"));
}

#[test]
fn lr_06_empty_query_returns_invalid_schema() {
    let db = storage();
    let scopes = [scope("project-a")];

    let result = search(&db, "", &scopes);

    assert_eq!(result, Err(StorageError::InvalidSchema));
}

#[test]
fn lr_07_malformed_fts5_expression_returns_invalid_schema() {
    let mut db = storage();
    let scopes = [scope("project-a")];

    create_indexed_memory(
        &mut db,
        "memory-07",
        "version-07",
        "valid searchable content",
        &scopes,
    );

    let result = search(&db, "\"unterminated", &scopes);

    assert_eq!(result, Err(StorageError::InvalidSchema));
}

#[test]
fn lr_08_empty_scope_returns_invalid_schema() {
    let db = storage();

    let result = search(&db, "anysearchterm", &[]);

    assert_eq!(result, Err(StorageError::InvalidSchema));
}
