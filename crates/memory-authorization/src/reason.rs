//! Section-7 reason codes and redacted audit records for the authorization
//! boundary (`09-security-governance/principal-actor-and-authorization-contract.md`).

use crate::{
    AuthorizationDecision, AuthorizationEffect, AuthorizationError, PermissionEpoch, PolicyRef,
    ScopeSet, Timestamp,
};

use std::collections::hash_map::DefaultHasher;
use std::fmt;
use std::hash::{Hash, Hasher};

/// Contract-section-7 logical error vocabulary; [`ReasonCode::as_str`] gives
/// each frozen wire constant. `IssuerUntrusted`, `DelegationInvalid`,
/// `ScopeRequired`, `ForgetFenceActive` and `RetentionBlocked` have no producer
/// in this crate yet (no `AuthorizationError` variant distinguishes them).
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum ReasonCode {
    Unauthenticated,
    IdentityMismatch,
    IssuerUntrusted,
    DelegationInvalid,
    ScopeRequired,
    ScopeMismatch,
    PermissionDenied,
    PolicyUnavailable,
    PermissionEpochStale,
    ForgetFenceActive,
    RetentionBlocked,
    AudienceMismatch,
    AuthorizationIndeterminate,
}

impl ReasonCode {
    /// Frozen wire constant; changing one requires a contract revision.
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Unauthenticated => "UNAUTHENTICATED",
            Self::IdentityMismatch => "IDENTITY_MISMATCH",
            Self::IssuerUntrusted => "ISSUER_UNTRUSTED",
            Self::DelegationInvalid => "DELEGATION_INVALID",
            Self::ScopeRequired => "SCOPE_REQUIRED",
            Self::ScopeMismatch => "SCOPE_MISMATCH",
            Self::PermissionDenied => "PERMISSION_DENIED",
            Self::PolicyUnavailable => "POLICY_UNAVAILABLE",
            Self::PermissionEpochStale => "PERMISSION_EPOCH_STALE",
            Self::ForgetFenceActive => "FORGET_FENCE_ACTIVE",
            Self::RetentionBlocked => "RETENTION_BLOCKED",
            Self::AudienceMismatch => "AUDIENCE_MISMATCH",
            Self::AuthorizationIndeterminate => "AUTHORIZATION_INDETERMINATE",
        }
    }
}

/// Total mapping from boundary error to wire code. No wildcard arm on purpose:
/// a new `AuthorizationError` variant fails the build until its code is chosen.
///
/// Lossy by design: the boundary distinguishes more states than the wire
/// vocabulary, and the precise variant stays with the caller holding the error.
impl From<&AuthorizationError> for ReasonCode {
    fn from(error: &AuthorizationError) -> Self {
        match error {
            AuthorizationError::MissingDecision => Self::Unauthenticated,
            AuthorizationError::Denied => Self::PermissionDenied,
            AuthorizationError::Indeterminate => Self::AuthorizationIndeterminate,
            // `SCOPE_REQUIRED` means "the operation declares no required
            // scope". `validate_capability` collapses empty-required,
            // empty-granted and non-subset into this one variant, so that case
            // cannot be reported separately and the code stays reserved.
            AuthorizationError::ScopeNotGranted => Self::ScopeMismatch,
            AuthorizationError::PrincipalMismatch => Self::IdentityMismatch,
            AuthorizationError::OperationMismatch => Self::PermissionDenied,
            // Resources are scope-bounded: cross-resource is cross-scope.
            AuthorizationError::ResourceMismatch => Self::ScopeMismatch,
            AuthorizationError::AudienceMismatch => Self::AudienceMismatch,
            AuthorizationError::EpochStale => Self::PermissionEpochStale,
            AuthorizationError::DecisionExpired => Self::PermissionDenied,
            AuthorizationError::DecisionRevoked => Self::PermissionDenied,
            // A replay is an already-consumed decision, not a new error class.
            AuthorizationError::ReplayDetected => Self::PermissionDenied,
            AuthorizationError::AuthorityUnavailable => Self::PolicyUnavailable,
        }
    }
}

/// Order-insensitive, non-invertible fingerprint of a granted scope set: the
/// only constructor takes a [`ScopeSet`], so scope text cannot reach a record,
/// and the digest cannot be reversed into scope values.
///
/// ponytail: `DefaultHasher` (SipHash-1-3, fixed keys) is deterministic within a
/// build but is not a digest specified stable across Rust releases, so
/// fingerprints must not be compared with values persisted by another toolchain;
/// swap in a stable digest once this crate may take a second dependency.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct ScopeFingerprint(u64);

impl ScopeFingerprint {
    pub fn of(scopes: &ScopeSet) -> Self {
        let mut entries: Vec<String> = scopes
            .scopes()
            .iter()
            .map(|scope| {
                // ScopeKind's Debug identifier is delimiter-free.
                format!(
                    "{:?}|{}|{}",
                    scope.scope_kind,
                    scope.namespace_key,
                    scope.scope_id.as_str()
                )
            })
            .collect();

        entries.sort_unstable();

        let mut hasher = DefaultHasher::new();
        "aimb/authz/scope-fingerprint/v1".hash(&mut hasher);
        entries.hash(&mut hasher);
        Self(hasher.finish())
    }

    pub fn as_hex(self) -> String {
        format!("{:016x}", self.0)
    }
}

/// Redacted audit record for one boundary outcome: exactly the section-7 fields.
///
/// Every field is a reference, a counter, a digest or a stable code, and the
/// constructor takes domain types only: no path accepts a caller-supplied string,
/// so scope text, principal text, credentials, tokens and payloads cannot be
/// attached. Section 7's actor/issuer references are omitted rather than carried
/// as free text, since `AuthorizationDecision` already binds the principal and a
/// principal id is closer to identity material than to an audit reference.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationAuditRecord {
    decision_id: Option<String>,
    policy_version: PolicyRef,
    permission_epoch: PermissionEpoch,
    scope_fingerprint: ScopeFingerprint,
    effect: AuthorizationEffect,
    reason: ReasonCode,
    occurred_at: Timestamp,
}

impl AuthorizationAuditRecord {
    /// `decision_id` is absent only for a decision reference that never carried
    /// issued data, which the boundary rejects as `MissingDecision`.
    pub fn from_decision(
        decision: &AuthorizationDecision,
        reason: ReasonCode,
        occurred_at: Timestamp,
    ) -> Self {
        Self {
            decision_id: decision
                .decision_ref
                .data()
                .map(|data| data.decision_id.as_str().to_owned()),
            policy_version: decision.policy_ref.clone(),
            permission_epoch: decision.permission_epoch,
            scope_fingerprint: ScopeFingerprint::of(&decision.granted_scope_set),
            effect: decision.effect,
            reason,
            occurred_at,
        }
    }
}

impl fmt::Display for AuthorizationAuditRecord {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            formatter,
            "authz decision_id={} policy_version={} epoch={} scope_fingerprint={} \
             effect={:?} reason={} occurred_at={}",
            self.decision_id.as_deref().unwrap_or("-"),
            self.policy_version.as_str(),
            self.permission_epoch.value(),
            self.scope_fingerprint.as_hex(),
            self.effect,
            self.reason.as_str(),
            self.occurred_at.as_str(),
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    use crate::{
        AuthorizationAudience, AuthorizationOperation, AuthorizationResourceRef, PrincipalRef,
    };

    use memory_domain::{
        AuthorizationDecisionData, AuthorizationDecisionKind, AuthorizationDecisionRef, IssuerId,
        OpaqueId, ScopeKind, ScopeRef, I_DEV_BASELINE_ISSUER,
    };

    const NOW: &str = "2026-11-27T12:00:00Z";

    fn decision(scopes: &[&str]) -> AuthorizationDecision {
        let granted_scope_set = ScopeSet::new(
            scopes
                .iter()
                .map(|id| ScopeRef {
                    scope_id: OpaqueId::new(*id).unwrap(),
                    scope_kind: ScopeKind::User,
                    namespace_key: "ns-test".to_owned(),
                })
                .collect(),
        )
        .unwrap();

        let decision_data = AuthorizationDecisionData {
            decision_id: OpaqueId::new("decision-001").unwrap(),
            issuer: IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
            subject_digest: OpaqueId::new("a".repeat(64)).unwrap(),
            issued_at: NOW.to_owned(),
            decision_kind: AuthorizationDecisionKind::Approved,
        };

        AuthorizationDecision::new(
            AuthorizationEffect::Allow,
            PrincipalRef::new("principal-test").unwrap(),
            AuthorizationOperation::MemoryReadVersion,
            AuthorizationResourceRef::new("memory-1").unwrap(),
            granted_scope_set,
            PermissionEpoch::new(7),
            AuthorizationDecisionRef::from_issued_data(decision_data).unwrap(),
            PolicyRef::new("policy-v1").unwrap(),
            AuthorizationAudience::new("memory-storage").unwrap(),
            Timestamp::new(NOW).unwrap(),
            Timestamp::new("2026-11-27T13:00:00Z").unwrap(),
            true,
        )
        .unwrap()
    }

    fn code(error: &AuthorizationError) -> &'static str {
        ReasonCode::from(error).as_str()
    }

    #[test]
    fn reason_codes_are_stable_strings() {
        assert_eq!(ReasonCode::Unauthenticated.as_str(), "UNAUTHENTICATED");
        assert_eq!(ReasonCode::IdentityMismatch.as_str(), "IDENTITY_MISMATCH");
        assert_eq!(ReasonCode::IssuerUntrusted.as_str(), "ISSUER_UNTRUSTED");
        assert_eq!(ReasonCode::DelegationInvalid.as_str(), "DELEGATION_INVALID");
        assert_eq!(ReasonCode::ScopeRequired.as_str(), "SCOPE_REQUIRED");
        assert_eq!(ReasonCode::ScopeMismatch.as_str(), "SCOPE_MISMATCH");
        assert_eq!(ReasonCode::PermissionDenied.as_str(), "PERMISSION_DENIED");
        assert_eq!(ReasonCode::PolicyUnavailable.as_str(), "POLICY_UNAVAILABLE");
        assert_eq!(
            ReasonCode::PermissionEpochStale.as_str(),
            "PERMISSION_EPOCH_STALE"
        );
        assert_eq!(
            ReasonCode::ForgetFenceActive.as_str(),
            "FORGET_FENCE_ACTIVE"
        );
        assert_eq!(ReasonCode::RetentionBlocked.as_str(), "RETENTION_BLOCKED");
        assert_eq!(ReasonCode::AudienceMismatch.as_str(), "AUDIENCE_MISMATCH");
        assert_eq!(
            ReasonCode::AuthorizationIndeterminate.as_str(),
            "AUTHORIZATION_INDETERMINATE"
        );
    }

    #[test]
    fn reason_error_mapping_is_exhaustive() {
        let cases = [
            (&AuthorizationError::MissingDecision, "UNAUTHENTICATED"),
            (&AuthorizationError::Denied, "PERMISSION_DENIED"),
            (
                &AuthorizationError::Indeterminate,
                "AUTHORIZATION_INDETERMINATE",
            ),
            (&AuthorizationError::ScopeNotGranted, "SCOPE_MISMATCH"),
            (&AuthorizationError::PrincipalMismatch, "IDENTITY_MISMATCH"),
            (&AuthorizationError::OperationMismatch, "PERMISSION_DENIED"),
            (&AuthorizationError::ResourceMismatch, "SCOPE_MISMATCH"),
            (&AuthorizationError::AudienceMismatch, "AUDIENCE_MISMATCH"),
            (&AuthorizationError::EpochStale, "PERMISSION_EPOCH_STALE"),
            (&AuthorizationError::DecisionExpired, "PERMISSION_DENIED"),
            (&AuthorizationError::DecisionRevoked, "PERMISSION_DENIED"),
            (&AuthorizationError::ReplayDetected, "PERMISSION_DENIED"),
            (
                &AuthorizationError::AuthorityUnavailable,
                "POLICY_UNAVAILABLE",
            ),
        ];

        assert_eq!(cases.len(), 13);

        for (error, wire) in cases {
            assert_eq!(code(error), wire);
        }
    }

    #[test]
    fn reason_missing_decision_is_unauthenticated() {
        assert_eq!(
            code(&AuthorizationError::MissingDecision),
            "UNAUTHENTICATED"
        );
    }

    #[test]
    fn reason_scope_violation_is_scope_mismatch() {
        assert_eq!(code(&AuthorizationError::ScopeNotGranted), "SCOPE_MISMATCH");
    }

    #[test]
    fn reason_epoch_stale_is_permission_epoch_stale() {
        assert_eq!(
            code(&AuthorizationError::EpochStale),
            "PERMISSION_EPOCH_STALE"
        );
    }

    #[test]
    fn reason_replay_is_permission_denied() {
        assert_eq!(
            code(&AuthorizationError::ReplayDetected),
            "PERMISSION_DENIED"
        );
    }

    #[test]
    fn reason_authority_unavailable_is_policy_unavailable() {
        assert_eq!(
            code(&AuthorizationError::AuthorityUnavailable),
            "POLICY_UNAVAILABLE"
        );
    }

    #[test]
    fn reason_audit_record_redacts_scope_values() {
        let record = AuthorizationAuditRecord::from_decision(
            &decision(&["scope-A", "scope-B"]),
            ReasonCode::PermissionDenied,
            Timestamp::new(NOW).unwrap(),
        );

        for rendered in [record.to_string(), format!("{record:?}")] {
            assert!(!rendered.contains("scope-A"), "{rendered}");
            assert!(!rendered.contains("scope-B"), "{rendered}");
            assert!(!rendered.contains("ns-test"), "{rendered}");
            assert!(!rendered.contains("principal-test"), "{rendered}");
            assert!(rendered.contains("decision-001"), "{rendered}");
        }

        assert!(record.to_string().contains("reason=PERMISSION_DENIED"));
        assert!(format!("{record:?}").contains("PermissionDenied"));
    }

    #[test]
    fn reason_audit_record_display_is_stable() {
        let record = AuthorizationAuditRecord::from_decision(
            &decision(&["scope-A"]),
            ReasonCode::PolicyUnavailable,
            Timestamp::new(NOW).unwrap(),
        );

        assert_eq!(
            record.to_string(),
            format!(
                "authz decision_id=decision-001 policy_version=policy-v1 epoch=7 \
                 scope_fingerprint={} effect=Allow reason=POLICY_UNAVAILABLE \
                 occurred_at=2026-11-27T12:00:00Z",
                record.scope_fingerprint.as_hex()
            )
        );

        let absent = AuthorizationAuditRecord {
            decision_id: None,
            ..record
        };
        assert!(absent.to_string().contains("decision_id=- "));
    }

    #[test]
    fn reason_scope_fingerprint_is_order_insensitive_and_distinct() {
        let forward = ScopeFingerprint::of(&decision(&["scope-A", "scope-B"]).granted_scope_set);
        let reversed = ScopeFingerprint::of(&decision(&["scope-B", "scope-A"]).granted_scope_set);
        let other = ScopeFingerprint::of(&decision(&["scope-A"]).granted_scope_set);

        assert_eq!(forward, reversed);
        assert_ne!(forward, other);
        assert!(!forward.as_hex().contains("scope-A"));
        assert_eq!(forward.as_hex().len(), 16);
    }
}
