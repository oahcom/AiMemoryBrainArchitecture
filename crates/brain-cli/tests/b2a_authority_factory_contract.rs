//! Test-only contract fixture for the 2C-B2a authority composition boundary.
//!
//! This is deliberately an integration-test-only in-memory authority.
//! It is NOT a production identity resolver, authorization service,
//! forget-fence authority, canonical-commit authority, or index authority.
//!
//! Production composition must replace these ports with implementations
//! backed by authoritative identity, authorization, D-fence, canonical
//! commit, and verified-index sources. No production code may depend on
//! this fixture.

use memory_runtime::{
    AuthorityPortError, AuthorityPortResult, AuthorizationAuthority,
    AuthorizationSnapshot, CanonicalCommitAuthority, CanonicalCommitCursor,
    ForgetFenceAuthority, ForgetFenceCursor, IdentityResolver, PermissionEpoch,
    ResolvedPrincipal, VerifiedIndexAuthority, VerifiedIndexGeneration,
    VerifiedReadAuthorityFactory, VerifiedReadError, VerifiedReadRequest,
};
use std::collections::BTreeSet;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Port {
    Identity,
    Authorization,
    ForgetFence,
    CanonicalCommit,
    VerifiedIndex,
}

/// In-memory fixture used only by this integration test.
///
/// The fixture intentionally returns fixed test values. It has no connection
/// to transport credentials, persistent identity records, authorization
/// grants, SQLite fence tables, or real index partitions.
struct InMemoryAuthority {
    failure: Option<(Port, AuthorityPortError)>,
}

impl InMemoryAuthority {
    fn healthy() -> Self {
        Self { failure: None }
    }

    fn failing(port: Port, error: AuthorityPortError) -> Self {
        Self {
            failure: Some((port, error)),
        }
    }

    fn result<T>(
        &self,
        port: Port,
        value: T,
    ) -> AuthorityPortResult<T> {
        match self.failure {
            Some((failed_port, error)) if failed_port == port => Err(error),
            _ => Ok(value),
        }
    }

    fn factory(&self) -> VerifiedReadAuthorityFactory<'_> {
        VerifiedReadAuthorityFactory::new(self, self, self, self, self)
    }
}

impl IdentityResolver for InMemoryAuthority {
    fn resolve(
        &self,
        presented: &ResolvedPrincipal,
    ) -> AuthorityPortResult<ResolvedPrincipal> {
        // Test fixture only: echoing the presented identity is not a
        // production identity-resolution operation.
        self.result(Port::Identity, presented.clone())
    }
}

impl AuthorizationAuthority for InMemoryAuthority {
    fn authorization_for(
        &self,
        _principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<AuthorizationSnapshot> {
        self.result(
            Port::Authorization,
            AuthorizationSnapshot {
                scopes: BTreeSet::from(["memory:read".to_owned()]),
                permission_epoch: PermissionEpoch::new(7),
            },
        )
    }
}

impl ForgetFenceAuthority for InMemoryAuthority {
    fn current_fence(
        &self,
        _principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<ForgetFenceCursor> {
        self.result(
            Port::ForgetFence,
            ForgetFenceCursor::new(20),
        )
    }
}

impl CanonicalCommitAuthority for InMemoryAuthority {
    fn current_commit(
        &self,
        _principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<CanonicalCommitCursor> {
        self.result(
            Port::CanonicalCommit,
            CanonicalCommitCursor::new(100),
        )
    }
}

impl VerifiedIndexAuthority for InMemoryAuthority {
    fn verified_generation(
        &self,
        _principal: &ResolvedPrincipal,
        _permission_epoch: PermissionEpoch,
        _fence_cursor: ForgetFenceCursor,
        _commit_cursor: CanonicalCommitCursor,
    ) -> AuthorityPortResult<VerifiedIndexGeneration> {
        self.result(
            Port::VerifiedIndex,
            VerifiedIndexGeneration(3),
        )
    }
}

fn request() -> VerifiedReadRequest {
    VerifiedReadRequest::new(
        ResolvedPrincipal::new("test-principal", "test-tenant")
            .expect("test principal and tenant should be syntactically valid"),
        BTreeSet::from(["memory:read".to_owned()]),
        PermissionEpoch::new(7),
        ForgetFenceCursor::new(20),
        CanonicalCommitCursor::new(100),
        VerifiedIndexGeneration(3),
    )
}

#[test]
fn test_only_in_memory_authority_builds_a_complete_matching_snapshot() {
    let ports = InMemoryAuthority::healthy();
    let request = request();

    let result = ports.factory().build(&request);

    assert!(
        result.is_ok(),
        "all five healthy test ports should produce a matching authority"
    );
}

#[test]
fn every_authority_port_fails_closed_for_unknown_unavailable_and_invalid() {
    let ports = [
        Port::Identity,
        Port::Authorization,
        Port::ForgetFence,
        Port::CanonicalCommit,
        Port::VerifiedIndex,
    ];

    let failures = [
        (
            AuthorityPortError::Unknown,
            Err(VerifiedReadError::UnknownAuthority),
        ),
        (
            AuthorityPortError::Unavailable,
            Err(VerifiedReadError::AuthorityProvider(
                memory_runtime::AuthorityProviderError::Unavailable,
            )),
        ),
        (
            AuthorityPortError::Invalid,
            Err(VerifiedReadError::AuthorityProvider(
                memory_runtime::AuthorityProviderError::InvalidSnapshot,
            )),
        ),
    ];

    for port in ports {
        for (failure, expected) in &failures {
            let authority = InMemoryAuthority::failing(port, *failure);
            let result = authority.factory().build(&request());

            assert_eq!(
                &result, expected,
                "port {port:?} returning {failure:?} must not produce authority"
            );
        }
    }
}
