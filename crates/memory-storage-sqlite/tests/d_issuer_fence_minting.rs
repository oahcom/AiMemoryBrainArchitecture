// §6.4 Entry 1: Storage never mints, increments, reconstructs, substitutes or renumbers D-issued Fence values.

use memory_domain::{Memory, MemoryLifecycle, OpaqueId, ScopeKind, ScopeRef};
use memory_storage::MemoryStorage;
use memory_storage_sqlite::{CanonicalFenceTargetKind, SqliteMemoryStorage};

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

#[test]
fn storage_must_not_mint_fence_sequence_without_d_issued_fence() {
    let mut storage = SqliteMemoryStorage::in_memory().unwrap();
    let scopes = [scope("s1")];

    storage.create_memory(memory(), &scopes).unwrap();

    // No D-issued fence has been supplied or applied.
    let result = storage.forget_memory(&id("m1"), "sha256:local", &scopes);

    assert!(
        result.is_err(),
        "Storage must fail closed instead of minting its own Fence sequence; got {result:?}"
    ); // GREEN-WHEN: require a D-issued authoritative Fence before accepting forget_memory.

    assert!(
        !storage
            .is_canonical_target_fenced(CanonicalFenceTargetKind::Memory, "m1",)
            .unwrap(),
        "A rejected local forget must not create an authoritative D Fence"
    );
}
