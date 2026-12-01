use crate::{
    validate_capability, AuthorizationAuthority, AuthorizationCapability, AuthorizationDecisionRef,
    AuthorizationEffect, AuthorizationError, AuthorizationOperation, AuthorizationRequest,
    AuthorizationResourceRef, AuthorizationTarget, CapabilityReplayGuard, PermissionEpoch,
    PrincipalRef, Timestamp,
};

/// An authority-issued permission decision sealed for one publication visibility commit.
///
/// Its private capability can only be obtained through the authority-backed minting
/// function; callers cannot construct a decision by supplying their own permission epoch.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CommitPermissionDecision {
    capability: AuthorizationCapability,
}

impl CommitPermissionDecision {
    pub fn permission_epoch(&self) -> PermissionEpoch {
        self.capability.permission_epoch()
    }

    pub fn decision_ref(&self) -> &AuthorizationDecisionRef {
        self.capability.decision_ref()
    }

    pub fn principal(&self) -> &PrincipalRef {
        self.capability.principal()
    }

    pub fn operation(&self) -> AuthorizationOperation {
        self.capability.operation()
    }

    pub fn resource(&self) -> &AuthorizationResourceRef {
        self.capability.resource()
    }
}

/// Evidence that an authority-issued permission decision was current at validation time.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CommitPermissionStamp {
    permission_epoch: PermissionEpoch,
    decision_ref: AuthorizationDecisionRef,
    validated_at: Timestamp,
}

impl CommitPermissionStamp {
    pub fn permission_epoch(&self) -> PermissionEpoch {
        self.permission_epoch
    }

    pub fn decision_ref(&self) -> &AuthorizationDecisionRef {
        &self.decision_ref
    }

    pub fn validated_at(&self) -> &Timestamp {
        &self.validated_at
    }
}

/// Obtain a sealed publication-visibility decision directly from the authorization authority.
pub fn mint_commit_permission_decision(
    authority: &dyn AuthorizationAuthority,
    request: &AuthorizationRequest,
    target: &AuthorizationTarget,
) -> Result<CommitPermissionDecision, AuthorizationError> {
    if target.operation != AuthorizationOperation::PublicationCommitVisibility {
        return Err(AuthorizationError::OperationMismatch);
    }

    let verified = authority.commit_permission_decision(request, target)?;

    match verified.effect() {
        AuthorizationEffect::Allow => Ok(CommitPermissionDecision {
            capability: verified.into_capability(),
        }),
        AuthorizationEffect::Deny => Err(AuthorizationError::Denied),
        AuthorizationEffect::Indeterminate => Err(AuthorizationError::Indeterminate),
    }
}

/// Validate once inside the storage final-visibility transaction, after all data checks and
/// before CanonicalCommitCursor allocation; any failure must roll back and keep the artifact invisible.
pub fn validate_final_visibility_commit(
    decision: &CommitPermissionDecision,
    target: &AuthorizationTarget,
    authority: &dyn AuthorizationAuthority,
    replay_guard: &CapabilityReplayGuard,
) -> Result<CommitPermissionStamp, AuthorizationError> {
    validate_capability(&decision.capability, target, authority, replay_guard)?;

    let authoritative = authority.permission_epoch_high_watermark(decision.capability.principal())?;

    // This is an identity comparison within the same authority and observation window:
    // it is not a threshold comparison, not an ordering operation, and is never converted
    // to or compared with FenceGeneration.
    if decision.capability.permission_epoch() != authoritative {
        return Err(AuthorizationError::EpochStale);
    }

    let validated_at = authority.current_time()?;

    Ok(CommitPermissionStamp {
        permission_epoch: authoritative,
        decision_ref: decision.capability.decision_ref().clone(),
        validated_at,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    use crate::{
        AuthorizationAudience, AuthorizationDecision, AuthorizationOperation, AuthorizationRequest,
        PolicyRef, RequestContextRef, ScopeSet, UnavailableAuthorizationAuthority,
        VerifiedAuthorization,
    };
    use memory_domain::{
        AuthorizationDecisionData, AuthorizationDecisionKind, IssuerId, OpaqueId, ScopeKind,
        ScopeRef, I_DEV_BASELINE_ISSUER,
    };

    const NOW: &str = "2026-11-27T12:00:00Z";
    const LATER: &str = "2026-11-27T13:00:00Z";

    struct TestAuthority {
        epoch: PermissionEpoch,
        watermark: PermissionEpoch,
        effect: AuthorizationEffect,
        now: Timestamp,
        expires_at: Timestamp,
        revoked: bool,
        decision_id: String,
    }

    impl TestAuthority {
        fn new(epoch: u64, watermark: u64) -> Self {
            Self {
                epoch: PermissionEpoch::new(epoch),
                watermark: PermissionEpoch::new(watermark),
                effect: AuthorizationEffect::Allow,
                now: Timestamp::new(NOW).unwrap(),
                expires_at: Timestamp::new(LATER).unwrap(),
                revoked: false,
                decision_id: "commit-decision-test".to_owned(),
            }
        }

        fn set_high_watermark(&mut self, epoch: u64) {
            self.watermark = PermissionEpoch::new(epoch);
        }

        fn revoke(&mut self) {
            self.revoked = true;
        }

        fn set_now(&mut self, now: &str) {
            self.now = Timestamp::new(now).unwrap();
        }

        fn set_effect(&mut self, effect: AuthorizationEffect) {
            self.effect = effect;
        }

        fn set_expiry(&mut self, expires_at: &str) {
            self.expires_at = Timestamp::new(expires_at).unwrap();
        }

        fn make_verified(
            &self,
            request: &AuthorizationRequest,
            target: &AuthorizationTarget,
        ) -> Result<VerifiedAuthorization, AuthorizationError> {
            let decision = AuthorizationDecision::new(
                self.effect,
                request.principal.clone(),
                target.operation,
                target.resource.clone(),
                target.required_scope_set.clone(),
                self.epoch,
                decision_ref(&self.decision_id),
                PolicyRef::new("commit-permission-test-policy")?,
                target.audience.clone(),
                Timestamp::new(NOW)?,
                self.expires_at.clone(),
                true,
            )?;

            Ok(VerifiedAuthorization::from_authority_decision(decision))
        }
    }

    impl AuthorizationAuthority for TestAuthority {
        fn authorize(
            &self,
            request: &AuthorizationRequest,
        ) -> Result<VerifiedAuthorization, AuthorizationError> {
            let target = target_for(request.principal.clone(), request.resource.clone());
            self.make_verified(request, &target)
        }

        fn revalidate(
            &self,
            _capability: &AuthorizationCapability,
            _target: &AuthorizationTarget,
        ) -> Result<(), AuthorizationError> {
            Ok(())
        }

        fn permission_epoch_high_watermark(
            &self,
            _principal: &PrincipalRef,
        ) -> Result<PermissionEpoch, AuthorizationError> {
            Ok(self.watermark)
        }

        fn is_decision_revoked(
            &self,
            _decision_ref: &AuthorizationDecisionRef,
        ) -> Result<bool, AuthorizationError> {
            Ok(self.revoked)
        }

        fn current_time(&self) -> Result<Timestamp, AuthorizationError> {
            Ok(self.now.clone())
        }

        fn commit_permission_decision(
            &self,
            request: &AuthorizationRequest,
            target: &AuthorizationTarget,
        ) -> Result<VerifiedAuthorization, AuthorizationError> {
            self.make_verified(request, target)
        }
    }

    fn decision_ref(id: &str) -> AuthorizationDecisionRef {
        AuthorizationDecisionRef::from_issued_data(AuthorizationDecisionData {
            decision_id: OpaqueId::new(id).unwrap(),
            issuer: IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
            subject_digest: OpaqueId::new("a".repeat(64)).unwrap(),
            issued_at: NOW.to_owned(),
            decision_kind: AuthorizationDecisionKind::Approved,
        })
        .unwrap()
    }

    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: OpaqueId::new("commit-publication-scope").unwrap(),
            scope_kind: ScopeKind::User,
            namespace_key: "commit-permission-tests".to_owned(),
        }
    }

    fn principal() -> PrincipalRef {
        PrincipalRef::new("commit-permission-principal").unwrap()
    }

    fn audience() -> AuthorizationAudience {
        AuthorizationAudience::new("memory-storage").unwrap()
    }

    fn resource() -> AuthorizationResourceRef {
        AuthorizationResourceRef::new("publication-test-resource").unwrap()
    }

    fn target_for(
        principal: PrincipalRef,
        resource: AuthorizationResourceRef,
    ) -> AuthorizationTarget {
        AuthorizationTarget::new(
            principal,
            AuthorizationOperation::PublicationCommitVisibility,
            resource,
            ScopeSet::new(vec![scope()]).unwrap(),
            audience(),
        )
    }

    fn request_for(target: &AuthorizationTarget) -> AuthorizationRequest {
        AuthorizationRequest::new(
            target.expected_principal.clone(),
            target.operation,
            target.resource.clone(),
            target.required_scope_set.clone(),
            target.audience.clone(),
            RequestContextRef::new("commit-permission-test-request").unwrap(),
        )
    }

    fn mint(
        authority: &dyn AuthorizationAuthority,
        target: &AuthorizationTarget,
    ) -> Result<CommitPermissionDecision, AuthorizationError> {
        mint_commit_permission_decision(authority, &request_for(target), target)
    }

    #[test]
    fn mint_rejects_unavailable_authority() {
        let target = target_for(principal(), resource());
        let authority = UnavailableAuthorizationAuthority;

        assert_eq!(
            mint(&authority, &target).unwrap_err(),
            AuthorizationError::AuthorityUnavailable
        );
    }

    #[test]
    fn mint_rejects_non_allow_effect() {
        let target = target_for(principal(), resource());
        let mut authority = TestAuthority::new(3, 3);
        authority.set_effect(AuthorizationEffect::Deny);

        assert_eq!(
            mint(&authority, &target).unwrap_err(),
            AuthorizationError::Denied
        );

        authority.set_effect(AuthorizationEffect::Indeterminate);

        assert_eq!(
            mint(&authority, &target).unwrap_err(),
            AuthorizationError::Indeterminate
        );
    }

    #[test]
    fn commit_rejects_caller_supplied_higher_epoch() {
        let target = target_for(principal(), resource());
        let mut authority = TestAuthority::new(5, 3);
        let decision = mint(&authority, &target).unwrap();
        let replay_guard = CapabilityReplayGuard::new();

        assert_eq!(
            validate_final_visibility_commit(&decision, &target, &authority, &replay_guard)
                .unwrap_err(),
            AuthorizationError::EpochStale
        );

        authority.set_high_watermark(3);
        authority.epoch = PermissionEpoch::new(1);
        let lower_target = target_for(principal(), resource());
        let lower_decision = mint(&authority, &lower_target).unwrap();

        assert_eq!(
            validate_final_visibility_commit(
                &lower_decision,
                &lower_target,
                &authority,
                &CapabilityReplayGuard::new()
            )
            .unwrap_err(),
            AuthorizationError::EpochStale
        );
    }

    #[test]
    fn commit_rejects_expired_decision() {
        let target = target_for(principal(), resource());
        let mut authority = TestAuthority::new(3, 3);

        // The authority-issued decision must itself have a valid lifetime.
        authority.set_expiry(LATER);
        let decision = mint(&authority, &target).unwrap();
        authority.set_now(LATER);

        assert_eq!(
            validate_final_visibility_commit(
                &decision,
                &target,
                &authority,
                &CapabilityReplayGuard::new()
            )
            .unwrap_err(),
            AuthorizationError::DecisionExpired
        );
    }

    #[test]
    fn commit_rejects_reused_decision() {
        let target = target_for(principal(), resource());
        let authority = TestAuthority::new(3, 3);
        let decision = mint(&authority, &target).unwrap();
        let replay_guard = CapabilityReplayGuard::new();

        validate_final_visibility_commit(&decision, &target, &authority, &replay_guard).unwrap();

        assert_eq!(
            validate_final_visibility_commit(&decision, &target, &authority, &replay_guard)
                .unwrap_err(),
            AuthorizationError::ReplayDetected
        );
    }

    #[test]
    fn commit_rejects_revoked_decision() {
        let target = target_for(principal(), resource());
        let mut authority = TestAuthority::new(3, 3);
        let decision = mint(&authority, &target).unwrap();
        authority.revoke();

        assert_eq!(
            validate_final_visibility_commit(
                &decision,
                &target,
                &authority,
                &CapabilityReplayGuard::new()
            )
            .unwrap_err(),
            AuthorizationError::DecisionRevoked
        );
    }

    #[test]
    fn commit_accepts_current_authority_observation() {
        let target = target_for(principal(), resource());
        let authority = TestAuthority::new(3, 3);
        let decision = mint(&authority, &target).unwrap();
        let expected_decision_ref = decision.decision_ref().clone();

        let stamp = validate_final_visibility_commit(
            &decision,
            &target,
            &authority,
            &CapabilityReplayGuard::new(),
        )
        .unwrap();

        assert_eq!(stamp.permission_epoch().value(), 3);
        assert_eq!(stamp.decision_ref(), &expected_decision_ref);
        assert_eq!(stamp.validated_at().as_str(), NOW);
    }
}
