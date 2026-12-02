//! RT-05 (replay half): evidence issued for one principal / tenant / scope can
//! never be replayed against another, and a cursor hit never short-circuits the
//! identity checks.

use memory_authorization::forget_fence::FenceOperation;
use memory_authorization::{
    issue_for_test as issue_authorization_for_test, AuthorizationEvidence, AuthorizationOperation,
    PermissionEpoch,
};
use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_runtime::{
    issue_commit_for_test, issue_fence_for_test, CommitEvidence, EvidenceVerificationError,
    ForgetFenceEvidence, VerifiedReadAuthority,
};

const EPOCH: u64 = 7;
const FENCE: u64 = 20;
const COMMIT: u64 = 100;

fn scope(id: &str) -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new(id).expect("valid scope id"),
        scope_kind: ScopeKind::User,
        namespace_key: "user".to_owned(),
    }
}

fn authorization(principal: &str, tenant: &str, scope_id: &str) -> AuthorizationEvidence {
    issue_authorization_for_test(
        principal,
        tenant,
        vec![scope(scope_id)],
        AuthorizationOperation::MemoryWriteVersion,
        PermissionEpoch::new(EPOCH),
    )
    .expect("valid authorization evidence")
}

fn fence() -> ForgetFenceEvidence {
    issue_fence_for_test(
        memory_authorization::AuthorizationResourceRef::new("memory-a").expect("valid resource"),
        FenceOperation::Write,
        PermissionEpoch::new(EPOCH),
        FENCE,
    )
    .expect("valid fence evidence")
}

fn commit(principal: &str, tenant: &str, scope_id: &str, canonical_cursor: u64) -> CommitEvidence {
    issue_commit_for_test(
        "memory-a",
        "version-a",
        "idempotency-a",
        principal,
        tenant,
        vec![scope(scope_id)],
        AuthorizationOperation::MemoryWriteVersion,
        PermissionEpoch::new(EPOCH),
        FENCE,
        canonical_cursor,
    )
    .expect("valid commit evidence")
}

#[test]
fn a_consistent_triple_is_accepted() {
    let authority = VerifiedReadAuthority::verify(
        &authorization("alice", "tenant-a", "scope-a"),
        &fence(),
        &commit("alice", "tenant-a", "scope-a", COMMIT),
    );

    assert!(
        authority.is_ok(),
        "baseline triple must verify: {authority:?}"
    );
}

#[test]
fn tenant_a_evidence_cannot_read_tenant_b_candidates() {
    let result = VerifiedReadAuthority::verify(
        &authorization("alice", "tenant-a", "scope-a"),
        &fence(),
        &commit("alice", "tenant-b", "scope-a", COMMIT),
    );

    assert_eq!(result, Err(EvidenceVerificationError::TenantMismatch));
    assert!(
        result.is_err(),
        "no partial authority may escape a replayed tenant"
    );
}

#[test]
fn principal_replay_is_rejected() {
    assert_eq!(
        VerifiedReadAuthority::verify(
            &authorization("alice", "tenant-a", "scope-a"),
            &fence(),
            &commit("bob", "tenant-a", "scope-a", COMMIT),
        ),
        Err(EvidenceVerificationError::PrincipalMismatch)
    );
}

#[test]
fn scope_replay_is_rejected() {
    assert_eq!(
        VerifiedReadAuthority::verify(
            &authorization("alice", "tenant-a", "scope-a"),
            &fence(),
            &commit("alice", "tenant-a", "scope-b", COMMIT),
        ),
        Err(EvidenceVerificationError::ScopeMismatch)
    );
}

#[test]
fn matching_fence_and_commit_cursors_do_not_short_circuit_the_scope_check() {
    // Identical epoch, fence cursor and canonical commit cursor: only the scope
    // differs. A "cursor hit means allow" shortcut would accept this.
    let committed_elsewhere = commit("alice", "tenant-a", "scope-b", COMMIT);

    assert_eq!(
        VerifiedReadAuthority::verify(
            &authorization("alice", "tenant-a", "scope-a"),
            &fence(),
            &committed_elsewhere,
        ),
        Err(EvidenceVerificationError::ScopeMismatch)
    );
}
