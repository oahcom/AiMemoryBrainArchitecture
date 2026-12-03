//! RT-06: advancing the permission epoch invalidates stale evidence.
//!
//! Every negative case pairs with a same-shape positive one, so a gate that
//! simply rejects everything cannot pass. The registry is the authority the
//! decision must be rechecked against; `VerifiedReadAuthority::verify` alone
//! only compares the evidence it is handed.

use memory_authorization::forget_fence::FenceOperation;
use memory_authorization::{
    issue_for_test as issue_authorization_for_test, AuthorizationEvidence, AuthorizationOperation,
    CurrencyAssessment, EpochError, InvalidationEvent, InvalidationSeq, PermissionEpoch,
    PermissionEpochRegistry, PolicyDomain, Timestamp,
};
use memory_domain::{IssuerId, OpaqueId, ScopeKind, ScopeRef};
use memory_runtime::{
    issue_commit_for_test, issue_fence_for_test, CommitEvidence, EvidenceVerificationError,
    ForgetFenceEvidence, VerifiedReadAuthority,
};

const STALE_EPOCH: u64 = 2;
const CURRENT_EPOCH: u64 = 3;
const FENCE: u64 = 20;
const COMMIT: u64 = 100;

fn opaque(value: &str) -> OpaqueId {
    OpaqueId::new(value).expect("valid opaque id")
}

fn domain() -> PolicyDomain {
    PolicyDomain::new(
        opaque("tenant-a"),
        opaque("grant-domain-a"),
        IssuerId::new(memory_domain::I_DEV_BASELINE_ISSUER).expect("valid issuer"),
    )
}

fn registry_at(epoch: u64) -> PermissionEpochRegistry {
    let registry = PermissionEpochRegistry::new();
    registry
        .register_domain(domain(), PermissionEpoch::new(epoch))
        .expect("register domain");
    registry
}

fn advance_to(registry: &PermissionEpochRegistry, epoch: u64, sequence: u64) {
    registry
        .advance_epoch(InvalidationEvent {
            domain: domain(),
            epoch: PermissionEpoch::new(epoch),
            sequence: InvalidationSeq::new(sequence),
        })
        .expect("advance epoch");
}

fn scope(id: &str) -> ScopeRef {
    ScopeRef {
        scope_id: opaque(id),
        scope_kind: ScopeKind::User,
        namespace_key: "user".to_owned(),
    }
}

fn authorization(epoch: u64) -> AuthorizationEvidence {
    issue_authorization_for_test(
        "alice",
        "tenant-a",
        vec![scope("scope-a")],
        AuthorizationOperation::MemoryWriteVersion,
        PermissionEpoch::new(epoch),
    )
    .expect("valid authorization evidence")
}

fn fence(epoch: u64) -> ForgetFenceEvidence {
    issue_fence_for_test(
        memory_authorization::AuthorizationResourceRef::new("memory-a").expect("valid resource"),
        FenceOperation::Write,
        PermissionEpoch::new(epoch),
        FENCE,
    )
    .expect("valid fence evidence")
}

fn commit(epoch: u64) -> CommitEvidence {
    issue_commit_for_test(
        "memory-a",
        "version-a",
        "idempotency-a",
        "alice",
        "tenant-a",
        vec![scope("scope-a")],
        AuthorizationOperation::MemoryWriteVersion,
        PermissionEpoch::new(epoch),
        FENCE,
        COMMIT,
    )
    .expect("valid commit evidence")
}

#[test]
fn evidence_at_the_current_epoch_is_accepted() {
    // Positive control: the stale-epoch cases below must not be green merely
    // because the decision surface rejects everything.
    let registry = registry_at(CURRENT_EPOCH);

    assert_eq!(
        registry.authorize_at_current_epoch(&domain(), PermissionEpoch::new(CURRENT_EPOCH)),
        Ok(PermissionEpoch::new(CURRENT_EPOCH))
    );
    assert_eq!(
        registry.assess_currency(&domain(), PermissionEpoch::new(CURRENT_EPOCH)),
        CurrencyAssessment::Current
    );
    assert!(VerifiedReadAuthority::verify(
        &authorization(CURRENT_EPOCH),
        &fence(CURRENT_EPOCH),
        &commit(CURRENT_EPOCH),
    )
    .is_ok());
}

#[test]
fn an_advanced_epoch_invalidates_previously_valid_evidence() {
    let registry = registry_at(STALE_EPOCH);

    // Before the advance the very same evidence is current and verifies.
    assert_eq!(
        registry.authorize_at_current_epoch(&domain(), PermissionEpoch::new(STALE_EPOCH)),
        Ok(PermissionEpoch::new(STALE_EPOCH))
    );
    assert!(VerifiedReadAuthority::verify(
        &authorization(STALE_EPOCH),
        &fence(STALE_EPOCH),
        &commit(STALE_EPOCH),
    )
    .is_ok());

    advance_to(&registry, CURRENT_EPOCH, 1);

    // After the advance the same evidence is refused, and the refusal names
    // epoch staleness: a generic "denied" would not distinguish a revoked
    // grant from a malformed decision.
    assert_eq!(
        registry.authorize_at_current_epoch(&domain(), PermissionEpoch::new(STALE_EPOCH)),
        Err(EpochError::Regression)
    );
    assert_eq!(
        registry.assess_currency(&domain(), PermissionEpoch::new(STALE_EPOCH)),
        CurrencyAssessment::Stale {
            current_epoch: PermissionEpoch::new(CURRENT_EPOCH)
        }
    );
    // The registry watermark itself moved; a decision cannot read the old one.
    assert_eq!(
        registry.watermark(&domain()),
        Ok((PermissionEpoch::new(CURRENT_EPOCH), InvalidationSeq::new(1)))
    );
}

#[test]
fn a_stale_epoch_fails_linearization_as_stale_not_as_a_clock_error() {
    let registry = registry_at(STALE_EPOCH);
    advance_to(&registry, CURRENT_EPOCH, 1);

    assert_eq!(
        registry.recheck_linearization(
            &domain(),
            PermissionEpoch::new(STALE_EPOCH),
            Timestamp::new("2026-01-01T00:00:01Z").expect("valid timestamp"),
        ),
        Err(EpochError::LinearizationStale)
    );
    assert_eq!(
        registry.recheck_linearization(
            &domain(),
            PermissionEpoch::new(CURRENT_EPOCH),
            Timestamp::new("2026-01-01T00:00:01Z").expect("valid timestamp"),
        ),
        Ok(())
    );
}

#[test]
fn an_epoch_ahead_of_the_registry_is_refused() {
    // The registry never assumes a decision it has not reached is valid.
    let registry = registry_at(STALE_EPOCH);

    assert_eq!(
        registry.authorize_at_current_epoch(&domain(), PermissionEpoch::new(CURRENT_EPOCH)),
        Err(EpochError::EpochAhead)
    );
    assert_eq!(
        registry.assess_currency(&domain(), PermissionEpoch::new(CURRENT_EPOCH)),
        CurrencyAssessment::Stale {
            current_epoch: PermissionEpoch::new(STALE_EPOCH)
        }
    );
}

#[test]
fn an_unregistered_domain_is_indeterminate_never_current() {
    let registry = registry_at(STALE_EPOCH);
    let missing = PolicyDomain::new(
        opaque("tenant-missing"),
        opaque("grant-domain-a"),
        IssuerId::new(memory_domain::I_DEV_BASELINE_ISSUER).expect("valid issuer"),
    );

    assert_eq!(
        registry.authorize_at_current_epoch(&missing, PermissionEpoch::new(STALE_EPOCH)),
        Err(EpochError::UnknownDomain)
    );
    assert_eq!(
        registry.assess_currency(&missing, PermissionEpoch::new(STALE_EPOCH)),
        CurrencyAssessment::Indeterminate(EpochError::UnknownDomain)
    );
}

#[test]
fn mixed_epoch_evidence_is_rejected_as_expired() {
    // Authorization was minted before the advance; fence and commit after it.
    // The verification entrance must name expiry, and must not collapse into
    // the same error a same-height mismatch produces.
    assert_eq!(
        VerifiedReadAuthority::verify(
            &authorization(STALE_EPOCH),
            &fence(CURRENT_EPOCH),
            &commit(CURRENT_EPOCH),
        ),
        Err(EvidenceVerificationError::EpochExpired)
    );
    assert_eq!(
        VerifiedReadAuthority::verify(
            &authorization(STALE_EPOCH),
            &fence(CURRENT_EPOCH),
            &commit(STALE_EPOCH),
        ),
        Err(EvidenceVerificationError::PermissionEpochMismatch)
    );
}
