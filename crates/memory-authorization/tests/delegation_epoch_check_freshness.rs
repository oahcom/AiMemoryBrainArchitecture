//! FIX-2187b repro (public API only): a `DelegationEpochCheck` built once and
//! reused (or cloned) across an authority epoch advance still returns `Ok` on
//! `main`, so a superseded delegation chain keeps authorizing. Red before the
//! fix, green after.

use memory_authorization::{
    validate_delegation_validity_v2, AuthorizationAudience, AuthorizationAuthority,
    AuthorizationCapability, AuthorizationDecision, AuthorizationError, AuthorizationOperation,
    AuthorizationRequest, AuthorizationTarget, DelegationChainV2, DelegationDepthConfig,
    DelegationEpochCheck, DelegationGrant, DelegationGrantRef, DelegationGrantV2,
    DelegationValidityError, DelegationValidityTarget, InvalidationSeq, PermissionEpoch,
    PolicyDomain, PrincipalRef, ScopeSet, Timestamp,
};
use memory_domain::{IssuerId, OpaqueId, ScopeKind, ScopeRef};
use std::sync::atomic::{AtomicU64, Ordering};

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

fn dom(issuer: &str) -> PolicyDomain {
    PolicyDomain::new(
        OpaqueId::new("tenant-a").expect("valid tenant"),
        OpaqueId::new("subject-grants").expect("valid grant domain"),
        IssuerId::new(issuer).expect("valid issuer"),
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

fn two_hop(domain: &PolicyDomain, epoch: u64) -> DelegationChainV2 {
    let g = |id: &str, from: &str, to: &str| {
        DelegationGrantV2::new(
            grant(id, from, to),
            domain.clone(),
            PermissionEpoch::new(epoch),
        )
    };
    DelegationChainV2 {
        grants: vec![g("root", "A", "B"), g("second", "B", "C")],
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

/// Authority whose watermark is advanced in place, like a real registry.
struct AdvancingAuthority(AtomicU64);

impl AuthorizationAuthority for AdvancingAuthority {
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
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn permission_epoch_high_watermark(
        &self,
        _: &PolicyDomain,
    ) -> Result<(PermissionEpoch, InvalidationSeq), AuthorizationError> {
        Ok((
            PermissionEpoch::new(self.0.load(Ordering::SeqCst)),
            InvalidationSeq::new(0),
        ))
    }
}

#[test]
fn reused_epoch_check_rejects_a_superseded_chain() {
    let domain = dom("issuer-a");
    let authority = AdvancingAuthority(AtomicU64::new(1));
    let chain = two_hop(&domain, 1);
    let epochs = DelegationEpochCheck::fetch_from_authority(&authority, &domain).unwrap();
    let stale = epochs.clone();
    let depth = DelegationDepthConfig::new(2).unwrap();

    let first =
        validate_delegation_validity_v2(&chain, Some(&depth), &epochs, Some(&ts(NOW)), &target())
            .expect("epoch 1 chain is current at watermark 1");
    assert_eq!(first.chain_epoch, PermissionEpoch::new(1));

    authority.0.store(2, Ordering::SeqCst);

    let superseded = Err(DelegationValidityError::EpochSuperseded {
        chain_epoch: PermissionEpoch::new(1),
        current_epoch: PermissionEpoch::new(2),
    });
    // Concrete error, not `is_ok()`: the reused check and its clone must both
    // see the advanced watermark.
    assert_eq!(
        validate_delegation_validity_v2(&chain, Some(&depth), &epochs, Some(&ts(NOW)), &target()),
        superseded
    );
    assert_eq!(
        validate_delegation_validity_v2(&chain, Some(&depth), &stale, Some(&ts(NOW)), &target()),
        superseded
    );
}
