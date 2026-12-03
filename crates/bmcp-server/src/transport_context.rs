use std::fmt;

/// The kind of transport through which a caller was received.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum TransportKind {
    ControlledStdio,
    Loopback,
}

/// Identity established by the trusted process-launch adapter.
///
/// The subject is deliberately redacted from Debug output.
#[derive(Clone, PartialEq, Eq)]
pub struct TrustedProcessIdentity {
    subject: String,
}

impl TrustedProcessIdentity {
    /// Creates a process identity from trusted startup configuration.
    ///
    /// Only trusted transport adapters or controlled startup configuration
    /// may call this constructor. The identity must never be derived from
    /// a JSON-RPC request.
    pub fn new(subject: impl Into<String>) -> Self {
        Self {
            subject: subject.into(),
        }
    }

    pub fn subject(&self) -> &str {
        &self.subject
    }
}

impl fmt::Debug for TrustedProcessIdentity {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("TrustedProcessIdentity(<redacted>)")
    }
}

/// Identity established by the trusted loopback-peer adapter.
///
/// A loopback address such as `127.0.0.1` does not, by itself, establish
/// caller identity. A `TrustedPeerIdentity` may only be constructed from
/// controlled startup configuration by the trusted adapter. The explicit
/// unauthenticated marker represents a connection for which that adapter
/// could not establish a peer identity.
#[derive(Clone, PartialEq, Eq)]
pub struct TrustedPeerIdentity {
    subject: String,
    authenticated: bool,
}

impl TrustedPeerIdentity {
    /// Creates an authenticated peer identity from trusted startup
    /// configuration.
    ///
    /// Only trusted transport adapters or controlled startup configuration
    /// may call this constructor. The identity must never be derived from
    /// a JSON-RPC request.
    pub fn new(subject: impl Into<String>) -> Self {
        Self {
            subject: subject.into(),
            authenticated: true,
        }
    }

    /// Creates an explicit marker for a peer whose identity was not
    /// authenticated by the trusted adapter.
    ///
    /// Only trusted transport adapters or controlled startup configuration
    /// may call this constructor. The marker must never be derived from
    /// a JSON-RPC request.
    pub fn unauthenticated() -> Self {
        Self {
            subject: String::new(),
            authenticated: false,
        }
    }

    pub fn subject(&self) -> &str {
        &self.subject
    }

    pub fn is_authenticated(&self) -> bool {
        self.authenticated
    }
}

impl fmt::Debug for TrustedPeerIdentity {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("TrustedPeerIdentity(<redacted>)")
    }
}

/// Transport provenance established by a trusted adapter.
///
/// Both variants carry identity objects constructed through the trusted
/// adapter or controlled startup configuration. Constructing the context
/// is therefore the trust boundary; `is_trusted` does not infer identity
/// from an IP address.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum TransportContext {
    ControlledStdio {
        process_identity: TrustedProcessIdentity,
    },
    Loopback {
        peer_identity: TrustedPeerIdentity,
    },
}

impl TransportContext {
    pub fn kind(&self) -> TransportKind {
        match self {
            Self::ControlledStdio { .. } => TransportKind::ControlledStdio,
            Self::Loopback { .. } => TransportKind::Loopback,
        }
    }

    /// Both context variants are created by trusted adapters.
    ///
    /// For loopback connections, trust comes from the adapter-provided
    /// identity object, not from the fact that the peer uses 127.0.0.1.
    /// An unauthenticated peer is represented explicitly and rejected by
    /// the caller authenticator.
    pub fn is_trusted(&self) -> bool {
        true
    }
}
