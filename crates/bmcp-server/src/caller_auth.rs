use std::error::Error;
use std::fmt;

use crate::tool_catalog::{RequiredCapability, RequiredPrincipalClass, RequiredScope};
use crate::transport_context::TransportContext;

/// An authenticated principal identifier.
///
/// This value is established by the trusted startup authenticator and is
/// never deserialized from a JSON-RPC request.
#[derive(Clone, PartialEq, Eq, Hash)]
pub struct PrincipalId(String);

impl PrincipalId {
    pub(crate) fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }

    pub fn as_str(&self) -> &str {
        &self.0
    }
}

impl fmt::Display for PrincipalId {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl fmt::Debug for PrincipalId {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_tuple("PrincipalId").field(&self.0).finish()
    }
}

/// An authenticated tenant identifier.
///
/// Tenant identity is established from controlled startup configuration,
/// never from JSON-RPC request parameters.
#[derive(Clone, PartialEq, Eq, Hash)]
pub struct TenantId(String);

impl TenantId {
    pub(crate) fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }

    pub fn as_str(&self) -> &str {
        &self.0
    }
}

impl fmt::Display for TenantId {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl fmt::Debug for TenantId {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_tuple("TenantId").field(&self.0).finish()
    }
}

/// A caller authenticated from trusted transport provenance and controlled
/// startup identity configuration.
///
/// Its fields are private and it has no unchecked public constructor.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct AuthenticatedCaller {
    principal_id: PrincipalId,
    tenant_id: TenantId,
    principal_class: RequiredPrincipalClass,
    capabilities: Vec<RequiredCapability>,
    scopes: Vec<RequiredScope>,
}

impl AuthenticatedCaller {
    /// Constructs a caller from trusted startup identity configuration.
    ///
    /// Production construction is performed by
    /// `TrustedStartupAuthenticator`.
    pub(crate) fn from_startup_identity(identity: &StartupIdentity) -> Self {
        Self {
            principal_id: PrincipalId::new(identity.principal_id.clone()),
            tenant_id: TenantId::new(identity.tenant_id.clone()),
            principal_class: identity.principal_class,
            capabilities: identity.capabilities.clone(),
            scopes: identity.scopes.clone(),
        }
    }

    pub fn principal_id(&self) -> &PrincipalId {
        &self.principal_id
    }

    pub fn tenant_id(&self) -> &TenantId {
        &self.tenant_id
    }

    pub fn principal_class(&self) -> RequiredPrincipalClass {
        self.principal_class
    }

    pub fn has_capability(&self, capability: RequiredCapability) -> bool {
        self.capabilities.contains(&capability)
    }

    pub fn has_scope(&self, scope: RequiredScope) -> bool {
        self.scopes.contains(&scope)
    }
}

/// Authenticates a caller using trusted transport context.
///
/// Implementations must derive caller identity from transport provenance
/// and trusted configuration, never from JSON-RPC request parameters.
pub trait CallerAuthenticator {
    fn authenticate(
        &self,
        transport: &TransportContext,
    ) -> Result<AuthenticatedCaller, AuthenticationError>;
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum AuthenticationError {
    UntrustedTransport,
    MissingPeerIdentity,
    UnknownTransportSubject { subject: String },
    IdentityNotConfigured,
}

impl AuthenticationError {
    pub fn reason_code(&self) -> &'static str {
        match self {
            Self::UntrustedTransport => "UNTRUSTED_TRANSPORT",
            Self::MissingPeerIdentity => "MISSING_PEER_IDENTITY",
            Self::UnknownTransportSubject { .. } => "UNKNOWN_TRANSPORT_SUBJECT",
            Self::IdentityNotConfigured => "IDENTITY_NOT_CONFIGURED",
        }
    }
}

impl fmt::Display for AuthenticationError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::UntrustedTransport => {
                f.write_str("transport context is not trusted")
            }
            Self::MissingPeerIdentity => {
                f.write_str("loopback peer identity is missing or unauthenticated")
            }
            Self::UnknownTransportSubject { subject } => {
                write!(f, "transport subject is not configured: {subject}")
            }
            Self::IdentityNotConfigured => {
                f.write_str("startup identity is not configured")
            }
        }
    }
}

impl Error for AuthenticationError {}

/// Identity and authorization grants supplied through controlled server
/// startup configuration.
///
/// `main.rs` is responsible for constructing this value from process
/// startup arguments or environment configuration. It must never be
/// populated from JSON-RPC request data.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct StartupIdentity {
    pub principal_id: String,
    pub tenant_id: String,
    pub principal_class: RequiredPrincipalClass,
    pub capabilities: Vec<RequiredCapability>,
    pub scopes: Vec<RequiredScope>,
}

/// Authenticates transport subjects against one controlled startup identity.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TrustedStartupAuthenticator {
    identity: StartupIdentity,
}

impl TrustedStartupAuthenticator {
    pub fn new(identity: StartupIdentity) -> Self {
        Self { identity }
    }
}

impl CallerAuthenticator for TrustedStartupAuthenticator {
    fn authenticate(
        &self,
        transport: &TransportContext,
    ) -> Result<AuthenticatedCaller, AuthenticationError> {
        if !transport.is_trusted() {
            return Err(AuthenticationError::UntrustedTransport);
        }

        match transport {
            TransportContext::ControlledStdio { process_identity } => {
                if process_identity.subject() != self.identity.principal_id {
                    return Err(AuthenticationError::UnknownTransportSubject {
                        subject: process_identity.subject().to_owned(),
                    });
                }
            }
            TransportContext::Loopback { peer_identity } => {
                if !peer_identity.is_authenticated() {
                    return Err(AuthenticationError::MissingPeerIdentity);
                }

                if peer_identity.subject() != self.identity.principal_id {
                    return Err(AuthenticationError::UnknownTransportSubject {
                        subject: peer_identity.subject().to_owned(),
                    });
                }
            }
        }

        Ok(AuthenticatedCaller::from_startup_identity(&self.identity))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::transport_context::{
        TrustedPeerIdentity, TrustedProcessIdentity,
    };

    fn startup_identity() -> StartupIdentity {
        StartupIdentity {
            principal_id: "server-process".to_owned(),
            tenant_id: "tenant-a".to_owned(),
            principal_class: RequiredPrincipalClass::System,
            capabilities: vec![RequiredCapability::ProtocolDiagnostics],
            scopes: vec![RequiredScope::Protocol],
        }
    }

    #[test]
    fn controlled_stdio_subject_establishes_caller() {
        let authenticator = TrustedStartupAuthenticator::new(startup_identity());
        let transport = TransportContext::ControlledStdio {
            process_identity: TrustedProcessIdentity::new("server-process"),
        };

        let caller = authenticator
            .authenticate(&transport)
            .expect("configured controlled process should authenticate");

        assert_eq!(caller.principal_id().as_str(), "server-process");
        assert_eq!(caller.tenant_id().as_str(), "tenant-a");
        assert_eq!(
            caller.principal_class(),
            RequiredPrincipalClass::System
        );
        assert!(caller.has_capability(RequiredCapability::ProtocolDiagnostics));
        assert!(caller.has_scope(RequiredScope::Protocol));
    }

    #[test]
    fn mismatched_transport_subject_is_rejected() {
        let authenticator = TrustedStartupAuthenticator::new(startup_identity());
        let transport = TransportContext::ControlledStdio {
            process_identity: TrustedProcessIdentity::new("unexpected-process"),
        };

        let error = authenticator
            .authenticate(&transport)
            .expect_err("unconfigured transport subject must be rejected");

        assert_eq!(
            error,
            AuthenticationError::UnknownTransportSubject {
                subject: "unexpected-process".to_owned(),
            }
        );
        assert_eq!(error.reason_code(), "UNKNOWN_TRANSPORT_SUBJECT");
    }

    #[test]
    fn unauthenticated_loopback_peer_is_rejected() {
        let authenticator = TrustedStartupAuthenticator::new(startup_identity());
        let transport = TransportContext::Loopback {
            peer_identity: TrustedPeerIdentity::unauthenticated(),
        };

        let error = authenticator
            .authenticate(&transport)
            .expect_err("unauthenticated loopback peer must be rejected");

        assert_eq!(error, AuthenticationError::MissingPeerIdentity);
        assert_eq!(error.reason_code(), "MISSING_PEER_IDENTITY");
    }

    #[test]
    fn authentication_error_reason_codes_are_stable() {
        let cases = [
            (
                AuthenticationError::UntrustedTransport,
                "UNTRUSTED_TRANSPORT",
            ),
            (
                AuthenticationError::MissingPeerIdentity,
                "MISSING_PEER_IDENTITY",
            ),
            (
                AuthenticationError::UnknownTransportSubject {
                    subject: "unknown".to_owned(),
                },
                "UNKNOWN_TRANSPORT_SUBJECT",
            ),
            (
                AuthenticationError::IdentityNotConfigured,
                "IDENTITY_NOT_CONFIGURED",
            ),
        ];

        for (error, expected_code) in cases {
            assert_eq!(error.reason_code(), expected_code);
        }
    }
}
