//! Payload claims versus authentication (contract section 10, lines 287-289).
//!
//! Payload `ActorRef`, `producer_id`, `adapter_id`, tenant, project,
//! environment, policy domain and issuer strings are untrusted claims. A match
//! never replaces signature/session verification: only [`VerifiedTransport`]
//! mints an [`AuthenticatedContext`], and a mismatch is rejected and
//! security-audited.
//!
//! Owner ruling O-5 extends the declaration dimensions by `policy_domain` and
//! `issuer` so transport attestation can prove the epoch partition identity
//! border that [`EpochDomain`] keys on. `ISSUER` already existed in the v1
//! draft, so it is retained rather than duplicated; `POLICY_DOMAIN` is new.
//! The epoch and sequence dimensions are deliberately *not* repeated here: they
//! are carried by [`EpochDomain`] and checked by [`VerifiedTransport::bind_epoch_domain`].
//!
//! Owner ruling O-6: nothing in this module changes an existing public
//! constructor. `VerifiedTransport::attest` is extended only because O-5 rules
//! that it must be, and `bind_epoch_domain` is a new, additive seam.

use crate::EpochDomain;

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
    /// O-5: the policy domain a claim was authorized under.
    PolicyDomain,
    /// O-5: the issuer that signed the claim.
    Issuer,
}

/// Number of comparable dimensions; the index space of
/// [`AuthenticatedContext`] storage. Kept beside [`ClaimField::ALL`] and
/// asserted equal by a unit test.
const DIMENSIONS: usize = 8;

impl ClaimField {
    /// Every dimension a protected boundary must compare; also the index order
    /// of [`AuthenticatedContext`] storage.
    pub const ALL: [ClaimField; DIMENSIONS] = [
        ClaimField::ActorRef,
        ClaimField::ProducerId,
        ClaimField::AdapterId,
        ClaimField::Tenant,
        ClaimField::Project,
        ClaimField::Environment,
        ClaimField::PolicyDomain,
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
    /// O-5: declared policy domain.
    pub policy_domain: Option<String>,
    /// O-5: declared issuer.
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
            self.policy_domain.as_deref(),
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
/// constructor and performs no claim comparison, so an agreement between a
/// payload and this context can never be turned into a context.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthenticatedContext {
    dimensions: [String; DIMENSIONS],
}

impl AuthenticatedContext {
    fn dimension(&self, field: ClaimField) -> Option<&str> {
        normalize(&self.dimensions[field as usize])
    }

    pub fn actor_ref(&self) -> &str {
        &self.dimensions[ClaimField::ActorRef as usize]
    }

    /// The authenticated policy domain (O-5 dimension).
    pub fn policy_domain(&self) -> &str {
        &self.dimensions[ClaimField::PolicyDomain as usize]
    }

    /// The authenticated issuer (O-5 dimension).
    pub fn issuer(&self) -> &str {
        &self.dimensions[ClaimField::Issuer as usize]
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
    ///
    /// O-5: `policy_domain` and `issuer` are authenticated declaration
    /// dimensions. A missing one of either is [`BindingError::MissingAuthenticatedDimension`],
    /// never a default.
    #[allow(clippy::too_many_arguments)]
    pub fn attest(
        actor_ref: &str,
        producer_id: &str,
        adapter_id: &str,
        tenant: &str,
        project: &str,
        environment: &str,
        policy_domain: &str,
        issuer: &str,
    ) -> Result<Self, BindingError> {
        let dimensions = [
            actor_ref,
            producer_id,
            adapter_id,
            tenant,
            project,
            environment,
            policy_domain,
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

    /// O-5: prove that this authenticated transport belongs to the epoch
    /// partition `domain` before any epoch or sequence is trusted.
    ///
    /// The three identity dimensions of [`EpochDomain`] are compared against
    /// the authenticated ones: `tenant`, `grant_domain` as the policy domain
    /// and `issuer`. A disagreement, or a domain that cannot yield a
    /// comparable value, is rejected; a match only proves agreement and mints
    /// no context.
    pub fn bind_epoch_domain(
        &self,
        domain: &EpochDomain,
        correlation_id: &str,
    ) -> Result<(), ClaimMismatch> {
        if normalize(correlation_id).is_none() {
            return Err(ClaimMismatch::new(
                BindingError::Indeterminate,
                correlation_id,
            ));
        }

        let expected = [
            (ClaimField::Tenant, domain.tenant()),
            (ClaimField::PolicyDomain, domain.grant_domain()),
            (ClaimField::Issuer, domain.issuer()),
        ];

        for (field, value) in expected {
            let decision = match (self.context.dimension(field), normalize(value)) {
                (Some(_), None) => Err(BindingError::Indeterminate),
                (None, _) => Err(BindingError::MissingAuthenticatedDimension(field)),
                (Some(authenticated), Some(expected)) if authenticated != expected => {
                    Err(BindingError::Mismatch(field))
                }
                (Some(_), Some(_)) => Ok(()),
            };

            decision.map_err(|error| ClaimMismatch::new(error, correlation_id))?;
        }

        Ok(())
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

    const CORRELATION: &str = "corr-binding-002";
    const TENANT: &str = "tenant-verified";
    const POLICY_DOMAIN: &str = "domain-verified";
    const ISSUER: &str = "issuer-verified";

    fn transport() -> VerifiedTransport {
        VerifiedTransport::attest(
            "actor-verified",
            "producer-verified",
            "adapter-verified",
            TENANT,
            "project-verified",
            "prod",
            POLICY_DOMAIN,
            ISSUER,
        )
        .unwrap()
    }

    fn matching_claims() -> PayloadClaims {
        PayloadClaims {
            actor_ref: Some(ActorRef::claimed("actor-verified")),
            producer_id: Some("producer-verified".to_owned()),
            adapter_id: Some("adapter-verified".to_owned()),
            tenant: Some(TENANT.to_owned()),
            project: Some("project-verified".to_owned()),
            environment: Some("prod".to_owned()),
            policy_domain: Some(POLICY_DOMAIN.to_owned()),
            issuer: Some(ISSUER.to_owned()),
            unknown_fields: Vec::new(),
        }
    }

    fn reject(claims: &PayloadClaims) -> ClaimMismatch {
        transport().bind(claims, CORRELATION).unwrap_err()
    }

    fn domain(tenant: &str, grant_domain: &str, issuer: &str) -> EpochDomain {
        EpochDomain::new(tenant, grant_domain, issuer).expect("valid domain")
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
                ClaimField::PolicyDomain => claims.policy_domain = Some(forged.to_owned()),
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
            TENANT,
            "project-verified",
            "prod",
            POLICY_DOMAIN,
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

    // 7. O-5: the new policy-domain claim is mandatory; absent, blank or
    //    wildcard fails closed instead of defaulting.
    #[test]
    fn attestation_missing_policy_domain_claim_is_rejected() {
        for value in [None, Some(String::new()), Some("*".to_owned())] {
            let mut claims = matching_claims();
            claims.policy_domain = value;
            let rejection = reject(&claims);
            assert_eq!(
                rejection.error,
                BindingError::MissingClaim(ClaimField::PolicyDomain)
            );
            assert_eq!(rejection.audit.field, Some(ClaimField::PolicyDomain));
        }
    }

    // 8. O-5: the issuer claim is mandatory and never inherited.
    #[test]
    fn attestation_missing_issuer_claim_is_rejected() {
        for value in [None, Some(String::new()), Some(" * ".to_owned())] {
            let mut claims = matching_claims();
            claims.issuer = value;
            let rejection = reject(&claims);
            assert_eq!(
                rejection.error,
                BindingError::MissingClaim(ClaimField::Issuer)
            );
            assert_eq!(rejection.audit.field, Some(ClaimField::Issuer));
        }
    }

    // 9. O-5: a payload claiming another policy domain is rejected.
    #[test]
    fn attestation_cross_policy_domain_is_rejected() {
        let mut claims = matching_claims();
        claims.policy_domain = Some("domain-other".to_owned());
        let rejection = reject(&claims);
        assert_eq!(
            rejection.error,
            BindingError::Mismatch(ClaimField::PolicyDomain)
        );
        assert_eq!(rejection.audit.decision, "REJECTED");
        assert!(!format!("{:?}", rejection.audit).contains("domain-other"));
    }

    // 10. O-5: a payload claiming another issuer is rejected.
    #[test]
    fn attestation_cross_issuer_is_rejected() {
        let mut claims = matching_claims();
        claims.issuer = Some("issuer-other".to_owned());
        let rejection = reject(&claims);
        assert_eq!(rejection.error, BindingError::Mismatch(ClaimField::Issuer));
        assert_eq!(rejection.audit.field, Some(ClaimField::Issuer));
    }

    // 11. O-5: the two new authenticated dimensions fail closed at attestation.
    #[test]
    fn attestation_blank_policy_domain_or_issuer_fails_closed_at_attest() {
        let missing_policy_domain = VerifiedTransport::attest(
            "actor-verified",
            "producer-verified",
            "adapter-verified",
            TENANT,
            "project-verified",
            "prod",
            "  ",
            ISSUER,
        );
        assert_eq!(
            missing_policy_domain.map(|_| ()),
            Err(BindingError::MissingAuthenticatedDimension(
                ClaimField::PolicyDomain
            ))
        );

        let wildcard_issuer = VerifiedTransport::attest(
            "actor-verified",
            "producer-verified",
            "adapter-verified",
            TENANT,
            "project-verified",
            "prod",
            POLICY_DOMAIN,
            "*",
        );
        assert_eq!(
            wildcard_issuer.map(|_| ()),
            Err(BindingError::MissingAuthenticatedDimension(
                ClaimField::Issuer
            ))
        );
    }

    // 12. O-5: a transport whose authenticated issuer disagrees with the epoch
    //     domain cannot vouch for that domain's epoch or sequence.
    #[test]
    fn attestation_issuer_disagreeing_with_epoch_domain_is_rejected() {
        let transport = transport();
        assert_eq!(
            transport.bind_epoch_domain(&domain(TENANT, POLICY_DOMAIN, ISSUER), CORRELATION),
            Ok(())
        );

        let foreign = domain(TENANT, POLICY_DOMAIN, "issuer-other");
        let rejection = transport
            .bind_epoch_domain(&foreign, CORRELATION)
            .unwrap_err();
        assert_eq!(rejection.error, BindingError::Mismatch(ClaimField::Issuer));
        assert_eq!(rejection.audit.field, Some(ClaimField::Issuer));
        assert!(!format!("{:?}", rejection.audit).contains("issuer-other"));
    }

    // 13. O-5: the policy-domain dimension is what maps to the epoch domain's
    //     grant domain, so a cross-domain epoch lookup is rejected.
    #[test]
    fn attestation_policy_domain_disagreeing_with_epoch_domain_is_rejected() {
        let transport = transport();
        let cross_domain = domain(TENANT, "domain-other", ISSUER);
        let rejection = transport
            .bind_epoch_domain(&cross_domain, CORRELATION)
            .unwrap_err();
        assert_eq!(
            rejection.error,
            BindingError::Mismatch(ClaimField::PolicyDomain)
        );

        let cross_tenant = domain("tenant-other", POLICY_DOMAIN, ISSUER);
        let rejection = transport
            .bind_epoch_domain(&cross_tenant, CORRELATION)
            .unwrap_err();
        assert_eq!(rejection.error, BindingError::Mismatch(ClaimField::Tenant));

        let blank_anchor = transport.bind_epoch_domain(&cross_tenant, " ");
        assert_eq!(blank_anchor.unwrap_err().error, BindingError::Indeterminate);
    }

    // 14. A match is not verification: the comparison channel carries `()`,
    //     never an AuthenticatedContext, and claims have no authentication path.
    #[test]
    fn attestation_agreement_carries_no_authenticated_context() {
        fn carries_no_context(_: ()) {}

        let matched: Result<(), ClaimMismatch> = transport().bind(&matching_claims(), CORRELATION);
        matched.map(carries_no_context).expect("matched");

        let claims = matching_claims();
        assert_eq!(
            claims.authenticate(),
            Err(BindingError::ClaimsAreNotCredentials)
        );
        assert_eq!(
            transport().context().policy_domain().to_owned().as_str(),
            POLICY_DOMAIN
        );
        assert_eq!(transport().context().issuer(), ISSUER);
    }

    // 15. The dimension table and the storage width cannot drift apart.
    #[test]
    fn attestation_dimension_table_matches_storage_width() {
        assert_eq!(ClaimField::ALL.len(), DIMENSIONS);

        let unique: std::collections::BTreeSet<ClaimField> = ClaimField::ALL.into_iter().collect();
        assert_eq!(unique.len(), DIMENSIONS);
    }
}
