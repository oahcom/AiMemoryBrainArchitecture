//! Owner ruling O-4: the crate root re-exports a reviewed whitelist, and the
//! module namespaces stay private.
//!
//! This file imports only symbols from the ruling's table. If a module is
//! re-exported as `pub mod`, or a whitelisted symbol stops being reachable,
//! this integration test stops compiling. The complementary privacy proof is
//! the `compile_fail` doctest on the module block in `lib.rs`: a private module
//! path such as `memory_authorization::revocation::RevocationKind` is not
//! nameable from outside the crate.

use std::mem::size_of;

use memory_domain::OpaqueId;

use memory_authorization::{
    enforce_obligations, evaluate_revocation, evaluate_revocation_v2, AuthorizationResourceRef,
    BoundaryAttestation, CapabilityClaimedObligations, EpochAssessment, EpochDomain,
    EpochRegistryError, FenceAdmissionReceipt, FenceOperation, FenceTimeBounds, ForgetFence,
    ForgetFenceError, ForgetFenceState, Obligation, ObligationError, ObligationReceipt,
    ObligationSet, PermissionEpoch, PermissionEpochRegistry, ReasonCode, RevocationBinding,
    RevocationError, RevocationEventSeq, RevocationHandle, RevocationHandleV2, RevocationKind,
    RevocationSnapshot, RevocationSnapshotV2, RevocationState, RevocationVerdict, Timestamp,
};

fn ts(value: &str) -> Timestamp {
    Timestamp::new(value).expect("valid timestamp")
}

#[test]
fn exported_epoch_registry_surface_is_usable() {
    let registry = PermissionEpochRegistry::new();
    let domain = EpochDomain::new("tenant-a", "subject-grants", "issuer-a").expect("valid domain");

    assert_eq!(domain.tenant(), "tenant-a");
    assert_eq!(domain.grant_domain(), "subject-grants");
    assert_eq!(domain.issuer(), "issuer-a");

    let (epoch, sequence) = registry
        .advance(&domain, &ts("2026-12-01T00:00:00Z"))
        .expect("advance");

    assert_eq!(epoch, PermissionEpoch::new(1));
    assert!(sequence.belongs_to(&domain));
    assert_eq!(registry.watermark(&domain).expect("watermark").1, sequence);
    assert_eq!(
        registry.assess(&domain, epoch, Some(&sequence)),
        EpochAssessment::Current
    );
    assert_eq!(
        EpochDomain::new("", "subject-grants", "issuer-a"),
        Err(EpochRegistryError::InvalidDomain)
    );
}

#[test]
fn exported_forget_fence_surface_is_usable() {
    let resource = AuthorizationResourceRef::new("memory-1").expect("valid resource");
    let mut fence = ForgetFence::new();

    let state = fence.state(&resource);

    assert_eq!(state, ForgetFenceState::Inactive);
    assert!(!state.is_blocking());

    let bounds = FenceTimeBounds {
        not_before: None,
        expires_at: None,
    };

    assert_eq!(
        bounds.validate(None),
        Err(ForgetFenceError::MissingTimestamp)
    );

    let operation = FenceOperation::Read;

    assert!(matches!(operation, FenceOperation::Read));
    assert!(size_of::<FenceAdmissionReceipt>() > 0);

    fence.set_state(resource, ForgetFenceState::Active);
}

#[test]
fn exported_obligation_surface_is_usable() {
    let required = ObligationSet::new([Obligation::AuditRequired, Obligation::Minimize]);
    let claimed = CapabilityClaimedObligations::new([Obligation::AuditRequired]);

    assert!(claimed.claimed().contains(&Obligation::AuditRequired));

    let partial = BoundaryAttestation::attest([Obligation::AuditRequired]);

    assert_eq!(
        enforce_obligations(&required, &partial),
        Err(ObligationError::Unsatisfied(Obligation::Minimize))
    );

    let full = BoundaryAttestation::attest([Obligation::AuditRequired, Obligation::Minimize]);
    let receipt = enforce_obligations(&required, &full).expect("enforced");

    assert_eq!(receipt.satisfied().obligations().count(), 2);
    assert_eq!(receipt.audit_detail("sensitive"), "[minimized]");
    assert!(size_of::<ObligationReceipt>() > 0);
}

#[test]
fn exported_revocation_surface_is_usable() {
    let handle = RevocationHandle::new(
        RevocationKind::Credential,
        OpaqueId::new("credential-1").expect("valid id"),
    );
    let mut snapshot = RevocationSnapshot::new(PermissionEpoch::new(2), PermissionEpoch::new(1));

    snapshot.insert(handle.clone(), RevocationState::Active);

    let now = ts("2026-12-01T00:00:00Z");
    let expires_at = ts("2026-12-01T01:00:00Z");

    assert_eq!(
        evaluate_revocation(
            &snapshot,
            PermissionEpoch::new(2),
            &expires_at,
            &now,
            std::slice::from_ref(&handle),
        ),
        Ok(RevocationVerdict::Active)
    );

    snapshot.set_offline(true);

    assert_eq!(
        evaluate_revocation(
            &snapshot,
            PermissionEpoch::new(2),
            &expires_at,
            &now,
            std::slice::from_ref(&handle),
        ),
        Err(RevocationError::SnapshotOffline)
    );
}

#[test]
fn exported_revocation_v2_surface_is_usable() {
    let domain = EpochDomain::new("tenant-a", "subject-grants", "issuer-a").expect("valid domain");
    let issuer = OpaqueId::new("issuer-a").expect("valid issuer");

    let handle = RevocationHandleV2::new(
        RevocationKind::Credential,
        OpaqueId::new("credential-1").expect("valid id"),
        issuer,
        domain.clone(),
        PermissionEpoch::new(2),
        RevocationEventSeq::new(1),
    )
    .expect("bound handle");

    let mut snapshot = RevocationSnapshotV2::new();

    snapshot
        .record_watermark(
            domain.clone(),
            PermissionEpoch::new(2),
            PermissionEpoch::new(1),
            RevocationEventSeq::new(1),
        )
        .expect("watermark");
    snapshot
        .insert(&handle, RevocationState::Active)
        .expect("insert");

    let now = ts("2026-12-01T00:00:00Z");
    let expires_at = ts("2026-12-01T01:00:00Z");

    assert_eq!(
        evaluate_revocation_v2(
            &snapshot,
            &domain,
            PermissionEpoch::new(2),
            &expires_at,
            &now,
            std::slice::from_ref(&handle),
        ),
        Ok(RevocationVerdict::Active)
    );

    let unbound = RevocationBinding {
        kind: Some(RevocationKind::Credential),
        id: Some(OpaqueId::new("credential-1").expect("valid id")),
        issuer: Some(OpaqueId::new("issuer-b").expect("valid issuer")),
        policy_domain: Some(domain),
        permission_epoch: Some(PermissionEpoch::new(2)),
        event_seq: Some(RevocationEventSeq::new(1)),
    };

    assert_eq!(unbound.bind(), Err(RevocationError::DomainMismatch));
}

#[test]
fn exported_reason_codes_carry_the_six_new_wire_values() {
    let new_codes = [
        (ReasonCode::EpochUncertain, "EPOCH_UNCERTAIN"),
        (ReasonCode::RevocationGap, "REVOCATION_GAP"),
        (
            ReasonCode::DelegationEpochSuperseded,
            "DELEGATION_EPOCH_SUPERSEDED",
        ),
        (ReasonCode::SessionExpired, "SESSION_EXPIRED"),
        (
            ReasonCode::ScopeBindingInvalidated,
            "SCOPE_BINDING_INVALIDATED",
        ),
        (ReasonCode::BreakGlassExpired, "BREAK_GLASS_EXPIRED"),
    ];

    for (code, wire) in new_codes {
        assert_eq!(code.as_str(), wire);
        assert_eq!(ReasonCode::from_wire(wire), Some(code));
    }
}
