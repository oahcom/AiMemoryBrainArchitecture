//! Anti-forgery authorization evidence (`BR-02`, `#2181`).
//!
//! Three rules hold here and are asserted by the tests below:
//!
//! 1. the fields are private, so no other crate can write a struct literal;
//! 2. neither `Deserialize` nor `Serialize` is derived — this crate has no
//!    serde dependency, so a serialized-evidence path does not exist to compile
//!    and `serde_json::from_str::<AuthorizationEvidence>` has no impl to
//!    resolve;
//! 3. there is no `new_unchecked()` and no `From<u64>`: the only constructor
//!    consumes a [`VerifiedAuthorization`] already issued by an
//!    `AuthorizationAuthority` (private field, private issuance constructor)
//!    plus the [`PolicyDomain`] it was issued in.

use std::collections::BTreeSet;

use memory_domain::OpaqueId;

use crate::epoch_registry::PolicyDomain;
use crate::{
    AuthorizationEffect, AuthorizationError, AuthorizationOperation, PermissionEpoch, PrincipalRef,
    ScopeSet, Timestamp, VerifiedAuthorization,
};

/// The authorization-side dimensions of the cross-evidence binding: `Principal`,
/// `Tenant`, `Scope`, `Operation`, `PermissionEpoch` and the decision expiry.
/// `ForgetFence` and `CanonicalCommit` belong to `memory-store` evidence.
///
/// ```compile_fail
/// // Expected compiler error: E0451 (private fields).
/// fn main() {
///     let _ = memory_authorization::AuthorizationEvidence {
///         principal: todo!(),
///         tenant: todo!(),
///         scopes: todo!(),
///         operation: todo!(),
///         permission_epoch: todo!(),
///         expires_at: todo!(),
///         decision_ids: todo!(),
///     };
/// }
/// ```
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationEvidence {
    principal: PrincipalRef,
    tenant: OpaqueId,
    scopes: ScopeSet,
    operation: AuthorizationOperation,
    permission_epoch: PermissionEpoch,
    expires_at: Timestamp,
    decision_ids: BTreeSet<String>,
}

impl AuthorizationEvidence {
    /// Derivable only from an issued decision and the policy domain it lives in.
    ///
    /// A raw decision, a raw `u64` or a deserialized blob never reaches this
    /// constructor: [`VerifiedAuthorization`] can only be produced by the
    /// authority trait's default issuance path, and an Absent or Pending
    /// decision reference is refused here.
    pub fn from_verified_authorization(
        verified: VerifiedAuthorization,
        domain: &PolicyDomain,
    ) -> Result<Self, AuthorizationError> {
        let capability = verified.into_capability();

        if capability.effect() != AuthorizationEffect::Allow {
            return Err(AuthorizationError::Denied);
        }

        if !capability.principal_is_authenticated() || capability.principal().as_str().is_empty() {
            return Err(AuthorizationError::PrincipalMismatch);
        }

        if capability.granted_scope_set().is_empty() {
            return Err(AuthorizationError::ScopeNotGranted);
        }

        let decision_id = capability
            .decision_ref()
            .data()
            .map(|data| data.decision_id.as_str().to_owned())
            .ok_or(AuthorizationError::MissingDecision)?;

        Ok(Self {
            principal: capability.principal().clone(),
            tenant: domain.tenant.clone(),
            scopes: capability.granted_scope_set().clone(),
            operation: capability.operation(),
            permission_epoch: capability.permission_epoch(),
            expires_at: capability.expires_at().clone(),
            decision_ids: BTreeSet::from([decision_id]),
        })
    }

    pub fn principal(&self) -> &PrincipalRef {
        &self.principal
    }

    pub fn tenant(&self) -> &OpaqueId {
        &self.tenant
    }

    pub fn scopes(&self) -> &ScopeSet {
        &self.scopes
    }

    pub fn operation(&self) -> AuthorizationOperation {
        self.operation
    }

    pub fn permission_epoch(&self) -> PermissionEpoch {
        self.permission_epoch
    }

    pub fn is_expired_at(&self, now: &Timestamp) -> bool {
        self.expires_at.is_expired_at(now)
    }

    /// Decision identifiers carried by this evidence, for audit correlation.
    pub fn decision_ids(&self) -> &BTreeSet<String> {
        &self.decision_ids
    }
}

#[cfg(test)]
mod tests {
    /// The forbidden constructs are checked on the token stream, not trusted to
    /// reviewers. Comments are stripped so this module's own prose about the ban
    /// cannot trip the check, and the test half is excluded because it must name
    /// the tokens it forbids.
    #[test]
    fn evidence_module_has_no_serialization_or_unchecked_path() {
        let source: &str = include_str!("evidence.rs");
        let production = source.split("#[cfg(test)]").next().unwrap_or_default();
        let code: String = production
            .lines()
            .filter(|line| !line.trim_start().starts_with("//"))
            .collect::<Vec<_>>()
            .join("\n");

        for forbidden in [
            "Deserialize",
            "Serialize",
            "serde",
            "new_unchecked",
            "From<u64>",
            "from(u64)",
        ] {
            assert!(
                !code.contains(forbidden),
                "forbidden anti-forgery escape hatch present: {forbidden}"
            );
        }
    }

    /// The manifest must stay serde-free, otherwise a future
    /// `#[derive(Deserialize)]` would compile and the guarantee above would
    /// degrade into a style rule.
    #[test]
    fn crate_manifest_has_no_serde_dependency() {
        assert!(!include_str!("../Cargo.toml").contains("serde"));
    }
}
