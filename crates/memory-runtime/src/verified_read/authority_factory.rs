use super::{
    private, validate_principal, validate_scopes, AuthorityKnowledge, AuthorityProvider,
    AuthorityProviderError, CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch,
    ResolvedPrincipal, VerifiedAuthorityStamp, VerifiedIndexGeneration, VerifiedReadAuthority,
    VerifiedReadError, VerifiedReadRequest,
};
use std::collections::BTreeSet;

/// A failure returned by a trusted composition-root authority port.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AuthorityPortError {
    /// The authoritative system cannot establish the requested fact.
    Unknown,
    /// The authoritative system could not be reached or queried.
    Unavailable,
    /// The returned data is malformed or internally inconsistent.
    Invalid,
}

pub type AuthorityPortResult<T> = Result<T, AuthorityPortError>;

/// The authorization facts issued together for one principal snapshot.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationSnapshot {
    pub scopes: BTreeSet<String>,
    pub permission_epoch: PermissionEpoch,
}

/// Resolves the presented principal against the authoritative identity system.
///
/// Implementations belong to the trusted application composition root.
pub trait IdentityResolver {
    fn resolve(&self, presented: &ResolvedPrincipal) -> AuthorityPortResult<ResolvedPrincipal>;
}

/// Obtains scopes and permission epoch atomically from the authorization system.
pub trait AuthorizationAuthority {
    fn authorization_for(
        &self,
        principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<AuthorizationSnapshot>;
}

/// Obtains the current forget-fence cursor for the resolved principal.
pub trait ForgetFenceAuthority {
    fn current_fence(
        &self,
        principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<ForgetFenceCursor>;
}

/// Obtains the current canonical commit cursor for the resolved principal.
pub trait CanonicalCommitAuthority {
    fn current_commit(
        &self,
        principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<CanonicalCommitCursor>;
}

/// Obtains the verified index generation for the complete authority snapshot.
///
/// Implementations must not return a cached/default generation when the
/// generation corresponding to the supplied snapshot cannot be established.
pub trait VerifiedIndexAuthority {
    fn verified_generation(
        &self,
        principal: &ResolvedPrincipal,
        permission_epoch: PermissionEpoch,
        fence_cursor: ForgetFenceCursor,
        commit_cursor: CanonicalCommitCursor,
    ) -> AuthorityPortResult<VerifiedIndexGeneration>;
}

/// Builds provider-issued verified-read authority from trusted runtime ports.
///
/// The factory does not accept caller-supplied stamps or preassembled authority.
/// It queries every port, creates the private stamp internally, and routes that
/// stamp through `VerifiedReadAuthority::from_provider`.
pub struct VerifiedReadAuthorityFactory<'a> {
    identity: &'a dyn IdentityResolver,
    authorization: &'a dyn AuthorizationAuthority,
    forget_fence: &'a dyn ForgetFenceAuthority,
    canonical_commit: &'a dyn CanonicalCommitAuthority,
    verified_index: &'a dyn VerifiedIndexAuthority,
}

impl<'a> VerifiedReadAuthorityFactory<'a> {
    pub fn new(
        identity: &'a dyn IdentityResolver,
        authorization: &'a dyn AuthorizationAuthority,
        forget_fence: &'a dyn ForgetFenceAuthority,
        canonical_commit: &'a dyn CanonicalCommitAuthority,
        verified_index: &'a dyn VerifiedIndexAuthority,
    ) -> Self {
        Self {
            identity,
            authorization,
            forget_fence,
            canonical_commit,
            verified_index,
        }
    }

    /// Obtains a complete authority snapshot.
    ///
    /// No authority is returned if any port is unknown, unavailable, invalid,
    /// or inconsistent with the requested six-dimensional snapshot.
    pub fn build(
        &self,
        request: &VerifiedReadRequest,
    ) -> Result<VerifiedReadAuthority, VerifiedReadError> {
        let provider = FactoryProvider { factory: self };

        let authority = VerifiedReadAuthority::from_provider(&provider, request)?;

        // from_provider validates the stamp's completeness and its principal
        // and scope syntax. These checks bind the issued snapshot to this
        // request rather than merely accepting a complete but unrelated stamp.
        if authority.principal.as_ref() != Some(&request.principal) {
            return Err(VerifiedReadError::PrincipalMismatch);
        }

        let authoritative_scopes = authority
            .scopes
            .as_ref()
            .ok_or(VerifiedReadError::MissingScopes)?;

        if !request.scopes.is_subset(authoritative_scopes) {
            return Err(VerifiedReadError::ScopeNotAuthorized);
        }

        if authority.permission_epoch != Some(request.permission_epoch) {
            return Err(VerifiedReadError::PermissionEpochMismatch);
        }
        if authority.fence_cursor != Some(request.fence_cursor) {
            return Err(VerifiedReadError::FenceCursorMismatch);
        }
        if authority.commit_cursor != Some(request.commit_cursor) {
            return Err(VerifiedReadError::CommitCursorMismatch);
        }
        if authority.index_generation != Some(request.index_generation) {
            return Err(VerifiedReadError::IndexGenerationMismatch);
        }

        Ok(authority)
    }

    /// Issues a verified authority snapshot directly for a transport-authenticated
    /// principal and required scopes, without requiring the caller to pre-supply
    /// cursors or generations.
    ///
    /// Runs the full five-port assembly with assembly-window drift recheck and
    /// validates that `required_scopes` is a subset of the authoritative scopes.
    pub fn issue_for_principal(
        &self,
        principal: &ResolvedPrincipal,
        required_scopes: &BTreeSet<String>,
    ) -> Result<VerifiedReadAuthority, VerifiedReadError> {
        validate_principal(principal)?;
        validate_scopes(required_scopes)?;

        let probe_request = VerifiedReadRequest::new(
            principal.clone(),
            required_scopes.clone(),
            PermissionEpoch::new(0),
            ForgetFenceCursor::new(0),
            CanonicalCommitCursor::new(0),
            VerifiedIndexGeneration(0),
        );
        let provider = FactoryProvider { factory: self };
        let authority = VerifiedReadAuthority::from_provider(&provider, &probe_request)?;

        if authority.principal.as_ref() != Some(principal) {
            return Err(VerifiedReadError::PrincipalMismatch);
        }

        let authoritative_scopes = authority
            .scopes
            .as_ref()
            .ok_or(VerifiedReadError::MissingScopes)?;

        if !required_scopes.is_subset(authoritative_scopes) {
            return Err(VerifiedReadError::ScopeNotAuthorized);
        }

        Ok(authority)
    }

    /// Re-verifies all five authority dimensions (identity, authorization scopes
    /// & permission epoch, forget-fence cursor, canonical commit cursor, and
    /// verified index generation) right before emitting results to callers.
    /// Fails closed if any dimension drifted, disappeared, or became unavailable.
    pub fn recheck_before_emit(
        &self,
        authority: &VerifiedReadAuthority,
    ) -> Result<(), VerifiedReadError> {
        if authority.knowledge != AuthorityKnowledge::Known {
            return Err(VerifiedReadError::UnknownAuthority);
        }

        let principal = authority
            .principal
            .as_ref()
            .ok_or(VerifiedReadError::MissingPrincipal)?;
        let scopes = authority
            .scopes
            .as_ref()
            .ok_or(VerifiedReadError::MissingScopes)?;
        let permission_epoch = authority
            .permission_epoch
            .ok_or(VerifiedReadError::MissingPermissionEpoch)?;
        let fence_cursor = authority
            .fence_cursor
            .ok_or(VerifiedReadError::MissingFenceCursor)?;
        let commit_cursor = authority
            .commit_cursor
            .ok_or(VerifiedReadError::MissingCommitCursor)?;
        let index_generation = authority
            .index_generation
            .ok_or(VerifiedReadError::MissingIndexGeneration)?;

        let expected_auth = AuthorizationSnapshot {
            scopes: scopes.clone(),
            permission_epoch,
        };

        match self.verify_authority_unchanged(
            principal,
            &expected_auth,
            fence_cursor,
            commit_cursor,
            index_generation,
        ) {
            Ok(()) => Ok(()),
            Err(AuthorityProviderError::Unknown) => Err(VerifiedReadError::UnknownAuthority),
            Err(error) => Err(VerifiedReadError::AuthorityProvider(error)),
        }
    }

    fn verify_authority_unchanged(
        &self,
        expected_identity: &ResolvedPrincipal,
        expected_authorization: &AuthorizationSnapshot,
        expected_fence: ForgetFenceCursor,
        expected_commit: CanonicalCommitCursor,
        expected_generation: VerifiedIndexGeneration,
    ) -> Result<(), AuthorityProviderError> {
        let rechecked_identity = match self.identity.resolve(expected_identity) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Err(AuthorityProviderError::Unknown),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        if rechecked_identity.principal_id.trim().is_empty()
            || rechecked_identity.tenant_id.trim().is_empty()
        {
            return Err(AuthorityProviderError::InvalidSnapshot);
        }
        if &rechecked_identity != expected_identity {
            return Err(AuthorityProviderError::SnapshotDrifted);
        }

        let rechecked_auth = match self.authorization.authorization_for(expected_identity) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Err(AuthorityProviderError::Unknown),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        if rechecked_auth.scopes.is_empty()
            || rechecked_auth
                .scopes
                .iter()
                .any(|scope| scope.trim().is_empty())
            || rechecked_auth.permission_epoch.value() == 0
        {
            return Err(AuthorityProviderError::InvalidSnapshot);
        }
        if rechecked_auth.permission_epoch != expected_authorization.permission_epoch
            || rechecked_auth.scopes != expected_authorization.scopes
        {
            return Err(AuthorityProviderError::SnapshotDrifted);
        }

        let rechecked_fence = match self.forget_fence.current_fence(expected_identity) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Err(AuthorityProviderError::Unknown),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        if rechecked_fence != expected_fence {
            return Err(AuthorityProviderError::SnapshotDrifted);
        }

        let rechecked_commit = match self.canonical_commit.current_commit(expected_identity) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Err(AuthorityProviderError::Unknown),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        if rechecked_commit != expected_commit {
            return Err(AuthorityProviderError::SnapshotDrifted);
        }

        let rechecked_generation = match self.verified_index.verified_generation(
            expected_identity,
            expected_authorization.permission_epoch,
            expected_fence,
            expected_commit,
        ) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Err(AuthorityProviderError::Unknown),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        if rechecked_generation.0 == 0 {
            return Err(AuthorityProviderError::InvalidSnapshot);
        }
        if rechecked_generation != expected_generation {
            return Err(AuthorityProviderError::SnapshotDrifted);
        }

        Ok(())
    }
}

/// This provider is deliberately private to the runtime module tree.
///
/// Its sealed implementation is the only production bridge from external
/// authority ports to the private VerifiedAuthorityStamp.
struct FactoryProvider<'a, 'b> {
    factory: &'a VerifiedReadAuthorityFactory<'b>,
}

impl private::Sealed for FactoryProvider<'_, '_> {}

impl AuthorityProvider for FactoryProvider<'_, '_> {
    fn issue_snapshot(
        &self,
        request: &VerifiedReadRequest,
    ) -> Result<VerifiedAuthorityStamp, AuthorityProviderError> {
        let identity = match self.factory.identity.resolve(&request.principal) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Ok(unknown_stamp()),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        if identity.principal_id.trim().is_empty() || identity.tenant_id.trim().is_empty() {
            return Err(AuthorityProviderError::InvalidSnapshot);
        }

        let authorization = match self.factory.authorization.authorization_for(&identity) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Ok(unknown_stamp()),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        if authorization.scopes.is_empty()
            || authorization
                .scopes
                .iter()
                .any(|scope| scope.trim().is_empty())
            || authorization.permission_epoch.value() == 0
        {
            return Err(AuthorityProviderError::InvalidSnapshot);
        }

        let fence_cursor = match self.factory.forget_fence.current_fence(&identity) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Ok(unknown_stamp()),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        let commit_cursor = match self.factory.canonical_commit.current_commit(&identity) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Ok(unknown_stamp()),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        let index_generation = match self.factory.verified_index.verified_generation(
            &identity,
            authorization.permission_epoch,
            fence_cursor,
            commit_cursor,
        ) {
            Ok(value) => value,
            Err(AuthorityPortError::Unknown) => return Ok(unknown_stamp()),
            Err(AuthorityPortError::Unavailable) => {
                return Err(AuthorityProviderError::Unavailable);
            }
            Err(AuthorityPortError::Invalid) => {
                return Err(AuthorityProviderError::InvalidSnapshot);
            }
        };

        if index_generation.0 == 0 {
            return Err(AuthorityProviderError::InvalidSnapshot);
        }

        // Assembly-window TOCTOU fence: confirm all five authority dimensions
        // did not drift while assembling the snapshot.
        match self.factory.verify_authority_unchanged(
            &identity,
            &authorization,
            fence_cursor,
            commit_cursor,
            index_generation,
        ) {
            Ok(()) => {}
            Err(AuthorityProviderError::Unknown) => return Ok(unknown_stamp()),
            Err(error) => return Err(error),
        }

        Ok(VerifiedAuthorityStamp {
            knowledge: AuthorityKnowledge::Known,
            principal: Some(identity),
            scopes: Some(authorization.scopes),
            permission_epoch: Some(authorization.permission_epoch),
            fence_cursor: Some(fence_cursor),
            commit_cursor: Some(commit_cursor),
            index_generation: Some(index_generation),
        })
    }
}

fn unknown_stamp() -> VerifiedAuthorityStamp {
    VerifiedAuthorityStamp {
        knowledge: AuthorityKnowledge::Unknown,
        principal: None,
        scopes: None,
        permission_epoch: None,
        fence_cursor: None,
        commit_cursor: None,
        index_generation: None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Clone, Copy, Debug, Eq, PartialEq)]
    enum Port {
        Identity,
        Authorization,
        ForgetFence,
        CanonicalCommit,
        VerifiedIndex,
    }

    struct MockPorts {
        failure: Option<(Port, AuthorityPortError)>,
        principal: ResolvedPrincipal,
        authorization: AuthorizationSnapshot,
        fence: ForgetFenceCursor,
        commit: CanonicalCommitCursor,
        generation: VerifiedIndexGeneration,
    }

    impl MockPorts {
        fn healthy() -> Self {
            Self {
                failure: None,
                principal: ResolvedPrincipal::new("alice", "tenant-a").unwrap(),
                authorization: AuthorizationSnapshot {
                    scopes: BTreeSet::from(["memory:read".to_owned()]),
                    permission_epoch: PermissionEpoch::new(7),
                },
                fence: ForgetFenceCursor::new(20),
                commit: CanonicalCommitCursor::new(100),
                generation: VerifiedIndexGeneration(3),
            }
        }

        fn check(&self, port: Port) -> AuthorityPortResult<()> {
            match self.failure {
                Some((failed_port, error)) if failed_port == port => Err(error),
                _ => Ok(()),
            }
        }

        fn factory(&self) -> VerifiedReadAuthorityFactory<'_> {
            VerifiedReadAuthorityFactory::new(self, self, self, self, self)
        }

        fn request(&self) -> VerifiedReadRequest {
            self.request_for(&self.principal)
        }

        fn request_for(&self, principal: &ResolvedPrincipal) -> VerifiedReadRequest {
            VerifiedReadRequest::new(
                principal.clone(),
                self.authorization.scopes.clone(),
                self.authorization.permission_epoch,
                self.fence,
                self.commit,
                self.generation,
            )
        }
    }

    impl IdentityResolver for MockPorts {
        fn resolve(
            &self,
            _presented: &ResolvedPrincipal,
        ) -> AuthorityPortResult<ResolvedPrincipal> {
            self.check(Port::Identity)?;
            Ok(self.principal.clone())
        }
    }

    impl AuthorizationAuthority for MockPorts {
        fn authorization_for(
            &self,
            _principal: &ResolvedPrincipal,
        ) -> AuthorityPortResult<AuthorizationSnapshot> {
            self.check(Port::Authorization)?;
            Ok(self.authorization.clone())
        }
    }

    impl ForgetFenceAuthority for MockPorts {
        fn current_fence(
            &self,
            _principal: &ResolvedPrincipal,
        ) -> AuthorityPortResult<ForgetFenceCursor> {
            self.check(Port::ForgetFence)?;
            Ok(self.fence)
        }
    }

    impl CanonicalCommitAuthority for MockPorts {
        fn current_commit(
            &self,
            _principal: &ResolvedPrincipal,
        ) -> AuthorityPortResult<CanonicalCommitCursor> {
            self.check(Port::CanonicalCommit)?;
            Ok(self.commit)
        }
    }

    impl VerifiedIndexAuthority for MockPorts {
        fn verified_generation(
            &self,
            _principal: &ResolvedPrincipal,
            _permission_epoch: PermissionEpoch,
            _fence_cursor: ForgetFenceCursor,
            _commit_cursor: CanonicalCommitCursor,
        ) -> AuthorityPortResult<VerifiedIndexGeneration> {
            self.check(Port::VerifiedIndex)?;
            Ok(self.generation)
        }
    }

    #[test]
    fn factory_builds_authority_matching_all_six_request_dimensions() {
        let ports = MockPorts::healthy();
        let request = ports.request();

        let authority = ports.factory().build(&request).unwrap();

        assert_eq!(authority.knowledge, AuthorityKnowledge::Known);
        assert_eq!(authority.principal.as_ref(), Some(&request.principal));
        assert_eq!(authority.scopes.as_ref(), Some(&request.scopes));
        assert_eq!(authority.permission_epoch, Some(request.permission_epoch));
        assert_eq!(authority.fence_cursor, Some(request.fence_cursor));
        assert_eq!(authority.commit_cursor, Some(request.commit_cursor));
        assert_eq!(authority.index_generation, Some(request.index_generation));
    }

    #[test]
    fn every_unknown_port_fails_as_unknown_authority() {
        let ports_to_fail = [
            Port::Identity,
            Port::Authorization,
            Port::ForgetFence,
            Port::CanonicalCommit,
            Port::VerifiedIndex,
        ];

        for port in ports_to_fail {
            let mut ports = MockPorts::healthy();
            ports.failure = Some((port, AuthorityPortError::Unknown));

            let result = ports.factory().build(&ports.request());

            assert_eq!(
                result,
                Err(VerifiedReadError::UnknownAuthority),
                "unknown result from {port:?} must fail closed"
            );
        }
    }

    #[test]
    fn every_unavailable_port_fails_without_authority() {
        let ports_to_fail = [
            Port::Identity,
            Port::Authorization,
            Port::ForgetFence,
            Port::CanonicalCommit,
            Port::VerifiedIndex,
        ];

        for port in ports_to_fail {
            let mut ports = MockPorts::healthy();
            ports.failure = Some((port, AuthorityPortError::Unavailable));

            let result = ports.factory().build(&ports.request());

            assert_eq!(
                result,
                Err(VerifiedReadError::AuthorityProvider(
                    AuthorityProviderError::Unavailable
                )),
                "unavailable result from {port:?} must not produce authority"
            );
        }
    }

    #[test]
    fn invalid_port_result_fails_without_authority() {
        let ports_to_fail = [
            Port::Identity,
            Port::Authorization,
            Port::ForgetFence,
            Port::CanonicalCommit,
            Port::VerifiedIndex,
        ];

        for port in ports_to_fail {
            let mut ports = MockPorts::healthy();
            ports.failure = Some((port, AuthorityPortError::Invalid));

            let result = ports.factory().build(&ports.request());

            assert_eq!(
                result,
                Err(VerifiedReadError::AuthorityProvider(
                    AuthorityProviderError::InvalidSnapshot
                )),
                "invalid result from {port:?} must not produce authority"
            );
        }
    }

    #[test]
    fn empty_authorization_scopes_fail_closed() {
        let mut ports = MockPorts::healthy();
        ports.authorization.scopes.clear();

        assert_eq!(
            ports.factory().build(&ports.request()),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::InvalidSnapshot
            ))
        );
    }

    #[test]
    fn principal_mismatch_fails_without_authority() {
        let mut ports = MockPorts::healthy();

        // The request carries the original caller identity.
        let request_principal = ResolvedPrincipal::new("alice", "tenant-a").unwrap();

        // The authoritative identity resolver resolves a different principal.
        ports.principal = ResolvedPrincipal::new("mallory", "tenant-a").unwrap();

        let request = ports.request_for(&request_principal);

        assert_eq!(
            ports.factory().build(&request),
            Err(VerifiedReadError::PrincipalMismatch)
        );
    }

    #[test]
    fn requested_scope_outside_authoritative_scope_fails_closed() {
        let ports = MockPorts::healthy();
        let mut request = ports.request();
        request.scopes.insert("memory:admin".to_owned());

        assert_eq!(
            ports.factory().build(&request),
            Err(VerifiedReadError::ScopeNotAuthorized)
        );
    }

    #[test]
    fn zero_index_generation_fails_closed() {
        let mut ports = MockPorts::healthy();
        ports.generation = VerifiedIndexGeneration(0);

        assert_eq!(
            ports.factory().build(&ports.request()),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::InvalidSnapshot
            ))
        );
    }

    type IndexQueryHook = Box<dyn Fn(&DriftingPorts)>;

    struct DriftingPorts {
        principal: std::cell::RefCell<ResolvedPrincipal>,
        authorization: std::cell::RefCell<AuthorizationSnapshot>,
        fence: std::cell::Cell<ForgetFenceCursor>,
        commit: std::cell::Cell<CanonicalCommitCursor>,
        generation: std::cell::Cell<VerifiedIndexGeneration>,
        revoked: std::cell::Cell<bool>,
        on_index_query: Option<IndexQueryHook>,
    }

    impl DriftingPorts {
        fn new(on_index_query: Option<IndexQueryHook>) -> Self {
            Self {
                principal: std::cell::RefCell::new(
                    ResolvedPrincipal::new("alice", "tenant-a").unwrap(),
                ),
                authorization: std::cell::RefCell::new(AuthorizationSnapshot {
                    scopes: BTreeSet::from(["memory:read".to_owned()]),
                    permission_epoch: PermissionEpoch::new(7),
                }),
                fence: std::cell::Cell::new(ForgetFenceCursor::new(20)),
                commit: std::cell::Cell::new(CanonicalCommitCursor::new(100)),
                generation: std::cell::Cell::new(VerifiedIndexGeneration(3)),
                revoked: std::cell::Cell::new(false),
                on_index_query,
            }
        }

        fn factory(&self) -> VerifiedReadAuthorityFactory<'_> {
            VerifiedReadAuthorityFactory::new(self, self, self, self, self)
        }

        fn request(&self) -> VerifiedReadRequest {
            VerifiedReadRequest::new(
                self.principal.borrow().clone(),
                self.authorization.borrow().scopes.clone(),
                self.authorization.borrow().permission_epoch,
                self.fence.get(),
                self.commit.get(),
                self.generation.get(),
            )
        }
    }

    impl IdentityResolver for DriftingPorts {
        fn resolve(
            &self,
            _presented: &ResolvedPrincipal,
        ) -> AuthorityPortResult<ResolvedPrincipal> {
            if self.revoked.get() {
                return Err(AuthorityPortError::Unknown);
            }
            Ok(self.principal.borrow().clone())
        }
    }

    impl AuthorizationAuthority for DriftingPorts {
        fn authorization_for(
            &self,
            _principal: &ResolvedPrincipal,
        ) -> AuthorityPortResult<AuthorizationSnapshot> {
            Ok(self.authorization.borrow().clone())
        }
    }

    impl ForgetFenceAuthority for DriftingPorts {
        fn current_fence(
            &self,
            _principal: &ResolvedPrincipal,
        ) -> AuthorityPortResult<ForgetFenceCursor> {
            Ok(self.fence.get())
        }
    }

    impl CanonicalCommitAuthority for DriftingPorts {
        fn current_commit(
            &self,
            _principal: &ResolvedPrincipal,
        ) -> AuthorityPortResult<CanonicalCommitCursor> {
            Ok(self.commit.get())
        }
    }

    impl VerifiedIndexAuthority for DriftingPorts {
        fn verified_generation(
            &self,
            _principal: &ResolvedPrincipal,
            _permission_epoch: PermissionEpoch,
            _fence_cursor: ForgetFenceCursor,
            _commit_cursor: CanonicalCommitCursor,
        ) -> AuthorityPortResult<VerifiedIndexGeneration> {
            if let Some(hook) = &self.on_index_query {
                hook(self);
            }
            Ok(self.generation.get())
        }
    }

    #[test]
    fn assembly_window_permission_epoch_drift_fails_closed() {
        let ports = DriftingPorts::new(Some(Box::new(|p| {
            p.authorization.borrow_mut().permission_epoch = PermissionEpoch::new(8);
        })));
        let request = ports.request();

        assert_eq!(
            ports.factory().build(&request),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );
    }

    #[test]
    fn assembly_window_forget_fence_drift_fails_closed() {
        let ports = DriftingPorts::new(Some(Box::new(|p| {
            p.fence.set(ForgetFenceCursor::new(21));
        })));
        let request = ports.request();

        assert_eq!(
            ports.factory().build(&request),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );
    }

    #[test]
    fn assembly_window_scope_shrink_fails_closed() {
        let ports = DriftingPorts::new(Some(Box::new(|p| {
            p.authorization.borrow_mut().scopes = BTreeSet::from(["memory:other".to_owned()]);
        })));
        let request = ports.request();

        assert_eq!(
            ports.factory().build(&request),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );
    }

    #[test]
    fn assembly_window_identity_revocation_fails_closed() {
        let ports = DriftingPorts::new(Some(Box::new(|p| {
            p.revoked.set(true);
        })));
        let request = ports.request();

        assert_eq!(
            ports.factory().build(&request),
            Err(VerifiedReadError::UnknownAuthority)
        );
    }

    #[test]
    fn issue_for_principal_and_recheck_before_emit_enforce_drift_boundaries() {
        let ports = DriftingPorts::new(None);
        let principal = ResolvedPrincipal::new("alice", "tenant-a").unwrap();
        let required_scopes = BTreeSet::from(["memory:read".to_owned()]);

        let authority = ports
            .factory()
            .issue_for_principal(&principal, &required_scopes)
            .expect("healthy ports should issue authority");

        // Unchanged five-port authority passes emit recheck.
        assert_eq!(ports.factory().recheck_before_emit(&authority), Ok(()));

        // Concurrent canonical commit advancement must fail closed at emit boundary.
        ports.commit.set(CanonicalCommitCursor::new(105));
        assert_eq!(
            ports.factory().recheck_before_emit(&authority),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );

        // Reset commit and verify index generation drift fails closed.
        ports.commit.set(CanonicalCommitCursor::new(100));
        ports.generation.set(VerifiedIndexGeneration(4));
        assert_eq!(
            ports.factory().recheck_before_emit(&authority),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );
        ports.generation.set(VerifiedIndexGeneration(3));

        // Concurrent forget fence advancement must fail closed at emit boundary.
        ports.fence.set(ForgetFenceCursor::new(21));
        assert_eq!(
            ports.factory().recheck_before_emit(&authority),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );

        // Reset fence and test permission epoch advancement.
        ports.fence.set(ForgetFenceCursor::new(20));
        ports.authorization.borrow_mut().permission_epoch = PermissionEpoch::new(8);
        assert_eq!(
            ports.factory().recheck_before_emit(&authority),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );

        // Identity revocation at emit boundary fails closed as UnknownAuthority.
        ports.authorization.borrow_mut().permission_epoch = PermissionEpoch::new(7);
        ports.revoked.set(true);
        assert_eq!(
            ports.factory().recheck_before_emit(&authority),
            Err(VerifiedReadError::UnknownAuthority)
        );
    }

    #[test]
    fn recheck_before_emit_rejects_principal_mismatch_and_scope_revocation() {
        let ports = DriftingPorts::new(None);
        let principal = ResolvedPrincipal::new("alice", "tenant-a").unwrap();
        let required_scopes = BTreeSet::from(["memory:read".to_owned()]);

        let authority = ports
            .factory()
            .issue_for_principal(&principal, &required_scopes)
            .expect("healthy ports should issue authority");

        // Scope revocation/shrink at emit boundary fails closed.
        ports.authorization.borrow_mut().scopes = BTreeSet::from(["memory:other".to_owned()]);
        assert_eq!(
            ports.factory().recheck_before_emit(&authority),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );

        // Restore scopes and test principal mismatch at emit boundary.
        ports.authorization.borrow_mut().scopes = BTreeSet::from(["memory:read".to_owned()]);
        *ports.principal.borrow_mut() = ResolvedPrincipal::new("mallory", "tenant-a").unwrap();
        assert_eq!(
            ports.factory().recheck_before_emit(&authority),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::SnapshotDrifted
            ))
        );
    }

    #[test]
    fn recheck_before_emit_fails_closed_on_port_errors() {
        let healthy = MockPorts::healthy();
        let authority = healthy
            .factory()
            .build(&healthy.request())
            .expect("healthy ports should build authority");

        let recheck_ports = [Port::Identity, Port::Authorization, Port::ForgetFence];
        let cases = [
            (
                AuthorityPortError::Unknown,
                VerifiedReadError::UnknownAuthority,
            ),
            (
                AuthorityPortError::Unavailable,
                VerifiedReadError::AuthorityProvider(AuthorityProviderError::Unavailable),
            ),
            (
                AuthorityPortError::Invalid,
                VerifiedReadError::AuthorityProvider(AuthorityProviderError::InvalidSnapshot),
            ),
        ];

        for port in recheck_ports {
            for (port_error, expected_error) in cases.iter().cloned() {
                let mut failing = MockPorts::healthy();
                failing.failure = Some((port, port_error));
                assert_eq!(
                    failing.factory().recheck_before_emit(&authority),
                    Err(expected_error),
                    "recheck_before_emit must fail closed for {port:?} error {port_error:?}"
                );
            }
        }
    }

    #[test]
    fn zero_permission_epoch_fails_closed() {
        let mut ports = MockPorts::healthy();
        ports.authorization.permission_epoch = PermissionEpoch::new(0);

        assert_eq!(
            ports.factory().build(&ports.request()),
            Err(VerifiedReadError::AuthorityProvider(
                AuthorityProviderError::InvalidSnapshot
            ))
        );
    }
}
