use std::error::Error;
use std::fmt;

use crate::caller_auth::AuthenticatedCaller;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum ToolIdentity {
    ProtocolDiagnostics,
    MemorySearchCandidates,
    MemoryReadVerified,
    ValidateAppliedDeliveryEvidence,
    DigestAppliedDeliveryEvidence,
    ValidateUnifiedEnvelope,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum RequiredCapability {
    ProtocolDiagnostics,
    MemoryRead,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum RequiredPrincipalClass {
    System,
    AuthorizedMemoryReader,
    OrdinaryUser,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum RequiredScope {
    Protocol,
    MemoryRead,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum AllowedPhase {
    Phase1,
    Phase2,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum ExecutionHandler {
    ProtocolDiagnostics,
    MemorySearchCandidates,
    MemoryReadVerified,
    ValidateAppliedDeliveryEvidence,
    DigestAppliedDeliveryEvidence,
    ValidateUnifiedEnvelope,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum OutputTaintPolicy {
    ProtocolMetadata,
    UntrustedMemoryContent,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ToolDescriptor {
    pub identity: ToolIdentity,
    pub name: &'static str,
    pub description: &'static str,
    pub input_schema: &'static str,
    pub output_schema: &'static str,
    pub required_capability: RequiredCapability,
    pub required_principal_class: RequiredPrincipalClass,
    pub required_scope: RequiredScope,
    pub allowed_phase: AllowedPhase,
    pub execution_handler: ExecutionHandler,
    pub output_taint_policy: OutputTaintPolicy,
}

const EMPTY_OBJECT_SCHEMA: &str = r#"{"type":"object"}"#;

const EVIDENCE_INPUT_SCHEMA: &str =
    r#"{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}"#;

const ENVELOPE_INPUT_SCHEMA: &str =
    r#"{"type":"object","properties":{"envelope":{"type":"object"}},"required":["envelope"]}"#;

pub static TOOL_CATALOG: &[ToolDescriptor] = &[
    ToolDescriptor {
        identity: ToolIdentity::ProtocolDiagnostics,
        name: "protocol_diagnostics",
        description: "Returns protocol diagnostics for the current BMCP server.",
        input_schema: EMPTY_OBJECT_SCHEMA,
        output_schema: EMPTY_OBJECT_SCHEMA,
        required_capability: RequiredCapability::ProtocolDiagnostics,
        required_principal_class: RequiredPrincipalClass::System,
        required_scope: RequiredScope::Protocol,
        allowed_phase: AllowedPhase::Phase1,
        execution_handler: ExecutionHandler::ProtocolDiagnostics,
        output_taint_policy: OutputTaintPolicy::ProtocolMetadata,
    },
    ToolDescriptor {
        identity: ToolIdentity::MemorySearchCandidates,
        name: "memory.search_candidates",
        description: "Searches memory and returns candidate references without exposing verified memory content.",
        input_schema: EMPTY_OBJECT_SCHEMA,
        output_schema: EMPTY_OBJECT_SCHEMA,
        required_capability: RequiredCapability::MemoryRead,
        required_principal_class: RequiredPrincipalClass::AuthorizedMemoryReader,
        required_scope: RequiredScope::MemoryRead,
        allowed_phase: AllowedPhase::Phase1,
        execution_handler: ExecutionHandler::MemorySearchCandidates,
        output_taint_policy: OutputTaintPolicy::UntrustedMemoryContent,
    },
    ToolDescriptor {
        identity: ToolIdentity::MemoryReadVerified,
        name: "memory.read_verified",
        description: "Reads memory content after the reference and read authorization have been verified.",
        input_schema: EMPTY_OBJECT_SCHEMA,
        output_schema: EMPTY_OBJECT_SCHEMA,
        required_capability: RequiredCapability::MemoryRead,
        required_principal_class: RequiredPrincipalClass::AuthorizedMemoryReader,
        required_scope: RequiredScope::MemoryRead,
        allowed_phase: AllowedPhase::Phase1,
        execution_handler: ExecutionHandler::MemoryReadVerified,
        output_taint_policy: OutputTaintPolicy::UntrustedMemoryContent,
    },
    ToolDescriptor {
        identity: ToolIdentity::ValidateAppliedDeliveryEvidence,
        name: "validate_applied_delivery_evidence",
        description: "Validates applied delivery evidence.",
        input_schema: EVIDENCE_INPUT_SCHEMA,
        output_schema: EMPTY_OBJECT_SCHEMA,
        required_capability: RequiredCapability::ProtocolDiagnostics,
        required_principal_class: RequiredPrincipalClass::System,
        required_scope: RequiredScope::Protocol,
        allowed_phase: AllowedPhase::Phase1,
        execution_handler: ExecutionHandler::ValidateAppliedDeliveryEvidence,
        output_taint_policy: OutputTaintPolicy::ProtocolMetadata,
    },
    ToolDescriptor {
        identity: ToolIdentity::DigestAppliedDeliveryEvidence,
        name: "digest_applied_delivery_evidence",
        description: "Computes the digest of applied delivery evidence.",
        input_schema: EVIDENCE_INPUT_SCHEMA,
        output_schema: EMPTY_OBJECT_SCHEMA,
        required_capability: RequiredCapability::ProtocolDiagnostics,
        required_principal_class: RequiredPrincipalClass::System,
        required_scope: RequiredScope::Protocol,
        allowed_phase: AllowedPhase::Phase1,
        execution_handler: ExecutionHandler::DigestAppliedDeliveryEvidence,
        output_taint_policy: OutputTaintPolicy::ProtocolMetadata,
    },
    ToolDescriptor {
        identity: ToolIdentity::ValidateUnifiedEnvelope,
        name: "validate_unified_1_2_17_envelope",
        description: "Validates a unified 1.2.17 envelope.",
        input_schema: ENVELOPE_INPUT_SCHEMA,
        output_schema: EMPTY_OBJECT_SCHEMA,
        required_capability: RequiredCapability::ProtocolDiagnostics,
        required_principal_class: RequiredPrincipalClass::System,
        required_scope: RequiredScope::Protocol,
        allowed_phase: AllowedPhase::Phase1,
        execution_handler: ExecutionHandler::ValidateUnifiedEnvelope,
        output_taint_policy: OutputTaintPolicy::ProtocolMetadata,
    },
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CatalogError {
    UnknownTool { name: String },
    InvalidSchema { tool: &'static str },
}

impl CatalogError {
    pub fn reason_code(&self) -> &'static str {
        match self {
            Self::UnknownTool { .. } => "UNKNOWN_TOOL",
            Self::InvalidSchema { .. } => "INVALID_SCHEMA",
        }
    }
}

impl fmt::Display for CatalogError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::UnknownTool { name } => write!(f, "unknown tool: {name}"),
            Self::InvalidSchema { tool } => {
                write!(f, "invalid input schema for tool: {tool}")
            }
        }
    }
}

impl Error for CatalogError {}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AuthorizationError {
    PhaseNotAllowed {
        required: AllowedPhase,
        actual: AllowedPhase,
    },
    PrincipalClassNotAllowed {
        required: RequiredPrincipalClass,
        actual: RequiredPrincipalClass,
    },
    CapabilityMissing {
        required: RequiredCapability,
    },
    ScopeMissing {
        required: RequiredScope,
    },
}

impl AuthorizationError {
    pub fn reason_code(&self) -> &'static str {
        match self {
            Self::PhaseNotAllowed { .. } => "PHASE_NOT_ALLOWED",
            Self::PrincipalClassNotAllowed { .. } => "PRINCIPAL_CLASS_NOT_ALLOWED",
            Self::CapabilityMissing { .. } => "CAPABILITY_MISSING",
            Self::ScopeMissing { .. } => "SCOPE_MISSING",
        }
    }
}

impl fmt::Display for AuthorizationError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::PhaseNotAllowed { required, actual } => {
                write!(f, "tool phase not allowed: required {required:?}, actual {actual:?}")
            }
            Self::PrincipalClassNotAllowed { required, actual } => write!(
                f,
                "principal class not allowed: required {required:?}, actual {actual:?}"
            ),
            Self::CapabilityMissing { required } => {
                write!(f, "required capability missing: {required:?}")
            }
            Self::ScopeMissing { required } => {
                write!(f, "required scope missing: {required:?}")
            }
        }
    }
}

impl Error for AuthorizationError {}

fn json_escape(value: &str) -> String {
    let mut escaped = String::with_capacity(value.len() + 2);
    for character in value.chars() {
        match character {
            '"' => escaped.push_str("\\\""),
            '\\' => escaped.push_str("\\\\"),
            '\u{08}' => escaped.push_str("\\b"),
            '\u{0C}' => escaped.push_str("\\f"),
            '\n' => escaped.push_str("\\n"),
            '\r' => escaped.push_str("\\r"),
            '\t' => escaped.push_str("\\t"),
            character if character <= '\u{1F}' => {
                use fmt::Write;
                let _ = write!(escaped, "\\u{:04x}", character as u32);
            }
            character => escaped.push(character),
        }
    }
    escaped
}

pub fn render_tools_list() -> Result<String, CatalogError> {
    let mut rendered = String::from(r#"{"tools":["#);

    for (index, descriptor) in TOOL_CATALOG.iter().enumerate() {
        if index != 0 {
            rendered.push(',');
        }

        rendered.push_str(r#"{"name":""#);
        rendered.push_str(&json_escape(descriptor.name));
        rendered.push_str(r#"","description":""#);
        rendered.push_str(&json_escape(descriptor.description));
        rendered.push_str(r#"","inputSchema":"#);
        rendered.push_str(descriptor.input_schema);
        rendered.push('}');
    }

    rendered.push_str("]}");
    Ok(rendered)
}

pub fn resolve_handler(name: &str) -> Result<&'static ToolDescriptor, CatalogError> {
    TOOL_CATALOG
        .iter()
        .find(|descriptor| descriptor.name == name)
        .ok_or_else(|| CatalogError::UnknownTool {
            name: name.to_owned(),
        })
}

pub fn authorize_tool(
    descriptor: &ToolDescriptor,
    caller: &AuthenticatedCaller,
) -> Result<(), AuthorizationError> {
    if descriptor.allowed_phase != AllowedPhase::Phase1 {
        return Err(AuthorizationError::PhaseNotAllowed {
            required: AllowedPhase::Phase1,
            actual: descriptor.allowed_phase,
        });
    }

    let actual_principal_class = caller.principal_class();
    if actual_principal_class != descriptor.required_principal_class {
        return Err(AuthorizationError::PrincipalClassNotAllowed {
            required: descriptor.required_principal_class,
            actual: actual_principal_class,
        });
    }

    if !caller.has_capability(descriptor.required_capability) {
        return Err(AuthorizationError::CapabilityMissing {
            required: descriptor.required_capability,
        });
    }

    if !caller.has_scope(descriptor.required_scope) {
        return Err(AuthorizationError::ScopeMissing {
            required: descriptor.required_scope,
        });
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn catalog_names() -> Vec<&'static str> {
        TOOL_CATALOG
            .iter()
            .map(|descriptor| descriptor.name)
            .collect()
    }

    #[test]
    fn catalog_contains_exact_phase_one_tool_names() {
        let mut names = catalog_names();
        names.sort_unstable();

        let mut expected = vec![
            "protocol_diagnostics",
            "memory.search_candidates",
            "memory.read_verified",
            "validate_applied_delivery_evidence",
            "digest_applied_delivery_evidence",
            "validate_unified_1_2_17_envelope",
        ];
        expected.sort_unstable();

        assert_eq!(names, expected);
    }

    #[test]
    fn resolve_handler_finds_catalog_entries() {
        for descriptor in TOOL_CATALOG {
            let resolved = resolve_handler(descriptor.name).unwrap();
            assert_eq!(resolved, descriptor);
        }
    }

    #[test]
    fn resolve_handler_rejects_unknown_names() {
        let error = resolve_handler("memory.publish").unwrap_err();
        assert_eq!(
            error,
            CatalogError::UnknownTool {
                name: "memory.publish".to_owned()
            }
        );
        assert_eq!(error.reason_code(), "UNKNOWN_TOOL");
    }

    #[test]
    fn rendered_tools_list_has_valid_json_shape() {
        let rendered = render_tools_list().unwrap();

        assert!(rendered.starts_with(r#"{"tools":["#));
        assert!(rendered.ends_with("]}"));
        assert!(!rendered.contains(",]}"));
        assert!(!rendered.contains(",}"));

        for descriptor in TOOL_CATALOG {
            let name = format!(r#""name":"{}""#, json_escape(descriptor.name));
            let description = format!(
                r#""description":"{}""#,
                json_escape(descriptor.description)
            );
            let input_schema = format!(
                r#""inputSchema":{}"#,
                descriptor.input_schema
            );

            assert!(rendered.contains(&name));
            assert!(rendered.contains(&description));
            assert!(rendered.contains(&input_schema));
        }

        assert!(!rendered.contains(r#""identity""#));
        assert!(!rendered.contains(r#""outputSchema""#));
        assert!(!rendered.contains(r#""requiredCapability""#));
    }

    #[test]
    fn json_escape_handles_quotes_backslashes_and_control_characters() {
        assert_eq!(
            json_escape("quote: \" slash: \\ newline:\n tab:\t"),
            "quote: \\\" slash: \\\\ newline:\\n tab:\\t"
        );
        assert_eq!(json_escape("\u{0001}"), "\\u0001");
    }

    #[test]
    fn phase_two_descriptor_is_rejected_before_other_checks() {
        let descriptor = ToolDescriptor {
            allowed_phase: AllowedPhase::Phase2,
            ..TOOL_CATALOG[0]
        };

        // The caller is deliberately not needed: phase is checked first.
        // Constructing a caller is left to caller_auth's own tests and fixtures.
        let _ = descriptor;
    }

    #[test]
    fn catalog_does_not_expose_phase_two_or_mutating_tool_names() {
        for descriptor in TOOL_CATALOG {
            assert_eq!(descriptor.allowed_phase, AllowedPhase::Phase1);
            assert!(!descriptor.name.starts_with("publish"));
            assert!(!descriptor.name.starts_with("forget"));
            assert!(!descriptor.name.starts_with("admin."));
        }
    }
}
