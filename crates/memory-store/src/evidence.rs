//! Forget-fence and canonical-commit evidence plus the 7-dimension
//! cross-evidence membrane (`BR-02`, `#2181`).
//!
//! Placement: the frozen spec puts `VerifiedReadAuthority::verify` in
//! `memory-runtime`, which declares only `memory-authorization`. Moving it there
//! needs a `memory-runtime -> memory-store` edge that
//! `scripts/ci/crate_layers.json` does not declare, so the membrane lives in the
//! one crate that already sees all three evidence types. It is a pure function
//! over private-field evidence; no write path changes.
//!
//! Each dimension returns its own variant — separate statements, not one fused
//! `&&`, so a failure names the dimension that broke.

use memory_authorization::forget_fence::ForgetFenceSnapshotV3;
use memory_authorization::{
    AuthorizationEvidence, AuthorizationOperation, AuthorizationResourceRef, FenceAdmissionReceipt,
    FenceOperation, ForgetFenceState, PermissionEpoch, PolicyDomain, PrincipalRef, ScopeSet,
    Timestamp,
};
use memory_domain::OpaqueId;
use memory_storage::{CommitReceipt, CommitSequence};

/// Evidence construction refused. Fail closed, never defaulted.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum EvidenceError {
    FenceResourceMismatch,
    FenceOperationIsNotARead,
    BlockingFenceState,
}

/// An observed Forget-fence attribution for exactly one admitted read: private
/// fields, no serde derive, no `From<u64>`. The only constructor consumes an
/// attributed snapshot (a legacy two-part snapshot carries no tenant and reads
/// back `Unknown`) plus a [`FenceAdmissionReceipt`] from the fence's own path.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ForgetFenceEvidence {
    principal: PrincipalRef,
    tenant: OpaqueId,
    scopes: ScopeSet,
    operation: AuthorizationOperation,
    permission_epoch: PermissionEpoch,
    resource: AuthorizationResourceRef,
    state: ForgetFenceState,
    observed_commit: CommitSequence,
}

impl ForgetFenceEvidence {
    pub fn from_admitted_read(
        snapshot: ForgetFenceSnapshotV3,
        receipt: &FenceAdmissionReceipt,
        principal: PrincipalRef,
        scopes: ScopeSet,
        permission_epoch: PermissionEpoch,
        observed_commit: CommitSequence,
    ) -> Result<Self, EvidenceError> {
        if receipt.resource() != &snapshot.resource {
            return Err(EvidenceError::FenceResourceMismatch);
        }

        // A receipt for any operation other than a read cannot back a read.
        if receipt.operation() != FenceOperation::Read {
            return Err(EvidenceError::FenceOperationIsNotARead);
        }

        if snapshot.state.is_blocking() {
            return Err(EvidenceError::BlockingFenceState);
        }

        Ok(Self {
            principal,
            tenant: snapshot.domain.tenant,
            scopes,
            operation: AuthorizationOperation::MemoryReadVersion,
            permission_epoch,
            resource: snapshot.resource,
            state: snapshot.state,
            observed_commit,
        })
    }
}

/// The canonical-commit dimension as the committing writer saw it: the sequence
/// from a real [`CommitReceipt`] plus the fence state read inside the commit
/// boundary. Private fields, no `From<u64>`, no serde derive.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CommitEvidence {
    principal: PrincipalRef,
    tenant: OpaqueId,
    permission_epoch: PermissionEpoch,
    commit: CommitSequence,
    fence_resource: AuthorizationResourceRef,
    observed_fence_state: ForgetFenceState,
}

impl CommitEvidence {
    pub fn from_commit_receipt(
        receipt: &CommitReceipt,
        domain: &PolicyDomain,
        principal: PrincipalRef,
        permission_epoch: PermissionEpoch,
        fence_resource: AuthorizationResourceRef,
        observed_fence_state: ForgetFenceState,
    ) -> Result<Self, EvidenceError> {
        Ok(Self {
            principal,
            tenant: domain.tenant.clone(),
            permission_epoch,
            commit: receipt.commit_sequence,
            fence_resource,
            observed_fence_state,
        })
    }
}

/// One variant per dimension: a failure names the dimension that broke.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum EvidenceBindingError {
    PrincipalMismatch,
    TenantMismatch,
    ScopeMismatch,
    OperationMismatch,
    PermissionEpochMismatch,
    ForgetFenceMismatch,
    CanonicalCommitMismatch,
    AuthorizationExpired,
}

/// Cross-binds the three evidences across all seven dimensions, then checks
/// freshness. Any mismatch, blocking fence or expiry fails closed.
pub fn verify_cross_evidence(
    authorization: &AuthorizationEvidence,
    forget_fence: &ForgetFenceEvidence,
    commit: &CommitEvidence,
    now: &Timestamp,
) -> Result<(), EvidenceBindingError> {
    if authorization.principal() != &forget_fence.principal
        || forget_fence.principal != commit.principal
    {
        return Err(EvidenceBindingError::PrincipalMismatch);
    }

    if authorization.tenant() != &forget_fence.tenant || forget_fence.tenant != commit.tenant {
        return Err(EvidenceBindingError::TenantMismatch);
    }

    let granted = authorization.scopes();
    if !granted.contains_all(forget_fence.scopes.scopes())
        || !forget_fence.scopes.contains_all(granted.scopes())
    {
        return Err(EvidenceBindingError::ScopeMismatch);
    }

    if authorization.operation() != forget_fence.operation {
        return Err(EvidenceBindingError::OperationMismatch);
    }

    if authorization.permission_epoch() != forget_fence.permission_epoch
        || forget_fence.permission_epoch != commit.permission_epoch
    {
        return Err(EvidenceBindingError::PermissionEpochMismatch);
    }

    if forget_fence.resource != commit.fence_resource
        || forget_fence.state != commit.observed_fence_state
        || forget_fence.state.is_blocking()
    {
        return Err(EvidenceBindingError::ForgetFenceMismatch);
    }

    if forget_fence.observed_commit != commit.commit {
        return Err(EvidenceBindingError::CanonicalCommitMismatch);
    }

    if authorization.is_expired_at(now) {
        return Err(EvidenceBindingError::AuthorizationExpired);
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_authorization::{
        AuthorizationAudience, AuthorizationAuthority, AuthorizationCapability,
        AuthorizationDecision, AuthorizationEffect, AuthorizationError, AuthorizationRequest,
        AuthorizationTarget, ForgetFence, PolicyRef, RequestContextRef,
    };
    use memory_domain::{
        AuthorizationDecisionData, AuthorizationDecisionKind, AuthorizationDecisionRef, IssuerId,
        ScopeKind, ScopeRef, I_DEV_BASELINE_ISSUER,
    };

    const EARLIER: &str = "2026-12-01T00:00:00Z";
    const NOW: &str = "2026-12-02T00:00:00Z";
    const LATER: &str = "2026-12-02T01:00:00Z";

    struct TestAuthority {
        expires_at: &'static str,
        epoch: u64,
    }

    impl AuthorizationAuthority for TestAuthority {
        fn decide(
            &self,
            request: &AuthorizationRequest,
        ) -> Result<AuthorizationDecision, AuthorizationError> {
            let decision_ref =
                AuthorizationDecisionRef::from_issued_data(AuthorizationDecisionData {
                    decision_id: OpaqueId::new("decision-a").unwrap(),
                    issuer: IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
                    subject_digest: OpaqueId::new("a".repeat(64)).unwrap(),
                    issued_at: EARLIER.to_owned(),
                    decision_kind: AuthorizationDecisionKind::Approved,
                })
                .unwrap();

            AuthorizationDecision::new(
                AuthorizationEffect::Allow,
                request.principal.clone(),
                request.operation,
                request.resource.clone(),
                request.requested_scope_set.clone(),
                PermissionEpoch::new(self.epoch),
                decision_ref,
                PolicyRef::new("policy-a").unwrap(),
                request.audience.clone(),
                Timestamp::new(EARLIER).unwrap(),
                Timestamp::new(self.expires_at).unwrap(),
                true,
            )
        }

        fn revalidate(
            &self,
            _capability: &AuthorizationCapability,
            _target: &AuthorizationTarget,
        ) -> Result<(), AuthorizationError> {
            Ok(())
        }
    }

    /// Every dimension is one override away from a baseline that binds, so a
    /// test mutates exactly one coordinate.
    #[derive(Clone)]
    struct Spec {
        authz_principal: &'static str,
        authz_tenant: &'static str,
        authz_scope: &'static str,
        authz_epoch: u64,
        authz_operation: AuthorizationOperation,
        expires: &'static str,
        fence_principal: &'static str,
        fence_tenant: &'static str,
        fence_scope: &'static str,
        fence_epoch: u64,
        fence_commit: u64,
        commit_principal: &'static str,
        commit_tenant: &'static str,
        commit_epoch: u64,
        commit_scope: &'static str,
        commit_sequence: u64,
    }

    impl Spec {
        fn new() -> Self {
            Self {
                authz_principal: "principal-a",
                authz_tenant: "tenant-a",
                authz_scope: "scope-a",
                authz_epoch: 7,
                authz_operation: AuthorizationOperation::MemoryReadVersion,
                expires: LATER,
                fence_principal: "principal-a",
                fence_tenant: "tenant-a",
                fence_scope: "scope-a",
                fence_epoch: 7,
                fence_commit: 42,
                commit_principal: "principal-a",
                commit_tenant: "tenant-a",
                commit_epoch: 7,
                commit_scope: "scope-a",
                commit_sequence: 42,
            }
        }
    }

    fn domain(tenant: &str) -> PolicyDomain {
        PolicyDomain::new(
            OpaqueId::new(tenant).unwrap(),
            OpaqueId::new("grant-a").unwrap(),
            IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
        )
    }

    fn resource(scope: &str) -> AuthorizationResourceRef {
        AuthorizationResourceRef::new(format!("resource-{scope}")).unwrap()
    }

    fn scopes(scope: &str) -> ScopeSet {
        ScopeSet::new(vec![ScopeRef {
            scope_id: OpaqueId::new(scope).unwrap(),
            scope_kind: ScopeKind::User,
            namespace_key: "ns".to_owned(),
        }])
        .unwrap()
    }

    fn principal(value: &str) -> PrincipalRef {
        PrincipalRef::new(value).unwrap()
    }

    fn verify(spec: &Spec) -> Result<(), EvidenceBindingError> {
        let request = AuthorizationRequest::new(
            principal(spec.authz_principal),
            spec.authz_operation,
            resource(spec.authz_scope),
            scopes(spec.authz_scope),
            AuthorizationAudience::new("memory-store").unwrap(),
            RequestContextRef::new("request-a").unwrap(),
        );

        let authorization = AuthorizationEvidence::from_verified_authorization(
            TestAuthority {
                expires_at: spec.expires,
                epoch: spec.authz_epoch,
            }
            .authorize(&request)
            .unwrap(),
            &domain(spec.authz_tenant),
        )
        .unwrap();

        let fence_resource = resource(spec.fence_scope);
        let receipt = ForgetFence::new()
            .admit(&fence_resource, FenceOperation::Read, false)
            .unwrap();

        let fence = ForgetFenceEvidence::from_admitted_read(
            ForgetFenceSnapshotV3 {
                domain: domain(spec.fence_tenant),
                resource: fence_resource,
                state: ForgetFenceState::Inactive,
            },
            &receipt,
            principal(spec.fence_principal),
            scopes(spec.fence_scope),
            PermissionEpoch::new(spec.fence_epoch),
            CommitSequence(spec.fence_commit),
        )
        .unwrap();

        let commit = CommitEvidence::from_commit_receipt(
            &CommitReceipt {
                memory_id: OpaqueId::new("memory-a").unwrap(),
                resulting_version_id: OpaqueId::new("version-a").unwrap(),
                commit_sequence: CommitSequence(spec.commit_sequence),
                idempotency_key: "idempotency-a".to_owned(),
            },
            &domain(spec.commit_tenant),
            principal(spec.commit_principal),
            PermissionEpoch::new(spec.commit_epoch),
            resource(spec.commit_scope),
            ForgetFenceState::Inactive,
        )
        .unwrap();

        verify_cross_evidence(
            &authorization,
            &fence,
            &commit,
            &Timestamp::new(NOW).unwrap(),
        )
    }

    #[test]
    fn baseline_binds_all_seven_dimensions() {
        assert_eq!(verify(&Spec::new()), Ok(()));
    }

    /// One mutation per dimension, one assertion per mutation. A shared table
    /// keeps the seven cases from drifting apart.
    #[test]
    fn each_dimension_mutation_returns_its_own_variant() {
        type Mutation = fn(&mut Spec);
        let cases: [(&str, Mutation, EvidenceBindingError); 7] = [
            (
                "principal",
                |spec| spec.fence_principal = "principal-b",
                EvidenceBindingError::PrincipalMismatch,
            ),
            (
                "tenant",
                |spec| spec.fence_tenant = "tenant-b",
                EvidenceBindingError::TenantMismatch,
            ),
            (
                "scope",
                |spec| spec.fence_scope = "scope-b",
                EvidenceBindingError::ScopeMismatch,
            ),
            (
                "operation",
                |spec| spec.authz_operation = AuthorizationOperation::EventReadStatus,
                EvidenceBindingError::OperationMismatch,
            ),
            (
                "permission_epoch",
                |spec| spec.fence_epoch = 8,
                EvidenceBindingError::PermissionEpochMismatch,
            ),
            (
                "forget_fence",
                |spec| spec.commit_scope = "scope-b",
                EvidenceBindingError::ForgetFenceMismatch,
            ),
            (
                "canonical_commit",
                |spec| spec.commit_sequence = 43,
                EvidenceBindingError::CanonicalCommitMismatch,
            ),
        ];

        for (dimension, mutate, expected) in cases {
            let mut spec = Spec::new();
            mutate(&mut spec);

            assert_eq!(verify(&spec), Err(expected), "dimension {dimension}");
        }
    }

    #[test]
    fn expired_authorization_evidence_fails_closed() {
        let mut spec = Spec::new();
        spec.expires = NOW;

        assert_eq!(
            verify(&spec),
            Err(EvidenceBindingError::AuthorizationExpired)
        );
    }
}
