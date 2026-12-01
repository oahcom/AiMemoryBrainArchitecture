use memory_domain::OpaqueId;

use crate::{AuthorizationError, AuthorizationOperation, PermissionEpoch};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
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
    EpochUncertain,
    RevocationGap,
    DelegationEpochSuperseded,
    SessionExpired,
    ScopeBindingInvalidated,
    BreakGlassExpired,
}

impl ReasonCode {
    /// Every wire code this build understands.
    pub const ALL: [Self; 19] = [
        Self::Unauthenticated,
        Self::IdentityMismatch,
        Self::IssuerUntrusted,
        Self::DelegationInvalid,
        Self::ScopeRequired,
        Self::ScopeMismatch,
        Self::PermissionDenied,
        Self::PolicyUnavailable,
        Self::PermissionEpochStale,
        Self::ForgetFenceActive,
        Self::RetentionBlocked,
        Self::AudienceMismatch,
        Self::AuthorizationIndeterminate,
        Self::EpochUncertain,
        Self::RevocationGap,
        Self::DelegationEpochSuperseded,
        Self::SessionExpired,
        Self::ScopeBindingInvalidated,
        Self::BreakGlassExpired,
    ];

    /// Stable wire literal. Consumers key on this string, never on the
    /// `Debug` representation.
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
            Self::EpochUncertain => "EPOCH_UNCERTAIN",
            Self::RevocationGap => "REVOCATION_GAP",
            Self::DelegationEpochSuperseded => "DELEGATION_EPOCH_SUPERSEDED",
            Self::SessionExpired => "SESSION_EXPIRED",
            Self::ScopeBindingInvalidated => "SCOPE_BINDING_INVALIDATED",
            Self::BreakGlassExpired => "BREAK_GLASS_EXPIRED",
        }
    }

    /// Parses a wire literal. Unknown codes yield `None`; they are never
    /// coerced onto a nearby meaning.
    pub fn from_wire(value: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|code| code.as_str() == value)
    }
}

impl From<&AuthorizationError> for ReasonCode {
    fn from(error: &AuthorizationError) -> Self {
        match error {
            AuthorizationError::MissingDecision => Self::Unauthenticated,
            AuthorizationError::Denied => Self::PermissionDenied,
            AuthorizationError::Indeterminate => Self::AuthorizationIndeterminate,
            AuthorizationError::ScopeNotGranted => Self::ScopeRequired,
            AuthorizationError::PrincipalMismatch => Self::IdentityMismatch,
            AuthorizationError::OperationMismatch => Self::PermissionDenied,
            AuthorizationError::ResourceMismatch => Self::PermissionDenied,
            AuthorizationError::AudienceMismatch => Self::AudienceMismatch,
            AuthorizationError::EpochStale => Self::PermissionEpochStale,
            AuthorizationError::DecisionExpired => Self::AuthorizationIndeterminate,
            AuthorizationError::DecisionRevoked => Self::ForgetFenceActive,
            AuthorizationError::ReplayDetected => Self::DelegationInvalid,
            AuthorizationError::AuthorityUnavailable => Self::PolicyUnavailable,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AuditRecordError {
    InvalidScopeFingerprint,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AuthorizationAuditRecord {
    pub decision_id: OpaqueId,
    pub policy_version: OpaqueId,
    pub permission_epoch: PermissionEpoch,
    pub actor_ref_id: OpaqueId,
    pub issuer_ref_id: OpaqueId,
    pub action: AuthorizationOperation,
    pub resource_class: &'static str,
    pub scope_fingerprint: String,
    pub allowed: bool,
    pub reason_code: ReasonCode,
}

impl AuthorizationAuditRecord {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        decision_id: OpaqueId,
        policy_version: OpaqueId,
        permission_epoch: PermissionEpoch,
        actor_ref_id: OpaqueId,
        issuer_ref_id: OpaqueId,
        action: AuthorizationOperation,
        resource_class: &'static str,
        scope_fingerprint: String,
        allowed: bool,
        reason_code: ReasonCode,
    ) -> Result<Self, AuditRecordError> {
        if !valid_scope_fingerprint(&scope_fingerprint) {
            return Err(AuditRecordError::InvalidScopeFingerprint);
        }

        Ok(Self {
            decision_id,
            policy_version,
            permission_epoch,
            actor_ref_id,
            issuer_ref_id,
            action,
            resource_class,
            scope_fingerprint,
            allowed,
            reason_code,
        })
    }
}

fn valid_scope_fingerprint(value: &str) -> bool {
    !value.is_empty() && value.bytes().all(|byte| byte.is_ascii_hexdigit())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn audit_fingerprint_accepts_ascii_hex() {
        assert!(valid_scope_fingerprint("a0B19f"));
    }

    #[test]
    fn audit_fingerprint_rejects_empty_value() {
        assert!(!valid_scope_fingerprint(""));
    }

    #[test]
    fn audit_fingerprint_rejects_non_hex() {
        assert!(!valid_scope_fingerprint("12xz"));
    }

    #[test]
    fn audit_reason_code_has_stable_wire_name() {
        assert_eq!(
            ReasonCode::PermissionEpochStale.as_str(),
            "PERMISSION_EPOCH_STALE"
        );
    }

    #[test]
    fn audit_error_mapping_is_stable() {
        assert_eq!(
            ReasonCode::from(&AuthorizationError::Denied),
            ReasonCode::PermissionDenied
        );
        assert_eq!(
            ReasonCode::from(&AuthorizationError::AudienceMismatch),
            ReasonCode::AudienceMismatch
        );
    }

    /// Owner ruling O-3: every variant has exactly one stable wire literal.
    /// The exhaustive match below fails to compile when a variant is added
    /// without a literal, so this test cannot silently fall behind.
    #[test]
    fn audit_reason_codes_are_exhaustively_mapped() {
        fn literal(code: ReasonCode) -> &'static str {
            match code {
                ReasonCode::Unauthenticated => "UNAUTHENTICATED",
                ReasonCode::IdentityMismatch => "IDENTITY_MISMATCH",
                ReasonCode::IssuerUntrusted => "ISSUER_UNTRUSTED",
                ReasonCode::DelegationInvalid => "DELEGATION_INVALID",
                ReasonCode::ScopeRequired => "SCOPE_REQUIRED",
                ReasonCode::ScopeMismatch => "SCOPE_MISMATCH",
                ReasonCode::PermissionDenied => "PERMISSION_DENIED",
                ReasonCode::PolicyUnavailable => "POLICY_UNAVAILABLE",
                ReasonCode::PermissionEpochStale => "PERMISSION_EPOCH_STALE",
                ReasonCode::ForgetFenceActive => "FORGET_FENCE_ACTIVE",
                ReasonCode::RetentionBlocked => "RETENTION_BLOCKED",
                ReasonCode::AudienceMismatch => "AUDIENCE_MISMATCH",
                ReasonCode::AuthorizationIndeterminate => "AUTHORIZATION_INDETERMINATE",
                ReasonCode::EpochUncertain => "EPOCH_UNCERTAIN",
                ReasonCode::RevocationGap => "REVOCATION_GAP",
                ReasonCode::DelegationEpochSuperseded => "DELEGATION_EPOCH_SUPERSEDED",
                ReasonCode::SessionExpired => "SESSION_EXPIRED",
                ReasonCode::ScopeBindingInvalidated => "SCOPE_BINDING_INVALIDATED",
                ReasonCode::BreakGlassExpired => "BREAK_GLASS_EXPIRED",
            }
        }

        for code in ReasonCode::ALL {
            assert_eq!(code.as_str(), literal(code));
            assert_eq!(ReasonCode::from_wire(code.as_str()), Some(code));
        }

        let mut literals: Vec<&str> = ReasonCode::ALL.iter().map(|code| code.as_str()).collect();
        literals.sort_unstable();
        let unique = literals.len();
        literals.dedup();
        assert_eq!(literals.len(), unique, "wire literals must be distinct");
    }

    #[test]
    fn audit_new_reason_codes_have_stable_wire_names() {
        assert_eq!(ReasonCode::EpochUncertain.as_str(), "EPOCH_UNCERTAIN");
        assert_eq!(ReasonCode::RevocationGap.as_str(), "REVOCATION_GAP");
        assert_eq!(
            ReasonCode::DelegationEpochSuperseded.as_str(),
            "DELEGATION_EPOCH_SUPERSEDED"
        );
        assert_eq!(ReasonCode::SessionExpired.as_str(), "SESSION_EXPIRED");
        assert_eq!(
            ReasonCode::ScopeBindingInvalidated.as_str(),
            "SCOPE_BINDING_INVALIDATED"
        );
        assert_eq!(
            ReasonCode::BreakGlassExpired.as_str(),
            "BREAK_GLASS_EXPIRED"
        );
    }

    #[test]
    fn audit_unknown_wire_code_is_not_coerced() {
        assert_eq!(ReasonCode::from_wire("EPOCH_UNKNOWN"), None);
        assert_eq!(ReasonCode::from_wire("epoch_uncertain"), None);
        assert_eq!(ReasonCode::from_wire(""), None);
    }
}
