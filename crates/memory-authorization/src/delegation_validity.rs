//! Delegation validity composition: section 3 rules 5-8 of
//! `09-security-governance/principal-actor-and-authorization-contract.md`.
//!
//! Rule composition only: chain core, intersection, depth and cycle checks
//! stay in `delegation` and are reused, never duplicated.

use memory_domain::scope_set_contains_all;

use crate::delegation::{
    validate_delegation_chain, DelegationChain, DelegationError, DelegationGrantRef,
};
use crate::{AuthorizationTarget, Timestamp};

/// Validates a delegation chain for the request it is used to serve.
///
/// Fail-closed:
/// - rule 5: a revoked grant invalidates every grant delegated below it;
/// - rule 6: expiry, not-yet-valid and uncertain (unverified) chains block;
/// - rule 7: delegation never transfers ownership, so every grant and the
///   effective capability must keep the root ownership scope;
/// - rule 8: break-glass is not implicit superuser, so the effective
///   capability must bind to the target principal, audience and scopes.
pub fn validate_delegation_validity(
    chain: &DelegationChain,
    revoked: impl Fn(&DelegationGrantRef) -> bool,
    now: &Timestamp,
    target: &AuthorizationTarget,
) -> Result<(), DelegationError> {
    let effective = validate_delegation_chain(chain)?;
    let leaf = chain.grants.last().ok_or(DelegationError::DenyByDefault)?;

    // Rule 5: revocation of any upstream grant kills the whole dependent chain.
    if chain.grants.iter().any(|grant| revoked(&grant.id)) {
        return Err(DelegationError::ChainRevoked);
    }
    // Rule 6: expiry and not-yet-valid block the operation. Uncertain issuance
    // is already rejected by validate_delegation_chain as Indeterminate.
    if effective.expires_at.is_expired_at(now) {
        return Err(DelegationError::ChainExpired);
    }
    if now < &effective.not_before {
        return Err(DelegationError::ChainNotYetValid);
    }
    // Rule 7: ownership is never transferred or narrowed anywhere in the chain.
    if chain
        .grants
        .iter()
        .any(|grant| grant.ownership_scope != leaf.ownership_scope)
        || effective.ownership_scope != leaf.ownership_scope
    {
        return Err(DelegationError::OwnershipTransferDenied);
    }
    // Rule 8: no implicit superuser. The capability must be bound to the
    // requesting principal, audience and required scopes.
    if effective.delegate.actor_id.as_str() != target.expected_principal.as_str() {
        return Err(DelegationError::PrincipalMismatch);
    }
    if effective.audience.as_str() != target.audience.as_str() {
        return Err(DelegationError::AudienceMismatch);
    }
    if target.required_scope_set.is_empty()
        || !scope_set_contains_all(
            &leaf.applicability_scopes,
            target.required_scope_set.scopes(),
        )
    {
        return Err(DelegationError::ScopeNotGranted);
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::delegation::{DelegationGrant, DelegationGrantRef};
    use crate::{
        AuthorizationAudience, AuthorizationOperation, AuthorizationResourceRef, PrincipalRef,
        ScopeSet,
    };
    use memory_domain::{ActorRef, OpaqueId, ScopeKind, ScopeRef};

    const FROM: &str = "2026-11-27T12:00:00Z";
    const UNTIL: &str = "2026-11-27T13:00:00Z";

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }

    fn actor(value: &str) -> ActorRef {
        ActorRef {
            actor_id: id(value),
        }
    }

    fn scope(value: &str) -> ScopeRef {
        ScopeRef {
            scope_id: id(value),
            scope_kind: ScopeKind::User,
            namespace_key: "tenant-ns".to_owned(),
        }
    }

    fn at(value: &str) -> Timestamp {
        Timestamp::new(value).unwrap()
    }

    fn root() -> DelegationGrant {
        DelegationGrant {
            id: DelegationGrantRef::new("grant-root", 1).unwrap(),
            grantor: actor("actor-owner"),
            delegate: actor("actor-agent-a"),
            allowed_actions: vec![id("memory.read")],
            ownership_scope: scope("tenant-root"),
            applicability_scopes: vec![scope("project-a")],
            audience: Some(id("audience-memory")),
            purpose: Some(id("purpose-recall")),
            window: Some((at(FROM), at(UNTIL))),
            can_further_delegate: true,
            parent: None,
            issuance_verified: true,
        }
    }

    fn current() -> DelegationChain {
        DelegationChain::new(vec![root()])
    }

    fn target(required: &[ScopeRef]) -> AuthorizationTarget {
        AuthorizationTarget::new(
            PrincipalRef::new("actor-agent-a").unwrap(),
            AuthorizationOperation::MemoryReadVersion,
            AuthorizationResourceRef::new("memory-1").unwrap(),
            ScopeSet::new(required.to_vec()).unwrap(),
            AuthorizationAudience::new("audience-memory").unwrap(),
        )
    }

    fn validate(
        chain: &DelegationChain,
        revoked: impl Fn(&DelegationGrantRef) -> bool,
        now: &Timestamp,
        target: &AuthorizationTarget,
    ) -> Result<(), DelegationError> {
        validate_delegation_validity(chain, revoked, now, target)
    }

    // Rule 5: revoking an upstream grant invalidates the dependent delegation.
    #[test]
    fn delegation_validity_rejects_revoked_upstream() {
        let chain = current();
        let root_id = chain.grants[0].id.clone();

        assert_eq!(
            validate(
                &chain,
                |grant| grant == &root_id,
                &at(FROM),
                &target(&[scope("project-a")])
            ),
            Err(DelegationError::ChainRevoked)
        );
        assert_eq!(
            validate(&chain, |_| false, &at(FROM), &target(&[scope("project-a")])),
            Ok(())
        );
    }

    // Rule 6: expiry and not-yet-valid block the operation.
    #[test]
    fn delegation_validity_rejects_expired_and_not_yet_valid() {
        let chain = current();
        let target = target(&[scope("project-a")]);

        assert_eq!(
            validate(&chain, |_| false, &at(UNTIL), &target),
            Err(DelegationError::ChainExpired)
        );
        assert_eq!(
            validate(&chain, |_| false, &at("2026-11-27T11:00:00Z"), &target),
            Err(DelegationError::ChainNotYetValid)
        );
    }

    // Rule 6: uncertainty about issuance blocks even inside the window.
    #[test]
    fn delegation_validity_rejects_indeterminate_chain() {
        let mut unverified = root();
        unverified.issuance_verified = false;
        let chain = DelegationChain::new(vec![unverified]);

        assert_eq!(
            validate(&chain, |_| false, &at(FROM), &target(&[scope("project-a")])),
            Err(DelegationError::Indeterminate)
        );
    }

    // Rule 7: delegation never transfers ownership.
    #[test]
    fn delegation_validity_preserves_ownership_invariant() {
        let chain = current();
        assert_eq!(
            validate(&chain, |_| false, &at(FROM), &target(&[scope("project-a")])),
            Ok(())
        );
        assert_eq!(
            validate_delegation_chain(&chain).unwrap().ownership_scope,
            scope("tenant-root")
        );

        let parent = root();
        let transferred = DelegationGrant {
            id: DelegationGrantRef::new("grant-child", 1).unwrap(),
            grantor: actor("actor-agent-a"),
            delegate: actor("actor-agent-b"),
            parent: Some(parent.id.clone()),
            ownership_scope: scope("tenant-other"),
            ..root()
        };
        let chain = DelegationChain::new(vec![parent, transferred]);

        assert_eq!(
            validate(&chain, |_| false, &at(FROM), &target(&[scope("project-a")])),
            Err(DelegationError::OwnershipTransferDenied)
        );
    }

    // Rule 8: break-glass is not an implicit superuser capability.
    #[test]
    fn delegation_validity_break_glass_requires_bounded_target() {
        let chain = current();

        // An unrelated principal cannot borrow the delegated capability.
        let mut foreign = target(&[scope("project-a")]);
        foreign.expected_principal = PrincipalRef::new("actor-admin").unwrap();
        assert_eq!(
            validate(&chain, |_| false, &at(FROM), &foreign),
            Err(DelegationError::PrincipalMismatch)
        );

        // A scope outside the granted applicability is not implicitly allowed.
        assert_eq!(
            validate(&chain, |_| false, &at(FROM), &target(&[scope("project-b")])),
            Err(DelegationError::ScopeNotGranted)
        );

        // An empty required scope set is not a wildcard either.
        assert_eq!(
            validate(&chain, |_| false, &at(FROM), &target(&[])),
            Err(DelegationError::ScopeNotGranted)
        );
    }
}
