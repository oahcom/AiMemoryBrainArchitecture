use crate::{
    delegation::{
        validate_delegation_chain, DelegationChain, DelegationError, DelegationGrantRef,
        EffectiveDelegation,
    },
    AuthorizationAudience, AuthorizationOperation, PrincipalRef, ScopeSet, Timestamp,
};

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DelegationValidityTarget {
    pub expected_delegate: PrincipalRef,
    pub operation: AuthorizationOperation,
    pub required_scope_set: ScopeSet,
    pub audience: AuthorizationAudience,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum DelegationValidityError {
    Chain(DelegationError),
    ChainRevoked(DelegationGrantRef),
    ChainExpired,
    ChainNotYetValid,
    Indeterminate,
    TargetPrincipalMismatch,
    TargetOperationNotGranted,
    TargetScopeNotGranted,
    TargetAudienceMismatch,
}

pub fn validate_delegation_validity(
    chain: &DelegationChain,
    revoked: &[DelegationGrantRef],
    now: Option<&Timestamp>,
    target: &DelegationValidityTarget,
) -> Result<EffectiveDelegation, DelegationValidityError> {
    let effective = validate_delegation_chain(chain).map_err(DelegationValidityError::Chain)?;

    for grant in &chain.grants {
        if revoked.contains(&grant.grant_ref) {
            return Err(DelegationValidityError::ChainRevoked(
                grant.grant_ref.clone(),
            ));
        }
    }

    let now = now.ok_or(DelegationValidityError::Indeterminate)?;
    if now < &effective.issued_at {
        return Err(DelegationValidityError::ChainNotYetValid);
    }
    if effective.expires_at.is_expired_at(now) {
        return Err(DelegationValidityError::ChainExpired);
    }

    if effective.delegate != target.expected_delegate {
        return Err(DelegationValidityError::TargetPrincipalMismatch);
    }
    if !effective.operations.contains(&target.operation) {
        return Err(DelegationValidityError::TargetOperationNotGranted);
    }
    if !target.required_scope_set.is_subset_of(&effective.scopes) {
        return Err(DelegationValidityError::TargetScopeNotGranted);
    }
    if effective.audience != target.audience {
        return Err(DelegationValidityError::TargetAudienceMismatch);
    }

    Ok(effective)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::delegation::{DelegationGrant, DelegationGrantRef};
    use memory_domain::{OpaqueId, ScopeKind, ScopeRef};

    fn principal(value: &str) -> PrincipalRef {
        PrincipalRef::new(value).unwrap()
    }

    fn scope(value: &str) -> ScopeRef {
        ScopeRef {
            scope_id: OpaqueId::new(value).unwrap(),
            scope_kind: ScopeKind::User,
            namespace_key: "test".to_owned(),
        }
    }

    fn grant(id: &str, issued: &str, expires: &str) -> DelegationGrant {
        DelegationGrant {
            grant_ref: DelegationGrantRef(OpaqueId::new(id).unwrap()),
            grantor: principal("A"),
            delegate: principal("B"),
            audience: AuthorizationAudience::new("test-audience").unwrap(),
            operations: [AuthorizationOperation::MemoryReadVersion]
                .into_iter()
                .collect(),
            scopes: ScopeSet::new(vec![scope("scope-1")]).unwrap(),
            issued_at: Timestamp::new(issued).unwrap(),
            expires_at: Timestamp::new(expires).unwrap(),
            allow_further_delegation: true,
            owner_preserved: true,
        }
    }

    fn fixture(issued: &str, expires: &str) -> (DelegationChain, DelegationValidityTarget) {
        (
            DelegationChain {
                grants: vec![grant("root", issued, expires)],
            },
            DelegationValidityTarget {
                expected_delegate: principal("B"),
                operation: AuthorizationOperation::MemoryReadVersion,
                required_scope_set: ScopeSet::new(vec![scope("scope-1")]).unwrap(),
                audience: AuthorizationAudience::new("test-audience").unwrap(),
            },
        )
    }

    fn now(value: &str) -> Timestamp {
        Timestamp::new(value).unwrap()
    }

    #[test]
    fn delegation_validity_valid_chain_succeeds() {
        let (chain, target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");
        assert!(validate_delegation_validity(
            &chain,
            &[],
            Some(&now("2026-06-01T00:00:00Z")),
            &target
        )
        .is_ok());
    }

    #[test]
    fn delegation_validity_missing_now_is_indeterminate() {
        let (chain, target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");
        assert_eq!(
            validate_delegation_validity(&chain, &[], None, &target),
            Err(DelegationValidityError::Indeterminate)
        );
    }

    #[test]
    fn delegation_validity_revoked_upstream_grant_is_rejected() {
        let (chain, target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");
        assert_eq!(
            validate_delegation_validity(
                &chain,
                &[chain.grants[0].grant_ref.clone()],
                Some(&now("2026-06-01T00:00:00Z")),
                &target
            ),
            Err(DelegationValidityError::ChainRevoked(
                chain.grants[0].grant_ref.clone()
            ))
        );
    }

    #[test]
    fn delegation_validity_expired_chain_is_rejected() {
        let (chain, target) = fixture("2025-01-01T00:00:00Z", "2026-01-01T00:00:00Z");
        assert_eq!(
            validate_delegation_validity(&chain, &[], Some(&now("2026-06-01T00:00:00Z")), &target),
            Err(DelegationValidityError::ChainExpired)
        );
    }

    #[test]
    fn delegation_validity_not_yet_valid_chain_is_rejected() {
        let (chain, target) = fixture("2027-01-01T00:00:00Z", "2028-01-01T00:00:00Z");
        assert_eq!(
            validate_delegation_validity(&chain, &[], Some(&now("2026-06-01T00:00:00Z")), &target),
            Err(DelegationValidityError::ChainNotYetValid)
        );
    }

    #[test]
    fn delegation_validity_target_principal_and_scope_mismatch_are_rejected() {
        let (chain, mut target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");
        target.expected_delegate = principal("C");
        assert_eq!(
            validate_delegation_validity(&chain, &[], Some(&now("2026-06-01T00:00:00Z")), &target),
            Err(DelegationValidityError::TargetPrincipalMismatch)
        );

        target.expected_delegate = principal("B");
        target.required_scope_set = ScopeSet::new(vec![scope("scope-2")]).unwrap();
        assert_eq!(
            validate_delegation_validity(&chain, &[], Some(&now("2026-06-01T00:00:00Z")), &target),
            Err(DelegationValidityError::TargetScopeNotGranted)
        );
    }
}
