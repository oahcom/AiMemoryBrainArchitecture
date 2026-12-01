use std::collections::HashSet;

use memory_domain::OpaqueId;

use crate::{AuthorizationAudience, AuthorizationOperation, PrincipalRef, ScopeSet, Timestamp};

pub const MAX_DELEGATION_DEPTH: usize = 4;

#[derive(Clone, Debug, Eq, Hash, PartialEq)]
pub struct DelegationGrantRef(pub OpaqueId);

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DelegationGrant {
    pub grant_ref: DelegationGrantRef,
    pub grantor: PrincipalRef,
    pub delegate: PrincipalRef,
    pub audience: AuthorizationAudience,
    pub operations: HashSet<AuthorizationOperation>,
    pub scopes: ScopeSet,
    pub issued_at: Timestamp,
    pub expires_at: Timestamp,
    pub allow_further_delegation: bool,
    pub owner_preserved: bool,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DelegationChain {
    pub grants: Vec<DelegationGrant>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct EffectiveDelegation {
    pub grantor: PrincipalRef,
    pub delegate: PrincipalRef,
    pub audience: AuthorizationAudience,
    pub operations: HashSet<AuthorizationOperation>,
    pub scopes: ScopeSet,
    pub issued_at: Timestamp,
    pub expires_at: Timestamp,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum DelegationError {
    EmptyChain,
    DepthExceeded,
    BrokenChain,
    CycleDetected,
    FurtherDelegationDenied,
    AudienceMismatch,
    OwnershipTransferDenied,
    InvalidTimeWindow,
    EmptyEffectiveAuthority,
}

pub fn validate_delegation_chain(
    chain: &DelegationChain,
) -> Result<EffectiveDelegation, DelegationError> {
    if chain.grants.is_empty() {
        return Err(DelegationError::EmptyChain);
    }
    if chain.grants.len() > MAX_DELEGATION_DEPTH {
        return Err(DelegationError::DepthExceeded);
    }

    let root = &chain.grants[0];
    let mut operations = root.operations.clone();
    let mut scopes = root.scopes.scopes().to_vec();
    let mut seen = HashSet::new();

    if root.grantor == root.delegate {
        return Err(DelegationError::CycleDetected);
    }
    if !root.owner_preserved {
        return Err(DelegationError::OwnershipTransferDenied);
    }
    if root.issued_at >= root.expires_at {
        return Err(DelegationError::InvalidTimeWindow);
    }

    seen.insert(root.grantor.clone());
    seen.insert(root.delegate.clone());

    let mut previous = root;

    for grant in &chain.grants[1..] {
        if !previous.allow_further_delegation {
            return Err(DelegationError::FurtherDelegationDenied);
        }
        if grant.grantor != previous.delegate {
            return Err(DelegationError::BrokenChain);
        }
        if grant.grantor == grant.delegate || seen.contains(&grant.delegate) {
            return Err(DelegationError::CycleDetected);
        }
        if grant.audience != root.audience {
            return Err(DelegationError::AudienceMismatch);
        }
        if !grant.owner_preserved {
            return Err(DelegationError::OwnershipTransferDenied);
        }
        if grant.issued_at >= grant.expires_at {
            return Err(DelegationError::InvalidTimeWindow);
        }

        operations.retain(|operation| grant.operations.contains(operation));
        scopes.retain(|scope| grant.scopes.scopes().contains(scope));

        seen.insert(grant.delegate.clone());
        previous = grant;
    }

    if operations.is_empty() || scopes.is_empty() {
        return Err(DelegationError::EmptyEffectiveAuthority);
    }

    let issued_at = chain
        .grants
        .iter()
        .map(|grant| &grant.issued_at)
        .max()
        .expect("non-empty chain")
        .clone();
    let expires_at = chain
        .grants
        .iter()
        .map(|grant| &grant.expires_at)
        .min()
        .expect("non-empty chain")
        .clone();

    if issued_at >= expires_at {
        return Err(DelegationError::InvalidTimeWindow);
    }

    Ok(EffectiveDelegation {
        grantor: root.grantor.clone(),
        delegate: previous.delegate.clone(),
        audience: root.audience.clone(),
        operations,
        scopes: ScopeSet::new(scopes).map_err(|_| DelegationError::EmptyEffectiveAuthority)?,
        issued_at,
        expires_at,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::{OpaqueId, ScopeKind, ScopeRef};

    fn principal(value: &str) -> PrincipalRef {
        PrincipalRef::new(value).unwrap()
    }

    fn grant_ref(value: &str) -> DelegationGrantRef {
        DelegationGrantRef(OpaqueId::new(value).unwrap())
    }

    fn scope(value: &str) -> ScopeRef {
        ScopeRef {
            scope_id: OpaqueId::new(value).unwrap(),
            scope_kind: ScopeKind::User,
            namespace_key: "test".to_owned(),
        }
    }

    fn grant(id: &str, grantor: &str, delegate: &str, further: bool) -> DelegationGrant {
        DelegationGrant {
            grant_ref: grant_ref(id),
            grantor: principal(grantor),
            delegate: principal(delegate),
            audience: AuthorizationAudience::new("test-audience").unwrap(),
            operations: [AuthorizationOperation::MemoryReadVersion]
                .into_iter()
                .collect(),
            scopes: ScopeSet::new(vec![scope("scope-1")]).unwrap(),
            issued_at: Timestamp::new("2026-01-01T00:00:00Z").unwrap(),
            expires_at: Timestamp::new("2027-01-01T00:00:00Z").unwrap(),
            allow_further_delegation: further,
            owner_preserved: true,
        }
    }

    fn chain(links: Vec<DelegationGrant>) -> DelegationChain {
        let mut grants = vec![grant("root", "A", "B", true)];
        grants.extend(links);
        DelegationChain { grants }
    }

    #[test]
    fn valid_two_hop_chain_succeeds() {
        assert!(validate_delegation_chain(&chain(vec![grant("second", "B", "C", true)])).is_ok());
    }

    #[test]
    fn empty_chain_is_rejected() {
        assert_eq!(
            validate_delegation_chain(&DelegationChain { grants: vec![] }),
            Err(DelegationError::EmptyChain)
        );
    }

    #[test]
    fn depth_exceeded_is_rejected() {
        let links = vec![
            grant("g1", "B", "C", true),
            grant("g2", "C", "D", true),
            grant("g3", "D", "E", true),
            grant("g4", "E", "F", true),
        ];
        assert_eq!(
            validate_delegation_chain(&chain(links)),
            Err(DelegationError::DepthExceeded)
        );
    }

    #[test]
    fn cycle_is_rejected() {
        assert_eq!(
            validate_delegation_chain(&chain(vec![grant("g1", "B", "A", true)])),
            Err(DelegationError::CycleDetected)
        );
    }

    #[test]
    fn further_delegation_denied_is_rejected() {
        let mut value = chain(vec![grant("g1", "B", "C", true)]);
        value.grants[0].allow_further_delegation = false;
        assert_eq!(
            validate_delegation_chain(&value),
            Err(DelegationError::FurtherDelegationDenied)
        );
    }

    #[test]
    fn ownership_transfer_is_rejected() {
        let mut value = chain(vec![grant("g1", "B", "C", true)]);
        value.grants[1].owner_preserved = false;
        assert_eq!(
            validate_delegation_chain(&value),
            Err(DelegationError::OwnershipTransferDenied)
        );
    }
}
