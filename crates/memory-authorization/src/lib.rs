//! Fail-closed authorization contract for memory storage and event-store
//! boundaries.
//!
//! This crate is independent of memory-compiler and storage adapters.
//! Capabilities are issued through an AuthorizationAuthority and validated
//! at the resource boundary.
//!
//! Replay protection is instance-scoped. Callers must retain and share the
//! same CapabilityReplayGuard across operations that share a replay domain.

use memory_domain::{
    is_rfc3339_utc, scope_set_contains_all, AuthorizationDecisionRef, OpaqueId, ScopeKind, ScopeRef,
};

use std::collections::BTreeMap;
use std::fmt;
use std::sync::Mutex;

// ---------------------------------------------------------------------------
// Errors
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AuthorizationError {
    MissingDecision,
    Denied,
    Indeterminate,
    ScopeNotGranted,
    PrincipalMismatch,
    OperationMismatch,
    ResourceMismatch,
    AudienceMismatch,
    EpochStale,
    DecisionExpired,
    DecisionRevoked,
    ReplayDetected,
    AuthorityUnavailable,
}

impl fmt::Display for AuthorizationError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{self:?}")
    }
}

impl std::error::Error for AuthorizationError {}

// ---------------------------------------------------------------------------
// Identifier types
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct PrincipalRef(OpaqueId);

impl PrincipalRef {
    pub fn new(value: impl Into<String>) -> Result<Self, AuthorizationError> {
        let value = value.into();

        if value.trim().is_empty() {
            return Err(AuthorizationError::PrincipalMismatch);
        }

        OpaqueId::new(value)
            .map(Self)
            .map_err(|_| AuthorizationError::PrincipalMismatch)
    }

    pub fn as_str(&self) -> &str {
        self.0.as_str()
    }
}

/// A scope dimension is a typed binding in the authorization scope tuple.
///
/// Missing required dimensions are DENY, never a wildcard. Each dimension
/// carries exactly one value. Environment must be bound whenever the
/// authorized resource or operation is environment-dependent.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub enum ScopeDimension {
    Tenant,
    User,
    Project,
    Agent,
    AgentInstance,
    Task,
    Session,
    Environment,
}

impl ScopeDimension {
    pub const ALL: [ScopeDimension; 8] = [
        ScopeDimension::Tenant,
        ScopeDimension::User,
        ScopeDimension::Project,
        ScopeDimension::Agent,
        ScopeDimension::AgentInstance,
        ScopeDimension::Task,
        ScopeDimension::Session,
        ScopeDimension::Environment,
    ];

    pub fn from_scope_kind(kind: &ScopeKind) -> Option<Self> {
        match kind {
            ScopeKind::Tenant => Some(Self::Tenant),
            ScopeKind::User => Some(Self::User),
            ScopeKind::Project => Some(Self::Project),
            ScopeKind::Agent => Some(Self::Agent),
            ScopeKind::AgentInstance => Some(Self::AgentInstance),
            ScopeKind::Task => Some(Self::Task),
            ScopeKind::Session => Some(Self::Session),
            ScopeKind::Environment => Some(Self::Environment),
            ScopeKind::System => None,
        }
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ScopeSet {
    scopes: Vec<ScopeRef>,
    dimensions: BTreeMap<ScopeDimension, ScopeRef>,
}

impl ScopeSet {
    pub fn new(scopes: Vec<ScopeRef>) -> Result<Self, AuthorizationError> {
        let mut unique = Vec::with_capacity(scopes.len());
        let mut dimensions = BTreeMap::new();

        for scope in scopes {
            scope
                .validate()
                .map_err(|_| AuthorizationError::ScopeNotGranted)?;

            if unique.contains(&scope) {
                continue;
            }

            if let Some(dimension) = ScopeDimension::from_scope_kind(&scope.scope_kind) {
                if dimensions.contains_key(&dimension) {
                    return Err(AuthorizationError::ScopeNotGranted);
                }

                dimensions.insert(dimension, scope.clone());
            }

            unique.push(scope);
        }

        Ok(Self {
            scopes: unique,
            dimensions,
        })
    }

    pub fn scopes(&self) -> &[ScopeRef] {
        &self.scopes
    }

    /// Returns the unique binding for a dimension, if one is present.
    pub fn scope_for_dimension(&self, dimension: ScopeDimension) -> Option<&ScopeRef> {
        self.dimensions.get(&dimension)
    }

    /// Returns true only if every required scope is granted.
    pub fn is_subset_of(&self, granted: &ScopeSet) -> bool {
        scope_set_contains_all(&granted.scopes, &self.scopes)
    }

    pub fn contains_all(&self, required: &[ScopeRef]) -> bool {
        scope_set_contains_all(&self.scopes, required)
    }

    pub fn is_empty(&self) -> bool {
        self.scopes.is_empty()
    }
}

#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub struct PermissionEpoch(u64);

impl PermissionEpoch {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct AuthorizationAudience(OpaqueId);

impl AuthorizationAudience {
    pub fn new(value: impl Into<String>) -> Result<Self, AuthorizationError> {
        OpaqueId::new(value)
            .map(Self)
            .map_err(|_| AuthorizationError::AudienceMismatch)
    }

    pub fn as_str(&self) -> &str {
        self.0.as_str()
    }
}

#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct PolicyRef(OpaqueId);

impl PolicyRef {
    pub fn new(value: impl Into<String>) -> Result<Self, AuthorizationError> {
        OpaqueId::new(value)
            .map(Self)
            .map_err(|_| AuthorizationError::Indeterminate)
    }

    pub fn as_str(&self) -> &str {
        self.0.as_str()
    }
}

#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct RequestContextRef(OpaqueId);

impl RequestContextRef {
    pub fn new(value: impl Into<String>) -> Result<Self, AuthorizationError> {
        OpaqueId::new(value)
            .map(Self)
            .map_err(|_| AuthorizationError::Indeterminate)
    }

    pub fn as_str(&self) -> &str {
        self.0.as_str()
    }
}

#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct AuthorizationResourceRef(OpaqueId);

impl AuthorizationResourceRef {
    pub fn new(value: impl Into<String>) -> Result<Self, AuthorizationError> {
        OpaqueId::new(value)
            .map(Self)
            .map_err(|_| AuthorizationError::ResourceMismatch)
    }

    pub fn as_str(&self) -> &str {
        self.0.as_str()
    }
}

// ---------------------------------------------------------------------------
// Timestamp
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub struct Timestamp(String);

impl Timestamp {
    pub fn new(value: impl Into<String>) -> Result<Self, AuthorizationError> {
        let value = value.into();

        if !is_rfc3339_utc(&value) {
            return Err(AuthorizationError::Indeterminate);
        }

        Ok(Self(value))
    }

    pub fn as_str(&self) -> &str {
        &self.0
    }

    pub fn is_expired_at(&self, now: &Timestamp) -> bool {
        self <= now
    }
}

// ---------------------------------------------------------------------------
// Operations
// ---------------------------------------------------------------------------

#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum AuthorizationOperation {
    MemoryReadVersion,
    PublicationReadState,
    MemoryListChanges,
    MemoryResolveIdempotency,
    EventReadStatus,
    EventReplay,
}

// ---------------------------------------------------------------------------
// Authorization request
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationRequest {
    pub principal: PrincipalRef,
    pub operation: AuthorizationOperation,
    pub resource: AuthorizationResourceRef,
    pub requested_scope_set: ScopeSet,
    pub audience: AuthorizationAudience,
    pub request_context: RequestContextRef,
}

impl AuthorizationRequest {
    pub fn new(
        principal: PrincipalRef,
        operation: AuthorizationOperation,
        resource: AuthorizationResourceRef,
        requested_scope_set: ScopeSet,
        audience: AuthorizationAudience,
        request_context: RequestContextRef,
    ) -> Self {
        Self {
            principal,
            operation,
            resource,
            requested_scope_set,
            audience,
            request_context,
        }
    }
}

// ---------------------------------------------------------------------------
// Authorization target
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationTarget {
    pub expected_principal: PrincipalRef,
    pub operation: AuthorizationOperation,
    pub resource: AuthorizationResourceRef,
    pub required_scope_set: ScopeSet,
    pub audience: AuthorizationAudience,
    pub required_dimensions: Vec<ScopeDimension>,
}

impl AuthorizationTarget {
    pub fn new(
        expected_principal: PrincipalRef,
        operation: AuthorizationOperation,
        resource: AuthorizationResourceRef,
        required_scope_set: ScopeSet,
        audience: AuthorizationAudience,
    ) -> Self {
        let required_dimensions = ScopeDimension::ALL
            .into_iter()
            .filter(|dimension| required_scope_set.scope_for_dimension(*dimension).is_some())
            .collect();

        Self {
            expected_principal,
            operation,
            resource,
            required_scope_set,
            audience,
            required_dimensions,
        }
    }

    /// Declares additional dimensions required by this action or resource class.
    ///
    /// Missing required dimensions are DENY, never a wildcard. Environment
    /// must be declared whenever the resource or operation is
    /// environment-dependent.
    pub fn with_required_dimensions(mut self, dimensions: Vec<ScopeDimension>) -> Self {
        self.required_dimensions = ScopeDimension::ALL
            .into_iter()
            .filter(|dimension| {
                self.required_dimensions.contains(dimension) || dimensions.contains(dimension)
            })
            .collect();

        self
    }
}

// ---------------------------------------------------------------------------
// Authorization decision
// ---------------------------------------------------------------------------

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum AuthorizationEffect {
    Allow,
    Deny,
    Indeterminate,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationDecision {
    pub effect: AuthorizationEffect,
    pub principal: PrincipalRef,
    pub operation: AuthorizationOperation,
    pub resource: AuthorizationResourceRef,
    pub granted_scope_set: ScopeSet,
    pub permission_epoch: PermissionEpoch,
    pub decision_ref: AuthorizationDecisionRef,
    pub policy_ref: PolicyRef,
    pub audience: AuthorizationAudience,
    pub issued_at: Timestamp,
    pub expires_at: Timestamp,
    pub authenticated: bool,
}

impl AuthorizationDecision {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        effect: AuthorizationEffect,
        principal: PrincipalRef,
        operation: AuthorizationOperation,
        resource: AuthorizationResourceRef,
        granted_scope_set: ScopeSet,
        permission_epoch: PermissionEpoch,
        decision_ref: AuthorizationDecisionRef,
        policy_ref: PolicyRef,
        audience: AuthorizationAudience,
        issued_at: Timestamp,
        expires_at: Timestamp,
        authenticated: bool,
    ) -> Result<Self, AuthorizationError> {
        if expires_at <= issued_at {
            return Err(AuthorizationError::DecisionExpired);
        }

        Ok(Self {
            effect,
            principal,
            operation,
            resource,
            granted_scope_set,
            permission_epoch,
            decision_ref,
            policy_ref,
            audience,
            issued_at,
            expires_at,
            authenticated,
        })
    }
}

// ---------------------------------------------------------------------------
// Verified authorization
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedAuthorization {
    decision: AuthorizationDecision,
}

impl VerifiedAuthorization {
    /// Internal constructor. Only the authority trait's default issuance
    /// path may turn a decision into a VerifiedAuthorization.
    fn from_authority_decision(decision: AuthorizationDecision) -> Self {
        Self { decision }
    }

    pub fn effect(&self) -> AuthorizationEffect {
        self.decision.effect
    }

    pub fn into_capability(self) -> AuthorizationCapability {
        AuthorizationCapability {
            principal: self.decision.principal,
            operation: self.decision.operation,
            resource: self.decision.resource,
            granted_scope_set: self.decision.granted_scope_set,
            permission_epoch: self.decision.permission_epoch,
            decision_ref: self.decision.decision_ref,
            policy_ref: self.decision.policy_ref,
            audience: self.decision.audience,
            issued_at: self.decision.issued_at,
            expires_at: self.decision.expires_at,
            effect: self.decision.effect,
            authenticated: self.decision.authenticated,
        }
    }
}

// ---------------------------------------------------------------------------
// Authorization capability
// ---------------------------------------------------------------------------

/// An opaque authorization capability issued from an authority decision.
///
/// Its fields are private and it cannot be constructed with a struct literal.
///
/// ```compile_fail
/// // Expected compiler error: E0451 (private fields).
/// fn main() {
///     let _ = memory_authorization::AuthorizationCapability {
///         principal: todo!(),
///         operation: todo!(),
///         resource: todo!(),
///         granted_scope_set: todo!(),
///         permission_epoch: todo!(),
///         decision_ref: todo!(),
///         policy_ref: todo!(),
///         audience: todo!(),
///         issued_at: todo!(),
///         expires_at: todo!(),
///         effect: todo!(),
///         authenticated: todo!(),
///     };
/// }
/// ```
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AuthorizationCapability {
    principal: PrincipalRef,
    operation: AuthorizationOperation,
    resource: AuthorizationResourceRef,
    granted_scope_set: ScopeSet,
    permission_epoch: PermissionEpoch,
    decision_ref: AuthorizationDecisionRef,
    policy_ref: PolicyRef,
    audience: AuthorizationAudience,
    issued_at: Timestamp,
    expires_at: Timestamp,
    effect: AuthorizationEffect,
    authenticated: bool,
}

impl AuthorizationCapability {
    pub fn principal(&self) -> &PrincipalRef {
        &self.principal
    }

    pub fn operation(&self) -> AuthorizationOperation {
        self.operation
    }

    pub fn resource(&self) -> &AuthorizationResourceRef {
        &self.resource
    }

    pub fn granted_scope_set(&self) -> &ScopeSet {
        &self.granted_scope_set
    }

    pub fn permission_epoch(&self) -> PermissionEpoch {
        self.permission_epoch
    }

    pub fn decision_ref(&self) -> &AuthorizationDecisionRef {
        &self.decision_ref
    }

    pub fn policy_ref(&self) -> &PolicyRef {
        &self.policy_ref
    }

    pub fn audience(&self) -> &AuthorizationAudience {
        &self.audience
    }

    pub fn issued_at(&self) -> &Timestamp {
        &self.issued_at
    }

    pub fn expires_at(&self) -> &Timestamp {
        &self.expires_at
    }

    pub fn effect(&self) -> AuthorizationEffect {
        self.effect
    }

    pub fn principal_is_authenticated(&self) -> bool {
        self.authenticated
    }
}

// ---------------------------------------------------------------------------
// Instance-scoped replay guard
// ---------------------------------------------------------------------------

/// Instance-scoped decision consumption registry.
///
/// A decision ID can be consumed only once within this guard, regardless
/// of whether a subsequent attempt uses the same resource or another one.
///
/// Different tenants or independent authorization domains must use
/// independently managed guards.
#[derive(Debug, Default)]
pub struct CapabilityReplayGuard {
    consumed: Mutex<BTreeMap<String, String>>,
}

impl CapabilityReplayGuard {
    pub fn new() -> Self {
        Self::default()
    }

    fn consume(
        &self,
        decision_id: &str,
        resource: &AuthorizationResourceRef,
    ) -> Result<(), AuthorizationError> {
        let mut consumed = self
            .consumed
            .lock()
            .map_err(|_| AuthorizationError::AuthorityUnavailable)?;

        match consumed.get(decision_id) {
            Some(_) => Err(AuthorizationError::ReplayDetected),
            None => {
                consumed.insert(decision_id.to_owned(), resource.as_str().to_owned());
                Ok(())
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Authorization authority port
// ---------------------------------------------------------------------------

/// Authority boundary for authorization decisions.
///
/// Implementors provide raw decisions through [`decide`](Self::decide).
/// The default [`authorize`](Self::authorize) method is the only public
/// issuance path for [`VerifiedAuthorization`].
///
/// External crates cannot call its private constructor directly:
///
/// ```compile_fail
/// // Expected compiler error: E0624 (private associated function).
/// fn main() {
///     let _ = memory_authorization::VerifiedAuthorization::from_authority_decision(
///         todo!(),
///     );
/// }
/// ```
pub trait AuthorizationAuthority: Send + Sync {
    /// Produces the raw decision for a request.
    ///
    /// Implementations must bind the authenticated transport principal to
    /// the operation. A caller-constructed ActorRef is not proof of
    /// authentication.
    fn decide(
        &self,
        request: &AuthorizationRequest,
    ) -> Result<AuthorizationDecision, AuthorizationError>;

    /// Obtains a decision and wraps it in the opaque verified type.
    ///
    /// Implementors may override this default method, but they cannot construct
    /// `VerifiedAuthorization` because its issuance constructor is private.
    /// Consequently, an override can only reject authorization; it cannot
    /// mint a verified authorization or widen the issuance path. This is
    /// enforced by Rust's privacy rules at compile time, not by convention.
    fn authorize(
        &self,
        request: &AuthorizationRequest,
    ) -> Result<VerifiedAuthorization, AuthorizationError> {
        let decision = self.decide(request)?;
        Ok(VerifiedAuthorization::from_authority_decision(decision))
    }

    fn revalidate(
        &self,
        capability: &AuthorizationCapability,
        target: &AuthorizationTarget,
    ) -> Result<(), AuthorizationError>;

    fn permission_epoch_high_watermark(
        &self,
        _principal: &PrincipalRef,
    ) -> Result<PermissionEpoch, AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn is_decision_revoked(
        &self,
        _decision_ref: &AuthorizationDecisionRef,
    ) -> Result<bool, AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn current_time(&self) -> Result<Timestamp, AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }
}

// ---------------------------------------------------------------------------
// Production default: fail closed
// ---------------------------------------------------------------------------

#[derive(Clone, Copy, Debug, Default)]
pub struct UnavailableAuthorizationAuthority;

impl AuthorizationAuthority for UnavailableAuthorizationAuthority {
    fn decide(
        &self,
        _request: &AuthorizationRequest,
    ) -> Result<AuthorizationDecision, AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn revalidate(
        &self,
        _capability: &AuthorizationCapability,
        _target: &AuthorizationTarget,
    ) -> Result<(), AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn permission_epoch_high_watermark(
        &self,
        _principal: &PrincipalRef,
    ) -> Result<PermissionEpoch, AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn is_decision_revoked(
        &self,
        _decision_ref: &AuthorizationDecisionRef,
    ) -> Result<bool, AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }

    fn current_time(&self) -> Result<Timestamp, AuthorizationError> {
        Err(AuthorizationError::AuthorityUnavailable)
    }
}

// ---------------------------------------------------------------------------
// Centralized capability validation
// ---------------------------------------------------------------------------

fn is_wildcard_value(value: &str) -> bool {
    let trimmed = value.trim();
    trimmed.is_empty() || trimmed == "*"
}

pub fn validate_capability(
    capability: &AuthorizationCapability,
    target: &AuthorizationTarget,
    authority: &dyn AuthorizationAuthority,
    replay_guard: &CapabilityReplayGuard,
) -> Result<(), AuthorizationError> {
    // 1. Absent and Pending references both have no issued decision data.
    if capability.decision_ref.data().is_none() {
        return Err(AuthorizationError::MissingDecision);
    }

    // 2. Only an explicit Allow is admissible.
    match capability.effect {
        AuthorizationEffect::Allow => {}
        AuthorizationEffect::Deny => {
            return Err(AuthorizationError::Denied);
        }
        AuthorizationEffect::Indeterminate => {
            return Err(AuthorizationError::Indeterminate);
        }
    }

    // 3. Principal must be authenticated and match the expected principal.
    if !capability.authenticated || capability.principal != target.expected_principal {
        return Err(AuthorizationError::PrincipalMismatch);
    }

    // 4. Operation must match exactly.
    if capability.operation != target.operation {
        return Err(AuthorizationError::OperationMismatch);
    }

    // 5. Resource must match exactly.
    if capability.resource != target.resource {
        return Err(AuthorizationError::ResourceMismatch);
    }

    // 6. Audience must match exactly.
    if capability.audience != target.audience {
        return Err(AuthorizationError::AudienceMismatch);
    }

    // 7. Empty scope sets cannot authorize access. Every required scope
    // must be present in the granted set; intersection is not sufficient.
    if target.required_scope_set.is_empty()
        || capability.granted_scope_set.is_empty()
        || !target
            .required_scope_set
            .is_subset_of(&capability.granted_scope_set)
    {
        return Err(AuthorizationError::ScopeNotGranted);
    }

    // Every declared dimension needs a concrete required and matching
    // granted binding. Missing dimensions are DENY, never a wildcard.
    // Environment must be bound whenever the resource or operation is
    // environment-dependent.
    for dimension in &target.required_dimensions {
        let required = target
            .required_scope_set
            .scope_for_dimension(*dimension)
            .ok_or(AuthorizationError::ScopeNotGranted)?;
        let granted = capability
            .granted_scope_set
            .scope_for_dimension(*dimension)
            .ok_or(AuthorizationError::ScopeNotGranted)?;

        if is_wildcard_value(required.scope_id.as_str())
            || is_wildcard_value(&required.namespace_key)
            || is_wildcard_value(granted.scope_id.as_str())
            || is_wildcard_value(&granted.namespace_key)
            || required != granted
        {
            return Err(AuthorizationError::ScopeNotGranted);
        }
    }

    // 8. Check the authoritative epoch high-watermark.
    let high_watermark = authority.permission_epoch_high_watermark(&capability.principal)?;

    if capability.permission_epoch < high_watermark {
        return Err(AuthorizationError::EpochStale);
    }

    // 8b. Check expiry using the authority's current time.
    let now = authority.current_time()?;

    if capability.expires_at.is_expired_at(&now) {
        return Err(AuthorizationError::DecisionExpired);
    }

    // 9. Check authoritative revocation state.
    if authority.is_decision_revoked(&capability.decision_ref)? {
        return Err(AuthorizationError::DecisionRevoked);
    }

    // 10. Authority performs final revalidation before consuming the
    // decision. A failed revalidation must not burn a valid decision.
    authority.revalidate(capability, target)?;

    // 11. Consume the decision ID exactly once after every other check
    // has succeeded. The placeholder is not an alternate MissingDecision
    // rejection point; the explicit check above owns that error.
    let decision_id = capability
        .decision_ref
        .data()
        .map(|data| data.decision_id.as_str())
        .unwrap_or("<missing-decision>");

    replay_guard.consume(decision_id, &capability.resource)?;

    Ok(())
}

// ---------------------------------------------------------------------------
// Optional capability boundary
// ---------------------------------------------------------------------------

pub fn validate_optional_capability(
    capability: Option<&AuthorizationCapability>,
    target: &AuthorizationTarget,
    authority: &dyn AuthorizationAuthority,
    replay_guard: &CapabilityReplayGuard,
) -> Result<(), AuthorizationError> {
    let capability = capability.ok_or(AuthorizationError::MissingDecision)?;

    validate_capability(capability, target, authority, replay_guard)
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

#[cfg(test)]
mod tests {
    use super::*;

    use memory_domain::{
        AuthorizationDecisionData, AuthorizationDecisionKind, AuthorizationDecisionRef, IssuerId,
        OpaqueId, ScopeKind, ScopeRef, I_DEV_BASELINE_ISSUER,
    };

    use std::collections::BTreeSet;
    use std::sync::Mutex;

    const NOW: &str = "2026-11-27T12:00:00Z";
    const LATER: &str = "2026-11-27T13:00:00Z";

    #[derive(Clone, Copy, Debug, Eq, PartialEq)]
    enum AuthorityMode {
        Normal,
        Indeterminate,
        Unavailable,
    }

    struct TestAuthority {
        high_watermark: PermissionEpoch,
        revoked: BTreeSet<String>,
        mode: AuthorityMode,
        now: Timestamp,
        revalidation_error: Option<AuthorizationError>,
        revalidated: Mutex<usize>,
    }

    impl TestAuthority {
        fn new() -> Self {
            Self {
                high_watermark: PermissionEpoch::new(1),
                revoked: BTreeSet::new(),
                mode: AuthorityMode::Normal,
                now: Timestamp::new(NOW).unwrap(),
                revalidation_error: None,
                revalidated: Mutex::new(0),
            }
        }

        fn unavailable() -> Self {
            let mut authority = Self::new();
            authority.mode = AuthorityMode::Unavailable;
            authority
        }

        fn indeterminate() -> Self {
            let mut authority = Self::new();
            authority.mode = AuthorityMode::Indeterminate;
            authority
        }

        fn revoke(&mut self, decision_id: &str) {
            self.revoked.insert(decision_id.to_owned());
        }

        fn set_high_watermark(&mut self, epoch: u64) {
            self.high_watermark = PermissionEpoch::new(epoch);
        }

        fn decision_is_revoked(&self, decision_ref: &AuthorizationDecisionRef) -> bool {
            decision_ref
                .data()
                .is_some_and(|data| self.revoked.contains(data.decision_id.as_str()))
        }
    }

    impl AuthorizationAuthority for TestAuthority {
        fn decide(
            &self,
            request: &AuthorizationRequest,
        ) -> Result<AuthorizationDecision, AuthorizationError> {
            let effect = match self.mode {
                AuthorityMode::Normal | AuthorityMode::Unavailable => AuthorizationEffect::Allow,
                AuthorityMode::Indeterminate => AuthorizationEffect::Indeterminate,
            };

            let decision_ref =
                make_decision_ref(&format!("decision-{}", request.request_context.as_str()));

            AuthorizationDecision::new(
                effect,
                request.principal.clone(),
                request.operation,
                request.resource.clone(),
                request.requested_scope_set.clone(),
                self.high_watermark,
                decision_ref,
                PolicyRef::new("test-policy").unwrap(),
                request.audience.clone(),
                Timestamp::new(NOW).unwrap(),
                Timestamp::new(LATER).unwrap(),
                true,
            )
        }

        fn revalidate(
            &self,
            _capability: &AuthorizationCapability,
            _target: &AuthorizationTarget,
        ) -> Result<(), AuthorizationError> {
            if self.mode == AuthorityMode::Unavailable {
                return Err(AuthorizationError::AuthorityUnavailable);
            }

            let mut count = self
                .revalidated
                .lock()
                .map_err(|_| AuthorizationError::AuthorityUnavailable)?;

            *count += 1;

            if let Some(error) = &self.revalidation_error {
                return Err(error.clone());
            }

            Ok(())
        }

        fn permission_epoch_high_watermark(
            &self,
            _principal: &PrincipalRef,
        ) -> Result<PermissionEpoch, AuthorizationError> {
            Ok(self.high_watermark)
        }

        fn is_decision_revoked(
            &self,
            decision_ref: &AuthorizationDecisionRef,
        ) -> Result<bool, AuthorizationError> {
            Ok(self.decision_is_revoked(decision_ref))
        }

        fn current_time(&self) -> Result<Timestamp, AuthorizationError> {
            Ok(self.now.clone())
        }
    }

    fn make_decision_ref(id: &str) -> AuthorizationDecisionRef {
        AuthorizationDecisionRef::from_issued_data(AuthorizationDecisionData {
            decision_id: OpaqueId::new(id).unwrap(),
            issuer: IssuerId::new(I_DEV_BASELINE_ISSUER).unwrap(),
            subject_digest: OpaqueId::new("a".repeat(64)).unwrap(),
            issued_at: NOW.to_owned(),
            decision_kind: AuthorizationDecisionKind::Approved,
        })
        .unwrap()
    }

    fn scope_of(kind: ScopeKind, id: &str, namespace: &str) -> ScopeRef {
        ScopeRef {
            scope_id: OpaqueId::new(id).unwrap(),
            scope_kind: kind,
            namespace_key: namespace.to_owned(),
        }
    }

    fn principal() -> PrincipalRef {
        PrincipalRef::new("principal-test").unwrap()
    }

    fn audience() -> AuthorizationAudience {
        AuthorizationAudience::new("memory-storage").unwrap()
    }

    fn resource(id: &str) -> AuthorizationResourceRef {
        AuthorizationResourceRef::new(id).unwrap()
    }

    fn scopes_of(bindings: &[(ScopeKind, &str, &str)]) -> ScopeSet {
        ScopeSet::new(
            bindings
                .iter()
                .map(|(kind, id, namespace)| scope_of(kind.clone(), id, namespace))
                .collect(),
        )
        .unwrap()
    }

    fn scopes(ids: &[&str]) -> ScopeSet {
        let kinds = [
            ScopeKind::User,
            ScopeKind::Project,
            ScopeKind::Agent,
            ScopeKind::AgentInstance,
            ScopeKind::Task,
            ScopeKind::Session,
            ScopeKind::Environment,
            ScopeKind::Tenant,
        ];

        ScopeSet::new(
            ids.iter()
                .enumerate()
                .map(|(index, id)| {
                    scope_of(
                        kinds.get(index).cloned().unwrap_or(ScopeKind::System),
                        id,
                        "test-namespace",
                    )
                })
                .collect(),
        )
        .unwrap()
    }

    fn target(resource_id: &str, required_scopes: &[&str]) -> AuthorizationTarget {
        AuthorizationTarget::new(
            principal(),
            AuthorizationOperation::MemoryReadVersion,
            resource(resource_id),
            scopes(required_scopes),
            audience(),
        )
    }

    fn capability(
        decision_id: &str,
        resource_id: &str,
        granted_scopes: &[&str],
        epoch: u64,
        effect: AuthorizationEffect,
    ) -> AuthorizationCapability {
        capability_with_scope_set(
            decision_id,
            resource_id,
            scopes(granted_scopes),
            epoch,
            effect,
        )
    }

    fn capability_with_scope_set(
        decision_id: &str,
        resource_id: &str,
        granted_scope_set: ScopeSet,
        epoch: u64,
        effect: AuthorizationEffect,
    ) -> AuthorizationCapability {
        let decision = AuthorizationDecision::new(
            effect,
            principal(),
            AuthorizationOperation::MemoryReadVersion,
            resource(resource_id),
            granted_scope_set,
            PermissionEpoch::new(epoch),
            make_decision_ref(decision_id),
            PolicyRef::new("test-policy").unwrap(),
            audience(),
            Timestamp::new(NOW).unwrap(),
            Timestamp::new(LATER).unwrap(),
            true,
        )
        .unwrap();

        VerifiedAuthorization::from_authority_decision(decision).into_capability()
    }

    fn dimension_case(
        decision_id: &str,
        resource_id: &str,
        required: ScopeSet,
        granted: ScopeSet,
    ) -> (AuthorizationCapability, AuthorizationTarget) {
        (
            capability_with_scope_set(
                decision_id,
                resource_id,
                granted,
                1,
                AuthorizationEffect::Allow,
            ),
            AuthorizationTarget::new(
                principal(),
                AuthorizationOperation::MemoryReadVersion,
                resource(resource_id),
                required,
                audience(),
            ),
        )
    }

    fn request() -> AuthorizationRequest {
        AuthorizationRequest::new(
            principal(),
            AuthorizationOperation::MemoryReadVersion,
            resource("memory-1"),
            scopes(&["scope-A"]),
            audience(),
            RequestContextRef::new("request-test").unwrap(),
        )
    }

    fn validate(
        capability: &AuthorizationCapability,
        target: &AuthorizationTarget,
        authority: &dyn AuthorizationAuthority,
        guard: &CapabilityReplayGuard,
    ) -> Result<(), AuthorizationError> {
        validate_capability(capability, target, authority, guard)
    }

    // 1. Requested scope B is not present in the granted set A.
    #[test]
    fn authz_rejects_scope_not_in_grant() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-scope-001",
            "memory-1",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(&cap, &target("memory-1", &["scope-B"]), &authority, &guard,),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    // 2. Resource B cannot be accessed using a capability for resource A.
    #[test]
    fn authz_rejects_cross_scope_resource() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-cross-scope-002",
            "memory-A",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(&cap, &target("memory-B", &["scope-A"]), &authority, &guard,),
            Err(AuthorizationError::ResourceMismatch)
        );
    }

    // 3. The capability epoch is below the authority high-watermark.
    #[test]
    fn authz_rejects_epoch_below_high_watermark() {
        let mut authority = TestAuthority::new();
        authority.set_high_watermark(5);

        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-epoch-003",
            "memory-1",
            &["scope-A"],
            4,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(&cap, &target("memory-1", &["scope-A"]), &authority, &guard,),
            Err(AuthorizationError::EpochStale)
        );
    }

    // 4. The authoritative source reports the decision as revoked.
    #[test]
    fn authz_rejects_revoked_decision() {
        let mut authority = TestAuthority::new();
        authority.revoke("negative-revoked-004");

        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-revoked-004",
            "memory-1",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(&cap, &target("memory-1", &["scope-A"]), &authority, &guard,),
            Err(AuthorizationError::DecisionRevoked)
        );
    }

    // 5. The same decision ID cannot be rebound to a different resource.
    #[test]
    fn authz_rejects_decision_replay_on_other_resource() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let first = capability(
            "negative-replay-005",
            "memory-A",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        let second = capability(
            "negative-replay-005",
            "memory-B",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(
                &first,
                &target("memory-A", &["scope-A"]),
                &authority,
                &guard,
            ),
            Ok(())
        );

        assert_eq!(
            validate(
                &second,
                &target("memory-B", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::ReplayDetected)
        );
    }

    // 6. Reusing the same publication decision is rejected.
    #[test]
    fn authz_rejects_duplicate_publication() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-publication-006",
            "publication-006",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        let publication_target = target("publication-006", &["scope-A"]);

        assert_eq!(
            validate(&cap, &publication_target, &authority, &guard,),
            Ok(())
        );

        assert_eq!(
            validate(&cap, &publication_target, &authority, &guard,),
            Err(AuthorizationError::ReplayDetected)
        );
    }

    // 7. An omitted capability is rejected at the boundary.
    #[test]
    fn authz_rejects_missing_capability() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        assert_eq!(
            validate_optional_capability(
                None,
                &target("memory-1", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::MissingDecision)
        );
    }

    // 8. An Absent decision reference has no decision data.
    #[test]
    fn authz_rejects_absent_decision_ref() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let decision = AuthorizationDecision::new(
            AuthorizationEffect::Allow,
            principal(),
            AuthorizationOperation::MemoryReadVersion,
            resource("memory-absent-008"),
            scopes(&["scope-A"]),
            PermissionEpoch::new(1),
            AuthorizationDecisionRef::absent(),
            PolicyRef::new("test-policy").unwrap(),
            audience(),
            Timestamp::new(NOW).unwrap(),
            Timestamp::new(LATER).unwrap(),
            true,
        )
        .unwrap();

        let cap = VerifiedAuthorization::from_authority_decision(decision).into_capability();

        assert_eq!(
            validate(
                &cap,
                &target("memory-absent-008", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::MissingDecision)
        );
    }

    // 9. An Indeterminate decision cannot authorize access.
    #[test]
    fn authz_rejects_indeterminate_authority() {
        let authority = TestAuthority::indeterminate();
        let guard = CapabilityReplayGuard::new();

        let verified = authority.authorize(&request()).unwrap();
        let cap = verified.into_capability();

        assert_eq!(
            validate(&cap, &target("memory-1", &["scope-A"]), &authority, &guard,),
            Err(AuthorizationError::Indeterminate)
        );
    }

    // 10. An unavailable authority fails closed during capability
    // revalidation. The other authority interfaces remain available.
    #[test]
    fn authz_rejects_unavailable_authority() {
        let authority = TestAuthority::unavailable();
        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-unavailable-010",
            "memory-unavailable-010",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(
                &cap,
                &target("memory-unavailable-010", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::AuthorityUnavailable)
        );
    }

    #[test]
    fn unavailable_production_authority_rejects_authorization() {
        let authority = UnavailableAuthorizationAuthority;

        assert_eq!(
            authority.authorize(&request()).map(|_| ()),
            Err(AuthorizationError::AuthorityUnavailable)
        );
    }

    #[test]
    fn unavailable_production_authority_rejects_revalidation() {
        let authority = UnavailableAuthorizationAuthority;
        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "production-unavailable-011",
            "production-memory-011",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(
                &cap,
                &target("production-memory-011", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::AuthorityUnavailable)
        );
    }

    #[test]
    fn timestamp_rejects_invalid_calendar_date() {
        assert_eq!(
            Timestamp::new("2026-02-30T12:00:00Z"),
            Err(AuthorizationError::Indeterminate)
        );
    }

    #[test]
    fn timestamp_accepts_valid_utc_value() {
        assert_eq!(Timestamp::new(NOW).unwrap().as_str(), NOW);
    }

    #[test]
    fn scope_set_requires_every_requested_scope() {
        let granted = scopes_of(&[
            (ScopeKind::User, "scope-A", "test-namespace"),
            (ScopeKind::Project, "scope-B", "test-namespace"),
        ]);
        let requested = scopes_of(&[
            (ScopeKind::User, "scope-A", "test-namespace"),
            (ScopeKind::Project, "scope-B", "test-namespace"),
        ]);

        assert!(requested.is_subset_of(&granted));

        assert!(!scopes_of(&[
            (ScopeKind::User, "scope-A", "test-namespace"),
            (ScopeKind::Project, "scope-C", "test-namespace"),
        ])
        .is_subset_of(&granted));
    }

    #[test]
    fn scope_set_rejects_duplicate_dimension() {
        assert_eq!(
            ScopeSet::new(vec![
                scope_of(ScopeKind::User, "user-a", "test-namespace"),
                scope_of(ScopeKind::User, "user-b", "test-namespace"),
            ]),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn authz_rejects_cross_tenant_scope() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();
        let (cap, target) = dimension_case(
            "negative-cross-tenant-023",
            "memory-cross-tenant-023",
            scopes_of(&[
                (ScopeKind::Tenant, "tenant-B", "test-namespace"),
                (ScopeKind::User, "user-1", "test-namespace"),
            ]),
            scopes_of(&[
                (ScopeKind::Tenant, "tenant-A", "test-namespace"),
                (ScopeKind::User, "user-1", "test-namespace"),
            ]),
        );

        assert_eq!(
            validate(&cap, &target, &authority, &guard),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn authz_rejects_missing_environment_dimension() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();
        let (cap, target) = dimension_case(
            "negative-missing-environment-024",
            "memory-missing-environment-024",
            scopes_of(&[
                (ScopeKind::User, "user-1", "test-namespace"),
                (ScopeKind::Environment, "prod", "test-namespace"),
            ]),
            scopes_of(&[(ScopeKind::User, "user-1", "test-namespace")]),
        );

        assert_eq!(
            validate(&cap, &target, &authority, &guard),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn authz_rejects_wildcard_dimension_value() {
        let authority = TestAuthority::new();
        let required = scopes_of(&[(ScopeKind::Environment, "prod", "test-namespace")]);
        let (wildcard_id_cap, target) = dimension_case(
            "negative-wildcard-id-025",
            "memory-wildcard-025",
            required.clone(),
            scopes_of(&[(ScopeKind::Environment, "*", "test-namespace")]),
        );
        let (wildcard_namespace_cap, _) = dimension_case(
            "negative-wildcard-namespace-026",
            "memory-wildcard-025",
            required,
            scopes_of(&[(ScopeKind::Environment, "prod", "   ")]),
        );

        assert_eq!(
            validate(
                &wildcard_id_cap,
                &target,
                &authority,
                &CapabilityReplayGuard::new()
            ),
            Err(AuthorizationError::ScopeNotGranted)
        );
        assert_eq!(
            validate(
                &wildcard_namespace_cap,
                &target,
                &authority,
                &CapabilityReplayGuard::new()
            ),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn authz_rejects_wildcard_even_when_both_sides_wildcard() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();
        let wildcard = scopes_of(&[(ScopeKind::Environment, "*", "test-namespace")]);
        let (cap, target) = dimension_case(
            "negative-wildcard-equal-027",
            "memory-wildcard-equal-027",
            wildcard.clone(),
            wildcard,
        );

        assert_eq!(
            validate(&cap, &target, &authority, &guard),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn authz_rejects_declared_dimension_without_required_value() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();
        let system_scopes = scopes_of(&[(ScopeKind::System, "system-a", "test-namespace")]);
        let (cap, target) = dimension_case(
            "negative-declared-missing-028",
            "memory-declared-missing-028",
            system_scopes.clone(),
            system_scopes,
        );
        let target = target.with_required_dimensions(vec![ScopeDimension::Environment]);

        assert_eq!(
            validate(&cap, &target, &authority, &guard),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn authz_accepts_complete_matching_dimensions() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();
        let (cap, target) = dimension_case(
            "positive-complete-dimensions-029",
            "memory-complete-dimensions-029",
            scopes_of(&[
                (ScopeKind::Tenant, "tenant-1", "test-namespace"),
                (ScopeKind::User, "user-1", "test-namespace"),
                (ScopeKind::Environment, "prod", "test-namespace"),
            ]),
            scopes_of(&[
                (ScopeKind::Tenant, "tenant-1", "test-namespace"),
                (ScopeKind::User, "user-1", "test-namespace"),
                (ScopeKind::Environment, "prod", "test-namespace"),
                (ScopeKind::Project, "project-extra", "test-namespace"),
            ]),
        );

        assert_eq!(validate(&cap, &target, &authority, &guard), Ok(()));
    }

    #[test]
    fn authz_still_enforces_scope_subset_when_dimensions_match() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();
        let (cap, target) = dimension_case(
            "negative-subset-after-dimensions-030",
            "memory-subset-after-dimensions-030",
            scopes_of(&[
                (ScopeKind::User, "user-1", "test-namespace"),
                (ScopeKind::System, "system-a", "test-namespace"),
            ]),
            scopes_of(&[(ScopeKind::User, "user-1", "test-namespace")]),
        );

        assert_eq!(
            validate(&cap, &target, &authority, &guard),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn pending_decision_is_not_proof() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let decision = AuthorizationDecision::new(
            AuthorizationEffect::Allow,
            principal(),
            AuthorizationOperation::MemoryReadVersion,
            resource("memory-pending"),
            scopes(&["scope-A"]),
            PermissionEpoch::new(1),
            AuthorizationDecisionRef::pending_i(),
            PolicyRef::new("test-policy").unwrap(),
            audience(),
            Timestamp::new(NOW).unwrap(),
            Timestamp::new(LATER).unwrap(),
            true,
        )
        .unwrap();

        let cap = VerifiedAuthorization::from_authority_decision(decision).into_capability();

        assert_eq!(
            validate(
                &cap,
                &target("memory-pending", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::MissingDecision)
        );
    }

    #[test]
    fn authority_revalidation_error_is_preserved_without_consuming_decision() {
        let mut authority = TestAuthority::new();
        authority.revalidation_error = Some(AuthorizationError::DecisionRevoked);

        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-revalidation-015",
            "memory-revalidation-015",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        let target = target("memory-revalidation-015", &["scope-A"]);

        assert_eq!(
            validate(&cap, &target, &authority, &guard,),
            Err(AuthorizationError::DecisionRevoked)
        );

        // Once revalidation succeeds, the same decision remains usable.
        authority.revalidation_error = None;

        assert_eq!(validate(&cap, &target, &authority, &guard,), Ok(()));

        // A successful validation consumes the decision exactly once.
        assert_eq!(
            validate(&cap, &target, &authority, &guard,),
            Err(AuthorizationError::ReplayDetected)
        );
    }

    #[test]
    fn denied_effect_is_not_allow() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-denied-016",
            "memory-denied-016",
            &["scope-A"],
            1,
            AuthorizationEffect::Deny,
        );

        assert_eq!(
            validate(
                &cap,
                &target("memory-denied-016", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::Denied)
        );
    }

    #[test]
    fn unauthenticated_principal_is_rejected() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let decision = AuthorizationDecision::new(
            AuthorizationEffect::Allow,
            principal(),
            AuthorizationOperation::MemoryReadVersion,
            resource("memory-unauthenticated"),
            scopes(&["scope-A"]),
            PermissionEpoch::new(1),
            make_decision_ref("negative-unauthenticated-017"),
            PolicyRef::new("test-policy").unwrap(),
            audience(),
            Timestamp::new(NOW).unwrap(),
            Timestamp::new(LATER).unwrap(),
            false,
        )
        .unwrap();

        let cap = VerifiedAuthorization::from_authority_decision(decision).into_capability();

        assert_eq!(
            validate(
                &cap,
                &target("memory-unauthenticated", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::PrincipalMismatch)
        );
    }

    #[test]
    fn replay_guards_are_instance_isolated() {
        let authority = TestAuthority::new();

        let cap = capability(
            "isolated-decision-018",
            "memory-isolated-018",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        let first_guard = CapabilityReplayGuard::new();
        let second_guard = CapabilityReplayGuard::new();
        let target = target("memory-isolated-018", &["scope-A"]);

        assert_eq!(validate(&cap, &target, &authority, &first_guard), Ok(()));

        assert_eq!(validate(&cap, &target, &authority, &second_guard), Ok(()));

        assert_eq!(
            validate(&cap, &target, &authority, &first_guard),
            Err(AuthorizationError::ReplayDetected)
        );
    }

    #[test]
    fn authz_rejects_empty_required_scope_set() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-empty-required-scope-021",
            "memory-empty-required-scope-021",
            &["scope-A"],
            1,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(
                &cap,
                &target("memory-empty-required-scope-021", &[]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn empty_granted_scope_set_is_not_authorization() {
        let authority = TestAuthority::new();
        let guard = CapabilityReplayGuard::new();

        let cap = capability(
            "negative-empty-granted-scope-022",
            "memory-empty-granted-scope-022",
            &[],
            1,
            AuthorizationEffect::Allow,
        );

        assert_eq!(
            validate(
                &cap,
                &target("memory-empty-granted-scope-022", &["scope-A"]),
                &authority,
                &guard,
            ),
            Err(AuthorizationError::ScopeNotGranted)
        );
    }

    #[test]
    fn caller_decision_alone_is_not_a_capability() {
        let caller_decision = AuthorizationDecision::new(
            AuthorizationEffect::Allow,
            principal(),
            AuthorizationOperation::MemoryReadVersion,
            resource("memory-1"),
            scopes(&["scope-A"]),
            PermissionEpoch::new(1),
            make_decision_ref("caller-constructed-allow"),
            PolicyRef::new("caller-policy").unwrap(),
            audience(),
            Timestamp::new(NOW).unwrap(),
            Timestamp::new(LATER).unwrap(),
            true,
        )
        .unwrap();

        assert_eq!(caller_decision.effect, AuthorizationEffect::Allow);
        assert!(caller_decision.authenticated);
        assert!(caller_decision.decision_ref.data().is_some());

        let unavailable = UnavailableAuthorizationAuthority;

        assert_eq!(
            unavailable.authorize(&request()).map(|_| ()),
            Err(AuthorizationError::AuthorityUnavailable)
        );

        // A raw caller-created decision has no public conversion path to
        // VerifiedAuthorization or AuthorizationCapability.

        let trusted_authority = TestAuthority::new();
        let verified = trusted_authority.authorize(&request()).unwrap();
        let cap = verified.into_capability();

        assert_eq!(
            validate_capability(
                &cap,
                &target("memory-1", &["scope-A"]),
                &unavailable,
                &CapabilityReplayGuard::new(),
            ),
            Err(AuthorizationError::AuthorityUnavailable)
        );
    }
}
