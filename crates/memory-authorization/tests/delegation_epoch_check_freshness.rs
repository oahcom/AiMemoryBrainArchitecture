//! A `DelegationEpochCheck` must not outlive the watermark it was taken from.
//!
//! Canon section 13 makes one `PermissionEpoch` change invalidate a whole
//! authority subtree. A check that is fetched once and then consulted after the
//! domain has advanced must therefore refuse the superseded chain instead of
//! answering `Ok` from its own snapshot; and a partition the registry has
//! already declared gapped has no provable watermark at all.

use memory_authorization::{
    validate_delegation_validity_v2, AuthorizationAudience, AuthorizationOperation,
    DelegationChainV2, DelegationDepthConfig, DelegationEpochCheck, DelegationGrant,
    DelegationGrantRef, DelegationGrantV2, DelegationValidityError, DelegationValidityTarget,
    InvalidationEvent, InvalidationSeq, PermissionEpoch, PermissionEpochRegistry, PolicyDomain,
    PrincipalRef, ScopeSet, Timestamp,
};
use memory_domain::{IssuerId, OpaqueId, ScopeKind, ScopeRef};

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

fn domain() -> PolicyDomain {
    PolicyDomain::new(
        OpaqueId::new("tenant-a").expect("valid tenant"),
        OpaqueId::new("subject-grants").expect("valid grant domain"),
        IssuerId::new("issuer-a").expect("valid issuer"),
    )
}

fn grant(id: &str, grantor: &str, delegate: &str) -> DelegationGrant {
    DelegationGrant {
        grant_ref: DelegationGrantRef(OpaqueId::new(id).expect("valid ref")),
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

fn chain(domain: &PolicyDomain, epoch: u64) -> DelegationChainV2 {
    DelegationChainV2 {
        grants: vec![
            DelegationGrantV2::new(
                grant("root", "A", "B"),
                domain.clone(),
                PermissionEpoch::new(epoch),
            ),
            DelegationGrantV2::new(
                grant("second", "B", "C"),
                domain.clone(),
                PermissionEpoch::new(epoch),
            ),
        ],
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

fn registry_at(domain: &PolicyDomain, epoch: u64) -> PermissionEpochRegistry {
    let registry = PermissionEpochRegistry::new();
    registry
        .register_domain(domain.clone(), PermissionEpoch::new(epoch))
        .expect("register domain");
    registry
}

#[test]
fn superseded_chain_is_refused_even_though_the_epoch_check_was_fetched_first() {
    let domain = domain();
    let registry = registry_at(&domain, 1);
    let chain = chain(&domain, 1);

    let epochs = DelegationEpochCheck::fetch(&registry, &domain).expect("watermark");
    assert_eq!(epochs.current_epoch(), PermissionEpoch::new(1));
    assert!(
        validate_delegation_validity_v2(
            &chain,
            Some(&DelegationDepthConfig::new(2).expect("depth")),
            &epochs,
            Some(&ts(NOW)),
            &target(),
        )
        .is_ok(),
        "the chain is valid under the epoch it was issued in"
    );

    // One invalidation event supersedes the whole subtree.
    registry
        .advance_epoch(InvalidationEvent {
            domain: domain.clone(),
            epoch: PermissionEpoch::new(2),
            sequence: InvalidationSeq::new(1),
        })
        .expect("advance");

    assert_eq!(
        validate_delegation_validity_v2(
            &chain,
            Some(&DelegationDepthConfig::new(2).expect("depth")),
            &epochs,
            Some(&ts(NOW)),
            &target(),
        ),
        Err(DelegationValidityError::EpochSuperseded {
            chain_epoch: PermissionEpoch::new(1),
            current_epoch: PermissionEpoch::new(2),
        }),
        "a reused epoch check must not vouch for a superseded chain"
    );
}

#[test]
fn gapped_partition_has_no_provable_epoch() {
    let domain = domain();
    let registry = registry_at(&domain, 1);
    let chain = chain(&domain, 1);
    registry
        .set_partition_gap(&domain, true)
        .expect("set partition gap");

    // A gapped partition has no provable watermark, so the check cannot even be
    // taken: fail-closed has to happen before any chain is judged against it.
    assert_eq!(
        DelegationEpochCheck::fetch(&registry, &domain),
        Err(DelegationValidityError::EpochIndeterminate),
        "a gapped partition cannot certify epoch currency"
    );

    // And the chain itself is still judged as superseded/unprovable rather than
    // accepted when a caller holds a check taken before the gap.
    let before_gap = registry_at(&domain, 1);
    let stale = DelegationEpochCheck::fetch(&before_gap, &domain).expect("watermark");
    before_gap
        .set_partition_gap(&domain, true)
        .expect("set partition gap");
    assert_eq!(
        validate_delegation_validity_v2(
            &chain,
            Some(&DelegationDepthConfig::new(2).expect("depth")),
            &stale,
            Some(&ts(NOW)),
            &target(),
        ),
        Err(DelegationValidityError::EpochIndeterminate),
        "a gap declared after the check was taken must not be ignored"
    );
}
