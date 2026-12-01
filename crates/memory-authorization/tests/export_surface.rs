//! Owner ruling O-4: the crate root re-exports a reviewed whitelist, and the
//! module namespaces stay private.
//!
//! This file imports only symbols from the ruling's table. If a module is
//! re-exported as `pub mod`, or a whitelisted symbol stops being reachable,
//! this integration test stops compiling. The complementary privacy proof is
//! the `compile_fail` doctest on the module block in `lib.rs`: a private module
//! path such as `memory_authorization::revocation::RevocationKind` is not
//! nameable from outside the crate, and neither are the crate-internal
//! `audit` types (`ReasonCode`, `AuthorizationAuditRecord`, `AuditRecordError`).

use std::mem::size_of;

use memory_domain::OpaqueId;

use memory_authorization::{
    enforce_obligations, evaluate_revocation, AuthorizationResourceRef, BoundaryAttestation,
    CapabilityClaimedObligations, EpochAssessment, EpochDomain, EpochRegistryError,
    FenceAdmissionReceipt, FenceOperation, FenceTimeBounds, ForgetFence, ForgetFenceError,
    ForgetFenceState, Obligation, ObligationError, ObligationReceipt, ObligationSet,
    PermissionEpoch, PermissionEpochRegistry, RevocationError, RevocationHandle, RevocationKind,
    RevocationSnapshot, RevocationState, RevocationVerdict, Timestamp,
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
fn exported_reason_codes_are_absent_from_the_root_and_scoped_to_their_domain() {
    // Owner ruling C: `ReasonCode` is not re-exported at the crate root, so the
    // six O-3 wire values are covered inside `crate::audit` instead, and
    // `use memory_authorization::ReasonCode;` is a `compile_fail` doctest on the
    // crate docs. What the public surface must still prove here is the O-1
    // constraint on the neighbouring epoch contract: a watermark is scoped to
    // exactly the caller's domain.
    let registry = PermissionEpochRegistry::new();
    let domain_a =
        EpochDomain::new("tenant-a", "subject-grants", "issuer-a").expect("valid domain");
    let domain_b =
        EpochDomain::new("tenant-b", "subject-grants", "issuer-a").expect("valid domain");

    registry
        .advance(&domain_a, &ts("2026-12-01T00:00:00Z"))
        .expect("advance");

    assert_eq!(
        registry.watermark(&domain_b),
        Err(EpochRegistryError::UnknownDomain)
    );
    assert_eq!(
        registry.current_epoch(&domain_b),
        Err(EpochRegistryError::UnknownDomain)
    );
}

#[test]
fn exported_revocation_and_epoch_override_a_live_ttl() {
    // canon §14: an unexpired TTL is not proof of authorization. The public
    // boundary must refuse the decision while its expiry is still in the
    // future as soon as an applicable revocation or an epoch advance exists.
    let handle = RevocationHandle::new(
        RevocationKind::Delegation,
        OpaqueId::new("delegation-1").expect("valid id"),
    );
    let now = ts("2026-12-01T00:00:00Z");
    let live_ttl = ts("2026-12-01T01:00:00Z");

    let mut revoked = RevocationSnapshot::new(PermissionEpoch::new(2), PermissionEpoch::new(2));
    revoked.insert(handle.clone(), RevocationState::Revoked);

    assert_eq!(
        evaluate_revocation(
            &revoked,
            PermissionEpoch::new(2),
            &live_ttl,
            &now,
            std::slice::from_ref(&handle),
        ),
        Err(RevocationError::Revoked)
    );

    let mut advanced = RevocationSnapshot::new(PermissionEpoch::new(3), PermissionEpoch::new(3));
    advanced.insert(handle.clone(), RevocationState::Active);

    assert_eq!(
        evaluate_revocation(
            &advanced,
            PermissionEpoch::new(2),
            &live_ttl,
            &now,
            std::slice::from_ref(&handle),
        ),
        Err(RevocationError::EpochStale)
    );

    // A gap in the stream is uncertainty, not "no revocation".
    advanced.set_epoch_gap(true);

    assert_eq!(
        evaluate_revocation(
            &advanced,
            PermissionEpoch::new(3),
            &live_ttl,
            &now,
            std::slice::from_ref(&handle),
        ),
        Err(RevocationError::EpochGap)
    );
}
