//! Payload claims versus authentication (contract section 10, lines 287-289).
//!
//! Payload `ActorRef`, `producer_id`, `adapter_id`, tenant, project,
//! environment and issuer strings are untrusted claims. A match never replaces
//! signature/session verification: only [`VerifiedTransport`] mints an
//! [`AuthenticatedContext`], and a mismatch is rejected and security-audited.

use std::fmt;

/// One comparable dimension of a payload claim.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub enum ClaimField {
    ActorRef,
    ProducerId,
    AdapterId,
    Tenant,
    Project,
    Environment,
    Issuer,
}

impl ClaimField {
    /// Every dimension a protected boundary must compare; also the index order
    /// of [`AuthenticatedContext`] storage.
    pub const ALL: [ClaimField; 7] = [
        ClaimField::ActorRef,
        ClaimField::ProducerId,
        ClaimField::AdapterId,
        ClaimField::Tenant,
        ClaimField::Project,
        ClaimField::Environment,
        ClaimField::Issuer,
    ];
}

/// Blank, wildcard and unparsable values are not comparable.
fn normalize(raw: &str) -> Option<&str> {
    let trimmed = raw.trim();
    (!trimmed.is_empty() && trimmed != "*").then_some(trimmed)
}

/// A caller-supplied actor reference. It is a claim, never a credential.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActorRef(String);

impl ActorRef {
    pub fn claimed(value: impl Into<String>) -> Self {
        Self(value.into())
    }

    pub fn as_str(&self) -> &str {
        &self.0
    }

    /// A caller-constructed actor reference cannot authenticate anything.
    pub fn authenticate(&self) -> Result<AuthenticatedContext, BindingError> {
        Err(BindingError::ClaimsAreNotCredentials)
    }
}

/// Untrusted identity claims carried by a payload.
#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct PayloadClaims {
    pub actor_ref: Option<ActorRef>,
    pub producer_id: Option<String>,
    pub adapter_id: Option<String>,
    pub tenant: Option<String>,
    pub project: Option<String>,
    pub environment: Option<String>,
    pub issuer: Option<String>,
    /// Claim fields this boundary does not recognise; never ignored.
    pub unknown_fields: Vec<String>,
}

impl PayloadClaims {
    fn dimension(&self, field: ClaimField) -> Option<&str> {
        let raw = [
            self.actor_ref.as_ref().map(ActorRef::as_str),
            self.producer_id.as_deref(),
            self.adapter_id.as_deref(),
            self.tenant.as_deref(),
            self.project.as_deref(),
            self.environment.as_deref(),
            self.issuer.as_deref(),
        ][field as usize];
        raw.and_then(normalize)
    }

    /// Claims never authenticate, whatever values they carry.
    pub fn authenticate(&self) -> Result<AuthenticatedContext, BindingError> {
        Err(BindingError::ClaimsAreNotCredentials)
    }
}

/// Verified identity, stored in [`ClaimField::ALL`] order. It has no public
/// constructor and performs no claim comparison.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthenticatedContext {
    dimensions: [String; 7],
}

impl AuthenticatedContext {
    fn dimension(&self, field: ClaimField) -> Option<&str> {
        normalize(&self.dimensions[field as usize])
    }

    pub fn actor_ref(&self) -> &str {
        &self.dimensions[ClaimField::ActorRef as usize]
    }
}

/// A transport that has already verified its signature and session: the only
/// seam producing an [`AuthenticatedContext`]. An empty or wildcard dimension
/// is refused rather than counted as compared.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedTransport {
    context: AuthenticatedContext,
}

impl VerifiedTransport {
    /// Call only after signature and session verification; the payload is not
    /// consulted here.
    pub fn attest(
        actor_ref: &str,
        producer_id: &str,
        adapter_id: &str,
        tenant: &str,
        project: &str,
        environment: &str,
        issuer: &str,
    ) -> Result<Self, BindingError> {
        let dimensions = [
            actor_ref,
            producer_id,
            adapter_id,
            tenant,
            project,
            environment,
            issuer,
        ];
        for (field, value) in ClaimField::ALL.into_iter().zip(dimensions) {
            if normalize(value).is_none() {
                return Err(BindingError::MissingAuthenticatedDimension(field));
            }
        }

        Ok(Self {
            context: AuthenticatedContext {
                dimensions: dimensions.map(|value| value.trim().to_owned()),
            },
        })
    }
    pub fn context(&self) -> &AuthenticatedContext {
        &self.context
    }

    /// Compare payload claims against this authenticated context.
    pub fn bind(&self, claims: &PayloadClaims, correlation_id: &str) -> Result<(), ClaimMismatch> {
        compare_claims(&self.context, claims, correlation_id)
    }
}

/// Security audit record for a rejected binding: decision, field name and
/// correlation id only, never a claim or authenticated value.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct SecurityAuditEvent {
    pub decision: &'static str,
    pub field: Option<ClaimField>,
    pub correlation_id: String,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum BindingError {
    ClaimsAreNotCredentials,
    UnknownClaimRejected,
    MissingClaim(ClaimField),
    MissingAuthenticatedDimension(ClaimField),
    Mismatch(ClaimField),
    Indeterminate,
}

impl BindingError {
    fn field(&self) -> Option<ClaimField> {
        match self {
            Self::MissingClaim(field)
            | Self::MissingAuthenticatedDimension(field)
            | Self::Mismatch(field) => Some(*field),
            Self::ClaimsAreNotCredentials | Self::UnknownClaimRejected | Self::Indeterminate => {
                None
            }
        }
    }
}

impl fmt::Display for BindingError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{self:?}")
    }
}

impl std::error::Error for BindingError {}

/// A rejection, always paired with its security audit event.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ClaimMismatch {
    pub error: BindingError,
    pub audit: SecurityAuditEvent,
}

impl ClaimMismatch {
    fn new(error: BindingError, correlation_id: &str) -> Self {
        Self {
            audit: SecurityAuditEvent {
                decision: "REJECTED",
                field: error.field(),
                correlation_id: correlation_id.to_owned(),
            },
            error,
        }
    }
}

impl fmt::Display for ClaimMismatch {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{}", self.error)
    }
}

impl std::error::Error for ClaimMismatch {}

/// Compare every claim against the authenticated context. Unknown fields,
/// absent claims, absent authenticated dimensions, a blank correlation id and
/// any inequality are rejected; a match proves agreement only.
pub fn compare_claims(
    context: &AuthenticatedContext,
    claims: &PayloadClaims,
    correlation_id: &str,
) -> Result<(), ClaimMismatch> {
    let precondition = if !claims.unknown_fields.is_empty() {
        Some(BindingError::UnknownClaimRejected)
    } else if normalize(correlation_id).is_none() {
        Some(BindingError::Indeterminate)
    } else {
        None
    };

    if let Some(error) = precondition {
        return Err(ClaimMismatch::new(error, correlation_id));
    }

    for field in ClaimField::ALL {
        let decision = match (claims.dimension(field), context.dimension(field)) {
            (None, _) => Err(BindingError::MissingClaim(field)),
            (Some(_), None) => Err(BindingError::MissingAuthenticatedDimension(field)),
            (Some(claim), Some(verified)) if claim != verified => {
                Err(BindingError::Mismatch(field))
            }
            (Some(_), Some(_)) => Ok(()),
        };
        decision.map_err(|error| ClaimMismatch::new(error, correlation_id))?;
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    const CORRELATION: &str = "corr-binding-001";

    fn transport() -> VerifiedTransport {
        VerifiedTransport::attest(
            "actor-verified",
            "producer-verified",
            "adapter-verified",
            "tenant-verified",
            "project-verified",
            "prod",
            "issuer-verified",
        )
        .unwrap()
    }

    fn matching_claims() -> PayloadClaims {
        PayloadClaims {
            actor_ref: Some(ActorRef::claimed("actor-verified")),
            producer_id: Some("producer-verified".to_owned()),
            adapter_id: Some("adapter-verified".to_owned()),
            tenant: Some("tenant-verified".to_owned()),
            project: Some("project-verified".to_owned()),
            environment: Some("prod".to_owned()),
            issuer: Some("issuer-verified".to_owned()),
            unknown_fields: Vec::new(),
        }
    }

    fn reject(claims: &PayloadClaims) -> ClaimMismatch {
        transport().bind(claims, CORRELATION).unwrap_err()
    }

    // 1. Every dimension is compared; one forged value rejects and is audited.
    #[test]
    fn binding_every_dimension_is_compared_and_audited() {
        for field in ClaimField::ALL {
            let forged = "forged-claim-value";
            let mut claims = matching_claims();
            match field {
                ClaimField::ActorRef => claims.actor_ref = Some(ActorRef::claimed(forged)),
                ClaimField::ProducerId => claims.producer_id = Some(forged.to_owned()),
                ClaimField::AdapterId => claims.adapter_id = Some(forged.to_owned()),
                ClaimField::Tenant => claims.tenant = Some(forged.to_owned()),
                ClaimField::Project => claims.project = Some(forged.to_owned()),
                ClaimField::Environment => claims.environment = Some(forged.to_owned()),
                ClaimField::Issuer => claims.issuer = Some(forged.to_owned()),
            }
            let rejection = reject(&claims);
            assert_eq!(rejection.error, BindingError::Mismatch(field));
            assert_eq!(rejection.audit.decision, "REJECTED");
            assert_eq!(rejection.audit.field, Some(field));
            assert_eq!(rejection.audit.correlation_id, CORRELATION);
            assert!(!format!("{:?}", rejection.audit).contains(forged));
        }
    }

    // 2. Matching claims are accepted; agreement is not authentication.
    #[test]
    fn binding_matching_claims_are_accepted_but_not_credentials() {
        let claims = matching_claims();
        assert_eq!(transport().bind(&claims, CORRELATION), Ok(()));
        assert!(claims.authenticate().is_err());
        let actor = claims.actor_ref.clone().unwrap();
        assert!(actor.authenticate().is_err());
        // The context stays reachable solely through the verified transport.
        assert_eq!(transport().context().actor_ref(), "actor-verified");
    }

    // 3. An absent, blank or wildcard claim fails closed.
    #[test]
    fn binding_missing_or_wildcard_claim_fails_closed() {
        for value in [None, Some(String::new()), Some("  *  ".to_owned())] {
            let mut claims = matching_claims();
            claims.environment = value;
            let rejection = reject(&claims);
            assert_eq!(
                rejection.error,
                BindingError::MissingClaim(ClaimField::Environment)
            );
            assert_eq!(rejection.audit.field, Some(ClaimField::Environment));
        }
    }

    // 4. An unverifiable authenticated dimension fails closed at attestation:
    //    "not compared" is never "compared".
    #[test]
    fn binding_missing_authenticated_dimension_fails_closed() {
        let rejected = VerifiedTransport::attest(
            "actor-verified",
            "producer-verified",
            "adapter-verified",
            "tenant-verified",
            "project-verified",
            "prod",
            "   ",
        );
        let expected = BindingError::MissingAuthenticatedDimension(ClaimField::Issuer);
        assert_eq!(rejected.map(|_| ()), Err(expected));
    }

    // 5. A caller-constructed ActorRef naming the actor earns nothing alone.
    #[test]
    fn binding_caller_constructed_actor_ref_is_not_identity() {
        let mut claims = matching_claims();
        claims.actor_ref = Some(ActorRef::claimed("actor-verified"));
        claims.project = Some("project-other".to_owned());
        let rejection = reject(&claims);
        assert_eq!(rejection.error, BindingError::Mismatch(ClaimField::Project));
    }

    // 6. Unknown or future claim fields are rejected, never ignored; a blank
    //    correlation id is not a valid audit anchor either.
    #[test]
    fn binding_unknown_claim_field_and_blank_correlation_are_rejected() {
        let mut claims = matching_claims();
        claims.unknown_fields = vec!["impersonated_principal".to_owned()];
        let rejection = reject(&claims);
        assert_eq!(rejection.error, BindingError::UnknownClaimRejected);
        assert_eq!(rejection.audit.field, None);
        assert!(!format!("{:?}", rejection.audit).contains("impersonated_principal"));
        let blank = transport().bind(&matching_claims(), " ").unwrap_err();
        assert_eq!(blank.error, BindingError::Indeterminate);
    }
}
