//! Break-glass authorization contract.
//!
//! `09-security-governance/principal-actor-and-authorization-contract.md` §3.8
//! makes human/admin break-glass a separate, short-lived, reasoned and audited
//! path, never implicit superuser access; §4.2 makes every missing fact a deny.
//! A grant keeps its `AuthorizationCapability` private and exposes no
//! capability accessor, so acting on one always goes through
//! [`validate_break_glass`], which still runs [`crate::validate_capability`].
//! Replay isolation domain: the grant consumes its decision id, so a dedicated
//! `CapabilityReplayGuard` SHOULD be used for break-glass.
use crate::{
    validate_capability, AuthorizationAudience, AuthorizationAuthority, AuthorizationCapability,
    AuthorizationDecision, AuthorizationEffect, AuthorizationError, AuthorizationOperation,
    AuthorizationResourceRef, AuthorizationTarget, CapabilityReplayGuard, PrincipalRef, Timestamp,
    VerifiedAuthorization,
};
use memory_domain::OpaqueId;
use std::collections::BTreeSet;
use std::fmt;
/// Minimum non-whitespace characters in a break-glass reason.
pub const MIN_BREAK_GLASS_REASON_CHARS: usize = 16;
/// Hard ceiling for a break-glass lifetime, in seconds.
pub const MAX_BREAK_GLASS_LIFETIME_SECS: u64 = 900;
/// Ordinary authorization lease ceiling; break-glass must stay shorter.
pub const MAX_ORDINARY_LEASE_SECS: u64 = 3600;
/// Four-eyes approval: two distinct approvers are required.
pub const REQUIRED_APPROVER_COUNT: usize = 2;
const _: () = assert!(MAX_BREAK_GLASS_LIFETIME_SECS < MAX_ORDINARY_LEASE_SECS);

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum BreakGlassError {
    InvalidGrantRef,
    MissingDecision,
    NotAllow,
    Unauthenticated,
    ReasonMissing,
    ReasonTooShort,
    LifetimeExceeded,
    ApproversInsufficient,
    ApproversNotDistinct,
    TimeIndeterminate,
    Expired,
    Authorization(AuthorizationError),
}
impl fmt::Display for BreakGlassError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{self:?}")
    }
}
impl std::error::Error for BreakGlassError {}

#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct BreakGlassGrantRef(OpaqueId);
#[rustfmt::skip]
impl BreakGlassGrantRef {
    pub fn new(value: impl Into<String>) -> Result<Self, BreakGlassError> {
        OpaqueId::new(value).map(Self).map_err(|_| BreakGlassError::InvalidGrantRef)
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Obligation {
    AuditRequired,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BreakGlassGrant {
    grant_id: BreakGlassGrantRef,
    capability: AuthorizationCapability,
    reason: String,
    approver_refs: Vec<PrincipalRef>,
}
#[rustfmt::skip]
impl BreakGlassGrant {
    /// Only an authenticated, explicit `Allow` decision with issued decision
    /// data can become a grant; the trimmed reason needs
    /// [`MIN_BREAK_GLASS_REASON_CHARS`] characters, the lifetime must be
    /// positive and at most [`MAX_BREAK_GLASS_LIFETIME_SECS`], and at least
    /// [`REQUIRED_APPROVER_COUNT`] distinct approvers are required.
    pub fn new(grant_id: BreakGlassGrantRef, decision: AuthorizationDecision, reason: impl Into<String>, approver_refs: Vec<PrincipalRef>) -> Result<Self, BreakGlassError> {
        let reason = reason.into().trim().to_owned();
        // Every missing or ambiguous fact is a hard error, never a default.
        macro_rules! ensure {
            ($fact:expr, $error:expr) => {
                if !$fact {
                    return Err($error);
                }
            };
        }
        ensure!(decision.effect == AuthorizationEffect::Allow, BreakGlassError::NotAllow);
        ensure!(decision.authenticated, BreakGlassError::Unauthenticated);
        ensure!(decision.decision_ref.data().is_some(), BreakGlassError::MissingDecision);
        ensure!(!reason.is_empty(), BreakGlassError::ReasonMissing);
        ensure!(reason.chars().count() >= MIN_BREAK_GLASS_REASON_CHARS, BreakGlassError::ReasonTooShort);
        let lifetime = lifetime_secs(&decision.issued_at, &decision.expires_at).ok_or(BreakGlassError::TimeIndeterminate)?;
        ensure!(lifetime <= MAX_BREAK_GLASS_LIFETIME_SECS, BreakGlassError::LifetimeExceeded);
        ensure!(approver_refs.len() >= REQUIRED_APPROVER_COUNT, BreakGlassError::ApproversInsufficient);
        let distinct: BTreeSet<&str> = approver_refs.iter().map(PrincipalRef::as_str).collect();
        ensure!(distinct.len() == approver_refs.len(), BreakGlassError::ApproversNotDistinct);
        Ok(Self {
            grant_id,
            capability: VerifiedAuthorization::from_authority_decision(decision).into_capability(),
            reason,
            approver_refs,
        })
    }
}

/// Audit payload: bound identifiers, reason and approvers. It never carries the
/// decision subject digest or any other raw evidence.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BreakGlassAuditRecord {
    pub grant_id: BreakGlassGrantRef,
    pub principal: PrincipalRef,
    pub operation: AuthorizationOperation,
    pub resource: AuthorizationResourceRef,
    pub audience: AuthorizationAudience,
    pub reason: String,
    pub approver_refs: Vec<PrincipalRef>,
    pub issued_at: Timestamp,
    pub expires_at: Timestamp,
    pub obligations: [Obligation; 1],
}

/// Validates a grant against the exact target it was issued for, failing closed
/// on an unreadable clock or expiry; `validate_capability` still owns scope,
/// epoch, target binding, revocation and single use.
pub fn validate_break_glass(
    grant: &BreakGlassGrant,
    target: &AuthorizationTarget,
    authority: &dyn AuthorizationAuthority,
    replay_guard: &CapabilityReplayGuard,
) -> Result<BreakGlassAuditRecord, BreakGlassError> {
    let now = authority
        .current_time()
        .map_err(|_| BreakGlassError::TimeIndeterminate)?;
    if grant.capability.expires_at().is_expired_at(&now) {
        return Err(BreakGlassError::Expired);
    }
    validate_capability(&grant.capability, target, authority, replay_guard)
        .map_err(BreakGlassError::Authorization)?;
    Ok(BreakGlassAuditRecord {
        grant_id: grant.grant_id.clone(),
        principal: grant.capability.principal().clone(),
        operation: grant.capability.operation(),
        resource: grant.capability.resource().clone(),
        audience: grant.capability.audience().clone(),
        reason: grant.reason.clone(),
        approver_refs: grant.approver_refs.clone(),
        issued_at: grant.capability.issued_at().clone(),
        expires_at: grant.capability.expires_at().clone(),
        obligations: [Obligation::AuditRequired],
    })
}

#[rustfmt::skip]
fn lifetime_secs(issued_at: &Timestamp, expires_at: &Timestamp) -> Option<u64> {
    let (issued, expires) = (epoch_secs(issued_at.as_str())?, epoch_secs(expires_at.as_str())?);
    u64::try_from(expires.checked_sub(issued)?).ok().filter(|secs| *secs > 0)
}

/// Days-from-civil conversion for an already validated timestamp string.
#[rustfmt::skip]
fn epoch_secs(value: &str) -> Option<i64> {
    let field = |range: std::ops::Range<usize>| value.get(range)?.parse::<i64>().ok();
    let (year, month, day) = (field(0..4)?, field(5..7)?, field(8..10)?);
    let (hour, minute, second) = (field(11..13)?, field(14..16)?, field(17..19)?);
    let y = if month <= 2 { year - 1 } else { year };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let (yoe, doy) = (y - era * 400, (153 * ((month + 9) % 12) + 2) / 5 + day - 1);
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    Some((era * 146_097 + doe - 719_468) * 86_400 + hour * 3600 + minute * 60 + second)
}

#[cfg(test)]
#[rustfmt::skip]
mod tests {
    use super::*;
    use crate::{AuthorizationAudience, AuthorizationOperation};
    use memory_domain::{AuthorizationDecisionData, AuthorizationDecisionKind, AuthorizationDecisionRef, IssuerId, ScopeKind, ScopeRef, I_DEV_BASELINE_ISSUER};
    const NOW: &str = "2026-12-01T12:00:00Z";
    const EXPIRES: &str = "2026-12-01T12:15:00Z";
    const REASON: &str = "INC-42: restore tenant-7 read path after lockout";
    const DIGEST: &str = "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd";
    const SCOPES: [&str; 1] = ["scope-A"];
    const APPROVERS: [&str; 2] = ["approver-a", "approver-b"];
    const RESOURCE: &str = "memory-1";

    struct Stub { now: Timestamp, epoch: crate::PermissionEpoch, refuses_revalidation: bool }
    impl Stub {
        fn at(now: &str) -> Self { Self { now: t(now), epoch: crate::PermissionEpoch::new(1), refuses_revalidation: false } }
    }
    impl AuthorizationAuthority for Stub {
        fn authorize(&self, _: &crate::AuthorizationRequest) -> Result<VerifiedAuthorization, AuthorizationError> { Err(AuthorizationError::AuthorityUnavailable) }
        fn revalidate(&self, _: &AuthorizationCapability, _: &AuthorizationTarget) -> Result<(), AuthorizationError> {
            if self.refuses_revalidation { Err(AuthorizationError::AuthorityUnavailable) } else { Ok(()) }
        }
        fn permission_epoch_high_watermark(&self, _: &PrincipalRef) -> Result<crate::PermissionEpoch, AuthorizationError> { Ok(self.epoch) }
        fn is_decision_revoked(&self, _: &AuthorizationDecisionRef) -> Result<bool, AuthorizationError> { Ok(false) }
        fn current_time(&self) -> Result<Timestamp, AuthorizationError> { Ok(self.now.clone()) }
    }

    fn t(value: &str) -> Timestamp { Timestamp::new(value).unwrap() }
    fn principal(id: &str) -> PrincipalRef { PrincipalRef::new(id).unwrap() }
    fn res(id: &str) -> AuthorizationResourceRef { AuthorizationResourceRef::new(id).unwrap() }
    fn aud() -> AuthorizationAudience { AuthorizationAudience::new("memory-storage").unwrap() }
    fn scopes(ids: &[&str]) -> crate::ScopeSet {
        crate::ScopeSet::new(ids.iter().map(|id| ScopeRef { scope_id: OpaqueId::new(*id).unwrap(), scope_kind: ScopeKind::User, namespace_key: "test-namespace".to_owned() }).collect()).unwrap()
    }
    fn dref(id: &str) -> AuthorizationDecisionRef {
        AuthorizationDecisionRef::from_issued_data(AuthorizationDecisionData { decision_id: OpaqueId::new(id).unwrap(), issuer: IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(), subject_digest: OpaqueId::new(DIGEST).unwrap(), issued_at: NOW.to_owned(), decision_kind: AuthorizationDecisionKind::Approved }).unwrap()
    }
    fn target(resource: &str, required: &[&str]) -> AuthorizationTarget {
        AuthorizationTarget::new(principal("principal-break-glass"), AuthorizationOperation::MemoryReadVersion, res(resource), scopes(required), aud())
    }
    fn decision(id: &str, resource: &str) -> AuthorizationDecision {
        AuthorizationDecision::new(AuthorizationEffect::Allow, principal("principal-break-glass"), AuthorizationOperation::MemoryReadVersion, res(resource), scopes(&SCOPES), crate::PermissionEpoch::new(1), dref(id), crate::PolicyRef::new("test-policy").unwrap(), aud(), t(NOW), t(EXPIRES), true).unwrap()
    }
    fn build(id: &str, decision: AuthorizationDecision, reason: &str, approvers: &[&str]) -> Result<BreakGlassGrant, BreakGlassError> {
        BreakGlassGrant::new(BreakGlassGrantRef::new(id).unwrap(), decision, reason, approvers.iter().map(|id| principal(id)).collect())
    }
    fn grant(id: &str) -> BreakGlassGrant { build(id, decision(id, RESOURCE), REASON, &APPROVERS).unwrap() }
    fn err(error: AuthorizationError) -> Result<(), BreakGlassError> { Err(BreakGlassError::Authorization(error)) }
    fn check(grant: &BreakGlassGrant, target: &AuthorizationTarget, authority: &dyn AuthorizationAuthority) -> Result<(), BreakGlassError> {
        validate_break_glass(grant, target, authority, &CapabilityReplayGuard::new()).map(|_| ())
    }

    // Requirements 1 and 3: reason, two distinct approvers, and only an
    // authenticated explicit Allow can grant (no implicit superuser).
    #[test]
    fn break_glass_rejects_invalid_construction() {
        for reason in ["", "   ", "too short"] {
            assert!(matches!(build("grant-reason", decision("grant-reason", RESOURCE), reason, &APPROVERS), Err(BreakGlassError::ReasonMissing | BreakGlassError::ReasonTooShort)));
        }
        for approvers in [&["approver-a"][..], &["approver-a", "approver-a"][..]] {
            assert!(matches!(build("grant-approvers", decision("grant-approvers", RESOURCE), REASON, approvers), Err(BreakGlassError::ApproversInsufficient | BreakGlassError::ApproversNotDistinct)));
        }
        let mut denied = decision("grant-denied", RESOURCE);
        denied.effect = AuthorizationEffect::Deny;
        assert_eq!(build("grant-denied", denied, REASON, &APPROVERS), Err(BreakGlassError::NotAllow));
        let mut anonymous = decision("grant-anonymous", RESOURCE);
        anonymous.authenticated = false;
        assert_eq!(build("grant-anonymous", anonymous, REASON, &APPROVERS), Err(BreakGlassError::Unauthenticated));
    }

    // Requirement 2: the hard cap, and that it stays below a normal lease.
    #[test]
    fn break_glass_rejects_lifetime_above_cap_and_ordinary_lease() {
        assert!(build("grant-cap", decision("grant-cap", RESOURCE), REASON, &APPROVERS).is_ok());
        for expires in ["2026-12-01T12:15:01Z", "2026-12-01T13:00:00Z"] {
            let mut long = decision("grant-long", RESOURCE);
            long.expires_at = t(expires);
            assert_eq!(build("grant-long", long, REASON, &APPROVERS), Err(BreakGlassError::LifetimeExceeded));
        }
    }

    // Requirement 4: a grant is bound to one principal/operation/resource/audience.
    #[test]
    fn break_glass_rejects_cross_resource_reuse() {
        assert_eq!(check(&grant("grant-bind"), &target("memory-B", &SCOPES), &Stub::at(NOW)), err(AuthorizationError::ResourceMismatch));
    }

    // Requirement 5: the grant is single use through the replay guard.
    #[test]
    fn break_glass_is_single_use() {
        let (grant, target) = (grant("grant-replay"), target(RESOURCE, &SCOPES));
        let (authority, guard) = (Stub::at(NOW), CapabilityReplayGuard::new());
        assert!(validate_break_glass(&grant, &target, &authority, &guard).is_ok());
        assert_eq!(validate_break_glass(&grant, &target, &authority, &guard).map(|_| ()), err(AuthorizationError::ReplayDetected));
    }

    // Requirement 6: expiry and every indeterminate time fact fail closed.
    #[test]
    fn break_glass_rejects_expired_or_indeterminate_time() {
        let target = target(RESOURCE, &SCOPES);
        assert_eq!(check(&grant("grant-expired"), &target, &Stub::at(EXPIRES)), Err(BreakGlassError::Expired));
        let unavailable = crate::UnavailableAuthorizationAuthority;
        assert_eq!(check(&grant("grant-clock"), &target, &unavailable), Err(BreakGlassError::TimeIndeterminate));
        let mut refusing = Stub::at(NOW);
        refusing.refuses_revalidation = true;
        assert_eq!(check(&grant("grant-revalidate"), &target, &refusing), err(AuthorizationError::AuthorityUnavailable));
    }

    // Requirement 8: break-glass still passes the ordinary scope and epoch checks.
    #[test]
    fn break_glass_still_enforces_scope_and_epoch() {
        let grant = grant("grant-scope");
        assert_eq!(check(&grant, &target(RESOURCE, &["scope-B"]), &Stub::at(NOW)), err(AuthorizationError::ScopeNotGranted));
        let mut stale = Stub::at(NOW);
        stale.epoch = crate::PermissionEpoch::new(5);
        assert_eq!(check(&grant, &target(RESOURCE, &SCOPES), &stale), err(AuthorizationError::EpochStale));
    }

    // Requirement 7: the audit obligation is always present and the record holds
    // the reason but not the raw decision evidence digest.
    #[test]
    fn break_glass_always_carries_an_audit_obligation_without_raw_evidence() {
        let record = validate_break_glass(&grant("grant-audit"), &target(RESOURCE, &SCOPES), &Stub::at(NOW), &CapabilityReplayGuard::new()).unwrap();
        assert_eq!(record.obligations, [Obligation::AuditRequired]);
        assert_eq!(record.reason, REASON);
        assert_eq!(record.operation, AuthorizationOperation::MemoryReadVersion);
        assert_eq!(record.audience.as_str(), "memory-storage");
        assert_eq!(record.resource.as_str(), RESOURCE);
        assert_eq!(record.approver_refs.len(), REQUIRED_APPROVER_COUNT);
        assert!(format!("{record:?}").contains(REASON));
        assert!(!format!("{record:?}").contains(DIGEST));
    }
}
