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
}

impl ReasonCode {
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
}
