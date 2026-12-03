use std::error::Error;
use std::fmt;

use crate::caller_auth::AuthenticatedCaller;
use crate::tool_catalog::{RequiredPrincipalClass, TOOL_CATALOG};

/// Read-only protocol and server diagnostics.
///
/// This operation does not access memory storage and does not consume
/// request parameters.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ProtocolDiagnosticsOutput {
    pub protocol_version: &'static str,
    pub server_name: &'static str,
    pub server_version: &'static str,
    pub schema_artifact_revision: &'static str,
    pub wire_schema_version: &'static str,
    pub tool_count: usize,
    pub phase: &'static str,
    pub principal_class: RequiredPrincipalClass,
}

/// Errors returned by tool execution handlers.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ToolExecutionError {
    NotImplemented {
        reason_code: &'static str,
    },
    Unauthorized {
        reason_code: &'static str,
    },
    InvalidInput {
        message: String,
    },
    TenantScopeViolation {
        reason_code: &'static str,
    },
}

impl ToolExecutionError {
    pub fn reason_code(&self) -> &'static str {
        match self {
            Self::NotImplemented { reason_code }
            | Self::Unauthorized { reason_code }
            | Self::TenantScopeViolation { reason_code } => reason_code,
            Self::InvalidInput { .. } => "INVALID_INPUT",
        }
    }
}

impl fmt::Display for ToolExecutionError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NotImplemented { reason_code } => {
                write!(f, "tool execution is not implemented: {reason_code}")
            }
            Self::Unauthorized { reason_code } => {
                write!(f, "tool execution is unauthorized: {reason_code}")
            }
            Self::InvalidInput { message } => {
                write!(f, "invalid tool input: {message}")
            }
            Self::TenantScopeViolation { reason_code } => {
                write!(f, "tenant scope violation: {reason_code}")
            }
        }
    }
}

impl Error for ToolExecutionError {}

/// Returns protocol and server metadata for the authenticated caller.
///
/// This handler is deliberately limited to static protocol/server metadata
/// and the caller's already-authenticated principal class.
pub fn execute_protocol_diagnostics(
    caller: &AuthenticatedCaller,
) -> Result<ProtocolDiagnosticsOutput, ToolExecutionError> {
    Ok(ProtocolDiagnosticsOutput {
        protocol_version: "2024-11-05",
        server_name: env!("CARGO_PKG_NAME"),
        server_version: env!("CARGO_PKG_VERSION"),
        schema_artifact_revision: bmcp_protocol::BMCP_SCHEMA_ARTIFACT_REVISION,
        wire_schema_version: bmcp_protocol::BMCP_WIRE_SCHEMA_VERSION,
        tool_count: TOOL_CATALOG.len(),
        phase: "phase1",
        principal_class: caller.principal_class(),
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::caller_auth::CallerAuthenticator;
    use crate::caller_auth::{StartupIdentity, TrustedStartupAuthenticator};
    use crate::tool_catalog::{
        RequiredCapability, RequiredScope,
    };
    use crate::transport_context::{TransportContext, TrustedProcessIdentity};

    fn authenticated_caller() -> AuthenticatedCaller {
        let identity = StartupIdentity {
            principal_id: "diagnostics-test".to_owned(),
            tenant_id: "diagnostics-tenant".to_owned(),
            principal_class: RequiredPrincipalClass::System,
            capabilities: vec![RequiredCapability::ProtocolDiagnostics],
            scopes: vec![RequiredScope::Protocol],
        };
        let authenticator = TrustedStartupAuthenticator::new(identity);
        let transport = TransportContext::ControlledStdio {
            process_identity: TrustedProcessIdentity::new("diagnostics-test"),
        };

        authenticator
            .authenticate(&transport)
            .expect("test startup identity should authenticate")
    }

    #[test]
    fn diagnostics_output_matches_catalog_and_protocol_constants() {
        let caller = authenticated_caller();
        let output = execute_protocol_diagnostics(&caller)
            .expect("diagnostics execution should succeed");

        assert_eq!(output.protocol_version, "2024-11-05");
        assert_eq!(output.server_name, env!("CARGO_PKG_NAME"));
        assert_eq!(output.server_version, env!("CARGO_PKG_VERSION"));
        assert_eq!(
            output.schema_artifact_revision,
            bmcp_protocol::BMCP_SCHEMA_ARTIFACT_REVISION
        );
        assert_eq!(
            output.wire_schema_version,
            bmcp_protocol::BMCP_WIRE_SCHEMA_VERSION
        );
        assert_eq!(output.tool_count, TOOL_CATALOG.len());
        assert_eq!(output.phase, "phase1");
        assert_eq!(
            output.principal_class,
            RequiredPrincipalClass::System
        );
    }

    #[test]
    fn tool_execution_error_reason_codes_are_stable() {
        let cases = [
            (
                ToolExecutionError::NotImplemented {
                    reason_code: "MEMORY_READ_AUTHORITY_UNAVAILABLE",
                },
                "MEMORY_READ_AUTHORITY_UNAVAILABLE",
            ),
            (
                ToolExecutionError::Unauthorized {
                    reason_code: "CALLER_NOT_AUTHORIZED",
                },
                "CALLER_NOT_AUTHORIZED",
            ),
            (
                ToolExecutionError::InvalidInput {
                    message: "invalid value".to_owned(),
                },
                "INVALID_INPUT",
            ),
            (
                ToolExecutionError::TenantScopeViolation {
                    reason_code: "CROSS_TENANT_DENIED",
                },
                "CROSS_TENANT_DENIED",
            ),
        ];

        for (error, expected_code) in cases {
            assert_eq!(error.reason_code(), expected_code);
        }
    }
}
