// §6.4 Entry 1 regression guard: Storage must enforce D-issued Fence values
// across read visibility paths. This test is expected to PASS; it is not
// evidence of a current implementation violation.

use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{CommitRequest, MemoryStorage};
use memory_storage_sqlite::{
    AuthoritativeCanonicalFence, CanonicalFenceTargetKind, SqliteMemoryStorage,
};

fn id(value: &str) -> OpaqueId {
    OpaqueId::new(value).unwrap()
}

fn scope(value: &str) -> ScopeRef {
    ScopeRef {
        scope_id: id(value),
        scope_kind: ScopeKind::User,
        namespace_key: format!("user:{value}"),
    }
}

fn memory() -> Memory {
    Memory {
        memory_id: id("m1"),
        memory_kind: "knowledge".into(),
        scope_refs: vec![scope("s1")],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Candidate,
        retention_class: "default".into(),
        sensitivity: "normal".into(),
        created_at: "now".into(),
        updated_at: "now".into(),
    }
}

fn version_for(memory_id: &str, idv: &str, n: u64, parent: Option<&str>) -> MemoryVersion {
    MemoryVersion {
        memory_version_id: id(idv),
        memory_id: id(memory_id),
        version_number: n,
        parent_version_id: parent.map(id),
        created_at: "now".into(),
        author_kind: "test".into(),
        change_reason: "test".into(),
        claims: vec![],
        entity_refs: vec![],
        relation_refs: vec![],
        source_refs: vec![],
        provenance_refs: vec![],
        content_digest: format!("digest-{idv}"),
        schema_version: "1".into(),
    }
}

fn fence(
    memory_id: &str,
    generation: u64,
    cursor: u64,
    epoch: u64,
    reason_digest: &str,
) -> AuthoritativeCanonicalFence {
    AuthoritativeCanonicalFence {
        target_kind: CanonicalFenceTargetKind::Memory,
        target_id: id(memory_id),
        memory_id: id(memory_id),
        d_fence_generation: generation,
        d_commit_cursor: cursor,
        i_permission_epoch: epoch,
        reason_digest: reason_digest.into(),
    }
}

#[test]
fn d_issued_fence_must_gate_reads() {
    let mut storage = SqliteMemoryStorage::in_memory().unwrap();
    let scopes = [scope("s1")];

    storage.create_memory(memory(), &scopes).unwrap();

    storage
        .commit_version(
            CommitRequest {
                memory_id: id("m1"),
                expected_current_version: None,
                new_version: version_for("m1", "v1", 1, None),
                idempotency_key: "commit-v1".into(),
                request_digest: "sha256:commit-v1".into(),
            },
            &scopes,
        )
        .unwrap();

    storage
        .apply_authoritative_forget_fence(&fence("m1", 2, 2, 1, "sha256:d"), &scopes)
        .unwrap();

    let read = storage.read_memory(&id("m1"), &scopes);

    assert_eq!(
        read,
        Ok(None),
        "A D-issued canonical Fence must prevent read_memory from exposing the fenced memory"
    ); // GREEN-WHEN: already satisfied by authoritative Fence enforcement in read visibility paths.
}
