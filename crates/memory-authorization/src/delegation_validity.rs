//! Delegation validity composition: section 3 rules 5-8 of
//! `09-security-governance/principal-actor-and-authorization-contract.md`, plus
//! the epoch cascade of canon section 13.
//!
//! Rule composition only: chain core, intersection, depth and cycle checks stay
//! in `delegation` and are reused, never duplicated.
//!
//! Revocation is not evaluated per grant. Canon section 13 requires one
//! `PermissionEpoch` change to invalidate a whole authority subtree, so a chain
//! is judged by a single comparison against the current domain epoch: below it,
//! the entire chain is superseded; above it, currency is unprovable. There is
//! deliberately no per-grant revocation list and no equivalent fallback path.

use crate::delegation::{
    validate_chain_depth, validate_delegation_chain, DelegationChain, DelegationChainV2,
    DelegationDepthConfig, DelegationError, EffectiveDelegation, EffectiveDelegationV2,
};
use crate::epoch_registry::{EpochDomain, PermissionEpochRegistry};
use crate::{
    AuthorizationAudience, AuthorizationOperation, PermissionEpoch, PrincipalRef, ScopeSet,
    Timestamp,
};

/// What the chain is being asked to authorize.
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
    ChainExpired,
    ChainNotYetValid,
    Indeterminate,
    TargetPrincipalMismatch,
    TargetOperationNotGranted,
    TargetScopeNotGranted,
    TargetAudienceMismatch,
    /// No depth configuration was injected (Owner ruling O-7).
    DepthPolicyMissing,
    DepthPolicyInvalid,
    DepthPolicyExceedsHardCeiling,
    /// Grants in one chain disagree on domain or epoch.
    MixedEpochChain,
    /// The epoch dimension belongs to another domain or issuer.
    EpochDomainMismatch,
    /// `chain_epoch < current_domain_epoch`: the whole chain is superseded.
    EpochSuperseded {
        chain_epoch: PermissionEpoch,
        current_epoch: PermissionEpoch,
    },
    /// `chain_epoch > current_domain_epoch`, or the watermark is unprovable.
    EpochIndeterminate,
}

impl From<DelegationError> for DelegationValidityError {
    fn from(error: DelegationError) -> Self {
        Self::Chain(error)
    }
}

/// The current epoch of exactly one domain, read once from the registry.
///
/// There is no public constructor from a bare epoch: the value must come from
/// [`PermissionEpochRegistry::watermark`], so a caller cannot present a stale
/// watermark as current.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DelegationEpochCheck {
    domain: EpochDomain,
    current_epoch: PermissionEpoch,
}

impl DelegationEpochCheck {
    pub fn fetch(
        registry: &PermissionEpochRegistry,
        domain: &EpochDomain,
    ) -> Result<Self, DelegationValidityError> {
        let (current_epoch, _seq) = registry
            .watermark(domain)
            .map_err(|_| DelegationValidityError::EpochIndeterminate)?;

        Ok(Self {
            domain: domain.clone(),
            current_epoch,
        })
    }

    pub fn domain(&self) -> &EpochDomain {
        &self.domain
    }

    pub const fn current_epoch(&self) -> PermissionEpoch {
        self.current_epoch
    }
}

/// v1 entry point: structure, depth ceiling, expiry and target binding.
pub fn validate_delegation_validity(
    chain: &DelegationChain,
    now: Option<&Timestamp>,
    target: &DelegationValidityTarget,
) -> Result<EffectiveDelegation, DelegationValidityError> {
    let effective = validate_delegation_chain(chain)?;

    check_window_and_target(&effective, now, target)?;

    Ok(effective)
}

/// v2 entry point: the v1 rules plus the epoch cascade.
///
/// Fail-closed order:
/// 1. a missing or out-of-ceiling depth configuration stops the evaluation;
/// 2. every grant must share one domain and one epoch, that domain must be the
///    one the watermark was read for, and the epoch must equal it — one
///    comparison, no per-grant lookup;
/// 3. the shared chain core runs with the injected depth limit;
/// 4. expiry and target binding, as in v1.
pub fn validate_delegation_validity_v2(
    chain: &DelegationChainV2,
    depth: Option<&DelegationDepthConfig>,
    epochs: &DelegationEpochCheck,
    now: Option<&Timestamp>,
    target: &DelegationValidityTarget,
) -> Result<EffectiveDelegationV2, DelegationValidityError> {
    let limit = depth
        .ok_or(DelegationValidityError::DepthPolicyMissing)?
        .checked_limit()?;

    let root = chain
        .grants
        .first()
        .ok_or(DelegationValidityError::Chain(DelegationError::EmptyChain))?;

    if chain
        .grants
        .iter()
        .any(|grant| grant.domain() != root.domain() || grant.chain_epoch() != root.chain_epoch())
    {
        return Err(DelegationValidityError::MixedEpochChain);
    }

    if root.domain() != epochs.domain() {
        return Err(DelegationValidityError::EpochDomainMismatch);
    }

    match root.chain_epoch().cmp(&epochs.current_epoch()) {
        std::cmp::Ordering::Less => {
            return Err(DelegationValidityError::EpochSuperseded {
                chain_epoch: root.chain_epoch(),
                current_epoch: epochs.current_epoch(),
            });
        }
        std::cmp::Ordering::Greater => return Err(DelegationValidityError::EpochIndeterminate),
        std::cmp::Ordering::Equal => {}
    }

    let grants: Vec<&crate::delegation::DelegationGrant> =
        chain.grants.iter().map(|grant| grant.as_v1()).collect();
    let effective = validate_chain_depth(&grants, limit)?;

    check_window_and_target(&effective, now, target)?;

    Ok(EffectiveDelegationV2 {
        effective,
        domain: root.domain().clone(),
        chain_epoch: root.chain_epoch(),
    })
}

fn check_window_and_target(
    effective: &EffectiveDelegation,
    now: Option<&Timestamp>,
    target: &DelegationValidityTarget,
) -> Result<(), DelegationValidityError> {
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

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::delegation::{
        DelegationGrant, DelegationGrantRef, DelegationGrantV2, MAX_DELEGATION_HARD_DEPTH,
    };
    use memory_domain::{OpaqueId, ScopeKind, ScopeRef};

    const T0: &str = "2026-12-01T00:00:00Z";
    const T1: &str = "2026-12-01T00:00:01Z";
    const T2: &str = "2026-12-01T00:00:02Z";
    const NOW: &str = "2026-06-01T00:00:00Z";
    const ISSUED: &str = "2026-01-01T00:00:00Z";
    const EXPIRES: &str = "2027-01-01T00:00:00Z";

    fn ts(value: &str) -> Timestamp {
        Timestamp::new(value).expect("valid timestamp")
    }

    fn principal(value: &str) -> PrincipalRef {
        PrincipalRef::new(value).expect("valid principal")
    }

    fn scope(value: &str) -> ScopeRef {
        ScopeRef {
            scope_id: OpaqueId::new(value).expect("valid scope id"),
            scope_kind: ScopeKind::User,
            namespace_key: "test".to_owned(),
        }
    }

    fn dom(issuer: &str) -> EpochDomain {
        EpochDomain::new("tenant-a", "subject-grants", issuer).expect("valid domain")
    }

    fn grant(id: &str, grantor: &str, delegate: &str) -> DelegationGrant {
        DelegationGrant {
            grant_ref: DelegationGrantRef(OpaqueId::new(id).expect("valid grant ref")),
            grantor: principal(grantor),
            delegate: principal(delegate),
            audience: AuthorizationAudience::new("test-audience").expect("valid audience"),
            operations: [AuthorizationOperation::MemoryReadVersion]
                .into_iter()
                .collect(),
            scopes: ScopeSet::new(vec![scope("scope-1")]).expect("valid scope set"),
            issued_at: ts(ISSUED),
            expires_at: ts(EXPIRES),
            allow_further_delegation: true,
            owner_preserved: true,
        }
    }

    fn target() -> DelegationValidityTarget {
        DelegationValidityTarget {
            expected_delegate: principal("C"),
            operation: AuthorizationOperation::MemoryReadVersion,
            required_scope_set: ScopeSet::new(vec![scope("scope-1")]).expect("valid scope set"),
            audience: AuthorizationAudience::new("test-audience").expect("valid audience"),
        }
    }

    fn registry_at(domain: &EpochDomain, advances: usize) -> PermissionEpochRegistry {
        let registry = PermissionEpochRegistry::new();
        let stamps = [T0, T1, T2];
        for at in stamps.iter().take(advances) {
            registry.advance(domain, &ts(at)).expect("advance");
        }
        registry
    }

    fn v2_grant(
        id: &str,
        grantor: &str,
        delegate: &str,
        domain: &EpochDomain,
        epoch: u64,
    ) -> DelegationGrantV2 {
        DelegationGrantV2::new(
            grant(id, grantor, delegate),
            domain.clone(),
            PermissionEpoch::new(epoch),
        )
    }

    fn two_hop(domain: &EpochDomain, epoch: u64) -> DelegationChainV2 {
        DelegationChainV2 {
            grants: vec![
                v2_grant("root", "A", "B", domain, epoch),
                v2_grant("second", "B", "C", domain, epoch),
            ],
        }
    }

    fn v2(
        chain: &DelegationChainV2,
        depth: Option<&DelegationDepthConfig>,
        registry: &PermissionEpochRegistry,
        domain: &EpochDomain,
    ) -> Result<EffectiveDelegationV2, DelegationValidityError> {
        let epochs = DelegationEpochCheck::fetch(registry, domain)?;
        validate_delegation_validity_v2(chain, depth, &epochs, Some(&ts(NOW)), &target())
    }

    fn depth(limit: usize) -> DelegationDepthConfig {
        DelegationDepthConfig::new(limit).expect("limit inside the ceiling")
    }

    #[test]
    fn delegation_epoch_advance_supersedes_the_whole_chain_including_descendants() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 1);
        let chain = two_hop(&domain, 1);
        assert!(v2(&chain, Some(&depth(2)), &registry, &domain).is_ok());

        let (epoch, _) = registry.advance(&domain, &ts(T1)).expect("advance");
        assert_eq!(epoch, PermissionEpoch::new(2));

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::EpochSuperseded {
                chain_epoch: PermissionEpoch::new(1),
                current_epoch: PermissionEpoch::new(2),
            })
        );
    }

    #[test]
    fn delegation_epoch_supersession_does_not_depend_on_descendant_expiry() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 2);
        let mut chain = two_hop(&domain, 1);
        for grant in &mut chain.grants {
            let v1 = grant.as_v1();
            assert_eq!(v1.expires_at, ts(EXPIRES));
        }
        // The descendant is far from expiry and still dies with the epoch.
        chain.grants[1] = DelegationGrantV2::new(
            DelegationGrant {
                expires_at: ts("2030-01-01T00:00:00Z"),
                ..grant("second", "B", "C")
            },
            domain.clone(),
            PermissionEpoch::new(1),
        );
        assert!(ts("2030-01-01T00:00:00Z") > ts(NOW));

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::EpochSuperseded {
                chain_epoch: PermissionEpoch::new(1),
                current_epoch: PermissionEpoch::new(2),
            })
        );
    }

    #[test]
    fn delegation_epoch_from_another_domain_or_issuer_is_not_applicable() {
        let chain_domain = dom("issuer-a");
        let other_issuer = dom("issuer-b");
        let other_tenant =
            EpochDomain::new("tenant-b", "subject-grants", "issuer-a").expect("valid domain");

        // Every domain has a live watermark at the same epoch, so the rejection
        // below can only come from the domain boundary, not from a stale epoch.
        let registry = PermissionEpochRegistry::new();
        for domain in [&chain_domain, &other_issuer, &other_tenant] {
            registry.advance(domain, &ts(T0)).expect("advance");
        }

        let chain = two_hop(&chain_domain, 1);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &other_issuer),
            Err(DelegationValidityError::EpochDomainMismatch)
        );
        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &other_tenant),
            Err(DelegationValidityError::EpochDomainMismatch)
        );
    }

    #[test]
    fn delegation_epoch_ahead_of_the_watermark_is_indeterminate() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 1);
        let chain = two_hop(&domain, 2);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::EpochIndeterminate)
        );
    }

    #[test]
    fn delegation_epoch_mixed_across_grants_is_rejected() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 1);
        let chain = DelegationChainV2 {
            grants: vec![
                v2_grant("root", "A", "B", &domain, 1),
                v2_grant("second", "B", "C", &domain, 0),
            ],
        };

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::MixedEpochChain)
        );
    }

    #[test]
    fn delegation_missing_depth_config_fails_closed() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 1);
        let chain = two_hop(&domain, 1);

        assert_eq!(
            v2(&chain, None, &registry, &domain),
            Err(DelegationValidityError::DepthPolicyMissing)
        );
    }

    #[test]
    fn delegation_injected_depth_limit_is_enforced() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 1);
        let chain = two_hop(&domain, 1);

        assert_eq!(
            v2(&chain, Some(&depth(1)), &registry, &domain),
            Err(DelegationValidityError::Chain(
                DelegationError::DepthExceeded
            ))
        );
        assert!(v2(
            &chain,
            Some(&depth(MAX_DELEGATION_HARD_DEPTH)),
            &registry,
            &domain
        )
        .is_ok());
    }

    #[test]
    fn delegation_unknown_domain_watermark_is_indeterminate() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 1);
        let unknown = dom("issuer-z");
        let chain = two_hop(&unknown, 1);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &unknown),
            Err(DelegationValidityError::EpochIndeterminate)
        );
    }

    #[test]
    fn delegation_validity_valid_chain_succeeds() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 1);
        let chain = DelegationChain {
            grants: vec![grant("root", "A", "B")],
        };
        let target = DelegationValidityTarget {
            expected_delegate: principal("B"),
            ..target()
        };

        assert!(validate_delegation_validity(&chain, Some(&ts(NOW)), &target).is_ok());
        assert!(validate_delegation_validity_v2(
            &DelegationChainV2 {
                grants: vec![v2_grant("root", "A", "B", &domain, 1)]
            },
            Some(&depth(1)),
            &DelegationEpochCheck::fetch(&registry, &domain).expect("watermark"),
            Some(&ts(NOW)),
            &target
        )
        .is_ok());
    }

    #[test]
    fn delegation_validity_missing_now_is_indeterminate() {
        let chain = DelegationChain {
            grants: vec![grant("root", "A", "B")],
        };

        assert_eq!(
            validate_delegation_validity(&chain, None, &target()),
            Err(DelegationValidityError::Indeterminate)
        );
    }

    #[test]
    fn delegation_validity_expired_chain_is_rejected() {
        let chain = DelegationChain {
            grants: vec![DelegationGrant {
                issued_at: ts("2025-01-01T00:00:00Z"),
                expires_at: ts("2026-01-01T00:00:00Z"),
                ..grant("root", "A", "B")
            }],
        };

        assert_eq!(
            validate_delegation_validity(&chain, Some(&ts(NOW)), &target()),
            Err(DelegationValidityError::ChainExpired)
        );
    }

    #[test]
    fn delegation_validity_not_yet_valid_chain_is_rejected() {
        let chain = DelegationChain {
            grants: vec![DelegationGrant {
                issued_at: ts("2027-01-01T00:00:00Z"),
                expires_at: ts("2028-01-01T00:00:00Z"),
                ..grant("root", "A", "B")
            }],
        };

        assert_eq!(
            validate_delegation_validity(&chain, Some(&ts(NOW)), &target()),
            Err(DelegationValidityError::ChainNotYetValid)
        );
    }

    #[test]
    fn delegation_validity_target_principal_and_scope_mismatch_are_rejected() {
        let chain = DelegationChain {
            grants: vec![grant("root", "A", "B")],
        };

        let mut target = target();
        target.expected_delegate = principal("C");
        assert_eq!(
            validate_delegation_validity(&chain, Some(&ts(NOW)), &target),
            Err(DelegationValidityError::TargetPrincipalMismatch)
        );

        target.expected_delegate = principal("B");
        target.required_scope_set = ScopeSet::new(vec![scope("scope-2")]).expect("valid scope set");
        assert_eq!(
            validate_delegation_validity(&chain, Some(&ts(NOW)), &target),
            Err(DelegationValidityError::TargetScopeNotGranted)
        );
    }
}
