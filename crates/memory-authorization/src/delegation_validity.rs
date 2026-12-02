//! Delegation validity composition: section 3 rules 5-8 of
//! `09-security-governance/principal-actor-and-authorization-contract.md`, plus
//! the epoch cascade of canon section 13.
//!
//! Rule composition only: chain core, intersection, depth and cycle checks stay
//! in `delegation` and are reused, never duplicated.
//!
//! Revocation is not evaluated per grant on the v2 path. Canon section 13
//! requires one `PermissionEpoch` change to invalidate a whole authority
//! subtree, so a v2 chain is judged by a single comparison against the current
//! policy-domain epoch: below it, the entire chain is superseded; above it,
//! currency is unprovable. The v1 entry point keeps its granted-ref list
//! verbatim (Owner ruling O-6); no v2 path accepts such a list.

use crate::delegation::{
    validate_chain_depth, validate_delegation_chain, DelegationChain, DelegationChainV2,
    DelegationDepthConfig, DelegationError, DelegationGrantRef, EffectiveDelegation,
    EffectiveDelegationV2,
};
use crate::epoch_registry::{EpochError, PermissionEpochRegistry, PolicyDomain};
use crate::{
    AuthorizationAudience, AuthorizationOperation, PermissionEpoch, PrincipalRef, ScopeSet,
    Timestamp,
};
use std::fmt;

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
    ChainRevoked(DelegationGrantRef),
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
    /// The epoch dimension belongs to another policy domain (tenant, grant
    /// domain or issuer).
    PolicyDomainMismatch,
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

/// The registry and current epoch of exactly one policy domain.
///
/// The registry reference is retained so validation can perform a final
/// linearization check after the chain and target checks have succeeded.
/// There is no public constructor from a bare epoch.
#[derive(Clone)]
pub struct DelegationEpochCheck<'a> {
    registry: &'a PermissionEpochRegistry,
    domain: PolicyDomain,
    current_epoch: PermissionEpoch,
}

impl fmt::Debug for DelegationEpochCheck<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("DelegationEpochCheck")
            .field(
                "registry",
                &(self.registry as *const PermissionEpochRegistry),
            )
            .field("domain", &self.domain)
            .field("current_epoch", &self.current_epoch)
            .finish()
    }
}

impl PartialEq for DelegationEpochCheck<'_> {
    fn eq(&self, other: &Self) -> bool {
        std::ptr::eq(self.registry, other.registry)
            && self.domain == other.domain
            && self.current_epoch == other.current_epoch
    }
}

impl Eq for DelegationEpochCheck<'_> {}

impl<'a> DelegationEpochCheck<'a> {
    pub fn fetch(
        registry: &'a PermissionEpochRegistry,
        domain: &PolicyDomain,
    ) -> Result<Self, DelegationValidityError> {
        let current_epoch = registry
            .current_epoch(domain)
            .map_err(|_| DelegationValidityError::EpochIndeterminate)?;

        Ok(Self {
            registry,
            domain: domain.clone(),
            current_epoch,
        })
    }

    pub fn domain(&self) -> &PolicyDomain {
        &self.domain
    }

    pub const fn current_epoch(&self) -> PermissionEpoch {
        self.current_epoch
    }
}

/// v1 entry point: structure, depth ceiling, granted-ref list, expiry and
/// target binding. Signature and semantics are unchanged by Owner ruling O-6.
pub fn validate_delegation_validity(
    chain: &DelegationChain,
    revoked: &[DelegationGrantRef],
    now: Option<&Timestamp>,
    target: &DelegationValidityTarget,
) -> Result<EffectiveDelegation, DelegationValidityError> {
    let effective = validate_delegation_chain(chain)?;

    for grant in &chain.grants {
        if revoked.contains(&grant.grant_ref) {
            return Err(DelegationValidityError::ChainRevoked(
                grant.grant_ref.clone(),
            ));
        }
    }

    check_window_and_target(&effective, now, target)?;

    Ok(effective)
}

/// v2 entry point: the v1 rules plus the epoch cascade.
///
/// Fail-closed order:
/// 1. a missing or out-of-ceiling depth configuration stops the evaluation;
/// 2. every grant must share one policy domain and one epoch, that domain must
///    be the one the registry was read for, and the epoch must equal it;
/// 3. the shared chain core runs with the injected depth limit;
/// 4. expiry and target binding, as in v1;
/// 5. the registry linearization point is rechecked before returning success.
pub fn validate_delegation_validity_v2(
    chain: &DelegationChainV2,
    depth: Option<&DelegationDepthConfig>,
    epochs: &DelegationEpochCheck<'_>,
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
        return Err(DelegationValidityError::PolicyDomainMismatch);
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

    let now = now.ok_or(DelegationValidityError::Indeterminate)?;

    match epochs
        .registry
        .recheck_linearization(epochs.domain(), root.chain_epoch(), now.clone())
    {
        Ok(()) => {}
        Err(
            EpochError::PartitionGap
            | EpochError::UnknownDomain
            | EpochError::ClockRegression
            | EpochError::Regression
            | EpochError::SequenceGap
            | EpochError::EpochAhead,
        ) => {
            return Err(DelegationValidityError::EpochIndeterminate);
        }
        Err(EpochError::LinearizationStale) => {
            return match epochs.registry.current_epoch(epochs.domain()) {
                Ok(current) if current > root.chain_epoch() => {
                    Err(DelegationValidityError::EpochSuperseded {
                        chain_epoch: root.chain_epoch(),
                        current_epoch: current,
                    })
                }
                _ => Err(DelegationValidityError::EpochIndeterminate),
            };
        }
    }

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
    use crate::delegation::{DelegationGrant, DelegationGrantV2, MAX_DELEGATION_HARD_DEPTH};
    use crate::epoch_registry::{InvalidationEvent, InvalidationSeq};
    use memory_domain::{IssuerId, ScopeKind, ScopeRef};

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
            scope_id: memory_domain::OpaqueId::new(value).expect("valid scope id"),
            scope_kind: ScopeKind::User,
            namespace_key: "test".to_owned(),
        }
    }

    fn dom(issuer: &str) -> PolicyDomain {
        PolicyDomain::new(
            memory_domain::OpaqueId::new("tenant-a").expect("valid tenant"),
            memory_domain::OpaqueId::new("subject-grants").expect("valid grant domain"),
            IssuerId::new(issuer).expect("valid issuer"),
        )
    }

    fn grant(id: &str, grantor: &str, delegate: &str) -> DelegationGrant {
        DelegationGrant {
            grant_ref: DelegationGrantRef(memory_domain::OpaqueId::new(id).expect("valid ref")),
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

    /// A registry holding `domain` at epoch `1 + advances`, with a contiguous
    /// sequence stream starting at one.
    fn registry_at(domain: &PolicyDomain, advances: u64) -> PermissionEpochRegistry {
        let registry = PermissionEpochRegistry::new();
        registry
            .register_domain(domain.clone(), PermissionEpoch::new(1))
            .expect("register domain");
        for step in 1..=advances {
            registry
                .advance_epoch(InvalidationEvent {
                    domain: domain.clone(),
                    epoch: PermissionEpoch::new(1 + step),
                    sequence: InvalidationSeq::new(step),
                })
                .expect("advance epoch");
        }
        registry
    }

    fn v2_grant(
        id: &str,
        grantor: &str,
        delegate: &str,
        domain: &PolicyDomain,
        epoch: u64,
    ) -> DelegationGrantV2 {
        DelegationGrantV2::new(
            grant(id, grantor, delegate),
            domain.clone(),
            PermissionEpoch::new(epoch),
        )
    }

    fn two_hop(domain: &PolicyDomain, epoch: u64) -> DelegationChainV2 {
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
        domain: &PolicyDomain,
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
        let registry = registry_at(&domain, 0);
        let chain = two_hop(&domain, 1);
        assert!(v2(&chain, Some(&depth(2)), &registry, &domain).is_ok());

        registry
            .advance_epoch(InvalidationEvent {
                domain: domain.clone(),
                epoch: PermissionEpoch::new(2),
                sequence: InvalidationSeq::new(1),
            })
            .expect("advance");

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
        let registry = registry_at(&domain, 1);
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
        let other_tenant = PolicyDomain::new(
            memory_domain::OpaqueId::new("tenant-b").expect("valid tenant"),
            memory_domain::OpaqueId::new("subject-grants").expect("valid grant domain"),
            IssuerId::new("issuer-a").expect("valid issuer"),
        );

        // Every domain has a live watermark at the same epoch, so the rejection
        // below can only come from the domain boundary, not from a stale epoch.
        let registry = PermissionEpochRegistry::new();
        for domain in [&chain_domain, &other_issuer, &other_tenant] {
            registry
                .register_domain(domain.clone(), PermissionEpoch::new(1))
                .expect("register domain");
        }

        let chain = two_hop(&chain_domain, 1);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &other_issuer),
            Err(DelegationValidityError::PolicyDomainMismatch)
        );
        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &other_tenant),
            Err(DelegationValidityError::PolicyDomainMismatch)
        );
    }

    // The issuer dimension must partition policy domains on its own: same
    // tenant, same grant domain, same epoch value, different issuer.
    #[test]
    fn delegation_policy_domain_issuer_dimension_makes_the_epoch_not_applicable() {
        let chain_domain = dom("issuer-a");
        let other_issuer = dom("issuer-b");
        assert_ne!(chain_domain, other_issuer);

        let registry = PermissionEpochRegistry::new();
        registry
            .register_domain(chain_domain.clone(), PermissionEpoch::new(1))
            .expect("register domain");
        registry
            .register_domain(other_issuer.clone(), PermissionEpoch::new(1))
            .expect("register domain");

        let chain = two_hop(&chain_domain, 1);
        assert!(v2(&chain, Some(&depth(2)), &registry, &chain_domain).is_ok());

        // Equal epoch values on both sides: only the issuer boundary can
        // reject, and it must reject as a domain mismatch rather than cascade.
        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &other_issuer),
            Err(DelegationValidityError::PolicyDomainMismatch)
        );
    }

    #[test]
    fn delegation_epoch_ahead_of_the_watermark_is_indeterminate() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let chain = two_hop(&domain, 2);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &domain),
            Err(DelegationValidityError::EpochIndeterminate)
        );
    }

    #[test]
    fn delegation_epoch_mixed_across_grants_is_rejected() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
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
        let registry = registry_at(&domain, 0);
        let chain = two_hop(&domain, 1);

        assert_eq!(
            v2(&chain, None, &registry, &domain),
            Err(DelegationValidityError::DepthPolicyMissing)
        );
    }

    #[test]
    fn delegation_injected_depth_limit_is_enforced() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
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
        let registry = registry_at(&domain, 0);
        let unknown = dom("issuer-z");
        let chain = two_hop(&unknown, 1);

        assert_eq!(
            v2(&chain, Some(&depth(2)), &registry, &unknown),
            Err(DelegationValidityError::EpochIndeterminate)
        );
    }

    // Canon section 13: v2 invalidation is determined by the domain epoch,
    // not by a per-grant revocation list.
    #[test]
    fn epoch_cascade_ignores_per_grant_revocation_lists() {
        let domain = dom("issuer-a");
        let registry = registry_at(&domain, 0);
        let chain = DelegationChainV2 {
            grants: vec![
                v2_grant("root", "A", "B", &domain, 1),
                v2_grant("second", "B", "C", &domain, 1),
            ],
        };

        let effective = v2(&chain, Some(&depth(2)), &registry, &domain)
            .expect("the current domain epoch validates the entire chain");

        assert_eq!(effective.domain, domain);
        assert_eq!(effective.chain_epoch, PermissionEpoch::new(1));
        assert_eq!(effective.effective.delegate, principal("C"));
    }

    #[test]
    fn delegation_validity_valid_chain_succeeds() {
        let (chain, target) = fixture("2026-01-01T00:00:00Z", "2027-01-01T00:00:00Z");

        let effective =
            validate_delegation_validity(&chain, &[], Some(&now("2026-06-01T00:00:00Z")), &target)
                .expect("valid chain");

        assert_eq!(effective.delegate, principal("B"));
        assert_eq!(effective.issued_at, ts(ISSUED));
        assert_eq!(effective.expires_at, ts(EXPIRES));
        assert!(effective
            .operations
            .contains(&AuthorizationOperation::MemoryReadVersion));
        assert!(effective.scopes.contains_all(&[scope("scope-1")]));
        assert_eq!(effective.audience, target.audience);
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

    fn now(value: &str) -> Timestamp {
        Timestamp::new(value).unwrap()
    }

    fn fixture(issued: &str, expires: &str) -> (DelegationChain, DelegationValidityTarget) {
        (
            DelegationChain {
                grants: vec![DelegationGrant {
                    grant_ref: DelegationGrantRef(
                        memory_domain::OpaqueId::new("root").expect("valid ref"),
                    ),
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
                }],
            },
            DelegationValidityTarget {
                expected_delegate: principal("B"),
                operation: AuthorizationOperation::MemoryReadVersion,
                required_scope_set: ScopeSet::new(vec![scope("scope-1")]).unwrap(),
                audience: AuthorizationAudience::new("test-audience").unwrap(),
            },
        )
    }
}
