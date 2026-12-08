//! Unified core Policy Enforcement Point (PEP) trust-chain evaluator.

use crate::{
    validate_capability, validate_scope_binding, verify_payload_binding, AuthenticatedContext,
    AuthorizationAuthority, AuthorizationCapability, AuthorizationError, AuthorizationOperation,
    AuthorizationTarget, CapabilityReplayGuard, FenceAdmissionReceipt, FenceOperation, ForgetFence,
    ForgetFenceError, PayloadBindingMismatch, PayloadClaims, PolicyDomain, RequiredDimensions,
    ScopeBinding, ScopeBindingError,
};

/// Unified input for the core Policy Enforcement Point (PEP) trust chain.
pub struct PepCoreInput<'a> {
    pub capability: &'a AuthorizationCapability,
    pub target: &'a AuthorizationTarget,
    pub domain: &'a PolicyDomain,
    pub authority: &'a dyn AuthorizationAuthority,
    pub replay_guard: &'a CapabilityReplayGuard,
    pub authenticated_context: &'a AuthenticatedContext,
    pub payload_claims: &'a PayloadClaims,
    pub scope_binding: &'a ScopeBinding,
    pub required_dimensions: &'a RequiredDimensions,
    pub forget_fence: &'a ForgetFence,
    pub fence_operation: FenceOperation,
    pub management_metadata_permitted: bool,
}

/// Errors returned by [`evaluate_pep_core`].
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum PepCoreError {
    CrossObjectBindingMismatch,
    PayloadBinding(PayloadBindingMismatch),
    ScopeBinding(ScopeBindingError),
    ForgetFence(ForgetFenceError),
    Authorization(AuthorizationError),
}

/// Evaluates the core PEP trust chain in fail-closed order:
/// 0. Cross-object consistency across `authenticated_context`, `domain`, and `target`,
///    requiring an explicit attested `policy_domain` matching `input.domain`.
/// 1. Payload claim binding against the authenticated transport context.
/// 2. Required scope dimension binding.
/// 3. ForgetFence admission (before consuming the one-time replay guard).
/// 4. Capability validation (decision ref, effect, principal, op, resource,
///    audience, scopes, epoch watermark, expiry, revocation, revalidation, replay guard).
pub fn evaluate_pep_core(input: &PepCoreInput<'_>) -> Result<FenceAdmissionReceipt, PepCoreError> {
    if input.authenticated_context.tenant_id() != &input.domain.tenant
        || input.authenticated_context.actor_ref().actor_id.as_str()
            != input.target.expected_principal.as_str()
        || input.authenticated_context.issuer_id().as_str() != input.domain.issuer.as_str()
        || input.authenticated_context.policy_domain() != Some(input.domain)
        || !fence_operation_matches_target(
            input.target.operation,
            input.fence_operation,
            input.management_metadata_permitted,
        )
    {
        return Err(PepCoreError::CrossObjectBindingMismatch);
    }
    verify_payload_binding(input.authenticated_context, input.payload_claims)
        .map_err(PepCoreError::PayloadBinding)?;
    validate_scope_binding(input.scope_binding, input.required_dimensions)
        .map_err(PepCoreError::ScopeBinding)?;
    let receipt = input
        .forget_fence
        .admit(
            &input.target.resource,
            input.fence_operation,
            input.management_metadata_permitted,
        )
        .map_err(PepCoreError::ForgetFence)?;
    validate_capability(
        input.capability,
        input.target,
        input.domain,
        input.authority,
        input.replay_guard,
    )
    .map_err(PepCoreError::Authorization)?;
    Ok(receipt)
}

fn fence_operation_matches_target(
    operation: AuthorizationOperation,
    fence_operation: FenceOperation,
    management_metadata_permitted: bool,
) -> bool {
    if management_metadata_permitted && fence_operation != FenceOperation::ManagementMetadata {
        return false;
    }
    match fence_operation {
        FenceOperation::ManagementMetadata => matches!(
            operation,
            AuthorizationOperation::MemoryResolveIdempotency
                | AuthorizationOperation::PublicationReadState
                | AuthorizationOperation::EventReadStatus
        ),
        FenceOperation::Delete => matches!(
            operation,
            AuthorizationOperation::MemoryForget | AuthorizationOperation::MemoryForgetVersion
        ),
        FenceOperation::Write => matches!(
            operation,
            AuthorizationOperation::MemoryCreate
                | AuthorizationOperation::MemoryWriteVersion
                | AuthorizationOperation::MemoryPrepareVersion
                | AuthorizationOperation::MemoryPublishPrepared
        ),
        FenceOperation::Read | FenceOperation::Export | FenceOperation::Delivery => matches!(
            operation,
            AuthorizationOperation::MemoryReadVersion
                | AuthorizationOperation::MemoryReadAggregate
                | AuthorizationOperation::MemoryListChanges
                | AuthorizationOperation::EventReplay
        ),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        sealed, AuthenticatedContextData, AuthorizationAudience, AuthorizationDecision,
        AuthorizationEffect, AuthorizationRequest, AuthorizationResourceRef, ForgetFenceState,
        InvalidationSeq, PermissionEpoch, PolicyRef, PrincipalRef, ScopeSet, Timestamp,
        VerifiedAuthorization,
    };
    use memory_domain::{
        ActorRef, AuthorizationDecisionData, AuthorizationDecisionKind, AuthorizationDecisionRef,
        IssuerId, OpaqueId, ScopeKind, ScopeRef, I_DEV_BASELINE_ISSUER,
    };

    const NOW: &str = "2026-11-27T12:00:00Z";
    const LATER: &str = "2026-11-27T13:00:00Z";

    struct StaticAuthority(PermissionEpoch);
    impl sealed::Sealed for StaticAuthority {}
    impl AuthorizationAuthority for StaticAuthority {
        fn decide(
            &self,
            _: &AuthorizationRequest,
        ) -> Result<AuthorizationDecision, AuthorizationError> {
            Err(AuthorizationError::AuthorityUnavailable)
        }
        fn revalidate(
            &self,
            _: &AuthorizationCapability,
            _: &AuthorizationTarget,
        ) -> Result<(), AuthorizationError> {
            Ok(())
        }
        fn permission_epoch_high_watermark(
            &self,
            _: &PolicyDomain,
        ) -> Result<(PermissionEpoch, InvalidationSeq), AuthorizationError> {
            Ok((self.0, InvalidationSeq::new(0)))
        }
        fn is_decision_revoked(
            &self,
            _: &AuthorizationDecisionRef,
        ) -> Result<bool, AuthorizationError> {
            Ok(false)
        }
        fn current_time(&self) -> Result<Timestamp, AuthorizationError> {
            Timestamp::new(NOW)
        }
    }

    fn fixture_capability(decision_id: &str, epoch: u64) -> AuthorizationCapability {
        let scope_ref = ScopeRef {
            scope_id: OpaqueId::new("scope-A").unwrap(),
            scope_kind: ScopeKind::User,
            namespace_key: "test-ns".to_owned(),
        };
        let decision = AuthorizationDecision::new(
            AuthorizationEffect::Allow,
            PrincipalRef::new("principal-1").unwrap(),
            AuthorizationOperation::MemoryReadVersion,
            AuthorizationResourceRef::new("memory-1").unwrap(),
            ScopeSet::new(vec![scope_ref]).unwrap(),
            PermissionEpoch::new(epoch),
            AuthorizationDecisionRef::from_issued_data(AuthorizationDecisionData {
                decision_id: OpaqueId::new(decision_id).unwrap(),
                issuer: IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
                subject_digest: OpaqueId::new("a".repeat(64)).unwrap(),
                issued_at: NOW.to_owned(),
                decision_kind: AuthorizationDecisionKind::Approved,
            })
            .unwrap(),
            PolicyRef::new("policy-1").unwrap(),
            AuthorizationAudience::new("memory-storage").unwrap(),
            Timestamp::new(NOW).unwrap(),
            Timestamp::new(LATER).unwrap(),
            true,
        )
        .unwrap();
        VerifiedAuthorization::from_authority_decision(decision).into_capability()
    }

    fn fixture_target() -> AuthorizationTarget {
        let scope_ref = ScopeRef {
            scope_id: OpaqueId::new("scope-A").unwrap(),
            scope_kind: ScopeKind::User,
            namespace_key: "test-ns".to_owned(),
        };
        AuthorizationTarget::new(
            PrincipalRef::new("principal-1").unwrap(),
            AuthorizationOperation::MemoryReadVersion,
            AuthorizationResourceRef::new("memory-1").unwrap(),
            ScopeSet::new(vec![scope_ref]).unwrap(),
            AuthorizationAudience::new("memory-storage").unwrap(),
        )
    }

    fn fixture_domain(tenant: &str, grant: &str) -> PolicyDomain {
        PolicyDomain::new(
            OpaqueId::new(tenant).unwrap(),
            OpaqueId::new(grant).unwrap(),
            IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
        )
    }

    fn fixture_auth_ctx(policy_domain: Option<PolicyDomain>) -> AuthenticatedContext {
        AuthenticatedContext::authenticated(AuthenticatedContextData {
            actor_ref: ActorRef::new("principal-1").unwrap(),
            producer_id: None,
            adapter_id: None,
            project_id: None,
            tenant_id: OpaqueId::new("tenant-1").unwrap(),
            environment: OpaqueId::new("prod").unwrap(),
            issuer_id: OpaqueId::new(I_DEV_BASELINE_ISSUER).unwrap(),
            policy_domain,
        })
    }

    fn fixture_scope_binding() -> ScopeBinding {
        let mut binding = ScopeBinding::default();
        binding
            .set_tenant(OpaqueId::new("tenant-1").unwrap())
            .unwrap();
        binding
            .set_environment(OpaqueId::new("prod").unwrap())
            .unwrap();
        binding
    }

    fn ok_claims() -> PayloadClaims {
        PayloadClaims {
            tenant_id: Some(OpaqueId::new("tenant-1").unwrap()),
            ..PayloadClaims::default()
        }
    }

    struct Harness {
        cap: AuthorizationCapability,
        target: AuthorizationTarget,
        domain: PolicyDomain,
        authority: StaticAuthority,
        replay_guard: CapabilityReplayGuard,
        auth_ctx: AuthenticatedContext,
        claims: PayloadClaims,
        scope_binding: ScopeBinding,
        fence: ForgetFence,
    }

    impl Harness {
        fn new(decision_id: &str) -> Self {
            let domain = fixture_domain("tenant-1", "grant-1");
            Self {
                cap: fixture_capability(decision_id, 2),
                target: fixture_target(),
                auth_ctx: fixture_auth_ctx(Some(domain.clone())),
                domain,
                authority: StaticAuthority(PermissionEpoch::new(2)),
                replay_guard: CapabilityReplayGuard::new(),
                claims: ok_claims(),
                scope_binding: fixture_scope_binding(),
                fence: ForgetFence::new(),
            }
        }

        fn eval(
            &self,
            target: &AuthorizationTarget,
            domain: &PolicyDomain,
            auth_ctx: &AuthenticatedContext,
            claims: &PayloadClaims,
            op: FenceOperation,
            mgmt: bool,
        ) -> Result<FenceAdmissionReceipt, PepCoreError> {
            evaluate_pep_core(&PepCoreInput {
                capability: &self.cap,
                target,
                domain,
                authority: &self.authority,
                replay_guard: &self.replay_guard,
                authenticated_context: auth_ctx,
                payload_claims: claims,
                scope_binding: &self.scope_binding,
                required_dimensions: &RequiredDimensions::ENVIRONMENT_DEPENDENT,
                forget_fence: &self.fence,
                fence_operation: op,
                management_metadata_permitted: mgmt,
            })
        }
    }

    #[test]
    fn pep_core_admits_valid_chain_and_returns_fence_receipt() {
        let h = Harness::new("pep-ok-1");
        let receipt = h
            .eval(
                &h.target,
                &h.domain,
                &h.auth_ctx,
                &h.claims,
                FenceOperation::Read,
                false,
            )
            .expect("valid core PEP chain must succeed");
        assert_eq!(receipt.resource(), &h.target.resource);
        assert_eq!(receipt.operation(), FenceOperation::Read);
    }

    #[test]
    fn pep_core_rejects_fence_and_binding_errors_without_burning_replay_guard() {
        let mut h = Harness::new("pep-fail-1");
        h.fence
            .set_state(h.target.resource.clone(), ForgetFenceState::Active);
        let bad_claims = PayloadClaims {
            tenant_id: Some(OpaqueId::new("tenant-other").unwrap()),
            ..PayloadClaims::default()
        };

        let err = h
            .eval(
                &h.target,
                &h.domain,
                &h.auth_ctx,
                &bad_claims,
                FenceOperation::Read,
                false,
            )
            .unwrap_err();
        assert!(matches!(err, PepCoreError::PayloadBinding(_)));

        let err = h
            .eval(
                &h.target,
                &h.domain,
                &h.auth_ctx,
                &h.claims,
                FenceOperation::Read,
                false,
            )
            .unwrap_err();
        assert_eq!(
            err,
            PepCoreError::ForgetFence(ForgetFenceError::ForgetFenceActive)
        );

        h.fence
            .set_state(h.target.resource.clone(), ForgetFenceState::Inactive);
        assert!(h
            .eval(
                &h.target,
                &h.domain,
                &h.auth_ctx,
                &h.claims,
                FenceOperation::Read,
                false
            )
            .is_ok());
    }

    #[test]
    fn pep_core_rejects_cross_object_missing_domain_and_op_mismatches_without_burning_replay_guard()
    {
        let h = Harness::new("pep-cross-1");
        let missing_domain_ctx = fixture_auth_ctx(None);
        assert_eq!(
            h.eval(
                &h.target,
                &h.domain,
                &missing_domain_ctx,
                &h.claims,
                FenceOperation::Read,
                false
            )
            .unwrap_err(),
            PepCoreError::CrossObjectBindingMismatch
        );

        for bad_domain in [
            fixture_domain("tenant-foreign", "grant-1"),
            fixture_domain("tenant-1", "grant-other"),
        ] {
            assert_eq!(
                h.eval(
                    &h.target,
                    &bad_domain,
                    &h.auth_ctx,
                    &h.claims,
                    FenceOperation::Read,
                    false
                )
                .unwrap_err(),
                PepCoreError::CrossObjectBindingMismatch
            );
        }
        let mut foreign_target = fixture_target();
        foreign_target.expected_principal = PrincipalRef::new("principal-foreign").unwrap();
        assert_eq!(
            h.eval(
                &foreign_target,
                &h.domain,
                &h.auth_ctx,
                &h.claims,
                FenceOperation::Read,
                false
            )
            .unwrap_err(),
            PepCoreError::CrossObjectBindingMismatch
        );

        for (op, mgmt) in [
            (FenceOperation::ManagementMetadata, false),
            (FenceOperation::ManagementMetadata, true),
            (FenceOperation::Read, true),
        ] {
            assert_eq!(
                h.eval(&h.target, &h.domain, &h.auth_ctx, &h.claims, op, mgmt)
                    .unwrap_err(),
                PepCoreError::CrossObjectBindingMismatch
            );
        }

        assert!(h
            .eval(
                &h.target,
                &h.domain,
                &h.auth_ctx,
                &h.claims,
                FenceOperation::Read,
                false
            )
            .is_ok());
    }
}
